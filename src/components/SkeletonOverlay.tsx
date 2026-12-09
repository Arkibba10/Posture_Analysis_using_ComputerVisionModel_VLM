import { NEUTRAL_POSE, type PoseDef } from '../lib/poses';
import { SkeletonFigure } from './SkeletonFigure';

interface Props {
  pose?: PoseDef;
  /** Extra classes for positioning inside a relative parent. */
  className?: string;
  opacity?: string;
}

/**
 * The skeleton drawn over footage or a framing guide.
 *
 * Deliberately neutral: ink only, never the accent. Lime is reserved for the
 * three rep states (matched reference, flagged for review, not scored) so the
 * overlay can never be misread as a verdict.
 */
export function SkeletonOverlay({
  pose = NEUTRAL_POSE,
  className = '',
  opacity = 'opacity-60',
}: Props) {
  return (
    <SkeletonFigure
      pose={pose}
      detail="major"
      className={`pointer-events-none absolute inset-0 h-full w-full p-4 text-ink ${opacity} ${className}`}
      strokeWidth={1.6}
      pointRadius={2.2}
    />
  );
}
