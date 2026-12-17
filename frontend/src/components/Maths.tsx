import { BlockMath, InlineMath } from 'react-katex';

const FUNCS = /(sqrt|sin|cos|tan)/g;

/** True when the text contains real words ("Find the 10th term ..."): shown as text, not typeset. */
export function hasWords(text: string): boolean {
  return /[A-Za-z]{3,}/.test(text.replace(FUNCS, ''));
}

/** sqrt( ... ) -> \sqrt{ ... } with balanced brackets; √3 -> \sqrt{3}. */
function sqrtToTex(t: string): string {
  let out = '';
  let i = 0;
  while (i < t.length) {
    if (t.startsWith('sqrt(', i)) {
      let depth = 0;
      let j = i + 4;
      for (; j < t.length; j++) {
        if (t[j] === '(') depth++;
        else if (t[j] === ')') { depth--; if (depth === 0) break; }
      }
      out += `\\sqrt{${sqrtToTex(t.slice(i + 5, j))}}`;
      i = j + 1;
    } else {
      out += t[i];
      i++;
    }
  }
  return out.replace(/√\s*(\d+|[a-z])/g, '\\sqrt{$1}');
}

/** Student-style text ('2·x + 6', 'a10 = 3 + 9 × 4', 'sqrt(9 + 16)', 'sin²30°') to TeX. */
export function textToTex(text: string): string {
  let t = text.replace(/−/g, '-').replace(/²/g, '^2').replace(/³/g, '^3').replace(/°/g, '');
  t = sqrtToTex(t);
  t = t.replace(/(?<![a-z])(sin|cos|tan)\s*\^\s*2\s*(\d+)/g, '\\$1^2 $2^\\circ');
  t = t.replace(/(?<![a-z])(sin|cos|tan)\s*\(?\s*(\d+)\s*\)?/g, '\\$1 $2^\\circ');
  t = t.replace(/\b([a-zA-Z])(\d+)\b/g, '$1_{$2}');          // a10 -> a_{10}, S12 -> S_{12}, x1 -> x_{1}
  t = t.replace(/±|\+\/-/g, ' \\pm ');
  t = t.replace(/[·*]/g, ' \\cdot ').replace(/×/g, ' \\times ');
  // 'x = 2 or x = 5': KaTeX would set 'or' as the variables o·r, glued to its neighbours
  return t.replace(/\b(or|and)\b/gi, (w) => `\\;\\text{${w.toLowerCase()}}\\;`);
}

/** Plain-text display for sentences: sqrt( -> √(, ^2 -> ². */
export function prettyText(text: string): string {
  return text.replace(/sqrt/g, '√').replace(/\^2\b/g, '²').replace(/\^3\b/g, '³').replace(/\*/g, ' × ');
}

interface Props { text: string; latex?: string; block?: boolean; className?: string }

/** Renders maths with KaTeX; sentences are shown as text; falls back to plain text if KaTeX cannot read it. */
export default function Maths({ text, latex, block = false, className = '' }: Props) {
  if (!latex && hasWords(text)) {
    return <span className={`math-scroll inline-block ${className}`}>{prettyText(text)}</span>;
  }
  const tex = latex || textToTex(text);
  const fallback = () => <span className="font-mono">{text}</span>;
  return (
    <span className={`math-scroll inline-block ${className}`}>
      {block ? <BlockMath math={tex} renderError={fallback} /> : <InlineMath math={tex} renderError={fallback} />}
    </span>
  );
}
