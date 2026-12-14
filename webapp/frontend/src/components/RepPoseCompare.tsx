import type { ApiRep, ApiRepStatus } from '../lib/api';
import { EDGES, KEYPOINT_NAMES } from '../lib/poses';

type Point = [number, number];

/**
 * Which joints carry the evidence behind a detector feature. Only used to
 * highlight the body area the flag refers to; it never re-scores anything.
 */
const FEATURE_JOINTS: Record<string, number[]> = {
  rom_deg: [11, 12, 13, 14, 15, 16],
  peak_flexion_deg: [13, 14, 15, 16],
  peak_extension_deg: [11, 12, 13, 14, 15, 16],
  trunk_lean_mean_deg: [0, 5, 6, 11, 12],
  trunk_lean_max_deg: [0, 5, 6, 11, 12],
  trunk_lean_range_deg: [0, 5, 6, 11, 12],
  shoulder_swing_range_deg: [5, 6, 7, 8, 9, 10],
  elbow_range_deg: [7, 8, 9, 10],
  hip_range_deg: [11, 12, 13, 14],
  knee_range_deg: [13, 14, 15, 16],
  peak_velocity_dps: [0, 5, 6, 11, 12],
  frontality: [5, 6, 11, 12],
};

const STATUS_COLOR: Record<ApiRepStatus, string> = {
  matched: 'rgb(34, 197, 94)',
  flagged: 'rgb(239, 68, 68)',
  not_scored: 'rgb(138, 138, 133)',
};

const MIN_VALID_POINTS = 6;

function readUserPoints(rep: ApiRep): (Point | null)[] {
  const source = Array.isArray(rep.keypoints) ? rep.keypoints : [];
  return Array.from({ length: 17 }, (_, i) => {
    const p = source[i];
    if (!Array.isArray(p) || p.length < 2) return null;
    const x = Number(p[0]);
    const y = Number(p[1]);
    if (!Number.isFinite(x) || !Number.isFinite(y)) return null;
    const c = p.length > 2 ? Number(p[2]) : 1;
    if (Number.isFinite(c) && c < 0.3) return null;
    return [x, y] as Point;
  });
}

function readReferencePoints(rep: ApiRep): (Point | null)[] {
  const source = Array.isArray(rep.reference) ? rep.reference : [];
  return Array.from({ length: 17 }, (_, i) => {
    const p = source[i];
    if (!Array.isArray(p) || p.length < 2) return null;
    const x = Number(p[0]);
    const y = Number(p[1]);
    if (!Number.isFinite(x) || !Number.isFinite(y)) return null;
    return [x, y] as Point;
  });
}

function count(points: (Point | null)[]): number {
  return points.reduce((n, p) => (p ? n + 1 : n), 0);
}

/**
 * One shared mapping for both skeletons. Both poses are hip-centred and scaled
 * by torso length, so the hip midpoint sits at the centre of each square and
 * the same unit is drawn at the same size.
 */
function makeTransform(user: (Point | null)[], reference: (Point | null)[]): (p: Point) => Point {
  const all = [...user, ...reference].filter((p): p is Point => p !== null);
  const maxAbsX = Math.max(0.4, ...all.map((p) => Math.abs(p[0])));
  const maxAbsY = Math.max(0.4, ...all.map((p) => Math.abs(p[1])));
  const scale = Math.min(46 / maxAbsX, 48 / maxAbsY);
  return (p) => [50 + p[0] * scale, 50 + p[1] * scale];
}

function flaggedJoints(rep: ApiRep): number[] {
  if (rep.status !== 'flagged') return [];
  const out = new Set<number>();
  for (const feature of rep.flaggedFeatures ?? []) {
    for (const joint of FEATURE_JOINTS[feature] ?? []) out.add(joint);
  }
  return [...out].sort((a, b) => a - b);
}

function Panel({
  points,
  transform,
  color,
  label,
  caption,
  dashed = false,
  highlight = [],
}: {
  points: (Point | null)[];
  transform: (p: Point) => Point;
  color: string;
  label: string;
  caption: string;
  dashed?: boolean;
  highlight?: number[];
}) {
  const marked = new Set(highlight);
  return (
    <div className="min-w-0">
      <svg viewBox="0 0 100 100" className="h-auto w-full" role="img" aria-label={label}>
        <g
          stroke={color}
          strokeWidth={dashed ? 1.1 : 1.9}
          strokeLinecap="round"
          strokeDasharray={dashed ? '2.4 1.8' : undefined}
          opacity={dashed ? 0.72 : 0.95}
        >
          {EDGES.map(([a, b], i) => {
            const pa = points[a];
            const pb = points[b];
            if (!pa || !pb) return null;
            const [x1, y1] = transform(pa);
            const [x2, y2] = transform(pb);
            return <line key={`e-${i}`} x1={x1} y1={y1} x2={x2} y2={y2} />;
          })}
        </g>
        <g>
          {points.map((pt, i) => {
            if (!pt) return null;
            const [cx, cy] = transform(pt);
            const hot = marked.has(i);
            return (
              <g key={`k-${i}`}>
                {hot ? (
                  <circle cx={cx} cy={cy} r={4.6} fill="none" stroke={color} strokeWidth={0.8} />
                ) : null}
                <circle cx={cx} cy={cy} r={hot ? 2.7 : 1.8} fill={color} />
              </g>
            );
          })}
        </g>
      </svg>
      <p className="label mt-1 text-center text-ink">{label}</p>
      <p className="mt-0.5 text-center text-[11px] leading-tight text-muted">{caption}</p>
    </div>
  );
}

/**
 * The analysed rep's peak pose beside the validated correct-form reference.
 *
 * The reference is a real observed pose (the medoid of the validated good
 * reps), never an averaged or hand-drawn ideal. Both skeletons use the same
 * normalised units and the same scale, so joint positions can be compared.
 */
export function RepPoseCompare({ rep }: { rep: ApiRep }) {
  const user = readUserPoints(rep);
  const reference = readReferencePoints(rep);
  const hasUser = count(user) >= MIN_VALID_POINTS;
  const hasReference = count(reference) >= MIN_VALID_POINTS;
  if (!hasUser && !hasReference) return null;

  const transform = makeTransform(hasUser ? user : reference, hasReference ? reference : user);
  const hot = flaggedJoints(rep);
  const color = STATUS_COLOR[rep.status];
  const side = rep.side ? rep.side.toUpperCase() : 'UNKNOWN';
  const statusLabel = rep.status === 'matched' ? 'MATCHED' : rep.status === 'flagged' ? 'FLAGGED' : 'NOT SCORED';
  const jointNames = [...new Set(hot.map((i) => KEYPOINT_NAMES[i]))];

  return (
    <figure className="mt-3 rounded-ctl border border-hair bg-raised p-3">
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <p className="label text-ink">POSE COMPARISON · PEAK FRAME</p>
        <span className="label text-muted tnum">
          {hasReference
            ? rep.referenceReps
              ? `${rep.referenceReps} VALIDATED REPS`
              : 'VALIDATED REFERENCE'
            : 'NO REFERENCE FOR THIS MOVEMENT'}
        </span>
      </div>

      <div className={`mt-2 grid gap-3 ${hasReference ? 'grid-cols-2' : 'mx-auto max-w-[220px] grid-cols-1'}`}>
        {hasUser ? (
          <Panel
            points={user}
            transform={transform}
            color={color}
            label={`THIS REP · ${statusLabel}`}
            caption={`Your peak pose · ${side.toLowerCase()} side`}
            highlight={hot}
          />
        ) : null}
        {hasReference ? (
          <Panel
            points={reference}
            transform={transform}
            color="rgb(245, 245, 242)"
            label="CORRECT-FORM REFERENCE"
            caption="Medoid of validated good reps"
            dashed
          />
        ) : null}
      </div>

      {hot.length > 0 ? (
        <p className="mt-2 text-[12px] leading-snug text-muted">
          Circled joints are the evidence behind this flag: {jointNames.join(', ')}.
        </p>
      ) : null}
      <figcaption className="mt-1.5 text-[11px] leading-snug text-muted">
        {hasReference
          ? 'Both skeletons use the same 17 keypoints, hip-centred and scaled by torso length, so the joint positions line up. The reference is a real observed pose, not a drawn ideal; the camera angle may differ.'
          : 'Your peak pose is drawn from the same 17 keypoints, hip-centred and scaled by torso length. No validated correct-form pose is available for this movement, so no reference is drawn.'}
      </figcaption>
    </figure>
  );
}
