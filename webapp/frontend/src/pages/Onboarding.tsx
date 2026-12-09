import { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { ArrowLeft, ArrowRight, Check, Dumbbell, ScanLine } from 'lucide-react';
import { motion } from 'framer-motion';
import { Caption, RegCross, Sticker } from '../components/Bits';
import { PrototypeNote } from '../components/PrototypeNote';
import { getOnboardingOptions } from '../lib/data';
import { ONBOARDING_KEY, readStoredObject, writeStoredObject } from '../lib/prefs';
import { DEFAULT_ONBOARDING } from '../lib/mock';
import { EASE, DUR } from '../lib/motion';
import type { EquipmentProfile, Experience, Goal, OnboardingAnswers } from '../lib/types';
import type { EquipmentItem, WorkAroundArea } from '../lib/types';

const STEPS = ['Goal', 'Experience', 'Equipment', 'Schedule', 'Work-arounds'] as const;

function useOptions() {
  const [options, setOptions] = useState<{
    equipment: EquipmentItem[];
    workArounds: WorkAroundArea[];
    goals: Array<{ id: Goal; label: string; detail: string }>;
    experience: Array<{ id: Experience; label: string; detail: string }>;
  } | null>(null);

  useEffect(() => {
    void getOnboardingOptions().then(setOptions);
  }, []);

  return options;
}

/**
 * Onboarding quiz. Ends on a first workout or a first Form Review — never a
 * feature tour.
 */
export default function Onboarding() {
  const navigate = useNavigate();
  const options = useOptions();
  const [step, setStep] = useState(0);
  const [answers, setAnswers] = useState<OnboardingAnswers>(() =>
    readStoredObject(ONBOARDING_KEY, DEFAULT_ONBOARDING),
  );
  const [finished, setFinished] = useState(false);

  const update = (patch: Partial<OnboardingAnswers>) => {
    setAnswers((prev) => {
      const next = { ...prev, ...patch };
      writeStoredObject(ONBOARDING_KEY, next);
      return next;
    });
  };

  const toggleIn = (field: 'equipment' | 'workArounds', id: string) => {
    const list = answers[field];
    update({
      [field]: list.includes(id) ? list.filter((v) => v !== id) : [...list, id],
    } as Partial<OnboardingAnswers>);
  };

  const profile: EquipmentProfile = answers.equipmentProfile ?? 'commercial_gym';
  const equipmentForProfile = (options?.equipment ?? []).filter((item) => item.profiles.includes(profile));

  const finish = () => {
    update({ completedAt: new Date().toISOString() });
    setFinished(true);
  };

  return (
    <div className="flex flex-col gap-5">
      <header className="relative">
        <div className="flex flex-wrap items-center gap-2">
          <Sticker tone="accent">SETUP</Sticker>
          <Sticker tone="muted">TYPED MOCK DATA</Sticker>
        </div>
        <h1 className="display mt-4 text-[clamp(2.2rem,9vw,4.2rem)]">
          {finished ? (
            <>
              You&rsquo;re <span className="outline-type">set</span>
            </>
          ) : (
            <>
              Set up <span className="outline-type">your plan</span>
            </>
          )}
        </h1>
      </header>

      {finished ? (
        <section className="grain relative overflow-hidden rounded-tile border border-hair bg-surface p-5 sm:p-7">
          <RegCross className="absolute right-4 top-4 text-accentink" />
          <p className="max-w-[54ch] text-[15px] leading-relaxed text-muted">
            Your answers are stored in this browser. Start with a session, or run a Form Review on
            one of the nine supported movements.
          </p>
          <div className="mt-5 flex flex-wrap gap-2.5">
            <Link
              to="/train/workout"
              className="inline-flex min-h-12 items-center gap-2 rounded-ctl bg-accent px-5 text-[15px] font-bold text-onaccent transition-transform duration-200 hover:-translate-y-0.5 active:translate-y-0"
            >
              <Dumbbell size={18} strokeWidth={1.75} aria-hidden="true" />
              Start your first workout
            </Link>
            <Link
              to="/review/upload"
              className="inline-flex min-h-12 items-center gap-2 rounded-ctl border border-hair px-5 text-[15px] font-semibold text-ink transition-colors hover:border-accentink"
            >
              <ScanLine size={18} strokeWidth={1.75} aria-hidden="true" />
              Run your first Form Review
            </Link>
            <button
              type="button"
              onClick={() => {
                setFinished(false);
                setStep(0);
              }}
              className="label inline-flex min-h-12 items-center rounded-ctl border border-hair px-5 text-ink transition-colors hover:border-accentink"
            >
              EDIT ANSWERS
            </button>
          </div>
          <PrototypeNote className="mt-5" />
        </section>
      ) : (
        <section className="flex flex-col gap-4 rounded-tile border border-hair bg-surface p-5 sm:p-6">
          {/* Progress + back ----------------------------------------------- */}
          <div className="flex flex-wrap items-center justify-between gap-3">
            <span className="label text-ink tnum">
              STEP {String(step + 1).padStart(2, '0')} / {String(STEPS.length).padStart(2, '0')} ·{' '}
              {STEPS[step].toUpperCase()}
            </span>
            <button
              type="button"
              onClick={() => (step === 0 ? navigate('/profile') : setStep((s) => s - 1))}
              className="label inline-flex min-h-11 items-center gap-2 rounded-ctl border border-hair px-3 text-ink transition-colors hover:border-accentink"
            >
              <ArrowLeft size={14} strokeWidth={1.75} aria-hidden="true" />
              {step === 0 ? 'EXIT' : 'BACK'}
            </button>
          </div>

          <div className="flex gap-1.5" role="img" aria-label={`Step ${step + 1} of ${STEPS.length}`}>
            {STEPS.map((label, i) => (
              <span
                key={label}
                aria-hidden="true"
                className={`h-1.5 flex-1 rounded-full ${i <= step ? 'bg-accent' : 'border border-dashed border-hair'}`}
              />
            ))}
          </div>

          <motion.div
            key={step}
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: DUR.slow, ease: EASE }}
            className="flex flex-col gap-4"
          >
            {/* Goal ---------------------------------------------------------- */}
            {step === 0 ? (
              <>
                <h2 className="display-mid text-xl">What are you training for?</h2>
                <div className="grid gap-2 sm:grid-cols-2">
                  {(options?.goals ?? []).map((goal) => {
                    const active = answers.goal === goal.id;
                    return (
                      <button
                        key={goal.id}
                        type="button"
                        role="radio"
                        aria-checked={active}
                        onClick={() => update({ goal: goal.id })}
                        className={`flex min-h-[92px] flex-col items-start gap-1.5 rounded-ctl border p-4 text-left transition-[border-color,background-color,transform] duration-200 active:scale-[0.98] ${
                          active ? 'border-accentink bg-raised' : 'border-hair bg-raised hover:border-muted'
                        }`}
                      >
                        <span className="flex items-center gap-2">
                          {active ? <Check size={16} strokeWidth={2.5} className="text-accentink" aria-hidden="true" /> : null}
                          <span className="text-[15px] font-semibold">{goal.label}</span>
                        </span>
                        <span className="label text-muted">{goal.detail}</span>
                      </button>
                    );
                  })}
                </div>
              </>
            ) : null}

            {/* Experience ---------------------------------------------------- */}
            {step === 1 ? (
              <>
                <h2 className="display-mid text-xl">Where are you starting from?</h2>
                <div className="grid gap-2 sm:grid-cols-2">
                  {(options?.experience ?? []).map((level) => {
                    const active = answers.experience === level.id;
                    return (
                      <button
                        key={level.id}
                        type="button"
                        role="radio"
                        aria-checked={active}
                        onClick={() => update({ experience: level.id })}
                        className={`flex min-h-[92px] flex-col items-start gap-1.5 rounded-ctl border p-4 text-left transition-[border-color,background-color,transform] duration-200 active:scale-[0.98] ${
                          active ? 'border-accentink bg-raised' : 'border-hair bg-raised hover:border-muted'
                      }`}
                    >
                      <span className="flex items-center gap-2">
                        {active ? <Check size={16} strokeWidth={2.5} className="text-accentink" aria-hidden="true" /> : null}
                        <span className="text-[15px] font-semibold">{level.label}</span>
                      </span>
                      <span className="label text-muted">{level.detail}</span>
                    </button>
                    );
                  })}
                </div>
              </>
            ) : null}

            {/* Equipment ----------------------------------------------------- */}
            {step === 2 ? (
              <>
                <h2 className="display-mid text-xl">What can you train with?</h2>

                <div role="radiogroup" aria-label="Equipment profile" className="flex gap-1.5">
                  {(['home_gym', 'commercial_gym'] as const).map((value) => {
                    const active = profile === value;
                    return (
                      <button
                        key={value}
                        type="button"
                        role="radio"
                        aria-checked={active}
                        onClick={() => update({ equipmentProfile: value })}
                        className={`label min-h-11 flex-1 rounded-ctl border transition-colors ${
                          active ? 'border-accentink bg-accent text-onaccent' : 'border-hair bg-raised text-muted hover:border-muted'
                        }`}
                      >
                        {value === 'home_gym' ? 'HOME GYM' : 'COMMERCIAL GYM'}
                      </button>
                    );
                  })}
                </div>

                <div className="grid gap-1.5 sm:grid-cols-2">
                  {equipmentForProfile.map((item) => {
                    const active = answers.equipment.includes(item.id);
                    return (
                      <button
                        key={item.id}
                        type="button"
                        role="checkbox"
                        aria-checked={active}
                        onClick={() => toggleIn('equipment', item.id)}
                        className={`flex min-h-11 items-center gap-2.5 rounded-ctl border px-3 text-left transition-colors ${
                          active ? 'border-accentink bg-raised' : 'border-hair bg-raised hover:border-muted'
                        }`}
                      >
                        <span
                          aria-hidden="true"
                          className={`flex h-5 w-5 items-center justify-center rounded-[6px] border ${
                            active ? 'border-onaccent bg-accent text-onaccent' : 'border-muted'
                          }`}
                        >
                          {active ? <Check size={13} strokeWidth={3} /> : null}
                        </span>
                        <span className="text-[14px]">{item.label}</span>
                      </button>
                    );
                  })}
                </div>
                <Caption>THE PROFILE SWITCHES AGAIN IN PROFILE AND ON THE WORKOUT START SCREEN.</Caption>
              </>
            ) : null}

            {/* Schedule ------------------------------------------------------ */}
            {step === 3 ? (
              <>
                <h2 className="display-mid text-xl">How often can you train?</h2>

                <div className="flex flex-col gap-2">
                  <label htmlFor="days" className="label text-muted">
                    SESSIONS PER WEEK · {answers.daysPerWeek}
                  </label>
                  <input
                    id="days"
                    type="range"
                    min={2}
                    max={5}
                    step={1}
                    value={answers.daysPerWeek}
                    onChange={(e) => update({ daysPerWeek: Number(e.target.value) })}
                    className="h-11 w-full accent-accent"
                  />
                  <div className="flex justify-between">
                    {[2, 3, 4, 5].map((n) => (
                      <span key={n} className={`label tnum ${answers.daysPerWeek === n ? 'text-accentink' : 'text-muted'}`}>
                        {n}
                      </span>
                    ))}
                  </div>
                </div>

                <div className="flex flex-col gap-2 border-t border-hair pt-4">
                  <label htmlFor="minutes" className="label text-muted">
                    MINUTES PER SESSION · {answers.sessionMinutes}
                  </label>
                  <input
                    id="minutes"
                    type="range"
                    min={20}
                    max={75}
                    step={5}
                    value={answers.sessionMinutes}
                    onChange={(e) => update({ sessionMinutes: Number(e.target.value) })}
                    className="h-11 w-full accent-accent"
                  />
                  <div className="flex justify-between">
                    {[20, 35, 50, 65, 75].map((n) => (
                      <span key={n} className={`label tnum ${answers.sessionMinutes === n ? 'text-accentink' : 'text-muted'}`}>
                        {n}
                      </span>
                    ))}
                  </div>
                </div>
              </>
            ) : null}

            {/* Work-arounds ------------------------------------------------------ */}
            {step === 4 ? (
              <>
                <h2 className="display-mid text-xl">Anything we should work around?</h2>
                <p className="text-[14px] leading-snug text-muted">
                  Optional. This changes exercise selection only — it is not medical advice and
                  never changes what Form Review reports.
                </p>
                <div className="grid gap-1.5 sm:grid-cols-2">
                  {(options?.workArounds ?? []).map((area) => {
                    const active = answers.workArounds.includes(area.id);
                    return (
                      <button
                        key={area.id}
                        type="button"
                        role="checkbox"
                        aria-checked={active}
                        onClick={() => toggleIn('workArounds', area.id)}
                        className={`flex min-h-11 flex-col items-start gap-0.5 rounded-ctl border px-3 py-2 text-left transition-colors ${
                          active ? 'border-accentink bg-raised' : 'border-hair bg-raised hover:border-muted'
                        }`}
                      >
                        <span className="text-[14px] font-semibold">{area.label}</span>
                        <span className="label text-muted">{area.note}</span>
                      </button>
                    );
                  })}
                </div>
                {answers.workArounds.length === 0 ? <Caption>NOTHING SELECTED — THAT IS A VALID ANSWER.</Caption> : null}
              </>
            ) : null}
          </motion.div>

          <div className="flex items-center justify-between gap-3 border-t border-hair pt-4">
            <Caption>
              {step === STEPS.length - 1 ? 'LAST STEP' : 'ANSWERS ARE SAVED AS YOU GO'}
            </Caption>
            <button
              type="button"
              onClick={() => (step === STEPS.length - 1 ? finish() : setStep((s) => s + 1))}
              className="inline-flex min-h-12 items-center gap-2 rounded-ctl bg-accent px-5 text-[15px] font-bold text-onaccent transition-transform duration-200 hover:-translate-y-0.5 active:translate-y-0"
            >
              {step === STEPS.length - 1 ? 'Finish' : 'Continue'}
              <ArrowRight size={18} strokeWidth={2} aria-hidden="true" />
            </button>
          </div>
        </section>
      )}
    </div>
  );
}
