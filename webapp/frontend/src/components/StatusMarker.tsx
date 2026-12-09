import { Check, Flag, Minus } from 'lucide-react';
import type { RepStatus } from '../lib/types';
import { STATUS_LABEL } from '../lib/copy';

/**
 * Status is carried by pattern, icon and label — never by colour alone.
 *  matched     → solid lime marker + check
 *  flagged     → hatched marker + flag, ink outline
 *  not scored  → dotted outline + dash
 */
export const STATUS_META: Record<RepStatus, { label: string; short: string }> = {
  matched: { label: STATUS_LABEL.matched, short: 'MATCHED' },
  flagged: { label: STATUS_LABEL.flagged, short: 'FLAGGED' },
  not_scored: { label: STATUS_LABEL.not_scored, short: 'NOT SCORED' },
};

export function StatusMarker({ status, size = 26 }: { status: RepStatus; size?: number }) {
  const dim = { width: size, height: size };

  if (status === 'matched') {
    return (
      <span
        style={dim}
        className="inline-flex shrink-0 items-center justify-center rounded-full bg-accent text-onaccent"
      >
        <Check size={size * 0.58} strokeWidth={3} aria-hidden="true" />
      </span>
    );
  }

  if (status === 'flagged') {
    return (
      <span
        style={dim}
        className="relative inline-flex shrink-0 items-center justify-center overflow-hidden rounded-full bg-accent text-onaccent ring-1 ring-onaccent"
      >
        <span aria-hidden="true" className="hatch absolute inset-0 opacity-70" />
        <Flag
          size={size * 0.52}
          strokeWidth={2.4}
          className="relative"
          aria-hidden="true"
          fill="currentColor"
          fillOpacity={0.15}
        />
      </span>
    );
  }

  return (
    <span
      style={dim}
      className="inline-flex shrink-0 items-center justify-center rounded-full border-2 border-dashed border-muted text-muted"
    >
      <Minus size={size * 0.55} strokeWidth={2.6} aria-hidden="true" />
    </span>
  );
}

export function StatusLegend({ className = '' }: { className?: string }) {
  const order: RepStatus[] = ['matched', 'flagged', 'not_scored'];
  return (
    <ul className={`flex flex-wrap gap-x-5 gap-y-2 ${className}`}>
      {order.map((status) => (
        <li key={status} className="flex items-center gap-2">
          <StatusMarker status={status} size={20} />
          <span className="label text-muted">{STATUS_META[status].label}</span>
        </li>
      ))}
    </ul>
  );
}
