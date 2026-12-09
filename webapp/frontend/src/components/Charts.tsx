import { Caption } from './Bits';

/**
 * Chart primitives built from existing tokens only: hairlines for structure,
 * accent for data, ink for type. No new colours, no gradients, no glow.
 */

/** Vertical bar series. Heights are pixels, never ratios on screen. */
export function BarSeries({
  points,
  format,
  height = 110,
}: {
  points: Array<{ label: string; value: number }>;
  format: (value: number) => string;
  height?: number;
}) {
  const max = Math.max(1, ...points.map((p) => p.value));
  return (
    <div className="flex items-end gap-2 sm:gap-3">
      {points.map((point) => (
        <div key={point.label} className="flex min-w-0 flex-1 flex-col items-center gap-2">
          <span className="mono text-[11px] text-muted tnum">{format(point.value)}</span>
          <div className="flex w-full items-end justify-center" style={{ height }}>
            <div
              className="w-full max-w-[52px] rounded-t-[4px] bg-accent"
              style={{ height: `${Math.max(6, Math.round((point.value / max) * (height - 10)))}px` }}
              role="img"
              aria-label={`${point.label}: ${format(point.value)}`}
            />
          </div>
          <span className="label text-muted">{point.label}</span>
        </div>
      ))}
    </div>
  );
}

/** Line trend. Strokes stay crisp at any width. */
export function TrendChart({
  points,
  format,
}: {
  points: Array<{ label: string; value: number }>;
  format: (value: number) => string;
}) {
  const values = points.map((p) => p.value);
  const min = Math.min(...values);
  const max = Math.max(...values);
  const span = max - min || 1;
  const stepX = points.length > 1 ? 300 / (points.length - 1) : 0;
  const y = (value: number) => 100 - ((value - min) / span) * 80;
  const path = points.map((p, i) => `${i === 0 ? 'M' : 'L'}${(i * stepX).toFixed(1)} ${y(p.value).toFixed(1)}`).join(' ');

  return (
    <div className="flex flex-col gap-2">
      <svg viewBox="0 0 300 120" className="h-[140px] w-full" role="img" aria-label="Trend over the last six weeks">
        <line x1="0" y1="100" x2="300" y2="100" stroke="currentColor" strokeWidth="1" className="text-hair" />
        <path d={path} fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinejoin="round" className="text-accent" />
        {points.map((p, i) => (
          <circle key={p.label} cx={i * stepX} cy={y(p.value)} r="3.5" className="text-accent" fill="currentColor" />
        ))}
      </svg>
      <div className="flex justify-between">
        {points.map((p) => (
          <span key={p.label} className="label text-muted">
            {p.label}
          </span>
        ))}
      </div>
      <Caption>
        FIRST {format(min)} · LAST {format(max)}
      </Caption>
    </div>
  );
}

/** Horizontal rows, sized with a scale transform so no ratio is printed. */
export function BarRows({
  rows,
  unit,
}: {
  rows: Array<{ label: string; value: number; max?: number }>;
  unit: string;
}) {
  const sharedMax = Math.max(1, ...rows.map((r) => r.value));
  return (
    <ul className="flex flex-col gap-2.5">
      {rows.map((row) => (
        <li key={row.label} className="flex flex-col gap-1.5">
          <div className="flex items-baseline justify-between gap-3">
            <span className="text-[14px]">{row.label}</span>
            <span className="mono text-[12px] text-muted tnum">
              {row.value} {unit}
            </span>
          </div>
          <div className="h-2 w-full overflow-hidden rounded-full border border-hair bg-raised">
            <div
              className="h-full origin-left bg-accent transition-transform duration-500"
              style={{ transform: `scaleX(${Math.min(1, row.value / (row.max ?? sharedMax))})` }}
              role="img"
              aria-label={`${row.label}: ${row.value} of ${row.max ?? sharedMax} ${unit.toLowerCase()}`}
            />
          </div>
        </li>
      ))}
    </ul>
  );
}

/** Month grid of training days. States are patterned, not colour-coded alone. */
export function CalendarGrid({
  days,
}: {
  days: Array<{ day: number; state: 'logged' | 'rest' | 'planned'; minutes: number }>;
}) {
  return (
    <div className="grid grid-cols-7 gap-1.5">
      {days.map((day) => (
        <div
          key={day.day}
          role="img"
          aria-label={`Day ${day.day}: ${day.state === 'logged' ? `${day.minutes} minutes logged` : day.state}`}
          className={`flex aspect-square flex-col items-center justify-center gap-0.5 rounded-ctl border ${
            day.state === 'logged'
              ? 'border-accentink bg-accent text-onaccent'
              : day.state === 'planned'
                ? 'border-dashed border-hair bg-raised text-muted'
                : 'border-hair bg-surface text-muted'
          }`}
        >
          <span className="mono text-[11px] tnum">{day.day}</span>
          {day.state === 'logged' ? (
            <span className="mono text-[9px] tnum">{day.minutes}</span>
          ) : day.state === 'planned' ? (
            <span className="mono text-[9px]" aria-hidden="true">
              —
            </span>
          ) : null}
        </div>
      ))}
    </div>
  );
}
