import { api } from './api';
import type { Paginated, RegulatoryRule } from '../types';

export const listRules = (
  jurisdiction?: string,
  limit = 100,
  offset = 0,
): Promise<Paginated<RegulatoryRule>> =>
  api
    .get<Paginated<RegulatoryRule>>('/regulatory-rules', {
      params: { limit, offset, ...(jurisdiction ? { jurisdiction } : {}) },
    })
    .then((r) => r.data);
