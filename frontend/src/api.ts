import type {
  DocumentCheckResult,
  Finding,
  Paginated,
  Rule,
  ScanAnalysis,
} from './types';

const BASE = '/api/v1';

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${BASE}${path}`, init);
  if (!response.ok) {
    const body = await response.text();
    throw new Error(body || `Request failed (${response.status})`);
  }
  return (await response.json()) as T;
}

export function listRules(): Promise<Paginated<Rule>> {
  return request<Paginated<Rule>>('/rules?limit=100');
}

export function listFindings(): Promise<Paginated<Finding>> {
  return request<Paginated<Finding>>('/findings?limit=100');
}

export function reviewFinding(
  findingId: string,
  decision: 'approve' | 'reject' | 'amend',
  reviewerNote?: string,
): Promise<unknown> {
  return request(`/findings/${findingId}/review`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ decision, reviewer_note: reviewerNote }),
  });
}

export function analyseDocument(file: File, jurisdiction: string): Promise<DocumentCheckResult> {
  const form = new FormData();
  form.append('file', file);
  form.append('jurisdiction', jurisdiction);
  return request<DocumentCheckResult>('/document-checks', {
    method: 'POST',
    body: form,
  });
}

export function startScan(url: string, jurisdiction: string): Promise<{ job_id: string }> {
  return request('/repo-scans', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ url, jurisdiction, policy_profile: 'default' }),
  });
}

export interface ScanJob {
  job_id: string;
  status: 'pending' | 'running' | 'completed' | 'failed';
  repository_url?: string;
  findings: Finding[];
  error?: string;
}

export function getScan(jobId: string): Promise<ScanJob> {
  return request<ScanJob>(`/repo-scans/${jobId}`);
}

export function getScanAnalysis(
  jobId: string,
): Promise<{ job_id: string; status: string; analysis: ScanAnalysis[] }> {
  return request(`/repo-scans/${jobId}/analysis`);
}
