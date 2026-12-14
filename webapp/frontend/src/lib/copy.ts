/**
 * Canonical honest wording.
 *
 * Every screen pulls these from here so the privacy line, the three rep states
 * and the feedback-timing statements can never drift apart between surfaces.
 */

/**
 * Product privacy statement. Use this exact sentence wherever privacy is described.
 *
 * The clip is uploaded to the review service; masking blanks the face in the
 * frames sent to the vision model. It is not a claim that nothing leaves the
 * phone, because the clip does.
 */
export const PRIVACY_LINE =
  'Uploaded to the review service for processing. Faces are masked by default in the frames sent to the vision model and in the processed preview.';

/** The only three per-rep states. Pattern, icon and label carry the meaning. */
export const STATUS_LABEL = {
  matched: 'Matched reference',
  flagged: 'Flagged for review',
  not_scored: 'Not scored',
} as const;

/** A not-scored rep has no verdict of any kind. */
export const NOT_SCORED_NOTE = 'No verdict is given for a not-scored rep. Only the gate reason is shown.';

/** Feedback timing is a promise the UI must keep visible. */
export const HINT_TIMING_NOTE =
  'Rule-based hints are instant, about 1 second. Model feedback is never instant.';

export const INSTANT_HINT_LABEL = 'Instant hint · rule based';
export const INSTANT_HINT_TIMING = 'ABOUT 1 SECOND';
export const MODEL_PENDING_LABEL = 'Detailed feedback pending';
export const MODEL_READY_LABEL = 'Detailed feedback ready';
export const MODEL_NOT_PRODUCED_LABEL = 'Detailed feedback not produced';

/** Notification copy is always a count, never a judgement. */
export function flaggedSummary(count: number): string {
  return `${count} ${count === 1 ? 'rep' : 'reps'} flagged for review`;
}
