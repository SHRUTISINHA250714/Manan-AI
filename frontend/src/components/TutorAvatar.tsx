/**
 * Manan, the tutor character: an original SVG (no downloaded model, a few KB, works offline and on
 * low-end phones). Shading, a highlight and a soft shadow give it depth; it floats, blinks and
 * reacts to what the tutor is doing:
 *   idle      - listening
 *   thinking  - the server is checking a line (maths symbols orbit the head)
 *   curious   - asking a diagnostic question (head tilt, one raised brow)
 *   happy     - a line or answer checked out
 *   encourage - teaching after a wrong answer (soft eyes, small smile)
 * Decorative only: always aria-hidden, the words on screen carry the meaning.
 */
export type Mood = 'idle' | 'thinking' | 'curious' | 'happy' | 'encourage';

interface Props { mood?: Mood; size?: number; className?: string; still?: boolean }

const ORBIT = ['+', '×', '√', 'π', '÷', '='];

export default function TutorAvatar({ mood = 'idle', size = 96, className = '', still = false }: Props) {
  const happy = mood === 'happy';
  const curious = mood === 'curious';
  const soft = mood === 'encourage';
  const mouth = happy ? 'M40 69 Q50 80 60 69' : soft ? 'M42 70 Q50 75 58 70' : curious ? 'M45 71 Q50 72 55 70' : 'M43 70 Q50 74 57 70';
  return (
    <span
      aria-hidden="true"
      className={`manan-avatar relative inline-block shrink-0 ${still ? '' : 'manan-float'} ${className}`}
      data-mood={mood}
      style={{ width: size, height: size }}
    >
      {mood === 'thinking' && (
        <span className="manan-orbit absolute inset-0">
          {ORBIT.map((g, i) => (
            <span key={g} className="manan-orbit-glyph" style={{ ['--i' as string]: i, fontSize: Math.max(10, size / 7) }}>{g}</span>
          ))}
        </span>
      )}
      <svg viewBox="0 0 100 100" width={size} height={size} className={`manan-head ${curious ? 'manan-tilt' : ''}`}>
        <defs>
          <radialGradient id="mHead" cx="38%" cy="30%" r="75%">
            <stop offset="0%" stopColor="#a5b4fc" />
            <stop offset="55%" stopColor="#6366f1" />
            <stop offset="100%" stopColor="#3730a3" />
          </radialGradient>
          <radialGradient id="mFace" cx="45%" cy="35%" r="70%">
            <stop offset="0%" stopColor="#ffffff" />
            <stop offset="100%" stopColor="#e0e7ff" />
          </radialGradient>
          <linearGradient id="mBulb" x1="0" x2="0" y1="0" y2="1">
            <stop offset="0%" stopColor="#fde68a" />
            <stop offset="100%" stopColor="#f59e0b" />
          </linearGradient>
        </defs>
        {/* shadow on the ground */}
        <ellipse cx="50" cy="96" rx="24" ry="3.2" fill="#1e1b4b" opacity="0.14" className="manan-shadow" />
        {/* antenna with a light that glows while thinking */}
        <line x1="50" y1="14" x2="50" y2="6" stroke="#4338ca" strokeWidth="3" strokeLinecap="round" />
        <circle cx="50" cy="5.5" r="4.2" fill="url(#mBulb)" className="manan-bulb" />
        {/* ears */}
        <rect x="7" y="40" width="9" height="20" rx="4.5" fill="#4338ca" />
        <rect x="84" y="40" width="9" height="20" rx="4.5" fill="#4338ca" />
        {/* head */}
        <rect x="13" y="14" width="74" height="72" rx="30" fill="url(#mHead)" />
        <ellipse cx="34" cy="24" rx="14" ry="6" fill="#fff" opacity="0.28" />
        {/* face plate */}
        <rect x="22" y="30" width="56" height="48" rx="22" fill="url(#mFace)" />
        {/* brows */}
        <path d={curious ? 'M31 38 Q37 33 43 37' : 'M31 40 Q37 37 43 40'} stroke="#312e81" strokeWidth="2.4" fill="none" strokeLinecap="round" />
        <path d="M57 40 Q63 37 69 40" stroke="#312e81" strokeWidth="2.4" fill="none" strokeLinecap="round" />
        {/* eyes */}
        <g className="manan-eyes">
          {happy ? (
            <>
              <path d="M32 52 Q37 46 42 52" stroke="#1e1b4b" strokeWidth="3.2" fill="none" strokeLinecap="round" />
              <path d="M58 52 Q63 46 68 52" stroke="#1e1b4b" strokeWidth="3.2" fill="none" strokeLinecap="round" />
            </>
          ) : (
            <>
              <ellipse cx="37" cy="51" rx="5" ry={soft ? 4.2 : 5.6} fill="#1e1b4b" />
              <ellipse cx="63" cy="51" rx="5" ry={soft ? 4.2 : 5.6} fill="#1e1b4b" />
              <circle cx="38.8" cy="49" r="1.7" fill="#fff" />
              <circle cx="64.8" cy="49" r="1.7" fill="#fff" />
            </>
          )}
        </g>
        {/* cheeks */}
        <circle cx="29" cy="62" r="3.6" fill="#f9a8d4" opacity={happy ? 0.8 : 0.45} />
        <circle cx="71" cy="62" r="3.6" fill="#f9a8d4" opacity={happy ? 0.8 : 0.45} />
        <path d={mouth} stroke="#1e1b4b" strokeWidth="2.6" fill="none" strokeLinecap="round" />
        {/* a little pi on the forehead */}
        <text x="50" y="25.5" textAnchor="middle" fontSize="9" fontWeight="700" fill="#e0e7ff" opacity="0.9">π</text>
      </svg>
    </span>
  );
}

/** Mood from what the tutor is doing right now. */
export function moodFor(opts: { loading?: boolean; moveType?: string | null; lastTutor?: string; ended?: boolean; mastered?: boolean }): Mood {
  if (opts.loading) return 'thinking';
  if (opts.mastered) return 'happy';
  const t = (opts.lastTutor ?? '').toLowerCase();
  if (/^(yes|right|correct|well done|nice|every step checks out)/.test(t) || t.includes('checks out')) return 'happy';
  if (opts.moveType === 'probe') return 'curious';
  if (opts.moveType && ['counterexample', 'representation', 'prerequisite', 'faded_example', 'handoff'].includes(opts.moveType)) return 'encourage';
  return 'idle';
}
