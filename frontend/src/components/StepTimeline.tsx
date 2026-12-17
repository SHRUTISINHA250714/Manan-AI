import type { Step, StepStatus } from '../types';
import { STEP_STATUS } from '../status';
import { ListChecks } from 'lucide-react';
import { focusRing, sectionLabel } from '../ui';
import Maths from './Maths';

interface Props {
  steps: Step[];
  firstError: number | null;
  selected: number | null;
  onSelect: (idx: number | null) => void;
}

/** Reasoning Replay verdict for "line i -> line i+1". Words only: never the corrected line. */
function verdict(status: StepStatus, prevLine: number): string {
  switch (status) {
    case 'correct': return 'Keeps the same solution. This step is fine.';
    case 'first_error': return 'Changes the solution. Check this step: this is where the thinking changes.';
    case 'later_error': return 'Changes the solution again, separately from the first change. Check this step too.';
    case 'consequential': return `Follows correctly from line ${prevLine}, but line ${prevLine} already carried the earlier change.`;
    case 'uncertain': return 'MANAN could not read this line, so it was not checked.';
    case 'unsupported': return 'Uses a step MANAN cannot check yet (for example, dividing by an expression with x).';
  }
}

export default function StepTimeline({ steps, firstError, selected, onSelect }: Props) {
  return (
    <div>
      <div className="mb-3 flex items-baseline justify-between gap-2">
        <h2 className={`${sectionLabel} flex items-center gap-1.5`}><ListChecks aria-hidden="true" className="h-4 w-4 text-indigo-500" />Your steps</h2>
        {firstError !== null && <span className="text-xs text-slate-500">Tap a step to replay it</span>}
      </div>
      {/* A pipeline: reasoning flows down from line to line and stops at a valve on the first line that changes the solution. */}
      <ol className="stagger relative space-y-2.5">
        {steps.map((s, i) => {
          const st = STEP_STATUS[s.status];
          const open = selected === i;
          return (
            <li key={s.idx} className="relative pl-6">
              {i < steps.length - 1 && (
                <span aria-hidden="true" className={`absolute -bottom-2.5 left-[0.55rem] top-6 w-[3px] rounded-full ${
                  firstError === null || i < firstError ? 'pipe-flow' : 'bg-slate-200'}`} />
              )}
              {i === firstError && (
                <span aria-hidden="true" className="valve absolute -left-[0.2rem] top-[0.65rem] z-0 h-7 w-7 rounded-full border-2 border-amber-400/70" />
              )}
              <span aria-hidden="true" className={`absolute left-0 top-4 z-10 flex h-5 w-5 items-center justify-center rounded-full border-2 border-white text-[10px] font-bold text-white shadow ${
                s.status === 'correct' ? 'bg-emerald-500' : s.status === 'first_error' ? 'bg-amber-500 ping-ring' : s.status === 'later_error' ? 'bg-orange-500'
                  : s.status === 'unsupported' ? 'bg-violet-500' : 'bg-slate-400'}`}>{st.icon}</span>
              <button
                type="button"
                aria-expanded={open}
                aria-controls={`replay-${i}`}
                onClick={() => onSelect(open ? null : i)}
                className={`w-full rounded-xl border border-l-4 bg-white px-3 py-2.5 text-left shadow-sm transition-all duration-200 hover:-translate-y-px hover:shadow-md ${st.accent} ${
                  open ? 'border-indigo-300 ring-2 ring-indigo-200' : 'border-slate-200'} ${focusRing}`}
              >
                <span className="flex items-center gap-2">
                  <span className="w-5 shrink-0 text-sm font-semibold text-slate-400">{i + 1}</span>
                  <span className="min-w-0 flex-1 text-slate-900"><Maths text={s.text} latex={s.latex} /></span>
                </span>
                <span className={`ml-7 mt-1.5 inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-xs font-semibold ${st.chip}`}>
                  <span aria-hidden="true">{st.icon}</span>{st.label(i)}
                </span>
              </button>
              <div id={`replay-${i}`} className="expand-panel" data-open={open}>
                <div>
                  <div className="mx-1 mt-1 rounded-b-xl border border-t-0 border-slate-200 bg-slate-50 px-3 py-3 text-sm text-slate-700">
                    {i === 0 ? (
                      <p>Line 1 is where you started. Every other line is checked against the line above it.</p>
                    ) : (
                      <>
                        <p className="mb-1 text-xs font-semibold text-slate-500">Line {i} → Line {i + 1}</p>
                        <p className="flex flex-wrap items-center gap-2 text-slate-900">
                          <Maths text={steps[i - 1].text} latex={steps[i - 1].latex} />
                          <span aria-hidden="true" className="text-slate-400">→</span>
                          <Maths text={s.text} latex={s.latex} />
                        </p>
                        <p className="mt-2">{verdict(s.status, i)}</p>
                      </>
                    )}
                  </div>
                </div>
              </div>
            </li>
          );
        })}
      </ol>
    </div>
  );
}
