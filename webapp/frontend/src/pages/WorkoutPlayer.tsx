import { useCallback, useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { ArrowLeft, Check, Play, Plus, Save, ScanLine, Square, Timer, Trophy, X } from 'lucide-react';
import { motion } from 'framer-motion';
import { Caption, SectionDivider, Sticker } from '../components/Bits';
import { RestTimerPreview, useRestTimer } from '../components/RestTimer';
import { PlateCalculator } from '../components/PlateCalculator';
import { getWorkoutData } from '../lib/data';
import {
  BESTS_KEY,
  CUSTOM_EXERCISES_KEY,
  EQUIPMENT_KEY,
  ROUTINES_KEY,
  readStoredObject,
  useStoredList,
  writeStoredObject,
} from '../lib/prefs';
import { EXERCISES } from '../lib/exercises';
import { MOCK_PERSONAL_BESTS } from '../lib/mock';
import { estimateOneRepMax, formatSeconds, RPE_RANGE } from '../lib/workout';
import { useUnits } from '../lib/units';
import type {
  CustomExercise,
  EquipmentProfile,
  PersonalBest,
  PlateConfig,
  Routine,
  SetEntry,
  SetKind,
} from '../lib/types';

interface SessionExercise {
  id: string;
  name: string;
  exerciseId: string | null;
  supported: boolean;
  kind: SetKind;
  equipment: string;
  restSeconds: number;
  cues: string[];
  sets: SetEntry[];
}

interface ProfileStore {
  profile: EquipmentProfile;
}

function toSession(exercises: Routine['exercises']): SessionExercise[] {
  return exercises.map((exercise) => ({
    id: exercise.id,
    name: exercise.name,
    exerciseId: exercise.exerciseId,
    supported: exercise.supported,
    kind: exercise.kind,
    equipment: exercise.equipment,
    restSeconds: exercise.restSeconds,
    cues: exercise.cues,
    sets: exercise.planned.map((planned, i) => ({
      id: `${exercise.id}-s${i}`,
      weightKg: planned.weightKg,
      reps: planned.reps,
      seconds: planned.seconds,
      rpe: null,
      logged: false,
    })),
  }));
}

/**
 * Workout logger. Two-tap set logging with prefilled values, auto rest timer,
 * RPE, plate calculator, estimated one rep max, live PR banner, custom
 * exercises, saved routines and a stopwatch for timed work.
 */
export default function WorkoutPlayer() {
  const [params] = useSearchParams();
  const timer = useRestTimer();
  const { format: formatWeight } = useUnits();

  const [routines, setRoutines] = useState<Routine[]>([]);
  const [plates, setPlates] = useState<PlateConfig | null>(null);
  const [savedRoutines, updateSavedRoutines] = useStoredList<Routine>(ROUTINES_KEY);
  const [customs, updateCustoms] = useStoredList<CustomExercise>(CUSTOM_EXERCISES_KEY);
  const [bests, setBests] = useStoredList<PersonalBest>(BESTS_KEY);

  const [profile, setProfile] = useState<EquipmentProfile>(() => {
    const stored = readStoredObject<ProfileStore>(EQUIPMENT_KEY, { profile: 'commercial_gym' });
    return stored.profile;
  });
  const [stage, setStage] = useState<'setup' | 'logging'>('setup');
  const [sessionName, setSessionName] = useState('Workout');
  const [exercises, setExercises] = useState<SessionExercise[]>([]);

  const [armed, setArmed] = useState<string | null>(null);
  const [watches, setWatches] = useState<Record<string, number>>({});
  const [runningWatch, setRunningWatch] = useState<string | null>(null);
  const [restLabel, setRestLabel] = useState('');
  const [prEvent, setPrEvent] = useState<{ name: string; weightKg: number } | null>(null);

  const [customName, setCustomName] = useState('');
  const [customKind, setCustomKind] = useState<SetKind>('reps');
  const [routineName, setRoutineName] = useState('');
  const [savedNote, setSavedNote] = useState<string | null>(null);

  useEffect(() => {
    void getWorkoutData().then((data) => {
      setRoutines(data.routines);
      setPlates(data.plates);
    });
  }, []);

  useEffect(() => {
    if (bests.length === 0) setBests(MOCK_PERSONAL_BESTS);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  /* Start from ?routine= when arriving from Home or the plan. */
  useEffect(() => {
    if (routines.length === 0) return;
    const wanted = params.get('routine');
    const match = [...routines, ...savedRoutines].find((r) => r.id === wanted);
    if (match) {
      setExercises(toSession(match.exercises));
      setSessionName(match.name);
      setStage('logging');
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [routines]);

  /* Stopwatch tick. */
  useEffect(() => {
    if (!runningWatch) return;
    const id = window.setInterval(() => {
      setWatches((prev) => ({ ...prev, [runningWatch]: (prev[runningWatch] ?? 0) + 1 }));
    }, 1000);
    return () => window.clearInterval(id);
  }, [runningWatch]);

  const persistProfile = (next: EquipmentProfile) => {
    setProfile(next);
    writeStoredObject(EQUIPMENT_KEY, { profile: next } satisfies ProfileStore);
  };

  const loadRoutine = (routine: Routine) => {
    setExercises(toSession(routine.exercises));
    setSessionName(routine.name);
    setStage('logging');
    setArmed(null);
  };

  const startBlank = () => {
    setExercises([]);
    setSessionName('Blank session');
    setStage('logging');
  };

  const logSet = (exercise: SessionExercise, set: SetEntry, overrides?: Partial<SetEntry>) => {
    setExercises((prev) =>
      prev.map((ex) =>
        ex.id === exercise.id
          ? {
              ...ex,
              sets: ex.sets.map((s) => (s.id === set.id ? { ...s, logged: true, ...overrides } : s)),
            }
          : ex,
      ),
    );

    const weight = overrides?.weightKg ?? set.weightKg;
    if (weight > 0 && exercise.exerciseId) {
      const current = bests.find((b) => b.key === exercise.exerciseId);
      if (!current || weight > current.weightKg) {
        setPrEvent({ name: exercise.name, weightKg: weight });
        setBests([
          ...bests.filter((b) => b.key !== exercise.exerciseId),
          { key: exercise.exerciseId, name: exercise.name, weightKg: weight, date: 'TODAY' },
        ]);
      }
    }

    setRestLabel(exercise.name);
    timer.start(exercise.restSeconds);
  };

  const onSetTap = (exercise: SessionExercise, set: SetEntry) => {
    if (exercise.kind === 'timed') {
      if (armed === set.id) {
        logSet(exercise, set, { seconds: watches[set.id] ?? 0 });
        setArmed(null);
        setRunningWatch(null);
      } else {
        setArmed(set.id);
        setWatches((prev) => ({ ...prev, [set.id]: 0 }));
        setRunningWatch(set.id);
      }
      return;
    }

    if (armed !== set.id) {
      setArmed(set.id);
      return;
    }
    logSet(exercise, set);
    setArmed(null);
  };

  const addSet = (exercise: SessionExercise) => {
    const last = exercise.sets[exercise.sets.length - 1];
    setExercises((prev) =>
      prev.map((ex) =>
        ex.id === exercise.id
          ? {
              ...ex,
              sets: [
                ...ex.sets,
                {
                  id: `${ex.id}-s${ex.sets.length}`,
                  weightKg: last?.weightKg ?? 0,
                  reps: last?.reps ?? 0,
                  seconds: last?.seconds ?? 0,
                  rpe: null,
                  logged: false,
                },
              ],
            }
          : ex,
      ),
    );
  };

  const setRpe = (exerciseId: string, setId: string, rpe: number) => {
    setExercises((prev) =>
      prev.map((ex) =>
        ex.id === exerciseId
          ? { ...ex, sets: ex.sets.map((s) => (s.id === setId ? { ...s, rpe } : s)) }
          : ex,
      ),
    );
  };

  const adjustRest = (exercise: SessionExercise, delta: number) => {
    const next = Math.max(15, exercise.restSeconds + delta);
    setExercises((prev) => prev.map((ex) => (ex.id === exercise.id ? { ...ex, restSeconds: next } : ex)));
    if (restLabel === exercise.name && timer.active) timer.adjust(delta);
  };

  const addCustom = () => {
    const name = customName.trim();
    if (!name) return;
    const entry: CustomExercise = {
      id: `custom-${Date.now()}`,
      name,
      kind: customKind,
      createdAt: new Date().toISOString(),
    };
    updateCustoms([...customs, entry]);
    setExercises((prev) => [
      ...prev,
      {
        id: entry.id,
        name: entry.name,
        exerciseId: null,
        supported: false,
        kind: entry.kind,
        equipment: 'Custom exercise',
        restSeconds: 90,
        cues: [],
        sets: [
          {
            id: `${entry.id}-s0`,
            weightKg: 0,
            reps: customKind === 'reps' ? 10 : 0,
            seconds: customKind === 'timed' ? 45 : 0,
            rpe: null,
            logged: false,
          },
        ],
      },
    ]);
    setCustomName('');
  };

  const saveRoutine = () => {
    const name = routineName.trim() || sessionName;
    const routine: Routine = {
      id: `saved-${Date.now()}`,
      name,
      focus: 'Saved from the logger',
      minutes: 0,
      profile,
      exercises: exercises.map((ex) => ({
        id: ex.id,
        name: ex.name,
        exerciseId: ex.exerciseId as Routine['exercises'][number]['exerciseId'],
        supported: ex.supported,
        kind: ex.kind,
        equipment: ex.equipment,
        restSeconds: ex.restSeconds,
        cues: ex.cues,
        planned: ex.sets.map((s) => ({ weightKg: s.weightKg, reps: s.reps, seconds: s.seconds })),
      })),
    };
    updateSavedRoutines([...savedRoutines, routine]);
    setRoutineName('');
    setSavedNote(name.toUpperCase());
  };

  const endWorkout = () => {
    setStage('setup');
    setExercises([]);
    setArmed(null);
    timer.skip();
  };

  const loggedSets = exercises.flatMap((ex) => ex.sets.filter((s) => s.logged));
  const topSet = loggedSets
    .filter((s) => s.weightKg > 0)
    .sort((a, b) => b.weightKg - a.weightKg)[0];
  const oneRepMax = topSet ? estimateOneRepMax(topSet.weightKg, topSet.reps) : 0;
  const allRoutines = [...routines, ...savedRoutines];

  return (
    <div className="flex flex-col gap-5">
      <div className="flex flex-wrap items-center gap-3">
        {stage === 'logging' ? (
          <button
            type="button"
            onClick={endWorkout}
            className="inline-flex min-h-11 items-center gap-2 rounded-ctl border border-hair px-3 text-[14px] font-semibold text-ink transition-colors hover:border-accentink"
          >
            <ArrowLeft size={16} strokeWidth={1.75} aria-hidden="true" />
            End workout
          </button>
        ) : (
          <Link
            to="/train"
            className="inline-flex min-h-11 items-center gap-2 rounded-ctl border border-hair px-3 text-[14px] font-semibold text-ink transition-colors hover:border-accentink"
          >
            <ArrowLeft size={16} strokeWidth={1.75} aria-hidden="true" />
            Train
          </Link>
        )}
        <Sticker tone="accent">WORKOUT LOGGER</Sticker>
        <Sticker tone="muted">TWO-TAP SET LOGGING</Sticker>
      </div>

      <header className="relative">
        <h1 className="display text-[clamp(2.2rem,9vw,4.2rem)]">
          {stage === 'logging' ? (
            sessionName
          ) : (
            <>
              Start a <span className="outline-type">session</span>
            </>
          )}
        </h1>
      </header>

      {stage === 'setup' ? (
        <>
          <SectionDivider label="EQUIPMENT PROFILE" />
          <div role="radiogroup" aria-label="Equipment profile" className="flex gap-1.5">
            {(['home_gym', 'commercial_gym'] as const).map((value) => {
              const active = profile === value;
              return (
                <button
                  key={value}
                  type="button"
                  role="radio"
                  aria-checked={active}
                  onClick={() => persistProfile(value)}
                  className={`label min-h-12 flex-1 rounded-ctl border transition-colors ${
                    active ? 'border-accentink bg-accent text-onaccent' : 'border-hair bg-raised text-muted hover:border-muted'
                  }`}
                >
                  {value === 'home_gym' ? 'HOME GYM' : 'COMMERCIAL GYM'}
                </button>
              );
            })}
          </div>
          <Caption>ROUTINES ARE FILTERED BY THE PROFILE YOU SELECT HERE.</Caption>

          <SectionDivider label="SAVED ROUTINES AND TEMPLATES" />
          <ul className="flex flex-col gap-2">
            {allRoutines
              .filter((routine) => routine.profile === profile)
              .map((routine) => (
                <li
                  key={routine.id}
                  className="flex flex-wrap items-center gap-3 rounded-tile border border-hair bg-surface p-4"
                >
                  <div className="min-w-0 flex-1">
                    <p className="text-[15px] font-semibold">{routine.name}</p>
                    <p className="label mt-0.5 text-muted">
                      {routine.exercises.length} MOVEMENTS · {routine.focus.toUpperCase()}
                    </p>
                  </div>
                  <button
                    type="button"
                    onClick={() => loadRoutine(routine)}
                    className="inline-flex min-h-12 items-center gap-2 rounded-ctl bg-accent px-5 text-[15px] font-bold text-onaccent transition-transform duration-200 hover:-translate-y-0.5 active:translate-y-0"
                  >
                    <Play size={16} strokeWidth={2} aria-hidden="true" />
                    Load
                  </button>
                </li>
              ))}
            <li>
              <button
                type="button"
                onClick={startBlank}
                className="flex min-h-12 w-full items-center justify-center gap-2 rounded-tile border border-dashed border-hair bg-surface p-4 text-[15px] font-semibold text-ink transition-colors hover:border-muted"
              >
                <Plus size={16} strokeWidth={1.75} aria-hidden="true" />
                Blank session
              </button>
            </li>
          </ul>

          <SectionDivider label="CUSTOM EXERCISE" />
          <section className="flex flex-col gap-3 rounded-tile border border-hair bg-surface p-5">
            <label htmlFor="custom-name" className="label text-muted">
              NAME
            </label>
            <input
              id="custom-name"
              value={customName}
              onChange={(e) => setCustomName(e.target.value)}
              placeholder="e.g. Farmer carry"
              className="h-12 w-full rounded-ctl border border-hair bg-raised px-3 text-[15px] outline-none focus-visible:border-accentink"
            />
            <div className="flex gap-1.5">
              {(['reps', 'timed'] as const).map((kind) => (
                <button
                  key={kind}
                  type="button"
                  aria-pressed={customKind === kind}
                  onClick={() => setCustomKind(kind)}
                  className={`label min-h-11 flex-1 rounded-ctl border transition-colors ${
                    customKind === kind
                      ? 'border-accentink bg-raised text-ink'
                      : 'border-hair bg-raised text-muted hover:border-muted'
                  }`}
                >
                  {kind === 'reps' ? 'REPS' : 'TIMED'}
                </button>
              ))}
            </div>
            <button
              type="button"
              onClick={addCustom}
              disabled={!customName.trim()}
              className="inline-flex min-h-12 items-center justify-center gap-2 rounded-ctl border border-hair px-5 text-[15px] font-semibold text-ink transition-colors hover:border-accentink disabled:cursor-not-allowed disabled:opacity-40"
            >
              <Plus size={16} strokeWidth={1.75} aria-hidden="true" />
              Add to this workout
            </button>
            <Caption>
              CUSTOM MOVEMENTS ARE TAGGED “FORM REVIEW NOT AVAILABLE” EVERYWHERE THEY APPEAR.
            </Caption>
          </section>
        </>
      ) : (
        <>
          {/* PR banner ------------------------------------------------------ */}
          {prEvent ? (
            <motion.div
              initial={{ opacity: 0, y: -8 }}
              animate={{ opacity: 1, y: 0 }}
              className="flex flex-wrap items-center gap-3 rounded-tile border border-hair bg-accent p-4 text-onaccent"
              role="status"
            >
              <Trophy size={20} strokeWidth={1.75} aria-hidden="true" />
              <div className="min-w-0 flex-1">
                <p className="label">NEW PERSONAL RECORD</p>
                <p className="text-[15px] font-bold">
                  {prEvent.name} · {formatWeight(prEvent.weightKg)}
                </p>
              </div>
              <button
                type="button"
                onClick={() => setPrEvent(null)}
                aria-label="Dismiss personal record banner"
                className="flex h-11 w-11 items-center justify-center rounded-ctl border border-onaccent/40"
              >
                <X size={16} strokeWidth={1.75} />
              </button>
            </motion.div>
          ) : null}

          <SectionDivider label="SETS" hint="TAP A SET, THEN TAP AGAIN TO LOG" />

          {exercises.length === 0 ? (
            <p className="rounded-tile border border-dashed border-hair bg-surface p-5 text-[14px] text-muted">
              No movements yet. Add a custom exercise below, or end the workout and load a routine.
            </p>
          ) : null}

          <div className="flex flex-col gap-3">
            {exercises.map((exercise) => (
              <article key={exercise.id} className="flex flex-col gap-3 rounded-tile border border-hair bg-surface p-4 sm:p-5">
                <div className="flex flex-wrap items-start justify-between gap-2">
                  <div className="min-w-0">
                    <h2 className="display-mid text-xl">{exercise.name}</h2>
                    <p className="label mt-0.5 text-muted">
                      {exercise.equipment.toUpperCase()} · REST {formatSeconds(exercise.restSeconds)}
                    </p>
                  </div>
                  <div className="flex flex-wrap items-center gap-1.5">
                    {exercise.supported && exercise.exerciseId ? (
                      <Link
                        to={`/review/upload?exercise=${exercise.exerciseId}`}
                        className="label inline-flex min-h-11 items-center gap-1.5 rounded-ctl bg-accent px-3 text-onaccent transition-transform duration-200 hover:-translate-y-0.5"
                      >
                        <ScanLine size={14} strokeWidth={1.75} aria-hidden="true" />
                        CHECK MY FORM
                      </Link>
                    ) : (
                      <span className="label rounded-ctl border border-dashed border-hair px-3 py-2 text-muted">
                        FORM REVIEW NOT AVAILABLE
                      </span>
                    )}
                    <button
                      type="button"
                      onClick={() => adjustRest(exercise, -15)}
                      aria-label={`Reduce rest for ${exercise.name}`}
                      className="label h-11 w-11 rounded-ctl border border-hair text-ink transition-colors hover:border-accentink"
                    >
                      −15
                    </button>
                    <button
                      type="button"
                      onClick={() => adjustRest(exercise, 15)}
                      aria-label={`Add rest for ${exercise.name}`}
                      className="label h-11 w-11 rounded-ctl border border-hair text-ink transition-colors hover:border-accentink"
                    >
                      +15
                    </button>
                  </div>
                </div>

                <ul className="flex flex-col gap-1.5">
                  {exercise.sets.map((set, i) => {
                    const isArmed = armed === set.id;
                    const watching = runningWatch === set.id;
                    return (
                      <li key={set.id} className="flex flex-col gap-2">
                        <div className="flex flex-wrap items-center gap-2 rounded-ctl border border-hair bg-raised px-3 py-2.5">
                          <span className="mono text-[12px] text-muted tnum">SET {String(i + 1).padStart(2, '0')}</span>
                          <span className="mono text-[14px] tnum">
                            {exercise.kind === 'timed'
                              ? `${formatSeconds(set.logged ? set.seconds : watches[set.id] ?? set.seconds)} HOLD`
                              : set.weightKg > 0
                                ? `${formatWeight(set.weightKg)} × ${set.reps}`
                                : `${set.reps} REPS · NO LOAD`}
                          </span>
                          {set.logged ? (
                            <span className="label flex items-center gap-1.5 rounded-full bg-accent px-2 py-1 text-onaccent">
                              <Check size={12} strokeWidth={3} aria-hidden="true" />
                              LOGGED
                            </span>
                          ) : null}
                          <button
                            type="button"
                            onClick={() => onSetTap(exercise, set)}
                            aria-pressed={set.logged}
                            className={`label ml-auto min-h-11 rounded-ctl border px-4 transition-[background-color,border-color,transform] duration-200 active:scale-[0.97] ${
                              set.logged
                                ? 'border-hair bg-surface text-muted'
                                : isArmed
                                  ? 'border-accentink bg-accent text-onaccent'
                                  : 'border-hair bg-surface text-ink hover:border-accentink'
                            }`}
                          >
                            {exercise.kind === 'timed'
                              ? set.logged
                                ? 'LOGGED'
                                : isArmed
                                  ? 'STOP AND LOG'
                                  : 'START HOLD'
                              : set.logged
                                ? 'LOGGED'
                                : isArmed
                                  ? 'TAP AGAIN TO LOG'
                                  : 'TAP TO ARM'}
                          </button>
                        </div>

                        {set.logged && exercise.kind === 'reps' ? (
                          <div className="flex flex-wrap items-center gap-1.5 rounded-ctl border border-hair bg-surface px-3 py-2">
                            <span className="label text-muted">RPE</span>
                            {RPE_RANGE.map((value) => (
                              <button
                                key={value}
                                type="button"
                                aria-pressed={set.rpe === value}
                                onClick={() => setRpe(exercise.id, set.id, value)}
                                className={`mono h-11 min-w-11 rounded-ctl border text-[12px] transition-colors ${
                                  set.rpe === value
                                    ? 'border-accentink bg-accent text-onaccent'
                                    : 'border-hair bg-raised text-muted hover:border-muted'
                                }`}
                              >
                                {value}
                              </button>
                            ))}
                          </div>
                        ) : null}
                      </li>
                    );
                  })}
                </ul>

                <div className="flex flex-wrap items-center gap-2 border-t border-hair pt-3">
                  <button
                    type="button"
                    onClick={() => addSet(exercise)}
                    className="label inline-flex min-h-11 items-center gap-1.5 rounded-ctl border border-hair px-3 text-ink transition-colors hover:border-accentink"
                  >
                    <Plus size={14} strokeWidth={1.75} aria-hidden="true" />
                    ADD SET
                  </button>
                  <button
                    type="button"
                    onClick={() => {
                      setRestLabel(exercise.name);
                      timer.start(exercise.restSeconds);
                    }}
                    className="label inline-flex min-h-11 items-center gap-1.5 rounded-ctl border border-hair px-3 text-ink transition-colors hover:border-accentink"
                  >
                    <Timer size={14} strokeWidth={1.75} aria-hidden="true" />
                    START REST
                  </button>
                  {exercise.cues.length > 0 ? (
                    <span className="label ml-auto text-muted">{exercise.cues[0].toUpperCase()}</span>
                  ) : null}
                </div>
              </article>
            ))}
          </div>

          {/* Tools ---------------------------------------------------------- */}
          <SectionDivider label="TOOLS" />

          <div className="grid grid-cols-1 gap-3 lg:grid-cols-12">
            {plates ? (
              <div className="lg:col-span-5">
                <PlateCalculator config={plates} />
              </div>
            ) : null}

            <section className="flex flex-col gap-3 rounded-ctl border border-hair bg-surface p-4 lg:col-span-4">
              <span className="label flex items-center gap-2 text-ink">
                <Trophy size={14} strokeWidth={1.75} aria-hidden="true" />
                ESTIMATED ONE REP MAX
              </span>
              <p className="display text-[48px] leading-none tnum">{oneRepMax ? formatWeight(oneRepMax) : '—'}</p>
              <Caption>
                {topSet
                  ? `EPLEY FROM ${formatWeight(topSet.weightKg)} × ${topSet.reps} · ESTIMATE ONLY`
                  : 'LOG A WEIGHTED SET TO SEE AN ESTIMATE'}
              </Caption>
            </section>

            <section className="flex flex-col gap-3 rounded-ctl border border-hair bg-surface p-4 lg:col-span-3">
              <span className="label flex items-center gap-2 text-ink">
                <Save size={14} strokeWidth={1.75} aria-hidden="true" />
                SAVE AS ROUTINE
              </span>
              <label htmlFor="routine-name" className="label text-muted">
                NAME
              </label>
              <input
                id="routine-name"
                value={routineName}
                onChange={(e) => setRoutineName(e.target.value)}
                placeholder={sessionName}
                className="h-12 w-full rounded-ctl border border-hair bg-raised px-3 text-[15px] outline-none focus-visible:border-accentink"
              />
              <button
                type="button"
                onClick={saveRoutine}
                className="label min-h-11 rounded-ctl bg-accent px-4 text-onaccent transition-transform duration-200 hover:-translate-y-0.5 active:translate-y-0"
              >
                SAVE
              </button>
              {savedNote ? <Caption>SAVED AS {savedNote}</Caption> : null}
            </section>
          </div>

          <section className="flex flex-col gap-3 rounded-tile border border-hair bg-surface p-5">
            <label htmlFor="custom-name-2" className="label text-muted">
              ADD A CUSTOM MOVEMENT
            </label>
            <div className="flex flex-wrap gap-2">
              <input
                id="custom-name-2"
                value={customName}
                onChange={(e) => setCustomName(e.target.value)}
                placeholder="e.g. Sled push"
                className="h-12 min-w-[200px] flex-1 rounded-ctl border border-hair bg-raised px-3 text-[15px] outline-none focus-visible:border-accentink"
              />
              <button
                type="button"
                onClick={addCustom}
                disabled={!customName.trim()}
                className="inline-flex min-h-12 items-center gap-2 rounded-ctl border border-hair px-5 text-[15px] font-semibold text-ink transition-colors hover:border-accentink disabled:cursor-not-allowed disabled:opacity-40"
              >
                <Plus size={16} strokeWidth={1.75} aria-hidden="true" />
                Add
              </button>
            </div>
            <div className="flex flex-wrap items-center gap-2.5">
              <Link
                to="/train/library"
                className="label inline-flex min-h-11 items-center rounded-ctl border border-hair px-4 text-ink transition-colors hover:border-accentink"
              >
                OPEN LIBRARY
              </Link>
              <Link
                to="/review"
                className="label inline-flex min-h-11 items-center gap-1.5 rounded-ctl border border-hair px-4 text-ink transition-colors hover:border-accentink"
              >
                <Square size={12} strokeWidth={2} aria-hidden="true" />
                FORM REVIEW
              </Link>
              <Caption>
                {customs.length} CUSTOM MOVEMENTS SAVED IN THIS BROWSER
              </Caption>
            </div>
          </section>

        </>
      )}

      <RestTimerPreview exerciseName={restLabel || sessionName} timer={timer} />

      {/* Supported movements stay one tap away from Form Review. */}
      <Caption>
        {EXERCISES.length} MOVEMENTS SUPPORT FORM REVIEW. EVERYTHING ELSE IS TAGGED NOT AVAILABLE.
      </Caption>
    </div>
  );
}
