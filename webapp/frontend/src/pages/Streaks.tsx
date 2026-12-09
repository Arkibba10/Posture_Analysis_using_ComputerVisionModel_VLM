import { useEffect, useState } from 'react';
import { Flame, Trophy } from 'lucide-react';
import { motion } from 'framer-motion';
import { Caption, ErrorState, RegCross, SectionDivider, SkeletonLoader, Sticker } from '../components/Bits';
import { getStreaks } from '../lib/data';
import { CHALLENGES_KEY, useStoredList } from '../lib/prefs';
import { listStagger, riseItem } from '../lib/motion';
import type { Challenge, StreakSummary } from '../lib/types';

/**
 * Streaks and challenges. Training side only — Form Review never shows these.
 */
export default function Streaks() {
  const [streak, setStreak] = useState<StreakSummary | null>(null);
  const [challenges, setChallenges] = useState<Challenge[]>([]);
  const [joined, setJoined] = useStoredList<string>(CHALLENGES_KEY);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await getStreaks();
      setStreak(data.streak);
      setChallenges(data.challenges);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Streaks could not be read.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void load();
  }, []);

  const toggleJoin = (id: string) => {
    setJoined(joined.includes(id) ? joined.filter((v) => v !== id) : [...joined, id]);
  };

  return (
    <div className="flex flex-col gap-5">
      <header className="relative">
        <div className="flex flex-wrap items-center gap-2">
          <Sticker tone="accent">GENERAL FITNESS</Sticker>
          <Sticker tone="muted">TYPED MOCK DATA</Sticker>
        </div>
        <h1 className="display mt-4 text-[clamp(2.2rem,9vw,4.2rem)]">
          Streaks <span className="outline-type">&amp; challenges</span>
        </h1>
        <p className="mt-3 max-w-[54ch] text-[15px] leading-relaxed text-muted">
          Training consistency only. Form Review never shows a streak, a badge or a challenge — its
          output stays counts.
        </p>
      </header>

      {loading ? (
        <SkeletonLoader label="READING STREAKS" />
      ) : error ? (
        <ErrorState message={error} onRetry={() => void load()} />
      ) : (
        <>
          <SectionDivider label="THIS WEEK" hint="TRAINING SIDE" />

          <div className="grid grid-cols-1 gap-3 lg:grid-cols-12">
            <motion.section
              initial={{ opacity: 0, y: 16 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.4 }}
              className="grain relative flex flex-col justify-between gap-4 overflow-hidden rounded-tile border border-hair bg-surface p-5 lg:col-span-7 lg:p-6"
            >
              <RegCross className="absolute right-4 top-4 text-accentink" />
              <span className="label flex items-center gap-2 text-ink">
                <Flame size={14} strokeWidth={1.75} aria-hidden="true" />
                CURRENT STREAK
              </span>
              <div className="flex items-end gap-4">
                <span className="display text-[clamp(3rem,14vw,6rem)] leading-none tnum">{streak?.current}</span>
                <span className="label pb-3 text-muted">CONSECUTIVE DAYS</span>
              </div>
              <dl className="flex flex-wrap gap-x-6 gap-y-2 border-t border-hair pt-3">
                <div>
                  <dt className="label text-muted">LONGEST</dt>
                  <dd className="mono text-lg tnum">{streak?.longest}</dd>
                </div>
                <div>
                  <dt className="label text-muted">ACTIVE DAYS</dt>
                  <dd className="mono text-lg tnum">{streak?.activeDays}</dd>
                </div>
                <div>
                  <dt className="label text-muted">WEEK</dt>
                  <dd className="mono text-[12px]">{streak?.weekLabel}</dd>
                </div>
              </dl>
            </motion.section>

            <motion.section
              initial={{ opacity: 0, y: 16 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.4, delay: 0.06 }}
              className="flex flex-col gap-3 rounded-tile border border-dashed border-hair bg-surface p-5 lg:col-span-5"
            >
              <h2 className="display-mid text-xl">Where these do not appear</h2>
              <p className="text-[14px] leading-snug text-muted">
                Form Review reports matched, flagged for review and not scored as counts. There is
                no streak, badge or challenge inside it, and nothing here changes what it reports.
              </p>
              <Caption>GENERAL WELLNESS AND CONSISTENCY ONLY.</Caption>
            </motion.section>
          </div>

          <SectionDivider label="CHALLENGES" hint="COUNTS ONLY" />

          <motion.ul variants={listStagger} initial="hidden" animate="show" className="flex flex-col gap-2">
            {challenges.map((challenge) => {
              const isJoined = joined.includes(challenge.id);
              const ratio = Math.min(1, challenge.progress / challenge.target);
              return (
                <motion.li key={challenge.id} variants={riseItem}>
                  <article className="flex flex-col gap-3 rounded-tile border border-hair bg-surface p-4 sm:flex-row sm:items-center sm:gap-5">
                    <div className="min-w-0 flex-1">
                      <div className="flex flex-wrap items-center gap-2">
                        <h3 className="text-[15px] font-semibold">{challenge.name}</h3>
                        {isJoined ? <Sticker tone="accent">JOINED</Sticker> : null}
                      </div>
                      <p className="mt-1 text-[13px] leading-snug text-muted">{challenge.detail}</p>
                      <div className="mt-3 h-2 w-full overflow-hidden rounded-full border border-hair bg-raised">
                        <div
                          className="h-full origin-left bg-accent transition-transform duration-500"
                          style={{ transform: `scaleX(${ratio})` }}
                          role="img"
                          aria-label={`${challenge.progress} of ${challenge.target} ${challenge.unit.toLowerCase()}`}
                        />
                      </div>
                      <p className="mono mt-2 text-[12px] text-muted tnum">
                        {challenge.progress.toLocaleString('en-US')} OF{' '}
                        {challenge.target.toLocaleString('en-US')} {challenge.unit}
                      </p>
                    </div>
                    <button
                      type="button"
                      onClick={() => toggleJoin(challenge.id)}
                      aria-pressed={isJoined}
                      className={`inline-flex min-h-12 shrink-0 items-center gap-2 rounded-ctl px-5 text-[15px] font-bold transition-transform duration-200 hover:-translate-y-0.5 active:translate-y-0 ${
                        isJoined
                          ? 'border border-hair bg-raised text-ink'
                          : 'bg-accent text-onaccent'
                      }`}
                    >
                      <Trophy size={16} strokeWidth={1.75} aria-hidden="true" />
                      {isJoined ? 'LEAVE' : 'JOIN'}
                    </button>
                  </article>
                </motion.li>
              );
            })}
          </motion.ul>

          <Caption>JOINED CHALLENGES ARE STORED IN THIS BROWSER.</Caption>
        </>
      )}
    </div>
  );
}
