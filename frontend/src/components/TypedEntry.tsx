import { useEffect, useState } from 'react';
import { api } from '../services/api';
import type { TopicInfo } from '../types';
import { btnPrimary, btnSecondary, btnSmall, card, sectionLabel, textInput } from '../ui';
import Spinner from './Spinner';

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

  return (
    <div className="mx-auto w-full max-w-3xl space-y-5">
      {topics.length > 0 && (
        <section className={`${card} p-4`} aria-labelledby="examples-heading">
          <h2 id="examples-heading" className={sectionLabel}>Start from an example attempt (each has a mistake)</h2>
          <div className="mt-3 flex flex-wrap gap-2">
            {topics.map((t) => (
              <button key={t.id} type="button" className={btnSmall} onClick={() => fill(t)} disabled={loading}>
                {t.title}
              </button>
            ))}
          </div>
        </section>
      )}

      <form
        className={`${card} space-y-4 p-5`}
        onSubmit={(e) => { e.preventDefault(); setTouched(true); if (ok) onSubmit(question.trim(), lines); }}
      >
        <div>
          <label htmlFor="typed-question" className="block text-sm font-semibold text-slate-900">Question</label>
          <input
            id="typed-question"
            className={`${textInput} mt-1`}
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
            className={`${textInput} mt-1 min-h-40 font-mono`}
            value={work}
            placeholder={'a = 3, d = 4\na10 = 3 + 9 × 4\na10 = 39'}
            onChange={(e) => setWork(e.target.value)}
          />
          <p className="mt-1 text-xs text-slate-500">
            Write roots as sqrt(…), squares as ^2, and leave out the degree sign: 2 sin 30 + tan 60 cos 30.
          </p>
        </div>
        {touched && !ok && (
          <p role="alert" className="text-sm text-amber-800">Type the question and at least one line of working.</p>
        )}
        <div className="flex flex-wrap items-center justify-between gap-3">
          <button type="button" className={btnSecondary} onClick={onBack} disabled={loading}>
            <span aria-hidden="true">←</span> Back
          </button>
          <button type="submit" className={btnPrimary} disabled={loading}>
            {loading ? <><Spinner /> Checking…</> : <>Check my working <span aria-hidden="true">→</span></>}
          </button>
        </div>
      </form>
    </div>
  );
}
