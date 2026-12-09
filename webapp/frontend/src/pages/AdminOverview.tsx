import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowUpRight, Download, KeyRound } from 'lucide-react';
import { AdminBanner } from '../components/AdminBanner';
import { Caption, ErrorState, RegCross, SectionDivider, SkeletonLoader, Sticker } from '../components/Bits';
import { formatStamp } from '../lib/format';
import {
  downloadReviewCsv,
  getAdminSummary,
  getAdminToken,
  setAdminToken,
  type ApiAdminSummary,
} from '../lib/api';

function LabeledCount({ label, value }: { label: string; value: number | null }) {
  return (
    <div className="bg-raised px-3 py-2.5">
      <dt className="label text-muted">{label}</dt>
      <dd className="mono mt-0.5 text-lg tnum">{value ?? '—'}</dd>
    </div>
  );
}

export default function AdminOverview() {
  const [summary, setSummary] = useState<ApiAdminSummary | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [token, setToken] = useState<string>(() => getAdminToken());
  const [exporting, setExporting] = useState(false);
  const [exportError, setExportError] = useState<string | null>(null);

  const pull = () => getAdminSummary();

  useEffect(() => {
    let cancelled = false;
    pull()
      .then((value) => {
        if (cancelled) return;
        setSummary(value);
        setError(null);
        setLoading(false);
      })
      .catch((err) => {
        if (cancelled) return;
        setError(err instanceof Error ? err.message : 'The evaluation summary could not be read.');
        setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const load = () => {
    setLoading(true);
    setError(null);
    void pull()
      .then((value) => {
        setSummary(value);
        setLoading(false);
      })
      .catch((err) => {
        setError(err instanceof Error ? err.message : 'The evaluation summary could not be read.');
        setLoading(false);
      });
  };

  const exportCsv = async () => {
    setExporting(true);
    setExportError(null);
    try {
      setAdminToken(token);
      await downloadReviewCsv();
    } catch (err) {
      setExportError(err instanceof Error ? err.message : 'The CSV could not be exported.');
    } finally {
      setExporting(false);
    }
  };

  return (
    <div className="flex flex-col gap-4">
      <AdminBanner
        title="Evaluation overview"
        note="Admin view. Deadlift and pull up report counts only, and no percentage is printed for any movement in this view."
      />

      <div className="flex flex-wrap items-center gap-3">
        <Sticker tone="accent">EVALUATION</Sticker>
        {summary ? (
          <Sticker tone="muted">{summary.mode === 'replay' ? 'REPLAY MODE' : 'REAL MODE'}</Sticker>
        ) : null}
        {summary ? (
          <span className="label text-muted">GENERATED {formatStamp(summary.generatedAt)}</span>
        ) : null}
        <Link
          to="/admin/reviewer"
          className="label ml-auto inline-flex min-h-10 items-center gap-2 rounded-ctl border border-hair px-3 text-ink transition-colors hover:border-accentink"
        >
          OPEN BLIND REVIEWER
          <ArrowUpRight size={14} strokeWidth={2} aria-hidden="true" />
        </Link>
      </div>

      {loading ? (
        <SkeletonLoader label="READING EVALUATION" />
      ) : error ? (
        <div className="flex flex-col gap-3">
          <ErrorState message={error} onRetry={load} />
          <details className="rounded-ctl border border-hair bg-surface p-3">
            <summary className="label flex cursor-pointer items-center gap-2 text-muted">
              <KeyRound size={14} strokeWidth={1.8} aria-hidden="true" />
              ADMIN TOKEN REQUIRED? SET IT HERE
            </summary>
            <div className="mt-2 flex flex-wrap items-center gap-2">
              <input
                type="password"
                value={token}
                onChange={(e) => setToken(e.target.value)}
                placeholder="X-Admin-Token"
                className="min-w-[220px] flex-1 rounded-ctl border border-hair bg-raised px-3 py-2 text-[13px] text-ink focus:border-accentink focus:outline-none"
              />
              <button
                type="button"
                onClick={() => {
                  setAdminToken(token);
                  load();
                }}
                className="label min-h-10 rounded-ctl border border-hair px-3 text-ink transition-colors hover:border-accentink"
              >
                SAVE + RELOAD
              </button>
            </div>
          </details>
        </div>
      ) : summary ? (
        <>
          {/* Headline validated movements -------------------------------- */}
          <SectionDivider label="VALIDATED MOVEMENTS" hint="COUNTS NEXT TO EVERY RATE" />
          <div className="grid grid-cols-1 gap-3 lg:grid-cols-2">
            {summary.validated.map((row) => (
              <section key={row.exercise} className="rounded-tile border border-hair bg-surface p-5">
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <h2 className="display-mid text-xl">{row.name}</h2>
                    <p className="label mt-1 text-muted">FAULT DETECTION · HELD-OUT CLEAN REPS</p>
                  </div>
                  <RegCross className="mt-1 shrink-0 text-accentink" />
                </div>
                <dl className="mt-4 grid grid-cols-2 gap-px overflow-hidden rounded-ctl border border-hair bg-hair">
                  <div className="bg-raised px-4 py-3">
                    <dt className="label text-muted">FAULTS DETECTED</dt>
                    <dd className="mono mt-1 text-2xl tnum">
                      {row.detected ?? '—'} <span className="text-muted">/ {row.faults ?? '—'}</span>
                    </dd>
                  </div>
                  <div className="bg-raised px-4 py-3">
                    <dt className="label text-muted">FALSE ALARMS ON CLEAN</dt>
                    <dd className="mono mt-1 text-2xl tnum">
                      {row.falseAlarms ?? '—'} <span className="text-muted">/ {row.clean ?? '—'}</span>
                    </dd>
                  </div>
                </dl>
                <p className="label mt-3 text-muted">
                  COUNTS, NOT A PERCENTAGE. EVERY RATE CARRIES ITS DENOMINATOR.
                </p>
              </section>
            ))}
          </div>

          {/* Counts-only movements -------------------------------------- */}
          <SectionDivider label="COUNTS-ONLY MOVEMENTS" hint="NO PERCENTAGES PRINTED" />
          <div className="grid grid-cols-1 gap-3 lg:grid-cols-2">
            {summary.countsOnly.map((row) => (
              <section key={row.exercise} className="rounded-tile border border-hair bg-surface p-5">
                <h2 className="display-mid text-xl">{row.name}</h2>
                <p className="label mt-1 text-muted">RAW COUNTS ONLY · NO RATIO IS SHOWN</p>
                <dl className="mt-4 grid grid-cols-2 gap-px overflow-hidden rounded-ctl border border-hair bg-hair">
                  <LabeledCount label="FAULTS DETECTED" value={row.tp} />
                  <LabeledCount label="FAULTS MISSED" value={row.fn} />
                  <LabeledCount label="FALSE ALARMS" value={row.fp} />
                  <LabeledCount label="CLEAN REPS PASSED" value={row.tn} />
                </dl>
              </section>
            ))}
          </div>

          {/* Review package --------------------------------------------- */}
          <SectionDivider label="BLIND REVIEW PACKAGE" hint="TWO RATERS · BINARY VERDICTS" />
          <section className="grid grid-cols-1 gap-3 lg:grid-cols-12">
            <div className="flex flex-col gap-3 rounded-tile border border-hair bg-surface p-5 lg:col-span-5">
              <div className="flex flex-wrap items-center gap-2">
                <Sticker tone="muted">{summary.review.completed} OF {summary.review.available} SAVED</Sticker>
                <Sticker tone="muted">{summary.review.excluded.length} WITHHELD</Sticker>
              </div>
              <p className="text-[13px] leading-snug text-muted">{summary.review.note}</p>
              <div className="mt-1">
                <p className="label text-muted">RATERS</p>
                <p className="mt-0.5 text-[13px]">
                  {summary.review.raters.length > 0 ? summary.review.raters.join(', ') : 'None recorded yet'}
                </p>
              </div>
              <div className="mt-auto flex flex-wrap items-center gap-2 border-t border-hair pt-3">
                <button
                  type="button"
                  onClick={() => void exportCsv()}
                  disabled={exporting}
                  className="inline-flex min-h-10 items-center gap-2 rounded-ctl border border-hair px-3 text-[13px] font-semibold text-ink transition-colors hover:border-accentink disabled:opacity-40"
                >
                  <Download size={15} strokeWidth={1.8} aria-hidden="true" />
                  {exporting ? 'Exporting…' : 'Export answers CSV'}
                </button>
                <Link
                  to="/admin/reviewer"
                  className="label inline-flex min-h-10 items-center gap-2 rounded-ctl bg-accent px-3 text-onaccent"
                >
                  REVIEW
                  <ArrowUpRight size={13} strokeWidth={2} aria-hidden="true" />
                </Link>
              </div>
              {exportError ? (
                <p role="alert" className="text-[12px] leading-snug text-ink">{exportError}</p>
              ) : null}
            </div>

            {/* Integrity -------------------------------------------------- */}
            <div className="flex flex-col gap-3 rounded-tile border border-hair bg-surface p-5 lg:col-span-7">
              <div className="flex items-center justify-between gap-2">
                <h2 className="display-mid text-lg">Package integrity</h2>
                <Sticker tone={summary.integrity.failed.length > 0 ? 'accent' : 'muted'}>
                  {summary.integrity.failed.length > 0
                    ? `${summary.integrity.failed.length} WITHHELD`
                    : 'ALL PASSED'}
                </Sticker>
              </div>
              <p className="text-[13px] leading-snug text-muted">
                Every blind clip must be tied to its scored source. A good-heldout item that resolves
                inside the incorrect folder is withheld, not shown with a warning that invites a
                verdict anyway.
              </p>
              {summary.integrity.items.length > 0 ? (
                <ul className="flex flex-col gap-2">
                  {summary.integrity.items.map((failure) => (
                    <li key={failure.item_id} className="rounded-ctl border border-hair bg-raised px-3 py-2">
                      <p className="mono text-[13px] tnum">{failure.item_id}</p>
                      <ul className="mt-1 flex flex-col gap-0.5">
                        {failure.reasons.map((reason) => (
                          <li key={reason} className="text-[12px] leading-snug text-muted">
                            {reason}
                          </li>
                        ))}
                      </ul>
                    </li>
                  ))}
                </ul>
              ) : (
                <p className="label text-muted">NO FAILED ITEMS.</p>
              )}
              <p className="label mt-auto text-muted">
                CHECKED {formatStamp(summary.integrity.generatedAt)}
              </p>
            </div>
          </section>

          {/* Sessions ---------------------------------------------------- */}
          <SectionDivider label="SERVICE SESSIONS" hint="JOBS STORED THIS HOST" />
          <section className="rounded-tile border border-hair bg-surface p-5">
            <div className="flex flex-wrap items-center gap-4">
              <span className="mono text-2xl tnum">
                {summary.sessions.succeeded}
                <span className="label ml-1 text-muted">/ {summary.sessions.total} SUCCEEDED</span>
              </span>
            </div>
            {Object.keys(summary.sessions.byExercise).length > 0 ? (
              <ul className="mt-3 grid grid-cols-2 gap-1.5 sm:grid-cols-3 lg:grid-cols-4">
                {Object.entries(summary.sessions.byExercise).map(([exercise, count]) => (
                  <li
                    key={exercise}
                    className="flex items-baseline justify-between gap-2 rounded-ctl border border-hair bg-raised px-3 py-2"
                  >
                    <span className="truncate text-[12px] text-muted">{exercise.replace(/_/g, ' ')}</span>
                    <span className="mono text-[13px] tnum">{count}</span>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="label mt-2 text-muted">NO SESSIONS STORED YET.</p>
            )}
          </section>

          <section className="rounded-tile border border-dashed border-hair bg-surface p-4">
            <p className="label text-muted">NOTES</p>
            <ul className="mt-1.5 flex flex-col gap-1.5">
              {summary.notes.map((note) => (
                <li key={note} className="flex gap-2.5 text-[13px] leading-snug text-muted">
                  <span aria-hidden="true" className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-muted" />
                  {note}
                </li>
              ))}
            </ul>
          </section>

          <Caption>
            NO PERCENTAGES ARE PRINTED FOR DEADLIFT OR PULL UP. CURL DETECTION IS REPORTED AS A COUNT
            OUT OF ITS TRIALS, NEVER AS A PERCENTAGE.
          </Caption>
        </>
      ) : null}
    </div>
  );
}
