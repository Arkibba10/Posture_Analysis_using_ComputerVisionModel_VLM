import { RATING_VALUES } from '../lib/reviewer';
import type { RatingDimensions } from '../lib/types';

interface Props {
  code: string;
  label: string;
  field: keyof RatingDimensions;
  value: number | null;
  onChange: (value: number | null) => void;
}

/**
 * 1–5 segmented control. Numbers only: no key, no descriptors, no colour scale.
 * Radio semantics keep it keyboard navigable.
 */
export function SegmentedRating({ code, label, field, value, onChange }: Props) {
  return (
    <div role="radiogroup" aria-label={`${code} ${label}`} className="flex flex-col gap-2">
      <span className="label text-muted">
        {code} · {label.toUpperCase()}
      </span>
      <div className="flex gap-1.5">
        {RATING_VALUES.map((n) => {
          const active = value === n;
          return (
            <button
              key={n}
              type="button"
              role="radio"
              aria-checked={active}
              aria-label={`${code} ${label}: ${n}`}
              onClick={() => onChange(active ? null : n)}
              className={`mono flex h-11 min-w-11 flex-1 items-center justify-center rounded-ctl border text-[14px] transition-[border-color,background-color,transform] duration-200 active:scale-[0.97] ${
                active
                  ? 'border-accentink bg-accent text-onaccent'
                  : 'border-hair bg-raised text-muted hover:border-muted'
              }`}
            >
              {n}
            </button>
          );
        })}
      </div>
    </div>
  );
}

/** Yes / no segmented control for fault presence. */
export function YesNo({
  label,
  value,
  onChange,
}: {
  label: string;
  value: boolean | null;
  onChange: (value: boolean | null) => void;
}) {
  const options: Array<{ v: boolean; text: string }> = [
    { v: true, text: 'YES' },
    { v: false, text: 'NO' },
  ];
  return (
    <div role="radiogroup" aria-label={label} className="flex flex-col gap-2">
      <span className="label text-muted">{label.toUpperCase()}</span>
      <div className="flex gap-1.5">
        {options.map((option) => {
          const active = value === option.v;
          return (
            <button
              key={option.text}
              type="button"
              role="radio"
              aria-checked={active}
              onClick={() => onChange(active ? null : option.v)}
              className={`label flex h-11 min-w-11 flex-1 items-center justify-center rounded-ctl border transition-[border-color,background-color,transform] duration-200 active:scale-[0.97] ${
                active
                  ? 'border-accentink bg-accent text-onaccent'
                  : 'border-hair bg-raised text-muted hover:border-muted'
              }`}
            >
              {option.text}
            </button>
          );
        })}
      </div>
    </div>
  );
}
