/**
 * FORMA mark: an F built from skeleton keypoints and the lines between them.
 */
export function LogoMark({ className = 'h-8 w-8' }: { className?: string }) {
  const stem: Array<[number, number]> = [
    [30, 14],
    [30, 48],
    [30, 86],
  ];
  const topEnd: [number, number] = [74, 14];
  const topMid: [number, number] = [52, 14];
  const midEnd: [number, number] = [62, 48];
  const midMid: [number, number] = [46, 48];

  return (
    <svg viewBox="0 0 100 100" className={className} aria-hidden="true" focusable="false">
      <g stroke="currentColor" strokeWidth="6" strokeLinecap="square">
        <line x1={30} y1={14} x2={30} y2={86} />
        <line x1={30} y1={14} x2={topEnd[0]} y2={topEnd[1]} />
        <line x1={30} y1={48} x2={midEnd[0]} y2={midEnd[1]} />
      </g>
      <g fill="currentColor">
        {[...stem, topEnd, topMid, midEnd, midMid].map(([x, y], i) => (
          <circle key={i} cx={x} cy={y} r={7} />
        ))}
      </g>
    </svg>
  );
}

export function Wordmark({ className = '' }: { className?: string }) {
  return (
    <span className={`display-mid text-[17px] tracking-[0.14em] ${className}`}>FORMA</span>
  );
}
