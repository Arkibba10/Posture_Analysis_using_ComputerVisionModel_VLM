import type { ExerciseId } from './poses';

export interface Exercise {
  id: ExerciseId;
  name: string;
  /** Which plane the diagram is drawn in — drives the camera guidance. */
  view: 'front' | 'side';
  equipment: string;
  /** Setup aid: recommended standing distance and plane for capture. */
  distance: string;
  /** Three short camera-angle instructions. Diagram + copy only, not analysis. */
  angle: [string, string, string];
  /**
   * True when the movement's own held-out evidence is weak, or when it has no
   * labelled fault repetitions at all. The UI then states the measured numbers
   * rather than presenting the verdict as validated.
   */
  experimental?: boolean;
  /** One-line, count-based caveat. Never a percentage for deadlift/pull-up. */
  caveat?: string;
}

/** Pipeline folder names that differ from the browser exercise id. */
const PIPELINE_IDS: Partial<Record<ExerciseId, string>> = {
  barbell_curl: 'barbell_biceps_curl',
};

/**
 * The nine movements Form Review supports. Nothing else is supported — the UI
 * states this explicitly and never implies broader coverage.
 */
export const EXERCISES: Exercise[] = [
  {
    id: 'barbell_curl',
    name: 'Barbell curl',
    view: 'front',
    equipment: 'Barbell',
    distance: 'About 2 m back',
    angle: [
      'Frame both wrists and both elbows for the whole rep.',
      'Camera at chest height, roughly 2 m back, facing the athlete.',
      'Keep the phone still — a tripod or shelf beats a hand.',
    ],
  },
  {
    id: 'bench_press',
    name: 'Bench press',
    view: 'side',
    equipment: 'Barbell + bench',
    distance: 'About 2.5 m back',
    angle: [
      'Shoot from the side so the bar path over the chest is visible.',
      'Camera at bench height, bar and hips both inside the frame.',
      'Leave headroom above the bar so the lockout is not cropped.',
    ],
    experimental: true,
    caveat: 'No labelled fault reps yet; 1 of 16 held-out good reps flagged.',
  },
  {
    id: 'deadlift',
    name: 'Deadlift',
    view: 'side',
    equipment: 'Barbell',
    distance: 'About 3 m back',
    angle: [
      'Side-on camera at hip height, whole bar and feet in frame.',
      'Stand 2.5–3 m back so hips, knees and shoulders all read.',
      'Make sure the floor line is visible under the plates.',
    ],
  },
  {
    id: 'hammer_curl',
    name: 'Hammer curl',
    view: 'side',
    equipment: 'Dumbbells',
    distance: 'About 2 m back',
    angle: [
      'Side-on camera so the neutral wrist stays readable.',
      'Camera at chest height, elbows and wrists inside the frame.',
      'Stand clear of the camera path so the phone is not knocked.',
    ],
    experimental: true,
    caveat: '12 of 36 held-out good reps flagged, so form scores are experimental.',
  },
  {
    id: 'lat_pulldown',
    name: 'Lat pulldown',
    view: 'front',
    equipment: 'Cable stack',
    distance: 'About 2.5 m back',
    angle: [
      'Front-on camera so both elbows enter the frame together.',
      'Camera at chest height, bar and cables fully inside the frame.',
      'Back up 2–3 m so the seat and knees are not cropped.',
    ],
  },
  {
    id: 'pull_up',
    name: 'Pull up',
    view: 'front',
    equipment: 'Bar',
    distance: 'About 2.5 m back',
    angle: [
      'Front-on camera with the bar and both hands in frame.',
      'Camera at chest height, far enough back to see the full hang.',
      'Check the chin clears the top of the frame at lockout.',
    ],
  },
  {
    id: 'push_up',
    name: 'Push up',
    view: 'side',
    equipment: 'Bodyweight',
    distance: 'About 2 m back',
    angle: [
      'Side-on camera at floor height, hands to ankles in frame.',
      'Camera 2 m back so the whole body line is visible.',
      'Keep the floor edge visible to read the bottom position.',
    ],
  },
  {
    id: 'shoulder_press',
    name: 'Shoulder press',
    view: 'front',
    equipment: 'Dumbbells or barbell',
    distance: 'About 2 m back',
    angle: [
      'Front-on camera with wrists, elbows and shoulders in frame.',
      'Camera at chest height, headroom for the full lockout.',
      'Back up so the dumbbell path is not clipped at the top.',
    ],
    experimental: true,
    caveat: '9 of 16 held-out good reps and all 4 controls flagged, so form scores are experimental.',
  },
  {
    id: 'squat',
    name: 'Squat',
    view: 'front',
    equipment: 'Barbell',
    distance: 'About 3 m back',
    angle: [
      'Front-on camera at hip height, bar to ankles inside the frame.',
      'Stand 2.5–3 m back so both knees and feet are visible.',
      'Make sure the floor under the feet stays in frame.',
    ],
  },
];

export const SUPPORTED_COUNT = EXERCISES.length; // exactly nine

export function exerciseById(id: ExerciseId | null | undefined): Exercise | undefined {
  if (!id) return undefined;
  return EXERCISES.find((e) => e.id === id);
}

/** Look up by pipeline folder name (e.g. barbell_biceps_curl). */
export function exerciseByPipelineId(id: string | null | undefined): Exercise | undefined {
  if (!id) return undefined;
  return EXERCISES.find((e) => (PIPELINE_IDS[e.id] ?? e.id) === id);
}

export function isSupported(id: string): id is ExerciseId {
  return EXERCISES.some((e) => e.id === id);
}
