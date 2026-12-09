import { useState } from 'react';
import { motion } from 'framer-motion';
import { StatusLegend, StatusMarker, STATUS_META } from './StatusMarker';
import { formatClock, formatDuration } from '../lib/format';
import { listStagger, riseItem } from '../lib/motion';
import { NOT_SCORED_NOTE } from '../lib/copy';
import { ProvenanceLine } from './Provenance';
import type { Rep, Session } from '../lib/types';

/** Pattern per state: solid, hatched, dotted. Never colour alone. */
const SEGMENT: Record<Rep['status'], string> = {
  matched: 'seg-solid',
  flagged: 'seg-hatch',
  not_scored: 'seg-dot',
};

/**
 * Rep timeline. Segments are sized by each rep's true start and duration, and
 * a not-scored rep keeps its dotted pattern and its gate reason wherever it
 * appears — including here.
 */
export function RepTimeline({ session }: { session: Session }) {
  const firstNotable =
    session.reps.find((r) => r.status === 'not_scored') ??
    session.reps.find((r) => r.status === 'flagged') ??
    session.reps[0];
  const [selected, setSelected] = useState<Rep | undefined>(firstNotable);

  if (session.reps.length === 0) return null;

  const gapAfter = (rep: Rep, i: number) => {
    const next = session.reps[i + 1];
    return next ? Math.max(next.startMs - rep.endMs, 0) : 0;
  };

  return (
    <div className="flex flex-col gap-3 rounded-ctl border border-hair bg-bg p-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <span className="label text-ink">REP TIMELINE · TRUE POSITIONS</span>
        <span className="label text-muted tnum">
          {formatDuration(session.durationMs)} TOTAL
        </span>
      </div>

      {/* Proportional track: each segment grows by its own duration. */}
      <div
        className="flex h-14 w-full items-stretch gap-px overflow-hidden rounded-ctl border border-hair bg-surface p-px"
        role="group"
        aria-label={`Rep timeline for ${session.title}`}
      >
        {session.reps.map((rep, i) => (
          <div key={rep.index} className="flex h-full" style={{ flexGrow: rep.endMs - rep.startMs + gapAfter(rep, i), flexBasis: 0 }}>
            <button
              type="button"
              onClick={() => setSelected(rep)}
              aria-pressed={selected?.index === rep.index}
              aria-label={`Rep ${rep.index}: ${STATUS_META[rep.status].label}`}
              className={`h-full min-w-[6px] rounded-[3px] transition-[box-shadow,transform] duration-200 ${SEGMENT[rep.status]} ${
                selected?.index === rep.index ? 'ring-2 ring-accentink' : 'hover:opacity-90'
              }`}
            />
          </div>
        ))}
      </div>

      {/* Touch and keyboard targets: 44px chips, marker plus number. */}
      <motion.div variants={listStagger} initial="hidden" animate="show" className="flex flex-wrap gap-1.5">
        {session.reps.map((rep) => (
          <motion.button
            key={rep.index}
            variants={riseItem}
            type="button"
            onClick={() => setSelected(rep)}
            aria-pressed={selected?.index === rep.index}
            className={`flex h-11 min-w-11 items-center justify-center gap-1.5 rounded-ctl border px-2 transition-colors ${
              selected?.index === rep.index ? 'border-accentink bg-raised' : 'border-hair bg-raised hover:border-muted'
            }`}
          >
            <StatusMarker status={rep.status} size={14} />
            <span className="mono text-[11px] tnum">{String(rep.index).padStart(2, '0')}</span>
          </motion.button>
        ))}
      </motion.div>

      {selected ? (
        <div className="rounded-ctl border border-hair bg-raised p-3">
          <div className="flex flex-wrap items-center gap-2">
            <StatusMarker status={selected.status} size={22} />
            <span className="mono text-sm tnum">REP {String(selected.index).padStart(2, '0')}</span>
            <span className="label text-ink">{STATUS_META[selected.status].label}</span>
            <span className="label ml-auto text-muted tnum">
              {formatClock(selected.startMs)}–{formatClock(selected.endMs)} ·{' '}
              {formatDuration(selected.endMs - selected.startMs)}
            </span>
          </div>

          {selected.gateReason ? (
            <p className="mt-2 flex gap-2 text-[13px] leading-snug">
              <span aria-hidden="true" className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full border border-dashed border-muted" />
              <span>{selected.gateReason}</span>
            </p>
          ) : null}

          {selected.feedback ? (
            <div className="mt-2">
              <p className="text-[13px] leading-snug text-muted">{selected.feedback.message}</p>
              <ProvenanceLine
                className="mt-1 text-muted"
                source={selected.feedback.label}
                validator={selected.feedback.validator}
                latencyMs={selected.feedback.latencyMs}
              />
            </div>
          ) : null}

          {selected.status === 'not_scored' ? (
            <p className="label mt-2 border-t border-hair pt-2 text-muted">{NOT_SCORED_NOTE}</p>
          ) : null}
        </div>
      ) : null}

      <StatusLegend />
    </div>
  );
}
