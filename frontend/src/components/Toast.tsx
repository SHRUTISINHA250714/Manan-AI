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
        <div className="fade-in flex items-center gap-2 rounded-xl bg-slate-900 px-4 py-2.5 text-sm font-medium text-white shadow-lg">
          <span aria-hidden="true" className="text-emerald-400">✓</span>
          {message}
        </div>
      )}
    </div>
  );
}
