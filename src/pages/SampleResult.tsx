import { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { ArrowLeft } from 'lucide-react';
import { ErrorState, SkeletonLoader } from '../components/Bits';
import { SessionResult } from '../components/SessionResult';
import { getSample, type ApiSession } from '../lib/api';

export default function SampleResult() {
  const { name = '' } = useParams();
  const [session, setSession] = useState<ApiSession | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    let cancelled = false;
    getSample(name)
      .then((value) => {
        if (!cancelled) setSession(value);
      })
      .catch((err) => {
        if (!cancelled) setError(err instanceof Error ? err.message : 'The recorded session could not be read.');
      });
    return () => {
      cancelled = true;
    };
  }, [name, attempt]);

  return (
    <div className="flex flex-col gap-4">
      <div className="flex flex-wrap items-center gap-3">
        <Link
          to="/review"
          className="inline-flex min-h-11 items-center gap-2 rounded-ctl border border-hair px-3 text-[14px] font-semibold text-ink transition-colors hover:border-accentink"
        >
          <ArrowLeft size={16} strokeWidth={1.75} aria-hidden="true" />
          Form Review
        </Link>
      </div>

      {error ? (
        <ErrorState message={error} onRetry={() => setAttempt((value) => value + 1)} />
      ) : !session ? (
        <SkeletonLoader label="READING THE RECORDED SESSION" />
      ) : (
        <SessionResult
          session={session}
          actions={
            <Link
              to="/review/upload"
              className="inline-flex min-h-11 items-center gap-2 rounded-ctl bg-accent px-5 text-[14px] font-bold text-onaccent"
            >
              Analyse your own clip
            </Link>
          }
        />
      )}
    </div>
  );
}
