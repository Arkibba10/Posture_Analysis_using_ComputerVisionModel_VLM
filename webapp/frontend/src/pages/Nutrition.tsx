import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowLeft, Barcode, Camera, Droplets, Plus } from 'lucide-react';
import { motion } from 'framer-motion';
import { Caption, ErrorState, RegCross, SectionDivider, SkeletonLoader, Sticker } from '../components/Bits';
import { BarRows } from '../components/Charts';
import { getNutrition } from '../lib/data';
import { MEALS_KEY, WATER_KEY, readStoredList, readStoredObject, writeStoredObject, writeStoredList } from '../lib/prefs';
import { listStagger, riseItem } from '../lib/motion';
import type { MealEntry, MacroTotals, NutritionData } from '../lib/types';

interface WaterStore {
  glasses: number;
}

type FlowKind = 'barcode' | 'photo' | null;

function sumMacros(meals: MealEntry[]): MacroTotals {
  return meals.reduce(
    (totals, meal) => ({
      calories: totals.calories + meal.macros.calories,
      proteinG: totals.proteinG + meal.macros.proteinG,
      carbsG: totals.carbsG + meal.macros.carbsG,
      fatG: totals.fatG + meal.macros.fatG,
    }),
    { calories: 0, proteinG: 0, carbsG: 0, fatG: 0 },
  );
}

/**
 * Nutrition log. Barcode and photo entries are mock flows: they walk the steps
 * and add a typed mock meal, and say so on screen.
 */
export default function Nutrition() {
  const [data, setData] = useState<NutritionData | null>(null);
  const [added, setAdded] = useState<MealEntry[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [flow, setFlow] = useState<FlowKind>(null);
  const [glasses, setGlasses] = useState(0);

  const [name, setName] = useState('');
  const [calories, setCalories] = useState('');
  const [protein, setProtein] = useState('');
  const [slot, setSlot] = useState<MealEntry['slot']>('snack');

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      const nutrition = await getNutrition();
      setData(nutrition);
      setAdded(readStoredList<MealEntry>(MEALS_KEY));
      setGlasses(readStoredObject<WaterStore>(WATER_KEY, { glasses: 0 }).glasses);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Nutrition could not be read.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void load();
  }, []);

  const meals = [...(data?.meals ?? []), ...added];
  const totals = sumMacros(meals);

  const pushMeal = (meal: MealEntry) => {
    const next = [...added, meal];
    setAdded(next);
    writeStoredList(MEALS_KEY, next);
  };

  const runFlow = (kind: Exclude<FlowKind, null>) => {
    const meal: MealEntry =
      kind === 'barcode'
        ? {
            id: `meal-barcode-${Date.now()}`,
            name: 'Scanned bar · mock product',
            time: new Date().toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit' }),
            slot: 'snack',
            source: 'barcode',
            macros: { calories: 210, proteinG: 8, carbsG: 26, fatG: 7 },
          }
        : {
            id: `meal-photo-${Date.now()}`,
            name: 'Estimated plate · mock portions',
            time: new Date().toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit' }),
            slot: 'dinner',
            source: 'photo',
            macros: { calories: 540, proteinG: 36, carbsG: 52, fatG: 18 },
          };
    pushMeal(meal);
    setFlow(null);
  };

  const addManual = () => {
    const kcal = Number(calories);
    if (!name.trim() || !Number.isFinite(kcal) || kcal <= 0) return;
    pushMeal({
      id: `meal-manual-${Date.now()}`,
      name: name.trim(),
      time: new Date().toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit' }),
      slot,
      source: 'manual',
      macros: {
        calories: kcal,
        proteinG: Number(protein) || 0,
        carbsG: 0,
        fatG: 0,
      },
    });
    setName('');
    setCalories('');
    setProtein('');
    setSlot('snack');
  };

  /* Only meals this browser added can be removed; the mock log stays intact. */
  const removable = (meal: MealEntry) =>
    meal.id.startsWith('meal-manual-') || meal.id.startsWith('meal-barcode-') || meal.id.startsWith('meal-photo-');

  const removeMeal = (meal: MealEntry) => {
    const next = added.filter((entry) => entry.id !== meal.id);
    setAdded(next);
    writeStoredList(MEALS_KEY, next);
  };

  const setWater = (next: number) => {
    const clamped = Math.max(0, Math.min(data?.waterGoal ?? 8, next));
    setGlasses(clamped);
    writeStoredObject(WATER_KEY, { glasses: clamped });
  };

  return (
    <div className="flex flex-col gap-5">
      <div className="flex flex-wrap items-center gap-3">
        <Link
          to="/"
          className="inline-flex min-h-11 items-center gap-2 rounded-ctl border border-hair px-3 text-[14px] font-semibold text-ink transition-colors hover:border-accentink"
        >
          <ArrowLeft size={16} strokeWidth={1.75} aria-hidden="true" />
          Home
        </Link>
        <Sticker tone="accent">NUTRITION</Sticker>
        <Sticker tone="muted">LIGHTWEIGHT · MOCK</Sticker>
      </div>

      <header className="relative">
        <h1 className="display text-[clamp(2.2rem,9vw,4.2rem)]">
          Meal <span className="outline-type">log</span>
        </h1>
        <p className="mt-3 max-w-[54ch] text-[15px] leading-relaxed text-muted">
          Meals, macros and water. Barcode and photo entries are mock flows in this build: they add
          typed mock meals and never claim a real lookup or estimate.
        </p>
      </header>

      {loading ? (
        <SkeletonLoader label="READING NUTRITION" />
      ) : error ? (
        <ErrorState message={error} onRetry={() => void load()} />
      ) : data ? (
        <>
          {/* Macros ------------------------------------------------------------ */}
          <SectionDivider label="MACROS TODAY" hint="AGAINST TARGET" />
          <section className="grid grid-cols-1 gap-3 lg:grid-cols-12">
            <div className="rounded-tile border border-hair bg-surface p-5 lg:col-span-5 lg:p-6">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h2 className="display-mid text-xl">Macros</h2>
                <RegCross className="text-accentink" />
              </div>
              <div className="mt-4">
                <BarRows
                  rows={[
                    { label: `Calories · target ${data.targets.calories}`, value: totals.calories, max: data.targets.calories },
                    { label: `Protein · target ${data.targets.proteinG} g`, value: totals.proteinG, max: data.targets.proteinG },
                    { label: `Carbs · target ${data.targets.carbsG} g`, value: totals.carbsG, max: data.targets.carbsG },
                    { label: `Fat · target ${data.targets.fatG} g`, value: totals.fatG, max: data.targets.fatG },
                  ]}
                  unit=""
                />
              </div>
              <Caption>BAR LENGTH SHOWS WHAT IS LOGGED AGAINST EACH TARGET, CAPPED AT IT.</Caption>
            </div>

            {/* Water ----------------------------------------------------------- */}
            <div className="flex flex-col gap-3 rounded-tile border border-hair bg-surface p-5 lg:col-span-4 lg:p-6">
              <span className="label flex items-center gap-2 text-ink">
                <Droplets size={14} strokeWidth={1.75} aria-hidden="true" />
                WATER
              </span>
              <p className="mono text-[13px] text-muted tnum">
                {glasses} OF {data.waterGoal} GLASS
              </p>
              <div className="flex flex-wrap gap-1.5">
                {Array.from({ length: data.waterGoal }).map((_, i) => (
                  <button
                    key={i}
                    type="button"
                    onClick={() => setWater(i + 1 === glasses ? i : i + 1)}
                    aria-pressed={i < glasses}
                    aria-label={`Mark glass ${i + 1}`}
                    className={`h-11 w-11 rounded-ctl border transition-colors ${
                      i < glasses ? 'border-accentink bg-accent' : 'border-hair bg-raised hover:border-muted'
                    }`}
                  />
                ))}
              </div>
              <div className="mt-auto flex items-center gap-2 border-t border-hair pt-3">
                <button
                  type="button"
                  onClick={() => setWater(glasses - 1)}
                  className="label min-h-11 rounded-ctl border border-hair px-3 text-ink transition-colors hover:border-accentink"
                >
                  REMOVE
                </button>
                <button
                  type="button"
                  onClick={() => setWater(glasses + 1)}
                  className="label min-h-11 rounded-ctl bg-accent px-3 text-onaccent transition-transform duration-200 hover:-translate-y-0.5 active:translate-y-0"
                >
                  ADD GLASS
                </button>
              </div>
            </div>

            {/* Log entry points ------------------------------------------------- */}
            <div className="flex flex-col gap-2.5 rounded-tile border border-hair bg-surface p-5 lg:col-span-3 lg:p-6">
              <span className="label text-ink">LOG A MEAL</span>
              <button
                type="button"
                onClick={() => setFlow('barcode')}
                className="inline-flex min-h-12 items-center gap-2 rounded-ctl border border-hair px-4 text-[14px] font-semibold text-ink transition-colors hover:border-accentink"
              >
                <Barcode size={18} strokeWidth={1.75} aria-hidden="true" />
                Barcode
              </button>
              <button
                type="button"
                onClick={() => setFlow('photo')}
                className="inline-flex min-h-12 items-center gap-2 rounded-ctl border border-hair px-4 text-[14px] font-semibold text-ink transition-colors hover:border-accentink"
              >
                <Camera size={18} strokeWidth={1.75} aria-hidden="true" />
                Photo
              </button>
              <Caption>MOCK FLOWS · NO LOOKUP IS PERFORMED</Caption>
            </div>
          </section>

          {/* Mock flow ---------------------------------------------------------- */}
          {flow ? (
            <motion.section
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              className="flex flex-col gap-3 rounded-tile border border-hair bg-surface p-5 sm:p-6"
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h2 className="display-mid text-xl">
                  {flow === 'barcode' ? 'Barcode entry' : 'Photo entry'} · mock flow
                </h2>
                <Sticker tone="muted">NOT A REAL SCAN</Sticker>
              </div>
              <ol className="flex flex-col gap-2">
                {(flow === 'barcode' ? data.barcodeSteps : data.photoSteps).map((step, i) => (
                  <li key={step} className="flex gap-3 rounded-ctl border border-hair bg-raised px-3 py-2.5">
                    <span className="mono shrink-0 text-sm tnum text-accentink">
                      {String(i + 1).padStart(2, '0')}
                    </span>
                    <span className="text-[14px] leading-snug">{step}</span>
                  </li>
                ))}
              </ol>
              <div className="flex flex-wrap items-center gap-2.5 border-t border-hair pt-4">
                <button
                  type="button"
                  onClick={() => runFlow(flow)}
                  className="inline-flex min-h-12 items-center gap-2 rounded-ctl bg-accent px-5 text-[15px] font-bold text-onaccent transition-transform duration-200 hover:-translate-y-0.5 active:translate-y-0"
                >
                  <Plus size={16} strokeWidth={2} aria-hidden="true" />
                  Add the mock meal
                </button>
                <button
                  type="button"
                  onClick={() => setFlow(null)}
                  className="label min-h-12 rounded-ctl border border-hair px-5 text-ink transition-colors hover:border-accentink"
                >
                  CANCEL
                </button>
              </div>
            </motion.section>
          ) : null}

          {/* Meal log ----------------------------------------------------------- */}
          <SectionDivider label="MEAL LOG" hint={`${meals.length} MEALS TODAY`}
          />
          {meals.length === 0 ? (
            <p className="rounded-tile border border-dashed border-hair bg-surface p-5 text-[14px] text-muted">
              Nothing logged today. Add a meal below, or run the barcode or photo flow.
            </p>
          ) : null}
          <motion.ul variants={listStagger} initial="hidden" animate="show" className="flex flex-col gap-1.5">
            {meals.map((meal) => (
              <motion.li key={meal.id} variants={riseItem}>
                <article className="flex flex-wrap items-center gap-3 rounded-ctl border border-hair bg-surface px-4 py-3">
                  <span className="mono text-[12px] text-muted tnum">{meal.time}</span>
                  <span className="min-w-0 flex-1">
                    <span className="block text-[14px] font-semibold">{meal.name}</span>
                    <span className="label block text-muted">
                      {meal.slot.toUpperCase()} · {meal.source.toUpperCase()}
                    </span>
                  </span>
                  <span className="mono text-[13px] text-muted tnum">
                    {meal.macros.calories} KCAL · P {meal.macros.proteinG} · C {meal.macros.carbsG} · F{' '}
                    {meal.macros.fatG}
                  </span>
                  {removable(meal) ? (
                    <button
                      type="button"
                      onClick={() => removeMeal(meal)}
                      aria-label={`Remove ${meal.name} from the log`}
                      className="label min-h-11 rounded-ctl border border-hair px-3 text-muted transition-colors hover:border-accentink hover:text-ink"
                    >
                      REMOVE
                    </button>
                  ) : null}
                </article>
              </motion.li>
            ))}
          </motion.ul>

          {/* Manual add ---------------------------------------------------------- */}
          <section className="flex flex-col gap-3 rounded-tile border border-hair bg-surface p-5 sm:p-6">
            <h2 className="display-mid text-xl">Add a meal</h2>
            <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-4">
              <label className="flex flex-col gap-1.5">
                <span className="label text-muted">NAME</span>
                <input
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder="Rice and beans"
                  className="h-12 w-full min-w-0 rounded-ctl border border-hair bg-raised px-3 text-[15px] outline-none focus-visible:border-accentink"
                />
              </label>
              <label className="flex flex-col gap-1.5">
                <span className="label text-muted">CALORIES</span>
                <input
                  type="number"
                  inputMode="numeric"
                  value={calories}
                  onChange={(e) => setCalories(e.target.value)}
                  placeholder="520"
                  className="mono h-12 w-full min-w-0 rounded-ctl border border-hair bg-raised px-3 text-[15px] tnum outline-none focus-visible:border-accentink"
                />
              </label>
              <label className="flex flex-col gap-1.5">
                <span className="label text-muted">SLOT</span>
                <select
                  value={slot}
                  onChange={(e) => setSlot(e.target.value as MealEntry['slot'])}
                  className="h-12 w-full min-w-0 rounded-ctl border border-hair bg-raised px-3 text-[15px] outline-none focus-visible:border-accentink"
                >
                  {(['breakfast', 'lunch', 'dinner', 'snack'] as const).map((option) => (
                    <option key={option} value={option}>
                      {option.toUpperCase()}
                    </option>
                  ))}
                </select>
              </label>
              <label className="flex flex-col gap-1.5">
                <span className="label text-muted">PROTEIN · G</span>
                <input
                  type="number"
                  inputMode="numeric"
                  value={protein}
                  onChange={(e) => setProtein(e.target.value)}
                  placeholder="38"
                  className="mono h-12 w-full min-w-0 rounded-ctl border border-hair bg-raised px-3 text-[15px] tnum outline-none focus-visible:border-accentink"
                />
              </label>
            </div>
            <div className="flex flex-wrap items-center gap-2.5">
              <button
                type="button"
                onClick={addManual}
                disabled={!name.trim() || !calories}
                className="inline-flex min-h-12 items-center gap-2 rounded-ctl bg-accent px-5 text-[15px] font-bold text-onaccent transition-transform duration-200 hover:-translate-y-0.5 active:translate-y-0 disabled:cursor-not-allowed disabled:opacity-40"
              >
                <Plus size={16} strokeWidth={2} aria-hidden="true" />
                Add to log
              </button>
              <Caption>SAVED IN THIS BROWSER ALONGSIDE THE MOCK LOG.</Caption>
            </div>
          </section>
        </>
      ) : null}
    </div>
  );
}
