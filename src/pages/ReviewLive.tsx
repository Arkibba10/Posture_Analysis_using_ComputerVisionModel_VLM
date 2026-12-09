import { useCallback, useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowLeft, Camera, Square, Upload } from 'lucide-react';
import { Caption, CropMarks, RegCross, Sticker } from '../components/Bits';
import { PrototypeNote } from '../components/PrototypeNote';
import { ExercisePicker } from '../components/ExercisePicker';
import { DistanceHint, FramingGuide, LevelIndicator } from '../components/CameraAids';
import { Countdown } from '../components/Countdown';
import { EDGES, POSES, type ExerciseId } from '../lib/poses';
import { exerciseById, isSupported } from '../lib/exercises';
import {
  LivePoseClient,
  LivePoseError,
  type LiveFrame,
  type LiveReady,
  type LiveRep,
} from '../lib/livePose';

type Stage = 'setup' | 'countdown' | 'live';
type LivePhase = 'idle' | 'connecting' | 'live' | 'error';

interface LiveStats {
  reps: number;
  flagged: number;
  angle: number | null;
  fps: number;
  poseMs: number;
  detected: boolean;
}

interface LiveFailure {
  code: string;
  message: string;
}

const EMPTY_STATS: LiveStats = {
  reps: 0,
  flagged: 0,
  angle: null,
  fps: 0,
  poseMs: 0,
  detected: false,
};

const CHOSEN_KEY = 'forma.exercise';

function readExercise(): ExerciseId {
  try {
    const raw = localStorage.getItem(CHOSEN_KEY);
    if (raw && isSupported(raw)) return raw;
  } catch {
    /* storage unavailable — fall back to the default */
  }
  return 'lat_pulldown';
}

function verdictTone(verdict: LiveRep['verdict']): string {
  if (verdict === 'good') return 'border-accentink bg-raised text-ink';
  if (verdict === 'flagged') return 'border-ink bg-raised text-ink';
  return 'border-hair bg-raised text-muted';
}

function verdictLabel(verdict: LiveRep['verdict']): string {
  if (verdict === 'good') return 'MATCHED REFERENCE';
  if (verdict === 'flagged') return 'FLAGGED FOR REVIEW';
  if (verdict === 'unscored') return 'NOT SCORED';
  return 'COUNTED';
}

/**
 * Live camera: real frames are sent over a WebSocket to the pose service, which
 * returns YOLO keypoints and repetition updates. The browser draws only what the
 * service returns. If the service is unavailable the page says so and draws no
 * mock skeleton.
 *
 * Form verdicts use the validated one-class detector when it is installed. A
 * movement without a detector still gets a skeleton and a rep count, never an
 * invented verdict.
 */
export default function ReviewLive() {
  const [exercise, setExercise] = useState<ExerciseId>(() => readExercise());
  const [stage, setStage] = useState<Stage>('setup');
  const [stream, setStream] = useState<MediaStream | null>(null);
  const [cameraError, setCameraError] = useState<string | null>(null);

  const [phase, setPhase] = useState<LivePhase>('idle');
  const [ready, setReady] = useState<LiveReady | null>(null);
  const [failure, setFailure] = useState<LiveFailure | null>(null);
  const [stats, setStats] = useState<LiveStats>(EMPTY_STATS);
  const [lastRep, setLastRep] = useState<LiveRep | null>(null);
  const [recent, setRecent] = useState<LiveRep[]>([]);

  const videoRef = useRef<HTMLVideoElement | null>(null);
  const overlayRef = useRef<HTMLCanvasElement | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const clientRef = useRef<LivePoseClient | null>(null);
  const activeRef = useRef(false);

  const selected = exerciseById(exercise);

  const drawOverlay = useCallback((frame: LiveFrame | null) => {
    const canvas = overlayRef.current;
    const video = videoRef.current;
    if (!canvas) return;

    const width = canvas.clientWidth;
    const height = canvas.clientHeight;
    if (!width || !height) return;

    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const pixelWidth = Math.round(width * dpr);
    const pixelHeight = Math.round(height * dpr);
    if (canvas.width !== pixelWidth || canvas.height !== pixelHeight) {
      canvas.width = pixelWidth;
      canvas.height = pixelHeight;
    }

    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, width, height);

    if (!frame || !video || !video.videoWidth || !video.videoHeight) return;
    const points = frame.keypoints;
    if (!points.length) return;

    // Match CSS object-fit: cover so the overlay lands on the picture, not the
    // letterbox. The video is cover-cropped in the preview.
    const scale = Math.max(width / video.videoWidth, height / video.videoHeight);
    const drawWidth = video.videoWidth * scale;
    const drawHeight = video.videoHeight * scale;
    const originX = (width - drawWidth) / 2;
    const originY = (height - drawHeight) / 2;

    const pointAt = (index: number) => {
      const point = points[index];
      return [originX + point[0] * drawWidth, originY + point[1] * drawHeight] as const;
    };
    const visible = (index: number) => Boolean(points[index]) && points[index][2] >= 0.3;

    ctx.lineCap = 'round';
    ctx.lineJoin = 'round';

    for (const pass of [
      { stroke: 'rgba(8, 10, 10, 0.55)', width: 5 },
      { stroke: 'rgba(250, 250, 245, 0.95)', width: 1.8 },
    ]) {
      ctx.strokeStyle = pass.stroke;
      ctx.lineWidth = pass.width;
      ctx.beginPath();
      for (const [a, b] of EDGES) {
        if (!visible(a) || !visible(b)) continue;
        const start = pointAt(a);
        const end = pointAt(b);
        ctx.moveTo(start[0], start[1]);
        ctx.lineTo(end[0], end[1]);
      }
      ctx.stroke();
    }

    for (let index = 0; index < points.length; index += 1) {
      if (!visible(index)) continue;
      const [x, y] = pointAt(index);
      ctx.beginPath();
      ctx.arc(x, y, 3.2, 0, Math.PI * 2);
      ctx.fillStyle = 'rgba(250, 250, 245, 0.95)';
      ctx.fill();
      ctx.lineWidth = 2;
      ctx.strokeStyle = 'rgba(8, 10, 10, 0.55)';
      ctx.stroke();
    }
  }, []);

  const applyFrame = useCallback(
    (frame: LiveFrame) => {
      drawOverlay(frame);
      setStats({
        reps: frame.reps,
        flagged: frame.flagged,
        angle: frame.angle,
        fps: frame.fps,
        poseMs: frame.poseMs,
        detected: frame.detected,
      });
      if (frame.newReps.length > 0) {
        setLastRep(frame.newReps[frame.newReps.length - 1]);
        setRecent((previous) => [...frame.newReps, ...previous].slice(0, 4));
      }
    },
    [drawOverlay],
  );

  const pump = useCallback(
    async (client: LivePoseClient, video: HTMLVideoElement, maxFps: number) => {
      const canvas = document.createElement('canvas');
      const context = canvas.getContext('2d');
      if (!context) return;

      const interval = 1000 / Math.max(2, Math.min(maxFps || 10, 15));
      let lastSent = 0;

      while (activeRef.current) {
        const now = performance.now();
        if (video.readyState >= 2 && video.videoWidth > 0 && now - lastSent >= interval) {
          const scale = Math.min(1, 640 / Math.max(video.videoWidth, video.videoHeight));
          const width = Math.max(2, Math.round(video.videoWidth * scale));
          const height = Math.max(2, Math.round(video.videoHeight * scale));
          if (canvas.width !== width || canvas.height !== height) {
            canvas.width = width;
            canvas.height = height;
          }
          context.drawImage(video, 0, 0, width, height);
          const blob = await new Promise<Blob | null>((resolve) =>
            canvas.toBlob(resolve, 'image/jpeg', 0.62),
          );
          if (!activeRef.current) break;
          if (blob) {
            lastSent = performance.now();
            try {
              const frame = await client.sendFrame(blob);
              if (!activeRef.current) break;
              applyFrame(frame);
            } catch (error) {
              if (!activeRef.current) break;
              activeRef.current = false;
              // Clear the last skeleton and readouts so a failed stream never
              // leaves stale numbers that look live.
              drawOverlay(null);
              setStats(EMPTY_STATS);
              setFailure({
                code: 'stream_failed',
                message:
                  error instanceof Error
                    ? error.message
                    : 'The pose service stopped responding.',
              });
              setPhase('error');
              break;
            }
          }
        }
        await new Promise((resolve) => window.setTimeout(resolve, 16));
      }
    },
    [applyFrame, drawOverlay],
  );

  const stopCapture = useCallback(() => {
    activeRef.current = false;
    clientRef.current?.close();
    clientRef.current = null;
    streamRef.current?.getTracks().forEach((track) => track.stop());
    streamRef.current = null;
    if (videoRef.current) videoRef.current.srcObject = null;
    drawOverlay(null);
    setStream(null);
    setStage('setup');
    setPhase('idle');
    setReady(null);
    setFailure(null);
    setStats(EMPTY_STATS);
    setLastRep(null);
    setRecent([]);
  }, [drawOverlay]);

  useEffect(() => () => {
    activeRef.current = false;
    clientRef.current?.close();
    streamRef.current?.getTracks().forEach((track) => track.stop());
  }, []);

  useEffect(() => {
    if (videoRef.current && stream) videoRef.current.srcObject = stream;
  }, [stream, stage]);

  useEffect(() => {
    try {
      localStorage.setItem(CHOSEN_KEY, exercise);
    } catch {
      /* ignore */
    }
  }, [exercise]);

  useEffect(() => {
    if (stage !== 'live' || !stream) return;
    const video = videoRef.current;
    if (!video) return;

    let cancelled = false;
    activeRef.current = true;
    const client = new LivePoseClient();
    clientRef.current = client;

    setPhase('connecting');
    setFailure(null);
    setReady(null);
    setStats(EMPTY_STATS);
    setLastRep(null);
    setRecent([]);

    void client
      .connect(exercise)
      .then((payload) => {
        if (cancelled) {
          client.close();
          return;
        }
        setReady(payload);
        setPhase('live');
        void pump(client, video, payload.maxFps);
      })
      .catch((error: unknown) => {
        if (cancelled) return;
        activeRef.current = false;
        drawOverlay(null);
        setPhase('error');
        setFailure({
          code: error instanceof LivePoseError ? error.code : 'connect_failed',
          message:
            error instanceof Error
              ? error.message
              : 'The live pose service could not be started.',
        });
      });

    return () => {
      cancelled = true;
      activeRef.current = false;
      client.close();
      if (clientRef.current === client) clientRef.current = null;
      drawOverlay(null);
    };
  }, [stage, stream, exercise, pump, drawOverlay]);

  const startCamera = async () => {
    setCameraError(null);
    if (typeof navigator === 'undefined' || !navigator.mediaDevices?.getUserMedia) {
      setCameraError('Camera access is not available in this browser session.');
      return;
    }
    try {
      const media = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: 'environment' },
        audio: false,
      });
      streamRef.current = media;
      setStream(media);
      setStage('countdown');
    } catch (error) {
      const denied = error instanceof DOMException && error.name === 'NotAllowedError';
      setCameraError(
        denied
          ? 'Camera permission was declined. Allow it in your browser settings and try again, or upload a video instead.'
          : 'The camera could not start. Close any app using it, then try again.',
      );
    }
  };

  const serving = phase === 'live' && ready !== null;
  const formScoring = Boolean(ready?.formScoring);
  const statusChip =
    phase === 'error'
      ? 'LIVE POSE UNAVAILABLE'
      : phase === 'connecting'
        ? 'STARTING POSE SERVICE'
        : serving
          ? `LIVE POSE · ${String(ready?.device || 'SERVICE').toUpperCase()}`
          : 'CAMERA LIVE';

  const preview = (
    <div className="overflow-hidden rounded-tile border border-hair bg-bg">
      <div className="relative aspect-[3/4] w-full">
        <video
          ref={videoRef}
          autoPlay
          playsInline
          muted
          className="absolute inset-0 h-full w-full object-cover"
        />
        <canvas
          ref={overlayRef}
          aria-hidden="true"
          className="pointer-events-none absolute inset-0 h-full w-full"
        />
        <CropMarks />
        {phase === 'connecting' ? (
          <div className="absolute inset-0 flex items-center justify-center bg-bg/55">
            <p className="label rounded-full border border-hair bg-surface px-3 py-2 text-ink">
              LOADING POSE MODEL…
            </p>
          </div>
        ) : null}
        {phase === 'error' ? (
          <div className="absolute inset-x-3 bottom-3 rounded-ctl border border-hair bg-surface/95 px-3 py-2.5">
            <p className="label text-ink">NO SKELETON IS DRAWN</p>
            <p className="mt-1 text-[13px] leading-snug text-muted">
              The live service is not available, so this build shows the camera only.
              It does not substitute a mock overlay.
            </p>
          </div>
        ) : null}
      </div>
      <div className="flex flex-wrap items-center gap-2 border-t border-hair px-3 py-2.5">
        <span
          className={`label rounded-full px-2 py-1 ${
            phase === 'error' ? 'border border-hair bg-raised text-ink' : 'bg-accent text-onaccent'
          }`}
        >
          {statusChip}
        </span>
        {serving ? (
          <>
            <span className="label rounded-full border border-hair px-2 py-1 text-muted tnum">
              REPS {stats.reps}
            </span>
            <span className="label rounded-full border border-hair px-2 py-1 text-muted">
              {formScoring ? 'FORM VERDICTS ON' : 'REP COUNT ONLY'}
            </span>
            <span className="label rounded-full border border-hair px-2 py-1 text-muted">
              {stats.detected ? 'PERSON TRACKED' : 'NO PERSON IN FRAME'}
            </span>
          </>
        ) : null}
      </div>
    </div>
  );

  return (
    <div className="flex flex-col gap-5">
      <div className="flex flex-wrap items-center gap-3">
        <Link
          to="/review"
          className="inline-flex min-h-11 items-center gap-2 rounded-ctl border border-hair px-3 text-[14px] font-semibold text-ink transition-colors hover:border-accentink"
        >
          <ArrowLeft size={16} strokeWidth={1.75} aria-hidden="true" />
          Form Review
        </Link>
        <Sticker tone="accent">LIVE CAPTURE</Sticker>
        <Sticker tone="muted">SKELETON AND REP COUNT FROM THE POSE SERVICE</Sticker>
      </div>

      <header className="relative">
        <h1 className="display text-[clamp(2.2rem,9vw,4.2rem)]">
          Live <span className="outline-type">camera</span>
        </h1>
        <PrototypeNote className="mt-4" />
      </header>

      {stage === 'setup' ? (
        <section className="grid grid-cols-1 gap-3 lg:grid-cols-12">
          <div className="flex flex-col gap-4 rounded-tile border border-hair bg-surface p-5 lg:col-span-7 sm:p-6">
            <div className="flex items-start gap-4">
              <span className="display text-[42px] leading-none text-accentink tnum">01</span>
              <div className="min-w-0">
                <h2 className="display-mid text-xl">Choose the movement</h2>
                <p className="label mt-1 text-muted">ONE OF NINE · NOTHING ELSE IS SUPPORTED</p>
              </div>
            </div>

            <ExercisePicker value={exercise} onChange={setExercise} />

            {selected ? (
              <DistanceHint
                distance={selected.distance}
                view={selected.view}
                pose={POSES[exercise]}
              />
            ) : null}

            <div>
              <p className="label text-muted">CAMERA ANGLE · {selected?.name.toUpperCase()}</p>
              <ol className="mt-2.5 flex flex-col gap-2">
                {selected?.angle.map((line, i) => (
                  <li key={line} className="flex gap-3 rounded-ctl border border-hair bg-raised px-3 py-2.5">
                    <span className="mono shrink-0 text-sm tnum text-accentink">
                      {String(i + 1).padStart(2, '0')}
                    </span>
                    <span className="text-[14px] leading-snug">{line}</span>
                  </li>
                ))}
              </ol>
            </div>

            <p className="mono text-[11px] leading-relaxed text-muted">
              LIVE FRAMES ARE SENT TO THIS APP&apos;S POSE SERVICE. THEY ARE PROCESSED IN MEMORY
              AND ARE NOT WRITTEN TO DISK IN THIS BUILD.
            </p>
          </div>

          <div className="flex flex-col gap-3 lg:col-span-5">
            <LevelIndicator />
            <FramingGuide
              pose={POSES[exercise]}
              view={selected?.view}
              distance={selected?.distance}
            />

            <div className="flex flex-col gap-3 rounded-tile border border-hair bg-surface p-5">
              <div className="flex items-start justify-between gap-3">
                <div>
                  <h2 className="display-mid text-xl">Ready to capture</h2>
                  <Caption className="mt-1.5">
                    THE CAMERA IS ONLY REQUESTED WHEN YOU PRESS START
                  </Caption>
                </div>
                <RegCross className="mt-1 shrink-0 text-accentink" />
              </div>

              {cameraError ? (
                <p role="alert" className="label rounded-ctl border border-hair bg-raised px-3 py-2.5 text-ink">
                  {cameraError}
                </p>
              ) : null}

              <button
                type="button"
                onClick={() => void startCamera()}
                className="inline-flex min-h-12 items-center justify-center gap-2 rounded-ctl bg-accent px-5 text-[15px] font-bold text-onaccent transition-transform duration-200 hover:-translate-y-0.5 active:translate-y-0 active:scale-[0.98]"
              >
                <Camera size={18} strokeWidth={1.75} aria-hidden="true" />
                {cameraError ? 'Try the camera again' : 'Start camera'}
              </button>

              <Link
                to="/review/upload"
                className="inline-flex min-h-12 items-center justify-center gap-2 rounded-ctl border border-hair px-5 text-[15px] font-semibold text-ink transition-colors hover:border-accentink"
              >
                <Upload size={18} strokeWidth={1.75} aria-hidden="true" />
                Upload a video instead
              </Link>

              <p className="mono text-[11px] leading-relaxed text-muted">
                THE POSE MODEL RUNS ON THE SERVICE, NOT IN THE BROWSER. IF IT IS NOT AVAILABLE
                THE PAGE SAYS SO AND DRAWS NO SKELETON.
              </p>
            </div>
          </div>
        </section>
      ) : null}

      {stage === 'countdown' || stage === 'live' ? (
        <section className="grid grid-cols-1 gap-3 lg:grid-cols-12">
          <div className="flex flex-col gap-3 lg:col-span-5">{preview}</div>

          <div className="flex flex-col gap-3 lg:col-span-7">
            {stage === 'countdown' ? (
              <Countdown
                seconds={3}
                onComplete={() => setStage('live')}
                onCancel={stopCapture}
              />
            ) : (
              <>
                <div className="flex flex-col gap-4 rounded-tile border border-hair bg-surface p-5 sm:p-6">
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <h2 className="display-mid text-xl">Live pose readout</h2>
                      <Caption className="mt-1.5">
                        KEYPOINTS AND REP COUNT COME FROM THE SERVICE
                      </Caption>
                    </div>
                    <RegCross className="mt-1 shrink-0 text-accentink" />
                  </div>

                  <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
                    <div className="rounded-ctl border border-hair bg-raised px-3 py-2.5">
                      <p className="label text-muted">REPS</p>
                      <p className="display text-[34px] leading-none tnum">{stats.reps}</p>
                    </div>
                    <div className="rounded-ctl border border-hair bg-raised px-3 py-2.5">
                      <p className="label text-muted">JOINT ANGLE</p>
                      <p className="display text-[34px] leading-none tnum">
                        {stats.angle === null ? '—' : `${Math.round(stats.angle)}°`}
                      </p>
                    </div>
                    <div className="rounded-ctl border border-hair bg-raised px-3 py-2.5">
                      <p className="label text-muted">POSE</p>
                      <p className="mono text-[17px] leading-none text-ink tnum">
                        {stats.poseMs ? `${Math.round(stats.poseMs)} ms` : '—'}
                      </p>
                    </div>
                    <div className="rounded-ctl border border-hair bg-raised px-3 py-2.5">
                      <p className="label text-muted">STREAM</p>
                      <p className="mono text-[17px] leading-none text-ink tnum">
                        {stats.fps ? `${stats.fps.toFixed(1)} fps` : '—'}
                      </p>
                    </div>
                  </div>

                  <div className="grid gap-2 sm:grid-cols-3">
                    <div className="rounded-ctl border border-hair bg-raised px-3 py-2">
                      <p className="label text-muted">DEVICE</p>
                      <p className="mono text-[12px] text-ink">
                        {ready?.device || 'connecting'}
                      </p>
                    </div>
                    <div className="rounded-ctl border border-hair bg-raised px-3 py-2">
                      <p className="label text-muted">MODEL</p>
                      <p className="mono break-all text-[12px] text-ink">
                        {ready?.poseModel || '—'}
                      </p>
                    </div>
                    <div className="rounded-ctl border border-hair bg-raised px-3 py-2">
                      <p className="label text-muted">FORM SCORING</p>
                      <p className="mono text-[12px] text-ink">
                        {formScoring ? 'ON · RULES' : 'OFF'}
                      </p>
                    </div>
                  </div>

                  {phase === 'error' && failure ? (
                    <div role="alert" className="rounded-ctl border border-hair bg-raised px-3 py-3">
                      <p className="label text-ink">LIVE POSE UNAVAILABLE · {failure.code.toUpperCase()}</p>
                      <p className="mt-1.5 text-[13px] leading-relaxed text-muted">{failure.message}</p>
                      <p className="mt-2 text-[12px] leading-relaxed text-muted">
                        Start the app on the host that has the pose stack: install
                        {' '}
                        <span className="mono">webapp/backend/requirements-live.txt</span> and the
                        pose weights, then reopen this page. Upload and blind review keep
                        working without it.
                      </p>
                    </div>
                  ) : null}

                  {phase === 'connecting' ? (
                    <p role="status" className="label rounded-ctl border border-hair bg-raised px-3 py-2.5 text-muted">
                      STARTING THE POSE SERVICE. THE FIRST LOAD CAN TAKE A FEW SECONDS.
                    </p>
                  ) : null}

                  <p className="mono text-[11px] leading-relaxed text-muted">
                    The browser captures JPEG frames and draws the returned 17 keypoints. It does
                    not run pose estimation or the form model.
                  </p>
                </div>

                <div className="flex flex-col gap-3 rounded-tile border border-hair bg-surface p-5 sm:p-6">
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <h2 className="display-mid text-xl">Rep feedback</h2>
                      <Caption className="mt-1.5">
                        {formScoring
                          ? 'DETERMINISTIC RULES FROM THE VALIDATED ONE-CLASS DETECTOR'
                          : 'PER-REP VERDICTS ARE OFF FOR THIS MOVEMENT'}
                      </Caption>
                    </div>
                    <RegCross className="mt-1 shrink-0 text-accentink" />
                  </div>

                  {lastRep ? (
                    <div className={`rounded-ctl border px-3 py-3 ${verdictTone(lastRep.verdict)}`}>
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="label rounded-full border border-hair bg-surface px-2 py-1">
                          REP {lastRep.n}
                        </span>
                        <span className="label rounded-full border border-hair bg-surface px-2 py-1">
                          {verdictLabel(lastRep.verdict)}
                        </span>
                        {lastRep.side ? (
                          <span className="label rounded-full border border-hair bg-surface px-2 py-1">
                            {String(lastRep.side).toUpperCase()} SIDE
                          </span>
                        ) : null}
                      </div>
                      <p className="mt-2 text-[14px] leading-relaxed text-ink">
                        {lastRep.text ||
                          `Rep ${lastRep.n} counted. No form verdict was produced for this movement.`}
                      </p>
                    </div>
                  ) : (
                    <p className="label rounded-ctl border border-hair bg-raised px-3 py-2.5 text-muted">
                      {serving
                        ? 'NO COMPLETED REP YET. THE FIRST COUNT APPEARS AFTER A FULL REP.'
                        : 'WAITING FOR THE POSE SERVICE.'}
                    </p>
                  )}

                  {recent.length > 1 ? (
                    <ul className="flex flex-col gap-1.5">
                      {recent.slice(1).map((rep) => (
                        <li
                          key={rep.n}
                          className="flex items-center gap-2 rounded-ctl border border-hair bg-raised px-3 py-2"
                        >
                          <span className="mono text-[12px] tnum text-muted">REP {rep.n}</span>
                          <span className="label text-muted">{verdictLabel(rep.verdict)}</span>
                        </li>
                      ))}
                    </ul>
                  ) : null}

                  {!formScoring && ready ? (
                    <p className="mono text-[11px] leading-relaxed text-muted">
                      FORM SCORING: {ready.formNote.toUpperCase()}. REPS ARE STILL COUNTED; NO
                      VERDICT IS INVENTED.
                    </p>
                  ) : null}
                </div>

                <div className="flex flex-col gap-3 rounded-tile border border-hair bg-surface p-5 sm:p-6">
                  <p className="label text-muted">WHAT THIS CAPTURE DOES AND DOES NOT DO</p>
                  <ul className="flex flex-col gap-2">
                    {[
                      'The preview is your live camera feed.',
                      'The skeleton and rep count are computed on the pose service from those frames.',
                      'Form verdicts are deterministic rules from the validated one-class detector, when it is installed for the movement.',
                      'Frames are processed in memory and are not stored by this build.',
                      '2D pose only: grip, fingers, palms and foot placement cannot be judged.',
                      'Not medical advice.',
                    ].map((line) => (
                      <li key={line} className="flex gap-3 rounded-ctl border border-hair bg-raised px-3 py-2.5">
                        <span aria-hidden="true" className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full border border-dashed border-muted" />
                        <span className="text-[14px] leading-snug text-muted">{line}</span>
                      </li>
                    ))}
                  </ul>

                  <div className="mt-1 flex flex-wrap items-center gap-2.5 border-t border-hair pt-4">
                    <button
                      type="button"
                      onClick={stopCapture}
                      className="inline-flex min-h-12 items-center gap-2 rounded-ctl bg-accent px-5 text-[15px] font-bold text-onaccent transition-transform duration-200 hover:-translate-y-0.5 active:translate-y-0 active:scale-[0.98]"
                    >
                      <Square size={16} strokeWidth={2} aria-hidden="true" />
                      Stop capture
                    </button>
                    <Link
                      to="/review/upload"
                      className="inline-flex min-h-12 items-center gap-2 rounded-ctl border border-hair px-5 text-[15px] font-semibold text-ink transition-colors hover:border-accentink"
                    >
                      <Upload size={18} strokeWidth={1.75} aria-hidden="true" />
                      Upload a video instead
                    </Link>
                  </div>
                </div>
              </>
            )}
          </div>
        </section>
      ) : null}
    </div>
  );
}
