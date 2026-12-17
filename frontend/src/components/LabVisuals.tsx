import type { HypState } from '../types';

/** Small lab-bench pictures for the Misconception Lab. Decorative: every one has a text equivalent next to it. */

const LEVEL: Record<HypState, number> = { ruled_out: 0.08, weakened: 0.25, open: 0.45, leaning: 0.65, supported: 0.9 };
const LIQUID: Record<HypState, string> = {
  ruled_out: '#cbd5e1', weakened: '#fbbf24', open: '#a5b4fc', leaning: '#60a5fa', supported: '#34d399',
};

/** A beaker whose liquid level is how strongly the evidence supports this explanation. Bubbles rise when new
 *  evidence arrives (the parent changes `pulse`, which restarts the animation). */
export function Beaker({ state, pulse }: { state: HypState; pulse: number }) {
  const lvl = LEVEL[state];
  const top = 10 + (1 - lvl) * 30;                          // inside height 10..40
  return (
    <svg viewBox="0 0 32 44" className="h-11 w-8 shrink-0" aria-hidden="true">
      <defs><clipPath id={`bk-${state}-${pulse}`}><path d="M7 4 v12 L3 38 q-1 4 3 4 h20 q4 0 3 -4 L25 16 V4 Z" /></clipPath></defs>
      <g clipPath={`url(#bk-${state}-${pulse})`}>
        <rect className="beaker-liquid" x="0" width="32" height="44" y={top} fill={LIQUID[state]} opacity="0.85" />
        <path className="beaker-wave" d={`M-8 ${top} q4 -2.5 8 0 t8 0 t8 0 t8 0 t8 0 t8 0`} fill="none" stroke="white" strokeOpacity=".7" strokeWidth="1.2" />
        <g key={pulse}>
          <circle className="beaker-bubble" cx="12" cy="40" r="1.6" fill="white" />
          <circle className="beaker-bubble [animation-delay:.25s]" cx="19" cy="40" r="1.2" fill="white" />
          <circle className="beaker-bubble [animation-delay:.5s]" cx="15" cy="40" r="1" fill="white" />
        </g>
      </g>
      <path d="M7 4 v12 L3 38 q-1 4 3 4 h20 q4 0 3 -4 L25 16 V4" fill="none" stroke="#94a3b8" strokeWidth="1.5" strokeLinejoin="round" />
      <path d="M5 4 h22" stroke="#94a3b8" strokeWidth="1.5" strokeLinecap="round" />
    </svg>
  );
}

/** A balance: the beam tips towards the bigger side, and stays level when both sides are equal. */
export function Balance({ left, right }: { left: string; right: string }) {
  const l = Number(left), r = Number(right);
  const known = Number.isFinite(l) && Number.isFinite(r);
  const angle = !known || l === r ? 0 : l > r ? -9 : 9;      // positive = clockwise = right side down
  const equal = known && l === r;
  return (
    <svg viewBox="0 0 220 92" className="mx-auto block h-24 w-full max-w-xs" aria-hidden="true">
      <path d="M110 34 L96 84 h28 Z" fill="#e0e7ff" stroke="#818cf8" strokeWidth="1.5" strokeLinejoin="round" />
      <rect x="80" y="84" width="60" height="5" rx="2.5" fill="#c7d2fe" />
      <g className="balance-beam" style={{ transform: `rotate(${angle}deg)` }}>
        <rect x="22" y="30" width="176" height="5" rx="2.5" fill="#6366f1" />
        <g>
          <line x1="34" y1="33" x2="24" y2="58" stroke="#94a3b8" /><line x1="34" y1="33" x2="44" y2="58" stroke="#94a3b8" />
          <path d="M14 58 h40 q-4 10 -20 10 q-16 0 -20 -10 Z" fill={equal ? '#d1fae5' : '#fff'} stroke="#94a3b8" />
          <text x="34" y="54" textAnchor="middle" fontSize="11" fontWeight="700" fill="#334155">{left}</text>
        </g>
        <g>
          <line x1="186" y1="33" x2="176" y2="58" stroke="#94a3b8" /><line x1="186" y1="33" x2="196" y2="58" stroke="#94a3b8" />
          <path d="M166 58 h40 q-4 10 -20 10 q-16 0 -20 -10 Z" fill={equal ? '#d1fae5' : '#fef3c7'} stroke="#94a3b8" />
          <text x="186" y="54" textAnchor="middle" fontSize="11" fontWeight="700" fill="#334155">{right}</text>
        </g>
      </g>
      <circle cx="110" cy="32.5" r="4" fill="#4f46e5" />
    </svg>
  );
}
