import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowLeft, Link2, Link2Off } from 'lucide-react';
import { motion } from 'framer-motion';
import { Caption, ErrorState, RegCross, SectionDivider, SkeletonLoader, Sticker } from '../components/Bits';
import { getDevices } from '../lib/data';
import { DEVICES_KEY, readStoredList, writeStoredList } from '../lib/prefs';
import { listStagger, riseItem } from '../lib/motion';
import type { DeviceEntry, DeviceState } from '../lib/types';

const STATE_STYLE: Record<DeviceState, string> = {
  connected: 'bg-accent text-onaccent',
  available: 'border border-hair text-muted',
  unavailable: 'border border-dashed border-hair text-muted',
};

/**
 * Connected devices. Mock list with real connect states — nothing is contacted,
 * and the screen says so.
 */
export default function ConnectedDevices() {
  const [devices, setDevices] = useState<DeviceEntry[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      const list = await getDevices();
      const stored = readStoredList<DeviceEntry>(DEVICES_KEY);
      const map = new Map(stored.map((entry) => [entry.id, entry]));
      setDevices(list.map((device) => map.get(device.id) ?? device));
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Devices could not be read.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void load();
  }, []);

  const toggle = (device: DeviceEntry) => {
    const next: DeviceEntry = {
      ...device,
      state: device.state === 'connected' ? 'available' : 'connected',
      syncs: device.state === 'connected' ? 'disconnected here' : new Date().toISOString().slice(0, 10),
    };
    const updated = devices.map((d) => (d.id === device.id ? next : d));
    setDevices(updated);
    writeStoredList(DEVICES_KEY, updated);
  };

  const connected = devices.filter((d) => d.state === 'connected').length;

  return (
    <div className="flex flex-col gap-5">
      <div className="flex flex-wrap items-center gap-3">
        <Link
          to="/profile"
          className="inline-flex min-h-11 items-center gap-2 rounded-ctl border border-hair px-3 text-[14px] font-semibold text-ink transition-colors hover:border-accentink"
        >
          <ArrowLeft size={16} strokeWidth={1.75} aria-hidden="true" />
          Profile
        </Link>
        <Sticker tone="accent">CONNECTED DEVICES</Sticker>
        <Sticker tone="muted">MOCK LIST</Sticker>
      </div>

      <header className="relative">
        <h1 className="display text-[clamp(2.2rem,9vw,4.2rem)]">
          Devices <span className="outline-type">&amp; sync</span>
        </h1>
        <p className="mt-3 max-w-[54ch] text-[15px] leading-relaxed text-muted">
          {connected} of {devices.length || 5} shown as connected. No source is contacted in this
          build: connecting here only changes the state stored in this browser.
        </p>
      </header>

      {loading ? (
        <SkeletonLoader label="READING DEVICES" />
      ) : error ? (
        <ErrorState message={error} onRetry={() => void load()} />
      ) : (
        <>
          <SectionDivider label="AVAILABLE SOURCES" hint="STATE IS STORED LOCALLY" />

          <motion.ul variants={listStagger} initial="hidden" animate="show" className="flex flex-col gap-2">
            {devices.map((device) => (
              <motion.li key={device.id} variants={riseItem}>
                <article className="flex flex-wrap items-center gap-3 rounded-tile border border-hair bg-surface px-4 py-3.5">
                  <div className="min-w-0 flex-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <h2 className="text-[15px] font-semibold">{device.name}</h2>
                      <span className={`label rounded-full px-2 py-1 ${STATE_STYLE[device.state]}`}>
                        {device.state.toUpperCase()}
                      </span>
                    </div>
                    <p className="label mt-1 text-muted">
                      {device.detail.toUpperCase()} · LAST SYNC {device.syncs.toUpperCase()}
                    </p>
                  </div>
                  <button
                    type="button"
                    onClick={() => toggle(device)}
                    disabled={device.state === 'unavailable'}
                    aria-pressed={device.state === 'connected'}
                    className={`inline-flex min-h-12 items-center gap-2 rounded-ctl px-5 text-[15px] font-bold transition-transform duration-200 disabled:cursor-not-allowed disabled:opacity-40 ${
                      device.state === 'connected'
                        ? 'border border-hair bg-raised text-ink hover:-translate-y-0.5'
                        : 'bg-accent text-onaccent hover:-translate-y-0.5 active:translate-y-0'
                    }`}
                  >
                    {device.state === 'connected' ? (
                      <Link2Off size={16} strokeWidth={1.75} aria-hidden="true" />
                    ) : (
                      <Link2 size={16} strokeWidth={1.75} aria-hidden="true" />
                    )}
                    {device.state === 'connected' ? 'Disconnect' : device.state === 'unavailable' ? 'Unavailable' : 'Connect'}
                  </button>
                </article>
              </motion.li>
            ))}
          </motion.ul>

          <section className="flex flex-col gap-2 rounded-tile border border-dashed border-hair bg-surface p-5">
            <div className="flex items-start justify-between gap-3">
              <h2 className="display-mid text-lg">What a connection would send</h2>
              <RegCross className="mt-1 text-accentink" />
            </div>
            <p className="text-[14px] leading-snug text-muted">
              Steps and sleep only. Form review video never leaves the review flow, and no review
              result is written to a connected source.
            </p>
            <Caption>MOCK STATES · NOTHING IS SYNCED IN THIS BUILD.</Caption>
          </section>
        </>
      )}
    </div>
  );
}
