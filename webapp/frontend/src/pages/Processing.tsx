import { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { ArrowLeft, RefreshCw } from 'lucide-react';
import { Caption, ErrorState, RegCross, SkeletonLoader, Sticker } from '../components/Bits';
import { SessionResult } from '../components/SessionResult';
import { getJob, type ApiJob } from '../lib/api';

const STAGES: Array<{ id: string; label: string }> = [
  { id: 'queued', label: 'Queued for a worker' },
  { id: 'upload', label: 'Upload received' },
  { id: 'decode', label: 'Decoding video' },
  { id: 'pose', label: 'Pose estimation' },
  { id: 'score', label: 'Scoring reps' },
  { id: 'validate', label: 'Validating feedback' },
  { id: 'preview', label: 'Rendering processed preview' },
  { id: 'done', label: 'Done' },
];

function stageIndex(stage: string): number {
  const index = STAGES.findIndex((item) => item.id === stage);
  return index < 0 ? 0 : index;
}

export default function Processing() {
  const { id = '' } = useParams();
  const [job, setJob] = useState<ApiJob | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    let cancelled = false;
    let timer: number | undefined;

    const poll = async () => {
      try {
        const next = await getJob(id);
        if (cancelled) return;
        setJob(next);
        setError(null);
        if (next.status === 'queued' || next.status === 'running') {
          timer = window.setTimeout(poll, 900);
        }
      } catch (err) {
        if (cancelled) return;
        setError(err instanceof Error ? err.message : 'The job could not be read.');
      }
    };

    void poll();
    return () => {
      cancelled = true;
      if (timer) window.clearTimeout(timer);
    };
  }, [id, attempt]);

  const retry = () => {
    setError(null);
    setAttempt((value) => value + 1);
  };

  if (error && !job) {
    return (
      <div className="flex flex-col gap-4">
        <BackBar />
        <ErrorState message={error} onRetry={retry} />
      </div>
    );
  }

  if (!job) {
    return (
      <div className="flex flex-col gap-4">
        <BackBar />
        <SkeletonLoader label="CONTACTING THE REVIEW SERVICE" />
      </div>
    );
  }

  if (job.status === 'succeeded' && job.session) {
    return (
      <div className="flex flex-col gap-4">
        <BackBar />
        <SessionResult
          session={job.session}
          job={job}
          actions={
            <>
              <Link
                to="/review/upload"
                className="inline-flex min-h-11 items-center gap-2 rounded-ctl bg-accent px-5 text-[14px] font-bold text-onaccent"
              >
                Analyse another clip
              </Link>
              <Link
                to="/review"
                className="inline-flex min-h-11 items-center gap-2 rounded-ctl border border-hair px-5 text-[14px] font-semibold text-ink transition-colors hover:border-accentink"
              >
                Back to Form Review
              </Link>
            </>
          }
        />
      </div>
    );
  }

  if (job.status === 'failed') {
    return (
      <div className="flex flex-col gap-4">
        <BackBar />
        <section className="rounded-tile border border-hair bg-surface p-5">
          <div className="flex flex-wrap items-center gap-2">
            <Sticker tone="muted">JOB FAILED</Sticker>
            <Sticker tone="muted">{job.mode === 'replay' ? 'REPLAY' : 'GPU WORKER'}</Sticker>
          </div>
          <h1 className="display-mid mt-3 text-2xl">The clip could not be processed.</h1>
          <p className="mt-2 max-w-[60ch] text-[14px] leading-relaxed text-muted">{job.message}</p>
          {job.error ? (
            <p className="mono mt-3 rounded-ctl border border-hair bg-raised px-3 py-2 text-[12px] leading-relaxed text-muted">
              {job.error}
            </p>
          ) : null}
          <div className="mt-4 flex flex-wrap gap-2.5">
            <Link
              to="/review/upload"
              className="inline-flex min-h-11 items-center gap-2 rounded-ctl bg-accent px-5 text-[14px] font-bold text-onaccent"
            >
              Try another clip
            </Link>
            <Link
              to="/review"
              className="inline-flex min-h-11 items-center gap-2 rounded-ctl border border-hair px-5 text-[14px] font-semibold text-ink transition-colors hover:border-accentink"
            >
              Back to Form Review
            </Link>
          </div>
        </section>
      </div>
    );
  }

  const active = stageIndex(job.stage);
  const percent = Math.round(Math.min(1, Math.max(0, job.progress)) * 100);

  return (
    <div className="flex flex-col gap-4">
      <BackBar />
      <section className="grain relative overflow-hidden rounded-tile border border-hair bg-surface p-5 sm:p-7">
        <RegCross className="absolute right-5 top-5 text-accentink" />
        <div className="flex flex-wrap items-center gap-2">
          <Sticker tone="accent">{job.mode === 'replay' ? 'REPLAY JOB' : 'GPU JOB'}</Sticker>
          <Sticker tone="muted">{job.title}</Sticker>
        </div>
        <h1 className="display-mid mt-3 text-2xl sm:text-3xl">Analysing the clip</h1>
        <p className="mt-1 max-w-[60ch] text-[14px] leading-relaxed text-muted">{job.message}</p>

        <div
          className="mt-5 h-2 overflow-hidden rounded-full border border-hair bg-raised"
          role="progressbar"
          aria-valuemin={0}
          aria-valuemax={100}
          aria-valuenow={percent}
          aria-label="Processing progress"
        >
          <span
            className="block h-full bg-accent transition-[width] duration-500"
            style={{ width: `${Math.max(3, percent)}%` }}
          />
        </div>
        <p className="label mt-2 text-muted tnum">{percent}% · STAGE {job.stage.toUpperCase()}</p>

        <ol className="mt-5 flex flex-col gap-1.5">
          {STAGES.slice(1).map((stage, i) => {
            const index = i + 1;
            const done = index < active || job.status === 'succeeded';
            const current = index === active && job.status !== 'succeeded';
            return (
              <li key={stage.id} className="flex items-center gap-3">
                <span
                  aria-hidden="true"
                  className={`flex h-5 w-5 items-center justify-center rounded-full border text-[10px] ${
                    done
                      ? 'border-accentink bg-accent text-onaccent'
                      : current
                        ? 'border-accentink text-accentink pulse-soft'
                        : 'border-hair text-muted'
                  }`}
                >
                  {done ? '✓' : index}
                </span>
                <span className={`text-[13px] ${done || current ? 'text-ink' : 'text-muted'}`}>
                  {stage.label}
                </span>
                {current ? <span className="label ml-auto text-muted">IN PROGRESS</span> : null}
              </li>
            );
          })}
        </ol>

        <div className="mt-4 flex items-center gap-2 border-t border-hair pt-3">
          <button
            type="button"
            onClick={retry}
            className="inline-flex min-h-10 items-center gap-2 rounded-ctl border border-hair px-3 text-[13px] font-semibold text-ink transition-colors hover:border-accentink"
          >
            <RefreshCw size={14} strokeWidth={1.8} aria-hidden="true" />
            Refresh status
          </button>
          <Caption>YOU CAN LEAVE THIS PAGE; THE JOB KEEPS RUNNING ON THE SERVICE.</Caption>
        </div>
      </section>
    </div>
  );
}

function BackBar() {
  return (
    <div className="flex flex-wrap items-center gap-3">
      <Link
        to="/review"
        className="inline-flex min-h-11 items-center gap-2 rounded-ctl border border-hair px-3 text-[14px] font-semibold text-ink transition-colors hover:border-accentink"
      >
        <ArrowLeft size={16} strokeWidth={1.75} aria-hidden="true" />
        Form Review
      </Link>
    </div>
  );
}
