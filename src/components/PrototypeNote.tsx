/**
 * Always-visible scope note for Form Review. Rendered on every Form Review
 * surface so the limits of the prototype travel with the feature.
 */
export function PrototypeNote({ className = '' }: { className?: string }) {
  return (
    <p
      className={`mono rounded-ctl border border-hair bg-surface px-3 py-2.5 text-[11px] leading-relaxed text-muted ${className}`}
    >
      <span className="text-ink">Research prototype.</span> Not medical advice. Measures 2D pose
      only, cannot judge grip, fingers, palms or foot placement.
    </p>
  );
}
