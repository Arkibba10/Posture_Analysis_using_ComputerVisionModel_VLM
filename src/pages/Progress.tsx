import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowUpRight, CalendarDays, Download, FileDown, Trophy } from 'lucide-react';
import { motion } from 'framer-motion';
import { Caption, ErrorState, RegCross, SectionDivider, SkeletonLoader, Sticker } from '../components/Bits';
import { BarRows, BarSeries, CalendarGrid, TrendChart } from '../components/Charts';
import { PhotoCompare } from '../components/PhotoCompare';
import { SkeletonFigure } from '../components/SkeletonFigure';
import { getProgress, getSessions } from '../lib/data';
import { MEASUREMENTS_KEY, useStoredList } from '../lib/prefs';
import { useUnits } from '../lib/units';
import { POSES } from '../lib/poses';
import { formatStamp } from '../lib/format';
import { downloadFile, toCsv } from '../lib/exportFile';
import { listStagger, riseItem } from '../lib/motion';
import type { MeasurementEntry, ProgressData, Session } from '../lib/types';

/**
 * Progress: volume, strength, one rep max, measurements, photo comparison,
 * calendar history, PR history and muscle group distribution. Training side
 * only — no form result appears on this screen.
 */
export default function Progress() {
  const [data, setData] = useState<ProgressData | null>(null);
  const [sessions, setSessions] = useState<Session[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const { format, units } = useUnits();

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      const [progress, history] = await Promise.all([getProgress(), getSessions()]);
      setData(progress);
      setSessions(history);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Progress could not be read.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void load();
  }, []);

  const volumePoints = data?.volume.map((p) => ({ label: p.label, value: p.volumeKg })) ?? [];
  const strengthPoints = data?.strength.map((p) => ({ label: p.label, value: p.topSetKg })) ?? [];
  const ormPoints = data?.oneRepMax.map((p) => ({ label: p.label, value: p.estimateKg })) ?? [];
  const muscleRows = data?.muscleGroups.map((m) => ({ label: m.group, value: m.sets })) ?? [];
  const loggedDays = data?.calendar.filter((d) => d.state === 'logged').length ?? 0;

  /* Every series on this screen, plus measurements you added yourself. */
  const [exported, setExported] = useState<string | null>(null);
  const [storedMeasurements, setStoredMeasurements] = useStoredList<MeasurementEntry>(MEASUREMENTS_KEY);
  const [entryLabel, setEntryLabel] = useState('BODYWEIGHT');
  const [entryValue, setEntryValue] = useState('');
  const [entryDate, setEntryDate] = useState('');

  const measurements = [...(data?.measurements ?? []), ...storedMeasurements];
  const measurementLabels = Array.from(new Set(measurements.map((m) => m.label)));

  const MONTHS = ['JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN', 'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC'];

  const unitFor = (label: string) => (label === 'BODYWEIGHT' ? 'KG' : 'CM');

  const addMeasurement = () => {
    const value = Number(entryValue);
    if (!Number.isFinite(value) || value <= 0) return;
    const base = entryDate ? new Date(`${entryDate}T12:00:00Z`) : new Date();
    const entry: MeasurementEntry = {
      date: `${String(base.getUTCDate()).padStart(2, '0')} ${MONTHS[base.getUTCMonth()]} ${base.getUTCFullYear()}`,
      label: entryLabel,
      value,
      unit: unitFor(entryLabel),
    };
    const next = [...storedMeasurements, entry];
    setStoredMeasurements(next);
    setEntryValue('');
    setEntryDate('');
  };

  const progressRecord = data
    ? {
        generatedAt: new Date().toISOString(),
        label: 'FORMA progress export',
        units,
        note: 'Mock series are included and marked. Photo entries are metadata only — image files are not included.',
        volume: data.volume,
        strength: data.strength,
        oneRepMax: data.oneRepMax,
        measurements,
        photos: data.photos.map((photo) => ({
          id: photo.id,
          date: photo.date,
          slot: photo.slot,
          note: photo.note,
          asset: photo.src,
        })),
        calendar: data.calendar,
        prHistory: data.prHistory,
        muscleGroups: data.muscleGroups,
        loggedDays,
      }
    : null;

  const downloadJson = () => {
    if (!progressRecord) return;
    downloadFile('forma-progress.json', 'application/json', JSON.stringify(progressRecord, null, 2));
    setExported('JSON DOWNLOADED · EVERY SERIES ON THIS PAGE');
  };

  const downloadCsv = () => {
    if (!data) return;
    const rows: Array<Array<string | number>> = [
      ['record_type', 'label', 'metric', 'value', 'unit'],
      ...data.volume.map((p) => ['volume', p.label, 'volume_kg', p.volumeKg, 'kg'] as Array<string | number>),
      ...data.strength.map((p) => ['strength', p.label, 'top_set_kg', p.topSetKg, 'kg'] as Array<string | number>),
      ...data.oneRepMax.map((p) => ['one_rep_max', p.label, 'estimate_kg', p.estimateKg, 'kg'] as Array<string | number>),
      ...measurements.map((m) => ['measurement', m.date, m.label, m.value, m.unit] as Array<string | number>),
      ...data.prHistory.map((pr) => ['personal_record', pr.date, pr.name, pr.weightKg, 'kg'] as Array<string | number>),
      ...data.muscleGroups.map((g) => ['muscle_group', g.group, 'sets', g.sets, 'sets'] as Array<string | number>),
      ...data.calendar
        .filter((day) => day.state === 'logged')
        .map((day) => ['logged_day', day.date, 'minutes', day.minutes, 'min'] as Array<string | number>),
    ];
    downloadFile('forma-progress.csv', 'text/csv', toCsv(rows));
    setExported('CSV DOWNLOADED · ONE ROW PER RECORD');
  };

  return (
    <div className="flex flex-col gap-5">
      <header className="relative">
        <div className="flex flex-wrap items-center gap-2">
          <Sticker tone="accent">PROGRESS</Sticker>
          <Sticker tone="muted">TYPED MOCK DATA</Sticker>
        </div>
        <h1 className="display mt-4 text-[clamp(2.2rem,9vw,4.2rem)]">
          Trends <span className="outline-type">&amp; history</span>
        </h1>
        <p className="mt-3 max-w-[54ch] text-[15px] leading-relaxed text-muted">
          Training trends and history. Form review stays separate: its output is counts, and none of
          it is charted, shared or turned into a streak here.
        </p>

        <div className="mt-4 flex flex-wrap items-center gap-2.5">
          <button
            type="button"
            onClick={downloadJson}
            disabled={!data}
            className="inline-flex min-h-12 items-center gap-2 rounded-ctl bg-accent px-5 text-[15px] font-bold text-onaccent transition-transform duration-200 hover:-translate-y-0.5 active:translate-y-0 disabled:cursor-not-allowed disabled:opacity-40"
          >
            <Download size={18} strokeWidth={1.75} aria-hidden="true" />
            Download full progress
          </button>
          <button
            type="button"
            onClick={downloadCsv}
            disabled={!data}
            className="inline-flex min-h-12 items-center gap-2 rounded-ctl border border-hair px-5 text-[15px] font-semibold text-ink transition-colors hover:border-accentink disabled:cursor-not-allowed disabled:opacity-40"
          >
            <FileDown size={18} strokeWidth={1.75} aria-hidden="true" />
            CSV
          </button>
          <Caption>
            {exported ?? (data ? 'JSON OR CSV · BUILT IN THIS BROWSER, NOTHING UPLOADED' : 'AVAILABLE ONCE THE DATA HAS READ')}
          </Caption>
        </div>
      </header>

      {loading ? (
        <SkeletonLoader label="READING PROGRESS" />
      ) : error ? (
        <ErrorState message={error} onRetry={() => void load()} />
      ) : data ? (
        <>
          {/* Trends ---------------------------------------------------------- */}
          <SectionDivider label="TRENDS" hint="LAST SIX WEEKS" />

          <div className="grid grid-cols-1 gap-3 lg:grid-cols-12">
            <motion.section
              initial={{ opacity: 0, y: 16 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.4 }}
              className="rounded-tile border border-hair bg-surface p-5 lg:col-span-7 lg:p-6"
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h2 className="display-mid text-xl">Volume</h2>
                <Caption>KILOGRAMS MOVED PER WEEK</Caption>
              </div>
              <div className="mt-4">
                <BarSeries points={volumePoints} format={(v) => v.toLocaleString('en-US')} />
              </div>
            </motion.section>

            <motion.section
              initial={{ opacity: 0, y: 16 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.4, delay: 0.05 }}
              className="rounded-tile border border-hair bg-surface p-5 lg:col-span-5 lg:p-6"
            >
              <h2 className="display-mid text-xl">Strength</h2>
              <Caption className="mt-1.5">TOP SET PER WEEK</Caption>
              <div className="mt-3">
                <TrendChart points={strengthPoints} format={format} />
              </div>
            </motion.section>

            <motion.section
              initial={{ opacity: 0, y: 16 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.4, delay: 0.1 }}
              className="rounded-tile border border-hair bg-surface p-5 lg:col-span-5 lg:p-6"
            >
              <h2 className="display-mid text-xl">Estimated one rep max</h2>
              <Caption className="mt-1.5">EPLEY FROM LOGGED TOP SETS · ESTIMATE ONLY</Caption>
              <div className="mt-3">
                <TrendChart points={ormPoints} format={format} />
              </div>
            </motion.section>

            <motion.section
              initial={{ opacity: 0, y: 16 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.4, delay: 0.15 }}
              className="rounded-tile border border-hair bg-surface p-5 lg:col-span-7 lg:p-6"
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h2 className="display-mid text-xl">Muscle groups</h2>
                <Caption>SETS PER GROUP</Caption>
              </div>
              <div className="mt-4">
                <BarRows rows={muscleRows} unit="SETS" />
              </div>
            </motion.section>
          </div>

          {/* Measurements + photos -------------------------------------------- */}
          <SectionDivider label="BODY" hint="MEASUREMENTS AND PHOTOS" />

          <div className="grid grid-cols-1 gap-3 lg:grid-cols-12">
            <motion.section
              initial={{ opacity: 0, y: 16 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.4 }}
              className="rounded-tile border border-hair bg-surface p-5 lg:col-span-5 lg:p-6"
            >
              <h2 className="display-mid text-xl">Measurements</h2>
              <div className="mt-4 flex flex-col gap-5">
                {measurementLabels.map((label) => {
                  const series = measurements.filter((entry) => entry.label === label);
                  const latest = series[series.length - 1];
                  const print = (value: number) =>
                    latest.unit === 'KG' ? format(value) : `${value} ${latest.unit}`;
                  return (
                    <div key={label} className="border-t border-hair pt-4 first:border-t-0 first:pt-0">
                      <div className="flex flex-wrap items-baseline justify-between gap-2">
                        <span className="label text-muted">{label}</span>
                        <span className="mono text-[15px] tnum">{print(latest.value)}</span>
                      </div>
                      <div className="mt-2">
                        <TrendChart
                          points={series.map((entry) => ({
                            label: entry.date.split(' ').slice(0, 2).join(' '),
                            value: entry.value,
                          }))}
                          format={print}
                        />
                      </div>
                    </div>
                  );
                })}
              </div>
              <div className="mt-5 flex flex-col gap-2.5 border-t border-hair pt-4 sm:flex-row sm:flex-wrap sm:items-end">
                <label className="flex min-w-0 flex-1 basis-[132px] flex-col gap-1.5">
                  <span className="label text-muted">MEASURE</span>
                  <select
                    value={entryLabel}
                    onChange={(e) => setEntryLabel(e.target.value)}
                    className="h-12 w-full min-w-0 rounded-ctl border border-hair bg-raised px-3 text-[15px] outline-none focus-visible:border-accentink"
                  >
                    {['BODYWEIGHT', 'WAIST', 'CHEST', 'HIP', 'THIGH'].map((option) => (
                      <option key={option} value={option}>
                        {option}
                      </option>
                    ))}
                  </select>
                </label>
                <label className="flex min-w-0 flex-1 basis-[132px] flex-col gap-1.5">
                  <span className="label text-muted">VALUE · {unitFor(entryLabel)}</span>
                  <input
                    type="number"
                    inputMode="decimal"
                    step={0.1}
                    min={0}
                    value={entryValue}
                    onChange={(e) => setEntryValue(e.target.value)}
                    placeholder="79.3"
                    className="mono h-12 w-full min-w-0 rounded-ctl border border-hair bg-raised px-3 text-[15px] tnum outline-none focus-visible:border-accentink"
                  />
                </label>
                <label className="flex min-w-0 flex-1 basis-[132px] flex-col gap-1.5">
                  <span className="label text-muted">DATE</span>
                  <input
                    type="date"
                    value={entryDate}
                    onChange={(e) => setEntryDate(e.target.value)}
                    className="mono h-12 rounded-ctl border border-hair bg-raised px-3 text-[15px] outline-none focus-visible:border-accentink"
                  />
                </label>
                <button
                  type="button"
                  onClick={addMeasurement}
                  disabled={!entryValue}
                  className="inline-flex min-h-12 items-center justify-center gap-2 rounded-ctl bg-accent px-5 text-[15px] font-bold text-onaccent transition-transform duration-200 hover:-translate-y-0.5 active:translate-y-0 disabled:cursor-not-allowed disabled:opacity-40"
                >
                  Add entry
                </button>
              </div>

              <Caption className="mt-4">
                {storedMeasurements.length === 0
                  ? 'MOCK HISTORY SHOWN · ENTRIES YOU ADD ARE STORED IN THIS BROWSER'
                  : `${storedMeasurements.length} ENTRIES ADDED IN THIS BROWSER`} · UNITS FOLLOW YOUR PROFILE SETTING
              </Caption>
            </motion.section>

            <motion.section
              initial={{ opacity: 0, y: 16 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.4, delay: 0.06 }}
              className="rounded-tile border border-hair bg-surface p-5 lg:col-span-7 lg:p-6"
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h2 className="display-mid text-xl">Progress photos</h2>
                <RegCross className="text-accentink" />
              </div>
              <div className="mt-4">
                <PhotoCompare photos={data.photos} />
              </div>
            </motion.section>
          </div>

          {/* Calendar + PR history --------------------------------------------- */}
          <SectionDivider label="HISTORY" hint="CALENDAR AND PERSONAL RECORDS" />

          <div className="grid grid-cols-1 gap-3 lg:grid-cols-12">
            <motion.section
              initial={{ opacity: 0, y: 16 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.4 }}
              className="rounded-tile border border-hair bg-surface p-5 lg:col-span-5 lg:p-6"
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h2 className="display-mid text-xl flex items-center gap-2">
                  <CalendarDays size={16} strokeWidth={1.75} aria-hidden="true" />
                  November 2026
                </h2>
                <span className="label text-muted tnum">{loggedDays} DAYS LOGGED</span>
              </div>
              <div className="mt-4">
                <CalendarGrid days={data.calendar} />
              </div>
              <ul className="mt-4 flex flex-wrap gap-x-5 gap-y-2">
                {[
                  { label: 'Logged', cls: 'bg-accent border-accentink' },
                  { label: 'Planned', cls: 'border-dashed border-hair' },
                  { label: 'Rest', cls: 'border-hair' },
                ].map((item) => (
                  <li key={item.label} className="flex items-center gap-2">
                    <span aria-hidden="true" className={`h-3 w-3 rounded-[4px] border ${item.cls}`} />
                    <span className="label text-muted">{item.label.toUpperCase()}</span>
                  </li>
                ))}
              </ul>
            </motion.section>

            <motion.section
              initial={{ opacity: 0, y: 16 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.4, delay: 0.06 }}
              className="rounded-tile border border-hair bg-surface p-5 lg:col-span-7 lg:p-6"
            >
              <h2 className="display-mid text-xl flex items-center gap-2">
                <Trophy size={16} strokeWidth={1.75} aria-hidden="true" />
                PR history
              </h2>
              <motion.ul variants={listStagger} initial="hidden" animate="show" className="mt-4 flex flex-col gap-1.5">
                {data.prHistory.map((entry) => (
                  <motion.li
                    key={entry.id}
                    variants={riseItem}
                    className="flex flex-wrap items-center gap-2.5 rounded-ctl border border-hair bg-raised px-3 py-2.5"
                  >
                    <SkeletonFigure
                      pose={POSES[entry.exercise]}
                      detail="major"
                      className="h-8 w-8 shrink-0 text-accentink"
                      strokeWidth={2.4}
                      pointRadius={3}
                      label={`${entry.name} diagram`}
                    />
                    <span className="min-w-0 flex-1">
                      <span className="block text-[14px] font-semibold">{entry.name}</span>
                      <span className="label block text-muted">{entry.date}</span>
                    </span>
                    <span className="mono text-[15px] tnum">{format(entry.weightKg)}</span>
                  </motion.li>
                ))}
              </motion.ul>
              <Caption className="mt-3">TRAINING RECORDS ONLY · FORM REVIEW NEVER APPEARS HERE</Caption>
            </motion.section>
          </div>

          {/* Form review history ----------------------------------------------- */}
          <SectionDivider label="FORM REVIEW HISTORY" hint="COUNTS ONLY" />

          <section className="flex flex-col gap-2 rounded-tile border border-hair bg-surface p-5 sm:p-6">
            {sessions.slice(0, 3).map((session) => (
              <Link
                key={session.id}
                to="/review"
                className="group flex flex-wrap items-center gap-3 rounded-ctl border border-hair bg-raised px-3 py-3 transition-[border-color,transform] duration-200 hover:translate-x-1 hover:border-accentink"
              >
                <SkeletonFigure
                  pose={POSES[session.exercise]}
                  detail="major"
                  className="h-9 w-9 shrink-0 text-accentink"
                  strokeWidth={2.4}
                  pointRadius={3}
                  label={`${session.title} diagram`}
                />
                <span className="min-w-0 flex-1">
                  <span className="block text-[14px] font-semibold">{session.title}</span>
                  <span className="label block text-muted">{formatStamp(session.capturedAt)}</span>
                </span>
                <span className="mono text-[13px] text-muted tnum">
                  {session.counts.total} COUNTED · {session.counts.flagged} FLAGGED
                </span>
                <ArrowUpRight
                  size={16}
                  strokeWidth={2}
                  aria-hidden="true"
                  className="shrink-0 transition-transform duration-200 group-hover:translate-x-0.5 group-hover:-translate-y-0.5"
                />
              </Link>
            ))}
            <div className="mt-2 flex flex-wrap items-center gap-2.5 border-t border-hair pt-4">
              <Link
                to="/review"
                className="inline-flex min-h-12 items-center gap-2 rounded-ctl bg-accent px-5 text-[15px] font-bold text-onaccent transition-transform duration-200 hover:-translate-y-0.5 active:translate-y-0"
              >
                Open Form Review
              </Link>
              <Link
                to="/review/report"
                className="inline-flex min-h-12 items-center gap-2 rounded-ctl border border-hair px-5 text-[15px] font-semibold text-ink transition-colors hover:border-accentink"
              >
                Weekly form report
              </Link>
              <Link
                to="/progress/streaks"
                className="label inline-flex min-h-11 items-center gap-1.5 text-ink transition-colors hover:text-accentink"
              >
                STREAKS AND CHALLENGES
                <ArrowUpRight size={14} strokeWidth={2} aria-hidden="true" />
              </Link>
            </div>
          </section>
        </>
      ) : null}
    </div>
  );
}
