import type { ReactNode } from 'react';
import { Info, ShieldCheck, TriangleAlert, Video } from 'lucide-react';
import { Caption, Sticker } from './Bits';
import { ProvenanceLine } from './Provenance';
import { RepPoseCompare } from './RepPoseCompare';
import { STATUS_META, StatusMarker } from './StatusMarker';
import { formatClock, formatDuration, formatStamp } from '../lib/format';
import type { ApiJob, ApiMetric, ApiSession } from '../lib/api';
import { exerciseByPipelineId } from '../lib/exercises';

function basename(path: string): string {
  if (!path) return '—';
  const parts = path.split(/[\\/]/);
  return parts[parts.length - 1] || path;
}

function number(value: unknown, digits = 2): string {
  if (typeof value === 'number' && Number.isFinite(value)) {
    return Number.isInteger(value) ? String(value) : value.toFixed(digits).replace(/\.?0+$/, '');
  }
  if (typeof value === 'string' && value.trim()) return value;
  return '—';
}

function objectNumber(value: unknown, key: string): number | null {
  if (typeof value !== 'object' || value === null) return null;
  const inner = (value as Record<string, unknown>)[key];
  return typeof inner === 'number' && Number.isFinite(inner) ? inner : null;
}

function MetricRow({ metric }: { metric: ApiMetric }) {
  return (
    <div className="bg-raised px-3 py-2">
      <dt className="label text-muted">{metric.label.toUpperCase()}</dt>
      <dd className="mono mt-0.5 text-[13px]">
        {number(metric.value)}
        {metric.unit ? <span className="label ml-1 text-muted">{metric.unit.toUpperCase()}</span> : null}
      </dd>
    </div>
  );
}

export function SessionResult({
  session,
  job,
  actions,
}: {
  session: ApiSession;
  job?: ApiJob | null;
  actions?: ReactNode;
}) {
  const counts = session.counts;
  const previewUrl = job?.processedUrl ?? job?.clipUrl ?? null;
  const processed = Boolean(job?.processedUrl);
  const exercise = exerciseByPipelineId(session.exercise);

  return (
    <div className="flex flex-col gap-4">
      {/* Header ----------------------------------------------------------- */}
      <section className="rounded-tile border border-hair bg-surface p-5 sm:p-6">
        <div className="flex flex-wrap items-center gap-2">
          <span
            className={`label rounded-full px-2.5 py-1 ${
              session.mode === 'replay'
                ? 'border border-warn/50 text-warn'
                : 'bg-accent text-onaccent'
            }`}
          >
            {session.mode === 'replay' ? 'REPLAY' : 'GPU RESULT'}
          </span>
          {session.countsOnly ? (
            <span className="label rounded-full border border-hair px-2.5 py-1 text-muted">
              COUNTS ONLY
            </span>
          ) : null}
          {exercise?.experimental ? (
            <span className="label rounded-full border border-warn/50 px-2.5 py-1 text-warn">
              EXPERIMENTAL
            </span>
          ) : null}
          <span className="label text-muted">{formatStamp(session.capturedAt)}</span>
        </div>
        <h1 className="display-mid mt-3 text-2xl sm:text-3xl">{session.title}</h1>
        <p className="mt-2 max-w-[62ch] text-[14px] leading-relaxed text-muted sm:text-[15px]">
          {session.summary}
        </p>
        {exercise?.experimental ? (
          <p className="mt-2 rounded-ctl border border-warn/40 px-3 py-2 text-[13px] leading-snug text-warn">
            <span className="label">EXPERIMENTAL · </span>
            {exercise.caveat} Treat this verdict as a demonstration, not a validated result.
          </p>
        ) : null}
        <p className="label mt-2 text-muted">
          {session.reps.length} REP{ session.reps.length === 1 ? '' : 'S' } · {formatDuration(session.durationMs)} ·{' '}
          {session.engine || 'Pipeline session'}
        </p>
        {actions ? <div className="mt-4 flex flex-wrap gap-2.5">{actions}</div> : null}
      </section>

      {/* Processed / uploaded clip preview -------------------------------- */}
      {previewUrl ? (
        <section className="rounded-tile border border-hair bg-surface p-4">
          <div className="flex flex-wrap items-center gap-3">
            <p className="label flex items-center gap-2 text-ink">
              <Video size={14} strokeWidth={1.9} aria-hidden="true" />
              {processed ? 'WHAT THE SERVICE PRODUCED' : 'WHAT THE SERVICE ANALYSED'}
            </p>
            <span className="label ml-auto max-w-full truncate text-muted">
              {processed
                ? `PROCESSED PREVIEW · FACE ${job?.faceMask ? 'MASKED' : 'VISIBLE'} · SKELETON OVERLAY`
                : `UPLOADED CLIP · ${basename(session.source)}`}
            </span>
          </div>
          <video
            src={previewUrl}
            controls
            playsInline
            preload="metadata"
            className="mt-3 max-h-[420px] w-full rounded-ctl border border-hair bg-bg object-contain"
          />
          <p className="mt-2 text-[13px] leading-snug text-muted">
            {processed
              ? `This is the processed preview. ${
                  job?.faceMask
                    ? 'The face is pixelated to protect privacy, and '
                    : 'Face masking was turned off for this upload, and '
                }the detected skeleton is drawn over the body on every frame. It is rendered from the same frames the worker scored; the per-rep rows below show the verdict and the measurements behind it.`
              : 'This is the clip the worker decoded. Pose was estimated frame by frame, reps were cut into windows, and each scored window was compared with the validated reference for this movement. The per-rep rows below show the verdict and the measurements behind it.'}
          </p>
        </section>
      ) : null}

      {/* Replay / provenance disclosure ----------------------------------- */}
      {session.replayNote ? (
        <section className="flex items-start gap-3 rounded-tile border border-accentink/60 bg-raised p-4">
          <Info size={18} strokeWidth={1.75} className="mt-0.5 shrink-0 text-accentink" aria-hidden="true" />
          <div className="min-w-0">
            <p className="text-[14px] font-semibold">This is a recorded replay</p>
            <p className="mt-1 text-[13px] leading-snug text-muted">{session.replayNote}</p>
            {job ? <p className="label mt-2 text-muted">JOB · {job.id} · {job.message}</p> : null}
          </div>
        </section>
      ) : null}

      {/* Counts ----------------------------------------------------------- */}
      <section className="grid grid-cols-2 gap-px overflow-hidden rounded-tile border border-hair bg-hair lg:grid-cols-4">
        {[
          { key: 'total', label: 'REPS IN SESSION', value: counts.total, tone: 'text-ink', bar: 'bg-ink' },
          { key: 'matched', label: 'MATCHED REFERENCE', value: counts.matched, tone: 'text-good', bar: 'bg-good' },
          { key: 'flagged', label: 'FLAGGED FOR REVIEW', value: counts.flagged, tone: 'text-warn', bar: 'bg-warn' },
          { key: 'notScored', label: 'NOT SCORED', value: counts.notScored, tone: 'text-muted', bar: 'bg-muted' },
        ].map((tile) => (
          <div key={tile.key} className="bg-surface p-4">
            <span aria-hidden="true" className={`mb-3 block h-1 w-6 rounded-full ${tile.bar}`} />
            <p className={`display text-[36px] leading-none tnum ${tile.tone}`}>{tile.value}</p>
            <p className="label mt-2 text-muted">{tile.label}</p>
          </div>
        ))}
      </section>

      {/* Gate failures ---------------------------------------------------- */}
      {session.gateFailures.length > 0 ? (
        <section className="rounded-tile border border-hair bg-surface p-4">
          <p className="label flex items-center gap-2 text-ink">
            <TriangleAlert size={14} strokeWidth={1.9} aria-hidden="true" />
            REPS THE PIPELINE COULD NOT SCORE
          </p>
          <ul className="mt-2 flex flex-col gap-1.5">
            {session.gateFailures.map((failure, i) => (
              <li key={`${failure}-${i}`} className="text-[13px] leading-snug text-muted">
                {failure}
              </li>
            ))}
          </ul>
        </section>
      ) : null}

      {/* Per-rep detail --------------------------------------------------- */}
      {session.countsOnly ? (
        <section className="rounded-tile border border-hair bg-surface p-4">
          <p className="text-[14px] leading-snug text-muted">
            This movement reports counts only. No per-rep verdicts, per-rep metrics or percentages are
            shown for it.
          </p>
        </section>
      ) : session.reps.length > 0 ? (
        <section className="flex flex-col gap-3">
          <div className="flex items-center gap-3">
            <h2 className="label shrink-0 text-ink">PER-REP DETAIL</h2>
            <span aria-hidden="true" className="h-px flex-1 bg-hair" />
          </div>
          <ul className="flex flex-col gap-2.5">
            {session.reps.map((rep) => {
              const meta = STATUS_META[rep.status];
              return (
                <li key={rep.index} className="rounded-tile border border-hair bg-surface p-4">
                  <div className="flex flex-wrap items-center gap-3">
                    <StatusMarker status={rep.status} size={24} />
                    <span className="mono text-sm tnum">REP {rep.index}</span>
                    <span className="label rounded-full border border-hair px-2 py-0.5 text-muted">
                      {meta.short}
                    </span>
                    <span className="label ml-auto text-muted tnum">
                      {formatClock(rep.startMs)} - {formatClock(rep.endMs)}
                    </span>
                  </div>

                  {rep.status === 'not_scored' ? (
                    <p className="mt-3 rounded-ctl border border-dashed border-hair bg-raised px-3 py-2 text-[13px] leading-snug text-muted">
                      {rep.gateReason || 'No verdict is given for a not-scored rep. Only the gate reason is shown.'}
                    </p>
                  ) : null}

                  {rep.feedback ? (
                    <div className="mt-3 rounded-ctl border border-hair bg-raised p-3">
                      <p className="text-[14px] leading-snug">{rep.feedback.message}</p>
                      <ProvenanceLine
                        className="mt-2 border-t border-hair pt-2 text-muted"
                        source={rep.feedback.label}
                        validator={rep.feedback.validator}
                        latencyMs={rep.feedback.latencyMs ?? undefined}
                      />
                    </div>
                  ) : rep.status !== 'not_scored' ? (
                    <p className="label mt-3 text-muted">NO FEEDBACK WAS PRODUCED FOR THIS REP.</p>
                  ) : null}

                  <RepPoseCompare rep={rep} />

                  {rep.metrics.length > 0 ? (
                    <details className="mt-3">
                      <summary className="label cursor-pointer text-muted hover:text-ink">
                        MEASUREMENTS ({rep.metrics.length})
                      </summary>
                      <dl className="mt-2 grid grid-cols-2 gap-px overflow-hidden rounded-ctl border border-hair bg-hair sm:grid-cols-3">
                        {rep.metrics.map((metric) => (
                          <MetricRow key={metric.key} metric={metric} />
                        ))}
                      </dl>
                    </details>
                  ) : null}
                </li>
              );
            })}
          </ul>
        </section>
      ) : (
        <section className="rounded-tile border border-hair bg-surface p-4">
          <p className="text-[14px] leading-snug text-muted">
            No repetitions were detected in this session. Nothing is inferred in their place.
          </p>
        </section>
      )}

      {/* Privacy + detector + limitations --------------------------------- */}
      <section className="grid grid-cols-1 gap-3 lg:grid-cols-12">
        <div className="flex flex-col gap-3 rounded-tile border border-hair bg-surface p-4 lg:col-span-5">
          <p className="label flex items-center gap-2 text-ink">
            <ShieldCheck size={14} strokeWidth={1.9} aria-hidden="true" />
            PRIVACY
          </p>
          <p className="text-[13px] leading-snug text-muted">{session.privacyNote}</p>
          <Sticker tone="muted">{session.privacy.toUpperCase()}</Sticker>
          <div className="border-t border-hair pt-3">
            <p className="label text-muted">SOURCE CLIP</p>
            <p className="mono mt-0.5 break-all text-[12px]">{basename(session.source)}</p>
          </div>
        </div>

        <div className="flex flex-col gap-3 rounded-tile border border-hair bg-surface p-4 lg:col-span-7">
          <p className="label flex items-center gap-2 text-ink">
            <Video size={14} strokeWidth={1.9} aria-hidden="true" />
            HOW THIS WAS PRODUCED
          </p>
          <p className="text-[13px] leading-snug text-muted">{session.provenance}</p>
          {Object.keys(session.detector).length > 0 ? (
            <dl className="grid grid-cols-2 gap-x-4 gap-y-1.5 border-t border-hair pt-3">
              {typeof session.detector.n_reps === 'number' ? (
                <div className="flex items-baseline justify-between gap-2">
                  <dt className="label text-muted">REFERENCE REPS</dt>
                  <dd className="mono text-[13px] tnum">{number(session.detector.n_reps, 0)}</dd>
                </div>
              ) : null}
              {typeof session.detector.threshold === 'number' ? (
                <div className="flex items-baseline justify-between gap-2">
                  <dt className="label text-muted">DETECTOR THRESHOLD</dt>
                  <dd className="mono text-[13px] tnum">{number(session.detector.threshold)}</dd>
                </div>
              ) : null}
              {typeof session.detector.target_fpr === 'number' ? (
                <div className="flex items-baseline justify-between gap-2">
                  <dt className="label text-muted">TARGET FALSE-ALARM RATE</dt>
                  <dd className="mono text-[13px] tnum">{number(session.detector.target_fpr)}</dd>
                </div>
              ) : null}
              {typeof session.timings.wall_seconds === 'number' ? (
                <div className="flex items-baseline justify-between gap-2">
                  <dt className="label text-muted">WALL TIME</dt>
                  <dd className="mono text-[13px] tnum">{number(session.timings.wall_seconds, 1)} s</dd>
                </div>
              ) : null}
              {typeof session.timings.processed_fps === 'number' ? (
                <div className="flex items-baseline justify-between gap-2">
                  <dt className="label text-muted">PROCESSED FPS</dt>
                  <dd className="mono text-[13px] tnum">{number(session.timings.processed_fps, 1)}</dd>
                </div>
              ) : null}
              {objectNumber(session.timings.pose_ms, 'median') !== null ? (
                <div className="flex items-baseline justify-between gap-2">
                  <dt className="label text-muted">POSE PER FRAME</dt>
                  <dd className="mono text-[13px] tnum">
                    {number(objectNumber(session.timings.pose_ms, 'median'), 1)} ms
                  </dd>
                </div>
              ) : null}
            </dl>
          ) : null}
        </div>
      </section>

      <section className="rounded-tile border border-dashed border-hair bg-surface p-4">
        <p className="label flex items-center gap-2 text-ink">
          <Info size={14} strokeWidth={1.9} aria-hidden="true" />
          LIMITATIONS
        </p>
        <ul className="mt-2 flex flex-col gap-1.5">
          {session.limitations.map((line) => (
            <li key={line} className="flex gap-2.5 text-[13px] leading-snug text-muted">
              <span aria-hidden="true" className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-muted" />
              {line}
            </li>
          ))}
        </ul>
      </section>

      <Caption>
        COUNTS AND OBSERVATIONS, NOT A DIAGNOSIS. 2D POSE ONLY. NOT MEDICAL ADVICE.
      </Caption>
    </div>
  );
}
