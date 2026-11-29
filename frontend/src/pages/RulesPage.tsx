import { motion, useReducedMotion } from 'framer-motion';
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
  const reduced = useReducedMotion();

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
          <h1 className="text-2xl font-bold text-text">Rule library</h1>
          <p className="mt-1 text-sm text-muted">
            Quotable Indian regulatory rules from official sources. Every rule links back to its source.
          </p>
        </div>
        {orgProfile && (
          <button
            type="button"
            onClick={() => setUseProfileFilter((prev) => !prev)}
            className="rounded-lg border border-primary/40 bg-primary/15 px-3 py-1.5 text-xs font-semibold text-primary hover:bg-primary/25"
          >
            {useProfileFilter
              ? `Filtered: ${orgProfile.size_class} · ${orgProfile.sector} (Show all)`
              : 'Filter by Org Profile'}
          </button>
        )}
      </header>

      {loading && <p className="text-sm text-muted">Loading rules…</p>}
      {error && (
        <p className="rounded-lg border border-accent/40 bg-accent/15 p-4 text-sm text-red-200">
          {error}
        </p>
      )}

      {!loading && !error && rules.length === 0 && (
        <div className="rounded-xl border border-dashed border-border bg-surface p-10 text-center">
          <p className="font-medium text-text">No rules loaded yet</p>
          <p className="mt-1 text-sm text-muted">
            Run the extraction pipeline, then reload this page.
          </p>
        </div>
      )}

      <div className="grid gap-3">
        {rules.map((rule, index) => (
          <motion.article
            key={rule.rule_id}
            initial={reduced ? false : { opacity: 0, y: 6 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: reduced ? 0 : 0.16, delay: reduced ? 0 : Math.min(index * 0.02, 0.3) }}
            className="rounded-xl border border-border bg-surface p-5"
          >
            <div className="flex flex-wrap items-center gap-2">
              <span className="rounded bg-bg px-2 py-0.5 font-mono text-xs text-muted">
                {rule.rule_id}
              </span>
              <span className="text-xs font-semibold uppercase tracking-wide text-primary">
                {rule.authority}
              </span>
              {rule.category && <span className="text-xs text-muted">{rule.category}</span>}
            </div>
            <h2 className="mt-2 text-base font-semibold text-text">{rule.title}</h2>
            <p className="mt-1 text-sm text-muted">{rule.obligation}</p>
            {rule.source_url && (
              <a
                href={rule.source_url}
                target="_blank"
                rel="noreferrer"
                className="mt-2 inline-block text-xs font-medium text-primary hover:underline"
              >
                Official source
              </a>
            )}
          </motion.article>
        ))}
      </div>
    </section>
  );
}
