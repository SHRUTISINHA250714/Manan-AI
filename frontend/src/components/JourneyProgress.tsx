interface Props { current: number; labels: string[]; subLabel?: string }

/** The five-step learning journey. The filled bar animates as the student moves forward. */
export default function JourneyProgress({ current, labels, subLabel }: Props) {
  const pct = ((current - 1) / (labels.length - 1)) * 100;
  return (
    <nav aria-label="Learning progress" className="mx-auto w-full max-w-6xl pb-3">
      <p className="mb-2 text-xs font-medium text-slate-600 sm:hidden">
        Step {current} of {labels.length} · <span className="text-slate-900">{labels[current - 1]}</span>
        {subLabel && <span className="text-indigo-700"> · {subLabel}</span>}
      </p>
      <div className="relative">
        <div className="absolute inset-x-0 top-1/2 h-1 -translate-y-1/2 rounded-full bg-slate-200 sm:inset-x-3" aria-hidden="true">
          <div className="h-full rounded-full bg-indigo-600 transition-all duration-500 ease-out" style={{ width: `${pct}%` }} />
        </div>
        <ol className="relative hidden justify-between sm:flex">
          {labels.map((label, i) => {
            const n = i + 1;
            const done = n < current;
            const now = n === current;
            return (
              <li key={label} className="flex flex-col items-center" aria-current={now ? 'step' : undefined}>
                <span
                  className={`flex h-6 w-6 items-center justify-center rounded-full border-2 text-xs font-bold transition-colors duration-300 ${
                    done ? 'border-indigo-600 bg-indigo-600 text-white'
                      : now ? 'border-indigo-600 bg-white text-indigo-700 ring-4 ring-indigo-100'
                        : 'border-slate-300 bg-white text-slate-400'}`}
                >
                  <span aria-hidden="true">{done ? '✓' : n}</span>
                  <span className="sr-only">{`${label}${done ? ', done' : now ? ', current step' : ''}`}</span>
                </span>
              </li>
            );
          })}
        </ol>
        <div className="h-1 sm:hidden" />
      </div>
      <ol className="mt-1.5 hidden justify-between text-xs sm:flex" aria-hidden="true">
        {labels.map((label, i) => (
          <li key={label} className={`w-28 text-center first:text-left last:text-right ${
            i + 1 === current ? 'font-semibold text-slate-900' : i + 1 < current ? 'text-slate-600' : 'text-slate-400'}`}>
            {label}
            {i + 1 === current && subLabel && <span className="block font-normal text-indigo-700">{subLabel}</span>}
          </li>
        ))}
      </ol>
    </nav>
  );
}
