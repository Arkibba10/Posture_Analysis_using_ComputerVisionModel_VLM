import { Hourglass, Zap } from 'lucide-react';
import {
  HINT_TIMING_NOTE,
  INSTANT_HINT_LABEL,
  INSTANT_HINT_TIMING,
  MODEL_NOT_PRODUCED_LABEL,
  MODEL_PENDING_LABEL,
  MODEL_READY_LABEL,
} from '../lib/copy';
import type { InstantHint, ModelFeedbackSample } from '../lib/types';
import { ProvenanceLine } from './Provenance';

/**
 * Instant, rule-based hint. Solid rule, fixed timing label — the only feedback
 * that is allowed to appear about a second in.
 */
export function InstantHintPanel({ hint }: { hint: InstantHint | null }) {
  return (
    <section className="rounded-ctl border border-hair bg-raised p-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <span className="label flex items-center gap-2 text-ink">
          <Zap size={14} strokeWidth={1.75} aria-hidden="true" />
          {INSTANT_HINT_LABEL.toUpperCase()}
        </span>
        <span className="label rounded-full bg-accent px-2 py-1 text-onaccent">{INSTANT_HINT_TIMING}</span>
      </div>
      <div className="mt-3 min-h-[52px]">
        {hint ? (
          <p className="text-[14px] leading-snug">{hint.message}</p>
        ) : (
          <p className="label text-muted pulse-soft">WAITING FOR THE FIRST HINT WINDOW…</p>
        )}
      </div>
      <ProvenanceLine
        className="mt-3 border-t border-hair pt-2.5 text-muted"
        source={hint ? 'Rule set · typed mock' : undefined}
        validator={hint?.validator}
        latencyMs={hint?.latencyMs}
      />
      <p className="label mt-1.5 text-muted">NO RULE SET IS RUNNING IN THIS BUILD</p>
    </section>
  );
}

/**
 * Model feedback. Never instant: pending first, ready only when it has
 * actually arrived, with provenance attached.
 */
export function ModelFeedbackPanel({ sample }: { sample: ModelFeedbackSample | null }) {
  const state = sample?.state ?? 'pending';
  const chip =
    state === 'ready'
      ? { label: MODEL_READY_LABEL, cls: 'bg-accent text-onaccent' }
      : state === 'not_produced'
        ? { label: MODEL_NOT_PRODUCED_LABEL, cls: 'border border-dashed border-hair text-muted' }
        : { label: MODEL_PENDING_LABEL, cls: 'border border-hair text-muted' };

  return (
    <section className="rounded-ctl border border-dashed border-hair bg-surface p-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <span className="label flex items-center gap-2 text-ink">
          <Hourglass size={14} strokeWidth={1.75} aria-hidden="true" />
          MODEL FEEDBACK
        </span>
        <span className={`label rounded-full px-2 py-1 ${chip.cls}`}>{chip.label.toUpperCase()}</span>
      </div>
      <div className="mt-3 min-h-[52px]">
        {state === 'ready' && sample ? (
          <p className="text-[14px] leading-snug">{sample.message}</p>
        ) : (
          <p className="text-[14px] leading-snug text-muted">
            {state === 'not_produced'
              ? 'The model did not return feedback for this session. Nothing is inferred in its place.'
              : 'Detailed feedback is being prepared. It is never shown as an instant hint.'}
          </p>
        )}
      </div>
      <ProvenanceLine
        className="mt-3 border-t border-hair pt-2.5 text-muted"
        source={sample?.provenance ?? 'Qwen vision model'}
        validator={sample?.validator}
        latencyMs={sample?.latencyMs}
      />
      <p className="label mt-1.5 text-muted">MODEL FEEDBACK IS NEVER INSTANT</p>
    </section>
  );
}

/** Shared timing statement so the two panels are never read as one channel. */
export function HintTimingNote() {
  return <p className="mono text-[11px] leading-relaxed text-muted">{HINT_TIMING_NOTE}</p>;
}
