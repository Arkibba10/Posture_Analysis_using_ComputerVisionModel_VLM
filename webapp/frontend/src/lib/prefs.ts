import { useCallback, useState } from 'react';

/** Keys used for settings that persist in this browser only. */
export const NOTIFICATIONS_KEY = 'forma.notifications';
export const SHARING_KEY = 'forma.sharing';
export const ANSWERS_KEY = 'forma.reviewer.answers';
export const EXERCISE_KEY = 'forma.exercise';
export const ONBOARDING_KEY = 'forma.onboarding';
export const EQUIPMENT_KEY = 'forma.equipment';
export const CUSTOM_EXERCISES_KEY = 'forma.custom';
export const ROUTINES_KEY = 'forma.routines';
export const BESTS_KEY = 'forma.bests';
export const WATER_KEY = 'forma.water';
export const CHALLENGES_KEY = 'forma.challenges';
export const UNITS_KEY = 'forma.units';
export const REMINDERS_KEY = 'forma.reminders';
export const DEVICES_KEY = 'forma.devices';
export const RETENTION_KEY = 'forma.retention';
export const PRIVACY_KEY = 'forma.privacy';
export const SORENESS_KEY = 'forma.soreness';
export const MEALS_KEY = 'forma.meals';
export const MEASUREMENTS_KEY = 'forma.measurements';
export const SLEEP_KEY = 'forma.sleep';

function readArray<T>(key: string): T[] {
  try {
    const raw = localStorage.getItem(key);
    if (!raw) return [];
    const parsed: unknown = JSON.parse(raw);
    return Array.isArray(parsed) ? (parsed as T[]) : [];
  } catch {
    return [];
  }
}

function readObject(key: string): Record<string, unknown> {
  try {
    const raw = localStorage.getItem(key);
    if (!raw) return {};
    const parsed: unknown = JSON.parse(raw);
    return parsed && typeof parsed === 'object' && !Array.isArray(parsed)
      ? (parsed as Record<string, unknown>)
      : {};
  } catch {
    return {};
  }
}

function writeStored(key: string, value: unknown) {
  try {
    localStorage.setItem(key, JSON.stringify(value));
  } catch {
    /* storage unavailable — settings last for this session only */
  }
}

/**
 * Boolean settings with defaults merged over whatever is stored. Unknown keys
 * from an older build are dropped, so the shape can never drift.
 */
export function useStoredToggles<T extends Record<string, boolean>>(key: string, defaults: T) {
  const [value, setValue] = useState<T>(() => {
    const merged: Record<string, boolean> = { ...defaults };
    const stored = readObject(key);
    for (const setting of Object.keys(defaults)) {
      const storedValue = stored[setting];
      if (typeof storedValue === 'boolean') merged[setting] = storedValue;
    }
    return merged as T;
  });

  const toggle = useCallback(
    (setting: keyof T & string) => {
      setValue((prev) => {
        const next = { ...prev, [setting]: !prev[setting] } as T;
        writeStored(key, next);
        return next;
      });
    },
    [key],
  );

  return [value, toggle] as const;
}

/** Typed object stored under a key, merged over a fallback shape. */
export function readStoredObject<T extends object>(key: string, fallback: T): T {
  const stored = readObject(key);
  const merged = { ...fallback } as Record<string, unknown>;
  for (const field of Object.keys(fallback)) {
    if (stored[field] !== undefined) merged[field] = stored[field];
  }
  return merged as T;
}

export function writeStoredObject<T>(key: string, value: T) {
  writeStored(key, value);
}

export function readStoredList<T>(key: string): T[] {
  return readArray<T>(key);
}

export function writeStoredList<T>(key: string, value: T[]) {
  writeStored(key, value);
}

/** List held in this browser, with a setter that writes straight through. */
export function useStoredList<T>(key: string) {
  const [value, setValue] = useState<T[]>(() => readStoredList<T>(key));
  const update = useCallback(
    (next: T[]) => {
      setValue(next);
      writeStoredList(key, next);
    },
    [key],
  );
  return [value, update] as const;
}

export function readAnswers<T>(): T[] {
  return readArray<T>(ANSWERS_KEY);
}

export function writeAnswers<T>(answers: T[]) {
  writeStored(ANSWERS_KEY, answers);
}

/** Clears every FORMA key held in this browser and reports how many went. */
export function clearStoredPreferences(): number {
  let removed = 0;
  try {
    for (const key of [
      NOTIFICATIONS_KEY,
      SHARING_KEY,
      ANSWERS_KEY,
      EXERCISE_KEY,
      ONBOARDING_KEY,
      EQUIPMENT_KEY,
      CUSTOM_EXERCISES_KEY,
      ROUTINES_KEY,
      BESTS_KEY,
      WATER_KEY,
      CHALLENGES_KEY,
      UNITS_KEY,
      REMINDERS_KEY,
      DEVICES_KEY,
      RETENTION_KEY,
      PRIVACY_KEY,
      SORENESS_KEY,
      MEALS_KEY,
      MEASUREMENTS_KEY,
      SLEEP_KEY,
    ]) {
      if (localStorage.getItem(key) !== null) {
        localStorage.removeItem(key);
        removed += 1;
      }
    }
  } catch {
    return 0;
  }
  return removed;
}
