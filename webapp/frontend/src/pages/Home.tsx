import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Camera, Upload } from 'lucide-react';
import { SectionDivider } from '../components/Bits';
import { EXERCISES } from '../lib/exercises';
import { getHealth, type ApiHealth } from '../lib/api';

type ServiceState =
  | { kind: 'loading' }
  | { kind: 'ready'; health: ApiHealth }
  | { kind: 'error'; message: string };

const STEPS = [
  {
    n: '01',
    title: 'Film one clip',
    detail: 'Side-on or facing the camera, whole body in frame, one movement.',
  },
  {
    n: '02',
    title: 'Upload it',
    detail: 'Pick the movement. Face masking is on by default.',
  },
  {
    n: '03',
    title: 'Read the verdicts',
    detail: 'Matched, flagged with a fix, or not scored with the reason.',
  },
];

export default function Home() {
  const [service, setService] = useState<ServiceState>({ kind: 'loading' });

  useEffect(() => {
    let cancelled = false;
    getHealth()
      .then((health) => {
        if (!cancelled) setService({ kind: 'ready', health });
      })
      .catch((err) => {
        if (!cancelled) {
          setService({
            kind: 'error',
            message: err instanceof Error ? err.message : 'The service did not answer.',
          });
        }
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const real = service.kind === 'ready' && service.health.mode === 'real';

  return (
    <div className="flex flex-col gap-9 py-1">
      {/* Intro ------------------------------------------------------------- */}
      <section className="flex flex-col gap-5">
        <span className="label text-accentink">FORM REVIEW</span>
        <h1 className="display max-w-[13ch] text-[clamp(2.8rem,11vw,5.4rem)]">
          Check your form.
        </h1>
        <p className="max-w-[56ch] text-[15px] leading-relaxed text-muted sm:text-[16px]">
          Film one of nine movements. The GPU service estimates 2D pose, compares every rep with a
          validated good-form reference, and tells you what matched and what to fix.
        </p>
        <div className="flex flex-wrap items-center gap-2.5">
          <Link
            to="/review/upload"
            className="inline-flex min-h-12 items-center gap-2 rounded-ctl bg-accent px-5 text-[15px] font-bold text-onaccent transition-transform duration-200 hover:-translate-y-0.5 active:translate-y-0 active:scale-[0.98]"
          >
            <Upload size={18} strokeWidth={1.9} aria-hidden="true" />
            Upload a video
          </Link>
          <Link
            to="/review/live"
            className="inline-flex min-h-12 items-center gap-2 rounded-ctl border border-hair px-5 text-[15px] font-semibold text-ink transition-colors hover:border-accentink"
          >
            <Camera size={18} strokeWidth={1.9} aria-hidden="true" />
            Go live
          </Link>
        </div>
        <p className="label text-muted">
          GPU SERVICE · FACE MASK OPTION · NINE MOVEMENTS · NO BROWSER MODEL
        </p>
      </section>

      {/* How it works ------------------------------------------------------ */}
      <section className="grid grid-cols-1 gap-2.5 sm:grid-cols-3">
        {STEPS.map((step) => (
          <div key={step.n} className="rounded-tile border border-hair bg-surface p-4">
            <span className="label text-accentink">{step.n}</span>
            <h2 className="mt-2 text-[15px] font-semibold">{step.title}</h2>
            <p className="mt-1 text-[13px] leading-snug text-muted">{step.detail}</p>
          </div>
        ))}
      </section>

      {/* Supported movements ----------------------------------------------- */}
      <section className="flex flex-col gap-3">
        <SectionDivider label="SUPPORTED MOVEMENTS" hint="EXACTLY NINE" />
        <ul className="grid grid-cols-2 gap-2 sm:grid-cols-3">
          {EXERCISES.map((exercise, i) => (
            <li
              key={exercise.id}
              className="flex items-center gap-2.5 rounded-ctl border border-hair bg-surface px-3 py-2.5"
            >
              <span className="label tnum text-muted">{String(i + 1).padStart(2, '0')}</span>
              <span className="min-w-0 flex flex-col">
                <span className="truncate text-[13px] font-semibold">{exercise.name}</span>
                {exercise.experimental ? (
                  <span className="label text-warn">EXPERIMENTAL</span>
                ) : null}
              </span>
            </li>
          ))}
        </ul>
      </section>

      {/* Service status ---------------------------------------------------- */}
      <section className="flex flex-wrap items-center gap-x-3 gap-y-2 rounded-tile border border-hair bg-surface px-4 py-3">
        <span
          aria-hidden="true"
          className={`h-2 w-2 shrink-0 rounded-full ${
            service.kind === 'loading'
              ? 'bg-muted pulse-soft'
              : real
                ? 'bg-good'
                : service.kind === 'ready'
                  ? 'bg-warn'
                  : 'bg-bad'
          }`}
        />
        <p className="min-w-0 flex-1 text-[13px] leading-snug text-muted">
          {service.kind === 'loading' ? (
            'Checking the review service…'
          ) : service.kind === 'error' ? (
            <>
              <span className="text-ink">Service unreachable.</span> Start the launcher on the GPU
              machine, then reload.
            </>
          ) : service.health.mode === 'real' ? (
            <>
              <span className="text-ink">GPU service online.</span>{' '}
              {service.health.detectors.length} validated movements ready.
            </>
          ) : (
            <>
              <span className="text-ink">Replay mode.</span>{' '}
              {service.health.note.replace(/^Replay mode:\s*/i, '')}
            </>
          )}
        </p>
        <Link
          to="/review"
          className="label shrink-0 rounded-full border border-hair px-2.5 py-1 text-ink transition-colors hover:border-accentink"
        >
          OPEN REVIEW
        </Link>
      </section>

      <p className="label text-muted">
        RESEARCH PROTOTYPE · 2D POSE ONLY · NOT MEDICAL ADVICE
      </p>
    </div>
  );
}
