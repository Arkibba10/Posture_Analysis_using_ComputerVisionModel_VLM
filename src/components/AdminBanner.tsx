import { Link } from 'react-router-dom';
import { ShieldCheck } from 'lucide-react';

/**
 * Admin banner. Inverted against the page surface so the admin area is never
 * mistaken for a member-facing screen, and reachable only from Profile.
 */
export function AdminBanner({ title, note }: { title: string; note: string }) {
  return (
    <div className="rounded-tile border border-hair bg-ink px-4 py-3.5 text-bg sm:px-5">
      <div className="flex flex-wrap items-center gap-2">
        <span className="label flex items-center gap-1.5 rounded-full bg-accent px-2.5 py-1 text-onaccent">
          <ShieldCheck size={12} strokeWidth={2} aria-hidden="true" />
          ADMIN AREA
        </span>
        <span className="label">{title}</span>
        <Link
          to="/profile"
          className="label ml-auto rounded-full border border-bg/40 px-2.5 py-1 transition-opacity hover:opacity-70"
        >
          EXIT ADMIN
        </Link>
      </div>
      <p className="mono mt-2 text-[11px] leading-relaxed opacity-75">{note}</p>
    </div>
  );
}
