import { useState, type KeyboardEvent } from 'react';
import { focusRing } from '../ui';
import BlocksVisual from './BlocksVisual';
import Maths from './Maths';

export interface Views {
  symbolic: { from: string; to: string };
  table: { columns: string[]; rows: string[][] };
  blocks: { groups: number; b: number } | null;
}

type Tab = 'symbolic' | 'table' | 'blocks';

/** The same idea shown three ways: symbols, a number table and blocks. */
export default function RepresentationTabs({ views }: { views: Views }) {
  const tabs: { id: Tab; label: string }[] = [
    { id: 'symbolic', label: 'Symbols' },
    { id: 'table', label: 'Number table' },
    ...(views.blocks ? [{ id: 'blocks' as Tab, label: 'Blocks' }] : []),
  ];
  const [tab, setTab] = useState<Tab>('table');

  const onKey = (e: KeyboardEvent) => {
    const i = tabs.findIndex((t) => t.id === tab);
    const n = e.key === 'ArrowRight' ? (i + 1) % tabs.length : e.key === 'ArrowLeft' ? (i - 1 + tabs.length) % tabs.length : -1;
    if (n < 0) return;
    e.preventDefault();
    setTab(tabs[n].id);
    document.getElementById(`rep-tab-${tabs[n].id}`)?.focus();
  };

  return (
    <div className="rounded-xl border border-slate-200 bg-white">
      <div role="tablist" aria-label="Ways to see it" className="flex gap-1 border-b border-slate-200 p-1" onKeyDown={onKey}>
        {tabs.map((t) => (
          <button key={t.id} id={`rep-tab-${t.id}`} role="tab" type="button" aria-selected={tab === t.id}
            aria-controls={`rep-panel-${t.id}`} tabIndex={tab === t.id ? 0 : -1} onClick={() => setTab(t.id)}
            className={`rounded-lg px-3 py-1.5 text-sm font-medium transition-colors ${focusRing} ${
              tab === t.id ? 'bg-indigo-50 text-indigo-800' : 'text-slate-600 hover:bg-slate-50'}`}>
            {t.label}
          </button>
        ))}
      </div>
      <div id={`rep-panel-${tab}`} role="tabpanel" aria-labelledby={`rep-tab-${tab}`} className="fade-in p-3" key={tab}>
        {tab === 'symbolic' && (
          <p className="flex flex-wrap items-center gap-2 text-lg text-slate-900">
            <Maths text={views.symbolic.from} /><span aria-hidden="true" className="text-slate-400">→</span><Maths text={views.symbolic.to} />
          </p>
        )}
        {tab === 'table' && (
          <div className="overflow-x-auto">
            <table className="w-full min-w-max border-collapse text-sm">
              <thead>
                <tr>
                  {views.table.columns.map((c) => (
                    <th key={c} scope="col" className={`border-b border-slate-200 px-2 py-1.5 text-left font-semibold ${
                      c.includes('(your rule)') ? 'bg-amber-50 text-amber-900' : 'text-slate-700'}`}>{c}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {views.table.rows.map((r, i) => (
                  <tr key={i}>
                    {r.map((cell, j) => (
                      <td key={j} className={`border-b border-slate-100 px-2 py-1.5 tabular-nums ${
                        views.table.columns[j]?.includes('(your rule)') ? 'bg-amber-50 text-amber-900' : 'text-slate-800'}`}>{cell}</td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        {tab === 'blocks' && views.blocks && <BlocksVisual groups={views.blocks.groups} b={views.blocks.b} />}
      </div>
    </div>
  );
}
