import type { Persona } from '../types';
import { focusRing } from '../ui';

interface Props { onStart: (persona: Persona) => void; disabled?: boolean }

const OPTIONS: { persona: Persona; title: string; body: string }[] = [
  { persona: 'quick', title: 'Quick student (simulated)', body: 'Made a slip. Watch the tutor confirm it, then check understanding on a new problem.' },
  { persona: 'confused', title: 'Confused student (simulated)', body: 'Holds a wrong rule. Watch three teaching approaches, then an honest handoff to a teacher.' },
];

export default function DemoPicker({ onStart, disabled }: Props) {
  return (
    <div>
      <div className="grid gap-3 sm:grid-cols-2">
        {OPTIONS.map((o) => (
          <button
            key={o.persona}
            type="button"
            disabled={disabled}
            onClick={() => onStart(o.persona)}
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
