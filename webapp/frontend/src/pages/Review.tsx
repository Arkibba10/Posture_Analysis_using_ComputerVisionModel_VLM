import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowUpRight, Camera, Upload, Video } from 'lucide-react';
import { ErrorState, SectionDivider, SkeletonLoader } from '../components/Bits';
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
    <div className="flex flex-col gap-6">
      {/* Header ------------------------------------------------------------ */}
      <header className="flex flex-col gap-4">
        <span className="label text-accentink">FORM REVIEW</span>
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div className="min-w-0">
            <h1 className="display text-[clamp(2.2rem,7vw,3.5rem)]">Your sessions</h1>
            <p className="mt-2 max-w-[58ch] text-[14px] leading-relaxed text-muted sm:text-[15px]">
              Uploads are analysed on the GPU. Live camera streams pose, stance and rep counts at up
              to 12 fps. Nothing is scored in the browser.
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <Link
              to="/review/upload"
              className="inline-flex min-h-11 items-center gap-2 rounded-ctl bg-accent px-4 text-[14px] font-bold text-onaccent transition-transform duration-200 hover:-translate-y-0.5 active:translate-y-0 active:scale-[0.98]"
            >
              <Upload size={17} strokeWidth={1.9} aria-hidden="true" />
              Upload
            </Link>
            <Link
              to="/review/live"
              className="inline-flex min-h-11 items-center gap-2 rounded-ctl border border-hair px-4 text-[14px] font-semibold transition-colors hover:border-accentink"
            >
              <Camera size={17} strokeWidth={1.9} aria-hidden="true" />
              Live
            </Link>
          </div>
        </div>

        {health ? (
          <div className="flex flex-wrap items-center gap-2">
            <span
              className={`label rounded-full px-2.5 py-1 ${
                health.mode === 'real'
                  ? 'bg-accent text-onaccent'
                  : 'border border-warn/50 text-warn'
              }`}
            >
              {health.mode === 'real' ? 'REAL MODE' : 'REPLAY MODE'}
            </span>
            {health.mode === 'replay' ? (
              <span className="text-[12px] leading-snug text-muted">{health.note}</span>
            ) : null}
          </div>
        ) : null}
      </header>

      {state === 'error' ? <ErrorState message={error ?? 'Unknown error.'} onRetry={load} /> : null}

      {/* Recent uploads ---------------------------------------------------- */}
      <section className="flex flex-col gap-3">
        <SectionDivider label="YOUR RECENT UPLOADS" hint="JOBS HANDLED BY THE SERVICE" />
        {state === 'loading' ? (
          <SkeletonLoader label="READING RECENT JOBS" />
        ) : sessions.length === 0 ? (
          <div className="rounded-tile border border-dashed border-hair bg-surface p-5">
            <p className="text-[14px] leading-snug text-muted">
              No uploads yet. The first clip you send will appear here with its processing state.
            </p>
            <Link
              to="/review/upload"
              className="label mt-3 inline-flex min-h-10 items-center gap-2 rounded-ctl border border-hair px-3.5 text-ink transition-colors hover:border-accentink"
            >
              UPLOAD A CLIP
              <ArrowUpRight size={14} strokeWidth={2} aria-hidden="true" />
            </Link>
          </div>
        ) : (
          <ul className="flex flex-col gap-2">
            {sessions.map((session) => (
              <li key={session.id}>
                <Link
                  to={`/review/session/${encodeURIComponent(session.id)}`}
                  className="group flex flex-wrap items-center gap-3 rounded-tile border border-hair bg-surface px-4 py-3 transition-colors hover:border-accentink"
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
      </section>

      {/* Recorded sessions -------------------------------------------------- */}
      {state === 'ready' && samples.length > 0 ? (
        <section className="flex flex-col gap-3">
          <SectionDivider label="RECORDED SESSIONS" hint="PRODUCED BY THIS PIPELINE" />
          <ul className="grid grid-cols-1 gap-2.5 sm:grid-cols-2 lg:grid-cols-3">
            {samples.map((sample) => (
              <li key={sample.id}>
                <Link
                  to={`/review/sample/${encodeURIComponent(sample.id)}`}
                  className="group flex h-full flex-col gap-3 rounded-tile border border-hair bg-surface p-4 transition-colors hover:border-accentink"
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="flex h-9 w-9 items-center justify-center rounded-ctl border border-hair bg-raised text-ink">
                      <Video size={17} strokeWidth={1.75} aria-hidden="true" />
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
        </section>
      ) : null}

      {/* Supported movements ------------------------------------------------ */}
      <section className="flex flex-col gap-3">
        <SectionDivider label="SUPPORTED MOVEMENTS" hint="EXACTLY NINE" />
        <div className="rounded-tile border border-hair bg-surface p-5">
          <p className="text-[14px] leading-relaxed text-muted">
            Form Review supports these nine movements and nothing else. The service runs a detector
            only where a validated model exists on the host; anything else is refused rather than
            guessed.
          </p>
          <ul className="mt-4 grid grid-cols-2 gap-2 sm:grid-cols-3">
            {EXERCISES.map((exercise, i) => (
              <li
                key={exercise.id}
                className="flex items-center gap-2.5 rounded-ctl border border-hair bg-raised px-3 py-2.5"
              >
                <span className="label tnum text-muted">{String(i + 1).padStart(2, '0')}</span>
                <span className="min-w-0 flex flex-col">
                  <span className="truncate text-[13px] font-semibold">{exercise.name}</span>
                  {exercise.experimental ? (
                    <span className="label text-warn">EXPERIMENTAL</span>
                  ) : null}
                </span>
              </li>
            ))}
          </ul>
        </div>
      </section>
    </div>
  );
}

function StatusChip({ status }: { status: ApiSessionListItem['status'] }) {
  const map = {
    queued: { label: 'QUEUED', className: 'border border-hair text-muted' },
    running: { label: 'RUNNING', className: 'border border-accentink text-accentink pulse-soft' },
    succeeded: { label: 'DONE', className: 'bg-accent text-onaccent' },
    failed: { label: 'FAILED', className: 'border border-bad/60 text-bad' },
  } as const;
  const meta = map[status] ?? map.queued;
  return <span className={`label shrink-0 rounded-full px-2 py-1 ${meta.className}`}>{meta.label}</span>;
}
