import { useState, type ReactNode } from 'react';
import type { Persona } from '../types';
import { btnGhost, btnSmall } from '../ui';
import TutorAvatar from './TutorAvatar';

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
    <header className="sticky top-0 z-40 border-b border-slate-200/70 bg-white/75 px-4 shadow-[0_1px_0_rgb(255_255_255/.6),0_8px_24px_-20px_rgb(79_70_229/.35)] backdrop-blur-xl sm:px-6">
      <div className="mx-auto flex w-full max-w-6xl flex-wrap items-center gap-3 py-3">
        <div className="flex min-w-0 flex-1 items-center gap-2.5">
          <TutorAvatar size={40} still />
          <div className="min-w-0">
            <p className="flex items-center gap-2 whitespace-nowrap text-base font-bold tracking-tight text-slate-900">
              MANAN <span className="bg-gradient-to-r from-indigo-600 to-violet-600 bg-clip-text text-transparent">AI</span>
              <span className="hidden rounded-full border border-indigo-200 bg-indigo-50 px-2 py-px text-[10px] font-semibold uppercase tracking-wider text-indigo-700 md:inline">Class 10 maths</span>
            </p>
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
