import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowLeft } from 'lucide-react';
import { Caption, ErrorState, RegCross, SectionDivider, SkeletonLoader, Sticker } from '../components/Bits';
import { SkeletonFigure } from '../components/SkeletonFigure';
import { CountUp } from '../components/Motion';
import { POSES } from '../lib/poses';
import { getWeeklyReport } from '../lib/data';
import type { WeeklyReport } from '../lib/types';

/**
 * Weekly form report. Counts only: no ratios and no judgement, plus a
 * per-session chart of flagged counts.
 */
export default function WeeklyReportPage() {
  const [report, setReport] = useState<WeeklyReport | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      setReport(await getWeeklyReport());
    } catch (err) {
      setError(err instanceof Error ? err.message : 'The report could not be read.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void load();
  }, []);

  const maxFlagged = report ? Math.max(1, ...report.bars.map((b) => b.flagged)) : 1;

  return (
    <div className="flex flex-col gap-5">
      <div className="flex flex-wrap items-center gap-3">
        <Link
          to="/review"
          className="inline-flex min-h-11 items-center gap-2 rounded-ctl border border-hair px-3 text-[14px] font-semibold text-ink transition-colors hover:border-accentink"
        >
          <ArrowLeft size={16} strokeWidth={1.75} aria-hidden="true" />
          Form Review
        </Link>
        <Sticker tone="accent">COUNTS ONLY</Sticker>
        <Sticker tone="muted">TYPED MOCK DATA</Sticker>
      </div>

      <header className="relative">
        <h1 className="display text-[clamp(2.2rem,9vw,4.2rem)]">
          Weekly <span className="outline-type">form report</span>
        </h1>
        <p className="mt-3 max-w-[54ch] text-[15px] leading-relaxed text-muted">
          A week of form review written as counts. No scores, no grades and no ratios — only what
          was counted, what was flagged for review and what was not scored.
        </p>
      </header>

      {loading ? (
        <SkeletonLoader label="BUILDING REPORT" />
      ) : error ? (
        <ErrorState message={error} onRetry={() => void load()} />
      ) : report ? (
        <>
          {/* Headline ------------------------------------------------------- */}
          <section className="grain relative overflow-hidden rounded-tile border border-hair bg-surface p-5 sm:p-7">
            <RegCross className="absolute right-4 top-4 text-accentink" />
            <span className="label text-muted">WEEK {report.weekLabel}</span>
            <div className="mt-3 flex flex-wrap items-end gap-4">
              <CountUp value={report.flagged} className="display text-[clamp(3rem,14vw,6rem)] leading-none" />
              <div className="pb-2">
                <p className="display-mid text-xl">{report.headline}</p>
                <Caption className="mt-1.5">
                  {report.repsCounted} REPS COUNTED · {report.notScored} NOT SCORED
                </Caption>
              </div>
            </div>
          </section>

          {/* Flagged per session -------------------------------------------- */}
          <SectionDivider label="FLAGGED PER SESSION" hint="COUNTS, NOT RATIOS" />

          <section className="rounded-tile border border-hair bg-surface p-5 sm:p-6">
            {report.bars.length === 0 ? (
              <p className="text-[14px] text-muted">No sessions in this week.</p>
            ) : (
              <div className="flex items-end gap-3 sm:gap-5">
                {report.bars.map((bar) => (
                  <div key={bar.id} className="flex min-w-0 flex-1 flex-col items-center gap-2">
                    <span className="mono text-sm tnum">{bar.flagged}</span>
                    <div className="flex h-[120px] w-full items-end justify-center">
                      <div
                        className="seg-hatch w-full max-w-[64px] rounded-t-[4px]"
                        style={{ height: `${Math.max(6, Math.round((bar.flagged / maxFlagged) * 110))}px` }}
                        role="img"
                        aria-label={`${bar.label}: ${bar.flagged} reps flagged for review of ${bar.reps} counted`}
                      />
                    </div>
                    <span className="label text-center text-muted">{bar.label}</span>
                    <span className="label text-center text-muted tnum">{bar.reps} COUNTED</span>
                  </div>
                ))}
              </div>
            )}
            <Caption className="mt-4">HATCHED BARS ARE THE SAME PATTERN USED FOR FLAGGED MARKERS.</Caption>
          </section>

          {/* Per exercise --------------------------------------------------- */}
          <SectionDivider label="PER EXERCISE" hint="NINE SUPPORTED MOVEMENTS" />

          <section className="overflow-hidden rounded-tile border border-hair bg-surface">
            <div className="hidden grid-cols-[1.6fr_repeat(4,0.7fr)_1fr] gap-3 border-b border-hair px-4 py-2.5 sm:grid">
              {['EXERCISE', 'SESSIONS', 'REPS', 'FLAGGED', 'NOT SCORED', 'DETAIL'].map((h) => (
                <span key={h} className="label text-muted">
                  {h}
                </span>
              ))}
            </div>
            <ul>
              {report.rows.map((row) => (
                <li
                  key={row.exercise}
                  className="grid grid-cols-2 gap-x-3 gap-y-1 border-b border-hair px-4 py-3 last:border-b-0 sm:grid-cols-[1.6fr_repeat(4,0.7fr)_1fr] sm:items-center"
                >
                  <span className="col-span-2 flex items-center gap-2.5 sm:col-span-1">
                    <SkeletonFigure
                      pose={POSES[row.exercise]}
                      detail="major"
                      className="h-8 w-8 shrink-0 text-accentink"
                      strokeWidth={2.4}
                      pointRadius={3}
                      label={`${row.name} diagram`}
                    />
                    <span className="text-[14px] font-semibold">{row.name}</span>
                  </span>
                  {[
                    { k: 'sessions', v: row.sessions },
                    { k: 'reps', v: row.repsCounted },
                    { k: 'flagged', v: row.flagged },
                    { k: 'not scored', v: row.notScored },
                  ].map((cell) => (
                    <span key={cell.k} className="flex items-baseline gap-2 sm:contents">
                      <span className="label text-muted sm:hidden">{cell.k.toUpperCase()}</span>
                      <span className="mono text-sm tnum">{cell.v}</span>
                    </span>
                  ))}
                  <span className="col-span-2 sm:col-span-1 sm:justify-self-end">
                    {row.countsOnly ? (
                      <span className="label rounded-full border border-hair px-2 py-1 text-muted">COUNTS ONLY</span>
                    ) : row.sessions === 0 ? (
                      <span className="label text-muted">NO SESSIONS</span>
                    ) : (
                      <span className="label text-muted">PER-REP</span>
                    )}
                  </span>
                </li>
              ))}
            </ul>
          </section>

          <p className="mono text-[11px] leading-relaxed text-muted">
            Every figure above is computed from the typed mock sessions. Deadlift and pull up report
            counts only. Detection is validated, attribution is not.
          </p>
        </>
      ) : null}
    </div>
  );
}
