import { api } from './api';
import type { Paginated, SourceDocument, SourceSyncResponse } from '../types';

export const listSources = (
  limit = 20,
  offset = 0,
): Promise<Paginated<SourceDocument>> =>
  api
    .get<Paginated<SourceDocument>>('/sources', { params: { limit, offset } })
    .then((r) => r.data);

export const syncSources = async (): Promise<SourceSyncResponse> =>
  (await api.post<SourceSyncResponse>('/sources/sync')).data;
