import type { FaultType, RatingDimensions, RatingValue, ReviewerAnswer } from './types';

/**
 * Reviewer dimensions. Names only — the meaning key for each number is
 * deliberately not rendered anywhere in reviewer mode.
 */
export const RATING_DIMENSIONS: Array<{ id: keyof RatingDimensions; code: string; label: string }> = [
  { id: 'relevance', code: 'D1', label: 'Relevance' },
  { id: 'correctness', code: 'D2', label: 'Correctness' },
  { id: 'consequences', code: 'D3', label: 'Consequences' },
  { id: 'grounding', code: 'D4', label: 'Grounding' },
];

export const RATING_VALUES: RatingValue[] = [1, 2, 3, 4, 5];

/** Fault types. Deliberately free of confusion-matrix vocabulary. */
export const FAULT_TYPES: Array<{ id: FaultType; label: string }> = [
  { id: 'none', label: 'None observed' },
  { id: 'keypoints', label: 'Missing keypoints' },
  { id: 'occlusion', label: 'Occlusion or blur' },
  { id: 'timing', label: 'Timing' },
  { id: 'attribution', label: 'Attribution' },
  { id: 'other', label: 'Other' },
];

export function emptyRatings(): RatingDimensions {
  return { relevance: null, correctness: null, consequences: null, grounding: null };
}

export function emptyAnswer(itemId: string): ReviewerAnswer {
  return {
    itemId,
    ratings: emptyRatings(),
    faultPresent: null,
    faultType: null,
    comment: '',
    savedAt: null,
  };
}

export function isAnswerComplete(answer: ReviewerAnswer | undefined): boolean {
  if (!answer) return false;
  const rated = Object.values(answer.ratings).every((v) => v !== null);
  return rated && answer.faultPresent !== null;
}
