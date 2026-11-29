import { useEffect, useState } from 'react';
import { listRules } from '../api';
import type { OrgProfile, Rule } from '../types';

interface RulesPageProps {
  orgProfile?: OrgProfile | null;
}

export function RulesPage({ orgProfile }: RulesPageProps) {
  const [rules, setRules] = useState<Rule[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [useProfileFilter, setUseProfileFilter] = useState(Boolean(orgProfile));

  useEffect(() => {
    let active = true;
    setLoading(true);
    const filters =
      useProfileFilter && orgProfile
        ? { size_class: orgProfile.size_class, sector: orgProfile.sector }
        : undefined;
    listRules(filters)
      .then((page) => {
        if (active) setRules(page.items);
      })
      .catch((err: unknown) => {
        if (active) setError(err instanceof Error ? err.message : 'Could not load rules');
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [orgProfile, useProfileFilter]);

  return (
    <section>
      <header className="mb-6 flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Rule library</h1>
          <p className="mt-1 text-sm text-slate-600">
            Quotable Indian regulatory rules from official sources. Every rule links back to its source.
          </p>
        </div>
        {orgProfile && (
          <button
            type="button"
            onClick={() => setUseProfileFilter((prev) => !prev)}
            className="rounded-lg border border-indigo-200 bg-indigo-50 px-3 py-1.5 text-xs font-semibold text-indigo-700"
          >
            {useProfileFilter
              ? `Filtered: ${orgProfile.size_class} · ${orgProfile.sector} (Show all)`
              : 'Filter by Org Profile'}
          </button>
        )}
      </header>

      {loading && <p className="text-sm text-slate-500">Loading rules…</p>}
      {error && (
        <p className="rounded-lg bg-red-50 p-4 text-sm text-red-700">{error}</p>
      )}

      {!loading && !error && rules.length === 0 && (
        <div className="rounded-xl border border-dashed border-slate-300 bg-white p-10 text-center">
          <p className="font-medium text-slate-700">No rules loaded yet</p>
          <p className="mt-1 text-sm text-slate-500">
            Run the extraction pipeline, then reload this page.
          </p>
        </div>
      )}

      <div className="grid gap-3">
        {rules.map((rule) => (
          <article
            key={rule.rule_id}
            className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm"
          >
            <div className="flex flex-wrap items-center gap-2">
              <span className="rounded bg-slate-100 px-2 py-0.5 font-mono text-xs text-slate-600">
                {rule.rule_id}
              </span>
              <span className="text-xs font-semibold uppercase tracking-wide text-indigo-600">
                {rule.authority}
              </span>
              {rule.category && (
                <span className="text-xs text-slate-500">{rule.category}</span>
              )}
            </div>
            <h2 className="mt-2 text-base font-semibold text-slate-900">{rule.title}</h2>
            <p className="mt-1 text-sm text-slate-600">{rule.obligation}</p>
            {rule.source_url && (
              <a
                href={rule.source_url}
                target="_blank"
                rel="noreferrer"
                className="mt-2 inline-block text-xs font-medium text-indigo-600 hover:underline"
              >
                Official source
              </a>
            )}
          </article>
        ))}
      </div>
    </section>
  );
}
