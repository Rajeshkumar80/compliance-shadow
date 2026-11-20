import { useEffect, useState } from 'react';
import { BackendOfflineBanner } from '../components/BackendOfflineBanner';
import { EmptyState } from '../components/EmptyState';
import { FindingCard } from '../components/FindingCard';
import { LoadingState } from '../components/LoadingState';
import { Pagination } from '../components/Pagination';
import { listFindings } from '../services/findings';
import type { FindingStatus, RepoFinding, Severity } from '../types';

const LIMIT = 10;

export function Findings() {
  const [findings, setFindings] = useState<RepoFinding[]>([]);
  const [total, setTotal] = useState(0);
  const [offset, setOffset] = useState(0);
  const [severity, setSeverity] = useState<Severity | ''>('');
  const [status, setStatus] = useState<FindingStatus | ''>('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    setLoading(true);
    listFindings({ severity, status, limit: LIMIT, offset })
      .then((page) => {
        if (!active) return;
        setFindings(page.items);
        setTotal(page.total);
      })
      .catch((err) => { if (active) setError(err instanceof Error ? err.message : 'Failed to load'); })
      .finally(() => active && setLoading(false));
    return () => {
      active = false;
    };
  }, [severity, status, offset]);

  return (
    <div className="space-y-4">
      {error && <BackendOfflineBanner />}
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h2 className="text-base font-semibold">Findings</h2>
          <p className="text-sm text-slate-600">
            Technical compliance indicators with evidence, confidence, and review status.
          </p>
        </div>
        <div className="flex gap-2">
          <label className="text-xs font-medium text-slate-600">
            Severity
            <select
              value={severity}
              onChange={(event) => {
                setOffset(0);
                setSeverity(event.target.value as Severity | '');
              }}
              className="mt-1 block rounded-md border border-slate-300 px-2 py-1.5 text-sm"
            >
              <option value="">All</option>
              <option value="critical">Critical</option>
              <option value="high">High</option>
              <option value="medium">Medium</option>
              <option value="low">Low</option>
            </select>
          </label>
          <label className="text-xs font-medium text-slate-600">
            Status
            <select
              value={status}
              onChange={(event) => {
                setOffset(0);
                setStatus(event.target.value as FindingStatus | '');
              }}
              className="mt-1 block rounded-md border border-slate-300 px-2 py-1.5 text-sm"
            >
              <option value="">All</option>
              <option value="candidate">Candidate</option>
              <option value="under_review">Under review</option>
              <option value="approved">Approved</option>
              <option value="rejected">Rejected</option>
              <option value="amended">Amended</option>
            </select>
          </label>
        </div>
      </div>

      {loading ? (
        <LoadingState label="Loading findings…" />
      ) : findings.length === 0 ? (
        <EmptyState
          title="No findings match these filters"
          detail="Run a repository scan or clear the filters."
        />
      ) : (
        <div className="space-y-3">
          {findings.map((finding) => (
            <FindingCard
              key={finding.finding_id}
              finding={finding}
              linkTo={`/findings/${finding.finding_id}`}
            />
          ))}
          <Pagination total={total} limit={LIMIT} offset={offset} onChange={setOffset} />
        </div>
      )}
    </div>
  );
}
