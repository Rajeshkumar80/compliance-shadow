import { api } from './api';
import type {
  FindingReviewRequest,
  FindingReviewResponse,
  FindingStatus,
  Paginated,
  RepoFinding,
  Severity,
} from '../types';

export interface FindingFilters {
  severity?: Severity | '';
  status?: FindingStatus | '';
  limit?: number;
  offset?: number;
}

export const listFindings = (filters: FindingFilters = {}): Promise<Paginated<RepoFinding>> => {
  const { severity, status, limit = 20, offset = 0 } = filters;
  return api
    .get<Paginated<RepoFinding>>('/findings', {
      params: {
        limit,
        offset,
        ...(severity ? { severity } : {}),
        ...(status ? { status } : {}),
      },
    })
    .then((r) => r.data);
};

export const getFinding = (findingId: string): Promise<RepoFinding> =>
  api.get<RepoFinding>(`/findings/${findingId}`).then((r) => r.data);

export const reviewFinding = async (
  findingId: string,
  payload: FindingReviewRequest,
): Promise<FindingReviewResponse> =>
  (await api.post<FindingReviewResponse>(`/findings/${findingId}/review`, payload)).data;
