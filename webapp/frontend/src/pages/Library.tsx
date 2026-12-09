import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Camera, ScanLine } from 'lucide-react';
import { motion } from 'framer-motion';
import { Caption, ErrorState, RegCross, SectionDivider, SkeletonLoader, Sticker } from '../components/Bits';
import { SkeletonFigure } from '../components/SkeletonFigure';
import { getLibrary } from '../lib/data';
import { CUSTOM_EXERCISES_KEY, useStoredList } from '../lib/prefs';
import { POSES } from '../lib/poses';
import { listStagger, riseItem } from '../lib/motion';
import type { CustomExercise, LibraryExercise } from '../lib/types';

/**
 * Exercise library. Movements outside the nine are tagged “Form review not
 * available” and never offer form review.
 */
export default function Library() {
  const [items, setItems] = useState<LibraryExercise[]>([]);
  const [custom, setCustom] = useStoredList<CustomExercise>(CUSTOM_EXERCISES_KEY);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      const list = await getLibrary();
      setItems(list);
      setSelectedId((current) => current ?? list[0]?.id ?? null);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'The library could not be read.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void load();
  }, []);

  const all: LibraryExercise[] = [
    ...items,
    ...custom.map((entry) => ({
      id: entry.id,
      name: entry.name,
      supported: false,
      exerciseId: null,
      equipment: 'Custom exercise',
      animationSlot: 'CUSTOM',
      howTo: ['Your own movement. Nothing is analysed in this build.'],
      cues: [],
      placement: null,
    })),
  ];

  const selected = all.find((item) => item.id === selectedId) ?? all[0] ?? null;

  return (
    <div className="flex flex-col gap-5">
      <header className="relative">
        <div className="flex flex-wrap items-center gap-2">
          <Sticker tone="accent">LIBRARY</Sticker>
          <Sticker tone="muted">{all.length} MOVEMENTS</Sticker>
        </div>
        <h1 className="display mt-4 text-[clamp(2.2rem,9vw,4.2rem)]">
          Exercise <span className="outline-type">library</span>
        </h1>
        <p className="mt-3 max-w-[54ch] text-[15px] leading-relaxed text-muted">
          How to, form cues and phone placement. Only the nine supported movements can be sent to
          Form Review.
        </p>
      </header>

      {loading ? (
        <SkeletonLoader label="READING LIBRARY" />
      ) : error ? (
        <ErrorState message={error} onRetry={() => void load()} />
      ) : (
        <SectionDivider label="MOVEMENTS" hint="SELECT ONE TO READ" />
      )}

      {!loading && !error && selected ? (
        <div className="grid grid-cols-1 gap-3 lg:grid-cols-12">
          {/* List ---------------------------------------------------------- */}
          <motion.ul
            variants={listStagger}
            initial="hidden"
            animate="show"
            className="flex flex-col gap-1.5 lg:col-span-5"
          >
            {all.map((item) => {
              const active = item.id === selected.id;
              return (
                <motion.li key={item.id} variants={riseItem}>
                  <button
                    type="button"
                    onClick={() => setSelectedId(item.id)}
                    aria-pressed={active}
                    className={`flex w-full items-center gap-3 rounded-ctl border px-3 py-3 text-left transition-[border-color,transform] duration-200 hover:translate-x-1 ${
                      active ? 'border-accentink bg-raised' : 'border-hair bg-surface hover:border-muted'
                    }`}
                  >
                    <SkeletonFigure
                      pose={item.exerciseId ? POSES[item.exerciseId] : undefined}
                      detail="major"
                      className={`h-9 w-9 shrink-0 ${active ? 'text-accentink' : 'text-muted'}`}
                      strokeWidth={2.4}
                      pointRadius={3}
                      label={`${item.name} diagram`}
                    />
                    <span className="min-w-0 flex-1">
                      <span className="block truncate text-[14px] font-semibold">{item.name}</span>
                      <span className="label block text-muted">{item.equipment}</span>
                    </span>
                    {item.supported ? (
                      <span className="label shrink-0 rounded-full bg-accent px-2 py-1 text-onaccent">REVIEW</span>
                    ) : (
                      <span className="label shrink-0 rounded-full border border-dashed border-hair px-2 py-1 text-muted">
                        NOT AVAILABLE
                      </span>
                    )}
                  </button>
                </motion.li>
              );
            })}
          </motion.ul>

          {/* Detail -------------------------------------------------------- */}
          <motion.section
            key={selected.id}
            initial={{ opacity: 0, y: 12 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.3 }}
            className="flex flex-col gap-4 rounded-tile border border-hair bg-surface p-5 lg:col-span-7 sm:p-6"
          >
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="display-mid text-2xl">{selected.name}</h2>
              <RegCross className="text-accentink" />
            </div>

            {/* Animation slot */}
            <div className="relative overflow-hidden rounded-ctl border border-hair bg-raised">
              <div className="relative aspect-[16/9] w-full">
                <span aria-hidden="true" className="absolute left-1/2 top-1/2 h-24 w-24 -translate-x-1/2 -translate-y-1/2 rounded-full bg-accent" />
                <SkeletonFigure
                  pose={selected.exerciseId ? POSES[selected.exerciseId] : undefined}
                  detail="major"
                  className="absolute inset-0 h-full w-full p-6 text-onaccent"
                  strokeWidth={1.8}
                  pointRadius={2.6}
                  label={`${selected.name} animation slot`}
                />
                <span aria-hidden="true" className="scan-line absolute inset-x-8 top-1/2 h-px bg-onaccent opacity-40" />
              </div>
              <p className="label border-t border-hair px-3 py-2 text-muted">
                ANIMATION SLOT · {selected.animationSlot} — LOOPING CLIP ARRIVES WITH THE PIPELINE
              </p>
            </div>

            <div>
              <p className="label text-muted">HOW TO</p>
              <ol className="mt-2 flex flex-col gap-2">
                {selected.howTo.map((step, i) => (
                  <li key={step} className="flex gap-3">
                    <span className="mono shrink-0 text-sm tnum text-accentink">{String(i + 1).padStart(2, '0')}</span>
                    <span className="text-[14px] leading-snug">{step}</span>
                  </li>
                ))}
              </ol>
            </div>

            {selected.cues.length > 0 ? (
              <div className="border-t border-hair pt-3">
                <p className="label text-muted">FORM CUES</p>
                <div className="mt-2 flex flex-wrap gap-1.5">
                  {selected.cues.map((cue) => (
                    <span key={cue} className="label rounded-full border border-hair px-2.5 py-1 text-muted">
                      {cue.toUpperCase()}
                    </span>
                  ))}
                </div>
              </div>
            ) : null}

            {selected.placement ? (
              <div className="border-t border-hair pt-3">
                <p className="label flex items-center gap-2 text-muted">
                  <Camera size={13} strokeWidth={1.75} aria-hidden="true" />
                  PHONE PLACEMENT
                </p>
                <ul className="mt-2 flex flex-col gap-1.5">
                  {selected.placement.map((line) => (
                    <li key={line} className="text-[14px] leading-snug text-muted">
                      {line}
                    </li>
                  ))}
                </ul>
              </div>
            ) : (
              <div className="flex items-start gap-2.5 rounded-ctl border border-dashed border-hair bg-raised p-3.5">
                <span aria-hidden="true" className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full border border-dashed border-muted" />
                <span className="text-[13px] leading-snug text-muted">
                  Form review is not available for this movement. It stays in your library and your
                  logging, and is never sent for review.
                </span>
              </div>
            )}

            {selected.supported && selected.exerciseId ? (
              <Link
                to={`/review/upload?exercise=${selected.exerciseId}`}
                className="mt-auto inline-flex min-h-12 items-center justify-center gap-2 rounded-ctl bg-accent px-5 text-[15px] font-bold text-onaccent transition-transform duration-200 hover:-translate-y-0.5 active:translate-y-0"
              >
                <ScanLine size={18} strokeWidth={1.75} aria-hidden="true" />
                Check my form
              </Link>
            ) : null}
          </motion.section>
        </div>
      ) : null}

      {!loading && !error ? (
        <Caption>
          CUSTOM EXERCISES YOU ADD IN THE WORKOUT LOGGER APPEAR HERE AND ARE TAGGED NOT AVAILABLE.
        </Caption>
      ) : null}
    </div>
  );
}
