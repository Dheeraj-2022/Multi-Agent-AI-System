/* ── API Client – communicates with the FastAPI backend ── */

import type {
  QueryRequest,
  QueryResponse,
  HealthResponse,
  SessionInfo,
  SessionMemory,
} from '../types';

const BASE_URL = '/api';

class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
  ) {
    super(message);
    this.name = 'ApiError';
  }
}

async function request<T>(
  path: string,
  options: RequestInit = {},
): Promise<T> {
  const url = `${BASE_URL}${path}`;
  const res = await fetch(url, {
    headers: {
      'Content-Type': 'application/json',
      ...options.headers,
    },
    ...options,
  });

  if (!res.ok) {
    const body = await res.text().catch(() => 'Unknown error');
    throw new ApiError(res.status, body);
  }

  return res.json();
}

/* ── Public API functions ── */

export async function submitQuery(req: QueryRequest): Promise<QueryResponse> {
  return request<QueryResponse>('/query', {
    method: 'POST',
    body: JSON.stringify(req),
  });
}

export async function getHealth(): Promise<HealthResponse> {
  return request<HealthResponse>('/health');
}

export async function getSession(sessionId: string): Promise<SessionInfo> {
  return request<SessionInfo>(`/sessions/${sessionId}`);
}

export async function getSessionMemory(
  sessionId: string,
  lastN = 20,
): Promise<SessionMemory> {
  return request<SessionMemory>(`/memory/${sessionId}?last_n=${lastN}`);
}

export { ApiError };
