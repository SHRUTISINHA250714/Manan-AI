import { useEffect, useRef, useState, type KeyboardEvent, type ReactNode } from 'react';
import { card, focusRing } from '../ui';

type Tab = 'steps' | 'tutor' | 'evidence';

interface Props {
  steps: ReactNode;
  tutor: ReactNode;
  evidence: ReactNode;
  stepsKey: string;        // changes when the steps panel has news (shows a dot on phones)
  evidenceKey: string;
}

const TABS: { id: Tab; label: string }[] = [
  { id: 'steps', label: 'Steps' },
  { id: 'tutor', label: 'Tutor' },
  { id: 'evidence', label: 'Evidence' },
];

/** The Misconception Lab: three tabs on phones, two columns on tablets, three columns on laptops. */
export default function Workspace({ steps, tutor, evidence, stepsKey, evidenceKey }: Props) {
  const [tab, setTab] = useState<Tab>('tutor');
  const [dots, setDots] = useState<Record<Tab, boolean>>({ steps: false, tutor: false, evidence: false });
  const prev = useRef({ stepsKey, evidenceKey });

  useEffect(() => {
    const p = prev.current;
    setDots((d) => ({
      ...d,
      steps: d.steps || (p.stepsKey !== stepsKey && tab !== 'steps'),
      evidence: d.evidence || (p.evidenceKey !== evidenceKey && tab !== 'evidence'),
    }));
    prev.current = { stepsKey, evidenceKey };
  }, [stepsKey, evidenceKey]);                              // eslint-disable-line react-hooks/exhaustive-deps

  const choose = (t: Tab) => { setTab(t); setDots((d) => ({ ...d, [t]: false })); };
  const onKey = (e: KeyboardEvent) => {
    const i = TABS.findIndex((t) => t.id === tab);
    const n = e.key === 'ArrowRight' ? (i + 1) % 3 : e.key === 'ArrowLeft' ? (i + 2) % 3 : -1;
    if (n < 0) return;
    e.preventDefault();
    choose(TABS[n].id);
    document.getElementById(`ws-tab-${TABS[n].id}`)?.focus();
  };

  const panel = (id: Tab, order: string, content: ReactNode, extra = '') => (
    <section id={`ws-panel-${id}`} role="tabpanel" aria-labelledby={`ws-tab-${id}`}
      className={`${tab === id ? 'fade-in flex' : 'hidden'} ${card} min-h-0 min-w-0 flex-col p-4 md:flex ${order} ${extra}`}>
      {content}
    </section>
  );

  return (
    <div className="flex min-h-0 flex-col lg:h-full">
      <div role="tablist" aria-label="Misconception Lab panels" onKeyDown={onKey}
        className="sticky top-0 z-20 -mx-4 mb-3 flex gap-1 border-b border-slate-200 bg-slate-50/95 px-4 py-2 backdrop-blur md:hidden">
        {TABS.map((t) => (
          <button key={t.id} id={`ws-tab-${t.id}`} role="tab" type="button" aria-selected={tab === t.id}
            aria-controls={`ws-panel-${t.id}`} tabIndex={tab === t.id ? 0 : -1} onClick={() => choose(t.id)}
            className={`relative flex-1 rounded-lg px-3 py-2 text-sm font-semibold transition-colors ${focusRing} ${
              tab === t.id ? 'bg-white text-indigo-700 shadow-sm' : 'text-slate-600 hover:bg-white/60'}`}>
            {t.label}
            {dots[t.id] && <span className="absolute right-2 top-2 h-2 w-2 rounded-full bg-indigo-500" aria-label="updated" />}
          </button>
        ))}
      </div>

      <div className="grid min-h-0 flex-1 gap-4 md:grid-cols-[minmax(0,1.5fr)_minmax(0,1fr)] lg:grid-cols-[minmax(0,1fr)_minmax(0,1.5fr)_minmax(0,1fr)]">
        {panel('steps', 'md:order-2 lg:order-1', steps, 'lg:overflow-y-auto')}
        {panel('tutor', 'md:order-1 md:row-span-2 lg:order-2 lg:row-span-1', tutor, 'lg:overflow-hidden')}
        {panel('evidence', 'md:order-3', evidence, 'lg:overflow-y-auto')}
      </div>
    </div>
  );
}
