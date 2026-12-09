import { RegCross } from './Bits';

/**
 * Status ticker. Home only, per the art direction. Copy is factual: no scores,
 * no invented claims.
 */
export function Marquee({ items }: { items: string[] }) {
  const track = (
    <div className="marquee-track">
      {[0, 1].map((copy) => (
        <ul key={copy} className="flex shrink-0 items-center" aria-hidden={copy === 1}>
          {items.map((item) => (
            <li key={item} className="label flex items-center gap-4 whitespace-nowrap px-4 text-ink">
              <span>{item}</span>
              <RegCross className="text-accentink" />
            </li>
          ))}
        </ul>
      ))}
    </div>
  );

  return (
    <div className="marquee-mask overflow-hidden border-y border-hair bg-surface py-2.5">
      <p className="sr-only">Product status: {items.join('. ')}</p>
      <div aria-hidden="true">{track}</div>
    </div>
  );
}
