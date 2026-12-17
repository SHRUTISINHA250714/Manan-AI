// Shared Tailwind class strings so every screen uses the same buttons, cards and inputs.

export const focusRing =
  'focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500 focus-visible:ring-offset-2';

const btn =
  `inline-flex items-center justify-center gap-2 rounded-xl px-4 py-2.5 text-sm font-semibold ` +
  `transition-colors duration-150 ${focusRing} disabled:cursor-not-allowed disabled:opacity-50`;

export const btnPrimary = `${btn} bg-indigo-600 text-white shadow-sm hover:bg-indigo-700 active:bg-indigo-800`;
export const btnSecondary = `${btn} border border-slate-300 bg-white text-slate-700 hover:bg-slate-50 active:bg-slate-100`;
export const btnGhost = `${btn} text-slate-600 hover:bg-slate-100 active:bg-slate-200`;
export const btnSmall =
  `inline-flex items-center justify-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 ` +
  `text-xs font-semibold text-slate-700 transition-colors hover:bg-slate-50 active:bg-slate-100 ${focusRing} ` +
  `disabled:cursor-not-allowed disabled:opacity-50`;

export const card = 'rounded-2xl border border-slate-200 bg-white shadow-sm';

export const textInput =
  'w-full min-w-0 rounded-xl border border-slate-300 bg-white px-3 py-2.5 text-base text-slate-900 ' +
  'placeholder:text-slate-400 transition-colors focus:border-indigo-500 focus:outline-none ' +
  'focus:ring-2 focus:ring-indigo-500/30 disabled:bg-slate-100 disabled:text-slate-500';

export const sectionLabel = 'text-xs font-semibold uppercase tracking-wide text-slate-500';
