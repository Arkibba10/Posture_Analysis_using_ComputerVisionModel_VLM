import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowLeft, ArrowUpRight, Copy, Download, Trash2 } from 'lucide-react';
import { Caption, RegCross, SectionDivider, Sticker } from '../components/Bits';
import { Toggle } from '../components/Bits';
import { ShareCard } from '../components/ShareCard';
import {
  DEFAULT_NOTIFICATIONS,
  DEFAULT_REMINDERS,
  DEFAULT_SHARING,
  GOAL_LABELS,
  RETENTION_OPTIONS,
} from '../lib/mock';
import { getShareCards } from '../lib/data';
import {
  BESTS_KEY,
  CHALLENGES_KEY,
  CUSTOM_EXERCISES_KEY,
  DEVICES_KEY,
  EQUIPMENT_KEY,
  MEALS_KEY,
  MEASUREMENTS_KEY,
  NOTIFICATIONS_KEY,
  ONBOARDING_KEY,
  PRIVACY_KEY,
  REMINDERS_KEY,
  RETENTION_KEY,
  ROUTINES_KEY,
  SHARING_KEY,
  SLEEP_KEY,
  SORENESS_KEY,
  WATER_KEY,
  clearStoredPreferences,
  readAnswers,
  readStoredList,
  readStoredObject,
  useStoredToggles,
  writeStoredObject,
} from '../lib/prefs';
import { DEFAULT_ONBOARDING } from '../lib/mock';
import { PRIVACY_LINE } from '../lib/copy';
import { useUnits } from '../lib/units';
import type {
  CustomExercise,
  DeviceEntry,
  EquipmentProfile,
  Goal,
  MealEntry,
  MeasurementEntry,
  PersonalBest,
  PrCard,
  ReviewerAnswer,
  Routine,
  SleepNight,
  WorkoutSummaryCard,
} from '../lib/types';

/** Records this browser actually holds — used by the export and its caption. */
function countStoredRecords(): number {
  return (
    readStoredList<MealEntry>(MEALS_KEY).length +
    readStoredList<SleepNight>(SLEEP_KEY).length +
    readStoredList<MeasurementEntry>(MEASUREMENTS_KEY).length +
    readStoredList<CustomExercise>(CUSTOM_EXERCISES_KEY).length +
    readStoredList<Routine>(ROUTINES_KEY).length +
    readStoredList<PersonalBest>(BESTS_KEY).length +
    readStoredList<string>(CHALLENGES_KEY).length +
    readStoredList<DeviceEntry>(DEVICES_KEY).length +
    readAnswers<ReviewerAnswer>().length
  );
}

const NOTIFICATION_COPY: Array<{ id: keyof typeof DEFAULT_NOTIFICATIONS; label: string; description: string }> = [
  {
    id: 'repFlagged',
    label: 'Reps flagged for review',
    description: 'Sent as a count, for example “4 reps flagged for review”. Never a judgement of your form.',
  },
  {
    id: 'sessionComplete',
    label: 'Session complete',
    description: 'Rep counts when a review finishes. Matched, flagged and not scored are listed as counts.',
  },
  {
    id: 'modelFeedbackReady',
    label: 'Detailed feedback ready',
    description: 'Tells you when model feedback has arrived. Rule-based hints stay instant and separate.',
  },
  {
    id: 'weeklyReport',
    label: 'Weekly form report',
    description: 'A weekly summary written as counts only. No scores and no ratios.',
  },
];

/**
 * Profile and settings. Also the only entry point to the admin area — it is not
 * in the main navigation.
 */
export default function Profile() {
  const [notifications, toggleNotification] = useStoredToggles(NOTIFICATIONS_KEY, DEFAULT_NOTIFICATIONS);
  const [sharing, toggleSharing] = useStoredToggles(SHARING_KEY, DEFAULT_SHARING);
  const [cards, setCards] = useState<{ workout: WorkoutSummaryCard; pr: PrCard } | null>(null);
  const [copied, setCopied] = useState<string | null>(null);
  const [copyError, setCopyError] = useState<string | null>(null);
  const [cleared, setCleared] = useState<number | null>(null);
  const [reminders, toggleReminder] = useStoredToggles(REMINDERS_KEY, DEFAULT_REMINDERS);
  const [goal, setGoal] = useState<Goal | null>(() =>
    readStoredObject<{ goal: Goal | null }>(ONBOARDING_KEY, DEFAULT_ONBOARDING).goal,
  );
  const [retention, setRetention] = useState<string>(() =>
    readStoredObject<{ retention: string }>(RETENTION_KEY, { retention: '90' }).retention,
  );
  const [faceMaskDefault, setFaceMaskDefault] = useState<boolean>(() =>
    readStoredObject<{ faceMaskDefault: boolean }>(PRIVACY_KEY, { faceMaskDefault: true }).faceMaskDefault,
  );
  const [confirmDelete, setConfirmDelete] = useState(false);
  const [recordCount, setRecordCount] = useState(() => countStoredRecords());
  const { units, setUnits } = useUnits();
  const [profile, setProfile] = useState<EquipmentProfile>(() =>
    readStoredObject<{ profile: EquipmentProfile }>(EQUIPMENT_KEY, { profile: 'commercial_gym' }).profile,
  );
  const onboardingDone = readStoredObject(ONBOARDING_KEY, DEFAULT_ONBOARDING).completedAt !== null;

  useEffect(() => {
    void getShareCards().then(setCards);
  }, []);

  const exportData = () => {
    const payload = {
      generatedAt: new Date().toISOString(),
      label: 'FORMA export · records held in this browser',
      note: 'Mock records are not included because they are not yours. Nothing leaves this browser.',
      settings: {
        notifications,
        sharing,
        equipmentProfile: profile,
        units,
        reminders,
        retention,
        faceMaskDefault,
        goal,
      },
      records: {
        onboarding: readStoredObject(ONBOARDING_KEY, DEFAULT_ONBOARDING),
        meals: readStoredList<MealEntry>(MEALS_KEY),
        water: readStoredObject(WATER_KEY, { glasses: 0 }),
        soreness: readStoredObject(SORENESS_KEY, { levels: {} }),
        sleepNights: readStoredList<SleepNight>(SLEEP_KEY),
        measurements: readStoredList<MeasurementEntry>(MEASUREMENTS_KEY),
        reviewerAnswers: readAnswers<ReviewerAnswer>(),
        customExercises: readStoredList<CustomExercise>(CUSTOM_EXERCISES_KEY),
        savedRoutines: readStoredList<Routine>(ROUTINES_KEY),
        personalBests: readStoredList<PersonalBest>(BESTS_KEY),
        joinedChallenges: readStoredList<string>(CHALLENGES_KEY),
        devices: readStoredList<DeviceEntry>(DEVICES_KEY),
      },
    };
    const blob = new Blob([JSON.stringify(payload, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement('a');
    anchor.href = url;
    anchor.download = 'forma-export.json';
    document.body.appendChild(anchor);
    anchor.click();
    anchor.remove();
    window.setTimeout(() => URL.revokeObjectURL(url), 1000);
  };

  const copy = async (id: string, text: string) => {
    setCopyError(null);
    try {
      await navigator.clipboard.writeText(text);
      setCopied(id);
      window.setTimeout(() => setCopied(null), 2200);
    } catch {
      setCopyError(id);
    }
  };

  return (
    <div className="flex flex-col gap-5">
      <header className="relative">
        <h1 className="display text-[clamp(2.2rem,9vw,4.2rem)]">
          Profile <span className="outline-type">&amp; settings</span>
        </h1>
        <p className="mt-3 max-w-[54ch] text-[15px] leading-relaxed text-muted">
          Notifications, sharing and privacy. Everything here is stored in this browser only.
        </p>
      </header>

      {/* Notifications ------------------------------------------------------ */}
      <SectionDivider label="NOTIFICATIONS" hint="WORDING FOLLOWS THE HONESTY RULES" />
      <section className="flex flex-col gap-2.5 rounded-tile border border-hair bg-surface p-5 sm:p-6">
        {NOTIFICATION_COPY.map((item) => (
          <Toggle
            key={item.id}
            id={`notif-${item.id}`}
            label={item.label}
            description={item.description}
            checked={Boolean(notifications[item.id])}
            onChange={() => toggleNotification(item.id)}
          />
        ))}
        <Caption className="mt-1">
          FORM NOTIFICATIONS ALWAYS GIVE A COUNT: “N REPS FLAGGED FOR REVIEW”. NEVER A JUDGEMENT OF YOUR FORM.
        </Caption>
      </section>

      {/* Equipment profile -------------------------------------------------- */}
      <SectionDivider label="EQUIPMENT PROFILE" hint="HOME GYM OR COMMERCIAL GYM" />
      <section className="flex flex-col gap-3 rounded-tile border border-hair bg-surface p-5 sm:p-6">
        <div role="radiogroup" aria-label="Equipment profile" className="flex gap-1.5">
          {(['home_gym', 'commercial_gym'] as const).map((value) => {
            const active = profile === value;
            return (
              <button
                key={value}
                type="button"
                role="radio"
                aria-checked={active}
                onClick={() => {
                  setProfile(value);
                  writeStoredObject(EQUIPMENT_KEY, { profile: value });
                }}
                className={`label min-h-12 flex-1 rounded-ctl border transition-colors ${
                  active
                    ? 'border-accentink bg-accent text-onaccent'
                    : 'border-hair bg-raised text-muted hover:border-muted'
                }`}
              >
                {value === 'home_gym' ? 'HOME GYM' : 'COMMERCIAL GYM'}
              </button>
            );
          })}
        </div>
        <p className="text-[14px] leading-snug text-muted">
          The profile decides which routines and equipment the workout start screen offers. The same
          switch sits on that screen.
        </p>
        <div className="flex flex-wrap items-center gap-2.5 border-t border-hair pt-4">
          <Link
            to="/onboarding"
            className="inline-flex min-h-12 items-center gap-2 rounded-ctl bg-accent px-5 text-[15px] font-bold text-onaccent transition-transform duration-200 hover:-translate-y-0.5 active:translate-y-0"
          >
            {onboardingDone ? 'Edit your setup' : 'Set up your plan'}
          </Link>
          <Caption>GOAL, EXPERIENCE, EQUIPMENT, SCHEDULE AND WORK-AROUNDS</Caption>
        </div>
      </section>

      {/* Sharing ------------------------------------------------------------ */}
      <SectionDivider label="SHARING" hint="TRAINING DATA ONLY" />
      <section className="flex flex-col gap-4 rounded-tile border border-hair bg-surface p-5 sm:p-6">
        <div className="flex flex-col gap-2">
          <Toggle
            id="share-workout"
            label="Workout summary cards"
            description="Sets, reps and minutes from a logged workout. No form review data is included."
            checked={Boolean(sharing.workoutSummary)}
            onChange={() => toggleSharing('workoutSummary')}
          />
          <Toggle
            id="share-pr"
            label="Personal record cards"
            description="A top set and its weight. No form review data is included."
            checked={Boolean(sharing.pr)}
            onChange={() => toggleSharing('pr')}
          />
        </div>

        {cards ? (
          <div className="grid gap-3 sm:grid-cols-2">
            {sharing.workoutSummary ? (
              <div className="flex flex-col gap-2">
                <ShareCard workout={cards.workout} />
                <div className="rounded-ctl border border-hair bg-raised p-3">
                  <p className="mono text-[11px] leading-relaxed">{cards.workout.caption}</p>
                  <button
                    type="button"
                    onClick={() => void copy('workout', cards.workout.caption)}
                    className="label mt-2 inline-flex min-h-11 items-center gap-2 rounded-ctl border border-hair px-3 text-ink transition-colors hover:border-accentink"
                  >
                    <Copy size={14} strokeWidth={1.75} aria-hidden="true" />
                    {copied === 'workout' ? 'COPIED' : 'COPY CAPTION'}
                  </button>
                  {copyError === 'workout' ? (
                    <p className="label mt-2 text-muted">COPY UNAVAILABLE — SELECT THE TEXT ABOVE</p>
                  ) : null}
                </div>
              </div>
            ) : null}

            {sharing.pr ? (
              <div className="flex flex-col gap-2">
                <ShareCard pr={cards.pr} />
                <div className="rounded-ctl border border-hair bg-raised p-3">
                  <p className="mono text-[11px] leading-relaxed">{cards.pr.caption}</p>
                  <button
                    type="button"
                    onClick={() => void copy('pr', cards.pr.caption)}
                    className="label mt-2 inline-flex min-h-11 items-center gap-2 rounded-ctl border border-hair px-3 text-ink transition-colors hover:border-accentink"
                  >
                    <Copy size={14} strokeWidth={1.75} aria-hidden="true" />
                    {copied === 'pr' ? 'COPIED' : 'COPY CAPTION'}
                  </button>
                  {copyError === 'pr' ? (
                    <p className="label mt-2 text-muted">COPY UNAVAILABLE — SELECT THE TEXT ABOVE</p>
                  ) : null}
                </div>
              </div>
            ) : null}
          </div>
        ) : null}

        <p className="flex gap-2.5 rounded-ctl border border-dashed border-hair bg-raised p-3.5">
          <span aria-hidden="true" className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full border border-dashed border-muted" />
          <span className="text-[13px] leading-snug text-muted">
            Form review results are never shareable as achievements. There is no share card for a
            review, a rep or a session summary.
          </span>
        </p>
      </section>

      {/* Goals and units ------------------------------------------------------ */}
      <SectionDivider label="GOALS AND UNITS" />
      <section className="flex flex-col gap-4 rounded-tile border border-hair bg-surface p-5 sm:p-6">
        <div>
          <span className="label text-muted">TRAINING GOAL</span>
          <div role="radiogroup" aria-label="Training goal" className="mt-2 flex flex-wrap gap-1.5">
            {GOAL_LABELS.map((option) => {
              const active = goal === option.id;
              return (
                <button
                  key={option.id}
                  type="button"
                  role="radio"
                  aria-checked={active}
                  onClick={() => {
                    setGoal(option.id);
                    writeStoredObject(ONBOARDING_KEY, { ...readStoredObject(ONBOARDING_KEY, DEFAULT_ONBOARDING), goal: option.id });
                  }}
                  className={`label min-h-11 rounded-ctl border px-3 transition-colors ${
                    active ? 'border-accentink bg-accent text-onaccent' : 'border-hair bg-raised text-muted hover:border-muted'
                  }`}
                >
                  {option.label.toUpperCase()}
                </button>
              );
            })}
          </div>
          {goal === null ? <Caption className="mt-2">NOT SET — THE SETUP QUIZ ASKS FOR THIS.</Caption> : null}
        </div>

        <div className="border-t border-hair pt-4">
          <span className="label text-muted">WEIGHT UNITS</span>
          <div role="radiogroup" aria-label="Weight units" className="mt-2 flex gap-1.5">
            {(['kg', 'lb'] as const).map((unit) => {
              const active = units === unit;
              return (
                <button
                  key={unit}
                  type="button"
                  role="radio"
                  aria-checked={active}
                  onClick={() => setUnits(unit)}
                  className={`label min-h-11 flex-1 rounded-ctl border transition-colors ${
                    active ? 'border-accentink bg-accent text-onaccent' : 'border-hair bg-raised text-muted hover:border-muted'
                  }`}
                >
                  {unit === 'kg' ? 'KILOGRAMS' : 'POUNDS'}
                </button>
              );
            })}
          </div>
          <Caption className="mt-2">APPLIED TO WEIGHTS ON PROGRESS AND TO SETS AND ONE REP MAX IN THE LOGGER.</Caption>
        </div>
      </section>

      {/* Reminders ------------------------------------------------------------- */}
      <SectionDivider label="REMINDERS" />
      <section className="flex flex-col gap-2.5 rounded-tile border border-hair bg-surface p-5 sm:p-6">
        <Toggle
          id="rem-session"
          label="Session reminder"
          description="Nudges you on the days your plan has a session."
          checked={Boolean(reminders.sessionReminder)}
          onChange={() => toggleReminder('sessionReminder')}
        />
        <Toggle
          id="rem-rest"
          label="Rest day reminder"
          description="Confirms a rest day instead of pushing another session."
          checked={Boolean(reminders.restDayReminder)}
          onChange={() => toggleReminder('restDayReminder')}
        />
        <Toggle
          id="rem-water"
          label="Water reminder"
          description="A nudge to log a glass. The counter is shared with Home."
          checked={Boolean(reminders.waterReminder)}
          onChange={() => toggleReminder('waterReminder')}
        />
        <Toggle
          id="rem-review"
          label="Form review reminder"
          description="Reminds you to review a supported movement. Never reports a result."
          checked={Boolean(reminders.reviewReminder)}
          onChange={() => toggleReminder('reviewReminder')}
        />
      </section>

      {/* Connected devices ------------------------------------------------------ */}
      <SectionDivider label="CONNECTED DEVICES" hint="MOCK LIST" />
      <section className="flex flex-col gap-3 rounded-tile border border-hair bg-surface p-5 sm:flex-row sm:items-center sm:justify-between sm:p-6">
        <div className="min-w-0">
          <h2 className="display-mid text-xl">Apple Health, Garmin, Oura, Whoop, Fitbit</h2>
          <p className="mt-1.5 max-w-[52ch] text-[14px] leading-snug text-muted">
            Connect states are stored in this browser. No source is contacted, and no review result
            is written to any device.
          </p>
        </div>
        <Link
          to="/profile/devices"
          className="inline-flex min-h-12 shrink-0 items-center gap-2 rounded-ctl border border-hair px-5 text-[15px] font-semibold text-ink transition-colors hover:border-accentink"
        >
          Open devices
          <ArrowUpRight size={18} strokeWidth={2} aria-hidden="true" />
        </Link>
      </section>

      {/* Everyday screens ------------------------------------------------------- */}
      <SectionDivider label="YOUR SCREENS" />
      <section className="flex flex-wrap gap-2.5">
        {[
          { to: '/nutrition', label: 'Nutrition log' },
          { to: '/recovery', label: 'Recovery check' },
          { to: '/progress', label: 'Progress and history' },
          { to: '/review', label: 'Form Review history' },
          { to: '/review/report', label: 'Weekly form report' },
          { to: '/onboarding', label: 'Setup quiz' },
        ].map((item) => (
          <Link
            key={item.to}
            to={item.to}
            className="inline-flex min-h-12 items-center gap-2 rounded-ctl border border-hair px-5 text-[15px] font-semibold text-ink transition-colors hover:border-accentink"
          >
            {item.label}
            <ArrowUpRight size={16} strokeWidth={2} aria-hidden="true" />
          </Link>
        ))}
      </section>

      {/* Privacy and data ------------------------------------------------------ */}
      <SectionDivider label="PRIVACY AND DATA" />
      <section className="flex flex-col gap-4 rounded-tile border border-hair bg-surface p-5 sm:p-6">
        <p className="mono text-[13px] leading-relaxed text-ink">{PRIVACY_LINE}</p>

        <Toggle
          id="privacy-face-mask"
          label="Default privacy mode · face mask on"
          description="New reviews start with the face masked. Turning it off applies to reviews you start from now on."
          checked={faceMaskDefault}
          onChange={() => {
            const next = !faceMaskDefault;
            setFaceMaskDefault(next);
            writeStoredObject(PRIVACY_KEY, { faceMaskDefault: next });
          }}
        />

        <div className="border-t border-hair pt-4">
          <span className="label text-muted">RETENTION PERIOD</span>
          <div role="radiogroup" aria-label="Retention period" className="mt-2 grid gap-1.5 sm:grid-cols-2">
            {RETENTION_OPTIONS.map((option) => {
              const active = retention === option.id;
              return (
                <button
                  key={option.id}
                  type="button"
                  role="radio"
                  aria-checked={active}
                  onClick={() => {
                    setRetention(option.id);
                    writeStoredObject(RETENTION_KEY, { retention: option.id });
                  }}
                  className={`flex min-h-12 flex-col items-start justify-center gap-0.5 rounded-ctl border px-3 text-left transition-colors ${
                    active ? 'border-accentink bg-raised' : 'border-hair bg-raised hover:border-muted'
                  }`}
                >
                  <span className={`label ${active ? 'text-ink' : 'text-muted'}`}>{option.label}</span>
                  <span className="label text-muted">{option.detail}</span>
                </button>
              );
            })}
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2.5 border-t border-hair pt-4">
          <button
            type="button"
            onClick={exportData}
            className="inline-flex min-h-12 items-center gap-2 rounded-ctl bg-accent px-5 text-[15px] font-bold text-onaccent transition-transform duration-200 hover:-translate-y-0.5 active:translate-y-0"
          >
            <Download size={16} strokeWidth={1.75} aria-hidden="true" />
            Export my data
          </button>
          {confirmDelete ? (
            <>
              <button
                type="button"
                onClick={() => {
                  setCleared(clearStoredPreferences());
                  setRecordCount(countStoredRecords());
                  setConfirmDelete(false);
                }}
                className="inline-flex min-h-12 items-center gap-2 rounded-ctl border border-hair px-5 text-[15px] font-bold text-ink transition-colors hover:border-accentink"
              >
                <Trash2 size={16} strokeWidth={1.75} aria-hidden="true" />
                Confirm deletion
              </button>
              <button
                type="button"
                onClick={() => setConfirmDelete(false)}
                className="label min-h-12 rounded-ctl border border-hair px-4 text-ink transition-colors hover:border-accentink"
              >
                CANCEL
              </button>
            </>
          ) : (
            <button
              type="button"
              onClick={() => setConfirmDelete(true)}
              className="inline-flex min-h-12 items-center gap-2 rounded-ctl border border-hair px-5 text-[15px] font-semibold text-ink transition-colors hover:border-accentink"
            >
              <Trash2 size={16} strokeWidth={1.75} aria-hidden="true" />
              Delete my data
            </button>
          )}
          <Caption>
            {cleared === null
              ? confirmDelete
                ? 'REMOVES EVERY FORMA KEY HELD IN THIS BROWSER'
                : recordCount > 0
                  ? `EXPORT DOWNLOADS ${recordCount} RECORDS HELD IN THIS BROWSER AS JSON`
                  : 'NO RECORDS HELD HERE YET — THE EXPORT CONTAINS YOUR SETTINGS ONLY'
              : cleared > 0
                ? `DELETED ${cleared} SETTING GROUPS FROM THIS BROWSER`
                : 'NOTHING WAS STORED IN THIS BROWSER'}
          </Caption>
        </div>
      </section>

      {/* Admin -------------------------------------------------------------- */}
      <SectionDivider label="ADMIN AREA" hint="NOT IN THE MAIN NAVIGATION" />
      <section className="flex flex-col gap-3 rounded-tile border border-hair bg-raised p-5 sm:flex-row sm:items-center sm:justify-between sm:p-6">
        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-2">
            <Sticker tone="outline">INTERNAL</Sticker>
            <RegCross className="text-accentink" />
          </div>
          <h2 className="display-mid mt-2 text-xl">Reviewer mode and evaluation</h2>
          <p className="mt-1.5 max-w-[52ch] text-[14px] leading-snug text-muted">
            Blinded rep review and the evaluation overview. Ground-truth labels are hidden in the
            reviewer view.
          </p>
        </div>
        <div className="flex flex-wrap gap-2.5">
          <Link
            to="/admin/reviewer"
            className="inline-flex min-h-12 items-center gap-2 rounded-ctl bg-accent px-5 text-[15px] font-bold text-onaccent transition-transform duration-200 hover:-translate-y-0.5 active:translate-y-0"
          >
            Reviewer mode
          </Link>
          <Link
            to="/admin"
            className="inline-flex min-h-12 items-center gap-2 rounded-ctl border border-hair px-5 text-[15px] font-semibold text-ink transition-colors hover:border-accentink"
          >
            Evaluation overview
          </Link>
        </div>
      </section>

      {/* Not built yet ------------------------------------------------------ */}
      <section className="dotgrid flex flex-col gap-2 rounded-tile border border-dashed border-hair bg-surface p-5">
        <h2 className="display-mid text-lg">Not connected yet</h2>
        <ul className="flex flex-col gap-2">
          {[
            { name: 'Account and cloud sync', detail: 'Data lives in this browser only', phase: 'LATER' },
            { name: 'Live device sync', detail: 'Connect states are stored locally', phase: 'LATER' },
            { name: 'Pose estimation pipeline', detail: 'No video is analysed here', phase: 'LATER' },
          ].map((item) => (
            <li key={item.name} className="flex items-center justify-between gap-3 rounded-ctl border border-hair bg-bg px-3 py-2.5">
              <span className="text-[13px] font-semibold">{item.name}</span>
              <span className="label text-muted">{item.phase}</span>
            </li>
          ))}
        </ul>
        <Caption>NO FIGURES ARE SHOWN HERE UNTIL THE FEATURE EXISTS.</Caption>
      </section>

      <Link
        to="/"
        className="label inline-flex min-h-11 items-center gap-2 text-muted transition-colors hover:text-ink"
      >
        <ArrowLeft size={14} strokeWidth={1.75} aria-hidden="true" />
        BACK TO HOME
      </Link>
    </div>
  );
}
