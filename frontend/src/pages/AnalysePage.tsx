import { useRef, useState } from 'react';
import { analyseDocumentStream } from '../api';
import { PipelineStages, type StageKey } from '../components/PipelineStages';
import { SeverityBadge } from '../components/SeverityBadge';
import type { DocumentCheckResult } from '../types';

const STEPS = ['Upload', 'Confirm', 'Results'];

export function AnalysePage() {
  const [step, setStep] = useState(0);
  const [file, setFile] = useState<File | null>(null);
  const [dragging, setDragging] = useState(false);
  const [jurisdiction, setJurisdiction] = useState('IN');
  const [result, setResult] = useState<DocumentCheckResult | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [completedStages, setCompletedStages] = useState<Partial<Record<StageKey, string>>>({});
  const [activeStage, setActiveStage] = useState<StageKey | null>(null);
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
    setCompletedStages({});
    setActiveStage('retrieve');
    try {
      const analysis = await analyseDocumentStream(file, jurisdiction, (evt) => {
        const stage = evt.stage as StageKey;
        if (evt.status === 'running') {
          setActiveStage(stage);
        } else if (evt.status === 'done' && evt.stage !== 'complete') {
          setCompletedStages((prev) => ({ ...prev, [stage]: evt.detail ?? 'Done' }));
        }
      });
      setResult(analysis);
      setActiveStage(null);
      setStep(2);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Analysis failed');
      setActiveStage(null);
    } finally {
      setBusy(false);
    }
  }

  function reset() {
    setFile(null);
    setResult(null);
    setError(null);
    setCompletedStages({});
    setActiveStage(null);
    setStep(0);
    if (inputRef.current) inputRef.current.value = '';
  }

  return (
    <section>
      <header className="mb-6">
        <h1 className="text-2xl font-bold text-text">Analyse a document</h1>
        <p className="mt-1 text-sm text-muted">
          Upload a policy, then review the possible gaps and their evidence. This is screening, not a legal opinion.
        </p>
      </header>

      <ol className="mb-6 flex gap-2" aria-label="Upload steps">
        {STEPS.map((label, index) => (
          <li
            key={label}
            className={`flex flex-1 items-center gap-2 rounded-lg border px-3 py-2 text-sm ${
              index === step
                ? 'border-primary/60 bg-primary/15 font-semibold text-primary'
                : index < step
                  ? 'border-sev-low/50 bg-sev-low/10 text-emerald-200'
                  : 'border-border bg-surface text-muted'
            }`}
          >
            <span className="flex h-6 w-6 items-center justify-center rounded-full bg-bg text-xs font-bold ring-1 ring-current">
              {index + 1}
            </span>
            {label}
          </li>
        ))}
      </ol>

      {error && (
        <p role="alert" className="mb-4 rounded-lg border border-accent/40 bg-accent/15 p-4 text-sm text-red-200">
          {error}
        </p>
      )}

      {step === 0 && (
        <div
          onDragOver={(e) => {
            e.preventDefault();
            setDragging(true);
          }}
          onDragLeave={() => setDragging(false)}
          onDrop={(e) => {
            e.preventDefault();
            setDragging(false);
            chooseFile(e.dataTransfer.files?.[0] ?? null);
          }}
          className={`rounded-xl border p-8 transition ${
            dragging ? 'border-primary bg-primary/10' : 'border-border bg-surface'
          }`}
        >
          <label className="block text-sm font-semibold text-text" htmlFor="policy-file">
            Step 1 · Choose a policy file
          </label>
          <p className="mt-1 text-sm text-muted">Drag and drop or browse — PDF, DOCX, TXT, or MD up to 10 MB.</p>
          <input
            id="policy-file"
            ref={inputRef}
            type="file"
            accept=".pdf,.docx,.txt,.md,.csv"
            onChange={(event) => chooseFile(event.target.files?.[0] ?? null)}
            className="mt-4 block w-full rounded-lg border border-dashed border-border bg-bg p-3 text-sm text-text file:mr-4 file:rounded-md file:border-0 file:bg-primary/20 file:px-3 file:py-1 file:text-xs file:font-semibold file:text-primary"
          />
          <button
            type="button"
            disabled={!file}
            onClick={() => setStep(1)}
            className="mt-5 rounded-lg bg-primary px-4 py-2 text-sm font-semibold text-black hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-40"
          >
            Continue
          </button>
        </div>
      )}

      {step === 1 && file && (
        <div className="space-y-5 rounded-xl border border-border bg-surface p-8">
          <h2 className="text-sm font-semibold text-text">Step 2 · Confirm</h2>
          <dl className="grid gap-3 text-sm">
            <div className="flex justify-between gap-4 border-b border-border pb-2">
              <dt className="text-muted">File</dt>
              <dd className="font-medium text-text">{file.name}</dd>
            </div>
            <div className="flex justify-between gap-4 border-b border-border pb-2">
              <dt className="text-muted">Size</dt>
              <dd className="font-medium text-text">{Math.ceil(file.size / 1024)} KB</dd>
            </div>
            <div className="flex items-center justify-between gap-4">
              <dt className="text-muted">
                <label htmlFor="jurisdiction">Jurisdiction</label>
              </dt>
              <dd>
                <select
                  id="jurisdiction"
                  value={jurisdiction}
                  onChange={(event) => setJurisdiction(event.target.value)}
                  className="rounded-lg border border-border bg-bg px-3 py-1.5 text-sm text-text"
                >
                  <option value="IN">India (IN)</option>
                </select>
              </dd>
            </div>
          </dl>

          {busy && <PipelineStages completedStages={completedStages} activeStage={activeStage} />}

          <div className="flex gap-3">
            <button
              type="button"
              onClick={() => setStep(0)}
              className="rounded-lg border border-border px-4 py-2 text-sm font-medium text-text hover:bg-surfaceHover"
            >
              Back
            </button>
            <button
              type="button"
              onClick={runAnalysis}
              disabled={busy}
              className="rounded-lg bg-primary px-4 py-2 text-sm font-semibold text-black hover:opacity-90 disabled:opacity-40"
            >
              {busy ? 'Analysing…' : 'Analyse document'}
            </button>
          </div>
        </div>
      )}

      {step === 2 && result && (
        <div className="space-y-4">
          {result.fallback_banner && (
            <div
              role="status"
              className="rounded-lg border border-sev-medium/50 bg-sev-medium/15 px-4 py-3 text-sm font-semibold text-amber-200"
            >
              {result.fallback_banner}
            </div>
          )}

          <div className="rounded-xl border border-border bg-surface p-5">
            <h2 className="text-sm font-semibold text-text">
              Step 3 · Results for {result.filename}
            </h2>
            <p className="mt-1 text-sm text-muted">
              {result.findings.length} possible finding(s) across {result.rules_considered} rules. Every item requires human review.
            </p>
            <button
              type="button"
              onClick={reset}
              className="mt-3 rounded-lg border border-border px-3 py-1.5 text-sm font-medium text-text hover:bg-surfaceHover"
            >
              Analyse another
            </button>
          </div>

          {result.findings.map((finding, index) => (
            <article
              key={`${finding.rule_id}-${index}`}
              className="rounded-xl border border-border bg-surface p-5"
            >
              <div className="flex flex-wrap items-center gap-2">
                <SeverityBadge severity={finding.severity} />
                <span className="font-mono text-xs text-muted">{finding.rule_id}</span>
                <span className="text-xs font-medium uppercase tracking-wide text-primary">
                  {finding.finding_type.replace(/_/g, ' ')}
                </span>
              </div>
              <h3 className="mt-2 font-semibold text-text">{finding.rule_title}</h3>
              <p className="mt-1 text-sm text-muted">{finding.explanation}</p>
              {finding.document_excerpt && (
                <blockquote className="mt-3 border-l-4 border-primary/50 bg-bg p-3 text-sm text-text">
                  {finding.document_excerpt}
                </blockquote>
              )}
              {finding.source_url && (
                <a
                  href={finding.source_url}
                  target="_blank"
                  rel="noreferrer"
                  className="mt-2 inline-block text-xs font-medium text-primary hover:underline"
                >
                  Rule source
                </a>
              )}
            </article>
          ))}

          <p className="rounded-lg border border-sev-medium/30 bg-sev-medium/10 p-4 text-sm text-amber-200">
            {result.disclaimer}
          </p>
        </div>
      )}
    </section>
  );
}
