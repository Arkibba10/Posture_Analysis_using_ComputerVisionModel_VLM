import type {
  ActivityDay,
  CalendarDay,
  CalendarDayState,
  DeviceEntry,
  MeasurementEntry,
  MuscleGroupRow,
  NutritionData,
  OneRepMaxPoint,
  PrHistoryEntry,
  ProgressData,
  RecoveryData,
  ReminderSettings,
  RetentionOption,
  StrengthPoint,
  Units,
  VolumePoint,
  AdaptivePlan,
  Challenge,
  CoverageRow,
  CustomExercise,
  EquipmentItem,
  EquipmentProfile,
  Experience,
  Goal,
  WorkAroundArea,
  LibraryExercise,
  OnboardingAnswers,
  PersonalBest,
  PlateConfig,
  PlannedSet,
  Program,
  Readiness,
  Routine,
  StepsSummary,
  StreakSummary,
  TodayWorkout,
  WaterSummary,
  EvaluationOverview,
  Feedback,
  InstantHint,
  ModelFeedbackSample,
  NotificationSettings,
  PrCard,
  ProgressEvent,
  Rep,
  RepStatus,
  ReviewerItem,
  Session,
  SessionCounts,
  ShareSettings,
  WeeklyExerciseRow,
  WeeklyReport,
  WeeklySessionBar,
  WorkoutSummaryCard,
} from './types';
import type { ExerciseId } from './poses';
import { EXERCISES } from './exercises';
import { flaggedSummary } from './copy';
import { formatStamp, isWithinDays } from './format';

/** Gap between reps in the mock sessions (ms). */
const GAP_MS = 900;

interface RepSpec {
  status: RepStatus;
  ms: number;
  gateReason?: string;
  feedback?: Feedback;
}

function buildReps(specs: RepSpec[]): Rep[] {
  let cursor = 0;
  return specs.map((spec, i) => {
    const startMs = cursor;
    const endMs = startMs + spec.ms;
    cursor = endMs + GAP_MS;
    const rep: Rep = { index: i + 1, startMs, endMs, status: spec.status };
    if (spec.gateReason) rep.gateReason = spec.gateReason;
    if (spec.feedback) rep.feedback = spec.feedback;
    return rep;
  });
}

function count(specs: RepSpec[]): SessionCounts {
  return {
    total: specs.length,
    matched: specs.filter((s) => s.status === 'matched').length,
    flagged: specs.filter((s) => s.status === 'flagged').length,
    notScored: specs.filter((s) => s.status === 'not_scored').length,
  };
}

function summarize(c: SessionCounts): string {
  const parts = [
    `${c.total} reps counted`,
    `${c.matched} matched`,
    `${c.flagged} flagged for review`,
  ];
  if (c.notScored > 0) parts.push(`${c.notScored} not scored`);
  return parts.join(' · ') + '.';
}

const MODEL: Feedback = {
  source: 'qwen_vision_model',
  label: 'Qwen vision model',
  message: 'Trunk lean across this rep sat above the reference range used for matched reps in this session.',
  validator: 'passed',
  latencyMs: 1840,
};

const MODEL_TWO: Feedback = {
  source: 'qwen_vision_model',
  label: 'Qwen vision model',
  message: 'Shoulder position drifted forward relative to the reference range for matched reps.',
  validator: 'passed',
  latencyMs: 2110,
};

const MODEL_THREE: Feedback = {
  source: 'qwen_vision_model',
  label: 'Qwen vision model',
  message: 'Bottom of the range of motion was shorter than the reference range for matched reps.',
  validator: 'flagged',
  latencyMs: 2460,
};

const FALLBACK: Feedback = {
  source: 'rule_based_fallback',
  label: 'Rule-based fallback',
  message: 'Keypoint visibility fell below the fallback threshold for part of this rep window.',
  validator: 'passed',
  latencyMs: 620,
};

/* ------------------------------------------------------------------ lat pulldown
   14 reps: 9 matched, 4 flagged (3 model, 1 rule-based fallback),
   1 not scored with a gate reason. */

const LAT_SPECS: RepSpec[] = [
  { status: 'matched', ms: 3600 },
  { status: 'matched', ms: 3400 },
  { status: 'flagged', ms: 4100, feedback: MODEL },
  { status: 'matched', ms: 3500 },
  { status: 'matched', ms: 3300 },
  { status: 'flagged', ms: 4400, feedback: MODEL_TWO },
  { status: 'matched', ms: 3600 },
  { status: 'flagged', ms: 4200, feedback: MODEL_THREE },
  { status: 'matched', ms: 3500 },
  { status: 'matched', ms: 3400 },
  { status: 'flagged', ms: 3900, feedback: FALLBACK },
  { status: 'matched', ms: 3500 },
  { status: 'matched', ms: 3600 },
  {
    status: 'not_scored',
    ms: 3200,
    gateReason: 'Not scored: the torso left the frame for 1.2 s at the start of the rep, so shoulder and elbow positions could not be tracked.',
  },
];

const LAT_REPS = buildReps(LAT_SPECS);
const LAT_COUNTS = count(LAT_SPECS);

export const MOCK_LAT_PULLEDOWN: Session = {
  id: 'mock-lat-01',
  exercise: 'lat_pulldown',
  title: 'Lat pulldown',
  capturedAt: '2026-12-05T18:42:00Z',
  durationMs: LAT_REPS[LAT_REPS.length - 1].endMs + 1200,
  countsOnly: false,
  counts: LAT_COUNTS,
  summary: `${summarize(LAT_COUNTS)} The one not-scored rep did not pass the framing gate.`,
  reps: LAT_REPS,
  provenance: 'Mock session. 3 rep notes from the vision model, 1 from the rule-based fallback.',
};

/* ---------------------------------------------------------------------- deadlift
   Counts only — no percentages, no per-rep detail. */

const DEADLIFT_SPECS: RepSpec[] = [
  { status: 'matched', ms: 4200 },
  { status: 'matched', ms: 4000 },
  { status: 'flagged', ms: 4600 },
  { status: 'matched', ms: 4100 },
  { status: 'matched', ms: 3900 },
  { status: 'matched', ms: 4300 },
  { status: 'flagged', ms: 4500 },
  { status: 'matched', ms: 4000 },
  { status: 'matched', ms: 4200 },
  { status: 'matched', ms: 3800 },
  { status: 'flagged', ms: 4400 },
  { status: 'matched', ms: 4100 },
];

const DEADLIFT_COUNTS = count(DEADLIFT_SPECS);

export const MOCK_DEADLIFT: Session = {
  id: 'mock-deadlift-01',
  exercise: 'deadlift',
  title: 'Deadlift',
  capturedAt: '2026-12-03T17:05:00Z',
  durationMs: buildReps(DEADLIFT_SPECS)[DEADLIFT_SPECS.length - 1].endMs + 1500,
  countsOnly: true,
  counts: DEADLIFT_COUNTS,
  summary: `${summarize(DEADLIFT_COUNTS)} Deadlift reports counts only.`,
  reps: buildReps(DEADLIFT_SPECS),
  provenance: 'Mock session. Counts only for this movement.',
};

/* ----------------------------------------------------------------------- pull up
   Counts only — no percentages. */

const PULLUP_SPECS: RepSpec[] = [
  { status: 'matched', ms: 3100 },
  { status: 'matched', ms: 3300 },
  { status: 'matched', ms: 3000 },
  { status: 'flagged', ms: 3600 },
  { status: 'matched', ms: 3200 },
  { status: 'matched', ms: 3100 },
  { status: 'flagged', ms: 3400 },
  { status: 'matched', ms: 3000 },
];

const PULLUP_COUNTS = count(PULLUP_SPECS);

export const MOCK_PULL_UP: Session = {
  id: 'mock-pullup-01',
  exercise: 'pull_up',
  title: 'Pull up',
  capturedAt: '2026-12-01T07:30:00Z',
  durationMs: buildReps(PULLUP_SPECS)[PULLUP_SPECS.length - 1].endMs + 1000,
  countsOnly: true,
  counts: PULLUP_COUNTS,
  summary: `${summarize(PULLUP_COUNTS)} Pull-up reports counts only.`,
  reps: buildReps(PULLUP_SPECS),
  provenance: 'Mock session. Counts only for this movement.',
};

export const MOCK_SESSIONS: Session[] = [MOCK_LAT_PULLEDOWN, MOCK_DEADLIFT, MOCK_PULL_UP];

export const MOCK_EVENTS: ProgressEvent[] = [
  {
    id: 'pe-01',
    at: '2026-12-05T18:47:00Z',
    kind: 'session_completed',
    sessionId: MOCK_LAT_PULLEDOWN.id,
    exercise: 'lat_pulldown' as ExerciseId,
    label: `Lat pulldown · ${MOCK_LAT_PULLEDOWN.counts.total} reps counted`,
  },
  {
    id: 'pe-02',
    at: '2026-12-05T18:47:00Z',
    kind: 'reps_flagged',
    sessionId: MOCK_LAT_PULLEDOWN.id,
    exercise: 'lat_pulldown' as ExerciseId,
    label: `${MOCK_LAT_PULLEDOWN.counts.flagged} reps flagged for review`,
  },
  {
    id: 'pe-03',
    at: '2026-12-05T18:47:00Z',
    kind: 'rep_not_scored',
    sessionId: MOCK_LAT_PULLEDOWN.id,
    exercise: 'lat_pulldown' as ExerciseId,
    label: `${MOCK_LAT_PULLEDOWN.counts.notScored} rep not scored · framing gate`,
  },
  {
    id: 'pe-04',
    at: '2026-12-03T17:12:00Z',
    kind: 'session_completed',
    sessionId: MOCK_DEADLIFT.id,
    exercise: 'deadlift' as ExerciseId,
    label: `Deadlift · ${MOCK_DEADLIFT.counts.total} reps counted`,
  },
  {
    id: 'pe-05',
    at: '2026-12-03T17:12:00Z',
    kind: 'reps_flagged',
    sessionId: MOCK_DEADLIFT.id,
    exercise: 'deadlift' as ExerciseId,
    label: `${MOCK_DEADLIFT.counts.flagged} reps flagged for review`,
  },
  {
    id: 'pe-06',
    at: '2026-12-01T07:36:00Z',
    kind: 'session_completed',
    sessionId: MOCK_PULL_UP.id,
    exercise: 'pull_up' as ExerciseId,
    label: `Pull up · ${MOCK_PULL_UP.counts.total} reps counted`,
  },
];

/* ------------------------------------------------------------ live capture
   Instant rule-based hints and model feedback, typed and mocked. Hints are
   allowed to land about a second in; model feedback stays pending in this
   build and is never presented as instant. */

const HINT_MESSAGES: Record<ExerciseId, string> = {
  barbell_curl: 'Wrist line moved outside the reference range in this rep window.',
  bench_press: 'Bar path drifted outside the reference range over the chest.',
  deadlift: 'Bar stayed on the reference line for the first half of the pull.',
  hammer_curl: 'Neutral wrist angle held inside the reference range.',
  lat_pulldown: 'Elbow path is inside the reference range for this window.',
  pull_up: 'Chin clearance reached the reference range.',
  push_up: 'Body line held inside the reference range.',
  shoulder_press: 'Elbow path moved outside the reference range.',
  squat: 'Knee travel stayed inside the reference range.',
};

export const MOCK_INSTANT_HINTS: InstantHint[] = EXERCISES.map((exercise) => ({
  id: `hint-${exercise.id}`,
  exercise: exercise.id,
  afterMs: 1000,
  message: HINT_MESSAGES[exercise.id],
  validator: 'not_run',
  latencyMs: 900,
}));

export const MOCK_MODEL_FEEDBACK: ModelFeedbackSample[] = EXERCISES.map((exercise) => ({
  id: `model-${exercise.id}`,
  exercise: exercise.id,
  state: 'pending',
  message: 'Detailed feedback has not been produced for this session.',
  provenance: 'Qwen vision model · pending',
  validator: 'pending',
  latencyMs: 0,
}));

/* ------------------------------------------------------------ reviewer queue
   Blinded queue built from the typed mock sessions. Counts-only movements carry
   no per-rep feedback, exactly as those sessions are reported elsewhere. */

export function buildReviewerItems(): ReviewerItem[] {
  const items: ReviewerItem[] = [];
  for (const session of MOCK_SESSIONS) {
    for (const rep of session.reps) {
      const hasNote = Boolean(rep.feedback || rep.gateReason);
      const countsSample = session.countsOnly && (rep.index === 3 || rep.index === 7);
      if (!hasNote && !countsSample) continue;
      items.push({
        id: `${session.id}-rep-${rep.index}`,
        exercise: session.exercise,
        repIndex: rep.index,
        startMs: rep.startMs,
        endMs: rep.endMs,
        status: rep.status,
        gateReason: rep.gateReason,
        feedbackText: rep.feedback?.message,
        provenance: rep.feedback?.label,
        validator: rep.feedback?.validator,
        latencyMs: rep.feedback?.latencyMs,
        countsOnly: session.countsOnly,
      });
    }
  }
  return items;
}

export const MOCK_REVIEWER_ITEMS: ReviewerItem[] = buildReviewerItems();

/* ------------------------------------------------------ evaluation overview */

/** Deadlift and pull up always report counts only. */
const COUNTS_ONLY_EXERCISES: ExerciseId[] = ['deadlift', 'pull_up'];

export function buildEvaluation(): EvaluationOverview {
  const coverage: CoverageRow[] = EXERCISES.map((exercise) => {
    const sessions = MOCK_SESSIONS.filter((s) => s.exercise === exercise.id);
    return {
      exercise: exercise.id,
      name: exercise.name,
      sessions: sessions.length,
      repsCounted: sessions.reduce((sum, s) => sum + s.counts.total, 0),
      flagged: sessions.reduce((sum, s) => sum + s.counts.flagged, 0),
      notScored: sessions.reduce((sum, s) => sum + s.counts.notScored, 0),
      countsOnly: COUNTS_ONLY_EXERCISES.includes(exercise.id),
    };
  });

  return {
    modelVersion: 'FORMA POSE 2.4.1',
    buildLabel: 'MOCK BUILD · TYPED DATA',
    generatedAt: '2026-12-06T09:00:00Z',
    coverage,
    queueTotal: MOCK_REVIEWER_ITEMS.length,
    note: 'Detection is validated, attribution is not.',
  };
}

export const MOCK_EVALUATION: EvaluationOverview = buildEvaluation();

/* ----------------------------------------------------------- weekly report */

const REPORT_NOW = new Date('2026-12-06T12:00:00Z');

export function buildWeeklyReport(): WeeklyReport {
  const sessions = MOCK_SESSIONS.filter((s) => isWithinDays(s.capturedAt, 7, REPORT_NOW));
  const flagged = sessions.reduce((sum, s) => sum + s.counts.flagged, 0);
  const repsCounted = sessions.reduce((sum, s) => sum + s.counts.total, 0);
  const notScored = sessions.reduce((sum, s) => sum + s.counts.notScored, 0);

  const rows: WeeklyExerciseRow[] = EXERCISES.map((exercise) => {
    const own = sessions.filter((s) => s.exercise === exercise.id);
    return {
      exercise: exercise.id,
      name: exercise.name,
      sessions: own.length,
      repsCounted: own.reduce((sum, s) => sum + s.counts.total, 0),
      flagged: own.reduce((sum, s) => sum + s.counts.flagged, 0),
      notScored: own.reduce((sum, s) => sum + s.counts.notScored, 0),
      countsOnly: COUNTS_ONLY_EXERCISES.includes(exercise.id),
    };
  });

  const bars: WeeklySessionBar[] = sessions.map((s) => ({
    id: s.id,
    label: formatStamp(s.capturedAt),
    exercise: s.exercise,
    reps: s.counts.total,
    flagged: s.counts.flagged,
  }));

  return {
    weekLabel: '01 DEC – 07 DEC 2026',
    sessions: sessions.length,
    repsCounted,
    flagged,
    notScored,
    headline: `${flaggedSummary(flagged)} across ${sessions.length} ${
      sessions.length === 1 ? 'session' : 'sessions'
    }.`,
    rows,
    bars,
  };
}

export const MOCK_WEEKLY_REPORT: WeeklyReport = buildWeeklyReport();

/* ------------------------------------------------------------ share cards
   Training data only. There is deliberately no form-result variant. */

export const MOCK_WORKOUT_SUMMARY: WorkoutSummaryCard = {
  id: 'share-workout-01',
  title: 'Lower body · week 49',
  weekLabel: '28 NOV – 04 DEC 2026',
  date: '04 DEC 2026',
  sets: 18,
  reps: 96,
  minutes: 52,
  caption: 'Lower body · week 49 — 18 sets, 96 reps, 52 minutes. Logged in FORMA.',
};

export const MOCK_PR: PrCard = {
  id: 'share-pr-01',
  exercise: 'deadlift',
  value: '140',
  unit: 'KG',
  date: '02 DEC 2026',
  note: 'TOP SET',
  caption: 'Deadlift personal record — 140 kg top set on 02 DEC 2026. Logged in FORMA.',
};

export const DEFAULT_NOTIFICATIONS: NotificationSettings = {
  weeklyReport: true,
  repFlagged: true,
  sessionComplete: true,
  modelFeedbackReady: true,
};

export const DEFAULT_SHARING: ShareSettings = {
  workoutSummary: true,
  pr: true,
};

/* ----------------------------------------------------------- onboarding */

export const EQUIPMENT_ITEMS: EquipmentItem[] = [
  { id: 'barbell', label: 'Barbell and plates', profiles: ['home_gym', 'commercial_gym'] },
  { id: 'dumbbells', label: 'Dumbbells', profiles: ['home_gym', 'commercial_gym'] },
  { id: 'bench', label: 'Flat bench', profiles: ['home_gym', 'commercial_gym'] },
  { id: 'rack', label: 'Squat rack', profiles: ['commercial_gym'] },
  { id: 'pullup_bar', label: 'Pull-up bar', profiles: ['home_gym'] },
  { id: 'cable', label: 'Cable stack', profiles: ['commercial_gym'] },
  { id: 'bands', label: 'Resistance bands', profiles: ['home_gym'] },
  { id: 'kettlebell', label: 'Kettlebells', profiles: ['home_gym'] },
  { id: 'machines', label: 'Weight machines', profiles: ['commercial_gym'] },
];

export const WORK_AROUND_AREAS: WorkAroundArea[] = [
  { id: 'shoulders', label: 'Shoulders', note: 'Pressing and overhead work' },
  { id: 'elbows', label: 'Elbows', note: 'Curling and gripping' },
  { id: 'wrists', label: 'Wrists', note: 'Bar and dumbbell loading' },
  { id: 'lower_back', label: 'Lower back', note: 'Hinge and carry work' },
  { id: 'knees', label: 'Knees', note: 'Squat and lunge depth' },
  { id: 'ankles', label: 'Ankles', note: 'Standing positions' },
];

export const DEFAULT_ONBOARDING: OnboardingAnswers = {
  goal: null,
  experience: null,
  equipment: [],
  equipmentProfile: null,
  daysPerWeek: 3,
  sessionMinutes: 45,
  workArounds: [],
  completedAt: null,
};

export const GOAL_OPTIONS: Array<{ id: Goal; label: string; detail: string }> = [
  { id: 'strength', label: 'Get stronger', detail: 'Barbell lifts, low reps, long rest' },
  { id: 'muscle', label: 'Build muscle', detail: 'Moderate reps, moderate rest' },
  { id: 'conditioning', label: 'Improve conditioning', detail: 'Timed work and circuits' },
  { id: 'consistency', label: 'Build the habit', detail: 'Short sessions you can repeat' },
];

export const EXPERIENCE_OPTIONS: Array<{ id: Experience; label: string; detail: string }> = [
  { id: 'new', label: 'New to training', detail: 'Under a year of regular lifting' },
  { id: 'returning', label: 'Coming back', detail: 'Trained before, paused for a while' },
  { id: 'regular', label: 'Train regularly', detail: 'Two or more sessions a week' },
  { id: 'advanced', label: 'Well trained', detail: 'Multiple years of structured lifting' },
];

/* --------------------------------------------------------------- home */

export const MOCK_TODAY_WORKOUT: TodayWorkout = {
  id: 'today-01',
  title: 'Lower body · strength',
  focus: 'Squat pattern and hinge',
  minutes: 48,
  changeNote: 'Shortened from 55 minutes because readiness was reported as lighter.',
  blocks: [
    { name: 'Squat', exerciseId: 'squat', supported: true, sets: 4, reps: '5', kind: 'reps' },
    { name: 'Deadlift', exerciseId: 'deadlift', supported: true, sets: 3, reps: '3', kind: 'reps' },
    { name: 'Hammer curl', exerciseId: 'hammer_curl', supported: true, sets: 3, reps: '10', kind: 'reps' },
    { name: 'Plank hold', exerciseId: null, supported: false, sets: 3, reps: '45 s', kind: 'timed' },
  ],
};

export const MOCK_READINESS: Readiness = {
  level: 'lighter',
  headline: 'Lighter session today',
  reason: 'Sleep 5.5 h and moderate soreness reported this week.',
  sleepHours: 5.5,
  soreness: 'moderate',
  note: 'General wellness guidance. Not medical advice.',
};

export const MOCK_ACTIVITY: ActivityDay[] = [
  { label: 'MON', sessions: 1, minutes: 48 },
  { label: 'TUE', sessions: 0, minutes: 0 },
  { label: 'WED', sessions: 1, minutes: 36 },
  { label: 'THU', sessions: 0, minutes: 0 },
  { label: 'FRI', sessions: 1, minutes: 52 },
  { label: 'SAT', sessions: 0, minutes: 0 },
  { label: 'SUN', sessions: 0, minutes: 0 },
];

export const MOCK_STEPS: StepsSummary = {
  value: 7420,
  goal: 8000,
  source: 'Manual entry — no source connected',
};

export const MOCK_WATER: WaterSummary = {
  goal: 8,
  glassLabel: 'GLASS',
};

/* ------------------------------------------------------------ workout */

export const PLATE_CONFIG: PlateConfig = {
  barKg: 20,
  plateSizes: [25, 20, 15, 10, 5, 2.5, 1.25],
};

export const MOCK_PERSONAL_BESTS: PersonalBest[] = [
  { key: 'squat', name: 'Squat', weightKg: 105, date: '28 NOV 2026' },
  { key: 'deadlift', name: 'Deadlift', weightKg: 140, date: '02 DEC 2026' },
  { key: 'bench_press', name: 'Bench press', weightKg: 85, date: '21 NOV 2026' },
  { key: 'barbell_curl', name: 'Barbell curl', weightKg: 32.5, date: '19 NOV 2026' },
  { key: 'hammer_curl', name: 'Hammer curl', weightKg: 20, date: '19 NOV 2026' },
  { key: 'shoulder_press', name: 'Shoulder press', weightKg: 40, date: '14 NOV 2026' },
  { key: 'lat_pulldown', name: 'Lat pulldown', weightKg: 60, date: '05 DEC 2026' },
  { key: 'pull_up', name: 'Pull up', weightKg: 0, date: '01 DEC 2026' },
  { key: 'push_up', name: 'Push up', weightKg: 0, date: '01 DEC 2026' },
];

function planned(weights: number[], reps: number[], seconds = 0): PlannedSet[] {
  return weights.map((weightKg, i) => ({ weightKg, reps: reps[i] ?? reps[reps.length - 1], seconds }));
}

export const MOCK_ROUTINES: Routine[] = [
  {
    id: 'routine-lower',
    name: 'Lower body · strength',
    focus: 'Squat and hinge',
    minutes: 48,
    profile: 'commercial_gym',
    exercises: [
      {
        id: 'rx-squat',
        name: 'Squat',
        exerciseId: 'squat',
        supported: true,
        kind: 'reps',
        equipment: 'Barbell and rack',
        restSeconds: 180,
        cues: ['Feet under hips', 'Brace before the descent', 'Drive the floor away'],
        planned: planned([90, 100, 105, 110], [5, 5, 5, 5]),
      },
      {
        id: 'rx-deadlift',
        name: 'Deadlift',
        exerciseId: 'deadlift',
        supported: true,
        kind: 'reps',
        equipment: 'Barbell',
        restSeconds: 210,
        cues: ['Bar over midfoot', 'Hips and shoulders rise together', 'Counts only in form review'],
        planned: planned([110, 125, 140], [3, 3, 3]),
      },
      {
        id: 'rx-hammer',
        name: 'Hammer curl',
        exerciseId: 'hammer_curl',
        supported: true,
        kind: 'reps',
        equipment: 'Dumbbells',
        restSeconds: 90,
        cues: ['Neutral wrist', 'Elbows stay at the ribs'],
        planned: planned([18, 20, 20], [10, 10, 10]),
      },
      {
        id: 'rx-plank',
        name: 'Plank hold',
        exerciseId: null,
        supported: false,
        kind: 'timed',
        equipment: 'Bodyweight',
        restSeconds: 60,
        cues: ['Ribs down', 'Breathe through the hold'],
        planned: planned([0, 0, 0], [0, 0, 0], 45),
      },
    ],
  },
  {
    id: 'routine-upper',
    name: 'Upper body · push and pull',
    focus: 'Press and pull',
    minutes: 42,
    profile: 'home_gym',
    exercises: [
      {
        id: 'rx-bench',
        name: 'Bench press',
        exerciseId: 'bench_press',
        supported: true,
        kind: 'reps',
        equipment: 'Barbell and bench',
        restSeconds: 150,
        cues: ['Shoulders on the bench', 'Bar path over the chest'],
        planned: planned([60, 70, 80], [6, 6, 5]),
      },
      {
        id: 'rx-pulldown',
        name: 'Lat pulldown',
        exerciseId: 'lat_pulldown',
        supported: true,
        kind: 'reps',
        equipment: 'Cable stack',
        restSeconds: 90,
        cues: ['Elbows lead', 'Stop at the ribs'],
        planned: planned([55, 60, 60], [10, 10, 8]),
      },
      {
        id: 'rx-press',
        name: 'Shoulder press',
        exerciseId: 'shoulder_press',
        supported: true,
        kind: 'reps',
        equipment: 'Dumbbells',
        restSeconds: 90,
        cues: ['Wrists over elbows', 'Do not shrug'],
        planned: planned([32, 36, 36], [8, 8, 8]),
      },
    ],
  },
  {
    id: 'routine-home',
    name: 'Home gym · full body',
    focus: 'Whole body, one dumbbell pair',
    minutes: 32,
    profile: 'home_gym',
    exercises: [
      {
        id: 'rx-home-curl',
        name: 'Barbell curl',
        exerciseId: 'barbell_curl',
        supported: true,
        kind: 'reps',
        equipment: 'Barbell',
        restSeconds: 75,
        cues: ['Elbows at the ribs', 'Lower slowly'],
        planned: planned([25, 30, 30], [10, 10, 10]),
      },
      {
        id: 'rx-home-pushup',
        name: 'Push up',
        exerciseId: 'push_up',
        supported: true,
        kind: 'reps',
        equipment: 'Bodyweight',
        restSeconds: 60,
        cues: ['Body in one line', 'Elbows at 45 degrees'],
        planned: planned([0, 0, 0], [12, 12, 10]),
      },
      {
        id: 'rx-home-timed',
        name: 'Farmer carry',
        exerciseId: null,
        supported: false,
        kind: 'timed',
        equipment: 'Kettlebells',
        restSeconds: 60,
        cues: ['Tall posture', 'Short steps'],
        planned: planned([0, 0], [0, 0], 40),
      },
    ],
  },
];

/* ------------------------------------------------------------ library */

export const MOCK_LIBRARY: LibraryExercise[] = [
  {
    id: 'lib-squat',
    name: 'Squat',
    supported: true,
    exerciseId: 'squat',
    equipment: 'Barbell and rack',
    animationSlot: 'ANIM-01',
    howTo: [
      'Walk the bar out and set it across the upper back.',
      'Brace, descend until the hip crease passes the knee, drive up.',
    ],
    cues: ['Feet under hips', 'Knees track over the toes', 'Keep the bar over midfoot'],
    placement: [
      'Front-on camera at hip height.',
      'Stand 3 m back so bar to ankles stay in frame.',
      'Keep the floor under the feet visible.',
    ],
  },
  {
    id: 'lib-deadlift',
    name: 'Deadlift',
    supported: true,
    exerciseId: 'deadlift',
    equipment: 'Barbell',
    animationSlot: 'ANIM-02',
    howTo: ['Stand with the bar over midfoot.', 'Take the slack out, stand to a tall position.'],
    cues: ['Bar stays close', 'Hips and shoulders rise together'],
    placement: ['Side-on camera at hip height.', 'About 3 m back.'],
  },
  {
    id: 'lib-row',
    name: 'Barbell row',
    supported: false,
    exerciseId: null,
    equipment: 'Barbell',
    animationSlot: 'ANIM-03',
    howTo: ['Hinge to roughly 45 degrees.', 'Pull the bar to the lower ribs.'],
    cues: ['Elbows close to the body', 'No jerking the bar'],
    placement: null,
  },
  {
    id: 'lib-legpress',
    name: 'Leg press',
    supported: false,
    exerciseId: null,
    equipment: 'Weight machines',
    animationSlot: 'ANIM-04',
    howTo: ['Set the feet shoulder width.', 'Lower until the knees reach 90 degrees, press away.'],
    cues: ['Knees track the toes', 'Keep lower back on the pad'],
    placement: null,
  },
  {
    id: 'lib-hipthrust',
    name: 'Hip thrust',
    supported: false,
    exerciseId: null,
    equipment: 'Barbell and bench',
    animationSlot: 'ANIM-05',
    howTo: ['Upper back on the bench.', 'Drive through the heels to a tall hip.'],
    cues: ['Ribs down', 'Pause at the top'],
    placement: null,
  },
  {
    id: 'lib-facepull',
    name: 'Face pull',
    supported: false,
    exerciseId: null,
    equipment: 'Cable stack',
    animationSlot: 'ANIM-06',
    howTo: ['Set the rope at face height.', 'Pull towards the brow, elbows high.'],
    cues: ['Slow return', 'Do not shrug'],
    placement: null,
  },
];

/* ----------------------------------------------------------- programs */

export const MOCK_PROGRAMS: Program[] = [
  {
    id: 'prog-foundations',
    name: 'Foundations',
    focus: 'Barbell patterns, three days a week',
    weeks: 8,
    daysPerWeek: 3,
    profiles: ['commercial_gym', 'home_gym'],
    summary: 'Squat, hinge, press and pull in every session. Rest long on the barbell work.',
  },
  {
    id: 'prog-upper-lower',
    name: 'Upper / lower',
    focus: 'Four sessions, split by region',
    weeks: 10,
    daysPerWeek: 4,
    profiles: ['commercial_gym'],
    summary: 'Two upper and two lower days. Volume climbs across the block.',
  },
  {
    id: 'prog-home',
    name: 'Home gym full body',
    focus: 'One dumbbell pair, three sessions',
    weeks: 6,
    daysPerWeek: 3,
    profiles: ['home_gym'],
    summary: 'Whole body each day with timed carries and band work.',
  },
];

export const MOCK_ADAPTIVE_PLAN: AdaptivePlan = {
  programId: 'prog-foundations',
  programName: 'Foundations',
  todayTitle: 'Session 7 · lower body',
  focus: 'Squat pattern and hinge',
  minutes: 48,
  changes: [
    {
      id: 'change-rest',
      title: 'Rest day moved to Thursday',
      detail: 'You logged three sessions this week, so the planned rest day shifted to keep four days between hinge sessions.',
    },
    {
      id: 'change-length',
      title: 'Session shortened to 48 minutes',
      detail: 'Readiness was reported as lighter, so the fourth squat set was dropped rather than the hinge work.',
    },
    {
      id: 'change-order',
      title: 'Squat stays first',
      detail: 'Squat precedes the hinge because both are barbell lifts and the plan keeps the heavier pattern early.',
    },
  ],
  blocks: MOCK_TODAY_WORKOUT.blocks,
};

/* --------------------------------------------- streaks and challenges */

export const MOCK_STREAK: StreakSummary = {
  current: 6,
  longest: 14,
  activeDays: 23,
  weekLabel: '01 DEC – 07 DEC 2026',
};

export const MOCK_CHALLENGES: Challenge[] = [
  {
    id: 'chal-sessions',
    name: 'Three sessions this week',
    detail: 'Logged sessions count towards this. Rest days do not break it.',
    progress: 2,
    target: 3,
    unit: 'SESSIONS',
  },
  {
    id: 'chal-minutes',
    name: '150 active minutes',
    detail: 'Minutes from logged workouts only.',
    progress: 96,
    target: 150,
    unit: 'MINUTES',
  },
  {
    id: 'chal-steps',
    name: '40,000 steps',
    detail: 'Manual entries count. No source is connected.',
    progress: 28400,
    target: 40000,
    unit: 'STEPS',
  },
];

/* ------------------------------------------------------------- progress */

export const MOCK_PROGRESS: ProgressData = {
  volume: [
    { label: 'W44', volumeKg: 8400, sessions: 3 },
    { label: 'W45', volumeKg: 9150, sessions: 3 },
    { label: 'W46', volumeKg: 8700, sessions: 2 },
    { label: 'W47', volumeKg: 10250, sessions: 4 },
    { label: 'W48', volumeKg: 11400, sessions: 4 },
    { label: 'W49', volumeKg: 12050, sessions: 4 },
  ],
  strength: [
    { label: 'W44', topSetKg: 95 },
    { label: 'W45', topSetKg: 100 },
    { label: 'W46', topSetKg: 100 },
    { label: 'W47', topSetKg: 105 },
    { label: 'W48', topSetKg: 105 },
    { label: 'W49', topSetKg: 110 },
  ],
  oneRepMax: [
    { label: 'W44', estimateKg: 108.5 },
    { label: 'W45', estimateKg: 111.7 },
    { label: 'W46', estimateKg: 111.7 },
    { label: 'W47', estimateKg: 116.8 },
    { label: 'W48', estimateKg: 116.8 },
    { label: 'W49', estimateKg: 122.8 },
  ],
  measurements: [
    { date: '04 NOV 2026', label: 'BODYWEIGHT', value: 78.4, unit: 'KG' },
    { date: '18 NOV 2026', label: 'BODYWEIGHT', value: 78.9, unit: 'KG' },
    { date: '02 DEC 2026', label: 'BODYWEIGHT', value: 79.3, unit: 'KG' },
    { date: '04 NOV 2026', label: 'WAIST', value: 84, unit: 'CM' },
    { date: '18 NOV 2026', label: 'WAIST', value: 83.5, unit: 'CM' },
    { date: '02 DEC 2026', label: 'WAIST', value: 83, unit: 'CM' },
  ],
  photos: [
    {
      id: 'photo-01',
      date: '04 NOV 2026',
      slot: 'SLOT 01',
      src: '/assets/progress-01.png',
      alt: 'Progress photo slot 01, standing front pose',
      note: 'Standing front pose, same framing and lighting.',
    },
    {
      id: 'photo-02',
      date: '02 DEC 2026',
      slot: 'SLOT 02',
      src: '/assets/progress-02.png',
      alt: 'Progress photo slot 02, same pose eight weeks later',
      note: 'Same pose, same framing, eight weeks later.',
    },
  ],
  calendar: Array.from({ length: 28 }, (_, i) => {
    const day = i + 1;
    const state: CalendarDayState = [3, 7, 10, 14, 17, 21, 24, 28].includes(day)
      ? 'logged'
      : [5, 12, 19, 26].includes(day)
        ? 'planned'
        : 'rest';
    return {
      date: `2026-11-${String(day).padStart(2, '0')}`,
      day,
      state,
      minutes: state === 'logged' ? [48, 36, 52, 44, 58, 41, 47, 62][[3, 7, 10, 14, 17, 21, 24, 28].indexOf(day)] : 0,
    };
  }),
  prHistory: [
    { id: 'pr-1', exercise: 'deadlift', name: 'Deadlift', weightKg: 140, date: '02 DEC 2026' },
    { id: 'pr-2', exercise: 'squat', name: 'Squat', weightKg: 105, date: '28 NOV 2026' },
    { id: 'pr-3', exercise: 'bench_press', name: 'Bench press', weightKg: 85, date: '21 NOV 2026' },
    { id: 'pr-4', exercise: 'lat_pulldown', name: 'Lat pulldown', weightKg: 60, date: '05 DEC 2026' },
    { id: 'pr-5', exercise: 'shoulder_press', name: 'Shoulder press', weightKg: 40, date: '14 NOV 2026' },
    { id: 'pr-6', exercise: 'barbell_curl', name: 'Barbell curl', weightKg: 32.5, date: '19 NOV 2026' },
  ],
  muscleGroups: [
    { group: 'Quads', sessions: 6, sets: 24 },
    { group: 'Hamstrings', sessions: 5, sets: 18 },
    { group: 'Back', sessions: 7, sets: 31 },
    { group: 'Chest', sessions: 4, sets: 16 },
    { group: 'Shoulders', sessions: 5, sets: 19 },
    { group: 'Arms', sessions: 4, sets: 14 },
  ],
};

/* ------------------------------------------------------------ nutrition */

export const MOCK_NUTRITION: NutritionData = {
  meals: [
    {
      id: 'meal-1',
      name: 'Oats, whey and berries',
      time: '07:40',
      slot: 'breakfast',
      source: 'manual',
      macros: { calories: 520, proteinG: 38, carbsG: 64, fatG: 12 },
    },
    {
      id: 'meal-2',
      name: 'Chicken, rice and greens',
      time: '13:10',
      slot: 'lunch',
      source: 'barcode',
      macros: { calories: 680, proteinG: 52, carbsG: 72, fatG: 14 },
    },
    {
      id: 'meal-3',
      name: 'Salmon, potato and salad',
      time: '19:30',
      slot: 'dinner',
      source: 'photo',
      macros: { calories: 610, proteinG: 44, carbsG: 48, fatG: 22 },
    },
    {
      id: 'meal-4',
      name: 'Greek yoghurt and nuts',
      time: '22:00',
      slot: 'snack',
      source: 'manual',
      macros: { calories: 280, proteinG: 22, carbsG: 18, fatG: 14 },
    },
  ],
  targets: { calories: 2600, proteinG: 160, carbsG: 280, fatG: 80 },
  waterGoal: 8,
  barcodeSteps: [
    'Point the camera at the barcode and hold still.',
    'The mock lookup returns a product and a serving size.',
    'Confirm the serving, then the meal is added to the log.',
  ],
  photoSteps: [
    'Frame the whole plate in one shot.',
    'The mock estimate returns portion sizes and macros.',
    'Adjust the portions, then the meal is added to the log.',
  ],
};

/* ------------------------------------------------------------- recovery */

export const MOCK_RECOVERY: RecoveryData = {
  nights: [
    { date: '01 DEC', label: 'MON', hours: 6.5 },
    { date: '02 DEC', label: 'TUE', hours: 7.5 },
    { date: '03 DEC', label: 'WED', hours: 5.5 },
    { date: '04 DEC', label: 'THU', hours: 8 },
    { date: '05 DEC', label: 'FRI', hours: 7 },
    { date: '06 DEC', label: 'SAT', hours: 6 },
  ],
  targetHours: 7.5,
  sorenessAreas: ['Quads', 'Hamstrings', 'Back', 'Chest', 'Shoulders'],
  suggestion: 'Rest day suggested for Sunday',
  suggestionDetail:
    'Two nights under the 7.5 h target and moderate soreness reported in quads and back. Sunday is clear in the plan, so it stays a rest day.',
};

/* ------------------------------------------------------- profile extras */

export const MOCK_DEVICES: DeviceEntry[] = [
  { id: 'apple-health', name: 'Apple Health', state: 'connected', detail: 'Steps and sleep', syncs: '06 DEC 2026' },
  { id: 'garmin', name: 'Garmin', state: 'available', detail: 'Activity and sleep', syncs: 'never' },
  { id: 'oura', name: 'Oura', state: 'connected', detail: 'Sleep and readiness', syncs: '06 DEC 2026' },
  { id: 'whoop', name: 'Whoop', state: 'unavailable', detail: 'Recovery and strain', syncs: 'not supported here' },
  { id: 'fitbit', name: 'Fitbit', state: 'available', detail: 'Steps and sleep', syncs: 'never' },
];

export const RETENTION_OPTIONS: RetentionOption[] = [
  { id: '30', label: '30 DAYS', detail: 'Reviews and logs removed after 30 days' },
  { id: '90', label: '90 DAYS', detail: 'Default. Removes reviews and logs after 90 days' },
  { id: '365', label: '365 DAYS', detail: 'Keeps a year of history' },
  { id: 'forever', label: 'UNTIL DELETION', detail: 'Keeps everything until you delete it' },
];

export const DEFAULT_REMINDERS: ReminderSettings = {
  sessionReminder: true,
  restDayReminder: true,
  waterReminder: false,
  reviewReminder: true,
};

export const GOAL_LABELS: Array<{ id: Goal; label: string }> = [
  { id: 'strength', label: 'Get stronger' },
  { id: 'muscle', label: 'Build muscle' },
  { id: 'conditioning', label: 'Improve conditioning' },
  { id: 'consistency', label: 'Build the habit' },
];
