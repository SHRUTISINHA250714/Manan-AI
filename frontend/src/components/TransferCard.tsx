import { useEffect, useRef, useState } from 'react';
import type { TransferResult } from '../types';
import { STEP_STATUS } from '../status';
import { btnPrimary, btnSmall, focusRing, textInput } from '../ui';
import Maths from './Maths';
import Spinner from './Spinner';

interface Props {
  problem: string;
  result: TransferResult | null;
  onSubmit: (steps: string[], confidence?: number) => void;
  disabled?: boolean;
}

interface Attempt { problem: string; steps: string[] | null }

/** A new problem of the same kind, solved one step per row. Every row is checked; the answer is never shown. */
export default function TransferCard({ problem, result, onSubmit, disabled }: Props) {
  const [rows, setRows] = useState(['', '', '']);
  const [confidence, setConfidence] = useState<number | undefined>();
  const [previous, setPrevious] = useState<Attempt | null>(null);
  const submitted = useRef<string[] | null>(null);
  const lastProblem = useRef(problem);

  useEffect(() => {                         // a new twin arrived: keep the last attempt for reference
    if (problem === lastProblem.current) return;
    setPrevious({ problem: lastProblem.current, steps: submitted.current });
    lastProblem.current = problem;
    submitted.current = null;
    setRows(['', '', '']);
    setConfidence(undefined);
  }, [problem]);

  const steps = rows.map((r) => r.trim()).filter(Boolean);
  const submit = () => { submitted.current = steps; onSubmit(steps, confidence); };

  return (
    <div className="space-y-3">
      {previous && result && (
        <div className="fade-in rounded-xl border border-amber-200 bg-amber-50/60 p-3 text-sm">
          <p className="font-semibold text-amber-900">Last attempt: <Maths text={previous.problem} /></p>
          {result.final_correct && !result.valid_steps && (
            <p className="mt-1 text-amber-900">Right answer, but every step must check out.</p>
          )}
          <ol className="mt-2 space-y-1">
            {result.statuses.map((st, i) => (
              <li key={i} className="flex flex-wrap items-center gap-2">
                <span className="text-xs font-semibold text-slate-500">Line {i + 1}</span>
                {previous.steps?.[i] && <span className="text-slate-900"><Maths text={previous.steps[i]} /></span>}
                <span className={`rounded-full border px-2 py-0.5 text-xs font-semibold ${STEP_STATUS[st].chip}`}>
                  <span aria-hidden="true">{STEP_STATUS[st].icon} </span>{STEP_STATUS[st].label(i)}
                </span>
              </li>
            ))}
          </ol>
        </div>
      )}

      <div className="rounded-xl border-2 border-indigo-200 bg-white p-3">
        <p className="text-xs font-semibold uppercase tracking-wide text-indigo-800">New problem</p>
        <p className="mt-1 text-xl text-slate-900"><Maths text={problem} /></p>
        <form className="mt-3 space-y-2" onSubmit={(e) => { e.preventDefault(); if (steps.length) submit(); }}>
          {rows.map((r, i) => (
            <div key={i} className="flex items-center gap-2">
              <label htmlFor={`transfer-${i}`} className="w-12 shrink-0 text-xs font-semibold text-slate-500">Line {i + 1}</label>
              <input id={`transfer-${i}`} className={textInput} value={r} disabled={disabled} maxLength={120} spellCheck={false}
                autoComplete="off" placeholder={i === 0 ? 'first step, e.g. expand the bracket' : ''}
                onChange={(e) => setRows(rows.map((x, j) => (j === i ? e.target.value : x)))} />
            </div>
          ))}
          <button type="button" className={btnSmall} disabled={disabled || rows.length >= 15}
            onClick={() => setRows([...rows, ''])}>+ Add line</button>

          <fieldset className="pt-2">
            <legend className="text-xs font-semibold text-slate-600">How sure are you? (optional)</legend>
            <div className="mt-1 flex gap-1.5">
              {[1, 2, 3, 4, 5].map((n) => (
                <button key={n} type="button" aria-pressed={confidence === n} disabled={disabled}
                  onClick={() => setConfidence(confidence === n ? undefined : n)}
                  className={`h-9 w-9 rounded-lg border text-sm font-semibold transition-colors ${focusRing} ${
                    confidence === n ? 'border-indigo-600 bg-indigo-600 text-white' : 'border-slate-300 bg-white text-slate-700 hover:bg-slate-50'}`}>
                  {n}
                </button>
              ))}
            </div>
          </fieldset>

          <button type="submit" className={`${btnPrimary} w-full sm:w-auto`} disabled={disabled || steps.length === 0}>
            {disabled ? <Spinner label="Checking…" /> : 'Check my working'}
          </button>
          <p className="text-xs text-slate-500">Every line must follow from the one before. A right answer from a wrong step does not count yet.</p>
        </form>
      </div>
    </div>
  );
}
