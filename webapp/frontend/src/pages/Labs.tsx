import { Link } from 'react-router-dom';
import {
  ArrowUpRight,
  Camera,
  Dumbbell,
  FlaskConical,
  HeartPulse,
  ScanLine,
  Settings2,
  ShieldCheck,
  TrendingUp,
  type LucideIcon,
} from 'lucide-react';

interface LabLink {
  to: string;
  name: string;
  detail: string;
}

interface LabGroup {
  title: string;
  detail: string;
  Icon: LucideIcon;
  links: LabLink[];
}

const GROUPS: LabGroup[] = [
  {
    title: 'Training',
    detail: 'Programme, plan, exercise library and the workout player.',
    Icon: Dumbbell,
    links: [
      { to: '/train', name: 'Programs', detail: 'Programme templates and the adaptive plan.' },
      { to: '/train/plan', name: 'Plan', detail: 'Weekly schedule with change reasons.' },
      { to: '/train/library', name: 'Exercise library', detail: 'Movements beyond the supported nine.' },
      { to: '/train/workout', name: 'Workout player', detail: 'Set logging, rest timer and plate maths.' },
    ],
  },
  {
    title: 'Progress',
    detail: 'Trends, streaks and the weekly form report.',
    Icon: TrendingUp,
    links: [
      { to: '/progress', name: 'Progress', detail: 'Measurements, photos and personal bests.' },
      { to: '/progress/streaks', name: 'Streaks', detail: 'Consistency and challenge cards.' },
      { to: '/review/report', name: 'Weekly report', detail: 'Counts-only form summary.' },
    ],
  },
  {
    title: 'Wellness',
    detail: 'Nutrition and recovery surfaces.',
    Icon: HeartPulse,
    links: [
      { to: '/nutrition', name: 'Nutrition', detail: 'Targets, meal log and mock scans.' },
      { to: '/recovery', name: 'Recovery', detail: 'Sleep, soreness and rest-day suggestion.' },
    ],
  },
  {
    title: 'Setup',
    detail: 'Onboarding and connected devices.',
    Icon: Settings2,
    links: [
      { to: '/onboarding', name: 'Onboarding', detail: 'Equipment, goals, experience and work-arounds.' },
      { to: '/profile/devices', name: 'Connected devices', detail: 'Mock device list and sync states.' },
    ],
  },
  {
    title: 'Internal',
    detail: 'Evaluation and blinded review tools.',
    Icon: ShieldCheck,
    links: [
      { to: '/admin', name: 'Admin overview', detail: 'Model version and nine-exercise coverage.' },
      { to: '/admin/reviewer', name: 'Reviewer queue', detail: 'Blinded rating interface.' },
    ],
  },
];

export default function Labs() {
  return (
    <div className="flex flex-col gap-8">
      <header className="flex flex-col gap-3">
        <span className="label flex items-center gap-2 text-warn">
          <FlaskConical size={14} strokeWidth={1.75} aria-hidden="true" />
          LABS
        </span>
        <h1 className="display text-[clamp(2.2rem,7vw,3.6rem)]">Prototype screens</h1>
        <p className="max-w-[62ch] text-[15px] leading-relaxed text-muted">
          These screens were built as interface prototypes. Everything here reads typed mock data and
          is not connected to the review service. They are kept for reference only.
        </p>
      </header>

      <section className="rounded-tile border border-hair bg-surface p-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <p className="label text-accentink">BUILT AND CONNECTED</p>
            <p className="mt-1.5 text-[14px] text-muted">
              The real app: upload a clip or use the camera, then read per-rep verdicts.
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <Link
              to="/review/upload"
              className="inline-flex min-h-10 items-center gap-2 rounded-ctl bg-accent px-3.5 text-[14px] font-bold text-onaccent"
            >
              <ScanLine size={16} strokeWidth={1.9} aria-hidden="true" />
              Form review
            </Link>
            <Link
              to="/review/live"
              className="inline-flex min-h-10 items-center gap-2 rounded-ctl border border-hair px-3.5 text-[14px] font-semibold transition-colors hover:border-accentink"
            >
              <Camera size={16} strokeWidth={1.9} aria-hidden="true" />
              Live camera
            </Link>
          </div>
        </div>
      </section>

      {GROUPS.map((group) => (
        <section key={group.title} className="flex flex-col gap-3">
          <div className="flex items-center gap-2.5">
            <group.Icon size={17} strokeWidth={1.8} className="text-muted" aria-hidden="true" />
            <h2 className="label text-ink">{group.title.toUpperCase()}</h2>
            <span className="label hidden text-muted sm:inline">{group.detail.toUpperCase()}</span>
            <span aria-hidden="true" className="h-px flex-1 bg-hair" />
          </div>
          <ul className="grid grid-cols-1 gap-2.5 sm:grid-cols-2 lg:grid-cols-3">
            {group.links.map((link) => (
              <li key={link.to}>
                <Link
                  to={link.to}
                  className="group flex h-full items-start gap-3 rounded-tile border border-hair bg-surface p-4 transition-colors hover:border-accentink"
                >
                  <span className="min-w-0 flex-1">
                    <span className="flex items-center gap-2">
                      <span className="text-[15px] font-semibold">{link.name}</span>
                      <span className="label rounded-full border border-warn/40 px-2 py-0.5 text-warn">
                        MOCK
                      </span>
                    </span>
                    <span className="mt-1 block text-[13px] leading-snug text-muted">{link.detail}</span>
                  </span>
                  <ArrowUpRight
                    size={16}
                    strokeWidth={2}
                    aria-hidden="true"
                    className="mt-0.5 shrink-0 text-muted transition-transform duration-200 group-hover:-translate-y-0.5 group-hover:translate-x-0.5"
                  />
                </Link>
              </li>
            ))}
          </ul>
        </section>
      ))}

      <p className="label text-muted">
        EACH SCREEN HAS ITS OWN ROUTE AND CAN BE REMOVED WITHOUT TOUCHING FORM REVIEW
      </p>
    </div>
  );
}
