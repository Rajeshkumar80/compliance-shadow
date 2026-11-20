import { useEffect, useMemo, useState } from 'react';
import { BackendOfflineBanner } from '../components/BackendOfflineBanner';
import { EmptyState } from '../components/EmptyState';
import { LoadingState } from '../components/LoadingState';
import { listRules } from '../services/rules';
import type { RegulatoryRule } from '../types';

const JURISDICTIONS = [
  { code: '', label: 'All jurisdictions' },
  { code: 'IN', label: 'India' },
  { code: 'EU', label: 'European Union' },
  { code: 'US', label: 'United States' },
];

const JURISDICTION_STYLES: Record<string, string> = {
  IN: 'bg-amber-100 text-amber-800 ring-amber-200',
  EU: 'bg-sky-100 text-sky-800 ring-sky-200',
  US: 'bg-violet-100 text-violet-800 ring-violet-200',
};

const jurisdictionLabel = (code?: string | null) =>
  JURISDICTIONS.find((item) => item.code === code)?.label ?? code ?? 'Unspecified';

export function Rules() {
  const [rules, setRules] = useState<RegulatoryRule[]>([]);
  const [jurisdiction, setJurisdiction] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    listRules()
      .then((page) => active && setRules(page.items))
      .catch((err) => { if (active) setError(err instanceof Error ? err.message : 'Failed to load'); })
      .finally(() => active && setLoading(false));
    return () => {
      active = false;
    };
  }, []);

  const counts = useMemo(() => {
    const map: Record<string, number> = {};
    for (const rule of rules) {
      const code = rule.jurisdiction ?? '';
      map[code] = (map[code] ?? 0) + 1;
    }
    return map;
  }, [rules]);

  const visible = jurisdiction
    ? rules.filter((rule) => rule.jurisdiction === jurisdiction)
    : rules;

  if (loading) {
    return <LoadingState label="Loading rule library…" />;
  }

  return (
    <div className="space-y-5">
      {error && <BackendOfflineBanner />}
      <div>
        <h2 className="text-base font-semibold">Compliance rule library</h2>
        <p className="mt-1 text-sm text-slate-600">
          Every rule in the workspace across India, the European Union, and the United
          States, with its clause-level evidence. Summaries are technical indicators, not
          legal advice — confirm against the source before acting.
        </p>
      </div>

      <div className="flex flex-wrap gap-2">
        {JURISDICTIONS.map((item) => {
          const count = item.code ? (counts[item.code] ?? 0) : rules.length;
          return (
            <button
              key={item.code || 'all'}
              type="button"
              onClick={() => setJurisdiction(item.code)}
              className={`rounded-full px-3 py-1.5 text-xs font-medium ring-1 ring-inset transition ${
                jurisdiction === item.code
                  ? 'bg-brand-600 text-white ring-brand-600'
                  : 'bg-white text-slate-600 ring-slate-200 hover:bg-slate-50'
              }`}
            >
              {item.label} · {count}
            </button>
          );
        })}
      </div>

      {visible.length === 0 ? (
        <EmptyState
          title="No rules for this jurisdiction"
          detail="Run a source sync or seed the demo data to populate the library."
        />
      ) : (
        <div className="grid gap-4 xl:grid-cols-2">
          {visible.map((rule) => (
            <article
              key={`${rule.rule_id}-${rule.version_label ?? 'v1'}`}
              className="flex flex-col rounded-lg border border-slate-200 bg-white p-5"
            >
              <div className="flex flex-wrap items-center gap-2">
                <span
                  className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-semibold uppercase tracking-wide ring-1 ring-inset ${
                    JURISDICTION_STYLES[rule.jurisdiction ?? ''] ??
                    'bg-slate-100 text-slate-700 ring-slate-200'
                  }`}
                >
                  {jurisdictionLabel(rule.jurisdiction)}
                </span>
                <span
                  className={`rounded-full px-2.5 py-0.5 text-xs font-medium ring-1 ring-inset ${
                    rule.status === 'candidate'
                      ? 'bg-amber-50 text-amber-800 ring-amber-200'
                      : 'bg-emerald-50 text-emerald-700 ring-emerald-200'
                  }`}
                >
                  {rule.status ?? 'active'}
                </span>
                <span className="ml-auto font-mono text-xs text-slate-500">
                  {rule.rule_id} · {rule.version_label ?? 'v1'}
                </span>
              </div>

              <h3 className="mt-3 text-sm font-semibold text-slate-900">{rule.title}</h3>
              <p className="mt-1 text-sm text-slate-700">{rule.obligation}</p>

              <p className="mt-3 text-xs text-slate-500">
                Effective {rule.effective_date ?? 'date not stated'}
              </p>

              {rule.evidence.length > 0 && (
                <div className="mt-3 space-y-2 border-t border-slate-200 pt-3">
                  {rule.evidence.map((item) => (
                    <div key={item.evidence_id} className="text-xs text-slate-600">
                      <div className="flex flex-wrap gap-x-3 text-slate-500">
                        {item.document_version && (
                          <span>version {item.document_version}</span>
                        )}
                        {typeof item.page === 'number' && <span>page {item.page}</span>}
                        {item.clause_reference && (
                          <span>clause {item.clause_reference}</span>
                        )}
                        {item.source_url && (
                          <a
                            href={item.source_url}
                            target="_blank"
                            rel="noreferrer"
                            className="text-brand-600 hover:underline"
                          >
                            source
                          </a>
                        )}
                      </div>
                      {item.supporting_excerpt && (
                        <p className="mt-1 border-l-2 border-brand-500 pl-3 text-slate-700">
                          {item.supporting_excerpt}
                        </p>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </article>
          ))}
        </div>
      )}
    </div>
  );
}
