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
    <div className="rounded-xl border border-slate-200 bg-slate-50">
      <div className="flex items-center justify-between gap-2 border-b border-slate-200 px-3 py-2">
        <p className="text-sm font-semibold text-slate-900">Note for the teacher</p>
        <button type="button" className={btnSmall} onClick={copy} aria-live="polite">
          {copied ? '✓ Copied' : 'Copy'}
        </button>
      </div>
      <pre className="max-h-[28rem] overflow-auto whitespace-pre-wrap break-words px-3 py-3 font-mono text-xs leading-relaxed text-slate-800">{note}</pre>
      {failed && <p role="alert" className="px-3 pb-3 text-xs text-red-700">Copy is blocked in this browser. Select the text above and copy it by hand.</p>}
    </div>
  );
}
