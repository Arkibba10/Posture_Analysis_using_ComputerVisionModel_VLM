import { POSES } from '../lib/poses';
import { EXERCISES } from '../lib/exercises';
import type { ExerciseId } from '../lib/poses';
import { SkeletonFigure } from './SkeletonFigure';

interface Props {
  value: ExerciseId | null;
  onChange: (id: ExerciseId) => void;
  columns?: string;
  idPrefix?: string;
}

/** The nine supported movements. Nothing else can be selected. */
export function ExercisePicker({ value, onChange, columns = 'grid-cols-3 sm:grid-cols-3 lg:grid-cols-3', idPrefix = 'ex' }: Props) {
  return (
    <div role="radiogroup" aria-label="Supported exercise" className={`grid ${columns} gap-2`}>
      {EXERCISES.map((exercise, i) => {
        const selected = value === exercise.id;
        return (
          <button
            key={exercise.id}
            type="button"
            role="radio"
            aria-checked={selected}
            onClick={() => onChange(exercise.id)}
            className={`group relative flex min-h-[118px] flex-col items-start gap-2 rounded-ctl border p-3 text-left transition-[border-color,background-color,transform] duration-200 active:scale-[0.98] ${
              selected
                ? 'border-accentink bg-raised'
                : 'border-hair bg-surface hover:border-muted'
            }`}
          >
            <span className="label absolute right-2 top-2 text-muted tnum">
              {String(i + 1).padStart(2, '0')}
            </span>
            <SkeletonFigure
              pose={POSES[exercise.id]}
              detail="major"
              className={`h-12 w-12 transition-colors duration-200 ${selected ? 'text-accentink' : 'text-muted'}`}
              strokeWidth={2.4}
              pointRadius={3}
              label={`${exercise.name} diagram, ${exercise.view} view`}
            />
            <span className={`text-[13px] font-semibold leading-tight ${selected ? 'text-ink' : 'text-muted'}`}>
              {exercise.name}
            </span>
            <span className="label flex flex-col gap-1 text-muted">
              <span id={`${idPrefix}-${exercise.id}`}>
                {exercise.view === 'front' ? 'FRONT' : 'SIDE'}
              </span>
              {exercise.experimental ? (
                <span className="text-warn">EXPERIMENTAL</span>
              ) : null}
            </span>
          </button>
        );
      })}
    </div>
  );
}
