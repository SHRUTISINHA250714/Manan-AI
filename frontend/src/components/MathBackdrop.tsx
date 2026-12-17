/** Slowly drifting maths symbols behind a hero section. Decorative only (aria-hidden), very low
 * contrast so text on top stays readable, and still for users who prefer reduced motion. */
const GLYPHS = [
  { g: 'π', x: 6, y: 18, s: 34, d: 0 }, { g: '√x', x: 86, y: 12, s: 28, d: 1.2 }, { g: 'x²', x: 14, y: 72, s: 30, d: 2.1 },
  { g: '∑', x: 78, y: 66, s: 38, d: 0.6 }, { g: '÷', x: 46, y: 6, s: 24, d: 1.8 }, { g: 'θ', x: 93, y: 42, s: 26, d: 2.8 },
  { g: '%', x: 3, y: 46, s: 26, d: 3.3 }, { g: '±', x: 64, y: 86, s: 26, d: 0.9 }, { g: '△', x: 30, y: 90, s: 24, d: 2.4 },
  { g: 'aₙ', x: 58, y: 28, s: 20, d: 3.8 },
];

export default function MathBackdrop() {
  return (
    <div aria-hidden="true" className="pointer-events-none absolute inset-0 overflow-hidden">
      {GLYPHS.map((m) => (
        <span key={m.g} className="manan-glyph absolute select-none font-serif font-semibold text-indigo-400/25"
          style={{ left: `${m.x}%`, top: `${m.y}%`, fontSize: m.s, animationDelay: `${m.d}s` }}>
          {m.g}
        </span>
      ))}
    </div>
  );
}
