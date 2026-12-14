import type { ReactNode } from 'react';
import { Check } from 'lucide-react';
import { NEUTRAL_POSE } from '../lib/poses';
import { SkeletonFigure } from './SkeletonFigure';

/** Small sticker label — mono, uppercase, pill or square. */
export function Sticker({
  children,
  tone = 'outline',
  className = '',
}: {
  children: ReactNode;
  tone?: 'outline' | 'accent' | 'muted';
  className?: string;
}) {
  const tones = {
    outline: 'border border-hair text-ink bg-transparent',
    accent: 'border border-transparent bg-accent text-onaccent',
    muted: 'border border-hair text-muted bg-transparent',
  } as const;
  return (
    <span
      className={`label inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 ${tones[tone]} ${className}`}
    >
      {children}
    </span>
  );
}

/** Mono caption used under art and in corners. */
export function Caption({ children, className = '' }: { children: ReactNode; className?: string }) {
  return <p className={`label text-muted ${className}`}>{children}</p>;
}

/** Retired print decoration. Kept as a no-op for existing call sites. */
export function CropMarks(_props: { className?: string }) {
  return null;
}

/** Retired registration mark. Kept as a no-op for existing call sites. */
export function RegCross(_props: { className?: string }) {
  return null;
}

/** Section divider: mono label and a single hairline. */
export function SectionDivider({ label, hint }: { label: string; hint?: string }) {
  return (
    <div className="flex items-center gap-3">
      <h2 className="label shrink-0 text-ink">{label}</h2>
      {hint ? <span className="label hidden shrink-0 text-muted sm:inline">{hint}</span> : null}
      <span aria-hidden="true" className="h-px flex-1 bg-hair" />
    </div>
  );
}

/** Skeleton empty/loading state — never a grey box. */
export function SkeletonLoader({ label = 'LOADING' }: { label?: string }) {
  return (
    <div className="flex flex-col items-start gap-3 py-6" role="status" aria-live="polite">
      <SkeletonFigure pose={NEUTRAL_POSE} className="h-16 w-16 text-accentink pulse-soft" pointRadius={2.2} />
      <span className="label text-muted">{label}</span>
      <span className="sr-only">Loading</span>
    </div>
  );
}

export function ErrorState({ message, onRetry }: { message: string; onRetry: () => void }) {
  return (
    <div className="flex flex-col items-start gap-3 rounded-ctl border border-hair bg-raised p-4">
      <span className="label text-ink">DATA UNAVAILABLE</span>
      <p className="max-w-prose text-sm text-muted">{message}</p>
      <button
        type="button"
        onClick={onRetry}
        className="label min-h-11 rounded-ctl border border-hair px-4 text-ink transition-colors hover:border-accentink"
      >
        RETRY
      </button>
    </div>
  );
}

/**
 * Settings switch. State is carried by label and mark, never by colour alone.
 */
export function Toggle({
  id,
  label,
  description,
  checked,
  onChange,
}: {
  id: string;
  label: string;
  description: string;
  checked: boolean;
  onChange: () => void;
}) {
  return (
    <div className="flex flex-col gap-3 rounded-ctl border border-hair bg-raised p-3.5 sm:flex-row sm:items-center sm:gap-4">
      <div className="min-w-0 flex-1">
        <span id={`${id}-label`} className="block text-[15px] font-semibold">
          {label}
        </span>
        <p id={`${id}-desc`} className="mt-1 text-[13px] leading-snug text-muted">
          {description}
        </p>
      </div>
      <button
        type="button"
        role="switch"
        aria-checked={checked}
        aria-labelledby={`${id}-label`}
        aria-describedby={`${id}-desc`}
        onClick={onChange}
        className={`flex h-11 min-w-[92px] items-center justify-center gap-2 rounded-ctl border px-3 transition-[background-color,border-color,transform] duration-200 active:scale-[0.97] ${
          checked ? 'border-accentink bg-accent text-onaccent' : 'border-hair bg-surface text-ink'
        }`}
      >
        <span
          aria-hidden="true"
          className={`flex h-4 w-4 items-center justify-center rounded-full border ${
            checked ? 'border-onaccent bg-onaccent text-accent' : 'border-muted'
          }`}
        >
          {checked ? <Check size={11} strokeWidth={3} /> : null}
        </span>
        <span className="label">{checked ? 'ON' : 'OFF'}</span>
      </button>
    </div>
  );
}
