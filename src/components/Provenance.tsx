import type { ValidatorStatus } from '../lib/types';

const VALIDATOR_LABEL: Record<ValidatorStatus, string> = {
  passed: 'PASSED',
  flagged: 'FLAGGED',
  pending: 'PENDING',
  not_run: 'NOT RUN',
};

function formatLatency(ms: number | undefined): string {
  if (!ms || ms <= 0) return 'NOT RECORDED';
  return ms >= 1000 ? `${(ms / 1000).toFixed(1)} S` : `${ms} MS`;
}

/**
 * The provenance line every feedback item carries: source, validator status
 * and latency. Rendered as one mono line so it can never be dropped by
 * accident on a new surface.
 */
export function ProvenanceLine({
  source,
  validator,
  latencyMs,
  className = '',
}: {
  source?: string;
  validator?: ValidatorStatus;
  latencyMs?: number;
  className?: string;
}) {
  return (
    <p className={`label leading-relaxed ${className}`}>
      SOURCE · {(source ?? 'NOT RECORDED').toUpperCase()} · VALIDATOR ·{' '}
      {validator ? VALIDATOR_LABEL[validator] : 'NOT RECORDED'} · LATENCY ·{' '}
      {formatLatency(latencyMs)}
    </p>
  );
}
