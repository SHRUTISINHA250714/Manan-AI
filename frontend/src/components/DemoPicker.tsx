import { useState } from 'react';
import type { Persona, Topic } from '../types';
import { focusRing } from '../ui';
import { Equal, Grid3x3, IndianRupee, ListOrdered, Sigma, Superscript, Triangle } from 'lucide-react';
import Maths from './Maths';

interface Props { onStart: (persona: Persona, topic: Topic) => void; disabled?: boolean }

const TOPICS: { id: Topic; label: string; question: string }[] = [
  { id: 'linear', label: 'Linear', question: '2(x + 3) = 14' },
  { id: 'quadratic', label: 'Quadratics', question: 'x^2 - 5x + 6 = 0' },
  { id: 'ap', label: 'AP', question: 'Find the 10th term of the AP 3, 7, 11, ...' },
  { id: 'coord', label: 'Coordinates', question: 'Find the distance between (2, 3) and (5, 7)' },
  { id: 'trig', label: 'Trigonometry', question: '2 sin 30 + tan 60 cos 30' },
  { id: 'interest', label: 'Interest (logic errors)', question: 'Find the compound interest on ₹8000 for 2 years at 10% p.a.' },
];

const ICONS: Record<Topic, typeof Sigma> = {
  linear: Equal, quadratic: Superscript, ap: ListOrdered, coord: Grid3x3, trig: Triangle, interest: IndianRupee,
};

const OPTIONS: { persona: Persona; title: string; body: string }[] = [
  { persona: 'quick', title: 'Quick student (simulated)', body: 'Made a slip. Watch the tutor confirm it, then check understanding on a new problem.' },
  { persona: 'confused', title: 'Confused student (simulated)', body: 'Holds a wrong rule. Watch three teaching approaches, then an honest handoff to a teacher.' },
];

export default function DemoPicker({ onStart, disabled }: Props) {
  const [topic, setTopic] = useState<Topic>('linear');
  const current = TOPICS.find((t) => t.id === topic)!;
  return (
    <div>
      <div role="radiogroup" aria-label="Topic" className="mb-3 flex flex-wrap gap-2">
        {TOPICS.map((t) => (
          <button
            key={t.id}
            type="button"
            role="radio"
            aria-checked={topic === t.id}
            onClick={() => setTopic(t.id)}
            className={`rounded-full border px-3 py-1.5 text-sm font-medium transition-colors ${focusRing} ${
              topic === t.id ? 'border-violet-500 bg-violet-50 text-violet-900' : 'border-slate-300 bg-white text-slate-700 hover:bg-slate-50'}`}
          >
            {(() => { const I = ICONS[t.id]; return <I aria-hidden="true" className="mr-1.5 inline h-4 w-4 -translate-y-px" />; })()}
            {t.label}
          </button>
        ))}
      </div>
      <p className="mb-4 text-sm text-slate-600">
        Both students start from the same attempt at <span className="font-medium text-slate-900"><Maths text={current.question} /></span>.
        Press “Play next” to watch the tutor work, one turn at a time.
      </p>
      <div className="grid gap-3 sm:grid-cols-2">
        {OPTIONS.map((o) => (
          <button
            key={o.persona}
            type="button"
            disabled={disabled}
            onClick={() => onStart(o.persona, topic)}
            className={`group rounded-2xl border border-dashed border-violet-300 bg-white p-4 text-left transition-colors hover:border-violet-400 hover:bg-violet-50/60 active:bg-violet-50 disabled:cursor-not-allowed disabled:opacity-50 ${focusRing}`}
          >
            <span className="flex items-center justify-between gap-2">
              <span className="font-semibold text-slate-900">{o.title}</span>
              <span aria-hidden="true" className="text-violet-500 transition-transform group-hover:translate-x-0.5">→</span>
            </span>
            <span className="mt-1 block text-sm text-slate-600">{o.body}</span>
          </button>
        ))}
      </div>
      <p className="mt-3 text-xs text-slate-500">
        Both demo students are rule-based simulations, not real students. Their replies are always marked “simulated”.
      </p>
    </div>
  );
}
