import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowUpRight, Droplets, Footprints, Moon, Play } from 'lucide-react';
import { motion } from 'framer-motion';
import { Caption, ErrorState, RegCross, SectionDivider, SkeletonLoader, Sticker } from './Bits';
import { getHomeWidgets } from '../lib/data';
import { WATER_KEY, readStoredObject, writeStoredObject } from '../lib/prefs';
import { listStagger, riseItem } from '../lib/motion';
import type { ActivityDay, Readiness, StepsSummary, TodayWorkout, WaterSummary } from '../lib/types';

interface WaterStore {
  glasses: number;
}

/**
 * Home widgets: today's session, readiness, weekly activity, steps and water.
 * Readiness is labelled general wellness and states what to do today.
 */
export function HomeWidgets() {
  const [today, setToday] = useState<TodayWorkout | null>(null);
  const [readiness, setReadiness] = useState<Readiness | null>(null);
  const [activity, setActivity] = useState<ActivityDay[]>([]);
  const [steps, setSteps] = useState<StepsSummary | null>(null);
  const [water, setWater] = useState<WaterSummary | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [glasses, setGlasses] = useState(0);

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await getHomeWidgets();
      setToday(data.today);
      setReadiness(data.readiness);
      setActivity(data.activity);
      setSteps(data.steps);
      setWater(data.water);
      setGlasses(readStoredObject<WaterStore>(WATER_KEY, { glasses: 0 }).glasses);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Home widgets could not be read.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void load();
  }, []);

  const setWaterCount = (next: number) => {
    const clamped = Math.max(0, Math.min(water?.goal ?? 8, next));
    setGlasses(clamped);
    writeStoredObject(WATER_KEY, { glasses: clamped });
  };

  const maxMinutes = Math.max(1, ...activity.map((d) => d.minutes));

  if (loading) {
    return (
      <>
        <SectionDivider label="TODAY" hint="GENERAL WELLNESS" />
        <SkeletonLoader label="READING HOME WIDGETS" />
      </>
    );
  }

  if (error) {
    return (
      <>
        <SectionDivider label="TODAY" />
        <ErrorState message={error} onRetry={() => void load()} />
      </>
    );
  }

  return (
    <>
      <SectionDivider label="TODAY" hint="TRAINING AND GENERAL WELLNESS" />

      <div className="grid grid-cols-1 gap-3 lg:grid-cols-12">
        {/* Today's workout -------------------------------------------------- */}
        <motion.section
          initial={{ opacity: 0, y: 16 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.4 }}
          className="grain relative flex flex-col gap-4 overflow-hidden rounded-tile border border-hair bg-surface p-5 lg:col-span-7 lg:p-6"
        >
          <RegCross className="absolute right-4 top-4 text-accentink" />
          <div className="flex flex-wrap items-center gap-2">
            <Sticker tone="accent">TODAY</Sticker>
            <Sticker tone="muted">{today?.minutes} MIN</Sticker>
            {today?.changeNote ? <Sticker tone="outline">ADJUSTED</Sticker> : null}
          </div>

          <div>
            <h2 className="display-mid text-2xl">{today?.title}</h2>
            <p className="label mt-1.5 text-muted">{today?.focus}</p>
          </div>

          <motion.ul variants={listStagger} initial="hidden" animate="show" className="flex flex-col gap-1.5">
            {today?.blocks.map((block) => (
              <motion.li
                key={block.name}
                variants={riseItem}
                className="flex flex-wrap items-center gap-2 rounded-ctl border border-hair bg-raised px-3 py-2.5"
              >
                <span className="text-[14px] font-semibold">{block.name}</span>
                <span className="label text-muted tnum">
                  {block.sets} × {block.reps}
                </span>
                {block.supported && block.exerciseId ? (
                  <Link
                    to={`/review/upload?exercise=${block.exerciseId}`}
                    className="label ml-auto rounded-full border border-hair px-2.5 py-1 text-ink transition-colors hover:border-accentink"
                  >
                    CHECK MY FORM
                  </Link>
                ) : (
                  <span className="label ml-auto rounded-full border border-dashed border-hair px-2.5 py-1 text-muted">
                    FORM REVIEW NOT AVAILABLE
                  </span>
                )}
              </motion.li>
            ))}
          </motion.ul>

          <div className="mt-auto flex flex-wrap items-center gap-2.5 border-t border-hair pt-4">
            <Link
              to="/train/workout?routine=routine-lower"
              className="inline-flex min-h-12 items-center gap-2 rounded-ctl bg-accent px-5 text-[15px] font-bold text-onaccent transition-transform duration-200 hover:-translate-y-0.5 active:translate-y-0"
            >
              <Play size={18} strokeWidth={1.75} aria-hidden="true" />
              Start this workout
            </Link>
            <Link
              to="/train/plan"
              className="label inline-flex min-h-11 items-center gap-1.5 text-ink transition-colors hover:text-accentink"
            >
              WHY THIS SESSION
              <ArrowUpRight size={14} strokeWidth={2} aria-hidden="true" />
            </Link>
          </div>
        </motion.section>

        {/* Readiness -------------------------------------------------------- */}
        <motion.section
          initial={{ opacity: 0, y: 16 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.4, delay: 0.06 }}
          className="flex flex-col gap-4 rounded-tile border border-hair bg-surface p-5 lg:col-span-5 lg:p-6"
        >
          <div className="flex flex-wrap items-center justify-between gap-2">
            <span className="label flex items-center gap-2 text-ink">
              <Moon size={14} strokeWidth={1.75} aria-hidden="true" />
              READINESS
            </span>
            <Sticker tone="muted">GENERAL WELLNESS</Sticker>
          </div>

          <div>
            <p className="display text-[clamp(1.6rem,7vw,2.4rem)] leading-none">{readiness?.headline}</p>
            <p className="mt-3 text-[14px] leading-snug text-muted">{readiness?.reason}</p>
          </div>

          <dl className="flex flex-wrap gap-x-6 gap-y-2 border-t border-hair pt-3">
            <div>
              <dt className="label text-muted">SLEEP</dt>
              <dd className="mono text-lg tnum">{readiness?.sleepHours} h</dd>
            </div>
            <div>
              <dt className="label text-muted">SORENESS</dt>
              <dd className="mono text-lg">{readiness?.soreness}</dd>
            </div>
          </dl>

          <div className="mt-auto flex flex-wrap items-center gap-2.5 border-t border-hair pt-3">
            <Link
              to="/recovery"
              className="label inline-flex min-h-11 items-center gap-1.5 rounded-ctl border border-hair px-3 text-ink transition-colors hover:border-accentink"
            >
              OPEN RECOVERY
              <ArrowUpRight size={14} strokeWidth={2} aria-hidden="true" />
            </Link>
            <Caption>{readiness?.note}</Caption>
          </div>
        </motion.section>

        {/* Weekly activity strip -------------------------------------------- */}
        <motion.section
          initial={{ opacity: 0, y: 16 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.4, delay: 0.1 }}
          className="rounded-tile border border-hair bg-surface p-5 lg:col-span-12 lg:p-6"
        >
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="display-mid text-xl">Weekly activity</h2>
            <Caption>MINUTES LOGGED · THIS WEEK</Caption>
          </div>

          <div className="mt-4 flex items-end gap-2 sm:gap-4">
            {activity.map((day) => (
              <div key={day.label} className="flex min-w-0 flex-1 flex-col items-center gap-2">
                <span className="mono text-[12px] tnum text-muted">{day.minutes || '—'}</span>
                <div className="flex h-[72px] w-full items-end justify-center">
                  <div
                    className={`w-full max-w-[42px] rounded-t-[4px] ${
                      day.sessions > 0 ? 'bg-accent' : 'border border-dashed border-hair'
                    }`}
                    style={{ height: `${day.sessions > 0 ? Math.max(8, Math.round((day.minutes / maxMinutes) * 66)) : 6}px` }}
                    role="img"
                    aria-label={`${day.label}: ${day.sessions} sessions, ${day.minutes} minutes`}
                  />
                </div>
                <span className="label text-muted">{day.label}</span>
              </div>
            ))}
          </div>
        </motion.section>

        {/* Steps ------------------------------------------------------------- */}
        <motion.section
          initial={{ opacity: 0, y: 16 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.4, delay: 0.14 }}
          className="flex flex-col gap-3 rounded-tile border border-hair bg-surface p-5 lg:col-span-6"
        >
          <div className="flex flex-wrap items-center justify-between gap-2">
            <span className="label flex items-center gap-2 text-ink">
              <Footprints size={14} strokeWidth={1.75} aria-hidden="true" />
              STEPS
            </span>
            <Sticker tone="muted">MOCK</Sticker>
          </div>
          <div className="flex items-end gap-3">
            <span className="display text-[48px] leading-none tnum">{steps?.value.toLocaleString('en-US')}</span>
            <span className="label pb-2 text-muted tnum">OF {steps?.goal.toLocaleString('en-US')}</span>
          </div>
          <div className="h-2 w-full overflow-hidden rounded-full border border-hair bg-raised">
            <div
              className="h-full origin-left bg-accent"
              style={{ transform: `scaleX(${Math.min(1, (steps?.value ?? 0) / (steps?.goal ?? 1))})` }}
              role="img"
              aria-label={`${steps?.value} of ${steps?.goal} steps`}
            />
          </div>
          <Caption>{steps?.source}</Caption>
        </motion.section>

        {/* Water ------------------------------------------------------------- */}
        <motion.section
          initial={{ opacity: 0, y: 16 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.4, delay: 0.18 }}
          className="flex flex-col gap-3 rounded-tile border border-hair bg-surface p-5 lg:col-span-6"
        >
          <div className="flex flex-wrap items-center justify-between gap-2">
            <span className="label flex items-center gap-2 text-ink">
              <Droplets size={14} strokeWidth={1.75} aria-hidden="true" />
              WATER
            </span>
            <span className="label text-muted tnum">
              {glasses} OF {water?.goal} {water?.glassLabel}
            </span>
          </div>

          <div className="flex flex-wrap gap-1.5">
            {Array.from({ length: water?.goal ?? 8 }).map((_, i) => (
              <button
                key={i}
                type="button"
                onClick={() => setWaterCount(i + 1 === glasses ? i : i + 1)}
                aria-pressed={i < glasses}
                aria-label={`Mark ${i + 1} ${water?.glassLabel.toLowerCase()}`}
                className={`h-11 w-11 rounded-ctl border transition-colors ${
                  i < glasses ? 'border-accentink bg-accent' : 'border-hair bg-raised hover:border-muted'
                }`}
              />
            ))}
          </div>

          <div className="mt-auto flex items-center gap-2.5 border-t border-hair pt-3">
            <button
              type="button"
              onClick={() => setWaterCount(glasses - 1)}
              className="label min-h-11 rounded-ctl border border-hair px-4 text-ink transition-colors hover:border-accentink"
            >
              REMOVE ONE
            </button>
            <button
              type="button"
              onClick={() => setWaterCount(glasses + 1)}
              className="label min-h-11 rounded-ctl bg-accent px-4 text-onaccent transition-transform duration-200 hover:-translate-y-0.5 active:translate-y-0"
            >
              ADD GLASS
            </button>
            <Link
              to="/nutrition"
              className="label inline-flex min-h-11 items-center gap-1.5 text-ink transition-colors hover:text-accentink"
            >
              NUTRITION LOG
              <ArrowUpRight size={14} strokeWidth={2} aria-hidden="true" />
            </Link>
          </div>
        </motion.section>
      </div>
    </>
  );
}
