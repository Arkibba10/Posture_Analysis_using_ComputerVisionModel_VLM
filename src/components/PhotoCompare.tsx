import { useState } from 'react';
import { Columns2, Square } from 'lucide-react';
import { ModelImage } from './ModelImage';
import { Caption, Sticker } from './Bits';
import type { ProgressPhoto } from '../lib/types';

/**
 * Progress photo comparison. Side by side or single, always labelled as mock
 * photo slots so nothing is presented as a real capture.
 */
export function PhotoCompare({ photos }: { photos: ProgressPhoto[] }) {
  const [compare, setCompare] = useState(true);
  const [active, setActive] = useState(0);

  if (photos.length === 0) {
    return <Caption>NO PHOTOS STORED YET.</Caption>;
  }

  const shown = compare ? photos : [photos[Math.min(active, photos.length - 1)]];

  return (
    <div className="flex flex-col gap-3">
      <div className="flex flex-wrap items-center gap-1.5">
        <button
          type="button"
          aria-pressed={compare}
          onClick={() => setCompare(true)}
          className={`label inline-flex min-h-11 items-center gap-1.5 rounded-ctl border px-3 transition-colors ${
            compare ? 'border-accentink bg-accent text-onaccent' : 'border-hair bg-raised text-muted hover:border-muted'
          }`}
        >
          <Columns2 size={14} strokeWidth={1.75} aria-hidden="true" />
          SIDE BY SIDE
        </button>
        <button
          type="button"
          aria-pressed={!compare}
          onClick={() => setCompare(false)}
          className={`label inline-flex min-h-11 items-center gap-1.5 rounded-ctl border px-3 transition-colors ${
            !compare ? 'border-accentink bg-accent text-onaccent' : 'border-hair bg-raised text-muted hover:border-muted'
          }`}
        >
          <Square size={14} strokeWidth={1.75} aria-hidden="true" />
          SINGLE
        </button>
        {!compare
          ? photos.map((photo, i) => (
              <button
                key={photo.id}
                type="button"
                aria-pressed={active === i}
                onClick={() => setActive(i)}
                className={`label min-h-11 rounded-ctl border px-3 transition-colors ${
                  active === i ? 'border-accentink bg-raised text-ink' : 'border-hair bg-raised text-muted hover:border-muted'
                }`}
              >
                {photo.slot}
              </button>
            ))
          : null}
      </div>

      <div className={`grid gap-2 ${compare ? 'sm:grid-cols-2' : ''}`}>
        {shown.map((photo) => (
          <figure key={photo.id} className="overflow-hidden rounded-ctl border border-hair bg-raised">
            <div className="relative aspect-[2/3] w-full">
              <ModelImage
                src={photo.src}
                slotLabel={photo.slot}
                alt={photo.alt}
                className="absolute inset-0 h-full w-full p-3"
              />
              <Sticker className="absolute left-2 top-2" tone="muted">
                {photo.date}
              </Sticker>
            </div>
            <figcaption className="border-t border-hair px-3 py-2">
              <p className="label text-muted">{photo.slot} · {photo.date}</p>
              <p className="mt-1 text-[12px] leading-snug text-muted">{photo.note}</p>
            </figcaption>
          </figure>
        ))}
      </div>

      <Caption>MOCK PHOTO SLOTS · FACE MASKING APPLIES BEFORE ANY PHOTO IS STORED.</Caption>
    </div>
  );
}
