/**
 * Line-art skeleton system.
 * A 17-keypoint pose graph (COCO-17 ordering) plus hand-authored diagram poses
 * for the nine supported movements. Used for the F logo, empty states,
 * camera-angle guidance and overlay motifs.
 */

export type Pt = [number, number];

export const KEYPOINT_NAMES = [
  'nose',
  'left eye',
  'right eye',
  'left ear',
  'right ear',
  'left shoulder',
  'right shoulder',
  'left elbow',
  'right elbow',
  'left wrist',
  'right wrist',
  'left hip',
  'right hip',
  'left knee',
  'right knee',
  'left ankle',
  'right ankle',
] as const;

export const KEYPOINT_COUNT = KEYPOINT_NAMES.length; // 17

/** Bone connections between keypoints, rendered as thin lines. */
export const EDGES: ReadonlyArray<readonly [number, number]> = [
  [0, 1],
  [0, 2],
  [1, 3],
  [2, 4],
  [5, 6],
  [5, 7],
  [7, 9],
  [6, 8],
  [8, 10],
  [5, 11],
  [6, 12],
  [11, 12],
  [11, 13],
  [13, 15],
  [12, 14],
  [14, 16],
];

export type ExerciseId =
  | 'barbell_curl'
  | 'bench_press'
  | 'deadlift'
  | 'hammer_curl'
  | 'lat_pulldown'
  | 'pull_up'
  | 'push_up'
  | 'shoulder_press'
  | 'squat';

export interface PoseProp {
  /** SVG path drawn in the same 0-100 space (barbells, benches, cables). */
  d: string;
}

export interface PoseDef {
  view: 'front' | 'side';
  /** 17 points in KEYPOINT_NAMES order; null = not detected in this diagram. */
  points: Array<Pt | null>;
  props?: PoseProp[];
}

const p = (...pts: Array<Pt | null>) => pts;

/** Neutral standing figure — hero motif, empty states, logo backing art. */
export const NEUTRAL_POSE: PoseDef = {
  view: 'front',
  points: p(
    [50, 14],
    [46.5, 12],
    [53.5, 12],
    [43.5, 14],
    [56.5, 14],
    [41, 30],
    [59, 30],
    [37, 48],
    [63, 48],
    [35, 64],
    [65, 64],
    [44, 60],
    [56, 60],
    [43, 79],
    [57, 79],
    [42, 95],
    [58, 95],
  ),
};

export const POSES: Record<ExerciseId, PoseDef> = {
  barbell_curl: {
    view: 'front',
    points: p(
      [50, 13],
      [47, 11],
      [53, 11],
      [44, 13],
      [56, 13],
      [41, 28],
      [59, 28],
      [39.5, 45],
      [60.5, 45],
      [40.5, 29],
      [59.5, 29],
      [44, 59],
      [56, 59],
      [43, 77],
      [57, 77],
      [42, 93],
      [58, 93],
    ),
    props: [{ d: 'M31 29 H69' }, { d: 'M31 24 V34' }, { d: 'M69 24 V34' }],
  },
  bench_press: {
    view: 'side',
    points: p(
      [15, 49],
      [12, 47],
      [18, 47],
      [11, 51],
      [19, 51],
      [25, 53],
      [27, 55],
      [31, 37],
      [33, 39],
      [32, 27],
      [34, 29],
      [53, 55],
      [55, 57],
      [71, 59],
      [73, 61],
      [86, 61],
      [88, 63],
    ),
    props: [
      { d: 'M18 63 H84' },
      { d: 'M22 63 V74' },
      { d: 'M80 63 V74' },
      { d: 'M24 26 H42' },
      { d: 'M26 21 V31' },
      { d: 'M40 21 V31' },
    ],
  },
  deadlift: {
    view: 'side',
    points: p(
      [33, 27],
      [30, 25],
      [36, 25],
      [29, 28],
      [37, 28],
      [38, 33],
      [41, 35],
      [42, 49],
      [45, 51],
      [45, 62],
      [47, 64],
      [52, 51],
      [55, 53],
      [58, 67],
      [61, 69],
      [60, 85],
      [63, 87],
    ),
    props: [
      { d: 'M34 65 H58' },
      { d: 'M36 58 V72' },
      { d: 'M56 58 V72' },
    ],
  },
  hammer_curl: {
    view: 'side',
    points: p(
      [52, 13],
      [49, 11],
      [55, 11],
      [46, 13],
      [58, 13],
      [52, 28],
      [55, 30],
      [51, 45],
      [54, 47],
      [53, 28],
      [56, 30],
      [52, 59],
      [55, 61],
      [52, 77],
      [55, 79],
      [51, 93],
      [54, 95],
    ),
    props: [{ d: 'M48 26 H62' }, { d: 'M49 22 v8' }, { d: 'M61 22 v8' }],
  },
  lat_pulldown: {
    view: 'front',
    points: p(
      [50, 17],
      [47, 15],
      [53, 15],
      [44, 17],
      [56, 17],
      [41, 32],
      [59, 32],
      [36, 46],
      [64, 46],
      [42, 55],
      [58, 55],
      [44, 71],
      [56, 71],
      [39, 78],
      [61, 78],
      [39, 94],
      [61, 94],
    ),
    props: [
      { d: 'M28 57 H72' },
      { d: 'M30 52 V62' },
      { d: 'M70 52 V62' },
      { d: 'M50 4 V55' },
    ],
  },
  pull_up: {
    view: 'front',
    points: p(
      [50, 31],
      [47, 29],
      [53, 29],
      [44, 31],
      [56, 31],
      [43, 42],
      [57, 42],
      [40, 33],
      [60, 33],
      [41, 21],
      [59, 21],
      [45, 61],
      [55, 61],
      [45, 77],
      [55, 77],
      [44, 92],
      [56, 92],
    ),
    props: [{ d: 'M20 19 H80' }],
  },
  push_up: {
    view: 'side',
    points: p(
      [21, 45],
      [18, 43],
      [24, 43],
      [17, 46],
      [25, 46],
      [36, 49],
      [38, 51],
      [30, 53],
      [32, 55],
      [26, 65],
      [28, 67],
      [58, 55],
      [60, 57],
      [72, 60],
      [74, 62],
      [84, 64],
      [86, 66],
    ),
    props: [{ d: 'M8 71 H92' }],
  },
  shoulder_press: {
    view: 'front',
    points: p(
      [50, 19],
      [47, 17],
      [53, 17],
      [44, 19],
      [56, 19],
      [42, 33],
      [58, 33],
      [38, 21],
      [62, 21],
      [39, 9],
      [61, 9],
      [45, 60],
      [55, 60],
      [44, 78],
      [56, 78],
      [43, 94],
      [57, 94],
    ),
    props: [{ d: 'M27 7 H73' }],
  },
  squat: {
    view: 'front',
    points: p(
      [50, 21],
      [47, 19],
      [53, 19],
      [44, 21],
      [56, 21],
      [42, 34],
      [58, 34],
      [36, 25],
      [64, 25],
      [31, 32],
      [69, 32],
      [45, 62],
      [55, 62],
      [39, 71],
      [61, 71],
      [38, 90],
      [62, 90],
    ),
    props: [{ d: 'M25 32 H75' }, { d: 'M27 27 V37' }, { d: 'M73 27 V37' }],
  },
};
