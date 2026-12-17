import type { Persona } from '../types';
import { btnPrimary, card, sectionLabel } from '../ui';
import DemoPicker from './DemoPicker';

interface Props { onUpload: () => void; onStart: (persona: Persona) => void; loading: boolean }

const HOW = [
  { n: 1, title: 'Show your working', body: 'Photograph the question and every line of your attempt.' },
  { n: 2, title: 'Find where it changed', body: 'Each line is checked against the one before it. Nothing is guessed.' },
  { n: 3, title: 'Test the idea, then fix it', body: 'One question at a time, until you can solve a new problem yourself.' },
];

export default function HomeView({ onUpload, onStart, loading }: Props) {
  return (
    <div className="mx-auto w-full max-w-3xl space-y-8">
      <section className="pt-2 text-center sm:pt-6">
        <p className="text-sm font-semibold text-indigo-700">Class 10 · Linear equations</p>
        <h1 className="mt-2 text-3xl font-bold tracking-tight text-slate-900 sm:text-4xl">
          Find where your thinking changed
        </h1>
        <p className="mx-auto mt-3 max-w-prose text-base text-slate-600">
          MANAN AI does not hand you the answer. It finds the first line that changed your solution, tests
          why, and helps you fix it yourself.
        </p>
        <button type="button" className={`${btnPrimary} mt-6 px-6 py-3 text-base`} onClick={onUpload} disabled={loading}>
          Upload my working <span aria-hidden="true">→</span>
        </button>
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
        <p className="mb-4 mt-1 text-sm text-slate-600">
          Both start from the same photo of <span className="font-medium text-slate-900">2(x + 3) = 14</span>.
          Press “Play next” to watch the tutor work, one turn at a time.
        </p>
        <DemoPicker onStart={onStart} disabled={loading} />
      </section>
    </div>
  );
}
