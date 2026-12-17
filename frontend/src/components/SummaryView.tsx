import { useState, type ReactNode } from 'react';
import type { MissionItem, Summary } from '../types';
import { HYP_STATE } from '../status';
import { btnPrimary, btnSmall, card, sectionLabel } from '../ui';
import EvidenceLedger from './EvidenceLedger';
import Maths from './Maths';
import TeacherNote from './TeacherNote';

interface Props { summary: Summary; onRestart: () => void }

function Section({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className={`${card} p-4 sm:p-5`}>
      <h2 className={`${sectionLabel} mb-3`}>{title}</h2>
      {children}
    </section>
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
    <div className="mx-auto w-full max-w-3xl space-y-4">
      <section className={`rounded-2xl border p-5 sm:p-6 ${mastered ? 'border-emerald-200 bg-emerald-50' : 'border-amber-200 bg-amber-50'}`}>
        <div className="flex flex-wrap items-center gap-2">
          <span className={`rounded-full px-3 py-1 text-xs font-bold uppercase tracking-wide ${mastered ? 'bg-emerald-600 text-white' : 'bg-amber-500 text-white'}`}>
            {mastered ? 'Mastery verified' : handoff ? 'Handed to a teacher' : 'In progress'}
          </span>
          {s.simulated && (
            <span className="rounded-full border border-dashed border-violet-300 bg-white px-3 py-1 text-xs font-semibold text-violet-800">Simulated student</span>
          )}
        </div>
        {mastered && (
          <p className="mt-3 text-lg font-semibold text-slate-900">You solved a new problem with every step checked.</p>
        )}
        {handoff && (
          <>
            <p className="mt-3 text-lg font-semibold text-slate-900">{s.handoff_sentence ?? 'I have not found a way that worked yet.'}</p>
            <p className="mt-1 text-sm text-slate-700">That is the tutor’s limit, not the student’s. The note below shows a teacher what was tried.</p>
          </>
        )}
        <p className="mt-3 text-sm text-slate-700">Question: <Maths text={s.question} />
          {s.first_error !== null && <> · first change at line {s.first_error + 1}</>}
        </p>
      </section>

      {handoff && s.teacher_note && <TeacherNote note={s.teacher_note} />}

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

      <div className="flex justify-center pt-2">
        <button type="button" className={`${btnPrimary} px-6 py-3`} onClick={onRestart}>
          <span aria-hidden="true">↺</span> Start again
        </button>
      </div>
    </div>
  );
}
