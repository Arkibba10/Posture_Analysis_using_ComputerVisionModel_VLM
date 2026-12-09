/**
 * Mock data access layer.
 *
 * Every screen reads through these functions so a real FastAPI backend can be
 * dropped in by swapping the bodies — the signatures and return types stay.
 */
import {
  MOCK_ACTIVITY,
  MOCK_DEVICES,
  MOCK_NUTRITION,
  MOCK_PROGRESS,
  MOCK_RECOVERY,
  MOCK_ADAPTIVE_PLAN,
  MOCK_CHALLENGES,
  EQUIPMENT_ITEMS,
  MOCK_EVALUATION,
  MOCK_EVENTS,
  EXPERIENCE_OPTIONS,
  GOAL_OPTIONS,
  WORK_AROUND_AREAS,
  MOCK_INSTANT_HINTS,
  MOCK_LIBRARY,
  MOCK_MODEL_FEEDBACK,
  MOCK_PERSONAL_BESTS,
  PLATE_CONFIG,
  MOCK_PR,
  MOCK_PROGRAMS,
  MOCK_READINESS,
  MOCK_REVIEWER_ITEMS,
  MOCK_ROUTINES,
  MOCK_SESSIONS,
  MOCK_STEPS,
  MOCK_STREAK,
  MOCK_TODAY_WORKOUT,
  MOCK_WATER,
  MOCK_WEEKLY_REPORT,
  MOCK_WORKOUT_SUMMARY,
} from './mock';
import type {
  ActivityDay,
  AdaptivePlan,
  Challenge,
  CoverageRow,
  DeviceEntry,
  EquipmentItem,
  EquipmentProfile,
  NutritionData,
  ProgressData,
  RecoveryData,
  EvaluationOverview,
  Experience,
  Goal,
  WorkAroundArea,
  InstantHint,
  LibraryExercise,
  ModelFeedbackSample,
  PersonalBest,
  PlateConfig,
  PrCard,
  Program,
  ProgressEvent,
  Readiness,
  ReviewerItem,
  Routine,
  Session,
  StepsSummary,
  StreakSummary,
  TodayWorkout,
  WaterSummary,
  WeeklyReport,
  WorkoutSummaryCard,
} from './types';
import type { ExerciseId } from './poses';

const LATENCY_MS = 320;

function wait<T>(value: T): Promise<T> {
  return new Promise((resolve) => setTimeout(() => resolve(value), LATENCY_MS));
}

export async function getSessions(): Promise<Session[]> {
  const sessions = [...MOCK_SESSIONS].sort(
    (a, b) => new Date(b.capturedAt).getTime() - new Date(a.capturedAt).getTime(),
  );
  return wait(sessions);
}

export async function getSession(id: string): Promise<Session | undefined> {
  return wait(MOCK_SESSIONS.find((s) => s.id === id));
}

export async function getProgressEvents(): Promise<ProgressEvent[]> {
  const events = [...MOCK_EVENTS].sort(
    (a, b) => new Date(b.at).getTime() - new Date(a.at).getTime(),
  );
  return wait(events);
}

/** Instant rule-based hint for a movement. Mocked, and labelled as such in the UI. */
export async function getInstantHint(exercise: ExerciseId): Promise<InstantHint | undefined> {
  return wait(MOCK_INSTANT_HINTS.find((h) => h.exercise === exercise));
}

/** Model feedback for a movement. Pending in this build — never presented as instant. */
export async function getModelFeedback(exercise: ExerciseId): Promise<ModelFeedbackSample | undefined> {
  return wait(MOCK_MODEL_FEEDBACK.find((f) => f.exercise === exercise));
}

/** Blinded reviewer queue. Ground-truth vocabulary is not part of this shape. */
export async function getReviewerItems(): Promise<ReviewerItem[]> {
  return wait(MOCK_REVIEWER_ITEMS);
}

/** Evaluation overview: model version and nine-exercise coverage. */
export async function getEvaluation(): Promise<EvaluationOverview> {
  return wait(MOCK_EVALUATION);
}

/** Weekly form report, counts only. */
export async function getWeeklyReport(): Promise<WeeklyReport> {
  return wait(MOCK_WEEKLY_REPORT);
}

/** Share cards. Training data only — form results are never shareable. */
export async function getShareCards(): Promise<{ workout: WorkoutSummaryCard; pr: PrCard }> {
  return wait({ workout: MOCK_WORKOUT_SUMMARY, pr: MOCK_PR });
}

export const DATA_LABEL = 'Typed mock data';

/** Onboarding: equipment inventory, work-around areas and the option lists. */
export async function getOnboardingOptions(): Promise<{
  equipment: EquipmentItem[];
  workArounds: WorkAroundArea[];
  goals: Array<{ id: Goal; label: string; detail: string }>;
  experience: Array<{ id: Experience; label: string; detail: string }>;
}> {
  return wait({
    equipment: EQUIPMENT_ITEMS,
    workArounds: WORK_AROUND_AREAS,
    goals: GOAL_OPTIONS,
    experience: EXPERIENCE_OPTIONS,
  });
}

/** Home widgets: today's session, readiness, activity, steps and water. */
export async function getHomeWidgets(): Promise<{
  today: TodayWorkout;
  readiness: Readiness;
  activity: ActivityDay[];
  steps: StepsSummary;
  water: WaterSummary;
}> {
  return wait({
    today: MOCK_TODAY_WORKOUT,
    readiness: MOCK_READINESS,
    activity: MOCK_ACTIVITY,
    steps: MOCK_STEPS,
    water: MOCK_WATER,
  });
}

/** Equipment profile inventory for the home gym / commercial gym switch. */
export async function getEquipmentProfile(profile: EquipmentProfile): Promise<EquipmentItem[]> {
  return wait(EQUIPMENT_ITEMS.filter((item) => item.profiles.includes(profile)));
}

/** Workout library: routines, personal bests and plate configuration. */
export async function getWorkoutData(): Promise<{
  routines: Routine[];
  bests: PersonalBest[];
  plates: PlateConfig;
}> {
  return wait({ routines: MOCK_ROUTINES, bests: MOCK_PERSONAL_BESTS, plates: PLATE_CONFIG });
}

/** Exercise library, including movements outside the nine. */
export async function getLibrary(): Promise<LibraryExercise[]> {
  return wait(MOCK_LIBRARY);
}

/** Programs and the adaptive plan with its change reasons. */
export async function getPrograms(): Promise<{ programs: Program[]; plan: AdaptivePlan }> {
  return wait({ programs: MOCK_PROGRAMS, plan: MOCK_ADAPTIVE_PLAN });
}

/** Streaks and challenges. General fitness side only. */
export async function getStreaks(): Promise<{ streak: StreakSummary; challenges: Challenge[] }> {
  return wait({ streak: MOCK_STREAK, challenges: MOCK_CHALLENGES });
}

/** Progress trends, measurements, photos, calendar, PR history, muscle groups. */
export async function getProgress(): Promise<ProgressData> {
  return wait(MOCK_PROGRESS);
}

/** Nutrition log, targets and the mock barcode / photo flows. */
export async function getNutrition(): Promise<NutritionData> {
  return wait(MOCK_NUTRITION);
}

/** Sleep summary, soreness areas and the rest-day suggestion. */
export async function getRecovery(): Promise<RecoveryData> {
  return wait(MOCK_RECOVERY);
}

/** Connected device list. Mock states, no source is actually contacted. */
export async function getDevices(): Promise<DeviceEntry[]> {
  return wait(MOCK_DEVICES);
}
