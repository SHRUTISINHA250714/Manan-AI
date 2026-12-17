import { useState } from 'react';
import { btnSmall } from '../ui';

export default function TeacherNote({ note }: { note: string }) {
  const [copied, setCopied] = useState(false);
  const [failed, setFailed] = useState(false);

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(note);
      setCopied(true); setFailed(false);
      window.setTimeout(() => setCopied(false), 2000);
    } catch {
      setFailed(true);
    }
  };

  return (
    <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
      <div className="flex items-center justify-between gap-2 border-b border-slate-200 bg-gradient-to-r from-slate-50 to-indigo-50/60 px-4 py-2.5">
        <p className="flex items-center gap-2 text-sm font-semibold text-slate-900">
          <span aria-hidden="true" className="flex h-6 w-6 items-center justify-center rounded-md bg-slate-900 text-xs text-white">✎</span>
          Note for the teacher
        </p>
        <button type="button" className={btnSmall} onClick={copy} aria-live="polite">
          {copied ? '✓ Copied' : 'Copy'}
        </button>
      </div>
      <pre className="thin-scroll max-h-[28rem] overflow-auto whitespace-pre-wrap break-words bg-slate-50/60 px-4 py-3 font-mono text-xs leading-relaxed text-slate-800">{note}</pre>
      {failed && <p role="alert" className="px-3 pb-3 text-xs text-red-700">Copy is blocked in this browser. Select the text above and copy it by hand.</p>}
    </div>
  );
}
