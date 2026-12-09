import { useCallback, useEffect, useRef, useState, type ReactNode } from 'react';
import { NavLink, useLocation } from 'react-router-dom';
import { AnimatePresence, motion } from 'framer-motion';
import { Dumbbell, Home, Monitor, Moon, ScanLine, Sun, TrendingUp, UserRound, type LucideIcon } from 'lucide-react';
import { LogoMark, Wordmark } from './Logo';
import { useTheme } from '../lib/theme';
import { EASE, DUR } from '../lib/motion';

interface NavItem {
  to: string;
  label: string;
  Icon: LucideIcon;
}

const HOME: NavItem = { to: '/', label: 'Home', Icon: Home };
const TRAIN: NavItem = { to: '/train', label: 'Train', Icon: Dumbbell };
const REVIEW: NavItem = { to: '/review', label: 'Form Review', Icon: ScanLine };
const PROGRESS: NavItem = { to: '/progress', label: 'Progress', Icon: TrendingUp };
const PROFILE: NavItem = { to: '/profile', label: 'Profile', Icon: UserRound };

const MOBILE_ORDER: NavItem[] = [HOME, TRAIN, REVIEW, PROGRESS, PROFILE];
const RAIL_ORDER: NavItem[] = [REVIEW, HOME, TRAIN, PROGRESS, PROFILE];

const THEME_LABEL = {
  system: 'Theme: system',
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

  /* Icon-only navigation on both the phone bar and the rail. Every item keeps
     an aria-label and a tooltip on hover, focus and long-press. */

  return (
    <NavLink
      to={item.to}
      aria-label={item.label}
      onPointerDown={onPointerDown}
      onPointerUp={onPointerUp}
      onPointerLeave={() => { clear(); setTip(false); }}
      onPointerCancel={clear}
      onBlur={() => setTip(false)}
      className={({ isActive }) =>
        `group relative flex items-center justify-center rounded-full transition-[color,background-color,transform] duration-200 active:scale-90 ${
          primary ? 'h-[60px] w-[60px]' : 'h-11 w-11'
        } ${
          primary
            ? isActive
              ? 'bg-accent text-onaccent ring-2 ring-accentink'
              : 'bg-accent text-onaccent hover:bg-accent/90'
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
              size={primary ? 26 : 22}
              strokeWidth={1.75}
              fill="currentColor"
              fillOpacity={isActive && !primary ? 0.16 : 0}
              aria-hidden="true"
            />
          </span>
          {isActive ? (
            <motion.span
              layoutId={`nav-dot-${orientation}`}
              transition={{ duration: DUR.base, ease: EASE }}
              aria-hidden="true"
              className={`absolute rounded-full bg-accentink ${
                orientation === 'bottom' ? '-bottom-2 h-1 w-1' : '-right-2 h-1 w-1'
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
  const Icon = mode === 'system' ? Monitor : mode === 'dark' ? Moon : Sun;
  return (
    <button
      type="button"
      onClick={cycle}
      aria-label={`${THEME_LABEL[mode]}. Activate to switch to ${
        mode === 'system' ? 'dark' : mode === 'dark' ? 'light' : 'system'
      }.`}
      className={`group relative flex h-11 w-11 items-center justify-center rounded-ctl border border-hair text-ink transition-colors hover:border-accentink ${className}`}
    >
      <Icon size={19} strokeWidth={1.75} aria-hidden="true" />
      <span
        role="tooltip"
        className="label pointer-events-none absolute right-full top-1/2 mr-3 -translate-y-1/2 whitespace-nowrap rounded-ctl bg-ink px-2 py-1 text-bg opacity-0 transition-opacity group-hover:opacity-100 group-focus-visible:opacity-100"
      >
        {THEME_LABEL[mode].toUpperCase()}
      </span>
    </button>
  );
}

export function AppShell({ children }: { children: ReactNode }) {
  const { pathname } = useLocation();

  useEffect(() => {
    window.scrollTo({ top: 0, behavior: 'auto' });
  }, [pathname]);

  return (
    <div className="min-h-screen bg-bg text-ink">
      <a href="#main" className="skip-link label">
        SKIP TO CONTENT
      </a>

      {/* Tablet + desktop: slim icon-only rail, Review first as the primary action. */}
      <nav
        aria-label="Primary"
        className="safe-top fixed inset-y-0 left-0 z-40 hidden w-[84px] flex-col items-center gap-2 border-r border-hair bg-surface py-4 md:flex"
      >
        <NavLink to="/" aria-label="FORMA home" className="mb-3 text-accentink">
          <LogoMark className="h-9 w-9" />
        </NavLink>
        {RAIL_ORDER.map((item) => (
          <NavButton key={item.to} item={item} primary={item.to === '/review'} orientation="right" />
        ))}
        <div className="mt-auto flex flex-col items-center gap-3">
          <span aria-hidden="true" className="h-6 w-px bg-hair" />
          <ThemeButton />
        </div>
      </nav>

      <div className="md:pl-[84px]">
        <header className="safe-top sticky top-0 z-30 border-b border-hair bg-bg">
          <div className="mx-auto flex h-14 max-w-[1240px] items-center gap-3 px-4 sm:px-6 lg:px-8">
            <NavLink to="/" aria-label="FORMA home" className="text-accentink md:hidden">
              <LogoMark className="h-7 w-7" />
            </NavLink>
            <Wordmark className="hidden md:inline" />
            <span className="label hidden text-muted lg:inline">FORM REVIEW · PHASE 1</span>
            <span className="label ml-auto rounded-full border border-hair px-2.5 py-1 text-muted md:hidden">
              P1
            </span>
            <ThemeButton className="md:hidden" />
          </div>
        </header>

        <main
          id="main"
          className="mx-auto max-w-[1240px] px-4 pb-[168px] pt-5 sm:px-6 md:pb-16 lg:px-8"
        >
          <AnimatePresence mode="wait" initial={false}>
            <motion.div
              key={pathname}
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -6 }}
              transition={{ duration: DUR.base, ease: EASE }}
            >
              {children}
            </motion.div>
          </AnimatePresence>
        </main>
      </div>

      {/* Phone: floating icon-only bar. */}
      <nav
        aria-label="Primary"
        className="safe-bottom fixed inset-x-0 bottom-0 z-40 px-3 md:hidden"
      >
        <div className="mx-auto flex max-w-[440px] items-end justify-between gap-1 rounded-[28px] border border-hair bg-surface px-3 py-2">
          {MOBILE_ORDER.map((item) => (
            <NavButton key={item.to} item={item} primary={item.to === '/review'} orientation="bottom" />
          ))}
        </div>
      </nav>
    </div>
  );
}
