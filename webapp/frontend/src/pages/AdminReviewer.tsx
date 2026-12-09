import { useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowLeft, ArrowRight, Check, Download, Save, X } from 'lucide-react';
import { Caption, ErrorState, SkeletonLoader, Sticker } from '../components/Bits';
import { formatDuration } from '../lib/format';
import {
  downloadReviewCsv,
  getAdminToken,
  getReviewOverview,
  listReviewItems,
  setAdminToken,
  submitReviewAnswer,
  type ApiReviewItem,
  type ApiReviewOverview,
} from '../lib/api';

const RATER_KEY = 'forma.reviewer.rater';

function readRater(): string {
  try {
    return localStorage.getItem(RATER_KEY) ?? '';
  } catch {
    return '';
  }
}

type Verdict = 'correct' | 'incorrect';

export default function AdminReviewer() {
  const [overview, setOverview] = useState<ApiReviewOverview | null>(null);
  const [items, setItems] = useState<ApiReviewItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [rater, setRater] = useState<string>(() => readRater());
  const [verdict, setVerdict] = useState<Verdict | null>(null);
  const [comment, setComment] = useState('');
  const [saving, setSaving] = useState(false);
  const [saveError, setSaveError] = useState<string | null>(null);
  const [savedMsg, setSavedMsg] = useState<string | null>(null);
  const [completed, setCompleted] = useState<Set<string>>(new Set());

  const [token, setToken] = useState<string>(() => getAdminToken());
  const [exporting, setExporting] = useState(false);
  const [exportError, setExportError] = useState<string | null>(null);

  const pull = () => Promise.all([getReviewOverview(), listReviewItems()]);

  useEffect(() => {
    let cancelled = false;
    pull()
      .then(([o, list]) => {
        if (cancelled) return;
        setOverview(o);
        setItems(list);
        setSelectedId((current) => current ?? list[0]?.id ?? null);
        setError(null);
        setLoading(false);
      })
      .catch((err) => {
        if (cancelled) return;
        setError(err instanceof Error ? err.message : 'The blind queue could not be read.');
        setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const load = () => {
    setLoading(true);
    setError(null);
    void pull()
      .then(([o, list]) => {
        setOverview(o);
        setItems(list);
        setSelectedId((current) => current ?? list[0]?.id ?? null);
        setLoading(false);
      })
      .catch((err) => {
        setError(err instanceof Error ? err.message : 'The blind queue could not be read.');
        setLoading(false);
      });
  };

  useEffect(() => {
    try {
      localStorage.setItem(RATER_KEY, rater);
    } catch {
      /* ignore */
    }
  }, [rater]);

  const index = useMemo(
    () => items.findIndex((item) => item.id === selectedId),
    [items, selectedId],
  );
  const item = index >= 0 ? items[index] : undefined;

  const select = (id: string) => {
    setSelectedId(id);
    setVerdict(null);
    setComment('');
    setSaveError(null);
    setSavedMsg(null);
  };

  const go = (delta: number) => {
    if (index < 0) return;
    const next = items[index + delta];
    if (next) select(next.id);
  };

  const save = async () => {
    if (!item || !verdict) return;
    const name = rater.trim();
    if (!name) {
      setSaveError('Enter a rater name before saving.');
      return;
    }
    setSaving(true);
    setSaveError(null);
    setSavedMsg(null);
    try {
      await submitReviewAnswer({ itemId: item.id, rater: name, verdict, comment: comment.trim() });
      setCompleted((current) => new Set(current).add(item.id));
      setSavedMsg(`Saved ${item.id} as ${verdict}.`);
      const fresh = await getReviewOverview();
      setOverview(fresh);
    } catch (err) {
      setSaveError(err instanceof Error ? err.message : 'The answer could not be saved.');
    } finally {
      setSaving(false);
    }
  };

  const exportCsv = async () => {
    setExporting(true);
    setExportError(null);
    try {
      setAdminToken(token);
      await downloadReviewCsv();
    } catch (err) {
      setExportError(err instanceof Error ? err.message : 'The CSV could not be exported.');
    } finally {
      setExporting(false);
    }
  };

  const total = overview?.available ?? 0;
  const done = Math.max(overview?.completed ?? 0, completed.size);
  const percent = total > 0 ? Math.round((done / total) * 100) : 0;

  return (
    <div className="flex flex-col gap-4">
      <div className="flex flex-wrap items-center gap-3">
        <Link
          to="/admin"
          className="inline-flex min-h-11 items-center gap-2 rounded-ctl border border-hair px-3 text-[14px] font-semibold text-ink transition-colors hover:border-accentink"
        >
          <ArrowLeft size={16} strokeWidth={1.75} aria-hidden="true" />
          Evaluation overview
        </Link>
        <Sticker tone="accent">BLIND REVIEWER</Sticker>
        <Sticker tone="muted">BINARY VERDICT</Sticker>
      </div>

      <header>
        <h1 className="display text-[clamp(2rem,8vw,3.6rem)]">
          Blind <span className="outline-type">reviewer</span>
        </h1>
        <p className="mt-3 max-w-[64ch] text-[14px] leading-relaxed text-muted">
          Watch the clip, read the feedback text, then mark the feedback as correct or incorrect for
          that repetition. No group label, score or rating key is shown. Items that fail the package
          integrity check are withheld from the queue.
        </p>
      </header>

      {loading ? (
        <SkeletonLoader label="READING THE BLIND QUEUE" />
      ) : error ? (
        <ErrorState message={error} onRetry={load} />
      ) : items.length === 0 ? (
        <section className="rounded-tile border border-hair bg-surface p-5">
          <p className="text-[14px] text-muted">No blind items are available on this host.</p>
        </section>
      ) : (
        <>
          {/* Progress + export ------------------------------------------- */}
          <section className="rounded-tile border border-hair bg-surface p-4">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="flex flex-wrap items-center gap-3">
                <span className="mono text-sm tnum">
                  {done} / {total}
                  <span className="label ml-2 text-muted">ITEMS SAVED</span>
                </span>
                <span className="label rounded-full border border-hair px-2 py-1 text-muted">
                  {overview?.excluded.length ?? 0} WITHHELD FOR INTEGRITY
                </span>
              </div>
              <button
                type="button"
                onClick={() => void exportCsv()}
                disabled={exporting}
                className="inline-flex min-h-10 items-center gap-2 rounded-ctl border border-hair px-3 text-[13px] font-semibold text-ink transition-colors hover:border-accentink disabled:opacity-40"
              >
                <Download size={15} strokeWidth={1.8} aria-hidden="true" />
                {exporting ? 'Exporting…' : 'Export answers CSV'}
              </button>
            </div>
            <div
              className="mt-3 h-1.5 overflow-hidden rounded-full border border-hair bg-raised"
              role="progressbar"
              aria-valuemin={0}
              aria-valuemax={100}
              aria-valuenow={percent}
              aria-label="Reviewer progress"
            >
              <span className="block h-full bg-accent" style={{ width: `${Math.max(2, percent)}%` }} />
            </div>
            {exportError ? (
              <p role="alert" className="mt-2 text-[12px] leading-snug text-ink">
                {exportError}
              </p>
            ) : null}
          </section>

          <div className="grid grid-cols-1 gap-3 lg:grid-cols-12">
            {/* Queue ------------------------------------------------------ */}
            <aside className="rounded-tile border border-hair bg-surface p-3 lg:col-span-3">
              <p className="label px-1 pb-2 text-muted">QUEUE</p>
              <ul className="flex max-h-[520px] flex-col gap-1 overflow-auto pr-1">
                {items.map((entry) => {
                  const active = entry.id === selectedId;
                  const isDone = completed.has(entry.id);
                  return (
                    <li key={entry.id}>
                      <button
                        type="button"
                        onClick={() => select(entry.id)}
                        aria-current={active ? 'true' : undefined}
                        className={`flex w-full items-center gap-2 rounded-ctl border px-2.5 py-2 text-left transition-colors ${
                          active ? 'border-accentink bg-raised' : 'border-hair bg-surface hover:border-muted'
                        }`}
                      >
                        <span className="mono text-[13px] tnum">{entry.id}</span>
                        <span className="min-w-0 flex-1 truncate text-[12px] text-muted">{entry.title}</span>
                        {isDone ? (
                          <Check size={14} strokeWidth={2.5} className="shrink-0 text-accentink" aria-hidden="true" />
                        ) : null}
                      </button>
                    </li>
                  );
                })}
              </ul>
            </aside>

            {/* Item ------------------------------------------------------- */}
            <section className="flex flex-col gap-3 lg:col-span-9">
              {item ? (
                <>
                  <div className="overflow-hidden rounded-tile border border-hair bg-bg">
                    <div className="relative aspect-video w-full bg-black">
                      <video
                        key={item.id}
                        src={item.clipUrl}
                        controls
                        playsInline
                        preload="metadata"
                        className="absolute inset-0 h-full w-full object-contain"
                      />
                    </div>
                    <div className="flex flex-wrap items-center gap-2 border-t border-hair px-3 py-2.5">
                      <span className="label rounded-full bg-accent px-2 py-1 text-onaccent">
                        {item.id}
                      </span>
                      <span className="label text-muted">{item.title.toUpperCase()}</span>
                      {item.durationMs ? (
                        <span className="label ml-auto text-muted tnum">
                          CLIP {formatDuration(item.durationMs)}
                        </span>
                      ) : null}
                    </div>
                  </div>

                  <div className="rounded-tile border border-hair bg-surface p-4">
                    <p className="label text-muted">FEEDBACK GIVEN FOR THIS REP</p>
                    <p className="mt-2 text-[15px] leading-relaxed">{item.feedbackText || 'No feedback text was attached to this item.'}</p>
                  </div>

                  <div className="rounded-tile border border-hair bg-surface p-4">
                    <label className="label block text-muted" htmlFor="rater-name">
                      RATER NAME
                    </label>
                    <input
                      id="rater-name"
                      type="text"
                      value={rater}
                      onChange={(e) => setRater(e.target.value)}
                      placeholder="Your name"
                      maxLength={80}
                      className="mt-1.5 w-full rounded-ctl border border-hair bg-raised px-3 py-2.5 text-[14px] text-ink focus:border-accentink focus:outline-none"
                    />

                    <p className="label mt-4 text-muted">YOUR VERDICT</p>
                    <div className="mt-1.5 grid grid-cols-2 gap-2">
                      <button
                        type="button"
                        onClick={() => setVerdict('correct')}
                        aria-pressed={verdict === 'correct'}
                        className={`flex min-h-12 items-center justify-center gap-2 rounded-ctl border px-4 text-[14px] font-bold transition-colors ${
                          verdict === 'correct'
                            ? 'border-accentink bg-accent text-onaccent'
                            : 'border-hair bg-raised text-ink hover:border-accentink'
                        }`}
                      >
                        <Check size={17} strokeWidth={2.5} aria-hidden="true" />
                        Correct
                      </button>
                      <button
                        type="button"
                        onClick={() => setVerdict('incorrect')}
                        aria-pressed={verdict === 'incorrect'}
                        className={`flex min-h-12 items-center justify-center gap-2 rounded-ctl border px-4 text-[14px] font-bold transition-colors ${
                          verdict === 'incorrect'
                            ? 'border-accentink bg-accent text-onaccent'
                            : 'border-hair bg-raised text-ink hover:border-accentink'
                        }`}
                      >
                        <X size={17} strokeWidth={2.5} aria-hidden="true" />
                        Incorrect
                      </button>
                    </div>

                    <label className="label mt-4 block text-muted" htmlFor="comment">
                      COMMENT (OPTIONAL)
                    </label>
                    <textarea
                      id="comment"
                      value={comment}
                      onChange={(e) => setComment(e.target.value)}
                      rows={3}
                      maxLength={4000}
                      placeholder="What did the feedback get right or wrong?"
                      className="mt-1.5 w-full resize-y rounded-ctl border border-hair bg-raised px-3 py-2.5 text-[14px] text-ink focus:border-accentink focus:outline-none"
                    />

                    <div className="mt-4 flex flex-wrap items-center gap-2.5">
                      <button
                        type="button"
                        onClick={() => void save()}
                        disabled={!verdict || saving}
                        className="inline-flex min-h-11 items-center gap-2 rounded-ctl bg-accent px-5 text-[14px] font-bold text-onaccent transition-[opacity,transform] duration-200 hover:-translate-y-0.5 active:translate-y-0 disabled:cursor-not-allowed disabled:opacity-40 disabled:hover:translate-y-0"
                      >
                        <Save size={16} strokeWidth={2} aria-hidden="true" />
                        {saving ? 'Saving…' : 'Save verdict'}
                      </button>
                      <button
                        type="button"
                        onClick={() => go(-1)}
                        disabled={index <= 0}
                        className="inline-flex min-h-11 items-center gap-2 rounded-ctl border border-hair px-3 text-[13px] font-semibold text-ink transition-colors hover:border-accentink disabled:opacity-40"
                      >
                        <ArrowLeft size={15} strokeWidth={1.9} aria-hidden="true" />
                        Previous
                      </button>
                      <button
                        type="button"
                        onClick={() => go(1)}
                        disabled={index >= items.length - 1}
                        className="inline-flex min-h-11 items-center gap-2 rounded-ctl border border-hair px-3 text-[13px] font-semibold text-ink transition-colors hover:border-accentink disabled:opacity-40"
                      >
                        Next
                        <ArrowRight size={15} strokeWidth={1.9} aria-hidden="true" />
                      </button>
                    </div>

                    {saveError ? (
                      <p role="alert" className="mt-3 text-[13px] leading-snug text-ink">
                        {saveError}
                      </p>
                    ) : null}
                    {savedMsg ? (
                      <p role="status" className="mt-3 text-[13px] leading-snug text-accentink">
                        {savedMsg}
                      </p>
                    ) : null}
                  </div>
                </>
              ) : (
                <p className="text-[14px] text-muted">Select an item from the queue.</p>
              )}
            </section>
          </div>

          <Caption>
            {overview?.note ?? 'Blind items only. No group label, score or rating key is served.'}
          </Caption>

          {/* Optional admin token for the export endpoint ------------------ */}
          <details className="rounded-ctl border border-hair bg-surface p-3">
            <summary className="label cursor-pointer text-muted">ADMIN TOKEN (ONLY IF THE SERVICE REQUIRES ONE)</summary>
            <div className="mt-2 flex flex-wrap items-center gap-2">
              <input
                type="password"
                value={token}
                onChange={(e) => setToken(e.target.value)}
                placeholder="X-Admin-Token"
                className="min-w-[200px] flex-1 rounded-ctl border border-hair bg-raised px-3 py-2 text-[13px] text-ink focus:border-accentink focus:outline-none"
              />
              <button
                type="button"
                onClick={() => setAdminToken(token)}
                className="label min-h-10 rounded-ctl border border-hair px-3 text-ink transition-colors hover:border-accentink"
              >
                SAVE TOKEN
              </button>
            </div>
          </details>
        </>
      )}
    </div>
  );
}
