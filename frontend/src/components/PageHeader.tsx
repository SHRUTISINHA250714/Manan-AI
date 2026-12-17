import type { ReactNode } from 'react';
import type { LucideIcon } from 'lucide-react';
import { eyebrow } from '../ui';

interface Props { icon: LucideIcon; step?: string; title: ReactNode; subtitle?: ReactNode; width?: string; aside?: ReactNode }

/** The top of every inner page: an icon tile, a step pill, the title and one line of help. */
export default function PageHeader({ icon: Icon, step, title, subtitle, width = 'max-w-4xl', aside }: Props) {
  return (
    <div className={`mx-auto mb-6 flex w-full ${width} flex-wrap items-center gap-4`}>
      <span aria-hidden="true" className="pop-in flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl bg-gradient-to-br from-indigo-500 to-violet-600 text-white shadow-lg shadow-indigo-500/30">
        <Icon className="h-6 w-6" />
      </span>
      <div className="min-w-0 flex-1">
        {step && <p className={`${eyebrow} mb-1.5 px-2.5 py-0.5`}>{step}</p>}
        <h1 className="text-2xl font-bold tracking-tight text-slate-900 sm:text-3xl">{title}</h1>
        {subtitle && <p className="mt-1 text-sm text-slate-600 sm:text-base">{subtitle}</p>}
      </div>
      {aside}
    </div>
  );
}
