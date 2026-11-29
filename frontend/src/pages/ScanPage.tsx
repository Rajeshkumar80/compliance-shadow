import { useState } from 'react';
import { getScan, getScanAnalysis, startScan } from '../api';
import { SeverityBadge } from '../components/SeverityBadge';
import type { Finding, ScanAnalysis } from '../types';

export function ScanPage() {
  const [url, setUrl] = useState('https://github.com/example-org/storefront');
  const [jobId, setJobId] = useState<string | null>(null);
  const [status, setStatus] = useState<string>('idle');
  const [findings, setFindings] = useState<Finding[]>([]);
  const [analysis, setAnalysis] = useState<ScanAnalysis[]>([]);
  const [error, setError] = useState<string | null>(null);

  async function poll(id: string, attempt = 0) {
    if (attempt > 30) {
      setStatus('timeout');
      return;
    }
    try {
      const job = await getScan(id);
      setStatus(job.status);
      if (job.status === 'completed') {
        setFindings(job.findings);
        const result = await getScanAnalysis(id);
        setAnalysis(result.analysis);
        return;
      }
      if (job.status === 'failed') {
        setError(job.error ?? 'Scan failed');
        return;
      }
      window.setTimeout(() => void poll(id, attempt + 1), 1200);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Could not read scan status');
    }
  }

  async function submit(event: React.FormEvent) {
    event.preventDefault();
    setError(null);
    setAnalysis([]);
    setFindings([]);
    setStatus('starting');
    try {
      const job = await startScan(url, 'IN');
      setJobId(job.job_id);
      await poll(job.job_id);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Could not start scan');
      setStatus('idle');
    }
  }

  return (
    <section>
      <header className="mb-6">
        <h1 className="text-2xl font-bold text-slate-900">Scan a repository</h1>
        <p className="mt-1 text-sm text-slate-600">
          Read-only static checks. The scanner never executes repository code and never
          writes to the repository.
        </p>
      </header>

      <form onSubmit={submit} className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
        <label htmlFor="repo-url" className="block text-sm font-semibold text-slate-800">
          Public GitHub repository URL
        </label>
        <div className="mt-2 flex flex-col gap-3 sm:flex-row">
          <input
            id="repo-url"
            type="url"
            required
            value={url}
            onChange={(event) => setUrl(event.target.value)}
            className="flex-1 rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <button
            type="submit"
            disabled={status === 'starting' || status === 'running' || status === 'pending'}
            className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-700 disabled:bg-slate-300"
          >
            {status === 'completed' ? 'Scan again' : 'Start scan'}
          </button>
        </div>
        {jobId && <p className="mt-2 font-mono text-xs text-slate-500">Job {jobId} · {status}</p>}
      </form>

      {error && <p className="mt-4 rounded-lg bg-red-50 p-4 text-sm text-red-700">{error}</p>}

      {status === 'completed' && (
        <div className="mt-6 space-y-4">
          <p className="text-sm text-slate-600">
            {findings.length} observation(s) across {analysis.length} check type(s).
            Findings are automated patterns, not legal conclusions.
          </p>
          {analysis.map((item) => (
            <article key={item.check_id} className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
              <div className="flex flex-wrap items-center gap-2">
                <SeverityBadge severity={item.severity} />
                <span className="font-mono text-xs text-slate-500">{item.check_id}</span>
                <span className="text-xs text-slate-500">{item.category}</span>
              </div>
              <h2 className="mt-2 font-semibold text-slate-900">{item.title}</h2>
              <p className="mt-1 text-sm text-slate-700">{item.explanation}</p>
              {item.files.length > 0 && (
                <p className="mt-2 font-mono text-xs text-slate-500">{item.files.join(', ')}</p>
              )}
              {item.remediation && (
                <p className="mt-2 rounded-lg bg-slate-50 p-3 text-sm text-slate-700">
                  Suggested next step: {item.remediation}
                </p>
              )}
            </article>
          ))}
        </div>
      )}
    </section>
  );
}
