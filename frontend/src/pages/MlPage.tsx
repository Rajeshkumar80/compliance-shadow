import { useEffect, useState } from 'react';
import {
  classifyClause,
  getMlStatus,
  listMlDrafts,
  reviewMlDraft,
  triggerMlTraining,
} from '../api';
import type {
  ClauseLabel,
  MlClassifyResponse,
  MlDraftListResponse,
  MlStatusResponse,
} from '../types';

const LABELS: ClauseLabel[] = ['obligation', 'threshold', 'definition', 'procedure', 'other'];

export function MlPage() {
  const [status, setStatus] = useState<MlStatusResponse | null>(null);
  const [dataset, setDataset] = useState<'phase3a' | 'phase3b'>('phase3a');
  const [unreviewedOnly, setUnreviewedOnly] = useState(true);
  const [drafts, setDrafts] = useState<MlDraftListResponse | null>(null);
  const [clauseInput, setClauseInput] = useState(
    'All service providers shall retain ICT system logs securely for 180 days.',
  );
  const [classification, setClassification] = useState<MlClassifyResponse | null>(null);
  const [trainNote, setTrainNote] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function refreshAll(ds = dataset, unrev = unreviewedOnly) {
    try {
      const [s, d] = await Promise.all([
        getMlStatus(),
        listMlDrafts({ dataset: ds, reviewed: unrev ? false : undefined, limit: 15 }),
      ]);
      setStatus(s);
      setDrafts(d);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Failed to load ML pipeline status');
    }
  }

  useEffect(() => {
    void refreshAll();
  }, [dataset, unreviewedOnly]);

  async function handleClassify(event: React.FormEvent) {
    event.preventDefault();
    setError(null);
    try {
      const res = await classifyClause(clauseInput);
      setClassification(res);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Classification failed');
    }
  }

  async function handleReview(index: number, label: ClauseLabel) {
    setError(null);
    try {
      await reviewMlDraft(dataset, index, label);
      await refreshAll();
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Could not save human review');
    }
  }

  async function handleTrain() {
    setError(null);
    setTrainNote(null);
    try {
      const res = await triggerMlTraining();
      setTrainNote(res.reason ?? `Training ${res.status} (${res.reviewed_clauses ?? 0} reviewed)`);
      await refreshAll();
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Training request failed');
    }
  }

  return (
    <section className="space-y-6">
      <header>
        <h1 className="text-2xl font-bold text-text">ML Clause Classifier & Human Review</h1>
        <p className="mt-1 text-sm text-muted">
          Pretrained BAAI/bge-small-en-v1.5 routing classifier, gold benchmark metrics, and authentic human labeling.
        </p>
      </header>

      {error && (
        <div className="rounded-lg border border-accent/40 bg-accent/10 px-4 py-3 text-sm text-accent">
          {error}
        </div>
      )}

      {status && (
        <div className="grid gap-4 md:grid-cols-3">
          <div className="rounded-xl border border-border bg-surface p-4">
            <p className="text-xs text-muted">Active Mode</p>
            <p className="mt-1 text-base font-semibold text-primary">{status.default_mode}</p>
            <p className="mt-1 text-xs text-muted">
              {status.base_model} · GPU: {status.gpu_available ? 'CUDA' : 'CPU'}
            </p>
          </div>
          <div className="rounded-xl border border-border bg-surface p-4">
            <p className="text-xs text-muted">Gold Retrieval Evaluation</p>
            <p className="mt-1 text-base font-semibold text-text">
              {status.gold_evaluation
                ? `F1 ${status.gold_evaluation.f1} · Top-1 ${(status.gold_evaluation.top1_accuracy * 100).toFixed(0)}%`
                : 'Not run yet'}
            </p>
            <p className="mt-1 text-xs text-muted">
              {status.gold_evaluation
                ? `${status.gold_evaluation.cases} cases · ${status.gold_evaluation.rules_evaluated} rules`
                : status.safety_boundary}
            </p>
          </div>
          <div className="rounded-xl border border-border bg-surface p-4">
            <p className="text-xs text-muted">Human Reviewed Labels</p>
            <p className="mt-1 text-base font-semibold text-text">
              {status.datasets.phase3a.reviewed}/{status.datasets.phase3a.total} (3a) ·{' '}
              {status.datasets.phase3b.reviewed}/{status.datasets.phase3b.total} (3b)
            </p>
            <button
              type="button"
              onClick={handleTrain}
              className="mt-2 rounded border border-primary/50 bg-primary/15 px-3 py-1 text-xs font-semibold text-primary hover:bg-primary/25"
            >
              Train Phase 3a Classifier
            </button>
          </div>
        </div>
      )}

      {trainNote && (
        <div className="rounded-lg border border-primary/40 bg-primary/10 px-4 py-2 text-xs text-primary">
          {trainNote}
        </div>
      )}

      <form onSubmit={handleClassify} className="space-y-3 rounded-xl border border-border bg-surface p-5">
        <label htmlFor="clause-test-input" className="block text-sm font-semibold text-text">
          Test Routing Classification
        </label>
        <textarea
          id="clause-test-input"
          rows={2}
          value={clauseInput}
          onChange={(e) => setClauseInput(e.target.value)}
          className="w-full rounded-lg border border-border bg-bg p-3 text-sm text-text focus:border-primary focus:outline-none"
        />
        <div className="flex flex-wrap items-center gap-4">
          <button
            type="submit"
            className="rounded-lg bg-primary px-4 py-2 text-sm font-semibold text-bg hover:bg-primary/90"
          >
            Classify Clause
          </button>
          {classification && (
            <span className="text-sm text-text">
              Label: <strong className="text-primary">{classification.label}</strong> (score{' '}
              {classification.score}, {classification.mode})
            </span>
          )}
        </div>
      </form>

      <div className="space-y-4 rounded-xl border border-border bg-surface p-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h2 className="text-sm font-semibold text-text">Annotation Workbench</h2>
          <div className="flex items-center gap-2 text-xs">
            <button
              type="button"
              onClick={() => setDataset('phase3a')}
              className={`rounded px-3 py-1 font-medium ${
                dataset === 'phase3a' ? 'bg-primary text-bg' : 'border border-border text-muted'
              }`}
            >
              Phase 3a
            </button>
            <button
              type="button"
              onClick={() => setDataset('phase3b')}
              className={`rounded px-3 py-1 font-medium ${
                dataset === 'phase3b' ? 'bg-primary text-bg' : 'border border-border text-muted'
              }`}
            >
              Phase 3b
            </button>
            <button
              type="button"
              onClick={() => setUnreviewedOnly(!unreviewedOnly)}
              className="rounded border border-border px-3 py-1 text-muted hover:text-text"
            >
              {unreviewedOnly ? 'Showing unreviewed' : 'Showing all'}
            </button>
          </div>
        </div>

        {drafts?.items.map((item) => (
          <div key={item.index} className="space-y-2 rounded-lg border border-border bg-bg p-4">
            <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-muted">
              <span>
                #{item.index} · draft: <strong className="text-text">{item.label}</strong> ·{' '}
                {item.reviewed ? 'human reviewed' : 'unreviewed draft'}
              </span>
              <a
                href={item.source_url}
                target="_blank"
                rel="noreferrer"
                className="text-primary hover:underline"
              >
                Source
              </a>
            </div>
            <p className="text-sm text-text">{item.text}</p>
            <div className="flex flex-wrap gap-2 pt-1">
              {LABELS.map((lbl) => (
                <button
                  key={lbl}
                  type="button"
                  onClick={() => void handleReview(item.index, lbl)}
                  className={`rounded border px-2.5 py-1 text-xs font-medium transition ${
                    item.label === lbl
                      ? 'border-primary bg-primary/20 text-primary'
                      : 'border-border text-muted hover:border-primary/50 hover:text-text'
                  }`}
                >
                  {lbl}
                </button>
              ))}
            </div>
          </div>
        ))}
      </div>
    </section>
  );
}
