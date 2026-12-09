import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowLeft, Play } from 'lucide-react';
import { motion } from 'framer-motion';
import { Caption, ErrorState, RegCross, SectionDivider, SkeletonLoader, Sticker } from '../components/Bits';
import { getPrograms } from '../lib/data';
import { listStagger, riseItem } from '../lib/motion';
import type { AdaptivePlan } from '../lib/types';

/** Adaptive plan screen: today’s session and why it changed. */
export default function Plan() {
  const [plan, setPlan] = useState<AdaptivePlan | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      setPlan((await getPrograms()).plan);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'The plan could not be read.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void load();
  }, []);

  return (
    <div className="flex flex-col gap-5">
      <div className="flex flex-wrap items-center gap-3">
        <Link
          to="/train"
          className="inline-flex min-h-11 items-center gap-2 rounded-ctl border border-hair px-3 text-[14px] font-semibold text-ink transition-colors hover:border-accentink"
        >
          <ArrowLeft size={16} strokeWidth={1.75} aria-hidden="true" />
          Train
        </Link>
        <Sticker tone="accent">ADAPTIVE PLAN</Sticker>
      </div>

      <header className="relative">
        <h1 className="display text-[clamp(2.2rem,9vw,4.2rem)]">
          Why today <span className="outline-type">changed</span>
        </h1>
      </header>

      {loading ? (
        <SkeletonLoader label="READING PLAN" />
      ) : error ? (
        <ErrorState message={error} onRetry={() => void load()} />
      ) : plan ? (
        <>
          <section className="grain relative overflow-hidden rounded-tile border border-hair bg-surface p-5 sm:p-6">
            <RegCross className="absolute right-4 top-4 text-accentink" />
            <div className="flex flex-wrap items-center gap-2">
              <Sticker tone="outline">{plan.programName}</Sticker>
              <Sticker tone="muted">{plan.minutes} MIN</Sticker>
            </div>
            <h2 className="display-mid mt-3 text-2xl">{plan.todayTitle}</h2>
            <p className="label mt-1.5 text-muted">{plan.focus}</p>
          </section>

          <SectionDivider label="WHAT CHANGED" hint="AND WHY" />

          <motion.ul variants={listStagger} initial="hidden" animate="show" className="flex flex-col gap-2">
            {plan.changes.map((change) => (
              <motion.li key={change.id} variants={riseItem}>
                <article className="flex gap-3 rounded-ctl border border-hair bg-surface p-4">
                  <span aria-hidden="true" className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-accentink" />
                  <div className="min-w-0">
                    <h3 className="text-[15px] font-semibold">{change.title}</h3>
                    <p className="mt-1 text-[14px] leading-snug text-muted">{change.detail}</p>
                  </div>
                </article>
              </motion.li>
            ))}
          </motion.ul>

          <SectionDivider label="SESSION BLOCKS" />

          <section className="flex flex-col gap-1.5">
            {plan.blocks.map((block) => (
              <div
                key={block.name}
                className="flex flex-wrap items-center gap-2 rounded-ctl border border-hair bg-raised px-3 py-2.5"
              >
                <span className="text-[14px] font-semibold">{block.name}</span>
                <span className="label text-muted tnum">
                  {block.sets} × {block.reps}
                </span>
                {block.supported && block.exerciseId ? (
                  <Link
                    to={`/review/upload?exercise=${block.exerciseId}`}
                    className="label ml-auto rounded-full border border-hair px-2.5 py-1 text-ink transition-colors hover:border-accentink"
                  >
                    CHECK MY FORM
                  </Link>
                ) : (
                  <span className="label ml-auto rounded-full border border-dashed border-hair px-2.5 py-1 text-muted">
                    FORM REVIEW NOT AVAILABLE
                  </span>
                )}
              </div>
            ))}
          </section>

          <div className="flex flex-wrap items-center gap-2.5">
            <Link
              to="/train/workout"
              className="inline-flex min-h-12 items-center gap-2 rounded-ctl bg-accent px-5 text-[15px] font-bold text-onaccent transition-transform duration-200 hover:-translate-y-0.5 active:translate-y-0"
            >
              <Play size={18} strokeWidth={1.75} aria-hidden="true" />
              Start this session
            </Link>
            <Caption>CHANGES ARE EXPLAINED, NEVER PRESENTED AS MEDICAL ADVICE.</Caption>
          </div>
        </>
      ) : null}
    </div>
  );
}
