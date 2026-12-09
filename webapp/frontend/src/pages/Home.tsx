import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { motion, useReducedMotion } from 'framer-motion';
import { ArrowUpRight, Camera, Upload } from 'lucide-react';
import { Marquee } from '../components/Marquee';
import { HomeWidgets } from '../components/HomeWidgets';
import { CountUp, Reveal } from '../components/Motion';
import { Caption, CropMarks, ErrorState, RegCross, SectionDivider, SkeletonLoader, Sticker } from '../components/Bits';
import { ModelImage } from '../components/ModelImage';
import { PrototypeNote } from '../components/PrototypeNote';
import { SkeletonFigure } from '../components/SkeletonFigure';
import { POSES, NEUTRAL_POSE, type ExerciseId } from '../lib/poses';
import { RISE_EASE } from '../lib/motion';
import { EXERCISES } from '../lib/exercises';
import { getProgressEvents, getSessions } from '../lib/data';
import { formatStamp, isWithinDays } from '../lib/format';
import type { ProgressEvent, Session } from '../lib/types';

const TICKER = [
  'RESEARCH PROTOTYPE',
  'NINE SUPPORTED MOVEMENTS',
  '2D POSE ONLY',
  'COUNTS, NOT SCORES',
  'NOT MEDICAL ADVICE',
  '17 KEYPOINTS',
  'FLAGGED FOR REVIEW, NEVER SCORED',
];

const UPCOMING = [
  { name: 'Looping exercise clips', phase: 'LATER', detail: 'Library slots show a diagram today' },
  { name: 'Live camera scoring', phase: 'LATER', detail: 'Capture preview exists; no reps are counted' },
  { name: 'Account and cloud sync', phase: 'LATER', detail: 'Everything is held in this browser' },
  { name: 'Barcode product lookup', phase: 'LATER', detail: 'Nutrition scans are mocked' },
  { name: 'Device sync', phase: 'LATER', detail: 'Connect states are stored locally' },
];

export default function Home() {
  const [sessions, setSessions] = useState<Session[]>([]);
  const [events, setEvents] = useState<ProgressEvent[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const reduce = useReducedMotion();

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      const [s, e] = await Promise.all([getSessions(), getProgressEvents()]);
      setSessions(s);
      setEvents(e);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Mock data could not be read.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void load();
  }, []);

  const now = new Date('2026-12-06T12:00:00Z');
  const weekSessions = sessions.filter((s) => isWithinDays(s.capturedAt, 7, now));
  const weekReps = weekSessions.reduce((sum, s) => sum + s.counts.total, 0);
  const weekFlagged = weekSessions.reduce((sum, s) => sum + s.counts.flagged, 0);

  const fade = reduce
    ? {}
    : { initial: { opacity: 0, y: 18 }, animate: { opacity: 1, y: 0 }, transition: { duration: 0.44, ease: RISE_EASE } };

  return (
    <div className="flex flex-col gap-5">
      {/* Hero ---------------------------------------------------------------- */}
      <motion.section
        {...fade}
        transition={{ duration: 0.45, ease: 'easeOut' }}
        className="grain relative overflow-hidden rounded-tile border border-hair bg-surface"
      >
        <CropMarks />
        <div className="grid gap-0 lg:grid-cols-12">
          <div className="relative z-10 col-span-12 flex flex-col justify-between gap-6 p-5 sm:p-7 lg:col-span-7 lg:p-9">
            <div className="flex flex-wrap items-center gap-2">
              <Sticker tone="accent">PHASE 1 · FORM REVIEW</Sticker>
              <Sticker tone="muted">VIDEO UPLOAD · GPU SERVICE</Sticker>
            </div>

            <div>
              <h1 className="display text-[clamp(3.1rem,13vw,6.6rem)]">
                <span className="block">Form</span>
                <span className="outline-type block">Review</span>
              </h1>
              <p className="mt-4 max-w-[46ch] text-[15px] leading-relaxed text-muted">
                Film one of nine movements, set the camera, and read back exact counts — matched
                reps, reps flagged for review, and reps not scored with the reason why. No scores,
                no verdicts, no guesses about how you feel.
              </p>
            </div>

            <div className="flex flex-wrap items-center gap-2.5">
              <Link
                to="/review"
                className="group inline-flex min-h-12 items-center gap-2 rounded-ctl bg-accent px-5 text-[15px] font-bold text-onaccent transition-transform duration-200 hover:-translate-y-0.5 active:translate-y-0 active:scale-[0.98]"
              >
                Open Form Review
                <ArrowUpRight
                  size={18}
                  strokeWidth={2}
                  aria-hidden="true"
                  className="transition-transform duration-200 group-hover:translate-x-0.5 group-hover:-translate-y-0.5"
                />
              </Link>
              <Link
                to="/review/upload"
                className="group inline-flex min-h-12 items-center gap-2 rounded-ctl border border-hair px-5 text-[15px] font-semibold text-ink transition-[border-color,transform] duration-200 hover:-translate-y-0.5 hover:border-accentink active:translate-y-0"
              >
                <Upload
                  size={18}
                  strokeWidth={1.75}
                  aria-hidden="true"
                  className="transition-transform duration-200 group-hover:-translate-y-0.5"
                />
                Upload a video
              </Link>
            </div>

            <Caption>FIG. 01 — 17 KEYPOINTS · 2D POSE · NO SCORES</Caption>
          </div>

          {/* Art slot: athlete cut over a lime circle, bleeding off the edge. */}
          <div className="relative col-span-12 min-h-[300px] overflow-hidden lg:col-span-5 lg:min-h-[460px]">
            <span
              aria-hidden="true"
              className="absolute left-1/2 top-1/2 h-[280px] w-[280px] -translate-x-1/2 -translate-y-[46%] rounded-full bg-accent sm:h-[340px] sm:w-[340px]"
            />
            <span
              aria-hidden="true"
              className="halftone absolute bottom-0 right-0 h-40 w-40 text-accentink opacity-40"
            />
            <ModelImage
              src="/assets/model-01.png"
              slotLabel="MODEL-01"
              alt="Athlete performing a barbell curl, studio rim light"
              pose={POSES.barbell_curl}
              className="absolute inset-0 h-full w-full p-4"
            />
            <SkeletonFigure
              pose={POSES.barbell_curl}
              className="absolute bottom-6 left-4 h-24 w-24 text-ink opacity-70"
              strokeWidth={1.6}
              pointRadius={2}
            />
            <span className="label absolute right-3 top-4 rounded-full bg-onaccent px-2 py-1 text-accent">
              MODEL-01.PNG
            </span>
            <RegCross className="absolute right-4 bottom-4 text-ink" />
          </div>
        </div>
      </motion.section>

      {/* Ticker (Home only) --------------------------------------------------- */}
      <Marquee items={TICKER} />

      {/* Home widgets --------------------------------------------------------- */}
      <HomeWidgets />

      {/* Bento ---------------------------------------------------------------- */}
      <SectionDivider label="PHASE 1 SURFACES" hint="FORM REVIEW IS THE BUILT FEATURE" />

      <div className="grid grid-cols-1 gap-3 lg:grid-cols-12">
        {/* Entry */}
        <motion.section
          {...fade}
          transition={{ duration: 0.4, delay: 0.05 }}
          className="relative flex flex-col gap-4 rounded-tile border border-hair bg-surface p-5 lg:col-span-7 lg:p-6"
        >
          <div className="flex items-start justify-between gap-3">
            <div>
              <h2 className="display-mid text-2xl sm:text-3xl">Two ways in</h2>
              <Caption className="mt-1.5">UPLOAD GOES TO THE REVIEW SERVICE · LIVE CAMERA IS A PREVIEW ONLY</Caption>
            </div>
            <RegCross className="mt-1 shrink-0 text-accentink" />
          </div>

          <div className="grid gap-2.5 sm:grid-cols-2">
            <Link
              to="/review/upload"
              className="group flex min-h-[132px] flex-col justify-between rounded-ctl border border-hair bg-raised p-4 transition-[border-color,transform] duration-200 hover:-translate-y-0.5 hover:border-accentink active:translate-y-0 active:scale-[0.99]"
            >
              <span className="flex h-10 w-10 items-center justify-center rounded-ctl bg-accent text-onaccent">
                <Upload size={20} strokeWidth={1.75} aria-hidden="true" />
              </span>
              <span>
                <span className="display-mid block text-lg">Upload a video</span>
                <span className="label mt-1 block text-muted">CHOOSE MOVEMENT · PICK CLIP · FACE MASK</span>
              </span>
            </Link>
            <Link
              to="/review/live"
              className="group relative flex min-h-[132px] flex-col justify-between rounded-ctl border border-dashed border-hair bg-surface p-4 transition-[border-color,transform] duration-200 hover:-translate-y-0.5 hover:border-muted active:translate-y-0 active:scale-[0.99]"
            >
              <span className="flex h-10 w-10 items-center justify-center rounded-ctl border border-hair text-ink">
                <Camera size={20} strokeWidth={1.75} aria-hidden="true" />
              </span>
              <span>
                <span className="display-mid block text-lg">Live camera</span>
                <span className="label mt-1 block text-muted">PHASE 2 · PREVIEW ONLY</span>
              </span>
              <Sticker className="absolute right-3 top-3" tone="muted">
                NOT BUILT
              </Sticker>
            </Link>
          </div>

          <PrototypeNote />
        </motion.section>

        {/* Recent mock sessions */}
        <motion.section
          {...fade}
          transition={{ duration: 0.4, delay: 0.1 }}
          className="flex flex-col gap-3 rounded-tile border border-hair bg-surface p-5 lg:col-span-5"
        >
          <div className="flex items-center justify-between gap-2">
            <h2 className="display-mid text-xl">Recent reviews</h2>
            <Sticker tone="muted">MOCK</Sticker>
          </div>

          {loading ? (
            <SkeletonLoader label="READING MOCK SESSIONS" />
          ) : error ? (
            <ErrorState message={error} onRetry={() => void load()} />
          ) : (
            <ul className="flex flex-col gap-2">
              {sessions.slice(0, 3).map((s) => (
                <li key={s.id}>
                  <Link
                    to="/review"
                    className="group flex items-center gap-3 rounded-ctl border border-hair bg-raised px-3 py-3 transition-[border-color,transform] duration-200 hover:translate-x-1 hover:border-accentink active:scale-[0.99]"
                  >
                    <SkeletonFigure
                      pose={POSES[s.exercise]}
                      detail="major"
                      className="h-9 w-9 shrink-0 text-accentink"
                      strokeWidth={2.4}
                      pointRadius={3}
                      label={`${s.title} diagram`}
                    />
                    <span className="min-w-0 flex-1">
                      <span className="block truncate text-sm font-semibold">{s.title}</span>
                      <span className="label block text-muted">{formatStamp(s.capturedAt)}</span>
                    </span>
                    <span className="mono shrink-0 text-right text-sm tnum">
                      {s.counts.total}
                      <span className="label block text-muted">REPS</span>
                    </span>
                  </Link>
                </li>
              ))}
            </ul>
          )}

          <Link
            to="/review"
            className="group label mt-auto inline-flex min-h-11 items-center gap-2 text-ink transition-colors hover:text-accentink"
          >
            OPEN THE REVIEW HUB
            <ArrowUpRight
              size={14}
              strokeWidth={2}
              aria-hidden="true"
              className="transition-transform duration-200 group-hover:translate-x-0.5 group-hover:-translate-y-0.5"
            />
          </Link>
        </motion.section>
      </div>

      <Reveal>
        <div className="grid grid-cols-1 gap-3 lg:grid-cols-12">
          {/* Week summary derived from mock sessions */}
        <motion.section
          {...fade}
          transition={{ duration: 0.4, delay: 0.12 }}
          className="flex flex-col gap-4 rounded-tile border border-hair bg-surface p-5 lg:col-span-5"
        >
          <div className="flex items-center justify-between gap-2">
            <h2 className="display-mid text-xl">Last 7 days</h2>
            <Sticker tone="muted">DEMO DATA</Sticker>
          </div>

          {loading ? (
            <SkeletonLoader label="COUNTING MOCK REPS" />
          ) : (
            <>
              <div className="flex items-end gap-4">
                <CountUp value={weekReps} className="display text-[64px] leading-none" />
                <span className="label pb-2 text-muted">REPS COUNTED</span>
              </div>
              <ul className="flex flex-col gap-1.5 border-t border-hair pt-3">
                <li className="flex items-baseline justify-between gap-3">
                  <span className="label text-muted">SESSIONS</span>
                  <span className="mono text-sm tnum">{weekSessions.length}</span>
                </li>
                <li className="flex items-baseline justify-between gap-3">
                  <span className="label text-muted">FLAGGED FOR REVIEW</span>
                  <CountUp value={weekFlagged} className="mono text-sm" />
                </li>
                <li className="flex items-baseline justify-between gap-3">
                  <span className="label text-muted">EXERCISES COVERED</span>
                  <span className="mono text-sm tnum">
                    {new Set(weekSessions.map((s) => s.exercise)).size} / {EXERCISES.length}
                  </span>
                </li>
              </ul>
              <Caption>EVERY FIGURE ABOVE IS COMPUTED FROM THE TYPED MOCK SESSIONS.</Caption>
            </>
          )}
        </motion.section>

        {/* Activity log */}
        <motion.section
          {...fade}
          transition={{ duration: 0.4, delay: 0.14 }}
          className="flex flex-col gap-3 rounded-tile border border-hair bg-surface p-5 lg:col-span-4"
        >
          <h2 className="display-mid text-xl">Activity log</h2>
          {loading ? (
            <SkeletonLoader label="READING EVENTS" />
          ) : (
            <ul className="flex flex-col gap-2.5">
              {events.slice(0, 4).map((e) => (
                <li key={e.id} className="flex gap-3">
                  <span aria-hidden="true" className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-accentink" />
                  <span className="min-w-0">
                    <span className="block text-[13px] leading-snug">{e.label}</span>
                    <span className="label block text-muted">{formatStamp(e.at)}</span>
                  </span>
                </li>
              ))}
            </ul>
          )}
        </motion.section>

        {/* Upcoming, clearly not connected */}
        <motion.section
          {...fade}
          transition={{ duration: 0.4, delay: 0.16 }}
          className="dotgrid flex flex-col gap-3 rounded-tile border border-dashed border-hair bg-surface p-5 lg:col-span-3"
        >
          <div className="flex items-center justify-between gap-2">
            <h2 className="display-mid text-xl">Not connected</h2>
            <SkeletonFigure
              pose={NEUTRAL_POSE}
              className="h-8 w-8 text-muted"
              strokeWidth={2}
              pointRadius={2.4}
            />
          </div>
          <ul className="flex flex-col gap-2">
            {UPCOMING.map((item) => (
              <li key={item.name} className="rounded-ctl border border-hair bg-bg/60 px-3 py-2">
                <span className="flex items-center justify-between gap-2">
                  <span className="text-[13px] font-semibold">{item.name}</span>
                  <span className="label text-muted">{item.phase}</span>
                </span>
                <span className="label mt-0.5 block text-muted">{item.detail}</span>
              </li>
            ))}
          </ul>
          <Caption>NOTHING ON THIS LIST IS BUILT. NO FIGURES ARE SHOWN FOR IT.</Caption>
        </motion.section>
        </div>
      </Reveal>

      {/* Supported movements + art plate ------------------------------------- */}
      <Reveal>
        <SectionDivider label="SUPPORTED MOVEMENTS" hint="EXACTLY NINE" />
      </Reveal>

      <div className="grid grid-cols-1 gap-3 lg:grid-cols-12">
        <motion.section
          {...fade}
          transition={{ duration: 0.4, delay: 0.18 }}
          className="rounded-tile border border-hair bg-surface p-5 lg:col-span-8"
        >
          <p className="text-[15px] leading-relaxed text-muted">
            Form review supports these nine movements and nothing else. Anything else you train will
            be listed in the exercise library later, tagged “form review not available”.
          </p>
          <ul className="mt-4 grid grid-cols-2 gap-2 sm:grid-cols-3">
            {EXERCISES.map((ex, i) => (
              <li
                key={ex.id}
                className="flex items-center gap-2.5 rounded-ctl border border-hair bg-raised px-3 py-2.5 transition-colors duration-200 hover:border-muted"
              >
                <span className="label tnum text-muted">{String(i + 1).padStart(2, '0')}</span>
                <SkeletonFigure
                  pose={POSES[ex.id as ExerciseId]}
                  detail="major"
                  className="h-9 w-9 shrink-0 text-accentink"
                  strokeWidth={2.4}
                  pointRadius={3}
                  label={`${ex.name} diagram`}
                />
                <span className="truncate text-[13px] font-semibold">{ex.name}</span>
              </li>
            ))}
          </ul>
        </motion.section>

        <motion.section
          {...fade}
          transition={{ duration: 0.4, delay: 0.2 }}
          className="grain relative overflow-hidden rounded-tile border border-hair bg-surface lg:col-span-4"
        >
          <span
            aria-hidden="true"
            className="absolute -left-10 -top-10 h-48 w-48 rotate-12 bg-accent"
          />
          <ModelImage
            src="/assets/model-02.png"
            slotLabel="MODEL-02"
            alt="Athlete finishing a deadlift, studio rim light"
            pose={POSES.deadlift}
            className="relative h-[260px] w-full p-3"
          />
          <div className="relative flex items-center justify-between gap-2 border-t border-hair px-4 py-3">
            <span className="display-mid text-base">Counts, not scores</span>
            <Sticker tone="muted">MODEL-02</Sticker>
          </div>
        </motion.section>
      </div>
    </div>
  );
}
