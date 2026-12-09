import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowLeft, ArrowUpRight, Moon } from 'lucide-react';
import { motion } from 'framer-motion';
import { Caption, ErrorState, RegCross, SectionDivider, SkeletonLoader, Sticker } from '../components/Bits';
import { BarSeries } from '../components/Charts';
import { getRecovery } from '../lib/data';
import { SLEEP_KEY, SORENESS_KEY, readStoredObject, writeStoredObject, useStoredList } from '../lib/prefs';
import { listStagger, riseItem } from '../lib/motion';
import type { RecoveryData, SleepNight } from '../lib/types';

type SorenessLevel = 'low' | 'moderate' | 'high';

interface SorenessStore {
  levels: Record<string, SorenessLevel>;
}

const LEVELS: SorenessLevel[] = ['low', 'moderate', 'high'];

/**
 * Recovery: sleep summary, soreness check-in and a rest-day suggestion that
 * says what to do. General wellness, never medical advice.
 */
export default function Recovery() {
  const [data, setData] = useState<RecoveryData | null>(null);
  const [levels, setLevels] = useState<Record<string, SorenessLevel>>({});
  const [nights, setNights] = useStoredList<SleepNight>(SLEEP_KEY);
  const [hours, setHours] = useState('');
  const [nightDate, setNightDate] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      const recovery = await getRecovery();
      setData(recovery);
      setLevels(readStoredObject<SorenessStore>(SORENESS_KEY, { levels: {} }).levels);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Recovery could not be read.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void load();
  }, []);

  const setLevel = (area: string, level: SorenessLevel) => {
    const next = { ...levels, [area]: level };
    setLevels(next);
    writeStoredObject(SORENESS_KEY, { levels: next } satisfies SorenessStore);
  };

  const allNights = [...(data?.nights ?? []), ...nights];
  const MONTHS = ['JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN', 'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC'];
  const DAYS = ['SUN', 'MON', 'TUE', 'WED', 'THU', 'FRI', 'SAT'];

  const logNight = () => {
    const value = Number(hours);
    if (!Number.isFinite(value) || value <= 0 || value > 16) return;
    const base = nightDate ? new Date(`${nightDate}T12:00:00Z`) : new Date();
    const entry: SleepNight = {
      date: `${String(base.getUTCDate()).padStart(2, '0')} ${MONTHS[base.getUTCMonth()]}`,
      label: DAYS[base.getUTCDay()],
      hours: Math.round(value * 10) / 10,
    };
    const next = [...nights, entry];
    setNights(next);
    setHours('');
    setNightDate('');
  };

  const highAreas = Object.entries(levels)
    .filter(([, level]) => level === 'high')
    .map(([area]) => area);
  const underTarget = allNights.filter((n) => n.hours < (data?.targetHours ?? 7.5)).length;

  const suggestion =
    highAreas.length > 0
      ? `Rest day suggested — ${highAreas.join(', ')} reported as high`
      : (data?.suggestion ?? '');
  const detail =
    highAreas.length > 0
      ? `You reported ${highAreas.join(' and ')} as high soreness. Keep tomorrow light or take the rest day that is already in the plan.`
      : (data?.suggestionDetail ?? '');

  return (
    <div className="flex flex-col gap-5">
      <div className="flex flex-wrap items-center gap-3">
        <Link
          to="/"
          className="inline-flex min-h-11 items-center gap-2 rounded-ctl border border-hair px-3 text-[14px] font-semibold text-ink transition-colors hover:border-accentink"
        >
          <ArrowLeft size={16} strokeWidth={1.75} aria-hidden="true" />
          Home
        </Link>
        <Sticker tone="accent">RECOVERY</Sticker>
        <Sticker tone="muted">GENERAL WELLNESS</Sticker>
      </div>

      <header className="relative">
        <h1 className="display text-[clamp(2.2rem,9vw,4.2rem)]">
          Recovery <span className="outline-type">check</span>
        </h1>
        <p className="mt-3 max-w-[54ch] text-[15px] leading-relaxed text-muted">
          Sleep, soreness and what to do tomorrow. General wellness guidance only — it is not
          medical advice and it never changes what Form Review reports.
        </p>
      </header>

      {loading ? (
        <SkeletonLoader label="READING RECOVERY" />
      ) : error ? (
        <ErrorState message={error} onRetry={() => void load()} />
      ) : data ? (
        <>
          {/* Suggestion --------------------------------------------------------- */}
          <section className="grain relative overflow-hidden rounded-tile border border-hair bg-surface p-5 sm:p-7">
            <RegCross className="absolute right-4 top-4 text-accentink" />
            <span className="label flex items-center gap-2 text-ink">
              <Moon size={14} strokeWidth={1.75} aria-hidden="true" />
              WHAT TO DO
            </span>
            <h2 className="display mt-3 text-[clamp(1.6rem,7vw,2.6rem)] leading-none">{suggestion}</h2>
            <p className="mt-3 max-w-[54ch] text-[14px] leading-relaxed text-muted">{detail}</p>
            <div className="mt-4 flex flex-wrap gap-x-6 gap-y-2 border-t border-hair pt-3">
              <div>
                <span className="label block text-muted">NIGHTS UNDER TARGET</span>
                <span className="mono text-lg tnum">
                  {underTarget} OF {data.nights.length}
                </span>
              </div>
              <div>
                <span className="label block text-muted">TARGET</span>
                <span className="mono text-lg tnum">{data.targetHours} H</span>
              </div>
            </div>
          </section>

          {/* Sleep -------------------------------------------------------------- */}
          <SectionDivider label="SLEEP" hint="LAST SIX NIGHTS" />
          <section className="rounded-tile border border-hair bg-surface p-5 sm:p-6">
            <BarSeries
              points={allNights.map((night) => ({ label: night.label, value: night.hours }))}
              format={(v) => `${v} h`}
            />

            <div className="mt-5 flex flex-col gap-2.5 border-t border-hair pt-4 sm:flex-row sm:flex-wrap sm:items-end">
              <label className="flex min-w-0 flex-1 basis-[132px] flex-col gap-1.5">
                <span className="label text-muted">HOURS SLEPT</span>
                <input
                  type="number"
                  inputMode="decimal"
                  step={0.5}
                  min={0}
                  max={16}
                  value={hours}
                  onChange={(e) => setHours(e.target.value)}
                  placeholder="7.5"
                  className="mono h-12 w-full min-w-0 rounded-ctl border border-hair bg-raised px-3 text-[15px] tnum outline-none focus-visible:border-accentink"
                />
              </label>
              <label className="flex min-w-0 flex-1 basis-[132px] flex-col gap-1.5">
                <span className="label text-muted">NIGHT OF</span>
                <input
                  type="date"
                  value={nightDate}
                  onChange={(e) => setNightDate(e.target.value)}
                  className="mono h-12 w-full min-w-0 rounded-ctl border border-hair bg-raised px-3 text-[15px] outline-none focus-visible:border-accentink"
                />
              </label>
              <button
                type="button"
                onClick={logNight}
                disabled={!hours}
                className="inline-flex min-h-12 items-center justify-center gap-2 rounded-ctl bg-accent px-5 text-[15px] font-bold text-onaccent transition-transform duration-200 hover:-translate-y-0.5 active:translate-y-0 disabled:cursor-not-allowed disabled:opacity-40"
              >
                Log a night
              </button>
            </div>

            <Caption className="mt-4">
              {nights.length === 0
                ? 'MOCK WEEK SHOWN · LOG A NIGHT TO ADD YOUR OWN · CONNECTED SOURCES COME IN A LATER PHASE'
                : `${nights.length} NIGHTS LOGGED IN THIS BROWSER`}
            </Caption>
          </section>

          {/* Soreness ----------------------------------------------------------- */}
          <SectionDivider label="SORENESS CHECK-IN" hint="TAP AN AREA" />
          <motion.section
            variants={listStagger}
            initial="hidden"
            animate="show"
            className="flex flex-col gap-2 rounded-tile border border-hair bg-surface p-5 sm:p-6"
          >
            {data.sorenessAreas.map((area) => (
              <motion.div key={area} variants={riseItem} className="flex flex-wrap items-center gap-2">
                <span className="min-w-[120px] flex-1 text-[14px] font-semibold">{area}</span>
                <div role="radiogroup" aria-label={`${area} soreness`} className="flex gap-1.5">
                  {LEVELS.map((level) => {
                    const active = levels[area] === level;
                    return (
                      <button
                        key={level}
                        type="button"
                        role="radio"
                        aria-checked={active}
                        onClick={() => setLevel(area, level)}
                        className={`label min-h-11 rounded-ctl border px-3 transition-colors ${
                          active
                            ? 'border-accentink bg-accent text-onaccent'
                            : 'border-hair bg-raised text-muted hover:border-muted'
                        }`}
                      >
                        {level.toUpperCase()}
                      </button>
                    );
                  })}
                </div>
              </motion.div>
            ))}
            <Caption className="mt-2 border-t border-hair pt-3">
              {Object.keys(levels).length === 0
                ? 'NOTHING CHECKED IN YET — THE SUGGESTION ABOVE USES THE MOCK WEEK.'
                : `${Object.keys(levels).length} AREAS CHECKED IN · SAVED IN THIS BROWSER`}
            </Caption>
          </motion.section>

          {/* Links -------------------------------------------------------------- */}
          <section className="flex flex-wrap items-center gap-2.5">
            <Link
              to="/progress"
              className="inline-flex min-h-12 items-center gap-2 rounded-ctl border border-hair px-5 text-[15px] font-semibold text-ink transition-colors hover:border-accentink"
            >
              Training history
              <ArrowUpRight size={16} strokeWidth={2} aria-hidden="true" />
            </Link>
            <Link
              to="/nutrition"
              className="inline-flex min-h-12 items-center gap-2 rounded-ctl border border-hair px-5 text-[15px] font-semibold text-ink transition-colors hover:border-accentink"
            >
              Nutrition log
            </Link>
          </section>
        </>
      ) : null}
    </div>
  );
}
