import type { Persona } from '../types';
import { focusRing } from '../ui';
import Spinner from './Spinner';

interface Props { persona: Persona; onPlayNext: () => void; disabled: boolean; loading?: boolean }

/** Drives a simulated student one turn at a time. */
export default function DemoControls({ persona, onPlayNext, disabled, loading }: Props) {
  return (
    <div className="flex flex-wrap items-center gap-2 rounded-2xl border border-dashed border-violet-300 bg-gradient-to-r from-violet-50 to-fuchsia-50/60 p-2">
      <span className="flex items-center gap-1.5 px-1 text-xs font-semibold text-violet-800">
        <span aria-hidden="true" className="h-2 w-2 animate-pulse rounded-full bg-violet-500" />
        Simulated student: {persona === 'quick' ? 'Quick' : 'Confused'}
      </span>
      <button type="button" onClick={onPlayNext} disabled={disabled}
        className={`btn-shine ml-auto inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-violet-600 to-fuchsia-600 px-3.5 py-2 text-sm font-semibold text-white shadow-md shadow-violet-500/25 transition-all hover:-translate-y-0.5 hover:shadow-lg active:scale-[0.98] disabled:cursor-not-allowed disabled:opacity-50 disabled:translate-y-0 ${focusRing}`}>
        {loading ? <Spinner label="Playing…" /> : <>Play next (simulated student) <span aria-hidden="true">→</span></>}
      </button>
    </div>
  );
}
