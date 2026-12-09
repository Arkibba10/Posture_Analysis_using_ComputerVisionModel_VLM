import { useEffect, useRef, useState } from 'react';
import { motion, useReducedMotion } from 'framer-motion';
import { Mic, MicOff, Vibrate, VibrateOff, X } from 'lucide-react';
import { DUR, EASE } from '../lib/motion';
import { Caption } from './Bits';

const WORDS = ['three', 'two', 'one'] as const;

function speechAvailable() {
  return typeof window !== 'undefined' && 'speechSynthesis' in window;
}

function vibrateAvailable() {
  return typeof navigator !== 'undefined' && typeof navigator.vibrate === 'function';
}

function speak(word: string) {
  try {
    const utterance = new SpeechSynthesisUtterance(word);
    utterance.rate = 1;
    utterance.pitch = 1;
    utterance.volume = 0.9;
    window.speechSynthesis.cancel();
    window.speechSynthesis.speak(utterance);
  } catch {
    /* speech not permitted here — the numeral still shows */
  }
}

interface Props {
  seconds?: number;
  onComplete: () => void;
  onCancel: () => void;
}

/**
 * 3-2-1 before capture. Voice and haptics are opt-out toggles that report
 * honestly when the platform cannot deliver them.
 */
export function Countdown({ seconds = 3, onComplete, onCancel }: Props) {
  const reduce = useReducedMotion();
  const [count, setCount] = useState(seconds);
  const [voice, setVoice] = useState(true);
  const [haptics, setHaptics] = useState(true);
  const done = useRef(false);

  const canVoice = speechAvailable();
  const canHaptics = vibrateAvailable();

  useEffect(() => {
    if (count <= 0) {
      if (!done.current) {
        done.current = true;
        if (canVoice && voice) speak('go');
        onComplete();
      }
      return;
    }
    if (canVoice && voice) speak(WORDS[count - 1] ?? String(count));
    if (canHaptics && haptics) navigator.vibrate(70);
    const timer = window.setTimeout(() => setCount((c) => c - 1), 1000);
    return () => window.clearTimeout(timer);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [count]);

  return (
    <div className="grain relative overflow-hidden rounded-tile border border-hair bg-surface p-5 sm:p-7">
      <div className="flex flex-wrap items-center gap-2">
        <span className="label rounded-full bg-accent px-2.5 py-1 text-onaccent">COUNTDOWN</span>
        <span className="label rounded-full border border-hair px-2.5 py-1 text-muted">
          CAPTURE STARTS AFTER 3-2-1
        </span>
      </div>

      <div className="mt-4 flex items-center gap-6">
        <motion.span
          key={count}
          initial={reduce ? false : { opacity: 0, scale: 0.86 }}
          animate={{ opacity: 1, scale: 1 }}
          transition={{ duration: DUR.fast, ease: EASE }}
          className="display text-[clamp(4rem,20vw,8rem)] leading-none tnum"
          aria-live="polite"
        >
          {count > 0 ? count : 'GO'}
        </motion.span>
        <div className="min-w-0">
          <p className="display-mid text-lg">Get in frame</p>
          <Caption className="mt-1.5">
            POSE AND REP COUNTING START AFTER THE COUNTDOWN
          </Caption>
        </div>
      </div>

      <div className="mt-5 grid gap-2 sm:grid-cols-2">
        <button
          type="button"
          role="switch"
          aria-checked={voice && canVoice}
          disabled={!canVoice}
          onClick={() => setVoice((v) => !v)}
          className={`flex min-h-12 items-center gap-2.5 rounded-ctl border px-3 text-left transition-colors disabled:opacity-45 ${
            voice && canVoice ? 'border-accentink bg-raised' : 'border-hair bg-raised'
          }`}
        >
          <span className={voice && canVoice ? 'text-accentink' : 'text-muted'}>
            {voice && canVoice ? <Mic size={18} strokeWidth={1.75} /> : <MicOff size={18} strokeWidth={1.75} />}
          </span>
          <span className="min-w-0">
            <span className="label block text-ink">VOICE COUNT</span>
            <span className="label block text-muted">
              {!canVoice ? 'NOT SUPPORTED IN THIS BROWSER' : voice ? 'SPOKEN NUMBERS ON' : 'SPOKEN NUMBERS OFF'}
            </span>
          </span>
        </button>

        <button
          type="button"
          role="switch"
          aria-checked={haptics && canHaptics}
          disabled={!canHaptics}
          onClick={() => setHaptics((v) => !v)}
          className={`flex min-h-12 items-center gap-2.5 rounded-ctl border px-3 text-left transition-colors disabled:opacity-45 ${
            haptics && canHaptics ? 'border-accentink bg-raised' : 'border-hair bg-raised'
          }`}
        >
          <span className={haptics && canHaptics ? 'text-accentink' : 'text-muted'}>
            {haptics && canHaptics ? <Vibrate size={18} strokeWidth={1.75} /> : <VibrateOff size={18} strokeWidth={1.75} />}
          </span>
          <span className="min-w-0">
            <span className="label block text-ink">HAPTIC TICK</span>
            <span className="label block text-muted">
              {!canHaptics ? 'NOT SUPPORTED IN THIS BROWSER' : haptics ? 'TICK ON EACH COUNT' : 'TICK OFF'}
            </span>
          </span>
        </button>
      </div>

      <div className="mt-5 flex flex-wrap items-center gap-2.5 border-t border-hair pt-4">
        <button
          type="button"
          onClick={onCancel}
          className="inline-flex min-h-12 items-center gap-2 rounded-ctl border border-hair px-5 text-[15px] font-semibold text-ink transition-colors hover:border-accentink"
        >
          <X size={16} strokeWidth={1.75} aria-hidden="true" />
          Cancel capture
        </button>
        <Caption>THE COUNTDOWN IS A FRAMING AID. TRACKING STARTS AFTER IT.</Caption>
      </div>
    </div>
  );
}
