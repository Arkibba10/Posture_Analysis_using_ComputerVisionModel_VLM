import { useState } from 'react';
import { NEUTRAL_POSE } from '../lib/poses';
import { SkeletonFigure } from './SkeletonFigure';

interface Props {
  /** Art slot, e.g. /assets/model-03.png */
  src: string;
  slotLabel: string;
  alt: string;
  className?: string;
  pose?: typeof NEUTRAL_POSE;
}

/**
 * Model plate with a skeleton overlay. If the art slot is missing, the tile
 * falls back to an art-directed lime shape with line art and says so — no grey
 * placeholder boxes anywhere.
 */
export function ModelImage({ src, slotLabel, alt, className = '', pose }: Props) {
  const [failed, setFailed] = useState(false);

  if (failed) {
    return (
      <div
        className={`relative flex items-center justify-center overflow-hidden rounded-tile bg-accent ${className}`}
        role="img"
        aria-label={`${alt} — art-directed fallback for image slot ${slotLabel}`}
      >
        <span aria-hidden="true" className="absolute -right-6 -top-6 h-28 w-28 rounded-full bg-onaccent/10" />
        <SkeletonFigure
          pose={pose ?? NEUTRAL_POSE}
          className="relative h-4/5 w-4/5 text-onaccent"
          strokeWidth={1.6}
          pointRadius={2}
        />
        <span className="label absolute bottom-2 left-2 rounded-full bg-onaccent px-2 py-1 text-accent">
          {slotLabel} · ART FALLBACK
        </span>
      </div>
    );
  }

  return (
    <img
      src={src}
      alt={alt}
      loading="lazy"
      decoding="async"
      onError={() => setFailed(true)}
      className={`object-contain object-bottom transition-transform duration-500 ease-out hover:scale-[1.02] ${className}`}
    />
  );
}
