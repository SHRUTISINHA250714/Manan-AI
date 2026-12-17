import { useEffect, useRef, useState, type ReactNode } from 'react';
import type { ChatItem, Experiment, Move, Phase, SandboxResponse, Step, TransferResult } from '../types';
import { RUNG_LABEL } from '../status';
import { btnPrimary, btnSmall, sectionLabel, textInput } from '../ui';
import Maths from './Maths';
import RepresentationTabs, { type Views } from './RepresentationTabs';
import Sandbox from './Sandbox';
import Spinner from './Spinner';
import TransferCard from './TransferCard';
import ExperimentCard from './ExperimentCard';
import PhotoCrop from './PhotoCrop';
import TutorAvatar, { moodFor } from './TutorAvatar';

interface Props {
  chat: ChatItem[];
  move: Move | null;
  phase: Phase;
  loading: boolean;
  sessionId: string;
  steps: Step[];
  rung: number;
  photo?: string | null;                  // the student's processed attempt photo (memory only)
  experiment?: Experiment | null;         // the probe just answered
  transferResult: TransferResult | null;
  onSend: (text: string, confidence?: number) => void;
  onSubmitTransfer: (steps: string[], confidence?: number) => void;
  onSandboxResult: (r: SandboxResponse) => void;
  demo?: ReactNode;                       // DemoControls for simulated sessions
}

interface Claim { claim: string; display: string; values: Record<string, number> }
const DEFAULT_CLAIM: Claim = { claim: 'a(b+c)=ab+c', display: 'a(b + c) = ab + c', values: { a: 2, b: 3, c: 4 } };

function TaskCard({ label, children, tone = 'indigo' }: { label: string; children: ReactNode; tone?: 'indigo' | 'amber' | 'slate' }) {
  const tones = { indigo: 'border-indigo-200 bg-gradient-to-br from-indigo-50/80 to-violet-50/60 text-indigo-800', amber: 'border-amber-300 bg-gradient-to-br from-amber-50 to-orange-50/60 text-amber-900', slate: 'border-slate-200 bg-slate-50 text-slate-700' };
  const dot = { indigo: 'bg-indigo-500', amber: 'bg-amber-500', slate: 'bg-slate-400' };
  return (
    <div className={`rounded-2xl border p-4 shadow-sm ${tones[tone]}`}>
      <p className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider"><span aria-hidden="true" className={`h-1.5 w-1.5 rounded-full ${dot[tone]}`} />{label}</p>
      <div className="mt-1 text-base font-medium text-slate-900">{children}</div>
    </div>
  );
}

function MovePanel({ move, steps, sessionId, transferResult, loading, onSubmitTransfer, onSandboxResult, onSend, photo }:
  Pick<Props, 'steps' | 'sessionId' | 'transferResult' | 'loading' | 'onSubmitTransfer' | 'onSandboxResult' | 'onSend' | 'photo'> & { move: Move }) {
  const p = move.payload;
  switch (move.type) {
    case 'misread': {
      const n = p.line as number;
      const box = steps[n]?.box;
      return (
        <TaskCard label={`Did I read line ${n + 1} right?`} tone="amber">
          <div className="flex flex-wrap items-center gap-3 text-sm font-normal">
            {photo && box && <PhotoCrop url={photo} box={box} height={52} label={`Your handwriting for line ${n + 1}`} />}
            <span><span className="text-slate-500">I read: </span><span className="font-mono text-base text-slate-900">{p.text}</span></span>
          </div>
          <p className="mt-2 text-sm font-normal">If that is not what you wrote, type the line exactly as it is on your page.</p>
          <button type="button" className={`${btnSmall} mt-2`} disabled={loading} onClick={() => onSend('yes')}>Yes, that is what I wrote</button>
        </TaskCard>
      );
    }
    case 'probe':
      return (
        <TaskCard label="Diagnostic question">
          {p.ask}
          <p className="mt-1 text-xs font-normal text-slate-600">Each explanation in the evidence ledger predicts a different answer to this, so your answer tells them apart.</p>
        </TaskCard>
      );
    case 'locate': {
      const n = p.line as number;
      return (
        <TaskCard label={`Check this step · line ${n + 1}`} tone="amber">
          <div className="space-y-1 text-sm font-normal">
            {n > 0 && steps[n - 1] && <p><span className="text-slate-500">Line {n}: </span><Maths text={steps[n - 1].text} latex={steps[n - 1].latex} /></p>}
            {steps[n] && <p><span className="text-slate-500">Line {n + 1}: </span><Maths text={steps[n].text} latex={steps[n].latex} /></p>}
          </div>
          <p className="mt-2">{p.ask}</p>
        </TaskCard>
      );
    }
    case 'counterexample':
      return (
        <div className="space-y-3">
          <Sandbox key={`${p.claim}-${p.attempt}`} sessionId={sessionId} claim={p.claim} claimDisplay={p.claim_display}
            values={p.values} initial={p.result} onResult={onSandboxResult} />
          <TaskCard label={p.attempt > 1 ? 'Your task · a fresh one' : 'Your task'}>{p.ask}</TaskCard>
        </div>
      );
    case 'representation':
      return (
        <div className="space-y-3">
          <RepresentationTabs views={p.views as Views} />
          <TaskCard label={p.attempt > 1 ? 'Your task · a fresh one' : 'Your task'}>{p.ask}</TaskCard>
        </div>
      );
    case 'prerequisite':
      return p.stage === 'drill'
        ? <TaskCard label={`Warm-up ${p.index} of ${p.total}`} tone="slate">{p.ask}</TaskCard>
        : <TaskCard label={p.back ? String(p.back).replace(/\.$/, "").replace(/^Now b/, "B") : "Back to brackets"}>{p.ask}</TaskCard>;
    case 'faded_example':
      return (
        <div className="space-y-3">
          <div className="grid gap-2 sm:grid-cols-2">
            {(p.examples as string[][]).map((ex, i) => (
              <div key={i} className="rounded-xl border border-slate-200 bg-white p-3">
                <p className="text-xs font-semibold text-slate-500">Worked example {i + 1}</p>
                <ol className="mt-1 space-y-1">
                  {ex.map((line, j) => (
                    <li key={j} className="flex gap-2 text-slate-900"><span className="w-4 text-xs text-slate-400">{j + 1}</span><Maths text={line} /></li>
                  ))}
                </ol>
              </div>
            ))}
          </div>
          <TaskCard label="Your turn">
            <ol className="space-y-1">
              {(p.your_turn as string[]).map((line, j) => (
                <li key={j} className="flex gap-2"><span className="w-4 text-xs text-slate-400">{j + 1}</span><Maths text={line} /></li>
              ))}
            </ol>
            <p className="mt-2 text-sm">{p.ask}</p>
          </TaskCard>
        </div>
      );
    case 'repair': {
      const accepted = (p.accepted ?? []) as string[];
      const stale = (p.stale ?? []) as string[];
      return (
        <TaskCard label="Your own solution">
          <ol className="space-y-1 text-base font-normal" aria-label="Your solution so far">
            {accepted.map((line, j) => (
              <li key={`a${j}`} className="flex items-baseline gap-2">
                <span className="w-5 shrink-0 text-xs text-slate-400">{j + 1}</span>
                <Maths text={line} />
                <span className="text-xs font-semibold text-emerald-700"><span aria-hidden="true">✓</span><span className="sr-only">checks out</span></span>
              </li>
            ))}
            <li className="flex items-baseline gap-2 rounded-md bg-white/80 px-1 py-0.5 ring-1 ring-indigo-200">
              <span className="w-5 shrink-0 text-xs font-semibold text-indigo-700">{p.line}</span>
              <span className="text-sm text-indigo-800">next line goes here</span>
            </li>
          </ol>
          {stale.length > 0 && (
            <div className="mt-2 text-sm font-normal">
              <p className="text-xs font-semibold text-slate-500">Your old lines after this point (they were built on the old line, so redo them):</p>
              <ul className="mt-1 space-y-0.5 text-slate-500">
                {stale.map((line, j) => (
                  <li key={`s${j}`} className="stale-line">
                    <span className="relative inline-block opacity-70">
                      <Maths text={line} />
                      <span aria-hidden="true" className="pointer-events-none absolute inset-x-0 top-1/2 h-px bg-slate-500" />
                    </span>
                    <span className="sr-only"> (to redo)</span>
                  </li>
                ))}
              </ul>
            </div>
          )}
          <p className="mt-2 text-xs font-normal text-slate-600">You can send one line or several (one per line, or separated by ;). Each line is checked against the one before it.</p>
        </TaskCard>
      );
    }
    case 'transfer':
      return <TransferCard problem={p.problem} result={transferResult} onSubmit={onSubmitTransfer} disabled={loading} />;
    case 'teachback':
      return <TaskCard label="Explain it"><span className="font-normal">Why is </span><Maths text={p.statement} /><span className="font-normal">? Use your own words.</span></TaskCard>;
    case 'handoff':
      return (
        <TaskCard label="Handing over to your teacher" tone="slate">
          <span className="font-normal">A note for your teacher is ready in your summary.</span>
        </TaskCard>
      );
    default:
      return null;
  }
}

const MULTI_LINE = ['repair'];
const LADDER_MOVES = ['counterexample', 'representation', 'prerequisite', 'faded_example'];
const STATION = ['Test the rule', 'Another view', 'Basics', 'Worked steps'];

/** The four teaching approaches as stations on a lab bench: done, current, still to come. */
function Stations({ rung, label }: { rung: number; label: string }) {
  return (
    <div className="flex items-center gap-1.5" role="img" aria-label={`Approach ${rung + 1} of 4: ${label}`}>
      {STATION.map((s, i) => (
        <span key={s} className="flex items-center gap-1.5">
          {i > 0 && <span aria-hidden="true" className={`h-0.5 w-3 rounded-full sm:w-5 ${i <= rung ? 'bg-indigo-400' : 'bg-slate-200'}`} />}
          <span title={s} className={`station flex h-6 w-6 items-center justify-center rounded-full text-[11px] font-bold transition-all duration-500 ${
            i < rung ? 'bg-indigo-100 text-indigo-600' : i === rung ? 'station-on bg-gradient-to-br from-indigo-500 to-violet-600 text-white shadow-md shadow-indigo-500/40' : 'bg-slate-100 text-slate-400'}`}>
            {i + 1}
          </span>
        </span>
      ))}
      <span className="ml-1 hidden text-xs font-semibold text-indigo-800 sm:inline">{label}</span>
    </div>
  );
}

export default function TutorChat(props: Props) {
  const { chat, move, phase, loading, sessionId, rung, onSend, demo, experiment } = props;
  const [text, setText] = useState('');
  const [lastClaim, setLastClaim] = useState<Claim | null>(null);
  const [lastViews, setLastViews] = useState<Views | null>(null);
  const [tool, setTool] = useState<'sandbox' | 'views' | null>(null);
  const endRef = useRef<HTMLDivElement>(null);

  useEffect(() => {                       // remember the last rule and views for the tool buttons
    if (move?.payload?.claim) setLastClaim({ claim: move.payload.claim, display: move.payload.claim_display, values: move.payload.values });
    if (move?.payload?.views) setLastViews(move.payload.views as Views);
    setTool(null);
  }, [move]);

  const lastTutorRef = useRef<HTMLDivElement>(null);
  useEffect(() => {                       // new tutor message: bring its first line into view, not the bottom
    const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    const behavior: ScrollBehavior = reduce ? 'auto' : 'smooth';
    if (!loading && chat.length && chat[chat.length - 1].from === 'tutor') {
      lastTutorRef.current?.scrollIntoView({ behavior, block: 'start' });
    } else {
      endRef.current?.scrollIntoView({ behavior, block: 'nearest' });
    }
  }, [chat.length, loading]);              // eslint-disable-line react-hooks/exhaustive-deps

  const ended = phase === 'mastered' || phase === 'handoff';
  const canType = !ended && move !== null && move.type !== 'transfer' && move.type !== 'handoff';
  const ladder = move && LADDER_MOVES.includes(move.type);
  const lastTutor = chat.map((c) => c.from).lastIndexOf('tutor');
  const send = (t: string) => { onSend(t.trim()); setText(''); };

  return (
    <div className="flex h-full min-h-0 flex-col">
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2.5">
          <TutorAvatar size={52} mood={moodFor({ loading, moveType: move?.type, lastTutor: lastTutor >= 0 ? chat[lastTutor].text : '' })} />
          <div>
            <h2 className={sectionLabel}>Manan · your tutor</h2>
            <p className="text-xs text-slate-500" aria-live="polite">{loading ? 'Checking your line…' : move?.type === 'probe' ? 'Testing an idea' : 'Listening'}</p>
          </div>
        </div>
        {ladder && <Stations rung={rung} label={RUNG_LABEL[move!.type]} />}
      </div>

      <div className="min-h-0 flex-1 space-y-3 lg:overflow-y-auto lg:pr-1" aria-live="polite" aria-relevant="additions">
        {chat.map((c, i) => c.from === 'tutor' ? (
          <div key={i} ref={i === lastTutor ? lastTutorRef : undefined} className="space-y-3 scroll-mt-20 lg:scroll-mt-2">
          {i === lastTutor && experiment && <ExperimentCard key={`exp-${experiment.n}`} e={experiment} />}
          <div className="fade-in flex items-start gap-2">
            <TutorAvatar size={28} still className="mt-1 hidden sm:inline-block" />
            <div className={`max-w-[92%] rounded-2xl rounded-tl-sm border px-3.5 py-2.5 text-slate-900 shadow-sm transition-all duration-300 ${
              i === lastTutor ? 'border-indigo-200 bg-gradient-to-br from-indigo-50 to-violet-50 text-base' : 'border-indigo-100 bg-indigo-50/60 text-sm text-slate-700'}`}>
              <p className="mb-0.5 text-xs font-semibold text-indigo-700">Manan</p>
              <p data-role="tutor-msg" className="whitespace-pre-line">{c.text}</p>
            </div>
          </div>
          </div>
        ) : (
          <div key={i} className="fade-in flex justify-end">
            <div className={`max-w-[85%] rounded-2xl rounded-tr-sm px-3.5 py-2.5 text-sm shadow-sm ${
              c.simulated ? 'border border-dashed border-violet-300 bg-violet-50 text-slate-900' : 'bg-gradient-to-br from-indigo-600 to-violet-600 text-white'}`}>
              <p className={`mb-0.5 text-right text-xs font-semibold ${c.simulated ? 'text-slate-500' : 'text-indigo-100'}`}>
                {c.simulated ? <span className="text-violet-700">Student · simulated</span> : 'You'}
              </p>
              <p className="whitespace-pre-line font-mono">{c.text || <span className={`font-sans italic ${c.simulated ? 'text-slate-500' : 'text-indigo-100'}`}>(blank)</span>}</p>
            </div>
          </div>
        ))}

        {loading && (
          <div className="fade-in flex items-center gap-2" aria-label="Tutor is thinking">
            <TutorAvatar size={28} mood="thinking" still className="hidden sm:inline-block" />
            <div className="flex gap-1 rounded-2xl rounded-tl-sm border border-indigo-100 bg-indigo-50 px-4 py-3 shadow-sm">
              <span className="typing-dot h-2 w-2 rounded-full bg-indigo-400" />
              <span className="typing-dot h-2 w-2 rounded-full bg-indigo-400" />
              <span className="typing-dot h-2 w-2 rounded-full bg-indigo-400" />
            </div>
          </div>
        )}

        {move && !ended && (
          <div className="fade-in" key={`${move.type}-${JSON.stringify(move.payload).length}-${chat.length}`}>
            <MovePanel {...props} move={move} />
          </div>
        )}

        {ended && (
          <p className="flex justify-center py-2 text-sm text-slate-600"><Spinner label="Preparing your summary…" /></p>
        )}

        {canType && move?.type !== 'teachback' && (
          <div className="flex flex-wrap gap-2">
            {move?.type !== 'counterexample' && (
              <button type="button" className={btnSmall} aria-expanded={tool === 'sandbox'} onClick={() => setTool(tool === 'sandbox' ? null : 'sandbox')}>
                Sandbox
              </button>
            )}
            {lastViews && move?.type !== 'representation' && (
              <button type="button" className={btnSmall} aria-expanded={tool === 'views'} onClick={() => setTool(tool === 'views' ? null : 'views')}>
                Show me another way
              </button>
            )}
          </div>
        )}
        <div className="expand-panel" data-open={tool !== null}>
          <div>
            {tool === 'sandbox' && (
              <Sandbox sessionId={sessionId} claim={(lastClaim ?? DEFAULT_CLAIM).claim} claimDisplay={(lastClaim ?? DEFAULT_CLAIM).display}
                values={(lastClaim ?? DEFAULT_CLAIM).values} onResult={props.onSandboxResult} />
            )}
            {tool === 'views' && lastViews && <RepresentationTabs views={lastViews} />}
          </div>
        </div>
        <div ref={endRef} />
      </div>

      {(canType || demo) && (
        <div className="sticky bottom-0 -mx-4 mt-3 space-y-2 border-t border-slate-200/80 bg-white/90 px-4 pb-3 pt-3 backdrop-blur-xl lg:static lg:mx-0 lg:bg-transparent lg:px-0 lg:pb-0">
          {canType && (
            <form className="flex gap-2" onSubmit={(e) => { e.preventDefault(); if (text.trim()) send(text); }}>
              <label htmlFor="tutor-answer" className="sr-only">Your answer</label>
              {move && MULTI_LINE.includes(move.type) ? (
                <textarea id="tutor-answer" className={`${textInput} min-h-[2.75rem] font-mono`} rows={2} value={text} disabled={loading}
                  maxLength={500} autoComplete="off" spellCheck={false}
                  placeholder={`Line ${move.payload.line ?? ''} (Shift+Enter for another line)`}
                  onChange={(e) => setText(e.target.value)}
                  onKeyDown={(e) => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); if (text.trim() && !loading) send(text); } }} />
              ) : (
                <input id="tutor-answer" className={textInput} value={text} disabled={loading} maxLength={500} autoComplete="off"
                  spellCheck={move?.type === 'teachback'}
                  placeholder={move?.type === 'teachback' ? 'Explain in your own words…' : 'Type your answer'}
                  onChange={(e) => setText(e.target.value)} />
              )}
              <button type="submit" className={`${btnPrimary} shrink-0`} disabled={loading || !text.trim()} aria-label="Send answer">
                {loading ? <Spinner /> : <>Send <span aria-hidden="true">→</span></>}
              </button>
            </form>
          )}
          {canType && move?.type !== 'teachback' && (
            <button type="button" className={btnSmall} disabled={loading} onClick={() => onSend('idk')}>I don’t know</button>
          )}
          {demo}
        </div>
      )}
    </div>
  );
}
