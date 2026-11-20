import axios from 'axios';
import type { ErrorResponse } from '../types';

export class ApiError extends Error {
  code?: string;
  requestId?: string;

  constructor(message: string, code?: string, requestId?: string) {
    super(message);
    this.name = 'ApiError';
    this.code = code;
    this.requestId = requestId;
  }
}

export class BackendOfflineError extends Error {
  constructor() {
    super('Backend offline — start the FastAPI server on port 8000.');
    this.name = 'BackendOfflineError';
  }
}

export const isOffline = (error: unknown): boolean =>
  error instanceof ApiError && error.code === 'OFFLINE';

export const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE ?? '/api/v1',
  timeout: 20000,
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    const body = error?.response?.data as ErrorResponse | undefined;
    if (body && typeof body === 'object' && typeof body.message === 'string') {
      return Promise.reject(
        new ApiError(body.message, body.error_code, body.request_id),
      );
    }
    if (!error?.response) {
      return Promise.reject(
        new ApiError(
          'Backend unreachable — start the FastAPI server on port 8000.',
          'OFFLINE',
        ),
      );
    }
    return Promise.reject(new ApiError(error?.message ?? 'Request failed'));
  },
);

/**
 * Calls the API and re-throws as BackendOfflineError when the server is
 * unreachable. All other errors propagate unchanged.
 * Pages must catch BackendOfflineError and show an offline banner.
 */
export async function withFallback<T>(
  call: () => Promise<T>,
  _fallback?: () => T,
): Promise<T> {
  try {
    return await call();
  } catch (error) {
    if (isOffline(error)) {
      throw new BackendOfflineError();
    }
    throw error;
  }
}
