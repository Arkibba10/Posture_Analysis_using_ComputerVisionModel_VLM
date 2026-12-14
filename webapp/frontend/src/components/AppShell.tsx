import { useCallback, useEffect, useRef, useState, type ReactNode } from 'react';
import { Link, NavLink, useLocation } from 'react-router-dom';
import { AnimatePresence, motion } from 'framer-motion';
import {
  Camera,
  FlaskConical,
  Home,
  Moon,
  ScanLine,
  Sun,
  UserRound,
  type LucideIcon,
} from 'lucide-react';
import { LogoMark, Wordmark } from './Logo';
import { useTheme } from '../lib/theme';
import { EASE, DUR } from '../lib/motion';

interface NavItem {
  to: string;
  label: string;
  Icon: LucideIcon;
  end?: boolean;
}

const HOME: NavItem = { to: '/', label: 'Home', Icon: Home, end: true };
const REVIEW: NavItem = { to: '/review', label: 'Form review', Icon: ScanLine, end: true };
const LIVE: NavItem = { to: '/review/live', label: 'Live camera', Icon: Camera, end: true };
const LABS: NavItem = { to: '/labs', label: 'Labs', Icon: FlaskConical };
const PROFILE: NavItem = { to: '/profile', label: 'Profile', Icon: UserRound };

const MOBILE_ORDER: NavItem[] = [HOME, REVIEW, LIVE, LABS];
const RAIL_ORDER: NavItem[] = [REVIEW, HOME, LIVE, LABS];

const LAB_ROUTES = [
  '/train',
  '/progress',
  '/nutrition',
  '/recovery',
  '/onboarding',
  '/admin',
  '/profile/devices',
  '/review/report',
];

function isLabRoute(pathname: string): boolean {
  return LAB_ROUTES.some((route) => pathname === route || pathname.startsWith(`${route}/`));
}

const THEME_LABEL = {
  dark: 'Theme: dark',
  light: 'Theme: light',
} as const;

/** Icon button with a tooltip on hover, keyboard focus and touch long-press. */
function NavButton({
  item,
  primary = false,
  orientation = 'bottom',
}: {
  item: NavItem;
  primary?: boolean;
  orientation?: 'bottom' | 'right';
}) {
  const [tip, setTip] = useState(false);
  const timer = useRef<number | null>(null);
  const hideTimer = useRef<number | null>(null);
  const { Icon } = item;

  const clear = useCallback(() => {
    if (timer.current) window.clearTimeout(timer.current);
    timer.current = null;
  }, []);

  useEffect(() => () => {
    clear();
    if (hideTimer.current) window.clearTimeout(hideTimer.current);
  }, [clear]);

  const onPointerDown = () => {
    clear();
    timer.current = window.setTimeout(() => setTip(true), 320);
  };

  const onPointerUp = () => {
    clear();
    if (tip) {
      if (hideTimer.current) window.clearTimeout(hideTimer.current);
      hideTimer.current = window.setTimeout(() => setTip(false), 1400);
    }
  };

  const tipPos =
    orientation === 'bottom'
      ? 'bottom-full left-1/2 -translate-x-1/2 mb-3'
      : 'left-full top-1/2 -translate-y-1/2 ml-3';

  return (
    <NavLink
      to={item.to}
      end={item.end}
      aria-label={item.label}
      onPointerDown={onPointerDown}
      onPointerUp={onPointerUp}
      onPointerLeave={() => { clear(); setTip(false); }}
      onPointerCancel={clear}
      onBlur={() => setTip(false)}
      className={({ isActive }) =>
        `group relative flex items-center justify-center rounded-full transition-[color,background-color,transform] duration-200 active:scale-90 ${
          primary ? 'h-[56px] w-[56px]' : 'h-11 w-11'
        } ${
          primary
            ? 'bg-accent text-onaccent hover:bg-accent/90'
            : isActive
              ? 'text-accentink'
              : 'text-muted hover:text-ink'
        }`
      }
    >
      {({ isActive }) => (
        <>
          {isActive && !primary ? (
            <motion.span
              layoutId={`nav-pill-${orientation}`}
              transition={{ duration: DUR.base, ease: EASE }}
              aria-hidden="true"
              className="absolute inset-0 rounded-full bg-raised"
            />
          ) : null}
          <span className="relative flex items-center justify-center">
            <Icon
              size={primary ? 24 : 21}
              strokeWidth={1.75}
              fill="currentColor"
              fillOpacity={isActive && !primary ? 0.14 : 0}
              aria-hidden="true"
            />
          </span>
          {isActive ? (
            <motion.span
              layoutId={`nav-dot-${orientation}`}
              transition={{ duration: DUR.base, ease: EASE }}
              aria-hidden="true"
              className={`absolute rounded-full bg-accentink ${
                orientation === 'bottom' ? '-bottom-1.5 h-1 w-1' : '-right-1.5 h-1 w-1'
              }`}
            />
          ) : null}
          <span
            role="tooltip"
            className={`label pointer-events-none absolute z-40 whitespace-nowrap rounded-ctl bg-ink px-2 py-1 text-bg transition-opacity ${tipPos} ${
              tip ? 'opacity-100' : 'opacity-0 group-hover:opacity-100 group-focus-visible:opacity-100'
            }`}
          >
            {item.label}
          </span>
        </>
      )}
    </NavLink>
  );
}

function ThemeButton({ className = '' }: { className?: string }) {
  const { mode, cycle } = useTheme();
  const Icon = mode === 'dark' ? Moon : Sun;
  return (
    <button
      type="button"
      onClick={cycle}
      aria-label={`${THEME_LABEL[mode]}. Activate to switch to ${mode === 'dark' ? 'light' : 'dark'}.`}
      className={`group relative flex h-10 w-10 items-center justify-center rounded-ctl border border-hair text-ink transition-colors hover:border-accentink ${className}`}
    >
      <Icon size={18} strokeWidth={1.75} aria-hidden="true" />
      <span
        role="tooltip"
        className="label pointer-events-none absolute right-full top-1/2 mr-3 -translate-y-1/2 whitespace-nowrap rounded-ctl bg-ink px-2 py-1 text-bg opacity-0 transition-opacity group-hover:opacity-100 group-focus-visible:opacity-100"
      >
        {THEME_LABEL[mode].toUpperCase()}
      </span>
    </button>
  );
}

function ProfileLink({ className = '' }: { className?: string }) {
  return (
    <Link
      to={PROFILE.to}
      aria-label={PROFILE.label}
      className={`flex h-10 w-10 items-center justify-center rounded-ctl border border-hair text-ink transition-colors hover:border-accentink ${className}`}
    >
      <UserRound size={18} strokeWidth={1.75} aria-hidden="true" />
    </Link>
  );
}

export function AppShell({ children }: { children: ReactNode }) {
  const { pathname } = useLocation();
  const labRoute = isLabRoute(pathname);

  useEffect(() => {
    window.scrollTo({ top: 0, behavior: 'auto' });
  }, [pathname]);

  return (
    <div className="min-h-screen bg-bg text-ink">
      <a href="#main" className="skip-link label">
        SKIP TO CONTENT
      </a>

      {/* Tablet + desktop: slim icon rail. Review leads. */}
      <nav
        aria-label="Primary"
        className="safe-top fixed inset-y-0 left-0 z-40 hidden w-[80px] flex-col items-center gap-2 border-r border-hair bg-surface py-4 md:flex"
      >
        <Link to="/" aria-label="FORMA home" className="mb-4 text-accentink">
          <LogoMark className="h-8 w-8" />
        </Link>
        {RAIL_ORDER.map((item) => (
          <NavButton key={item.to} item={item} primary={item.to === '/review'} orientation="right" />
        ))}
        <div className="mt-auto flex flex-col items-center gap-2.5">
          <ProfileLink />
          <ThemeButton />
        </div>
      </nav>

      <div className="md:pl-[80px]">
        <header className="safe-top sticky top-0 z-30 border-b border-hair bg-bg/95 backdrop-blur">
          <div className="mx-auto flex h-14 max-w-[1200px] items-center gap-3 px-4 sm:px-6 lg:px-8">
            <Link to="/" aria-label="FORMA home" className="text-accentink md:hidden">
              <LogoMark className="h-7 w-7" />
            </Link>
            <Wordmark className="hidden md:inline" />
            <span className="label hidden text-muted lg:inline">FORM REVIEW</span>
            <div className="ml-auto flex items-center gap-2 md:hidden">
              <ProfileLink />
              <ThemeButton />
            </div>
          </div>
        </header>

        {labRoute ? (
          <div className="border-b border-hair bg-raised">
            <div className="mx-auto flex max-w-[1200px] items-center gap-2 px-4 py-2 sm:px-6 lg:px-8">
              <FlaskConical size={14} strokeWidth={1.75} className="shrink-0 text-warn" aria-hidden="true" />
              <p className="label min-w-0 truncate text-muted">
                PROTOTYPE SCREEN · MOCK DATA · NOT CONNECTED TO THE REVIEW SERVICE
              </p>
              <Link
                to="/labs"
                className="label ml-auto shrink-0 rounded-full border border-hair px-2.5 py-1 text-ink transition-colors hover:border-accentink"
              >
                LABS
              </Link>
            </div>
          </div>
        ) : null}

        <main
          id="main"
          className="mx-auto max-w-[1200px] px-4 pb-[132px] pt-5 sm:px-6 md:pb-16 lg:px-8"
        >
          <AnimatePresence mode="wait" initial={false}>
            <motion.div
              key={pathname}
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -4 }}
              transition={{ duration: DUR.base, ease: EASE }}
            >
              {children}
            </motion.div>
          </AnimatePresence>
        </main>
      </div>

      {/* Phone: floating bottom bar. Profile and theme live in the header. */}
      <nav
        aria-label="Primary"
        className="safe-bottom fixed inset-x-0 bottom-0 z-40 px-3 md:hidden"
      >
        <div className="mx-auto flex max-w-[420px] items-center justify-between gap-1 rounded-[26px] border border-hair bg-surface px-3 py-2 shadow-[0_8px_30px_rgba(0,0,0,0.35)]">
          {MOBILE_ORDER.map((item) => (
            <NavButton key={item.to} item={item} primary={item.to === '/review'} orientation="bottom" />
          ))}
        </div>
      </nav>
    </div>
  );
}
