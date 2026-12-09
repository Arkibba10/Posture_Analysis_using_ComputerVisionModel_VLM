import { useState } from 'react';
import { Caption } from './Bits';
import { platesForSide, formatWeight } from '../lib/workout';
import type { PlateConfig } from '../lib/types';

/**
 * Plate calculator. Loads the bar first, then the largest plates, and says so
 * plainly when a target cannot be built.
 */
export function PlateCalculator({ config }: { config: PlateConfig }) {
  const [target, setTarget] = useState(100);
  const result = platesForSide(target, config);

  return (
    <div className="flex flex-col gap-3 rounded-ctl border border-hair bg-raised p-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <span className="label text-ink">PLATE CALCULATOR</span>
        <span className="label text-muted tnum">BAR {formatWeight(config.barKg)} KG</span>
      </div>

      <label htmlFor="plate-target" className="label text-muted">
        TARGET LOAD · KG
      </label>
      <input
        id="plate-target"
        type="number"
        inputMode="decimal"
        min={config.barKg}
        step={2.5}
        value={target}
        onChange={(e) => setTarget(Number(e.target.value) || 0)}
        className="mono h-12 w-full rounded-ctl border border-hair bg-surface px-3 text-[16px] tnum outline-none focus-visible:border-accentink"
      />

      <div className="flex flex-wrap gap-1.5">
        {result.plates.length === 0 ? (
          <span className="label rounded-ctl border border-hair px-3 py-2 text-muted">
            {result.achievable ? 'BAR ONLY' : 'BELOW BAR WEIGHT'}
          </span>
        ) : (
          result.plates.map((plate, i) => (
            <span key={`${plate}-${i}`} className="mono rounded-ctl bg-accent px-3 py-2 text-[14px] text-onaccent tnum">
              {formatWeight(plate)}
            </span>
          ))
        )}
      </div>

      <p className="mono text-[11px] leading-relaxed text-muted">
        {result.achievable
          ? `${result.plates.length} PLATES PER SIDE · ${formatWeight(target)} KG TOTAL`
          : `${formatWeight(result.remainderKg)} KG PER SIDE COULD NOT BE LOADED`}
      </p>
      <Caption>PER SIDE · SMALLEST PLATE {formatWeight(config.plateSizes[config.plateSizes.length - 1])} KG</Caption>
    </div>
  );
}
