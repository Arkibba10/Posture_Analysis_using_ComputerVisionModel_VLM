/**
 * Shared motion language: one easing curve, three durations, and a small set
 * of variants every surface reuses so the app moves with a single voice.
 * All of it is functional — entrance, state change, acknowledgement — and
 * framer-motion's MotionConfig(reducedMotion="user") plus the CSS media query
 * in index.css keep it honest for people who ask for less movement.
 */
import { useEffect, useRef, useState } from 'react';
import { useReducedMotion } from 'framer-motion';

/** Authoritative ease-out: quick commitment, long settle. */
export const EASE = [0.22, 0.61, 0.36, 1] as const;
/** Entrance curve for anything rising into place. */
export const RISE_EASE = [0.16, 1, 0.3, 1] as const;

export const DUR = {
  /** Acknowledgement: taps, toggles, tooltips. */
  fast: 0.16,
  /** State change: expansion, hover settle. */
  base: 0.28,
  /** Entrance: tiles, headings. */
  slow: 0.44,
} as const;

export const riseIn = {
  hidden: { opacity: 0, y: 16 },
  show: { opacity: 1, y: 0, transition: { duration: DUR.slow, ease: RISE_EASE } },
};

export const riseItem = {
  hidden: { opacity: 0, y: 8 },
  show: { opacity: 1, y: 0, transition: { duration: DUR.base, ease: EASE } },
};

export const listStagger = {
  hidden: {},
  show: { transition: { staggerChildren: 0.055, delayChildren: 0.03 } },
};

/** Tiles acknowledge a press without feeling rubbery. */
export const tap = { whileTap: { scale: 0.985 } } as const;

/** Numbers climb once on mount; the value itself is never invented. */
export function useCountUp(value: number, duration = 720): number {
  const reduce = useReducedMotion();
  const [display, setDisplay] = useState(() => (reduce ? value : 0));
  const frame = useRef<number | null>(null);

  useEffect(() => {
    if (reduce) {
      setDisplay(value);
      return;
    }
    const start = performance.now();
    const tick = (now: number) => {
      const t = Math.min(1, (now - start) / duration);
      const eased = 1 - Math.pow(1 - t, 3);
      setDisplay(Math.round(value * eased));
      if (t < 1) frame.current = requestAnimationFrame(tick);
    };
    frame.current = requestAnimationFrame(tick);
    return () => {
      if (frame.current) cancelAnimationFrame(frame.current);
    };
  }, [value, duration, reduce]);

  return display;
}
