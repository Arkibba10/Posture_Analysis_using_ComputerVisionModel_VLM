/**
 * Typed client for the FORMA review service.
 *
 * The browser never runs pose estimation or the form model. Every call here
 * goes to the FastAPI service, which owns the GPU pipeline (real mode) or
 * replays recorded session folders (replay mode). Uploads are sent as
 * multipart form data and the reply is a job the UI polls.
 */

export type ApiMode = 'real' | 'replay';
export type ApiJobStatus = 'queued' | 'running' | 'succeeded' | 'failed';
export type ApiRepStatus = 'matched' | 'flagged' | 'not_scored';
export type ApiValidatorStatus = 'passed' | 'flagged' | 'pending' | 'not_run';
export type ApiPrivacy = 'masked' | 'overlay' | 'skeleton' | 'raw';

export interface ApiMetric {
  key: string;
  label: string;
  value: number | null;
  unit: string;
}

export interface ApiFeedback {
  source: string;
  label: string;
  message: string;
  validator: ApiValidatorStatus;
  latencyMs: number | null;
}

export interface ApiRep {
  index: number;
  startMs: number;
  endMs: number;
  status: ApiRepStatus;
  gateReason?: string | null;
  feedback?: ApiFeedback | null;
  metrics: ApiMetric[];
  flagged?: boolean | null;
  flaggedFeatures?: string[];
  /** Side the pipeline analysed, e.g. 'left'. */
  side?: string | null;
  /** Normalised peak pose: 17 x [x, y, confidence], hip-centred torso units. */
  keypoints?: number[][] | null;
  /** Validated correct-form pose: 17 x [x, y] or null, same units as above. */
  reference?: (number[] | null)[] | null;
  /** Number of validated good reps the reference was drawn from. */
  referenceReps?: number | null;
}

export interface ApiCounts {
  total: number;
  matched: number;
  flagged: number;
  notScored: number;
}

export interface ApiSession {
  id: string;
  exercise: string;
  title: string;
  capturedAt: string;
  durationMs: number;
  countsOnly: boolean;
  counts: ApiCounts;
  summary: string;
  reps: ApiRep[];
  provenance: string;
  privacy: ApiPrivacy;
  privacyNote: string;
  mode: ApiMode;
  source: string;
  limitations: string[];
  gateFailures: string[];
  detector: Record<string, unknown>;
  timings: Record<string, unknown>;
  engine: string;
  replayNote?: string | null;
}

export interface ApiJob {
  id: string;
  status: ApiJobStatus;
  stage: string;
  progress: number;
  message: string;
  error?: string | null;
  createdAt: string;
  updatedAt: string;
  mode: ApiMode;
  exercise: string;
  requestedExercise: string;
  title: string;
  faceMask: boolean;
  session?: ApiSession | null;
  clipUrl?: string | null;
  processedUrl?: string | null;
  log: string[];
}

export interface ApiSessionListItem {
  id: string;
  status: ApiJobStatus;
  stage: string;
  progress: number;
  message: string;
  error?: string | null;
  createdAt: string;
  updatedAt: string;
  mode: ApiMode;
  exercise: string;
  title: string;
  requestedExercise: string;
  faceMask: boolean;
  summary?: string | null;
  counts?: ApiCounts | null;
}

export interface ApiReviewItem {
  id: string;
  exercise: string;
  title: string;
  feedbackText: string;
  clipUrl: string;
  pictureUrl: string;
  durationMs?: number | null;
}

export interface ApiExcludedItem {
  id: string;
  reasons: string[];
}

export interface ApiReviewOverview {
  total: number;
  available: number;
  completed: number;
  raters: string[];
  excluded: ApiExcludedItem[];
  integrityCheckedAt: string;
  note: string;
}

export interface ApiSample {
  id: string;
  title: string;
  exercise: string;
  capturedAt: string;
  counts: ApiCounts;
  summary: string;
}

export interface ApiHealth {
  status: string;
  mode: ApiMode;
  pipelineFound: boolean;
  ratingPackageFound: boolean;
  detectors: string[];
  note: string;
}

export interface ApiValidatedRow {
  exercise: string;
  name: string;
  detected: number | null;
  faults: number | null;
  falseAlarms: number | null;
  clean: number | null;
}

export interface ApiCountsOnlyRow {
  exercise: string;
  name: string;
  tp: number | null;
  fn: number | null;
  fp: number | null;
  tn: number | null;
}

export interface ApiIntegrityFailure {
  item_id: string;
  exercise: string;
  set: string;
  clip: string;
  verdict: string;
  reasons: string[];
}

export interface ApiAdminSummary {
  generatedAt: string;
  mode: ApiMode;
  validated: ApiValidatedRow[];
  countsOnly: ApiCountsOnlyRow[];
  review: ApiReviewOverview;
  integrity: {
    generatedAt: string;
    failed: string[];
    items: ApiIntegrityFailure[];
  };
  sessions: {
    total: number;
    succeeded: number;
    byExercise: Record<string, number>;
  };
  notes: string[];
}

export interface ApiReviewAnswer {
  itemId: string;
  rater: string;
  verdict: 'correct' | 'incorrect';
  comment: string;
}

const ADMIN_TOKEN_KEY = 'forma.adminToken';

export function getAdminToken(): string {
  try {
    return localStorage.getItem(ADMIN_TOKEN_KEY) ?? '';
  } catch {
    return '';
  }
}

export function setAdminToken(token: string): void {
  try {
    if (token) localStorage.setItem(ADMIN_TOKEN_KEY, token);
    else localStorage.removeItem(ADMIN_TOKEN_KEY);
  } catch {
    /* storage unavailable — token lasts for this session only */
  }
}

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
  }
}

function adminHeaders(): Record<string, string> {
  const token = getAdminToken();
  return token ? { 'X-Admin-Token': token } : {};
}

// Empty means "same origin", which is how the packaged app runs: FastAPI
// serves the built files and owns /api. A hosted front end (for example on
// Vercel) can either set VITE_API_BASE_URL to the public https origin of the
// review service, or proxy /api to that origin (see vercel.json).
const API_BASE = ((import.meta.env.VITE_API_BASE_URL as string | undefined) ?? '')
  .trim()
  .replace(/\/+$/, '');

function apiUrl(path: string): string {
  return `${API_BASE}/api${path}`;
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  let response: Response;
  try {
    response = await fetch(apiUrl(path), init);
  } catch {
    throw new ApiError(
      'The review service could not be reached. Start the backend, then try again.',
      0,
    );
  }

  if (!response.ok) {
    let detail = `${response.status} ${response.statusText}`;
    try {
      const payload = (await response.json()) as { detail?: unknown };
      if (typeof payload.detail === 'string') detail = payload.detail;
    } catch {
      /* non-JSON error body */
    }
    throw new ApiError(detail, response.status);
  }

  if (response.status === 204) return undefined as T;
  return (await response.json()) as T;
}

export function getHealth(): Promise<ApiHealth> {
  return request<ApiHealth>('/health');
}

export function createSession(input: {
  file: File;
  exercise: string;
  faceMask: boolean;
  consent: boolean;
}): Promise<ApiJob> {
  const form = new FormData();
  form.append('file', input.file, input.file.name);
  form.append('exercise', input.exercise);
  form.append('faceMask', String(input.faceMask));
  form.append('consent', String(input.consent));
  return request<ApiJob>('/sessions', { method: 'POST', body: form });
}

export function getJob(id: string): Promise<ApiJob> {
  return request<ApiJob>(`/sessions/${encodeURIComponent(id)}`);
}

export function listSessions(limit = 20): Promise<ApiSessionListItem[]> {
  return request<ApiSessionListItem[]>(`/sessions?limit=${limit}`);
}

export function listSamples(): Promise<ApiSample[]> {
  return request<ApiSample[]>('/samples');
}

export function getSample(name: string): Promise<ApiSession> {
  return request<ApiSession>(`/samples/${encodeURIComponent(name)}`);
}

export function getReviewOverview(): Promise<ApiReviewOverview> {
  return request<ApiReviewOverview>('/review/overview');
}

export function listReviewItems(): Promise<ApiReviewItem[]> {
  return request<ApiReviewItem[]>('/review/items');
}

export function submitReviewAnswer(
  answer: ApiReviewAnswer,
): Promise<{ saved: string; rater: string; verdict: string }> {
  return request<{ saved: string; rater: string; verdict: string }>('/review/answers', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(answer),
  });
}

export async function downloadReviewCsv(): Promise<void> {
  let response: Response;
  try {
    response = await fetch(apiUrl('/review/export.csv'), { headers: adminHeaders() });
  } catch {
    throw new ApiError('The review service could not be reached.', 0);
  }
  if (!response.ok) {
    let detail = `${response.status} ${response.statusText}`;
    try {
      const payload = (await response.json()) as { detail?: unknown };
      if (typeof payload.detail === 'string') detail = payload.detail;
    } catch {
      /* ignore */
    }
    throw new ApiError(detail, response.status);
  }
  const blob = await response.blob();
  const disposition = response.headers.get('Content-Disposition') ?? '';
  const match = /filename="([^"]+)"/.exec(disposition);
  const name = match?.[1] ?? 'forma_review.csv';
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement('a');
  anchor.href = url;
  anchor.download = name;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  window.setTimeout(() => URL.revokeObjectURL(url), 1000);
}

export function getAdminSummary(): Promise<ApiAdminSummary> {
  return request<ApiAdminSummary>('/admin/summary', { headers: adminHeaders() });
}
