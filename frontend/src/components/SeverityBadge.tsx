import type { Severity } from '../types';

const STYLES: Record<Severity, string> = {
  critical: 'bg-sev-critical/20 text-red-200 ring-sev-critical/50',
  high: 'bg-sev-high/20 text-orange-200 ring-sev-high/50',
  medium: 'bg-sev-medium/20 text-amber-200 ring-sev-medium/50',
  low: 'bg-sev-low/20 text-emerald-200 ring-sev-low/50',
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
