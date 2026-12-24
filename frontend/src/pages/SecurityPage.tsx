import { useEffect, useState } from 'react';
import { getAuditTrail, getRetentionPolicy, purgeRetention, verifyBackup } from '../api';
import type { AuditTrailResponse, BackupVerifyResponse, RetentionPolicy } from '../types';

export function SecurityPage() {
  const [retention, setRetention] = useState<RetentionPolicy | null>(null);
  const [audit, setAudit] = useState<AuditTrailResponse | null>(null);
  const [backupResult, setBackupResult] = useState<BackupVerifyResponse | null>(null);
  const [purgeResult, setPurgeResult] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function loadAll() {
    try {
      const [ret, aud] = await Promise.all([getRetentionPolicy(), getAuditTrail()]);
      setRetention(ret);
      setAudit(aud);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Failed to load security telemetry');
    }
  }

  useEffect(() => {
    void loadAll();
  }, []);

  async function handleBackup() {
    setBusy(true);
    setError(null);
    try {
      const res = await verifyBackup();
      setBackupResult(res);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Backup verification failed');
    } finally {
      setBusy(false);
    }
  }

  async function handlePurge() {
    setBusy(true);
    setError(null);
    try {
      const res = await purgeRetention();
      setPurgeResult(JSON.stringify(res));
      await loadAll();
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Retention purge failed');
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="space-y-6">
      <header>
        <h1 className="text-2xl font-bold text-text">Security, Audit Trail & SQLite Backup</h1>
        <p className="mt-1 text-sm text-muted">
          Control-plane inspection for prompt-injection screening logs, data retention, and verified SQLite restore checks.
        </p>
      </header>

      {error && (
        <div className="rounded-lg border border-accent/40 bg-accent/10 px-4 py-3 text-sm text-accent">
          {error}
        </div>
      )}

      {retention && (
        <div className="grid gap-4 md:grid-cols-3">
          <div className="rounded-xl border border-border bg-surface p-4">
            <p className="text-xs text-muted">Active Database</p>
            <p className="mt-1 text-base font-semibold text-primary">{retention.database}</p>
            <p className="mt-1 text-xs text-muted">Immutable: {retention.immutable_records.join(', ')}</p>
          </div>
          <div className="rounded-xl border border-border bg-surface p-4">
            <p className="text-xs text-muted">Retention Policy</p>
            <p className="mt-1 text-base font-semibold text-text">
              Uploads {retention.upload_retention_days}d · Audit {retention.audit_retention_days}d
            </p>
            <button
              type="button"
              disabled={busy}
              onClick={handlePurge}
              className="mt-2 rounded border border-border px-3 py-1 text-xs font-medium text-text hover:border-primary hover:text-primary"
            >
              Purge Expired Uploads
            </button>
          </div>
          <div className="rounded-xl border border-border bg-surface p-4">
            <p className="text-xs text-muted">Backup & Restore Check</p>
            <p className="mt-1 text-base font-semibold text-text">
              {backupResult
                ? backupResult.verification.ok
                  ? `Verified (${backupResult.verification.integrity})`
                  : 'Verification failed'
                : 'On-demand SQLite check'}
            </p>
            <button
              type="button"
              disabled={busy}
              onClick={handleBackup}
              className="mt-2 rounded bg-primary px-3 py-1 text-xs font-semibold text-bg hover:bg-primary/90 disabled:opacity-50"
            >
              Verify SQLite Backup
            </button>
          </div>
        </div>
      )}

      {purgeResult && (
        <div className="rounded-lg border border-primary/40 bg-primary/10 px-4 py-2 text-xs text-primary">
          Purge completed: {purgeResult}
        </div>
      )}

      {backupResult && (
        <div className="rounded-xl border border-primary/40 bg-surface p-4 text-xs">
          <p className="font-semibold text-primary">
            Backup SHA-256: {backupResult.verification.sha256}
          </p>
          <p className="mt-1 text-muted">
            Tables checked:{' '}
            {Object.entries(backupResult.verification.tables)
              .map(([k, v]) => `${k}=${v}`)
              .join(' · ')}
          </p>
        </div>
      )}

      <div className="grid gap-4 md:grid-cols-2">
        <div className="rounded-xl border border-border bg-surface p-5">
          <h2 className="mb-3 text-sm font-semibold text-text">Recent AI / Scraper Runs</h2>
          {!audit?.model_runs.length ? (
            <p className="text-xs text-muted">No recorded model or scraper runs yet.</p>
          ) : (
            <ul className="space-y-2 text-xs">
              {audit.model_runs.slice(0, 10).map((r) => (
                <li key={r.run_id} className="rounded border border-border bg-bg p-2.5">
                  <p className="font-semibold text-text">
                    {r.model_id} · {r.prompt_version}
                  </p>
                  <p className="mt-0.5 text-muted">
                    {r.created_at ?? 'timestamp n/a'}
                  </p>
                </li>
              ))}
            </ul>
          )}
        </div>

        <div className="rounded-xl border border-border bg-surface p-5">
          <h2 className="mb-3 text-sm font-semibold text-text">Review Decisions & Document Versions</h2>
          {!audit?.review_decisions.length && !audit?.document_versions.length ? (
            <p className="text-xs text-muted">No review decisions or ingested document versions recorded yet.</p>
          ) : (
            <ul className="space-y-2 text-xs">
              {audit?.review_decisions.slice(0, 6).map((rv) => (
                <li key={rv.decision_id} className="rounded border border-border bg-bg p-2.5">
                  <span className="font-semibold text-primary">{rv.decision}</span> · finding{' '}
                  {rv.finding_id} ({rv.reviewer_id})
                </li>
              ))}
              {audit?.document_versions.slice(0, 6).map((dv) => (
                <li key={dv.version_id} className="rounded border border-border bg-bg p-2.5 text-muted">
                  Doc {dv.document_id} ({dv.version_label}) — {dv.extraction_status}
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>
    </section>
  );
}
