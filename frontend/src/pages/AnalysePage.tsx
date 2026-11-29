import { useRef, useState } from 'react';
import { analyseDocument } from '../api';
import { SeverityBadge } from '../components/SeverityBadge';
import type { DocumentCheckResult } from '../types';

const STEPS = ['Upload', 'Confirm', 'Results'];

export function AnalysePage() {
  const [step, setStep] = useState(0);
  const [file, setFile] = useState<File | null>(null);
  const [jurisdiction, setJurisdiction] = useState('IN');
  const [result, setResult] = useState<DocumentCheckResult | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  function chooseFile(selected: File | null) {
    setFile(selected);
    setError(null);
    setResult(null);
  }

  async function runAnalysis() {
    if (!file) return;
    setBusy(true);
    setError(null);
    try {
      const analysis = await analyseDocument(file, jurisdiction);
      setResult(analysis);
      setStep(2);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Analysis failed');
    } finally {
      setBusy(false);
    }
  }

  function reset() {
    setFile(null);
    setResult(null);
    setError(null);
    setStep(0);
    if (inputRef.current) inputRef.current.value = '';
  }

  return (
    <section>
      <header className="mb-6">
        <h1 className="text-2xl font-bold text-slate-900">Analyse a document</h1>
        <p className="mt-1 text-sm text-slate-600">
          Upload a policy, then review the possible gaps and their evidence. This is
          screening, not a legal opinion.
        </p>
      </header>

      <ol className="mb-6 flex gap-2" aria-label="Upload steps">
        {STEPS.map((label, index) => (
          <li
            key={label}
            className={`flex flex-1 items-center gap-2 rounded-lg border px-3 py-2 text-sm ${
              index === step
                ? 'border-indigo-300 bg-indigo-50 font-semibold text-indigo-800'
                : index < step
                  ? 'border-emerald-200 bg-emerald-50 text-emerald-700'
                  : 'border-slate-200 bg-white text-slate-500'
            }`}
          >
            <span className="flex h-6 w-6 items-center justify-center rounded-full bg-white text-xs font-bold ring-1 ring-current">
              {index + 1}
            </span>
            {label}
          </li>
        ))}
      </ol>

      {error && (
        <p role="alert" className="mb-4 rounded-lg bg-red-50 p-4 text-sm text-red-700">
          {error}
        </p>
      )}

      {step === 0 && (
        <div className="rounded-xl border border-slate-200 bg-white p-8 shadow-sm">
          <label className="block text-sm font-semibold text-slate-800" htmlFor="policy-file">
            Step 1 · Choose a policy file
          </label>
          <p className="mt-1 text-sm text-slate-500">PDF, DOCX, TXT, or MD up to 10 MB.</p>
          <input
            id="policy-file"
            ref={inputRef}
            type="file"
            accept=".pdf,.docx,.txt,.md,.csv"
            onChange={(event) => chooseFile(event.target.files?.[0] ?? null)}
            className="mt-4 block w-full rounded-lg border border-slate-300 bg-slate-50 p-3 text-sm"
          />
          <button
            type="button"
            disabled={!file}
            onClick={() => setStep(1)}
            className="mt-5 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-700 disabled:cursor-not-allowed disabled:bg-slate-300"
          >
            Continue
          </button>
        </div>
      )}

      {step === 1 && file && (
        <div className="rounded-xl border border-slate-200 bg-white p-8 shadow-sm">
          <h2 className="text-sm font-semibold text-slate-800">Step 2 · Confirm</h2>
          <dl className="mt-4 grid gap-3 text-sm">
            <div className="flex justify-between gap-4 border-b border-slate-100 pb-2">
              <dt className="text-slate-500">File</dt>
              <dd className="font-medium text-slate-900">{file.name}</dd>
            </div>
            <div className="flex justify-between gap-4 border-b border-slate-100 pb-2">
              <dt className="text-slate-500">Size</dt>
              <dd className="font-medium text-slate-900">{Math.ceil(file.size / 1024)} KB</dd>
            </div>
            <div className="flex items-center justify-between gap-4">
              <dt className="text-slate-500">
                <label htmlFor="jurisdiction">Jurisdiction</label>
              </dt>
              <dd>
                <select
                  id="jurisdiction"
                  value={jurisdiction}
                  onChange={(event) => setJurisdiction(event.target.value)}
                  className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm"
                >
                  <option value="IN">India</option>
                </select>
              </dd>
            </div>
          </dl>
          <div className="mt-6 flex gap-3">
            <button
              type="button"
              onClick={() => setStep(0)}
              className="rounded-lg border border-slate-300 px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
            >
              Back
            </button>
            <button
              type="button"
              onClick={runAnalysis}
              disabled={busy}
              className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-700 disabled:bg-slate-300"
            >
              {busy ? 'Analysing…' : 'Analyse document'}
            </button>
          </div>
        </div>
      )}

      {step === 2 && result && (
        <div className="space-y-4">
          <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
            <h2 className="text-sm font-semibold text-slate-800">
              Step 3 · Results for {result.filename}
            </h2>
            <p className="mt-1 text-sm text-slate-600">
              {result.findings.length} possible finding(s) across {result.rules_considered}{' '}
              rules. Every item requires human review.
            </p>
            <button
              type="button"
              onClick={reset}
              className="mt-3 rounded-lg border border-slate-300 px-3 py-1.5 text-sm font-medium text-slate-700 hover:bg-slate-50"
            >
              Analyse another
            </button>
          </div>

          {result.findings.map((finding, index) => (
            <article
              key={`${finding.rule_id}-${index}`}
              className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm"
            >
              <div className="flex flex-wrap items-center gap-2">
                <SeverityBadge severity={finding.severity} />
                <span className="font-mono text-xs text-slate-500">{finding.rule_id}</span>
                <span className="text-xs font-medium uppercase tracking-wide text-indigo-600">
                  {finding.finding_type.replace(/_/g, ' ')}
                </span>
              </div>
              <h3 className="mt-2 font-semibold text-slate-900">{finding.rule_title}</h3>
              <p className="mt-1 text-sm text-slate-700">{finding.explanation}</p>
              {finding.document_excerpt && (
                <blockquote className="mt-3 border-l-4 border-indigo-200 bg-indigo-50/50 p-3 text-sm text-slate-700">
                  {finding.document_excerpt}
                </blockquote>
              )}
              {finding.source_url && (
                <a
                  href={finding.source_url}
                  target="_blank"
                  rel="noreferrer"
                  className="mt-2 inline-block text-xs font-medium text-indigo-600 hover:underline"
                >
                  Rule source
                </a>
              )}
            </article>
          ))}

          <p className="rounded-lg bg-amber-50 p-4 text-sm text-amber-900">
            {result.disclaimer}
          </p>
        </div>
      )}
    </section>
  );
}
