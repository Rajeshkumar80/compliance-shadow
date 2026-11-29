import type { Severity } from '../types';

const STYLES: Record<Severity, string> = {
  critical: 'bg-red-100 text-red-800 ring-red-300',
  high: 'bg-orange-100 text-orange-800 ring-orange-300',
  medium: 'bg-amber-100 text-amber-800 ring-amber-300',
  low: 'bg-emerald-100 text-emerald-800 ring-emerald-300',
};

const LABELS: Record<Severity, string> = {
  critical: 'Critical',
  high: 'High',
  medium: 'Medium',
  low: 'Low',
};

export function SeverityBadge({ severity }: { severity: Severity }) {
  return (
    <span
      className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-semibold ring-1 ring-inset ${STYLES[severity]}`}
    >
      <span>{LABELS[severity]}</span>
      <span className="font-normal">severity</span>
    </span>
  );
}
