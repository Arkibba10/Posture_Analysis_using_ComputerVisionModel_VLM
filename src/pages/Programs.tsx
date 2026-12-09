import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowUpRight, Dumbbell, Play } from 'lucide-react';
import { motion } from 'framer-motion';
import { Caption, ErrorState, RegCross, SectionDivider, SkeletonLoader, Sticker } from '../components/Bits';
import { getPrograms } from '../lib/data';
import { listStagger, riseItem } from '../lib/motion';
import type { AdaptivePlan, Program } from '../lib/types';

/** Programs list. The adaptive plan lives on its own screen. */
export default function Programs() {
  const [programs, setPrograms] = useState<Program[]>([]);
  const [plan, setPlan] = useState<AdaptivePlan | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await getPrograms();
      setPrograms(data.programs);
      setPlan(data.plan);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Programs could not be read.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void load();
  }, []);

  return (
    <div className="flex flex-col gap-5">
      <header className="relative">
        <div className="flex flex-wrap items-center gap-2">
          <Sticker tone="accent">TRAIN</Sticker>
          <Sticker tone="muted">TYPED MOCK DATA</Sticker>
        </div>
        <h1 className="display mt-4 text-[clamp(2.2rem,9vw,4.2rem)]">
          Programs <span className="outline-type">&amp; plan</span>
        </h1>
        <p className="mt-3 max-w-[54ch] text-[15px] leading-relaxed text-muted">
          Prebuilt programs, today’s adaptive session and the exercise library. Form review stays
          available for the nine supported movements wherever they appear.
        </p>
      </header>

      {loading ? (
        <SkeletonLoader label="READING PROGRAMS" />
      ) : error ? (
        <ErrorState message={error} onRetry={() => void load()} />
      ) : (
        <>
          <SectionDivider label="TODAY SESSION" hint="ADAPTIVE" />

          <motion.section
            initial={{ opacity: 0, y: 16 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.4 }}
            className="grain relative overflow-hidden rounded-tile border border-hair bg-surface p-5 sm:p-6"
          >
            <RegCross className="absolute right-4 top-4 text-accentink" />
            <div className="flex flex-wrap items-center gap-2">
              <Sticker tone="outline">{plan?.programName}</Sticker>
              <Sticker tone="muted">{plan?.minutes} MIN</Sticker>
            </div>
            <h2 className="display-mid mt-3 text-2xl">{plan?.todayTitle}</h2>
            <p className="label mt-1.5 text-muted">{plan?.focus}</p>

            <div className="mt-4 flex flex-wrap gap-2.5">
              <Link
                to="/train/plan"
                className="inline-flex min-h-12 items-center gap-2 rounded-ctl bg-accent px-5 text-[15px] font-bold text-onaccent transition-transform duration-200 hover:-translate-y-0.5 active:translate-y-0"
              >
                See why it changed
                <ArrowUpRight size={18} strokeWidth={2} aria-hidden="true" />
              </Link>
              <Link
                to="/train/workout"
                className="inline-flex min-h-12 items-center gap-2 rounded-ctl border border-hair px-5 text-[15px] font-semibold text-ink transition-colors hover:border-accentink"
              >
                <Play size={18} strokeWidth={1.75} aria-hidden="true" />
                Start logging
              </Link>
            </div>
          </motion.section>

          <SectionDivider label="PROGRAM LIBRARY" hint="PREBUILT" />

          <motion.ul variants={listStagger} initial="hidden" animate="show" className="grid gap-3 lg:grid-cols-3">
            {programs.map((program) => (
              <motion.li key={program.id} variants={riseItem}>
                <article className="flex h-full flex-col gap-3 rounded-tile border border-hair bg-surface p-5">
                  <div className="flex items-start justify-between gap-2">
                    <h3 className="display-mid text-xl">{program.name}</h3>
                    <Dumbbell size={18} strokeWidth={1.75} className="shrink-0 text-accentink" aria-hidden="true" />
                  </div>
                  <p className="text-[14px] leading-snug text-muted">{program.summary}</p>
                  <dl className="flex flex-wrap gap-x-5 gap-y-2 border-t border-hair pt-3">
                    <div>
                      <dt className="label text-muted">WEEKS</dt>
                      <dd className="mono text-lg tnum">{program.weeks}</dd>
                    </div>
                    <div>
                      <dt className="label text-muted">DAYS</dt>
                      <dd className="mono text-lg tnum">{program.daysPerWeek}</dd>
                    </div>
                  </dl>
                  <div className="flex flex-wrap gap-1.5">
                    {program.profiles.map((profile) => (
                      <span key={profile} className="label rounded-full border border-hair px-2 py-1 text-muted">
                        {profile === 'home_gym' ? 'HOME GYM' : 'COMMERCIAL GYM'}
                      </span>
                    ))}
                  </div>
                  <p className="label mt-auto text-muted">{program.focus}</p>
                </article>
              </motion.li>
            ))}
          </motion.ul>

          <SectionDivider label="EXERCISE LIBRARY" />

          <section className="flex flex-col gap-3 rounded-tile border border-hair bg-surface p-5 sm:flex-row sm:items-center sm:justify-between sm:p-6">
            <div className="min-w-0">
              <h2 className="display-mid text-xl">How to, cues and phone placement</h2>
              <p className="mt-1.5 max-w-[52ch] text-[14px] leading-snug text-muted">
                Movements outside the nine are tagged “Form review not available” and never offer
                form review.
              </p>
            </div>
            <Link
              to="/train/library"
              className="inline-flex min-h-12 shrink-0 items-center gap-2 rounded-ctl border border-hair px-5 text-[15px] font-semibold text-ink transition-colors hover:border-accentink"
            >
              Open the library
              <ArrowUpRight size={18} strokeWidth={2} aria-hidden="true" />
            </Link>
          </section>

          <Caption>PROGRAM DATA IS TYPED MOCK DATA. NO WORKOUT HISTORY IS STORED ON A SERVER.</Caption>
        </>
      )}
    </div>
  );
}
