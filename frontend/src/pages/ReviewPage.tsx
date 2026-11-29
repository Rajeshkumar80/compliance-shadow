import { useEffect, useState } from 'react';
import { listFindings, reviewFinding } from '../api';
import { SeverityBadge } from '../components/SeverityBadge';
import type { Finding } from '../types';

export function ReviewPage() {
  const [findings, setFindings] = useState<Finding[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [busyId, setBusyId] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    listFindings()
      .then((page) => {
        if (active) setFindings(page.items);
      })
      .catch((err: unknown) => {
        if (active) setError(err instanceof Error ? err.message : 'Could not load findings');
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  async function decide(finding: Finding, decision: 'approve' | 'reject' | 'amend') {
    setBusyId(finding.finding_id);
    setError(null);
    try {
      await reviewFinding(finding.finding_id, decision, 'Reviewed in the web console');
      setFindings((current) =>
        current.map((item) =>
          item.finding_id === finding.finding_id ? { ...item, status: decision } : item,
        ),
      );
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Review failed');
    } finally {
      setBusyId(null);
    }
  }

  return (
    <section>
      <header className="mb-6">
        <h1 className="text-2xl font-bold text-text">Review findings</h1>
        <p className="mt-1 text-sm text-muted">
          A person must decide every finding. Approving records a review decision; it is not a legal determination.
        </p>
      </header>

      {loading && <p className="text-sm text-muted">Loading findings…</p>}
      {error && (
        <p className="mb-4 rounded-lg border border-accent/40 bg-accent/15 p-4 text-sm text-red-200">
          {error}
        </p>
      )}
      {!loading && findings.length === 0 && (
        <div className="rounded-xl border border-dashed border-border bg-surface p-10 text-center">
          <p className="font-medium text-text">No findings yet</p>
          <p className="mt-1 text-sm text-muted">
            Analyse a document or scan a repository first.
          </p>
        </div>
      )}

      <div className="space-y-3">
        {findings.map((finding) => (
          <article key={finding.finding_id} className="rounded-xl border border-border bg-surface p-5">
            <div className="flex flex-wrap items-center gap-2">
              <SeverityBadge severity={finding.severity} />
              <span className="font-mono text-xs text-muted">
                {finding.check_id ?? finding.rule_id}
              </span>
              {finding.status && (
                <span className="rounded-full border border-border bg-bg px-2 py-0.5 text-xs font-medium text-muted">
                  {finding.status}
                </span>
              )}
            </div>
            <h2 className="mt-2 text-sm font-semibold text-text">{finding.summary ?? 'Finding'}</h2>
            {finding.file_path && (
              <p className="mt-1 font-mono text-xs text-muted">{finding.file_path}</p>
            )}
            {finding.recommended_action && (
              <p className="mt-2 text-sm text-muted">{finding.recommended_action}</p>
            )}
            {finding.evidence?.[0]?.excerpt && (
              <blockquote className="mt-2 border-l-4 border-border bg-bg p-2 text-xs text-muted">
                {finding.evidence[0].excerpt}
              </blockquote>
            )}
            <div className="mt-4 flex flex-wrap gap-2">
              {(['approve', 'amend', 'reject'] as const).map((decision) => (
                <button
                  key={decision}
                  type="button"
                  disabled={busyId === finding.finding_id}
                  onClick={() => void decide(finding, decision)}
                  className={`rounded-lg px-3 py-1.5 text-sm font-semibold disabled:opacity-50 ${
                    decision === 'approve'
                      ? 'bg-sev-low text-bg hover:opacity-90'
                      : decision === 'reject'
                        ? 'bg-accent text-text hover:opacity-90'
                        : 'border border-sev-medium/50 bg-sev-medium/15 text-amber-200 hover:bg-sev-medium/25'
                  }`}
                >
                  {decision === 'approve' ? 'Approve' : decision === 'reject' ? 'Reject' : 'Amend'}
                </button>
              ))}
            </div>
          </article>
        ))}
      </div>
    </section>
  );
}
