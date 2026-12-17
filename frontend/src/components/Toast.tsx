import { useEffect } from 'react';

interface Props { message: string | null; onDone: () => void }

/** Short success feedback. Announced politely to screen readers, gone after 2.5 s. */
export default function Toast({ message, onDone }: Props) {
  useEffect(() => {
    if (!message) return;
    const t = window.setTimeout(onDone, 2500);
    return () => window.clearTimeout(t);
  }, [message, onDone]);

  return (
    <div aria-live="polite" className="pointer-events-none fixed inset-x-0 bottom-24 z-50 flex justify-center px-4 lg:bottom-6">
      {message && (
        <div className="page-enter flex items-center gap-2.5 rounded-2xl bg-slate-900/95 px-4 py-2.5 text-sm font-medium text-white shadow-xl shadow-indigo-900/20 ring-1 ring-white/10 backdrop-blur">
          <span aria-hidden="true" className="pop-in flex h-5 w-5 items-center justify-center rounded-full bg-gradient-to-br from-emerald-400 to-teal-500 text-xs text-white">✓</span>
          {message}
        </div>
      )}
    </div>
  );
}
