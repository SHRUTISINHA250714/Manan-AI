import { FlaskConical } from 'lucide-react';
import type { Experiment } from '../types';

/** The probe the student just answered, shown as a lab result: each explanation's prediction, then which one the
 *  student's answer matched. It only ever arrives AFTER the answer, so it gives nothing away. */
export default function ExperimentCard({ e }: { e: Experiment }) {
  const hit = e.results.some((r) => r.match);
  return (
    <div className="experiment pop-in ml-0 rounded-2xl border border-teal-200 bg-gradient-to-br from-teal-50/90 to-cyan-50/60 p-3.5 shadow-sm sm:ml-9"
      data-role="experiment" aria-label={`Experiment ${e.n} result`}>
      <div className="flex items-center gap-2">
        <span aria-hidden="true" className="relative flex h-7 w-7 items-center justify-center rounded-lg bg-white text-teal-600 shadow-sm ring-1 ring-teal-100">
          <FlaskConical className="h-4 w-4" />
          <span className="exp-bubble left-2" /><span className="exp-bubble left-3.5 [animation-delay:.5s]" />
        </span>
        <p className="text-xs font-semibold uppercase tracking-wider text-teal-800">Experiment {e.n} · result</p>
        <span className="ml-auto rounded-full bg-white/80 px-2 py-0.5 font-mono text-xs text-slate-700 ring-1 ring-teal-100">your answer: {e.reply || '—'}</span>
      </div>
      <ul className="mt-2.5 space-y-1.5">
        {e.results.map((r, i) => (
          <li key={r.id} className="exp-row flex items-center gap-2 text-sm" style={{ animationDelay: `${150 + i * 180}ms` }}>
            <span className={`flex h-5 w-5 shrink-0 items-center justify-center rounded-full text-[11px] font-bold ${
              r.match ? 'exp-match bg-emerald-500 text-white' : 'bg-slate-200 text-slate-500'}`} style={{ animationDelay: `${450 + i * 180}ms` }}>
              {r.match ? '✓' : '×'}
            </span>
            <span className={`min-w-0 flex-1 truncate ${r.match ? 'font-medium text-slate-900' : 'text-slate-500'}`} title={r.label}>{r.label}</span>
            <span className={`shrink-0 font-mono text-xs ${r.match ? 'text-emerald-700' : 'text-slate-400'}`}>predicted {r.predicted}</span>
          </li>
        ))}
      </ul>
      <p className="mt-2 text-xs text-teal-900/80">
        {hit ? 'Your answer matched the highlighted prediction, so the evidence moved towards it.'
          : 'Your answer matched none of the predictions, so none of them gained evidence.'}
      </p>
    </div>
  );
}
