import { useCallback, useEffect, useRef, useState } from 'react';
import { Crosshair, Ruler } from 'lucide-react';
import { NEUTRAL_POSE, type PoseDef } from '../lib/poses';
import { SkeletonFigure } from './SkeletonFigure';
import { SkeletonOverlay } from './SkeletonOverlay';
import { Caption, CropMarks } from './Bits';

type LevelState = 'idle' | 'active' | 'unavailable';

interface MotionCtor {
  requestPermission?: () => Promise<'granted' | 'denied' | 'prompt'>;
}

function clamp(n: number, min: number, max: number) {
  return Math.min(max, Math.max(min, n));
}

/**
 * Live phone level. Reads the motion sensor when the browser exposes one and
 * says so plainly when it does not — no fake bubble, no invented angles.
 */
export function LevelIndicator({ className = '' }: { className?: string }) {
  const [state, setState] = useState<LevelState>('idle');
  const [tilt, setTilt] = useState({ roll: 0, pitch: 0 });
  const [needsPermission, setNeedsPermission] = useState(false);

  const onMotion = useCallback((event: DeviceMotionEvent) => {
    const acc = event.accelerationIncludingGravity;
    if (!acc || acc.x === null || acc.y === null || acc.z === null) return;
    const roll = clamp((Math.atan2(acc.x, acc.z) * 180) / Math.PI, -45, 45);
    const pitch = clamp((Math.atan2(acc.y, Math.abs(acc.z) + 0.001) * 180) / Math.PI, -45, 45);
    setTilt({ roll, pitch });
    setState('active');
  }, []);

  useEffect(() => {
    if (typeof window === 'undefined' || !('DeviceMotionEvent' in window)) {
      setState('unavailable');
      return;
    }
    const ctor = (window as unknown as { DeviceMotionEvent?: MotionCtor }).DeviceMotionEvent;
    if (typeof ctor?.requestPermission === 'function') {
      setNeedsPermission(true);
      return;
    }
    window.addEventListener('devicemotion', onMotion);
    const timer = window.setTimeout(() => {
      setState((current) => (current === 'active' ? current : 'unavailable'));
    }, 1800);
    return () => {
      window.removeEventListener('devicemotion', onMotion);
      window.clearTimeout(timer);
    };
  }, [onMotion]);

  const enable = async () => {
    const ctor = (window as unknown as { DeviceMotionEvent?: MotionCtor }).DeviceMotionEvent;
    try {
      const result = await ctor?.requestPermission?.();
      if (result === 'granted') {
        setNeedsPermission(false);
        window.addEventListener('devicemotion', onMotion);
      } else {
        setState('unavailable');
        setNeedsPermission(false);
      }
    } catch {
      setState('unavailable');
      setNeedsPermission(false);
    }
  };

  const levelled = state === 'active' && Math.abs(tilt.roll) < 1.5 && Math.abs(tilt.pitch) < 1.5;
  const bubble = clamp(tilt.roll / 20, -1, 1) * 44;

  return (
    <div className={`rounded-ctl border border-hair bg-raised p-4 ${className}`}>
      <div className="flex items-center justify-between gap-3">
        <span className="label flex items-center gap-2 text-ink">
          <Crosshair size={14} strokeWidth={1.75} aria-hidden="true" />
          PHONE LEVEL
        </span>
        <span
          className={`label rounded-full px-2 py-1 ${
            levelled
              ? 'bg-accent text-onaccent'
              : state === 'active'
                ? 'border border-hair text-muted'
                : 'border border-dashed border-hair text-muted'
          }`}
        >
          {state === 'active' ? (levelled ? 'LEVEL' : 'TILT DETECTED') : needsPermission ? 'ENABLE TO USE' : 'SENSOR UNAVAILABLE'}
        </span>
      </div>

      <div
        className="relative mt-3 h-9 overflow-hidden rounded-ctl border border-hair bg-bg"
        role="img"
        aria-label={
          state === 'active'
            ? `Level sensor reading: roll ${tilt.roll.toFixed(1)} degrees, pitch ${tilt.pitch.toFixed(1)} degrees`
            : 'Level sensor not reading'
        }
      >
        <span aria-hidden="true" className="absolute inset-y-0 left-1/2 w-px -translate-x-1/2 bg-hair" />
        <span
          aria-hidden="true"
          className={`absolute top-1/2 h-4 w-4 -translate-x-1/2 -translate-y-1/2 rounded-full transition-transform duration-150 ${
            levelled ? 'bg-accent' : 'border border-hair bg-surface'
          }`}
          style={{ transform: `translate(calc(-50% + ${bubble}px), -50%)` }}
        />
      </div>

      <div className="mt-3 flex items-center justify-between gap-3">
        <span className="mono text-[11px] text-muted tnum">
          ROLL {tilt.roll >= 0 ? '+' : '−'}{Math.abs(tilt.roll).toFixed(1)}° · PITCH{' '}
          {tilt.pitch >= 0 ? '+' : '−'}{Math.abs(tilt.pitch).toFixed(1)}°
        </span>
        {needsPermission ? (
          <button
            type="button"
            onClick={() => void enable()}
            className="label min-h-11 rounded-ctl border border-hair px-3 text-ink transition-colors hover:border-accentink"
          >
            ENABLE LEVEL
          </button>
        ) : (
          <Caption>LEVEL IS GUIDANCE ONLY</Caption>
        )}
      </div>
    </div>
  );
}

/**
 * Framing guide: crop marks, headroom line, centre line and a neutral skeleton
 * outline. Over live footage it is labelled as a mocked overlay.
 */
export function FramingGuide({
  pose = NEUTRAL_POSE,
  view,
  distance,
  mocked = false,
  className = '',
}: {
  pose?: PoseDef;
  view?: 'front' | 'side';
  distance?: string;
  mocked?: boolean;
  className?: string;
}) {
  return (
    <div className={`relative overflow-hidden rounded-tile border border-hair bg-raised ${className}`}>
      <CropMarks />
      <div className="relative aspect-[3/4] w-full">
        <span aria-hidden="true" className="absolute inset-x-0 top-1/4 border-t border-dashed border-hair" />
        <span aria-hidden="true" className="absolute inset-y-0 left-1/2 w-px -translate-x-1/2 bg-hair" />
        <SkeletonOverlay pose={pose} opacity="opacity-70" />
        <span aria-hidden="true" className="scan-line absolute inset-x-6 top-1/2 h-px bg-ink opacity-30" />
      </div>
      <div className="flex flex-wrap items-center gap-2 border-t border-hair px-3 py-2.5">
        {view ? <span className="label rounded-full border border-hair px-2 py-1 text-muted">{view === 'side' ? 'SIDE VIEW' : 'FRONT VIEW'}</span> : null}
        {distance ? (
          <span className="label flex items-center gap-1.5 rounded-full border border-hair px-2 py-1 text-muted">
            <Ruler size={12} strokeWidth={1.75} aria-hidden="true" />
            {distance}
          </span>
        ) : null}
        {mocked ? (
          <span className="label rounded-full bg-accent px-2 py-1 text-onaccent">MOCK OVERLAY · NOT POSE ESTIMATION</span>
        ) : null}
      </div>
    </div>
  );
}

/** Compact distance hint used in setup lists. */
export function DistanceHint({
  distance,
  view,
  pose,
}: {
  distance: string;
  view: 'front' | 'side';
  pose?: PoseDef;
}) {
  return (
    <div className="flex items-center gap-3 rounded-ctl border border-hair bg-raised px-3 py-3">
      <SkeletonFigure
        pose={pose ?? NEUTRAL_POSE}
        detail="major"
        className="h-10 w-10 shrink-0 text-muted"
        strokeWidth={2.4}
        pointRadius={3}
      />
      <div className="min-w-0">
        <p className="label text-muted">DISTANCE AND PLANE</p>
        <p className="mt-0.5 text-[14px] leading-snug">
          {distance} · {view === 'side' ? 'shoot side-on' : 'shoot front-on'}
        </p>
      </div>
    </div>
  );
}
