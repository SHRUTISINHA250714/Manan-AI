import { useState } from 'react';
import { Equal, Grid3x3, IndianRupee, BookOpenText, ListOrdered, Superscript, Triangle, Turtle, Zap, type LucideIcon } from 'lucide-react';
import type { Persona, Topic } from '../types';
import { focusRing } from '../ui';
import Maths from './Maths';

interface Props {
  onStart: (persona: Persona, topic: Topic) => void;
  disabled?: boolean;
  topic?: Topic;                       // controlled from the home page's topic cards
  onTopic?: (t: Topic) => void;
}

export const TOPICS: { id: Topic; label: string; title: string; question: string; Icon: LucideIcon }[] = [
  { id: 'linear', label: 'Linear', title: 'Linear equations', question: '2(x + 3) = 14', Icon: Equal },
  { id: 'quadratic', label: 'Quadratics', title: 'Quadratic equations', question: 'x^2 - 5x + 6 = 0', Icon: Superscript },
  { id: 'ap', label: 'AP', title: 'Arithmetic progressions', question: 'Find the 10th term of the AP 3, 7, 11, ...', Icon: ListOrdered },
  { id: 'coord', label: 'Coordinates', title: 'Coordinate geometry', question: 'Find the distance between (2, 3) and (5, 7)', Icon: Grid3x3 },
  { id: 'trig', label: 'Trigonometry', title: 'Trigonometric values', question: '2 sin 30 + tan 60 cos 30', Icon: Triangle },
  { id: 'interest', label: 'Interest (logic errors)', title: 'Simple & compound interest', question: 'Find the compound interest on ₹8000 for 2 years at 10% p.a.', Icon: IndianRupee },
  { id: 'word', label: 'Word problems (setup)', title: 'Word problems: forming the equation', question: 'A rectangle\'s length is 3 m more than its breadth; its area is 40 m². Find both.', Icon: BookOpenText },
];

const OPTIONS: { persona: Persona; title: string; body: string; Icon: LucideIcon; tone: string }[] = [
  { persona: 'quick', title: 'Quick student (simulated)', Icon: Zap, tone: 'from-emerald-500 to-teal-500',
    body: 'Made a slip. Watch the tutor confirm it, then check understanding on a new problem.' },
  { persona: 'confused', title: 'Confused student (simulated)', Icon: Turtle, tone: 'from-violet-500 to-fuchsia-500',
    body: 'Holds a wrong rule. Watch three teaching approaches, then an honest handoff to a teacher.' },
];

export default function DemoPicker({ onStart, disabled, topic: controlled, onTopic }: Props) {
  const [own, setOwn] = useState<Topic>('linear');
  const topic = controlled ?? own;
  const setTopic = onTopic ?? setOwn;
  const current = TOPICS.find((t) => t.id === topic)!;
  return (
    <div>
      <div role="radiogroup" aria-label="Topic" className="mb-4 flex flex-wrap gap-2">
        {TOPICS.map((t) => (
          <button
            key={t.id}
            type="button"
            role="radio"
            aria-checked={topic === t.id}
            onClick={() => setTopic(t.id)}
            className={`inline-flex items-center gap-1.5 rounded-full border px-3.5 py-1.5 text-sm font-medium transition-all duration-200 ${focusRing} ${
              topic === t.id
                ? 'border-transparent bg-gradient-to-r from-indigo-600 to-violet-600 text-white shadow-md shadow-indigo-500/25'
                : 'border-slate-300 bg-white text-slate-700 hover:-translate-y-0.5 hover:border-indigo-300 hover:text-indigo-700'}`}
          >
            <t.Icon aria-hidden="true" className="h-4 w-4" />
            {t.label}
          </button>
        ))}
      </div>
      <p key={topic} className="fade-in mb-5 rounded-xl border border-indigo-100 bg-indigo-50/60 px-4 py-3 text-sm text-slate-700">
        Both students start from the same attempt at <span className="font-medium text-slate-900"><Maths text={current.question} /></span>.
        Press “Play next” to watch the tutor work, one turn at a time.
      </p>
      <div className="grid gap-4 sm:grid-cols-2">
        {OPTIONS.map((o) => (
          <button
            key={o.persona}
            type="button"
            disabled={disabled}
            onClick={() => onStart(o.persona, topic)}
            className={`group flex items-start gap-3 rounded-2xl border border-dashed border-violet-300 bg-white p-4 text-left transition-all duration-200 hover:-translate-y-1 hover:border-violet-400 hover:shadow-[0_18px_40px_-20px_rgb(124_58_237/0.5)] active:scale-[0.99] disabled:cursor-not-allowed disabled:opacity-50 ${focusRing}`}
          >
            <span aria-hidden="true" className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br ${o.tone} text-white shadow-md`}>
              <o.Icon className="h-5 w-5" />
            </span>
            <span className="min-w-0 flex-1">
              <span className="flex items-center justify-between gap-2">
                <span className="font-semibold text-slate-900">{o.title}</span>
                <span aria-hidden="true" className="text-violet-500 transition-transform group-hover:translate-x-1">→</span>
              </span>
              <span className="mt-1 block text-sm text-slate-600">{o.body}</span>
            </span>
          </button>
        ))}
      </div>
      <p className="mt-4 text-xs text-slate-500">
        Both demo students are rule-based simulations, not real students. Their replies are always marked “simulated”.
      </p>
    </div>
  );
}
