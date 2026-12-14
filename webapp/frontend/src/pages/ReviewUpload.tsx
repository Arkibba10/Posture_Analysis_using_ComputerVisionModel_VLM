import { useEffect, useMemo, useRef, useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { ArrowLeft, Check, FileVideo, Loader2, ShieldCheck, Upload, X } from 'lucide-react';
import { Caption, RegCross } from '../components/Bits';
import { ExercisePicker } from '../components/ExercisePicker';
import { SkeletonFigure } from '../components/SkeletonFigure';
import { POSES, type ExerciseId } from '../lib/poses';
import { EXERCISES, exerciseById } from '../lib/exercises';
import { formatBytes, formatDuration } from '../lib/format';
import { PRIVACY_LINE } from '../lib/copy';
import { createSession, getHealth, type ApiHealth } from '../lib/api';

const MAX_BYTES = 200 * 1024 * 1024;
const CHOSEN_KEY = 'forma.exercise';

function initialExercise(params: URLSearchParams | null): ExerciseId | null {
  const q = params?.get('exercise');
  if (q && EXERCISES.some((e) => e.id === q)) return q as ExerciseId;
  try {
    const raw = localStorage.getItem(CHOSEN_KEY);
    if (raw && EXERCISES.some((e) => e.id === raw)) return raw as ExerciseId;
  } catch {
    /* ignore */
  }
  return null;
}

interface LocalVideo {
  file: File;
  url: string;
  durationMs: number | null;
  /** True once the browser has finished trying to read metadata. */
  metaResolved: boolean;
}

export default function ReviewUpload() {
  const [params] = useSearchParams();
  const navigate = useNavigate();
  const inputRef = useRef<HTMLInputElement>(null);

  const [exercise, setExercise] = useState<ExerciseId | null>(() => initialExercise(params));
  const [video, setVideo] = useState<LocalVideo | null>(null);
  const [faceMask, setFaceMask] = useState(true);
  const [consent, setConsent] = useState(false);
  const [fileError, setFileError] = useState<string | null>(null);
  const [dragging, setDragging] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [uploadError, setUploadError] = useState<string | null>(null);
  const [health, setHealth] = useState<ApiHealth | null>(null);

  useEffect(() => {
    getHealth()
      .then(setHealth)
      .catch(() => setHealth(null));
  }, []);

  useEffect(() => {
    return () => {
      if (video) URL.revokeObjectURL(video.url);
    };
  }, [video]);

  const selected = useMemo(() => exerciseById(exercise), [exercise]);

  const acceptFile = (file: File) => {
    setFileError(null);
    setUploadError(null);
    if (!file.type.startsWith('video/')) {
      setFileError(`"${file.name}" is not a video file. Pick an MP4, MOV or WebM clip.`);
      return;
    }
    if (file.size > MAX_BYTES) {
      setFileError(`"${file.name}" is ${formatBytes(file.size)}. The limit is 200 MB.`);
      return;
    }
    if (video) URL.revokeObjectURL(video.url);
    const url = URL.createObjectURL(file);
    const probe = document.createElement('video');
    probe.preload = 'metadata';
    const settle = (durationMs: number | null) => {
      setVideo((current) =>
        current && current.file === file
          ? { ...current, durationMs, metaResolved: true }
          : { file, url, durationMs, metaResolved: true },
      );
    };
    probe.onloadedmetadata = () => {
      settle(Number.isFinite(probe.duration) && probe.duration > 0 ? probe.duration * 1000 : null);
    };
    probe.onerror = () => settle(null);
    probe.src = url;
    setVideo({ file, url, durationMs: null, metaResolved: false });
  };

  const clearVideo = () => {
    if (video) URL.revokeObjectURL(video.url);
    setVideo(null);
    setFileError(null);
    setUploadError(null);
    if (inputRef.current) inputRef.current.value = '';
  };

  const canStart = Boolean(exercise && video && consent && !uploading);

  const start = async () => {
    if (!exercise || !video || !consent || uploading) return;
    setUploading(true);
    setUploadError(null);
    try {
      const job = await createSession({
        file: video.file,
        exercise,
        faceMask,
        consent,
      });
      navigate(`/review/session/${encodeURIComponent(job.id)}`);
    } catch (err) {
      setUploadError(err instanceof Error ? err.message : 'The clip could not be uploaded.');
      setUploading(false);
    }
  };

  return (
    <div className="flex flex-col gap-5">
      <div className="flex flex-col gap-2">
        <div className="flex flex-wrap items-center gap-2">
          <Link
            to="/review"
            className="inline-flex min-h-10 items-center gap-2 rounded-ctl border border-hair px-3 text-[14px] font-semibold text-ink transition-colors hover:border-accentink"
          >
            <ArrowLeft size={16} strokeWidth={1.75} aria-hidden="true" />
            Form review
          </Link>
          {health ? (
            <span
              className={`label rounded-full px-2.5 py-1 ${
                health.mode === 'real'
                  ? 'bg-accent text-onaccent'
                  : 'border border-warn/50 text-warn'
              }`}
            >
              {health.mode === 'real' ? 'REAL MODE' : 'REPLAY MODE'}
            </span>
          ) : null}
        </div>

        <h1 className="display mt-1 text-[clamp(2rem,7vw,3.2rem)]">Upload a video</h1>
        <p className="max-w-[60ch] text-[14px] leading-relaxed text-muted sm:text-[15px]">
          Pick one of the supported movements and a clip. The service estimates pose, compares each
          rep with the validated reference, and returns the verdicts with feedback.
        </p>
        <p className="label text-muted">2D POSE ONLY · NOT MEDICAL ADVICE</p>
      </div>

      {health?.mode === 'replay' ? (
        <section className="rounded-tile border border-accentink/60 bg-raised p-4">
          <p className="label text-accentink">REPLAY MODE IS ACTIVE</p>
          <p className="mt-1 max-w-[72ch] text-[13px] leading-snug text-muted">
            This build does not analyse your clip. The service returns a recorded pipeline session so
            the upload flow can be reviewed, and the uploaded file is discarded. Switch the service to
            real mode with a GPU worker to analyse a clip for real.
          </p>
        </section>
      ) : null}

      <div className="flex flex-col gap-3">
        {/* 01 — movement */}
        <section className="relative rounded-tile border border-hair bg-surface p-5 sm:p-6">
          <div className="flex items-start gap-4">
            <span className="display text-[42px] leading-none text-accentink tnum">01</span>
            <div className="min-w-0">
              <h2 className="display-mid text-xl">Choose the movement</h2>
              <p className="label mt-1 text-muted">ONE OF NINE · NOTHING ELSE IS SUPPORTED</p>
            </div>
          </div>
          <div className="mt-4">
            <ExercisePicker
              value={exercise}
              onChange={(id) => {
                setExercise(id);
                try {
                  localStorage.setItem(CHOSEN_KEY, id);
                } catch {
                  /* ignore */
                }
              }}
            />
          </div>
          {selected ? (
            <>
              <p className="label mt-3 text-muted">
                SELECTED · {selected.name.toUpperCase()} · {selected.view === 'side' ? 'SIDE' : 'FRONT'} VIEW
              </p>
              {selected.experimental ? (
                <p className="mt-2 rounded-ctl border border-warn/40 px-3 py-2 text-[12px] leading-snug text-warn">
                  <span className="label">EXPERIMENTAL · </span>
                  {selected.caveat}
                </p>
              ) : null}
            </>
          ) : (
            <p className="label mt-3 text-muted">NOTHING SELECTED YET</p>
          )}
        </section>

        {/* 02 — clip */}
        <section className="relative rounded-tile border border-hair bg-surface p-5 sm:p-6">
          <div className="flex items-start gap-4">
            <span className="display text-[42px] leading-none text-accentink tnum">02</span>
            <div className="min-w-0">
              <h2 className="display-mid text-xl">Pick the clip</h2>
              <p className="label mt-1 text-muted">MP4 · MOV · WEBM · UP TO 200 MB</p>
            </div>
          </div>

          <div
            onDragOver={(e) => {
              e.preventDefault();
              setDragging(true);
            }}
            onDragLeave={() => setDragging(false)}
            onDrop={(e) => {
              e.preventDefault();
              setDragging(false);
              const file = e.dataTransfer.files?.[0];
              if (file) acceptFile(file);
            }}
            className={`mt-4 rounded-ctl border-2 border-dashed p-5 transition-colors ${
              dragging ? 'border-accentink bg-raised' : 'border-hair bg-raised'
            }`}
          >
            {video ? (
              <div className="flex flex-col gap-4 sm:flex-row">
                {video.durationMs !== null && video.metaResolved ? (
                  <video
                    src={video.url}
                    controls
                    playsInline
                    preload="metadata"
                    className="h-[180px] w-full rounded-ctl border border-hair bg-bg object-contain sm:w-[280px]"
                  />
                ) : (
                  <div className="flex h-[180px] w-full flex-col items-center justify-center gap-2 rounded-ctl border border-hair bg-bg p-4 sm:w-[280px]">
                    <SkeletonFigure
                      pose={POSES.lat_pulldown}
                      detail="major"
                      className="h-16 w-16 text-accentink"
                      strokeWidth={2}
                      pointRadius={2.8}
                    />
                    <span className="label text-center text-muted">
                      {video.metaResolved ? 'NO PREVIEW FOR THIS FILE' : 'READING CLIP…'}
                    </span>
                  </div>
                )}
                <div className="min-w-0 flex-1">
                  <p className="flex items-center gap-2 text-[15px] font-semibold">
                    <FileVideo size={18} strokeWidth={1.75} aria-hidden="true" />
                    <span className="truncate">{video.file.name}</span>
                  </p>
                  <dl className="mt-3 flex flex-wrap gap-x-6 gap-y-2">
                    <div>
                      <dt className="label text-muted">SIZE</dt>
                      <dd className="mono text-sm tnum">{formatBytes(video.file.size)}</dd>
                    </div>
                    <div>
                      <dt className="label text-muted">DURATION</dt>
                      <dd className="mono text-sm tnum">
                        {video.metaResolved
                          ? video.durationMs
                            ? formatDuration(video.durationMs)
                            : 'not read'
                          : 'reading…'}
                      </dd>
                    </div>
                    <div>
                      <dt className="label text-muted">TYPE</dt>
                      <dd className="mono text-sm">{video.file.type || 'unknown'}</dd>
                    </div>
                  </dl>
                  <p className="label mt-3 text-muted">NOTHING IS UPLOADED UNTIL YOU PRESS ANALYSE.</p>
                  <button
                    type="button"
                    onClick={clearVideo}
                    disabled={uploading}
                    className="mt-3 inline-flex min-h-11 items-center gap-2 rounded-ctl border border-hair px-3 text-[13px] font-semibold text-ink transition-colors hover:border-accentink disabled:opacity-40"
                  >
                    <X size={15} strokeWidth={1.75} aria-hidden="true" />
                    Remove clip
                  </button>
                </div>
              </div>
            ) : (
              <div className="flex flex-col items-start gap-3 sm:flex-row sm:items-center">
                <SkeletonFigure
                  pose={POSES.lat_pulldown}
                  className="h-14 w-14 shrink-0 text-accentink pulse-soft"
                  strokeWidth={1.8}
                  pointRadius={2.4}
                />
                <div className="min-w-0">
                  <p className="text-[15px] font-semibold">Drag a clip here, or choose a file</p>
                  <p className="label mt-1 text-muted">ONE CLIP PER REVIEW · SIDE OR FRONT VIEW PER THE DIAGRAM</p>
                </div>
                <button
                  type="button"
                  onClick={() => inputRef.current?.click()}
                  className="ml-auto inline-flex min-h-12 items-center gap-2 rounded-ctl bg-accent px-5 text-[15px] font-bold text-onaccent"
                >
                  <Upload size={18} strokeWidth={1.75} aria-hidden="true" />
                  Choose video
                </button>
              </div>
            )}

            <input
              ref={inputRef}
              type="file"
              accept="video/*"
              className="sr-only"
              aria-label="Choose a video file"
              onChange={(e) => {
                const file = e.target.files?.[0];
                if (file) acceptFile(file);
              }}
            />
          </div>

          {fileError ? (
            <p role="alert" className="label mt-3 rounded-ctl border border-hair bg-raised px-3 py-2 text-ink">
              {fileError}
            </p>
          ) : null}
        </section>

        {/* 03 — privacy + consent */}
        <section className="relative rounded-tile border border-hair bg-surface p-5 sm:p-6">
          <div className="flex items-start gap-4">
            <span className="display text-[42px] leading-none text-accentink tnum">03</span>
            <div className="min-w-0">
              <h2 className="display-mid text-xl">Privacy and consent</h2>
              <p className="label mt-1 text-muted">FACE MASK · ON BY DEFAULT</p>
            </div>
          </div>

          <div className="mt-4 flex flex-col gap-3 rounded-ctl border border-hair bg-raised p-4 sm:flex-row sm:items-center">
            <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-ctl border border-hair text-accentink">
              <ShieldCheck size={20} strokeWidth={1.75} aria-hidden="true" />
            </span>
            <div className="min-w-0 flex-1">
              <p id="mask-label" className="text-[15px] font-semibold">
                Mask the face in model frames and the preview
              </p>
              <p className="mt-1 mono text-[12px] leading-snug text-ink">{PRIVACY_LINE}</p>
              <p className="mt-1 text-[13px] leading-snug text-muted">
                When masking is on, the pipeline pixelates the face in the frames sent to the vision
                model and in the processed preview shown with the skeleton. The uploaded clip itself
                is kept unchanged for processing.
              </p>
            </div>
            <button
              type="button"
              role="switch"
              aria-checked={faceMask}
              aria-labelledby="mask-label"
              onClick={() => setFaceMask((v) => !v)}
              className={`flex h-11 min-w-[92px] items-center gap-2 rounded-ctl border px-3 transition-[background-color,border-color,transform] duration-200 active:scale-[0.97] ${
                faceMask ? 'border-accentink bg-accent text-onaccent' : 'border-hair bg-surface text-ink'
              }`}
            >
              <span
                aria-hidden="true"
                className={`flex h-5 w-5 items-center justify-center rounded-full border transition-transform duration-200 ${
                  faceMask ? 'scale-100 border-onaccent bg-onaccent text-accent' : 'scale-90 border-muted'
                }`}
              >
                {faceMask ? <Check size={13} strokeWidth={3} /> : null}
              </span>
              <span className="label">{faceMask ? 'ON' : 'OFF'}</span>
            </button>
          </div>

          <label className="mt-3 flex cursor-pointer items-start gap-3 rounded-ctl border border-hair bg-raised p-4">
            <input
              type="checkbox"
              checked={consent}
              onChange={(e) => setConsent(e.target.checked)}
              className="mt-0.5 h-5 w-5 shrink-0 accent-accent"
            />
            <span className="min-w-0">
              <span className="block text-[14px] font-semibold">I can upload this clip and consent to it being processed.</span>
              <span className="mt-0.5 block text-[13px] leading-snug text-muted">
                Only upload footage of yourself, or of someone who has agreed. Do not upload clips of
                other people without their permission.
              </span>
            </span>
          </label>
        </section>

        {/* Start */}
        <section className="flex flex-col gap-3 rounded-tile border border-hair bg-surface p-5 sm:flex-row sm:items-center sm:justify-between sm:p-6">
          <div className="min-w-0">
            <p className="display-mid text-lg">
              {uploading ? 'Uploading the clip…' : canStart ? 'Ready to analyse' : 'Two choices away'}
            </p>
            <p className="label mt-1 text-muted">
              {uploading
                ? 'THE SERVICE IS READING THE UPLOAD'
                : canStart
                  ? `${selected?.name.toUpperCase()} · ${video?.file.name}`
                  : !exercise
                    ? 'PICK A MOVEMENT TO CONTINUE'
                    : !video
                      ? 'PICK A CLIP TO CONTINUE'
                      : 'TICK THE CONSENT BOX TO CONTINUE'}
            </p>
          </div>
          <div className="flex items-center gap-2.5">
            <RegCross className="hidden text-accentink sm:block" />
            <button
              type="button"
              onClick={() => void start()}
              disabled={!canStart}
              aria-disabled={!canStart}
              className="inline-flex min-h-12 items-center gap-2 rounded-ctl bg-accent px-6 text-[15px] font-bold text-onaccent transition-[opacity,transform] duration-200 hover:-translate-y-0.5 active:translate-y-0 active:scale-[0.98] disabled:cursor-not-allowed disabled:opacity-40 disabled:hover:translate-y-0"
            >
              {uploading ? (
                <>
                  <Loader2 size={18} strokeWidth={2} className="animate-spin" aria-hidden="true" />
                  Uploading
                </>
              ) : (
                <>
                  Analyse clip
                  <ArrowLeft size={18} strokeWidth={2} className="rotate-180" aria-hidden="true" />
                </>
              )}
            </button>
          </div>
        </section>

        {uploadError ? (
          <p role="alert" className="rounded-ctl border border-hair bg-raised px-4 py-3 text-[13px] leading-snug text-ink">
            {uploadError}
          </p>
        ) : null}

        <Caption>
          THE CLIP IS SENT TO THE REVIEW SERVICE, NOT ANALYSED IN THE BROWSER. HEAVY PROCESSING STAYS
          SERVER-SIDE.
        </Caption>
      </div>
    </div>
  );
}
