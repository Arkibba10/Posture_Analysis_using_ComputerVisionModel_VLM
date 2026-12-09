import { useCallback, useEffect, useRef, useState } from 'react';
import { Pause, Play, Plus, SkipForward } from 'lucide-react';
import { formatSeconds } from '../lib/workout';

export interface RestTimerState {
  remaining: number;
  total: number;
  running: boolean;
  active: boolean;
  start: (seconds: number) => void;
  toggle: () => void;
  adjust: (seconds: number) => void;
  skip: () => void;
}

/**
 * Auto rest timer. Starts from the exercise default and can be adjusted while
 * it runs. Uses a timestamp so it stays accurate if the tab is throttled.
 */
export function useRestTimer(): RestTimerState {
  const [remaining, setRemaining] = useState(0);
  const [total, setTotal] = useState(0);
  const [running, setRunning] = useState(false);
  const [active, setActive] = useState(false);
  const endAt = useRef<number | null>(null);

  useEffect(() => {
    if (!running) return;
    const id = window.setInterval(() => {
      if (endAt.current === null) return;
      const left = Math.max(0, Math.round((endAt.current - Date.now()) / 1000));
      setRemaining(left);
      if (left <= 0) {
        setRunning(false);
        endAt.current = null;
      }
    }, 250);
    return () => window.clearInterval(id);
  }, [running]);

  const start = useCallback((seconds: number) => {
    setTotal(seconds);
    setRemaining(seconds);
    setActive(true);
    endAt.current = Date.now() + seconds * 1000;
    setRunning(true);
  }, []);

  const toggle = useCallback(() => {
    setRunning((prev) => {
      if (prev) {
        endAt.current = null;
        return false;
      }
      endAt.current = Date.now() + remaining * 1000;
      return true;
    });
  }, [remaining]);

  const adjust = useCallback((seconds: number) => {
    setTotal((t) => Math.max(15, t + seconds));
    setRemaining((r) => {
      const next = Math.max(1, r + seconds);
      endAt.current = Date.now() + next * 1000;
      return next;
    });
  }, []);

  const skip = useCallback(() => {
    endAt.current = null;
    setRunning(false);
    setActive(false);
    setRemaining(0);
    setTotal(0);
  }, []);

  return { remaining, total, running, active, start, toggle, adjust, skip };
}

/**
 * Lock-screen style rest preview. Sits above the phone navigation like a live
 * activity while a rest is running.
 */
export function RestTimerPreview({
  exerciseName,
  timer,
}: {
  exerciseName: string;
  timer: RestTimerState;
}) {
  if (!timer.active) return null;

  const done = timer.remaining <= 0 && !timer.running;

  return (
    <div className="safe-bottom fixed inset-x-0 bottom-[104px] z-40 px-3 md:bottom-6 md:left-auto md:right-6 md:w-[320px] md:px-0">
      <div className="mx-auto flex max-w-[440px] items-center gap-3 rounded-tile border border-hair bg-ink px-4 py-3 text-bg md:mx-0">
        <div className="min-w-0 flex-1">
          <p className="label opacity-70">{done ? 'REST COMPLETE' : 'RESTING'}</p>
          <p className="truncate text-[13px] font-semibold">{exerciseName}</p>
        </div>
        <span className="mono text-[28px] leading-none tnum" aria-live="polite">
          {formatSeconds(timer.remaining)}
        </span>
        <div className="flex items-center gap-1">
          <button
            type="button"
            onClick={timer.toggle}
            aria-label={timer.running ? 'Pause rest timer' : 'Resume rest timer'}
            className="flex h-11 w-11 items-center justify-center rounded-ctl border border-bg/30 transition-opacity hover:opacity-70"
          >
            {timer.running ? <Pause size={16} strokeWidth={1.75} /> : <Play size={16} strokeWidth={1.75} />}
          </button>
          <button
            type="button"
            onClick={() => timer.adjust(15)}
            aria-label="Add 15 seconds"
            className="flex h-11 w-11 items-center justify-center rounded-ctl border border-bg/30 transition-opacity hover:opacity-70"
          >
            <Plus size={16} strokeWidth={1.75} />
          </button>
          <button
            type="button"
            onClick={timer.skip}
            aria-label="Skip rest"
            className="flex h-11 w-11 items-center justify-center rounded-ctl bg-accent text-onaccent transition-opacity hover:opacity-90"
          >
            <SkipForward size={16} strokeWidth={1.75} />
          </button>
        </div>
      </div>
    </div>
  );
}
