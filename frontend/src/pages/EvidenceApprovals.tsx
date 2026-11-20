import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { BackendOfflineBanner } from '../components/BackendOfflineBanner';
import { EmptyState } from '../components/EmptyState';
import { LoadingState } from '../components/LoadingState';
import { ReviewForm } from '../components/ReviewForm';
import { SeverityBadge } from '../components/SeverityBadge';
import { StatusBadge } from '../components/StatusBadge';
import { listFindings } from '../services/findings';
import type { RepoFinding } from '../types';

export function EvidenceApprovals() {
  const [findings, setFindings] = useState<RepoFinding[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    listFindings({ limit: 50 })
      .then((page) => {
        if (!active) return;
        setFindings(page.items.filter((finding) => finding.status === 'candidate'));
      })
      .catch((err) => { if (active) setError(err instanceof Error ? err.message : 'Failed to load'); })
      .finally(() => active && setLoading(false));
    return () => {
      active = false;
    };
  }, []);

  const handleReviewed = (findingId: string, newStatus: string) => {
    setFindings((current) =>
      current.map((finding) =>
        finding.finding_id === findingId
          ? { ...finding, status: newStatus as RepoFinding['status'] }
          : finding,
      ),
    );
  };

  if (loading) return <LoadingState label="Loading review queue…" />;

  return (
    <div className="space-y-4">
      {error && <BackendOfflineBanner />}
      <div>
        <h2 className="text-base font-semibold">Evidence & approvals</h2>
        <p className="text-sm text-slate-600">
          Approve, reject, or amend candidate findings. Every decision needs evidence and a note.
        </p>
      </div>

      {findings.length === 0 ? (
        <EmptyState title="Review queue is clear" detail="No candidate findings to review." />
      ) : (
        <div className="space-y-4">
          {findings.map((finding) => (
            <section
              key={finding.finding_id}
              className="rounded-lg border border-slate-200 bg-white p-5"
            >
              <div className="flex flex-wrap items-center gap-2">
                <SeverityBadge severity={finding.severity} />
                <StatusBadge status={finding.status} />
                <span className="ml-auto text-xs text-slate-500">
                  {(finding.confidence * 100).toFixed(0)}% confidence
                </span>
              </div>
              <p className="mt-2 text-sm font-medium text-slate-900">{finding.summary}</p>
              {finding.file_path && (
                <p className="mt-1 font-mono text-xs text-brand-700">{finding.file_path}</p>
              )}
              {finding.evidence[0]?.excerpt && (
                <p className="mt-2 border-l-2 border-brand-500 pl-3 text-xs text-slate-600">
                  {finding.evidence[0].excerpt}
                </p>
              )}
              <Link
                to={`/findings/${finding.finding_id}`}
                className="mt-2 inline-block text-xs font-medium text-brand-700 hover:underline"
              >
                Full evidence →
              </Link>
              <ReviewForm
                finding={finding}
                onReviewed={(status) => handleReviewed(finding.finding_id, status)}
              />
            </section>
          ))}
        </div>
      )}
    </div>
  );
}
