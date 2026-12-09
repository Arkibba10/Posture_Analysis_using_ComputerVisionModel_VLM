import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowUpRight, Camera, Upload, Video } from 'lucide-react';
import { Caption, CropMarks, ErrorState, RegCross, SectionDivider, SkeletonLoader, Sticker } from '../components/Bits';
import { PrototypeNote } from '../components/PrototypeNote';
import { EXERCISES } from '../lib/exercises';
import { formatStamp } from '../lib/format';
import { getHealth, listSamples, listSessions, type ApiHealth, type ApiSample, type ApiSessionListItem } from '../lib/api';

type LoadState = 'loading' | 'ready' | 'error';

export default function Review() {
  const [health, setHealth] = useState<ApiHealth | null>(null);
  const [samples, setSamples] = useState<ApiSample[]>([]);
  const [sessions, setSessions] = useState<ApiSessionListItem[]>([]);
  const [state, setState] = useState<LoadState>('loading');
  const [error, setError] = useState<string | null>(null);

  const pull = () => Promise.all([getHealth(), listSamples(), listSessions(12)]);

  useEffect(() => {
    let cancelled = false;
    pull()
      .then(([h, s, j]) => {
        if (cancelled) return;
        setHealth(h);
        setSamples(s);
        setSessions(j);
        setError(null);
        setState('ready');
      })
      .catch((err) => {
        if (cancelled) return;
        setError(err instanceof Error ? err.message : 'The review service could not be read.');
        setState('error');
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const load = () => {
    setState('loading');
    setError(null);
    void pull()
      .then(([h, s, j]) => {
        setHealth(h);
        setSamples(s);
        setSessions(j);
        setState('ready');
      })
      .catch((err) => {
        setError(err instanceof Error ? err.message : 'The review service could not be read.');
        setState('error');
      });
  };

  return (
    <div className="flex flex-col gap-5">
      {/* Hero ---------------------------------------------------------------- */}
      <section className="grain relative overflow-hidden rounded-tile border border-hair bg-surface">
        <CropMarks />
        <div className="relative z-10 flex flex-col gap-6 p-5 sm:p-7">
          <div className="flex flex-wrap items-center gap-2">
            <Sticker tone="accent">FORM REVIEW</Sticker>
            <Sticker tone="muted">VIDEO UPLOAD · GPU SERVICE</Sticker>
            {health ? (
              <Sticker tone="muted">{health.mode === 'replay' ? 'REPLAY MODE' : 'REAL MODE'}</Sticker>
            ) : null}
          </div>

          <div>
            <h1 className="display text-[clamp(2.8rem,12vw,5.4rem)]">
              <span className="block">Form</span>
              <span className="outline-type block">Review</span>
            </h1>
            <p className="mt-4 max-w-[58ch] text-[15px] leading-relaxed text-muted">
              Upload one clip of a supported movement. The service estimates 2D pose, scores each
              repetition against a good-form reference, and returns counts with the feedback that
              survived validation. The browser never runs the model.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2.5">
            <Link
              to="/review/upload"
              className="group inline-flex min-h-12 items-center gap-2 rounded-ctl bg-accent px-5 text-[15px] font-bold text-onaccent transition-transform duration-200 hover:-translate-y-0.5 active:translate-y-0 active:scale-[0.98]"
            >
              <Upload size={18} strokeWidth={1.75} aria-hidden="true" />
              Upload a video
            </Link>
            <Link
              to="/review/live"
              className="group inline-flex min-h-12 items-center gap-2 rounded-ctl border border-hair px-5 text-[15px] font-semibold text-ink transition-[border-color,transform] duration-200 hover:-translate-y-0.5 hover:border-accentink active:translate-y-0"
            >
              <Camera size={18} strokeWidth={1.75} aria-hidden="true" />
              Live camera
            </Link>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <RegCross className="text-accentink" />
            <Caption>UPLOAD IS THE BUILT PATH · LIVE CAMERA IS A PREVIEW ONLY</Caption>
          </div>
        </div>
      </section>

      {state === 'error' ? (
        <ErrorState message={error ?? 'Unknown error.'} onRetry={load} />
      ) : null}

      {health?.mode === 'replay' ? (
        <section className="rounded-tile border border-accentink/60 bg-raised p-4">
          <p className="label text-accentink">REPLAY MODE</p>
          <p className="mt-1 max-w-[70ch] text-[13px] leading-snug text-muted">{health.note}</p>
        </section>
      ) : null}

      <PrototypeNote />

      {/* Recorded sessions -------------------------------------------------- */}
      <SectionDivider label="RECORDED SESSIONS" hint="PRODUCED BY THIS PIPELINE" />
      {state === 'loading' ? (
        <SkeletonLoader label="READING RECORDED SESSIONS" />
      ) : samples.length === 0 ? (
        <section className="rounded-tile border border-dashed border-hair bg-surface p-5">
          <p className="text-[14px] leading-snug text-muted">
            No recorded session folders were found. Upload a clip, or run the pipeline once to create
            a session under <span className="mono">work/live_sessions</span>.
          </p>
        </section>
      ) : (
        <ul className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {samples.map((sample) => (
            <li key={sample.id}>
              <Link
                to={`/review/sample/${encodeURIComponent(sample.id)}`}
                className="group flex h-full flex-col gap-3 rounded-tile border border-hair bg-surface p-4 transition-[border-color,transform] duration-200 hover:-translate-y-0.5 hover:border-accentink active:translate-y-0"
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="flex h-9 w-9 items-center justify-center rounded-ctl bg-accent text-onaccent">
                    <Video size={18} strokeWidth={1.75} aria-hidden="true" />
                  </span>
                  <span className="label text-muted">{formatStamp(sample.capturedAt)}</span>
                </div>
                <div className="min-w-0">
                  <p className="display-mid truncate text-lg">{sample.title}</p>
                  <p className="label mt-1 text-muted">{sample.summary}</p>
                </div>
                <div className="mt-auto flex items-center gap-3 border-t border-hair pt-3">
                  <span className="mono text-sm tnum">
                    {sample.counts.total}
                    <span className="label ml-1 text-muted">REPS</span>
                  </span>
                  <span className="mono text-sm tnum">
                    {sample.counts.flagged}
                    <span className="label ml-1 text-muted">FLAGGED</span>
                  </span>
                  <ArrowUpRight
                    size={15}
                    strokeWidth={2}
                    aria-hidden="true"
                    className="ml-auto text-muted transition-transform duration-200 group-hover:-translate-y-0.5 group-hover:translate-x-0.5"
                  />
                </div>
              </Link>
            </li>
          ))}
        </ul>
      )}

      {/* Recent uploads ----------------------------------------------------- */}
      <SectionDivider label="YOUR RECENT UPLOADS" hint="JOBS HANDLED BY THE SERVICE" />
      {state === 'loading' ? (
        <SkeletonLoader label="READING RECENT JOBS" />
      ) : sessions.length === 0 ? (
        <section className="rounded-tile border border-dashed border-hair bg-surface p-5">
          <p className="text-[14px] leading-snug text-muted">
            No uploads yet. The first clip you send will appear here with its processing state.
          </p>
          <Link
            to="/review/upload"
            className="label mt-3 inline-flex min-h-11 items-center gap-2 rounded-ctl border border-hair px-4 text-ink transition-colors hover:border-accentink"
          >
            UPLOAD A CLIP
            <ArrowUpRight size={14} strokeWidth={2} aria-hidden="true" />
          </Link>
        </section>
      ) : (
        <ul className="flex flex-col gap-2">
          {sessions.map((session) => (
            <li key={session.id}>
              <Link
                to={`/review/session/${encodeURIComponent(session.id)}`}
                className="group flex flex-wrap items-center gap-3 rounded-tile border border-hair bg-surface px-4 py-3 transition-[border-color,transform] duration-200 hover:border-accentink"
              >
                <StatusChip status={session.status} />
                <span className="min-w-0 flex-1">
                  <span className="block truncate text-sm font-semibold">{session.title}</span>
                  <span className="label block text-muted">
                    {formatStamp(session.createdAt)} · {session.mode === 'replay' ? 'REPLAY' : 'GPU'}
                  </span>
                </span>
                <span className="mono shrink-0 text-right text-sm tnum">
                  {session.counts ? session.counts.total : '—'}
                  <span className="label block text-muted">
                    {session.counts ? 'REPS' : session.status.toUpperCase()}
                  </span>
                </span>
                <ArrowUpRight
                  size={15}
                  strokeWidth={2}
                  aria-hidden="true"
                  className="shrink-0 text-muted transition-transform duration-200 group-hover:-translate-y-0.5 group-hover:translate-x-0.5"
                />
              </Link>
            </li>
          ))}
        </ul>
      )}

      {/* Supported movements ------------------------------------------------ */}
      <SectionDivider label="SUPPORTED MOVEMENTS" hint="EXACTLY NINE" />
      <section className="rounded-tile border border-hair bg-surface p-5">
        <p className="text-[14px] leading-relaxed text-muted">
          Form Review supports these nine movements and nothing else. The service runs a detector only
          where a validated model exists on the host; anything else is refused rather than guessed.
        </p>
        <ul className="mt-4 grid grid-cols-2 gap-2 sm:grid-cols-3">
          {EXERCISES.map((exercise, i) => (
            <li
              key={exercise.id}
              className="flex items-center gap-2.5 rounded-ctl border border-hair bg-raised px-3 py-2.5"
            >
              <span className="label tnum text-muted">{String(i + 1).padStart(2, '0')}</span>
              <span className="truncate text-[13px] font-semibold">{exercise.name}</span>
            </li>
          ))}
        </ul>
      </section>
    </div>
  );
}

function StatusChip({ status }: { status: ApiSessionListItem['status'] }) {
  const map = {
    queued: { label: 'QUEUED', className: 'border border-hair text-muted' },
    running: { label: 'RUNNING', className: 'border border-accentink text-accentink pulse-soft' },
    succeeded: { label: 'DONE', className: 'bg-accent text-onaccent' },
    failed: { label: 'FAILED', className: 'border border-hair text-ink' },
  } as const;
  const meta = map[status] ?? map.queued;
  return <span className={`label shrink-0 rounded-full px-2 py-1 ${meta.className}`}>{meta.label}</span>;
}
