import { useEffect, useState } from 'react';
import { Eye, Lightbulb, Wand2 } from 'lucide-react';
import { api } from '../services/api';
import type { TopicInfo } from '../types';
import { btnPrimary, btnSecondary, card, sectionLabel, textInput } from '../ui';
import { TOPICS } from './DemoPicker';
import Maths from './Maths';
import Spinner from './Spinner';
import TutorAvatar from './TutorAvatar';

interface Props { onSubmit: (question: string, steps: string[]) => void; loading: boolean; onBack: () => void }

/** No-photo path: type the question and the attempt, one line per row. Nothing is simulated. */
export default function TypedEntry({ onSubmit, loading, onBack }: Props) {
  const [question, setQuestion] = useState('');
  const [work, setWork] = useState('');
  const [topics, setTopics] = useState<TopicInfo[]>([]);
  const [touched, setTouched] = useState(false);

  useEffect(() => {
    api.topics().then(setTopics).catch(() => setTopics([]));     // examples are optional
  }, []);

  const lines = work.split('\n').map((l) => l.trim()).filter(Boolean);
  const ok = question.trim().length > 0 && lines.length > 0;
  const fill = (t: TopicInfo) => { setQuestion(t.question); setWork(t.sample.join('\n')); setTouched(false); };
  const iconFor = (id: string) => TOPICS.find((t) => t.id === id)?.Icon;

  return (
    <div className="mx-auto grid w-full max-w-5xl gap-5 lg:grid-cols-[minmax(0,1.25fr)_minmax(0,1fr)]">
      <div className="stagger min-w-0 space-y-5">
        {topics.length > 0 && (
          <section className={`${card} p-5`} aria-labelledby="examples-heading">
            <h2 id="examples-heading" className={`${sectionLabel} flex items-center gap-1.5`}>
              <Wand2 aria-hidden="true" className="h-3.5 w-3.5 text-indigo-500" /> Start from an example attempt (each has a mistake)
            </h2>
            <div className="mt-3 flex flex-wrap gap-2">
              {topics.map((t) => {
                const Icon = iconFor(t.id);
                return (
                  <button key={t.id} type="button" onClick={() => fill(t)} disabled={loading}
                    className="inline-flex items-center gap-1.5 rounded-full border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 shadow-sm transition-all duration-150 hover:-translate-y-0.5 hover:border-indigo-300 hover:text-indigo-700 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500 disabled:opacity-50">
                    {Icon && <Icon aria-hidden="true" className="h-3.5 w-3.5" />}{t.title}
                  </button>
                );
              })}
            </div>
          </section>
        )}

        <form
          className={`${card} space-y-5 p-5 sm:p-6`}
          onSubmit={(e) => { e.preventDefault(); setTouched(true); if (ok) onSubmit(question.trim(), lines); }}
        >
          <div>
            <label htmlFor="typed-question" className="block text-sm font-semibold text-slate-900">Question</label>
            <input
              id="typed-question"
              className={`${textInput} mt-1.5`}
              value={question}
              maxLength={120}
              placeholder="e.g. Find the 10th term of the AP 3, 7, 11, ..."
              onChange={(e) => setQuestion(e.target.value)}
            />
          </div>
          <div>
            <label htmlFor="typed-work" className="block text-sm font-semibold text-slate-900">Your working, one step per line</label>
            <textarea
              id="typed-work"
              className={`${textInput} mt-1.5 min-h-44 font-mono leading-7`}
              value={work}
              placeholder={'a = 3, d = 4\na10 = 3 + 9 × 4\na10 = 39'}
              onChange={(e) => setWork(e.target.value)}
            />
            <p className="mt-1.5 flex items-start gap-1.5 text-xs text-slate-500">
              <Lightbulb aria-hidden="true" className="mt-px h-3.5 w-3.5 shrink-0 text-amber-500" />
              Write roots as sqrt(…), squares as ^2, and leave out the degree sign: 2 sin 30 + tan 60 cos 30.
            </p>
          </div>
          {touched && !ok && (
            <p role="alert" className="fade-in rounded-lg bg-amber-50 px-3 py-2 text-sm text-amber-800">Type the question and at least one line of working.</p>
          )}
          <div className="flex flex-wrap items-center justify-between gap-3 border-t border-slate-100 pt-4">
            <button type="button" className={btnSecondary} onClick={onBack} disabled={loading}>
              <span aria-hidden="true">←</span> Back
            </button>
            <button type="submit" className={btnPrimary} disabled={loading}>
              {loading ? <><Spinner /> Checking…</> : <>Check my working <span aria-hidden="true">→</span></>}
            </button>
          </div>
        </form>
      </div>

      <aside aria-label="Preview" className="min-w-0 lg:sticky lg:top-40 lg:self-start">
        <div className={`${card} ring-gradient p-5`}>
          <p className={`${sectionLabel} flex items-center gap-1.5`}><Eye aria-hidden="true" className="h-3.5 w-3.5 text-indigo-500" /> Live preview</p>
          {question.trim() ? (
            <p className="mt-3 text-sm text-slate-600">Question: <span className="font-medium text-slate-900"><Maths text={question} /></span></p>
          ) : (
            <p className="mt-3 text-sm text-slate-400">Your question appears here.</p>
          )}
          <ol className="mt-3 space-y-2">
            {lines.length === 0 && (
              <li className="rounded-xl border border-dashed border-slate-300 px-3 py-4 text-center text-sm text-slate-400">Each line you type appears here, ready to be checked.</li>
            )}
            {lines.map((l, i) => (
              <li key={`${i}-${l}`} className="fade-in flex items-center gap-2 rounded-xl border border-l-4 border-slate-200 border-l-indigo-300 bg-white px-3 py-2">
                <span className="w-4 shrink-0 text-xs font-semibold text-slate-400">{i + 1}</span>
                <span className="min-w-0 text-slate-900"><Maths text={l} /></span>
              </li>
            ))}
          </ol>
          <div className="mt-5 flex items-start gap-3 border-t border-slate-100 pt-4">
            <TutorAvatar size={44} mood={lines.length ? 'happy' : 'idle'} />
            <p className="text-sm text-slate-600">
              {lines.length
                ? `${lines.length} line${lines.length > 1 ? 's' : ''} ready. I will check each one against the line before it.`
                : 'Write every step, even the easy ones. The step that changed is usually the one you skipped.'}
            </p>
          </div>
        </div>
      </aside>
    </div>
  );
}
