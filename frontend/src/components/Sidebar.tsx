import type { View } from '../types';

const ITEMS = [
  { id: 'rules', label: 'Rules', hint: 'Regulation library' },
  { id: 'analyse', label: 'Analyse document', hint: 'Policy screening' },
  { id: 'sources', label: 'Sources', hint: 'Official web portals' },
  { id: 'ml', label: 'ML Pipeline', hint: 'Clause model & annotation' },
  { id: 'scan', label: 'Scan repo', hint: 'Static code checks' },
  { id: 'review', label: 'Review', hint: 'Human decisions' },
  { id: 'security', label: 'Security', hint: 'Audit logs & backups' },
] as const;

interface SidebarProps {
  active: string;
  onSelect: (id: View) => void;
}

export function Sidebar({ active, onSelect }: SidebarProps) {
  return (
    <aside className="w-64 shrink-0 border-r border-border bg-surface">
      <div className="border-b border-border px-6 py-5">
        <p className="text-lg font-bold text-primary">Compliance Shadow</p>
        <p className="mt-1 text-xs text-muted">India-only · evidence first</p>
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
                ? 'bg-primary/15 text-primary ring-1 ring-primary/40'
                : 'text-text hover:bg-surfaceHover'
            }`}
          >
            <span className="block text-sm font-semibold">{item.label}</span>
            <span className="block text-xs text-muted">{item.hint}</span>
          </button>
        ))}
      </nav>
    </aside>
  );
}
