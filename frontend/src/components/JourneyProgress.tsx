import { Camera, Check, ClipboardCheck, FlaskConical, Home, Trophy, type LucideIcon } from 'lucide-react';

interface Props { current: number; labels: string[]; subLabel?: string }

const ICONS: LucideIcon[] = [Home, Camera, ClipboardCheck, FlaskConical, Trophy];

/** The five-step learning journey. The bar fills (with a slow shimmer) as the student moves forward. */
export default function JourneyProgress({ current, labels, subLabel }: Props) {
  const pct = ((current - 1) / (labels.length - 1)) * 100;
  return (
    <nav aria-label="Learning progress" className="mx-auto w-full max-w-6xl pb-3">
      <p className="mb-2 text-xs font-medium text-slate-600 sm:hidden">
        Step {current} of {labels.length} · <span className="text-slate-900">{labels[current - 1]}</span>
        {subLabel && <span className="text-indigo-700"> · {subLabel}</span>}
      </p>
      <div className="relative">
        <div className="absolute inset-x-0 top-1/2 h-1.5 -translate-y-1/2 overflow-hidden rounded-full bg-slate-200/80 sm:inset-x-4" aria-hidden="true">
          <div className="bar-shimmer h-full rounded-full transition-all duration-700 ease-out" style={{ width: `${pct}%` }} />
        </div>
        <ol className="relative hidden justify-between sm:flex">
          {labels.map((label, i) => {
            const n = i + 1;
            const done = n < current;
            const now = n === current;
            const Icon = ICONS[i] ?? Home;
            return (
              <li key={label} className="flex flex-col items-center" aria-current={now ? 'step' : undefined}>
                <span
                  className={`flex h-8 w-8 items-center justify-center rounded-full border-2 transition-all duration-500 ${
                    done ? 'border-transparent bg-gradient-to-br from-indigo-600 to-violet-600 text-white shadow-md shadow-indigo-500/30'
                      : now ? 'ping-ring scale-110 border-indigo-600 bg-white text-indigo-700'
                        : 'border-slate-300 bg-white text-slate-400'}`}
                >
                  {done ? <Check aria-hidden="true" className="pop-in h-4 w-4" strokeWidth={3} /> : <Icon aria-hidden="true" className="h-4 w-4" />}
                  <span className="sr-only">{`${label}${done ? ', done' : now ? ', current step' : ''}`}</span>
                </span>
              </li>
            );
          })}
        </ol>
        <div className="h-1.5 sm:hidden" />
      </div>
      <ol className="mt-1.5 hidden justify-between text-xs sm:flex" aria-hidden="true">
        {labels.map((label, i) => (
          <li key={label} className={`w-28 text-center transition-colors duration-300 first:text-left last:text-right ${
            i + 1 === current ? 'font-semibold text-slate-900' : i + 1 < current ? 'text-slate-600' : 'text-slate-400'}`}>
            {label}
            {i + 1 === current && subLabel && <span className="fade-in block font-medium text-indigo-700">{subLabel}</span>}
          </li>
        ))}
      </ol>
    </nav>
  );
}
