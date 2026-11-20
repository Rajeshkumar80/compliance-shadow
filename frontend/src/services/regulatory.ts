import { api } from './api';
import type {
  Paginated,
  RegulatoryChange,
  RegulatoryDocument,
} from '../types';

export const listDocuments = (
  limit = 20,
  offset = 0,
): Promise<Paginated<RegulatoryDocument>> =>
  api
    .get<Paginated<RegulatoryDocument>>('/regulatory-documents', {
      params: { limit, offset },
    })
    .then((r) => r.data);

export const getDocument = (documentId: string): Promise<RegulatoryDocument> =>
  api
    .get<RegulatoryDocument>(`/regulatory-documents/${documentId}`)
    .then((r) => r.data);

export const listChanges = (
  limit = 20,
  offset = 0,
): Promise<Paginated<RegulatoryChange>> =>
  api
    .get<Paginated<RegulatoryChange>>('/regulatory-changes', {
      params: { limit, offset },
    })
    .then((r) => r.data);
