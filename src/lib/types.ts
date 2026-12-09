/**
 * Typed mock data layer.
 *
 * These shapes are the contract a real FastAPI backend will serve later.
 * Nothing here is a measurement: every number is authored mock data so the
 * interface can be built and reviewed honestly before analysis exists.
 */
import type { ExerciseId } from './poses';

export type RepStatus = 'matched' | 'flagged' | 'not_scored';

export type FeedbackSource =
  | 'qwen_vision_model'
  | 'rule_based_fallback'
  | 'pending'
  | 'skipped'
  | 'error';

export type ValidatorStatus = 'passed' | 'flagged' | 'pending' | 'not_run';

export interface Feedback {
  source: FeedbackSource;
  /** Short provenance label rendered next to the marker. */
  label: string;
  /** Plain-language observation. Never a cause, never a score. */
  message: string;
  /** Validator state for this observation. */
  validator: ValidatorStatus;
  /** Time the feedback took, in milliseconds. */
  latencyMs: number;
}

export interface Rep {
  /** 1-based rep number within the session. */
  index: number;
  /** Milliseconds from session start. */
  startMs: number;
  endMs: number;
  status: RepStatus;
  /** Required when status is 'not_scored' — why the rep was not scored. */
  gateReason?: string;
  /** Absent when the rep was not scored or feedback has not been produced. */
  feedback?: Feedback;
}

export interface SessionCounts {
  total: number;
  matched: number;
  flagged: number;
  notScored: number;
}

export interface Session {
  id: string;
  exercise: ExerciseId;
  title: string;
  /** ISO timestamp of capture. */
  capturedAt: string;
  durationMs: number;
  /** True when this movement reports counts only — no percentages, no per-rep detail. */
  countsOnly: boolean;
  counts: SessionCounts;
  /** Exact plain-language summary, built from counts. */
  summary: string;
  reps: Rep[];
  provenance: string;
}

export type ProgressEventKind =
  | 'session_completed'
  | 'reps_flagged'
  | 'rep_not_scored';

export interface ProgressEvent {
  id: string;
  at: string;
  kind: ProgressEventKind;
  sessionId: string;
  exercise: ExerciseId;
  label: string;
}

/** Upload intent captured by the Phase 1 form. Nothing is transmitted. */
export interface ReviewRequest {
  exercise: ExerciseId;
  fileName: string;
  fileSizeBytes: number;
  durationMs: number | null;
  faceMask: boolean;
  submittedAt: string;
}

/**
 * Instant, rule-based hint. This is the only feedback allowed to appear about
 * a second into a rep window.
 */
export interface InstantHint {
  id: string;
  exercise: ExerciseId;
  /** Milliseconds after capture start before the hint may appear. */
  afterMs: number;
  validator: ValidatorStatus;
  latencyMs: number;
  /** A measurement signal, never a cause and never a verdict. */
  message: string;
}

export type ModelFeedbackState = 'pending' | 'ready' | 'not_produced';

/**
 * Model feedback is never instant. It is pending first and ready only once it
 * has actually arrived, with provenance attached.
 */
export interface ModelFeedbackSample {
  id: string;
  exercise: ExerciseId;
  state: ModelFeedbackState;
  message: string;
  provenance?: string;
  validator: ValidatorStatus;
  latencyMs: number;
}

/* --------------------------------------------------------- reviewer mode */

export type RatingValue = 1 | 2 | 3 | 4 | 5;

export interface RatingDimensions {
  relevance: number | null;
  correctness: number | null;
  consequences: number | null;
  grounding: number | null;
}

export type FaultType = 'none' | 'keypoints' | 'occlusion' | 'timing' | 'attribution' | 'other';

/**
 * One blinded rep in the reviewer queue. Ground-truth vocabulary is never part
 * of this shape, so it cannot leak into the UI.
 */
export interface ReviewerItem {
  id: string;
  exercise: ExerciseId;
  repIndex: number;
  startMs: number;
  endMs: number;
  status: RepStatus;
  gateReason?: string;
  feedbackText?: string;
  provenance?: string;
  validator?: ValidatorStatus;
  latencyMs?: number;
  /** Counts-only movements carry no per-rep feedback. */
  countsOnly: boolean;
}

export interface ReviewerAnswer {
  itemId: string;
  ratings: RatingDimensions;
  faultPresent: boolean | null;
  faultType: FaultType | null;
  comment: string;
  savedAt: string | null;
}

/* --------------------------------------------------- evaluation overview */

export interface CoverageRow {
  exercise: ExerciseId;
  name: string;
  sessions: number;
  repsCounted: number;
  flagged: number;
  notScored: number;
  countsOnly: boolean;
}

export interface EvaluationOverview {
  modelVersion: string;
  buildLabel: string;
  generatedAt: string;
  coverage: CoverageRow[];
  queueTotal: number;
  note: string;
}

/* ------------------------------------------------------ weekly report */

export interface WeeklyExerciseRow {
  exercise: ExerciseId;
  name: string;
  sessions: number;
  repsCounted: number;
  flagged: number;
  notScored: number;
  countsOnly: boolean;
}

export interface WeeklySessionBar {
  id: string;
  label: string;
  exercise: ExerciseId;
  reps: number;
  flagged: number;
}

export interface WeeklyReport {
  weekLabel: string;
  sessions: number;
  repsCounted: number;
  flagged: number;
  notScored: number;
  headline: string;
  rows: WeeklyExerciseRow[];
  bars: WeeklySessionBar[];
}

/* ------------------------------------------------------- share cards */

export interface WorkoutSummaryCard {
  id: string;
  title: string;
  weekLabel: string;
  date: string;
  sets: number;
  reps: number;
  minutes: number;
  caption: string;
}

export interface PrCard {
  id: string;
  exercise: ExerciseId;
  value: string;
  unit: string;
  date: string;
  note: string;
  caption: string;
}

/* -------------------------------------------------------- settings */

export type NotificationSettings = {
  weeklyReport: boolean;
  repFlagged: boolean;
  sessionComplete: boolean;
  modelFeedbackReady: boolean;
};

export type ShareSettings = {
  workoutSummary: boolean;
  pr: boolean;
};

/* -------------------------------------------------------- onboarding */

export type EquipmentProfile = 'home_gym' | 'commercial_gym';
export type Goal = 'strength' | 'muscle' | 'conditioning' | 'consistency';
export type Experience = 'new' | 'returning' | 'regular' | 'advanced';

export interface EquipmentItem {
  id: string;
  label: string;
  profiles: EquipmentProfile[];
}

export interface WorkAroundArea {
  id: string;
  label: string;
  note: string;
}

export interface OnboardingAnswers {
  goal: Goal | null;
  experience: Experience | null;
  equipment: string[];
  equipmentProfile: EquipmentProfile | null;
  daysPerWeek: number;
  sessionMinutes: number;
  workArounds: string[];
  completedAt: string | null;
}

/* -------------------------------------------------------------- home */

export interface TodayWorkout {
  id: string;
  title: string;
  focus: string;
  minutes: number;
  changeNote: string | null;
  blocks: Array<{
    name: string;
    exerciseId: ExerciseId | null;
    supported: boolean;
    sets: number;
    reps: string;
    kind: 'reps' | 'timed';
  }>;
}

export interface Readiness {
  /** What to do today. General wellness guidance, never medical advice. */
  level: 'lighter' | 'normal' | 'rest';
  headline: string;
  reason: string;
  sleepHours: number;
  soreness: 'low' | 'moderate' | 'high';
  note: string;
}

export interface ActivityDay {
  label: string;
  sessions: number;
  minutes: number;
}

export interface StepsSummary {
  value: number;
  goal: number;
  source: string;
}

export interface WaterSummary {
  goal: number;
  glassLabel: string;
}

/* ----------------------------------------------------------- workout */

export type SetKind = 'reps' | 'timed';

export interface SetEntry {
  id: string;
  weightKg: number;
  reps: number;
  seconds: number;
  rpe: number | null;
  logged: boolean;
}

export interface PlannedSet {
  weightKg: number;
  reps: number;
  seconds: number;
}

export interface WorkoutExercise {
  id: string;
  name: string;
  exerciseId: ExerciseId | null;
  supported: boolean;
  kind: SetKind;
  equipment: string;
  restSeconds: number;
  cues: string[];
  planned: PlannedSet[];
}

export interface Routine {
  id: string;
  name: string;
  focus: string;
  minutes: number;
  profile: EquipmentProfile;
  exercises: WorkoutExercise[];
}

export interface CustomExercise {
  id: string;
  name: string;
  kind: SetKind;
  createdAt: string;
}

export interface PersonalBest {
  key: string;
  name: string;
  weightKg: number;
  date: string;
}

export interface PlateConfig {
  barKg: number;
  plateSizes: number[];
}

/* ---------------------------------------------------------- library */

export interface LibraryExercise {
  id: string;
  name: string;
  /** True only for the nine movements Form Review supports. */
  supported: boolean;
  exerciseId: ExerciseId | null;
  equipment: string;
  animationSlot: string;
  howTo: string[];
  cues: string[];
  /** Phone placement guide. Only meaningful where form review exists. */
  placement: string[] | null;
}

/* ---------------------------------------------------------- programs */

export interface Program {
  id: string;
  name: string;
  focus: string;
  weeks: number;
  daysPerWeek: number;
  profiles: EquipmentProfile[];
  summary: string;
}

export interface PlanChange {
  id: string;
  title: string;
  detail: string;
}

export interface AdaptivePlan {
  programId: string;
  programName: string;
  todayTitle: string;
  focus: string;
  minutes: number;
  changes: PlanChange[];
  blocks: TodayWorkout['blocks'];
}

/* --------------------------------------------- streaks and challenges */

export interface StreakSummary {
  current: number;
  longest: number;
  activeDays: number;
  weekLabel: string;
}

export interface Challenge {
  id: string;
  name: string;
  detail: string;
  progress: number;
  target: number;
  unit: string;
}

/* ------------------------------------------------------------- progress */

export interface VolumePoint {
  label: string;
  volumeKg: number;
  sessions: number;
}

export interface StrengthPoint {
  label: string;
  topSetKg: number;
}

export interface OneRepMaxPoint {
  label: string;
  estimateKg: number;
}

export interface MeasurementEntry {
  date: string;
  label: string;
  value: number;
  unit: string;
}

export interface ProgressPhoto {
  id: string;
  date: string;
  slot: string;
  src: string;
  alt: string;
  note: string;
}

export type CalendarDayState = 'logged' | 'rest' | 'planned';

export interface CalendarDay {
  date: string;
  day: number;
  state: CalendarDayState;
  minutes: number;
}

export interface PrHistoryEntry {
  id: string;
  exercise: ExerciseId;
  name: string;
  weightKg: number;
  date: string;
}

export interface MuscleGroupRow {
  group: string;
  sessions: number;
  sets: number;
}

export interface ProgressData {
  volume: VolumePoint[];
  strength: StrengthPoint[];
  oneRepMax: OneRepMaxPoint[];
  measurements: MeasurementEntry[];
  photos: ProgressPhoto[];
  calendar: CalendarDay[];
  prHistory: PrHistoryEntry[];
  muscleGroups: MuscleGroupRow[];
}

/* ------------------------------------------------------------ nutrition */

export interface MacroTotals {
  calories: number;
  proteinG: number;
  carbsG: number;
  fatG: number;
}

export type MealSlot = 'breakfast' | 'lunch' | 'dinner' | 'snack';
export type MealSource = 'manual' | 'barcode' | 'photo';

export interface MealEntry {
  id: string;
  name: string;
  time: string;
  slot: MealSlot;
  source: MealSource;
  macros: MacroTotals;
}

export interface NutritionData {
  meals: MealEntry[];
  targets: MacroTotals;
  waterGoal: number;
  barcodeSteps: string[];
  photoSteps: string[];
}

/* ------------------------------------------------------------- recovery */

export interface SleepNight {
  date: string;
  label: string;
  hours: number;
}

export interface RecoveryData {
  nights: SleepNight[];
  targetHours: number;
  sorenessAreas: string[];
  suggestion: string;
  suggestionDetail: string;
}

/* ------------------------------------------------------- profile extras */

export type Units = 'kg' | 'lb';

export type ReminderSettings = {
  sessionReminder: boolean;
  restDayReminder: boolean;
  waterReminder: boolean;
  reviewReminder: boolean;
};

export type DeviceState = 'connected' | 'available' | 'unavailable';

export interface DeviceEntry {
  id: string;
  name: string;
  state: DeviceState;
  detail: string;
  syncs: string;
}

export interface RetentionOption {
  id: string;
  label: string;
  detail: string;
}

export interface ProfileSettings {
  units: Units;
  goal: Goal | null;
  retention: string;
  faceMaskDefault: boolean;
  reminders: ReminderSettings;
}
