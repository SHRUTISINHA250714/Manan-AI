import { useEffect, useState } from 'react';
import type { Step } from '../types';
import { btnPrimary, btnSecondary, btnSmall, card, sectionLabel, textInput } from '../ui';
import Maths from './Maths';
import { Plus, Trash2 } from 'lucide-react';
import Spinner from './Spinner';
import TutorAvatar from './TutorAvatar';
import PhotoCrop from './PhotoCrop';

interface Props {
  question: string;
  steps: Step[];
  questionMismatch: boolean;
  photo?: string | null;           // the processed attempt photo, to show each line next to what was read
  serverMessage?: string;          // the server's reply when it kept the session in 'confirm'
  loading: boolean;
  onConfirm: (lines: string[], question: string) => void;
  onBack: () => void;
}

interface Row { key: number; text: string; orig: Step | null }

let nextKey = 1;

/** Vision often returns 'Solve: 2(x + 3) = 14'. The server only reads maths, so drop the instruction word;
 *  otherwise the question cannot be parsed and its answer would not be protected by the leak guard. */
export function cleanQuestion(q: string): string {
  // 'Solve: 2(x + 3) = 14' -> '2(x + 3) = 14'. Sentences ('Find the 10th term of ...') are kept whole:
  // the backend recognises the topic from the words.
  const rest = q.replace(/^\s*(solve|find|simplify|evaluate)(\s+for)?(\s+x)?\s*[:.,-]?\s*/i, '').trim();
  return /[A-Za-z]{3,}/.test(rest.replace(/\b(sqrt|sin|cos|tan)\b/g, '')) ? q.trim() : rest;
}

export default function TranscriptConfirm({ question, steps, questionMismatch, photo, serverMessage, loading, onConfirm, onBack }: Props) {
  const [q, setQ] = useState(cleanQuestion(question));
  const [rows, setRows] = useState<Row[]>([]);
  const [askBack, setAskBack] = useState(false);
  const [showPhoto, setShowPhoto] = useState(false);

  const stepsKey = steps.map((s) => s.text).join('\n');
  useEffect(() => {
    setQ(cleanQuestion(question));
    setRows(steps.map((s) => ({ key: nextKey++, text: s.text, orig: s })));
  }, [question, stepsKey]);                          // eslint-disable-line react-hooks/exhaustive-deps

  const edit = (key: number, text: string) => setRows((rs) => rs.map((r) => (r.key === key ? { ...r, text } : r)));
  const remove = (key: number) => setRows((rs) => rs.filter((r) => r.key !== key));
  const add = () => setRows((rs) => [...rs, { key: nextKey++, text: '', orig: null }]);
  const lines = rows.map((r) => r.text.trim()).filter(Boolean);

  return (
    <div className="stagger mx-auto w-full max-w-3xl space-y-5">
      <div className="flex items-start gap-3">
        <TutorAvatar size={56} mood={rows.some((r) => r.orig && r.orig.confidence < 0.8) ? 'curious' : 'happy'} />
        <p className="relative mt-1 rounded-2xl rounded-tl-sm border border-indigo-100 bg-white px-4 py-3 text-sm text-slate-700 shadow-sm">
          Here is what I read. {rows.some((r) => r.orig && r.orig.confidence < 0.8)
            ? 'I was not sure about the lines marked in amber, so please check those first.'
            : 'Please check every line. If something is wrong, fix it before I check your working.'}
        </p>
      </div>
      {serverMessage && (
        <div role="alert" className="fade-in rounded-xl border border-amber-300 bg-amber-50 px-4 py-3 text-sm text-amber-900">
          {serverMessage}
        </div>
      )}

      <section className={`${card} p-4 sm:p-5`}>
        <label htmlFor="question-input" className={sectionLabel}>The question</label>
        <input id="question-input" className={`${textInput} mt-2 ${questionMismatch ? 'border-amber-400 ring-2 ring-amber-200' : ''}`}
          value={q} onChange={(e) => setQ(e.target.value)} disabled={loading} maxLength={120} spellCheck={false} />
      </section>

      <section className={`${card} p-4 sm:p-5`} aria-labelledby="lines-heading">
        <div className="mb-3 flex items-baseline justify-between gap-2">
          <h2 id="lines-heading" className={sectionLabel}>Your working, line by line</h2>
          <span className="text-xs text-slate-500">% = how sure I am I read it right</span>
        </div>
        <ol className="space-y-3">
          {rows.map((r, i) => {
            const unchanged = r.orig !== null && r.text === r.orig.text;
            const low = unchanged && r.orig!.confidence < 0.8;
            const mismatchHere = questionMismatch && i === 0;
            const box = r.orig?.box;
            const alt = unchanged ? r.orig!.alt : '';
            return (
              <li key={r.key} className={`fade-in rounded-2xl border p-3 transition-all duration-200 hover:shadow-sm ${
                low || mismatchHere ? 'border-amber-300 bg-amber-50/60' : 'border-slate-200 bg-white hover:border-indigo-200'}`}>
                <div className="flex items-center gap-2">
                  <span aria-hidden="true" className={`flex h-7 w-7 shrink-0 items-center justify-center rounded-full text-xs font-bold ${
                    low || mismatchHere ? 'bg-amber-100 text-amber-800' : 'bg-indigo-50 text-indigo-700'}`}>{i + 1}</span>
                  <label htmlFor={`line-${r.key}`} className="sr-only">Line {i + 1}</label>
                  <input id={`line-${r.key}`} className={textInput} value={r.text} disabled={loading} maxLength={120}
                    spellCheck={false} autoComplete="off" onChange={(e) => edit(r.key, e.target.value)} />
                  <button type="button" className={`${btnSmall} shrink-0`} disabled={loading || rows.length <= 1}
                    onClick={() => remove(r.key)} aria-label={`Remove line ${i + 1}`}><Trash2 aria-hidden="true" className="h-3.5 w-3.5" /></button>
                </div>
                <div className="mt-2 flex flex-wrap items-center gap-2 pl-9 text-sm">
                  {unchanged ? (
                    <span className={`inline-flex items-center gap-1.5 rounded-full border px-2 py-0.5 text-xs font-semibold ${
                      low ? 'border-amber-300 bg-amber-100 text-amber-900' : 'border-slate-200 bg-slate-50 text-slate-600'}`}>
                      <span aria-hidden="true" className="h-1.5 w-10 overflow-hidden rounded-full bg-slate-200">
                        <span className={`block h-full rounded-full ${low ? 'bg-amber-500' : 'bg-emerald-500'}`} style={{ width: `${Math.round(r.orig!.confidence * 100)}%` }} />
                      </span>
                      {Math.round(r.orig!.confidence * 100)}%{low && ' · please check'}
                    </span>
                  ) : (
                    <span className="rounded-full border border-indigo-200 bg-indigo-50 px-2 py-0.5 text-xs font-semibold text-indigo-800">
                      {r.orig ? 'edited' : 'new line'}
                    </span>
                  )}
                  <span className="min-w-0 text-slate-800">
                    {r.text.trim()
                      ? (unchanged && r.orig!.latex ? <Maths text={r.text} latex={r.orig!.latex} /> : <span className="font-mono">{r.text}</span>)
                      : <span className="text-slate-400">empty line</span>}
                  </span>
                  {mismatchHere && <span className="text-xs font-medium text-amber-900">Does this match the question?</span>}
                </div>
                {photo && box && (
                  <div className="mt-2 flex flex-wrap items-center gap-2 pl-9 text-xs text-slate-500">
                    <span>Your page:</span>
                    <PhotoCrop url={photo} box={box} label={`Your handwriting for line ${i + 1}`} />
                  </div>
                )}
                {alt && (
                  <div className="mt-2 flex flex-wrap items-center gap-2 pl-9 text-xs text-amber-900" data-role="alt-reading">
                    <span>I also read it as <span className="font-mono text-sm text-slate-900">{alt}</span></span>
                    <button type="button" className={btnSmall} disabled={loading} onClick={() => edit(r.key, alt)}>Use this</button>
                  </div>
                )}
              </li>
            );
          })}
        </ol>
        {photo && (
          <div className="mt-3">
            <button type="button" className={btnSmall} aria-expanded={showPhoto} onClick={() => setShowPhoto(!showPhoto)}>
              {showPhoto ? 'Hide my photo' : 'Show my whole photo'}
            </button>
            <div className="expand-panel" data-open={showPhoto}>
              <div>{showPhoto && <img src={photo} alt="Your working, as sent for reading" className="mt-2 max-h-96 w-full rounded-xl border border-slate-200 object-contain" />}</div>
            </div>
          </div>
        )}
        <button type="button" className={`${btnSmall} mt-3`} onClick={add} disabled={loading || rows.length >= 20}>
          <Plus aria-hidden="true" className="h-3.5 w-3.5" /> Add line
        </button>
        <p className="mt-3 text-xs text-slate-500">
          Type maths like <span className="font-mono">2(x+3)=14</span>, <span className="font-mono">a10 = 3 + 9*4</span> or <span className="font-mono">sqrt(9 + 16)</span>.
        </p>
      </section>

      <div className="flex flex-col-reverse gap-3 sm:flex-row sm:items-center sm:justify-between">
        {!askBack ? (
          <button type="button" className={btnSecondary} onClick={() => setAskBack(true)} disabled={loading}>
            <span aria-hidden="true">←</span> Back
          </button>
        ) : (
          <div role="group" aria-label="Discard transcription" className="fade-in flex flex-wrap items-center gap-2 text-sm text-slate-700">
            <span>Discard this transcription?</span>
            <button type="button" className={btnSmall} onClick={onBack}>Discard</button>
            <button type="button" className={btnSmall} onClick={() => setAskBack(false)}>Keep</button>
          </div>
        )}
        <button type="button" className={btnPrimary} disabled={loading || lines.length === 0}
          onClick={() => onConfirm(lines, q.trim())}>
          {loading ? <Spinner label="Checking…" /> : <>Confirm steps <span aria-hidden="true">→</span></>}
        </button>
      </div>
    </div>
  );
}
