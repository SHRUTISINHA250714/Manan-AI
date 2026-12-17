import type { Persona, Topic } from '../types';
import { btnPrimary, btnSecondary, card, sectionLabel } from '../ui';
import { Camera, Lightbulb, ScanSearch } from 'lucide-react';
import DemoPicker from './DemoPicker';
import MathBackdrop from './MathBackdrop';
import TutorAvatar from './TutorAvatar';

interface Props { onUpload: () => void; onType: () => void; onStart: (persona: Persona, topic: Topic) => void; loading: boolean }

const HOW = [
  { n: 1, Icon: Camera, title: 'Show your working', body: 'Photograph the question and every line of your attempt.' },
  { n: 2, Icon: ScanSearch, title: 'Find where it changed', body: 'Each line is checked against the one before it. A wrong method and a wrong sum are told apart.' },
  { n: 3, Icon: Lightbulb, title: 'Fix it, then finish it', body: 'One question at a time; then you finish your own solution and solve a new problem yourself.' },
];

export default function HomeView({ onUpload, onType, onStart, loading }: Props) {
  return (
    <div className="mx-auto w-full max-w-3xl space-y-8">
      <section className="relative overflow-hidden rounded-3xl bg-gradient-to-b from-indigo-50 via-white to-white px-4 pb-6 pt-6 text-center ring-1 ring-indigo-100 sm:pt-8">
        <MathBackdrop />
        <div className="relative mb-4 flex flex-col items-center justify-center gap-3 sm:flex-row sm:gap-4">
          <TutorAvatar size={104} mood="idle" />
          <p className="manan-bubble max-w-xs rounded-2xl border border-indigo-100 bg-white px-4 py-2.5 text-left text-sm text-slate-700 shadow-sm">
            Hi, I am <span className="font-semibold text-indigo-700">Manan</span>. Show me your working and I will help you
            find where it changed. I will not just give you the answer.
          </p>
        </div>
        <p className="relative text-sm font-semibold text-indigo-700">Class 10 · Equations, AP, coordinates, trigonometry, interest</p>
        <h1 className="relative mt-2 text-3xl font-bold tracking-tight text-slate-900 sm:text-4xl">
          Find where your thinking changed
        </h1>
        <p className="relative mx-auto mt-3 max-w-prose text-base text-slate-600">
          MANAN AI does not hand you the answer. It finds the first line that changed your solution, tests
          why, and helps you fix it yourself.
        </p>
        <div className="relative mt-6 flex flex-wrap items-center justify-center gap-3">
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
            <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-indigo-500 to-violet-500 text-white shadow-sm">
              <h.Icon aria-hidden="true" className="h-5 w-5" />
            </span>
            <p className="mt-2 font-semibold text-slate-900"><span className="text-indigo-600">{h.n}.</span> {h.title}</p>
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
