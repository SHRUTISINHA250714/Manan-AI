import { Code2, EyeOff, Lock, ShieldCheck } from 'lucide-react';
import TutorAvatar from './TutorAvatar';

const PROMISES = [
  { Icon: EyeOff, text: 'Photos are read once and never stored' },
  { Icon: Lock, text: 'Answers stay on the server until you have earned them' },
  { Icon: ShieldCheck, text: 'Every step is checked by exact maths, not guessed by AI' },
];

/** Site footer on every page except the full-height Misconception Lab. */
export default function SiteFooter() {
  return (
    <footer className="mt-12 border-t border-slate-200/80 bg-white/70 backdrop-blur">
      <div className="mx-auto grid w-full max-w-6xl gap-8 px-4 py-8 sm:px-6 md:grid-cols-[1.2fr_1fr_1fr]">
        <div>
          <div className="flex items-center gap-2.5">
            <TutorAvatar size={36} still />
            <p className="text-base font-bold tracking-tight text-slate-900">MANAN AI</p>
          </div>
          <p className="mt-3 max-w-sm text-sm text-slate-600">
            A maths tutor for Class 10 that finds where your thinking changed, tests why, and helps you fix it yourself.
          </p>
        </div>
        <div>
          <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">Your work is safe</p>
          <ul className="mt-3 space-y-2">
            {PROMISES.map(({ Icon, text }) => (
              <li key={text} className="flex items-start gap-2 text-sm text-slate-600">
                <Icon aria-hidden="true" className="mt-0.5 h-4 w-4 shrink-0 text-indigo-500" />{text}
              </li>
            ))}
          </ul>
        </div>
        <div>
          <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">Built with</p>
          <p className="mt-3 text-sm text-slate-600">React, Tailwind CSS, FastAPI, SymPy and Google Gemini.</p>
          <a href="https://github.com/SHRUTISINHA250714/Manan-AI" target="_blank" rel="noreferrer"
            className="mt-3 inline-flex items-center gap-1.5 rounded-lg text-sm font-semibold text-indigo-700 hover:text-indigo-900 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500">
            <Code2 aria-hidden="true" className="h-4 w-4" /> Source code
          </a>
        </div>
      </div>
      <p className="border-t border-slate-200/70 px-4 py-4 text-center text-xs text-slate-500">
        Demo students are simulated and always labelled. MANAN AI is a prototype, not a replacement for a teacher.
      </p>
    </footer>
  );
}
