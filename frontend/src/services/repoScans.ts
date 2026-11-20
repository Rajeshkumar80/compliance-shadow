import { api } from './api';
import type {
  Paginated,
  RepoScanDetail,
  RepoScanJobResponse,
  RepoScanRequest,
  RepoScanSummary,
} from '../types';

export const createScan = async (payload: RepoScanRequest): Promise<RepoScanJobResponse> =>
  (await api.post<RepoScanJobResponse>('/repo-scans', payload)).data;

export const getScan = (jobId: string): Promise<RepoScanDetail> =>
  api.get<RepoScanDetail>(`/repo-scans/${jobId}`).then((r) => r.data);

export const listScans = (
  limit = 20,
  offset = 0,
): Promise<Paginated<RepoScanSummary>> =>
  api
    .get<Paginated<RepoScanSummary>>('/repo-scans', { params: { limit, offset } })
    .then((r) => r.data);
