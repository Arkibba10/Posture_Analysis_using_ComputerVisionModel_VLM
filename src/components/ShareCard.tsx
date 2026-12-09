import { Caption } from './Bits';
import { SkeletonFigure } from './SkeletonFigure';
import { POSES } from '../lib/poses';
import { exerciseById } from '../lib/exercises';
import type { PrCard, WorkoutSummaryCard } from '../lib/types';

/**
 * Share card for training data only. Form review results are never rendered
 * here — there is no variant for them.
 */
export function ShareCard({
  workout,
  pr,
}: {
  workout?: WorkoutSummaryCard;
  pr?: PrCard;
}) {
  if (pr) {
    const exercise = exerciseById(pr.exercise);
    return (
      <article className="relative overflow-hidden rounded-tile border border-hair bg-surface p-4">
        <span aria-hidden="true" className="absolute -right-8 -top-8 h-28 w-28 rotate-12 bg-accent" />
        <div className="relative flex items-start justify-between gap-2">
          <span className="label text-muted">PERSONAL RECORD</span>
        </div>
        <div className="relative mt-3 flex items-end gap-3">
          <span className="display text-[56px] leading-none tnum">{pr.value}</span>
          <span className="label pb-2 text-muted">{pr.unit}</span>
        </div>
        <p className="display-mid relative mt-2 text-lg">{exercise?.name ?? pr.exercise}</p>
        <p className="label mt-1 text-muted">{pr.date} · {pr.note}</p>
        <Caption className="mt-3">MOCK TRAINING DATA</Caption>
      </article>
    );
  }

  if (!workout) return null;

  return (
    <article className="relative overflow-hidden rounded-tile border border-hair bg-surface p-4">
      <span aria-hidden="true" className="absolute -right-10 -top-10 h-24 w-24 rotate-12 bg-accent" />
      <SkeletonFigure
        pose={POSES.squat}
        detail="major"
        className="absolute bottom-2 right-3 h-20 w-20 text-onaccent opacity-80"
        strokeWidth={1.8}
        pointRadius={2.4}
      />
      <div className="relative flex items-start justify-between gap-2">
        <span className="label text-muted">TRAINING SUMMARY</span>
      </div>
      <p className="display-mid relative mt-2 text-xl">{workout.title}</p>
      <p className="label relative mt-1 text-muted">{workout.weekLabel} · {workout.date}</p>
      <dl className="relative mt-4 flex flex-wrap gap-x-6 gap-y-2">
        {[
          { k: 'SETS', v: workout.sets },
          { k: 'REPS', v: workout.reps },
          { k: 'MINUTES', v: workout.minutes },
        ].map((cell) => (
          <div key={cell.k} className="rounded-ctl bg-surface px-2 py-1">
            <dt className="label text-muted">{cell.k}</dt>
            <dd className="mono text-xl tnum">{cell.v}</dd>
          </div>
        ))}
      </dl>
      <Caption className="relative mt-4">MOCK TRAINING DATA</Caption>
    </article>
  );
}
