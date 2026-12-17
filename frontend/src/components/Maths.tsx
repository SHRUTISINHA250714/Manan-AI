import { BlockMath, InlineMath } from 'react-katex';

/** Student-style text ('2·x + 6', '3*4') to TeX. KaTeX reads the rest of our maths text as is. */
export function textToTex(text: string): string {
  return text.replace(/[·*]/g, ' \\cdot ').replace(/×/g, ' \\times ').replace(/−/g, '-');
}

interface Props { text: string; latex?: string; block?: boolean; className?: string }

/** Renders maths with KaTeX; falls back to plain text if KaTeX cannot read it. */
export default function Maths({ text, latex, block = false, className = '' }: Props) {
  const tex = latex || textToTex(text);
  const fallback = () => <span className="font-mono">{text}</span>;
  return (
    <span className={`math-scroll inline-block ${className}`}>
      {block ? <BlockMath math={tex} renderError={fallback} /> : <InlineMath math={tex} renderError={fallback} />}
    </span>
  );
}
