/**
 * Plain workout arithmetic. No form data touches these — they exist for the
 * logging side only.
 */
import type { PlateConfig } from './types';

export interface PlateResult {
  /** Plates per side, largest first. */
  plates: number[];
  /** Kilograms that could not be loaded, if any. */
  remainderKg: number;
  achievable: boolean;
}

/** Greedy plate selection per side. Never rounds a load into something it is not. */
export function platesForSide(targetKg: number, config: PlateConfig): PlateResult {
  const perSide = (targetKg - config.barKg) / 2;
  if (perSide <= 0) {
    return { plates: [], remainderKg: Math.max(0, targetKg - config.barKg), achievable: targetKg >= config.barKg };
  }

  let remaining = perSide;
  const plates: number[] = [];
  for (const size of config.plateSizes) {
    while (remaining + 0.001 >= size) {
      plates.push(size);
      remaining = Math.round((remaining - size) * 100) / 100;
    }
  }

  return {
    plates,
    remainderKg: Math.round(remaining * 100) / 100,
    achievable: remaining < 0.01,
  };
}

/** Epley estimate from a logged set. Labelled as an estimate wherever shown. */
export function estimateOneRepMax(weightKg: number, reps: number): number {
  if (weightKg <= 0 || reps <= 0) return 0;
  if (reps === 1) return weightKg;
  return Math.round(weightKg * (1 + reps / 30) * 10) / 10;
}

/** mm:ss, or m:ss for anything past an hour. */
export function formatSeconds(total: number): string {
  const seconds = Math.max(0, Math.round(total));
  const m = Math.floor(seconds / 60);
  const s = seconds % 60;
  return `${m}:${String(s).padStart(2, '0')}`;
}

/** 100 → "100", 32.5 → "32.5". */
export function formatWeight(kg: number): string {
  if (kg <= 0) return '—';
  return Number.isInteger(kg) ? String(kg) : kg.toFixed(1).replace(/\.0$/, '');
}

/** RPE is entered as a number; this keeps it inside 6–10 where the logger allows it. */
export const RPE_RANGE = [6, 6.5, 7, 7.5, 8, 8.5, 9, 9.5, 10] as const;
