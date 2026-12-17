// Display rules for statuses. Colour is never the only signal: every status has words and an icon.
import type { HypState, StepStatus } from './types';

interface StatusStyle { label: (idx: number) => string; icon: string; chip: string; accent: string }

export const STEP_STATUS: Record<StepStatus, StatusStyle> = {
  correct: { label: () => 'ok', icon: '✓', chip: 'border-emerald-200 bg-emerald-50 text-emerald-800', accent: 'border-l-emerald-500' },
  first_error: { label: () => 'Check this step', icon: '!', chip: 'border-amber-300 bg-amber-50 text-amber-900', accent: 'border-l-amber-500' },
  later_error: { label: () => 'Check this step too', icon: '!', chip: 'border-orange-300 bg-orange-50 text-orange-900', accent: 'border-l-orange-500' },
  consequential: { label: (i) => `Follows from line ${i}`, icon: '↳', chip: 'border-slate-200 bg-slate-100 text-slate-700', accent: 'border-l-slate-400' },
  uncertain: { label: () => 'Could not read', icon: '?', chip: 'border-gray-300 bg-gray-100 text-gray-700', accent: 'border-l-gray-400' },
  unsupported: { label: () => 'Not checked', icon: '–', chip: 'border-violet-200 bg-violet-50 text-violet-800', accent: 'border-l-violet-500' },
};

export const HYP_STATE: Record<HypState, { label: string; chip: string }> = {
  open: { label: 'open', chip: 'border-slate-200 bg-slate-100 text-slate-700' },
  leaning: { label: 'leaning', chip: 'border-blue-200 bg-blue-50 text-blue-800' },
  supported: { label: 'supported', chip: 'border-emerald-200 bg-emerald-50 text-emerald-800' },
  weakened: { label: 'weakened', chip: 'border-amber-200 bg-amber-50 text-amber-900' },
  ruled_out: { label: 'ruled out', chip: 'border-slate-200 bg-slate-50 text-slate-500 line-through' },
};

export const RUNG_LABEL: Record<string, string> = {
  counterexample: 'Test the rule',
  representation: 'Another view',
  prerequisite: 'Warm-up',
  faded_example: 'Worked examples',
};

export function struggleWord(n: number): string {
  return n >= 3 ? 'high' : n >= 1 ? 'medium' : 'low';
}

/** How the three kinds of mistake are shown. A logic error is the one re-checking arithmetic cannot find. */
export const ERROR_TYPE: Record<string, { label: string; chip: string; hint: string }> = {
  calculation: { label: 'Calculation slip', chip: 'border-sky-200 bg-sky-50 text-sky-800',
    hint: 'The method fits; a number went wrong.' },
  rule: { label: 'Rule error', chip: 'border-rose-200 bg-rose-50 text-rose-800',
    hint: 'A rule or formula is misremembered.' },
  method: { label: 'Logic error', chip: 'border-amber-300 bg-amber-50 text-amber-900',
    hint: 'The numbers are right for a method that does not fit the situation.' },
  basics: { label: 'Gap in the basics', chip: 'border-slate-200 bg-slate-100 text-slate-700',
    hint: 'Something earlier is not yet secure.' },
};
