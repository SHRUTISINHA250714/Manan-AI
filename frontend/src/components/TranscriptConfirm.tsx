import { useEffect, useState } from 'react';
import type { Step } from '../types';
import { btnPrimary, btnSecondary, btnSmall, card, sectionLabel, textInput } from '../ui';
import Maths from './Maths';
import Spinner from './Spinner';

interface Props {
  question: string;
  steps: Step[];
  questionMismatch: boolean;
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

export default function TranscriptConfirm({ question, steps, questionMismatch, serverMessage, loading, onConfirm, onBack }: Props) {
  const [q, setQ] = useState(cleanQuestion(question));
  const [rows, setRows] = useState<Row[]>([]);
  const [askBack, setAskBack] = useState(false);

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
    <div className="mx-auto w-full max-w-3xl space-y-5">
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
            return (
              <li key={r.key} className={`fade-in rounded-xl border p-3 transition-colors ${
                low || mismatchHere ? 'border-amber-300 bg-amber-50/60' : 'border-slate-200 bg-white'}`}>
                <div className="flex items-center gap-2">
                  <span className="w-6 shrink-0 text-right text-sm font-semibold text-slate-500">{i + 1}</span>
                  <label htmlFor={`line-${r.key}`} className="sr-only">Line {i + 1}</label>
                  <input id={`line-${r.key}`} className={textInput} value={r.text} disabled={loading} maxLength={120}
                    spellCheck={false} autoComplete="off" onChange={(e) => edit(r.key, e.target.value)} />
                  <button type="button" className={`${btnSmall} shrink-0`} disabled={loading || rows.length <= 1}
                    onClick={() => remove(r.key)} aria-label={`Remove line ${i + 1}`}>✕</button>
                </div>
                <div className="mt-2 flex flex-wrap items-center gap-2 pl-8 text-sm">
                  {unchanged ? (
                    <span className={`rounded-full border px-2 py-0.5 text-xs font-semibold ${
                      low ? 'border-amber-300 bg-amber-100 text-amber-900' : 'border-slate-200 bg-slate-50 text-slate-600'}`}>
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
              </li>
            );
          })}
        </ol>
        <button type="button" className={`${btnSmall} mt-3`} onClick={add} disabled={loading || rows.length >= 20}>
          + Add line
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
