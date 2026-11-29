import { motion, useReducedMotion } from 'framer-motion';
import { useEffect, useMemo, useState } from 'react';
import { listRules } from '../api';
import type { Rule } from '../types';

function formatLabel(raw?: string): string {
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
  const [selectedPublisher, setSelectedPublisher] = useState<string>('ALL');
  const [selectedType, setSelectedType] = useState<string>('ALL');
  const [selectedAudience, setSelectedAudience] = useState<string>('ALL');
  const [sortBy, setSortBy] = useState<'latest' | 'authority'>('latest');
  const reduced = useReducedMotion();

  useEffect(() => {
    let active = true;
    setLoading(true);
    listRules({ sort_by: sortBy })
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
  }, [sortBy]);

  const publishers = useMemo(
    () => Array.from(new Set(rules.map((r) => r.authority).filter(Boolean))).sort(),
    [rules],
  );

  const filtered = useMemo(() => {
    return rules.filter((r) => {
      if (selectedPublisher !== 'ALL' && r.authority !== selectedPublisher) return false;
      if (selectedType !== 'ALL' && (r.rule_type ?? 'regulation') !== selectedType) return false;
      if (selectedAudience !== 'ALL') {
        const targets = (r.applies_to ?? ['all']).map((a) => a.toLowerCase());
        if (!targets.includes(selectedAudience) && !targets.includes('all')) return false;
      }
      return true;
    });
  }, [rules, selectedPublisher, selectedType, selectedAudience]);

  const grouped = useMemo(() => {
    const map = new Map<string, Rule[]>();
    for (const rule of filtered) {
      const cat = formatLabel(rule.category || rule.authority);
      const bucket = map.get(cat) ?? [];
      bucket.push(rule);
      map.set(cat, bucket);
    }
    return Array.from(map.entries()).sort(([a], [b]) => a.localeCompare(b));
  }, [filtered]);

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
          Extracted Indian regulations &amp; numeric limits ({filtered.length} shown), classified by recency, type, publisher, and applicability.
        </p>
      </header>

      <div className="mb-5 grid gap-3 rounded-xl border border-border bg-surface p-4 sm:grid-cols-4">
        <div>
          <label htmlFor="sort-rules" className="block text-[11px] font-semibold uppercase tracking-wide text-muted">
            Sort order
          </label>
          <select
            id="sort-rules"
            value={sortBy}
            onChange={(e) => setSortBy(e.target.value as 'latest' | 'authority')}
            className="mt-1 w-full rounded-lg border border-border bg-bg px-2.5 py-1.5 text-xs text-text"
          >
            <option value="latest">Latest first</option>
            <option value="authority">By publisher &amp; ID</option>
          </select>
        </div>

        <div>
          <label htmlFor="filter-type" className="block text-[11px] font-semibold uppercase tracking-wide text-muted">
            Type of rule
          </label>
          <select
            id="filter-type"
            value={selectedType}
            onChange={(e) => {
              setSelectedType(e.target.value);
              setSelectedCategory('ALL');
            }}
            className="mt-1 w-full rounded-lg border border-border bg-bg px-2.5 py-1.5 text-xs text-text"
          >
            <option value="ALL">All types</option>
            <option value="regulation">Regulations</option>
            <option value="numeric_limit">Numeric limits</option>
          </select>
        </div>

        <div>
          <label htmlFor="filter-publisher" className="block text-[11px] font-semibold uppercase tracking-wide text-muted">
            Published by
          </label>
          <select
            id="filter-publisher"
            value={selectedPublisher}
            onChange={(e) => {
              setSelectedPublisher(e.target.value);
              setSelectedCategory('ALL');
            }}
            className="mt-1 w-full rounded-lg border border-border bg-bg px-2.5 py-1.5 text-xs text-text"
          >
            <option value="ALL">All publishers</option>
            {publishers.map((pub) => (
              <option key={pub} value={pub}>
                {pub}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label htmlFor="filter-audience" className="block text-[11px] font-semibold uppercase tracking-wide text-muted">
            Applies to (to whom)
          </label>
          <select
            id="filter-audience"
            value={selectedAudience}
            onChange={(e) => setSelectedAudience(e.target.value)}
            className="mt-1 w-full rounded-lg border border-border bg-bg px-2.5 py-1.5 text-xs text-text"
          >
            <option value="ALL">All entities</option>
            <option value="micro">Micro</option>
            <option value="small">Small</option>
            <option value="medium">Medium</option>
            <option value="large">Large</option>
          </select>
        </div>
      </div>

      {loading && <p className="text-sm text-muted">Loading rules…</p>}
      {error && (
        <p className="rounded-lg border border-accent/40 bg-accent/15 p-4 text-sm text-red-200">
          {error}
        </p>
      )}

      {!loading && !error && filtered.length === 0 && (
        <div className="rounded-xl border border-dashed border-border bg-surface p-10 text-center">
          <p className="font-medium text-text">No rules match these filters</p>
          <p className="mt-1 text-sm text-muted">Try resetting the publisher, type, or applicability filter.</p>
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
            All ({filtered.length})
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
                {items.length} {items.length === 1 ? 'item' : 'items'}
              </span>
            </div>

            <div className="grid gap-3">
              {items.map((rule, index) => {
                const dateLabel = rule.effective_date || (rule.fetched_at ? rule.fetched_at.slice(0, 10) : null);
                const appliesLabel = (rule.applies_to ?? ['all']).join(', ');
                const sectorLabel = (rule.sector_tags ?? ['all']).join(', ');
                return (
                  <motion.article
                    key={rule.rule_id}
                    initial={reduced ? false : { opacity: 0, y: 6 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{
                      duration: reduced ? 0 : 0.16,
                      delay: reduced ? 0 : Math.min(index * 0.015, 0.2),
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
                      <span className="rounded-full border border-primary/40 bg-primary/10 px-2 py-0.5 text-[11px] font-medium text-primary">
                        {rule.rule_type === 'numeric_limit' ? 'Numeric limit' : 'Regulation'}
                      </span>
                      <span className="rounded-full border border-border bg-bg px-2 py-0.5 text-[11px] text-muted">
                        To: {appliesLabel} · {sectorLabel}
                      </span>
                      {dateLabel && (
                        <span className="text-[11px] text-muted">Date: {dateLabel}</span>
                      )}
                    </div>
                    <h3 className="mt-2 text-base font-semibold text-text">{rule.title}</h3>
                    <p className="mt-1 text-sm text-muted">{rule.obligation}</p>
                    {rule.source_quote && rule.source_quote !== rule.obligation && (
                      <blockquote className="mt-2 border-l-2 border-primary/50 pl-3 text-xs text-muted">
                        &ldquo;{rule.source_quote}&rdquo;
                      </blockquote>
                    )}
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
                );
              })}
            </div>
          </div>
        ))}
      </div>
    </section>
  );
}
