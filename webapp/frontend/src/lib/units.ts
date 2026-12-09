import { useCallback, useState } from 'react';
import { UNITS_KEY, readStoredObject, writeStoredObject } from './prefs';
import { formatWeight } from './workout';
import type { Units } from './types';

interface UnitsStore {
  units: Units;
}

const KG_PER_LB = 2.20462;

/**
 * Weight display units. One persisted setting, applied wherever a weight is
 * printed so the choice is never decorative.
 */
export function useUnits() {
  const [units, setUnitsState] = useState<Units>(() =>
    readStoredObject<UnitsStore>(UNITS_KEY, { units: 'kg' }).units,
  );

  const setUnits = useCallback((next: Units) => {
    setUnitsState(next);
    writeStoredObject(UNITS_KEY, { units: next } satisfies UnitsStore);
  }, []);

  const convert = useCallback(
    (kg: number) => (units === 'kg' ? kg : Math.round(kg * KG_PER_LB * 10) / 10),
    [units],
  );

  /** e.g. "110 KG" or "242.5 LB". */
  const format = useCallback(
    (kg: number) => (kg > 0 ? `${formatWeight(convert(kg))} ${units.toUpperCase()}` : '—'),
    [convert, units],
  );

  return { units, setUnits, convert, format };
}
