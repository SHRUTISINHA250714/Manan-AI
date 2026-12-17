// Shared Tailwind class strings so every screen uses the same buttons, cards and inputs.
// Theme: indigo -> violet, soft shadows, rounded corners, small lifts on hover (never on reduced motion).

export const focusRing =
  'focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500 focus-visible:ring-offset-2';

const btn =
  `inline-flex items-center justify-center gap-2 rounded-xl px-4 py-2.5 text-sm font-semibold ` +
  `transition-all duration-200 ease-out ${focusRing} disabled:cursor-not-allowed disabled:opacity-50 ` +
  `disabled:shadow-none disabled:translate-y-0 active:scale-[0.98]`;

export const btnPrimary =
  `${btn} btn-shine bg-gradient-to-r from-indigo-600 to-violet-600 text-white shadow-md shadow-indigo-500/25 ` +
  `hover:-translate-y-0.5 hover:shadow-lg hover:shadow-indigo-500/30 hover:from-indigo-500 hover:to-violet-500`;
export const btnSecondary =
  `${btn} border border-slate-300 bg-white text-slate-700 shadow-sm hover:-translate-y-0.5 hover:border-indigo-300 ` +
  `hover:text-indigo-700 hover:shadow-md active:bg-slate-50`;
export const btnGhost = `${btn} text-slate-600 hover:bg-indigo-50 hover:text-indigo-700 active:bg-indigo-100`;
export const btnSmall =
  `inline-flex items-center justify-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 ` +
  `text-xs font-semibold text-slate-700 shadow-sm transition-all duration-150 hover:border-indigo-300 hover:text-indigo-700 ` +
  `hover:bg-indigo-50/50 active:scale-[0.97] ${focusRing} disabled:cursor-not-allowed disabled:opacity-50`;

export const card =
  'rounded-2xl border border-slate-200/80 bg-white/90 shadow-[0_1px_2px_rgb(15_23_42/0.04),0_8px_24px_-12px_rgb(79_70_229/0.18)] backdrop-blur-sm';
/** A card you can click: lifts and glows on hover. */
export const cardHover = `${card} transition-all duration-200 hover:-translate-y-1 hover:border-indigo-200 hover:shadow-[0_18px_40px_-18px_rgb(79_70_229/0.45)]`;

export const textInput =
  'w-full min-w-0 rounded-xl border border-slate-300 bg-white px-3 py-2.5 text-base text-slate-900 shadow-sm ' +
  'placeholder:text-slate-400 transition-all duration-150 hover:border-slate-400 focus:border-indigo-500 focus:outline-none ' +
  'focus:ring-4 focus:ring-indigo-500/15 disabled:bg-slate-100 disabled:text-slate-500';

export const sectionLabel = 'text-xs font-semibold uppercase tracking-wider text-slate-500';
/** Small pill above a heading ("How it works"). */
export const eyebrow =
  'inline-flex items-center gap-1.5 rounded-full border border-indigo-200 bg-indigo-50 px-3 py-1 text-xs font-semibold text-indigo-700';
/** Indigo-to-violet text for one emphasised word in a heading. */
export const gradientText = 'bg-gradient-to-r from-indigo-600 to-violet-600 bg-clip-text text-transparent';
