import { motion, useReducedMotion } from 'framer-motion';
import { useEffect, useMemo, useState } from 'react';
import { listRules } from '../api';
import type { Rule } from '../types';

function formatCategory(raw?: string): string {
  if (!raw) return 'General';
  return raw
    .replace(/[_-]+/g, ' ')
    .replace(/\b\w/g, (ch) => ch.toUpperCase());
}

export function RulesPage() {
  const [rules, setRules] = useState<Rule[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [selectedCategory, setSelectedCategory] = useState<string>('ALL');
  const reduced = useReducedMotion();

  useEffect(() => {
    let active = true;
    setLoading(true);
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

  const grouped = useMemo(() => {
    const map = new Map<string, Rule[]>();
    for (const rule of rules) {
      const cat = formatCategory(rule.category || rule.authority);
      const bucket = map.get(cat) ?? [];
      bucket.push(rule);
      map.set(cat, bucket);
    }
    return Array.from(map.entries()).sort(([a], [b]) => a.localeCompare(b));
  }, [rules]);

  const visibleGroups = useMemo(
    () =>
      selectedCategory === 'ALL'
        ? grouped
        : grouped.filter(([cat]) => cat === selectedCategory),
    [grouped, selectedCategory],
  );

  return (
    <section>
      <header className="mb-6">
        <h1 className="text-2xl font-bold text-text">Rule library</h1>
        <p className="mt-1 text-sm text-muted">
          Quotable Indian regulatory rules grouped by category. Every rule links back to its official source.
        </p>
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

      {!loading && !error && grouped.length > 0 && (
        <div className="mb-6 flex flex-wrap gap-2" role="tablist" aria-label="Rule categories">
          <button
            type="button"
            onClick={() => setSelectedCategory('ALL')}
            className={`rounded-full border px-3 py-1 text-xs font-semibold transition ${
              selectedCategory === 'ALL'
                ? 'border-primary bg-primary text-black'
                : 'border-border bg-surface text-muted hover:border-primary/50 hover:text-text'
            }`}
          >
            All ({rules.length})
          </button>
          {grouped.map(([category, items]) => (
            <button
              key={category}
              type="button"
              onClick={() => setSelectedCategory(category)}
              className={`rounded-full border px-3 py-1 text-xs font-semibold transition ${
                selectedCategory === category
                  ? 'border-primary bg-primary text-black'
                  : 'border-border bg-surface text-muted hover:border-primary/50 hover:text-text'
              }`}
            >
              {category} ({items.length})
            </button>
          ))}
        </div>
      )}

      <div className="space-y-8">
        {visibleGroups.map(([category, items]) => (
          <div key={category} className="space-y-3">
            <div className="flex items-center justify-between border-b border-border pb-2">
              <h2 className="text-sm font-bold uppercase tracking-wider text-primary">
                {category}
              </h2>
              <span className="rounded-full border border-border bg-surface px-2.5 py-0.5 text-xs text-muted">
                {items.length} {items.length === 1 ? 'rule' : 'rules'}
              </span>
            </div>

            <div className="grid gap-3">
              {items.map((rule, index) => (
                <motion.article
                  key={rule.rule_id}
                  initial={reduced ? false : { opacity: 0, y: 6 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{
                    duration: reduced ? 0 : 0.16,
                    delay: reduced ? 0 : Math.min(index * 0.02, 0.25),
                  }}
                  className="rounded-xl border border-border bg-surface p-5"
                >
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="rounded border border-border bg-bg px-2 py-0.5 font-mono text-xs text-muted">
                      {rule.rule_id}
                    </span>
                    <span className="text-xs font-semibold uppercase tracking-wide text-primary">
                      {rule.authority}
                    </span>
                  </div>
                  <h3 className="mt-2 text-base font-semibold text-text">{rule.title}</h3>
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
          </div>
        ))}
      </div>
    </section>
  );
}
