/**
 * Client for the live pose WebSocket.
 *
 * The browser only captures and draws. Every keypoint and rep count comes from
 * the pose service; if the service is unavailable this client fails loudly and
 * the page shows that, rather than falling back to a mock skeleton.
 */

export type LiveVerdict = 'good' | 'flagged' | 'unscored' | 'counted';

export interface LiveReason {
  feature: string;
  direction: 'high' | 'low';
  share: number;
  value: number;
}

export interface LiveRep {
  n: number;
  side: string | null;
  durationS: number;
  source: string;
  verdict: LiveVerdict;
  text: string;
  score?: number;
  threshold?: number;
  reasons?: LiveReason[];
  gate?: string;
}

export interface LiveCue {
  id: string;
  text: string;
  tone: 'fix' | 'good' | 'info';
}

export interface LiveStance {
  state: 'ok' | 'adjust' | 'unknown';
  label: string;
  metrics?: Record<string, number>;
}

export interface LiveFrame {
  type: 'frame';
  n: number;
  t: number;
  keypoints: Array<[number, number, number]>;
  detected: boolean;
  reps: number;
  flagged: number;
  unscored: number;
  angle: number | null;
  poseMs: number;
  fps: number;
  newReps: LiveRep[];
  lastRep: LiveRep | null;
  cues: LiveCue[];
  stance: LiveStance;
  error?: string;
}

export interface LiveReferenceView {
  /** Hip-centred, torso-length units. A joint can be `null` when it was not
   * visible in the validated observation, exactly as the result page handles it. */
  points: Array<[number, number] | null>;
  reps: number | null;
}

/**
 * Validated correct-form pose sent with `ready`. It is the medoid of the
 * validated good reps, the same observation the result page compares against;
 * `null` means the movement has no validated reference and nothing is drawn.
 */
export interface LiveReference {
  default: string;
  views: Record<string, LiveReferenceView>;
}

export interface LiveReady {
  type: 'ready';
  exercise: string;
  title: string;
  device: string;
  poseModel: string;
  formScoring: boolean;
  formNote: string;
  privacy: string;
  coaching: string;
  reference?: LiveReference | null;
  maxFps: number;
}

export class LivePoseError extends Error {
  readonly code: string;

  constructor(code: string, message: string) {
    super(message);
    this.name = 'LivePoseError';
    this.code = code;
  }
}

interface Pending {
  resolve: (frame: LiveFrame) => void;
  reject: (error: Error) => void;
}

const CONNECT_TIMEOUT_MS = 45_000;

export class LivePoseClient {
  private socket: WebSocket | null = null;
  private pending: Pending | null = null;
  private closed = false;
  private ready = false;

  static url(): string {
    const base = ((import.meta.env.VITE_API_BASE_URL as string | undefined) ?? '')
      .trim()
      .replace(/\/+$/, '');
    if (base) {
      const parsed = new URL(base, window.location.href);
      const scheme = parsed.protocol === 'https:' ? 'wss' : 'ws';
      const path = parsed.pathname.replace(/\/+$/, '');
      return `${scheme}://${parsed.host}${path}/api/live/stream`;
    }
    const scheme = window.location.protocol === 'https:' ? 'wss' : 'ws';
    return `${scheme}://${window.location.host}/api/live/stream`;
  }

  connect(exercise: string): Promise<LiveReady> {
    if (typeof window === 'undefined' || typeof WebSocket === 'undefined') {
      return Promise.reject(new LivePoseError('no_websocket', 'This browser does not support WebSockets.'));
    }

    return new Promise<LiveReady>((resolve, reject) => {
      let settled = false;
      const socket = new WebSocket(LivePoseClient.url());
      socket.binaryType = 'arraybuffer';
      this.socket = socket;

      const fail = (error: Error) => {
        if (!settled) {
          settled = true;
          reject(error);
        }
      };

      const timer = window.setTimeout(() => {
        fail(new LivePoseError('timeout', 'The pose service did not answer in time.'));
        socket.close();
      }, CONNECT_TIMEOUT_MS);

      socket.onopen = () => {
        socket.send(JSON.stringify({ type: 'start', exercise }));
      };

      socket.onmessage = (event) => {
        let message: unknown;
        try {
          message = JSON.parse(String(event.data));
        } catch {
          return;
        }
        if (!message || typeof message !== 'object') return;
        const payload = message as { type?: string };

        if (payload.type === 'ready') {
          window.clearTimeout(timer);
          this.ready = true;
          settled = true;
          resolve(message as LiveReady);
          return;
        }

        if (payload.type === 'error') {
          const error = message as { code?: string; message?: string };
          window.clearTimeout(timer);
          fail(new LivePoseError(error.code || 'live_error', error.message || 'The live service failed.'));
          this.close();
          return;
        }

        if (payload.type === 'frame') {
          const waiter = this.pending;
          this.pending = null;
          waiter?.resolve(message as LiveFrame);
        }
      };

      socket.onclose = () => {
        window.clearTimeout(timer);
        this.closed = true;
        if (!settled) {
          fail(new LivePoseError('closed', 'The pose service closed the connection before it was ready.'));
        }
        const waiter = this.pending;
        this.pending = null;
        waiter?.reject(new LivePoseError('closed', 'The pose service connection closed.'));
      };

      socket.onerror = () => {
        /* onclose carries the rejection */
      };
    });
  }

  sendFrame(blob: Blob): Promise<LiveFrame> {
    if (this.closed || !this.socket || this.socket.readyState !== WebSocket.OPEN || !this.ready) {
      return Promise.reject(new LivePoseError('not_connected', 'The pose service is not connected.'));
    }
    if (this.pending) {
      return Promise.reject(new LivePoseError('busy', 'A frame is already waiting for the pose service.'));
    }

    return new Promise<LiveFrame>((resolve, reject) => {
      blob
        .arrayBuffer()
        .then((buffer) => {
          if (this.closed || !this.socket || this.socket.readyState !== WebSocket.OPEN) {
            reject(new LivePoseError('closed', 'The pose service connection closed.'));
            return;
          }
          this.pending = { resolve, reject };
          this.socket.send(buffer);
        })
        .catch(() => reject(new LivePoseError('encode_failed', 'The frame could not be encoded.')));
    });
  }

  close(): void {
    if (this.closed) return;
    this.closed = true;
    const waiter = this.pending;
    this.pending = null;
    waiter?.reject(new LivePoseError('closed', 'Live capture stopped.'));
    const socket = this.socket;
    this.socket = null;
    if (socket) {
      if (socket.readyState === WebSocket.OPEN) {
        try {
          socket.send(JSON.stringify({ type: 'stop' }));
        } catch {
          /* closing anyway */
        }
      }
      socket.close();
    }
  }
}
