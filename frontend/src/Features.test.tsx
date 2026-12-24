import { beforeEach, describe, expect, it, vi } from 'vitest';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import App from './App';

function setupFetchMock() {
  vi.stubGlobal(
    'fetch',
    vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const url = String(input);
      if (url.includes('/sources/catalog')) {
        return {
          ok: true,
          json: async () => ({
            authorities: [{ authority: 'SEBI', base_url: 'https://www.sebi.gov.in', urls: ['https://www.sebi.gov.in/test.html'] }],
            latest_fetch_log: [
              {
                fetched_at: '2026-12-24T00:00:00Z',
                authority: 'SEBI',
                url: 'https://www.sebi.gov.in/test.html',
                status: 'success',
                chars: '120000',
              },
            ],
            cached_file_count: 24,
          }),
        };
      }
      if (url.includes('/sources/scrape-url')) {
        return {
          ok: true,
          json: async () => ({
            source_id: 'SRC-001',
            url: 'https://www.cert-in.org.in/PDF/CERT-In_Directions_70B_28.04.2022.pdf',
            resolved_pdf_url: null,
            title: 'CERT-In Directions',
            chars: 13240,
            prompt_injection_hits: 0,
            preview: 'Any service provider shall report cyber incidents within 6 hours.',
          }),
        };
      }
      if (url.includes('/ml/status')) {
        return {
          ok: true,
          json: async () => ({
            base_model: 'BAAI/bge-small-en-v1.5',
            reranker_model: 'BAAI/bge-reranker-base',
            labels: ['obligation', 'threshold', 'definition', 'procedure', 'other'],
            default_mode: 'fallback: zero-shot',
            safety_boundary: 'Routing only',
            gpu_available: false,
            weights: { phase3a: false, phase3b: false },
            datasets: {
              phase3a: { total: 300, reviewed: 0, unreviewed: 300, label_distribution: {} },
              phase3b: { total: 400, reviewed: 0, unreviewed: 400, label_distribution: {} },
            },
            verified_metrics: { phase3a: null, phase3b: null },
            gold_evaluation: { rules_evaluated: 450, cases: 6, precision: 1, recall: 1, f1: 1, top1_accuracy: 1 },
          }),
        };
      }
      if (url.includes('/ml/drafts/review')) {
        return { ok: true, json: async () => ({ dataset: 'phase3a', index: 0, label: 'obligation', reviewed: true }) };
      }
      if (url.includes('/ml/drafts')) {
        return {
          ok: true,
          json: async () => ({
            dataset: 'phase3a',
            total_rows: 300,
            filtered_total: 300,
            reviewed_count: 0,
            unreviewed_count: 300,
            items: [
              {
                index: 0,
                text: 'Service providers shall keep logs for 180 days.',
                label: 'threshold',
                source_url: 'https://www.cert-in.org.in/example.pdf',
                labeller: 'llm_draft',
                reviewed: false,
              },
            ],
          }),
        };
      }
      if (url.includes('/ml/classify')) {
        return {
          ok: true,
          json: async () => ({ label: 'obligation', score: 0.88, mode: 'fallback: zero-shot', routing_only: true }),
        };
      }
      if (url.includes('/admin/retention')) {
        return {
          ok: true,
          json: async () => ({
            database: 'sqlite (dev-only)',
            upload_retention_days: 30,
            audit_retention_days: 365,
            immutable_records: ['review_decisions'],
          }),
        };
      }
      if (url.includes('/admin/audit')) {
        return {
          ok: true,
          json: async () => ({
            organisation_id: 'ORG001',
            model_runs: [{ run_id: 'R1', model_id: 'scraper', prompt_version: 'web-scrape-v1', evaluation_scores: {}, created_at: '2026-12-24' }],
            review_decisions: [],
            document_versions: [],
          }),
        };
      }
      if (url.includes('/admin/backup/verify') && init?.method === 'POST') {
        return {
          ok: true,
          json: async () => ({
            backup: { backup_path: 'backup.db', sha256: 'abc123', size_bytes: 4096, created_at: '2026-12-24' },
            verification: { ok: true, integrity: 'ok', sha256: 'abc123', tables: { regulatory_rules: 450 } },
          }),
        };
      }
      return { ok: true, json: async () => ({ items: [], total: 0, limit: 100, offset: 0 }) };
    }),
  );
}

describe('Sources, ML Pipeline, and Security pages', () => {
  beforeEach(() => {
    vi.resetAllMocks();
    setupFetchMock();
  });

  it('navigates to Sources page and triggers official URL scrape', async () => {
    render(<App />);
    fireEvent.click(screen.getByRole('button', { name: /Sources/ }));
    expect(await screen.findByText('Official Indian Sources')).toBeInTheDocument();
    expect(await screen.findByText('SEBI')).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'Scrape Official URL' }));
    expect(await screen.findByText(/Scraped & Stored \(SRC-001\)/)).toBeInTheDocument();
  });

  it('navigates to ML Pipeline page, classifies a clause, and reviews a draft', async () => {
    render(<App />);
    fireEvent.click(screen.getByRole('button', { name: /ML Pipeline/ }));
    expect(await screen.findByText('ML Clause Classifier & Human Review')).toBeInTheDocument();
    expect(await screen.findByText('fallback: zero-shot')).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'Classify Clause' }));
    await waitFor(() => expect(screen.getByText(/score 0.88/)).toBeInTheDocument());

    fireEvent.click(screen.getByRole('button', { name: 'obligation' }));
    await waitFor(() => expect(globalThis.fetch).toHaveBeenCalledWith(expect.stringContaining('/ml/drafts/review'), expect.anything()));
  });

  it('navigates to Security page and verifies SQLite backup', async () => {
    render(<App />);
    fireEvent.click(screen.getByRole('button', { name: /Security/ }));
    expect(await screen.findByText('Security, Audit Trail & SQLite Backup')).toBeInTheDocument();
    expect(await screen.findByText('sqlite (dev-only)')).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'Verify SQLite Backup' }));
    expect(await screen.findByText(/Backup SHA-256: abc123/)).toBeInTheDocument();
  });
});
