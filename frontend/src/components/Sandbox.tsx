import { useState } from 'react';
import { api } from '../services/api';
import type { SandboxResponse } from '../types';
import { btnSmall, textInput } from '../ui';
import Maths from './Maths';
import Spinner from './Spinner';
import { Balance } from './LabVisuals';

interface Props {
  sessionId: string;
  claim: string;
  claimDisplay: string;
  values: Record<string, number>;
  initial?: SandboxResponse;
  onResult?: (r: SandboxResponse) => void;     // App dispatches SANDBOX_RESULT
}

/** Test a claimed rule with your own numbers. One counterexample disproves; one match proves nothing. */
export default function Sandbox({ sessionId, claim, claimDisplay, values, initial, onResult }: Props) {
  const [vals, setVals] = useState<Record<string, string>>(
    Object.fromEntries(Object.entries(values).map(([k, v]) => [k, String(v)])));
  const [result, setResult] = useState<SandboxResponse | null>(initial ?? null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const test = async () => {
    const nums: Record<string, number> = {};
    for (const [k, v] of Object.entries(vals)) {
      const n = Number(v);
      if (v.trim() === '' || !Number.isInteger(n)) { setError(`Give a whole number for ${k}.`); return; }
      nums[k] = n;
    }
    setBusy(true); setError(null);
    try {
      const r = await api.sandbox(sessionId, claim, nums);
      setResult(r); onResult?.(r);
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally { setBusy(false); }
  };

  const isFormula = !/\b(If|then|Check)\b/.test(claimDisplay);     // some claims are written as sentences

  return (
    <div className="rounded-xl border border-indigo-200 bg-indigo-50/40 p-3">
      <p className="text-xs font-semibold uppercase tracking-wide text-indigo-800">Sandbox: test the rule</p>
      <p className="mt-1 text-sm text-slate-800">
        {isFormula ? <Maths text={claimDisplay} /> : claimDisplay}
      </p>
      <form className="mt-3 flex flex-wrap items-end gap-2" onSubmit={(e) => { e.preventDefault(); void test(); }}>
        {Object.keys(vals).map((k) => (
          <label key={k} className="flex w-20 flex-col text-xs font-semibold text-slate-600">
            {k} =
            <input type="number" inputMode="numeric" min={-999} max={999} step={1} value={vals[k]} disabled={busy}
              className={`${textInput} mt-1 px-2 py-1.5`} onChange={(e) => setVals({ ...vals, [k]: e.target.value })} />
          </label>
        ))}
        <button type="submit" className={`${btnSmall} h-[38px]`} disabled={busy}>
          {busy ? <Spinner /> : 'Test'}
        </button>
      </form>
      {error && <p role="alert" className="mt-2 text-sm text-red-700">{error}</p>}
      {result && (
        <div className="fade-in mt-3" aria-live="polite">
          <Balance left={result.left} right={result.right} />
          <div className="grid gap-2 sm:grid-cols-2">
            <div className="rounded-lg border border-slate-200 bg-white p-2.5">
              <p className="text-xs font-semibold text-slate-500">Left side</p>
              <p className="text-slate-900"><Maths text={result.left_work} /></p>
            </div>
            <div className={`rounded-lg border bg-white p-2.5 ${result.equal ? 'border-slate-200' : 'border-amber-400 ring-2 ring-amber-100'}`}>
              <p className="text-xs font-semibold text-slate-500">
                Right side {!result.equal && <span className="ml-1 rounded bg-amber-100 px-1.5 py-0.5 text-amber-900">different</span>}
              </p>
              <p className="text-slate-900"><Maths text={result.right_work} /></p>
            </div>
          </div>
          <p className={`mt-2 text-sm ${result.equal ? 'text-slate-700' : 'font-medium text-amber-900'}`}>{result.message}</p>
        </div>
      )}
    </div>
  );
}
