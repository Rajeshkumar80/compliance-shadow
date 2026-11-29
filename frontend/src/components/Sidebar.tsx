import type { View } from '../types';

const ITEMS = [
  { id: 'login', label: 'Org Profile', hint: 'Session & filters' },
  { id: 'rules', label: 'Rules', hint: 'Regulation library' },
  { id: 'analyse', label: 'Analyse document', hint: 'Policy screening' },
  { id: 'scan', label: 'Scan repo', hint: 'Static code checks' },
  { id: 'review', label: 'Review', hint: 'Human decisions' },
] as const;

interface SidebarProps {
  active: string;
  onSelect: (id: View) => void;
}

export function Sidebar({ active, onSelect }: SidebarProps) {
  return (
    <aside className="w-64 shrink-0 border-r border-slate-200 bg-white">
      <div className="border-b border-slate-200 px-6 py-5">
        <p className="text-lg font-bold text-indigo-700">Compliance Shadow</p>
        <p className="mt-1 text-xs text-slate-500">India-only · evidence first</p>
      </div>
      <nav className="space-y-1 p-3" aria-label="Main navigation">
        {ITEMS.map((item) => (
          <button
            key={item.id}
            type="button"
            onClick={() => onSelect(item.id)}
            aria-current={active === item.id ? 'page' : undefined}
            className={`w-full rounded-lg px-4 py-3 text-left transition ${
              active === item.id
                ? 'bg-indigo-50 text-indigo-800 ring-1 ring-indigo-200'
                : 'text-slate-700 hover:bg-slate-50'
            }`}
          >
            <span className="block text-sm font-semibold">{item.label}</span>
            <span className="block text-xs text-slate-500">{item.hint}</span>
          </button>
        ))}
      </nav>
    </aside>
  );
}
