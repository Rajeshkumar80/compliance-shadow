import { NavLink } from 'react-router-dom';

const items = [
  { to: '/', label: 'Dashboard', end: true },
  { to: '/rules', label: 'Rule library' },
  { to: '/check', label: 'Document check' },
  { to: '/repo', label: 'Repository scan' },
  { to: '/findings', label: 'Findings' },
  { to: '/approvals', label: 'Evidence & approvals' },
];

export function Sidebar() {
  return (
    <aside className="flex w-64 shrink-0 flex-col border-r border-slate-200 bg-white text-slate-800">
      <div className="border-b border-slate-200 px-5 py-5">
        <p className="text-sm font-semibold uppercase tracking-widest text-brand-700">
          Compliance Shadow
        </p>
        <p className="mt-1 text-xs text-slate-500">
          Regulatory + source-code intelligence
        </p>
      </div>
      <nav className="flex-1 space-y-1 p-3">
        {items.map((item) => (
          <NavLink
            key={item.to}
            to={item.to}
            end={item.end}
            className={({ isActive }) =>
              `block rounded-md px-3 py-2 text-sm font-medium transition ${
                isActive
                  ? 'bg-brand-50 text-brand-700 font-semibold'
                  : 'text-slate-600 hover:bg-slate-50 hover:text-brand-700'
              }`
            }
          >
            {item.label}
          </NavLink>
        ))}
      </nav>
      <div className="border-t border-slate-200 p-4 text-xs text-slate-400">
        Decision support only. Findings are technical indicators, not legal advice.
      </div>
    </aside>
  );
}
