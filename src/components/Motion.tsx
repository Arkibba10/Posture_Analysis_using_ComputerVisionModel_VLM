import { useEffect, useRef, useState, type ReactNode } from 'react';
import { motion, useReducedMotion } from 'framer-motion';
import { DUR, RISE_EASE, useCountUp } from '../lib/motion';

/**
 * Entrance on scroll. Content is never held hostage by the observer: if it has
 * not been seen within 1.4s — or IntersectionObserver is unavailable — it is
 * simply shown. Reduced motion renders it instantly.
 */
export function Reveal({
  children,
  delay = 0,
  className = '',
}: {
  children: ReactNode;
  delay?: number;
  className?: string;
}) {
  const ref = useRef<HTMLDivElement>(null);
  const reduce = useReducedMotion();
  const [shown, setShown] = useState(false);

  useEffect(() => {
    if (reduce) {
      setShown(true);
      return;
    }
    const el = ref.current;
    if (!el || typeof IntersectionObserver === 'undefined') {
      setShown(true);
      return;
    }
    const io = new IntersectionObserver(
      (entries) => {
        if (entries.some((e) => e.isIntersecting)) {
          setShown(true);
          io.disconnect();
        }
      },
      { rootMargin: '0px 0px -40px 0px', threshold: 0.02 },
    );
    io.observe(el);
    const safety = window.setTimeout(() => setShown(true), 1400);
    return () => {
      io.disconnect();
      window.clearTimeout(safety);
    };
  }, [reduce]);

  return (
    <motion.div
      ref={ref}
      className={className}
      initial={false}
      animate={shown ? { opacity: 1, y: 0 } : { opacity: reduce ? 1 : 0, y: reduce ? 0 : 18 }}
      transition={{ duration: DUR.slow, delay, ease: RISE_EASE }}
    >
      {children}
    </motion.div>
  );
}

/**
 * Animated numeral. Screen readers get the settled value, not the climb.
 */
export function CountUp({
  value,
  className = 'tnum',
  suffix = '',
}: {
  value: number;
  className?: string;
  suffix?: string;
}) {
  const display = useCountUp(value);
  return (
    <span className={className} aria-label={`${value}${suffix}`}>
      <span aria-hidden="true" className="tnum">
        {display}
        {suffix}
      </span>
    </span>
  );
}