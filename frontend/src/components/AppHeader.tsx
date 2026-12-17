import { useState, type ReactNode } from 'react';
import type { Persona } from '../types';
import { btnGhost, btnSmall } from '../ui';

interface Props {
  persona: Persona | null;
  canRestart: boolean;
  confirmRestart: boolean;     // ask first when there is work in progress
  onRestart: () => void;
  children?: ReactNode;        // the progress indicator
}

export default function AppHeader({ persona, canRestart, confirmRestart, onRestart, children }: Props) {
  const [asking, setAsking] = useState(false);
  const restart = () => { setAsking(false); onRestart(); };

  return (
    <header className="border-b border-slate-200 bg-white px-4 sm:px-6">
      <div className="mx-auto flex w-full max-w-6xl flex-wrap items-center gap-3 py-3">
        <div className="flex min-w-0 flex-1 items-center gap-2.5">
          <span aria-hidden="true" className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-indigo-600 text-lg font-bold text-white">M</span>
          <div className="min-w-0">
            <p className="whitespace-nowrap text-base font-bold tracking-tight text-slate-900">MANAN AI</p>
            <p className="hidden truncate text-xs text-slate-500 sm:block">Understand the thinking behind every answer</p>
          </div>
        </div>
        {persona && (
          <span className="hidden rounded-full border border-dashed sm:inline-block border-violet-300 bg-violet-50 px-3 py-1 text-xs font-semibold text-violet-800">
            Simulated student: {persona === 'quick' ? 'Quick' : 'Confused'}
          </span>
        )}
        {canRestart && !asking && (
          <button type="button" className={btnGhost} onClick={() => (confirmRestart ? setAsking(true) : restart())}>
            <span aria-hidden="true">↺</span> Start again
          </button>
        )}
        {asking && (
          <div role="group" aria-label="Confirm start again" className="fade-in flex flex-wrap items-center gap-2 rounded-xl border border-amber-200 bg-amber-50 px-3 py-1.5 text-sm text-amber-900">
            <span>Leave this session?</span>
            <button type="button" className={btnSmall} onClick={restart}>Yes, start again</button>
            <button type="button" className={btnSmall} onClick={() => setAsking(false)}>Stay</button>
          </div>
        )}
      </div>
      {children}
    </header>
  );
}
