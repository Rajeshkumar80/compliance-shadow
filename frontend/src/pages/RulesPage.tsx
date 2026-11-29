import { useEffect, useState } from 'react';
import { listRules } from '../api';
import type { Rule } from '../types';

export function RulesPage() {
  const [rules, setRules] = useState<Rule[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    listRules()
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
  }, []);

  return (
    <section>
      <header className="mb-6">
        <h1 className="text-2xl font-bold text-slate-900">Rule library</h1>
        <p className="mt-1 text-sm text-slate-600">
          Quotable rules from official sources. Every rule links back to its source.
        </p>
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
