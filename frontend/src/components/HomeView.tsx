import type { Persona, Topic } from '../types';
import { btnPrimary, btnSecondary, card, sectionLabel } from '../ui';
import DemoPicker from './DemoPicker';

interface Props { onUpload: () => void; onType: () => void; onStart: (persona: Persona, topic: Topic) => void; loading: boolean }

const HOW = [
  { n: 1, title: 'Show your working', body: 'Photograph the question and every line of your attempt.' },
  { n: 2, title: 'Find where it changed', body: 'Each line is checked against the one before it. Nothing is guessed.' },
  { n: 3, title: 'Test the idea, then fix it', body: 'One question at a time, until you can solve a new problem yourself.' },
];

export default function HomeView({ onUpload, onType, onStart, loading }: Props) {
  return (
    <div className="mx-auto w-full max-w-3xl space-y-8">
      <section className="pt-2 text-center sm:pt-6">
        <p className="text-sm font-semibold text-indigo-700">Class 10 · Equations, AP, coordinate geometry, trigonometry</p>
        <h1 className="mt-2 text-3xl font-bold tracking-tight text-slate-900 sm:text-4xl">
          Find where your thinking changed
        </h1>
        <p className="mx-auto mt-3 max-w-prose text-base text-slate-600">
          MANAN AI does not hand you the answer. It finds the first line that changed your solution, tests
          why, and helps you fix it yourself.
        </p>
        <div className="mt-6 flex flex-wrap items-center justify-center gap-3">
          <button type="button" className={`${btnPrimary} px-6 py-3 text-base`} onClick={onUpload} disabled={loading}>
            Upload my working <span aria-hidden="true">→</span>
          </button>
          <button type="button" className={`${btnSecondary} px-5 py-3 text-base`} onClick={onType} disabled={loading}>
            Type it instead
          </button>
        </div>
      </section>

      <ol className="grid gap-3 sm:grid-cols-3">
        {HOW.map((h) => (
          <li key={h.n} className={`${card} p-4`}>
            <span className="flex h-7 w-7 items-center justify-center rounded-full bg-indigo-50 text-sm font-bold text-indigo-700">{h.n}</span>
            <p className="mt-2 font-semibold text-slate-900">{h.title}</p>
            <p className="mt-1 text-sm text-slate-600">{h.body}</p>
          </li>
        ))}
      </ol>

      <section aria-labelledby="demo-heading" className={`${card} p-5`}>
        <h2 id="demo-heading" className={sectionLabel}>Or try a demo student</h2>
        <p className="mb-3 mt-1 text-sm text-slate-600">Pick a topic, then a student.</p>
        <DemoPicker onStart={onStart} disabled={loading} />
      </section>
    </div>
  );
}
