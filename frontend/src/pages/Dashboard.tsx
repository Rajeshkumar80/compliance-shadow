import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { BackendOfflineBanner } from '../components/BackendOfflineBanner';
import { EvidenceViewer } from '../components/EvidenceViewer';
import { LoadingState } from '../components/LoadingState';
import { SeverityBadge } from '../components/SeverityBadge';
import { StatusBadge } from '../components/StatusBadge';
import { listFindings } from '../services/findings';
import { listImpactAssessments } from '../services/impact';
import { listChanges, listDocuments } from '../services/regulatory';
import { listScans } from '../services/repoScans';
import { listSources } from '../services/sources';
import type {
  ImpactAssessment,
  RegulatoryChange,
  RegulatoryDocument,
  RepoFinding,
  RepoScanSummary,
  Severity,
  SourceDocument,
} from '../types';

const SEVERITIES: Severity[] = ['critical', 'high', 'medium', 'low'];

export function Dashboard() {
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [documents, setDocuments] = useState<RegulatoryDocument[]>([]);
  const [documentsTotal, setDocumentsTotal] = useState(0);
  const [sources, setSources] = useState<SourceDocument[]>([]);
  const [changes, setChanges] = useState<RegulatoryChange[]>([]);
  const [scans, setScans] = useState<RepoScanSummary[]>([]);
  const [findings, setFindings] = useState<RepoFinding[]>([]);
  const [findingsTotal, setFindingsTotal] = useState(0);
  const [assessments, setAssessments] = useState<ImpactAssessment[]>([]);

  useEffect(() => {
    let active = true;
    Promise.all([
      listDocuments(5, 0),
      listSources(5, 0),
      listChanges(5, 0),
      listScans(5, 0),
      listFindings({ limit: 100 }),
      listImpactAssessments(5, 0),
    ])
      .then(([docs, sourcePage, changePage, scanPage, findingPage, assessmentPage]) => {
        if (!active) return;
        setDocuments(docs.items);
        setDocumentsTotal(docs.total);
        setSources(sourcePage.items);
        setChanges(changePage.items);
        setScans(scanPage.items);
        setFindings(findingPage.items);
        setFindingsTotal(findingPage.total);
        setAssessments(assessmentPage.items);
      })
      .catch((err) => { if (active) setError(err instanceof Error ? err.message : 'Failed to load'); })
      .finally(() => active && setLoading(false));
    return () => {
      active = false;
    };
  }, []);

  if (loading) {
    return <LoadingState label="Loading compliance workspace…" />;
  }

  const latestAssessment = assessments[0];
  const severityCounts = SEVERITIES.map((severity) => ({
    severity,
    count: findings.filter((finding) => finding.severity === severity).length,
  }));
  const reviewCount = findings.filter((finding) => finding.requires_human_review).length;
  const topFindings = findings.slice(0, 4);

  return (
    <div className="space-y-6">
      {error && <BackendOfflineBanner />}
      <section className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard label="Regulatory documents" value={documentsTotal} detail="Official Indian statutes & gazettes" />
        <StatCard label="Regulatory changes" value={changes.length} detail="Active regulatory notices" />
        <StatCard label="Compliance findings" value={findingsTotal} detail={`${reviewCount} need human review`} />
        <StatCard
          label="Affected records"
          value={latestAssessment?.affected_records.length ?? 0}
          detail={latestAssessment ? `Change ${latestAssessment.regulatory_change_id}` : 'No assessment yet'}
        />
      </section>

      <div className="grid gap-6 xl:grid-cols-3">
        <section className="xl:col-span-2 space-y-4">
          <Panel title="Regulatory change timeline" subtitle="Recent regulatory updates">
            {changes.length === 0 ? (
              <p className="text-sm text-slate-500">No regulatory changes yet.</p>
            ) : (
              <ol className="space-y-4">
                {changes.map((change) => (
                  <li key={change.change_id} className="border-l-2 border-brand-500 pl-4">
                    <div className="flex flex-wrap items-center gap-2">
                      <p className="text-sm font-semibold text-slate-900">{change.title}</p>
                      <StatusBadge status={change.status} />
                    </div>
                    {change.description && (
                      <p className="mt-1 text-sm text-slate-600">{change.description}</p>
                    )}
                    <p className="mt-1 font-mono text-xs text-slate-400">
                      {change.change_id}
                      {change.source_document_id ? ` · source ${change.source_document_id}` : ''}
                    </p>
                  </li>
                ))}
              </ol>
            )}
          </Panel>

          <Panel title="Findings by severity" subtitle="Evidence-backed, grouped for review">
            <div className="space-y-3">
              {severityCounts.map(({ severity, count }) => (
                <div key={severity} className="flex items-center gap-3">
                  <SeverityBadge severity={severity} />
                  <div className="h-2 flex-1 overflow-hidden rounded-full bg-slate-100">
                    <div
                      className="h-full rounded-full bg-brand-600"
                      style={{
                        width: `${findings.length ? (count / findings.length) * 100 : 0}%`,
                      }}
                    />
                  </div>
                  <span className="w-8 text-right text-sm text-slate-600">{count}</span>
                </div>
              ))}
            </div>
            <div className="mt-4 space-y-3">
              {topFindings.map((finding) => (
                <div key={finding.finding_id} className="rounded-md border border-slate-200 p-3">
                  <div className="flex items-center gap-2">
                    <SeverityBadge severity={finding.severity} />
                    <StatusBadge status={finding.status} />
                    <span className="ml-auto text-xs text-slate-500">
                      {(finding.confidence * 100).toFixed(0)}% confidence
                    </span>
                  </div>
                  <p className="mt-2 text-sm text-slate-800">{finding.summary}</p>
                  {finding.file_path && (
                    <p className="mt-1 font-mono text-xs text-brand-700">{finding.file_path}</p>
                  )}
                  <Link
                    to={`/findings/${finding.finding_id}`}
                    className="mt-2 inline-block text-xs font-medium text-brand-700 hover:underline"
                  >
                    Open evidence →
                  </Link>
                </div>
              ))}
            </div>
          </Panel>
        </section>

        <section className="space-y-4">
          <Panel title="Repository scans" subtitle="Code compliance scans">
            {scans.length === 0 ? (
              <p className="text-sm text-slate-500">No scans yet.</p>
            ) : (
              <ul className="space-y-3">
                {scans.map((scan) => (
                  <li key={scan.scan_id} className="rounded-md border border-slate-200 p-3">
                    <p className="truncate text-sm font-medium text-slate-800">
                      {scan.repository_url}
                    </p>
                    <div className="mt-1 flex items-center gap-2 text-xs text-slate-500">
                      <StatusBadge status={scan.status} />
                      <span className="truncate font-mono">{scan.commit_hash}</span>
                    </div>
                  </li>
                ))}
              </ul>
            )}
            <Link
              to="/repo"
              className="mt-3 inline-block text-xs font-medium text-brand-700 hover:underline"
            >
              Submit a repository →
            </Link>
          </Panel>

          <Panel title="Business impact" subtitle="Compliance impact assessment">
            {latestAssessment ? (
              <div className="space-y-2 text-sm text-slate-700">
                <p>
                  {latestAssessment.findings.length} findings across{' '}
                  {latestAssessment.affected_records.length} records.
                </p>
                <p className="text-xs text-slate-500">
                  Records: {latestAssessment.affected_records.join(', ') || 'none'}
                </p>
                {latestAssessment.findings[0]?.evidence?.[0] && (
                  <EvidenceViewer evidence={latestAssessment.findings[0].evidence} />
                )}
              </div>
            ) : (
              <p className="text-sm text-slate-500">No impact assessment yet.</p>
            )}
          </Panel>

          <Panel title="Sources" subtitle="Indian regulatory authorities">
            <ul className="space-y-2 text-sm">
              {sources.map((source) => (
                <li key={source.source_id} className="truncate">
                  <span className="font-medium text-slate-700">{source.authority ?? 'Source'}</span>
                  <span className="mx-1 text-slate-400">·</span>
                  <span className="text-slate-600">{source.title}</span>
                </li>
              ))}
            </ul>
          </Panel>

          <Panel title="System & RAG metadata" subtitle="Indian Regulatory Intelligence">
            <dl className="space-y-1 text-xs text-slate-600">
              <div className="flex justify-between">
                <dt>RAG Embedder</dt>
                <dd className="font-mono">LocalHashEmbedder (384-d)</dd>
              </div>
              <div className="flex justify-between">
                <dt>Vector store</dt>
                <dd className="font-mono">InMemoryVectorStore (cosine)</dd>
              </div>
              <div className="flex justify-between">
                <dt>Jurisdiction</dt>
                <dd className="font-semibold text-brand-700">India (IN)</dd>
              </div>
              <div className="flex justify-between">
                <dt>Compliance database</dt>
                <dd className="font-mono">SQLite (Local persistent)</dd>
              </div>
            </dl>
          </Panel>
        </section>
      </div>

      {documents.length > 0 && (
        <Panel title="Regulatory documents" subtitle="Versioned source records">
          <ul className="grid gap-2 md:grid-cols-2">
            {documents.map((document) => (
              <li key={document.document_id} className="rounded-md border border-slate-200 p-3">
                <p className="text-sm font-medium text-slate-800">{document.title}</p>
                <p className="mt-1 text-xs text-slate-500">
                  {document.authority} · {document.publication_date ?? 'date unknown'} ·{' '}
                  {document.versions.length} version(s)
                </p>
              </li>
            ))}
          </ul>
        </Panel>
      )}
    </div>
  );
}

function StatCard({
  label,
  value,
  detail,
}: {
  label: string;
  value: number;
  detail: string;
}) {
  return (
    <div className="rounded-lg border border-slate-200 bg-white p-5">
      <p className="text-xs font-medium uppercase tracking-wide text-slate-400">{label}</p>
      <p className="mt-2 text-3xl font-semibold text-slate-900">{value}</p>
      <p className="mt-1 text-xs text-slate-500">{detail}</p>
    </div>
  );
}

function Panel({
  title,
  subtitle,
  children,
}: {
  title: string;
  subtitle?: string;
  children: React.ReactNode;
}) {
  return (
    <section className="rounded-lg border border-slate-200 bg-white p-5">
      <div className="mb-3">
        <h2 className="text-sm font-semibold text-slate-900">{title}</h2>
        {subtitle && <p className="text-xs text-slate-500">{subtitle}</p>}
      </div>
      {children}
    </section>
  );
}
