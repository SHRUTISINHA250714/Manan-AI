import type { Persona } from '../types';
import { focusRing } from '../ui';
import Spinner from './Spinner';

interface Props { persona: Persona; onPlayNext: () => void; disabled: boolean; loading?: boolean }

/** Drives a simulated student one turn at a time. */
export default function DemoControls({ persona, onPlayNext, disabled, loading }: Props) {
  return (
    <div className="flex flex-wrap items-center gap-2 rounded-xl border border-dashed border-violet-300 bg-violet-50 p-2">
      <span className="px-1 text-xs font-semibold text-violet-800">
        Simulated student: {persona === 'quick' ? 'Quick' : 'Confused'}
      </span>
      <button type="button" onClick={onPlayNext} disabled={disabled}
        className={`ml-auto inline-flex items-center gap-2 rounded-lg bg-violet-600 px-3 py-2 text-sm font-semibold text-white shadow-sm transition-colors hover:bg-violet-700 active:bg-violet-800 disabled:cursor-not-allowed disabled:opacity-50 ${focusRing}`}>
        {loading ? <Spinner label="Playing…" /> : <>Play next (simulated student) <span aria-hidden="true">→</span></>}
      </button>
    </div>
  );
}
