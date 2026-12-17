import { useState, type ReactNode } from 'react';
import {
  BookOpenCheck, Eye, FlaskConical, ListOrdered, MessageSquareQuote, PenLine, Repeat, Rocket, Target, type LucideIcon,
} from 'lucide-react';
import type { MissionItem, SolutionResponse, Summary } from '../types';
import { api } from '../services/api';
import { HYP_STATE } from '../status';
import { btnPrimary, btnSmall, card, gradientText, sectionLabel } from '../ui';
import Reveal from './Reveal';
import EvidenceLedger from './EvidenceLedger';
import Maths from './Maths';
import TeacherNote from './TeacherNote';
import TutorAvatar from './TutorAvatar';
import { ERROR_TYPE } from '../status';

interface Props { summary: Summary; onRestart: () => void }

const SECTION_ICONS: Record<string, LucideIcon> = {
  'Your solution, finished': PenLine, 'Your solution so far': PenLine, 'What we tested': FlaskConical,
  'New problems': Repeat, 'Your explanation': MessageSquareQuote, 'Worth a second look': Eye,
  'Practice mission': Rocket, 'Full worked solution': BookOpenCheck,
};

function Section({ title, children }: { title: string; children: ReactNode }) {
  const Icon = SECTION_ICONS[title] ?? ListOrdered;
  return (
    <Reveal as="section" className={`${card} p-5 sm:p-6`}>
      <h2 className={`${sectionLabel} mb-4 flex items-center gap-2`}>
        <span aria-hidden="true" className="flex h-7 w-7 items-center justify-center rounded-lg bg-indigo-50 text-indigo-600"><Icon className="h-4 w-4" /></span>
        {title}
      </h2>
      {children}
    </Reveal>
  );
}

const CONFETTI = ['+', '×', '√', 'π', '=', '÷', '∑', '%', '✓', 'x²', '±', 'θ'];

function Confetti() {
  return (
    <div aria-hidden="true" className="pointer-events-none absolute inset-0 overflow-hidden">
      {CONFETTI.concat(CONFETTI).map((g, i) => (
        <span key={i} className="confetti" style={{
          left: `${(i * 37) % 100}%`, animationDelay: `${(i % 8) * 0.18}s`, fontSize: 12 + (i % 4) * 4,
          color: ['#6366f1', '#8b5cf6', '#10b981', '#f59e0b', '#ec4899'][i % 5],
        }}>{g}</span>
      ))}
    </div>
  );
}

function Stat({ n, label, Icon }: { n: number | string; label: string; Icon: LucideIcon }) {
  return (
    <div className={`${card} flex items-center gap-3 px-4 py-3.5`}>
      <span aria-hidden="true" className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br from-indigo-500 to-violet-600 text-white shadow-md shadow-indigo-500/25">
        <Icon className="h-5 w-5" />
      </span>
      <div className="min-w-0">
        <p className={`tile-num text-2xl font-extrabold leading-none ${gradientText}`}>{n}</p>
        <p className="mt-1 text-xs text-slate-600">{label}</p>
      </div>
    </div>
  );
}

function Yes({ ok, label }: { ok: boolean; label: string }) {
  return (
    <span className={`inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-xs font-semibold ${
      ok ? 'border-emerald-200 bg-emerald-50 text-emerald-800' : 'border-slate-200 bg-slate-100 text-slate-600'}`}>
      <span aria-hidden="true">{ok ? '✓' : '–'}</span>{label}: {ok ? 'yes' : 'no'}
    </span>
  );
}

function YourSolution({ s }: { s: Summary }) {
  const done = s.repair_complete;
  const lines = done ? s.corrected_solution : s.partial_solution;
  const original = s.original_steps ?? [];
  if (!lines.length && !original.length) return null;
  const changed = (line: string, i: number) => (original[i] ?? '').replace(/\s/g, '') !== line.replace(/\s/g, '');
  return (
    <Section title={done ? 'Your solution, finished' : 'Your solution so far'}>
      <div className="grid gap-4 sm:grid-cols-2">
        <div>
          <p className="mb-1 text-xs font-semibold text-slate-500">What you wrote first</p>
          <ol className="space-y-1">
            {original.map((line, i) => {
              const err = s.errors.find((e) => e.line === i + 1 && e.text === line);
              return (
                <li key={i} className={`flex items-baseline gap-2 rounded-md px-1 ${err ? 'bg-amber-50 ring-1 ring-amber-200' : ''}`}>
                  <span className="w-5 shrink-0 text-xs text-slate-400">{i + 1}</span>
                  <span className={err ? 'text-amber-900' : 'text-slate-700'}><Maths text={line} /></span>
                </li>
              );
            })}
          </ol>
        </div>
        <div>
          <p className="mb-1 text-xs font-semibold text-slate-500">{done ? 'Your corrected solution (every line checked)' : 'Lines that check out so far'}</p>
          <ol className="space-y-1">
            {lines.map((line, i) => (
              <li key={i} className={`flex items-baseline gap-2 rounded-md px-1 ${changed(line, i) ? 'bg-emerald-50 ring-1 ring-emerald-200' : ''}`}>
                <span className="w-5 shrink-0 text-xs text-slate-400">{i + 1}</span>
                <span className="text-slate-900"><Maths text={line} /></span>
                <span className="text-xs text-emerald-700" aria-hidden="true">✓</span>
              </li>
            ))}
          </ol>
          {!done && <p className="mt-2 text-sm text-slate-600">Not finished yet. A teacher can pick it up from here.</p>}
        </div>
      </div>
      {done && <p className="mt-3 text-sm text-slate-700">You wrote every one of these lines yourself. Highlighted lines are the ones you changed.</p>}
      {s.errors.length > 0 && (
        <div className="mt-4">
          <p className="mb-1 text-xs font-semibold text-slate-500">{s.errors.length > 1 ? 'Mistakes we worked on, in order' : 'The mistake we worked on'}</p>
          <ol className="space-y-1 text-sm text-slate-700">
            {s.errors.map((e, i) => (
              <li key={i} className="flex flex-wrap items-baseline gap-x-2">
                <span className="font-semibold text-slate-900">Line {e.line}:</span>
                <Maths text={e.text} />
                <span className="text-slate-600">· {e.labels[0] ?? 'no known pattern; worked on the step itself'}</span>
                {e.type && ERROR_TYPE[e.type] && (
                  <span title={ERROR_TYPE[e.type].hint} className={`rounded-full border px-2 py-px text-xs font-semibold ${ERROR_TYPE[e.type].chip}`}>{ERROR_TYPE[e.type].label}</span>
                )}
              </li>
            ))}
          </ol>
        </div>
      )}
    </Section>
  );
}

function FullSolution({ sessionId, shown }: { sessionId: string; shown: boolean }) {
  const [sol, setSol] = useState<SolutionResponse | null>(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState('');
  const load = async () => {
    setBusy(true); setErr('');
    try { setSol(await api.solution(sessionId)); } catch (e) { setErr(e instanceof Error ? e.message : 'Could not load the solution.'); }
    setBusy(false);
  };
  return (
    <Section title="Full worked solution">
      {!sol ? (
        <>
          <p className="text-sm text-slate-600">
            {shown ? 'You have already opened this once.' : 'Try the practice mission first if you can.'} Seeing it does not count as mastery.
          </p>
          <button type="button" className={`${btnSmall} mt-3`} disabled={busy} onClick={load}>
            {busy ? 'Loading…' : 'Show me the full solution'}
          </button>
          {err && <p className="mt-2 text-sm text-rose-700" role="alert">{err}</p>}
        </>
      ) : (
        <>
          <ol className="space-y-2">
            {sol.steps.map((st, i) => (
              <li key={i} className="rounded-lg border border-slate-200 p-2.5">
                <p className="text-slate-900"><Maths text={st.line} /></p>
                <p className="mt-0.5 text-sm text-slate-600">{st.reason}</p>
              </li>
            ))}
          </ol>
          <p className="mt-3 text-xs text-slate-500">{sol.note}</p>
        </>
      )}
    </Section>
  );
}

function Mission({ item, n }: { item: MissionItem; n: number }) {
  const [show, setShow] = useState(false);
  return (
    <li className="rounded-xl border border-slate-200 p-3">
      <p className="text-xs font-semibold uppercase tracking-wide text-indigo-700">{n}. {item.stage}</p>
      <p className="mt-1 text-slate-900">{item.ask}</p>
      <button type="button" className={`${btnSmall} mt-2`} aria-expanded={show} onClick={() => setShow(!show)}>
        {show ? 'Hide answer' : 'Show answer'}
      </button>
      <div className="expand-panel" data-open={show}>
        <div><p className="pt-2 text-sm text-slate-700">Answer: <Maths text={item.answer} /></p></div>
      </div>
    </li>
  );
}

export default function SummaryView({ summary: s, onRestart }: Props) {
  const mastered = s.outcome === 'mastered';
  const handoff = s.outcome === 'handoff';
  // Same ranking the server uses (hits minus misses, earlier entry wins a tie); shown only if it has evidence.
  const best = s.evidence.reduce<Summary['evidence'][number] | null>((b, h) =>
    h.probe_hits - h.probe_misses > (b ? b.probe_hits - b.probe_misses : 0) ? h : b, null);

  return (
    <div className="mx-auto w-full max-w-4xl space-y-5">
      <section className={`page-enter relative overflow-hidden rounded-[1.75rem] border p-6 shadow-lg sm:p-8 ${mastered
        ? 'border-emerald-200 bg-gradient-to-br from-emerald-50 via-white to-indigo-50 shadow-emerald-500/10'
        : 'border-amber-200 bg-gradient-to-br from-amber-50 via-white to-indigo-50 shadow-amber-500/10'}`}>
        {mastered && <Confetti />}
        <TutorAvatar size={88} mood={mastered ? 'happy' : 'encourage'} className="float-right -mt-1 ml-3" />
        <div className="flex flex-wrap items-center gap-2">
          <span className={`pop-in rounded-full px-3 py-1 text-xs font-bold uppercase tracking-wide text-white shadow-md ${mastered ? 'bg-gradient-to-r from-emerald-500 to-teal-500' : 'bg-gradient-to-r from-amber-500 to-orange-500'}`}>
            {mastered ? 'Mastery verified' : handoff ? 'Handed to a teacher' : 'In progress'}
          </span>
          {s.simulated && (
            <span className="rounded-full border border-dashed border-violet-300 bg-white px-3 py-1 text-xs font-semibold text-violet-800">Simulated student</span>
          )}
        </div>
        {mastered && (
          <p className="relative mt-4 text-2xl font-bold tracking-tight text-slate-900">You solved a new problem with every step checked.</p>
        )}
        {handoff && (
          <>
            <p className="relative mt-4 text-2xl font-bold tracking-tight text-slate-900">{s.handoff_sentence ?? 'I have not found a way that worked yet.'}</p>
            <p className="mt-1 text-sm text-slate-700">That is the tutor’s limit, not the student’s. The note below shows a teacher what was tried.</p>
          </>
        )}
        <p className="mt-3 text-sm text-slate-700">Question: <Maths text={s.question} />
          {s.first_error !== null && <> · first change at line {s.first_error + 1}</>}
        </p>
      </section>

      <div className="stagger grid grid-cols-2 gap-3 sm:grid-cols-4">
        <Stat n={(s.original_steps ?? []).length} label="lines you wrote" Icon={ListOrdered} />
        <Stat n={s.errors.length} label={s.errors.length === 1 ? 'mistake worked on' : 'mistakes worked on'} Icon={Target} />
        <Stat n={s.evidence.length} label="explanations tested" Icon={FlaskConical} />
        <Stat n={s.transfer.length} label={s.transfer.length === 1 ? 'new problem tried' : 'new problems tried'} Icon={Repeat} />
      </div>

      {handoff && s.teacher_note && <Reveal><TeacherNote note={s.teacher_note} /></Reveal>}

      <YourSolution s={s} />

      <Section title="What we tested">
        {s.misconception ? (
          <div className="flex flex-wrap items-center gap-2">
            <p className="font-medium text-slate-900">{s.misconception.label}</p>
            <span className={`rounded-full border px-2 py-0.5 text-xs font-semibold ${HYP_STATE[s.misconception.state].chip}`}>
              {HYP_STATE[s.misconception.state].label}
            </span>
          </div>
        ) : (
          <p className="text-slate-700">No known pattern matched, so the tutor worked on the step itself.</p>
        )}
        {best && best.id !== s.misconception?.id && (
          <p className="mt-3 text-sm text-slate-700">
            Best supported explanation: <span className="font-semibold text-slate-900">{best.label}</span>{' '}
            <span className={`rounded-full border px-2 py-0.5 text-xs font-semibold ${HYP_STATE[best.state].chip}`}>{HYP_STATE[best.state].label}</span>
          </p>
        )}
        {s.pattern && <p className="mt-3 rounded-lg bg-slate-50 px-3 py-2 text-sm text-slate-700">{s.pattern}</p>}
        <details className="mt-3">
          <summary className="cursor-pointer text-sm font-semibold text-indigo-700">See all the evidence</summary>
          <div className="mt-3"><EvidenceLedger ledger={s.evidence} ledgerNote="" /></div>
        </details>
      </Section>

      {s.transfer.length > 0 && (
        <Section title="New problems">
          <ul className="space-y-2">
            {s.transfer.map((t, i) => (
              <li key={i} className="rounded-xl border border-slate-200 p-3">
                <p className="text-slate-900"><Maths text={t.problem} /></p>
                <div className="mt-2 flex flex-wrap gap-2">
                  <Yes ok={t.valid_steps} label="Every step checks out" />
                  <Yes ok={t.final_correct} label="Final answer right" />
                  <Yes ok={t.mastered} label="Counts as mastery" />
                </div>
              </li>
            ))}
          </ul>
        </Section>
      )}

      {s.teachback && (
        <Section title="Your explanation">
          <blockquote className="border-l-4 border-indigo-200 pl-3 text-slate-800">“{s.teachback.explanation}”</blockquote>
          <div className="mt-3 flex flex-wrap gap-2">
            <Yes ok={s.teachback.mentions_every_term} label="Mentions every term" />
            <Yes ok={s.teachback.gives_a_reason} label="Gives a reason" />
          </div>
          <p className="mt-2 text-xs text-slate-500">Supporting evidence only. It does not change the mastery result.</p>
        </Section>
      )}

      {s.confidence_flags.length > 0 && (
        <Section title="Worth a second look">
          <ul className="list-disc space-y-1 pl-5 text-sm text-slate-700">{s.confidence_flags.map((f) => <li key={f}>{f}</li>)}</ul>
        </Section>
      )}

      {s.mission.length > 0 && (
        <Section title="Practice mission">
          <p className="mb-3 text-sm text-slate-600">Three problems to try on paper. Answers are hidden until you want them.</p>
          <ol className="space-y-2">{s.mission.map((m, i) => <Mission key={m.stage} item={m} n={i + 1} />)}</ol>
        </Section>
      )}

      {s.solution_available && !s.repair_complete && <FullSolution sessionId={s.session_id} shown={s.solution_shown} />}

      <div className="flex justify-center pt-2">
        <button type="button" className={`${btnPrimary} px-6 py-3`} onClick={onRestart}>
          <span aria-hidden="true">↺</span> Start again
        </button>
      </div>
    </div>
  );
}
