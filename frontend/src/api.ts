import type {
  DocumentCheckResult,
  Finding,
  OrgProfile,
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

export function listRules(filters?: {
  size_class?: string;
  sector?: string;
  sort_by?: string;
}): Promise<Paginated<Rule>> {
  const params = new URLSearchParams({
    limit: '500',
    jurisdiction: 'IN',
    sort_by: filters?.sort_by ?? 'latest',
  });
  if (filters?.size_class) params.set('size_class', filters.size_class);
  if (filters?.sector) params.set('sector', filters.sector);
  return request<Paginated<Rule>>(`/rules?${params.toString()}`);
}

export function saveBusinessProfile(profile: OrgProfile): Promise<unknown> {
  return request('/business-profile', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      legal_name: profile.legal_name,
      size_class: profile.size_class,
      sector: profile.sector,
      handles_personal_data: profile.handles_personal_data,
      handles_payments: profile.handles_payments,
      uses_cloud: profile.uses_cloud,
      exports: profile.exports,
    }),
  });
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

export async function analyseDocumentStream(
  file: File,
  jurisdiction: string,
  onEvent: (evt: { stage: string; status: string; detail?: string; result?: DocumentCheckResult }) => void,
): Promise<DocumentCheckResult> {
  const form = new FormData();
  form.append('file', file);
  form.append('jurisdiction', jurisdiction);
  const response = await fetch(`${BASE}/document-checks/stream`, {
    method: 'POST',
    body: form,
  });
  if (!response.ok) {
    const body = await response.text();
    throw new Error(body || `Request failed (${response.status})`);
  }
  if (!response.body) {
    return (await response.json()) as DocumentCheckResult;
  }
  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = '';
  let finalResult: DocumentCheckResult | null = null;
  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    const lines = buffer.split('\n\n');
    buffer = lines.pop() ?? '';
    for (const chunk of lines) {
      const line = chunk.trim();
      if (!line.startsWith('data:')) continue;
      const parsed = JSON.parse(line.slice(5).trim()) as {
        stage: string;
        status: string;
        detail?: string;
        result?: DocumentCheckResult;
      };
      onEvent(parsed);
      if (parsed.stage === 'complete' && parsed.result) {
        finalResult = parsed.result;
      }
    }
  }
  if (!finalResult) {
    throw new Error('Stream completed without a result');
  }
  return finalResult;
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
