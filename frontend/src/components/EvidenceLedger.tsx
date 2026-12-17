import { useState } from 'react';
import type { Hypothesis } from '../types';
import { ERROR_TYPE, HYP_STATE, struggleWord } from '../status';
import { sectionLabel } from '../ui';

interface Props { ledger: Hypothesis[]; ledgerNote: string; struggle?: number }

function EvidenceList({ items, sign }: { items: string[]; sign: '+' | '−' }) {
  const [all, setAll] = useState(false);
  if (!items.length) return null;
  const shown = all ? items : items.slice(0, 2);
  return (
    <ul className="mt-2 space-y-1 text-sm">
      {shown.map((t, i) => (
        <li key={i} className="flex gap-2">
          <span aria-hidden="true" className={`font-bold ${sign === '+' ? 'text-emerald-600' : 'text-amber-600'}`}>{sign}</span>
          <span className="min-w-0 text-slate-700">
            <span className="sr-only">{sign === '+' ? 'Supports: ' : 'Weakens: '}</span>{t}
          </span>
        </li>
      ))}
      {items.length > 2 && (
        <li>
          <button type="button" className="ml-4 text-xs font-semibold text-indigo-700 hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500 rounded"
            onClick={() => setAll(!all)}>
            {all ? 'Show less' : `Show all ${items.length}`}
          </button>
        </li>
      )}
    </ul>
  );
}

/** Competing explanations for the first changed line. Words only, never a probability. */
export default function EvidenceLedger({ ledger, ledgerNote, struggle }: Props) {
  return (
    <div>
      <h2 className={`${sectionLabel} mb-1`}>Evidence ledger</h2>
      <p className="mb-3 text-xs text-slate-500">Possible explanations, tested one question at a time.</p>
      {ledgerNote === 'no known pattern' && (
        <p className="mb-3 rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-sm text-slate-700">
          <span className="font-semibold">No known pattern.</span> This line does not match any of the seven wrong rules MANAN knows.
        </p>
      )}
      {ledger.length === 0 ? (
        <p className="text-sm text-slate-500">No explanations yet. They appear once a step needs checking.</p>
      ) : (
        <ul className="space-y-3">
          {ledger.map((h) => {
            const s = HYP_STATE[h.state];
            return (
              <li key={h.id} className="rounded-xl border border-slate-200 bg-white p-3 transition-colors">
                <div className="flex flex-wrap items-start justify-between gap-2">
                  <p className="min-w-0 flex-1 text-sm font-semibold text-slate-900">{h.label}</p>
                  <span className={`shrink-0 rounded-full border px-2 py-0.5 text-xs font-semibold transition-colors duration-300 ${s.chip}`}>{s.label}</span>
                </div>
                <p className="mt-1 text-xs text-slate-500">
                  {h.error_type && ERROR_TYPE[h.error_type] && (
                    <span title={ERROR_TYPE[h.error_type].hint} className={`mr-1.5 inline-block rounded-full border px-1.5 py-px text-[11px] font-semibold ${ERROR_TYPE[h.error_type].chip}`}>
                      {ERROR_TYPE[h.error_type].label}
                    </span>
                  )}
                  {h.source === 'bug_match' ? 'Matched rule' : 'Baseline explanation'} · uncertainty {h.uncertainty}
                </p>
                <EvidenceList items={h.supports} sign="+" />
                <EvidenceList items={h.weakens} sign="−" />
              </li>
            );
          })}
        </ul>
      )}
      <div className="mt-4 space-y-1 border-t border-slate-200 pt-3 text-xs text-slate-500">
        {struggle !== undefined && <p>Struggle so far: <span className="font-semibold text-slate-700">{struggleWord(struggle)}</span></p>}
        <p>Hypotheses are provisional.</p>
      </div>
    </div>
  );
}
