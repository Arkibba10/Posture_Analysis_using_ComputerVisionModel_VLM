import { EDGES, NEUTRAL_POSE, type PoseDef } from '../lib/poses';

/** Keypoints kept when a diagram is drawn small (drops the eye/ear cluster). */
const MAJOR = [0, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16];

interface Props {
  pose?: PoseDef;
  className?: string;
  strokeWidth?: number;
  pointRadius?: number;
  /** 'major' keeps the drawing legible at small sizes. */
  detail?: 'full' | 'major';
  /** Accessible name; omit for decorative use. */
  label?: string;
}

/**
 * The recurring graphic motif: a thin line-art skeleton of 17 keypoints and the
 * lines that connect them.
 */
export function SkeletonFigure({
  pose = NEUTRAL_POSE,
  className = '',
  strokeWidth = 1.4,
  pointRadius = 1.8,
  detail = 'full',
  label,
}: Props) {
  const points =
    detail === 'major'
      ? pose.points.map((pt, i) => (MAJOR.includes(i) ? pt : null))
      : pose.points;
  const title = label ? <title>{label}</title> : null;

  return (
    <svg
      viewBox="0 0 100 100"
      className={className}
      role={label ? 'img' : undefined}
      aria-hidden={label ? undefined : true}
      focusable="false"
    >
      {title}
      {pose.props?.map((prop, i) => (
        <path
          key={`prop-${i}`}
          d={prop.d}
          fill="none"
          stroke="currentColor"
          strokeWidth={strokeWidth * 0.85}
          strokeLinecap="round"
          opacity={0.55}
        />
      ))}
      <g stroke="currentColor" strokeWidth={strokeWidth} strokeLinecap="round" opacity={0.9}>
        {EDGES.map(([a, b], i) => {
          const pa = points[a];
          const pb = points[b];
          if (!pa || !pb) return null;
          return <line key={`e-${i}`} x1={pa[0]} y1={pa[1]} x2={pb[0]} y2={pb[1]} />;
        })}
      </g>
      <g fill="currentColor">
        {points.map((pt, i) =>
          pt ? <circle key={`k-${i}`} cx={pt[0]} cy={pt[1]} r={pointRadius} /> : null,
        )}
      </g>
    </svg>
  );
}
