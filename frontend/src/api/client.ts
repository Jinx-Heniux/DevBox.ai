// Typed API client (NFR-6). Types come from schema.d.ts, generated from the backend's OpenAPI
// schema; a backend contract change that breaks a call fails `vue-tsc`.
import createClient, { type Middleware } from 'openapi-fetch';

import type { components, paths } from './schema';

export type Category = components['schemas']['Category'];
export type AppSummary = components['schemas']['AppSummary'];
export type AppDetail = components['schemas']['AppDetail'];
export type AppPage = components['schemas']['AppPage'];
export type Me = components['schemas']['Me'];
export type SortOrder = NonNullable<paths['/api/v1/apps']['get']['parameters']['query']>['sort'] &
  string;

const UNSAFE_METHODS = new Set(['POST', 'PUT', 'PATCH', 'DELETE']);

let csrfToken: string | null = null;

/** Set from `GET /me` by the session store (`stores/session.ts`); null when signed out. */
export function setCsrfToken(token: string | null): void {
  csrfToken = token;
}

/** SEC-3: every state-changing request carries the session's CSRF token. */
export const csrfMiddleware: Middleware = {
  onRequest({ request }) {
    if (UNSAFE_METHODS.has(request.method.toUpperCase()) && csrfToken !== null) {
      request.headers.set('X-CSRF-Token', csrfToken);
    }
    return request;
  },
};

export class ApiError extends Error {
  readonly status: number;
  readonly body: unknown;

  constructor(status: number, body: unknown) {
    super(`API request failed with status ${status}`);
    this.name = 'ApiError';
    this.status = status;
    this.body = body;
  }
}

export interface ClientOptions {
  baseUrl?: string;
  fetch?: typeof fetch;
}

export function createApiClient(options: ClientOptions = {}) {
  const client = createClient<paths>({
    baseUrl: options.baseUrl ?? window.location.origin,
    fetch: options.fetch ?? ((input: Request) => globalThis.fetch(input)),
    credentials: 'same-origin',
  });
  client.use(csrfMiddleware);
  return client;
}

export const api = createApiClient();

/** Returns the body of a successful response and throws ApiError for anything else. */
export function unwrap<T>(result: { data?: T; error?: unknown; response: Response }): T {
  if (!result.response.ok || result.data === undefined) {
    throw new ApiError(result.response.status, result.error);
  }
  return result.data;
}

interface ValidationIssue {
  loc: (string | number)[];
  msg: string;
}

function isValidationIssue(value: unknown): value is ValidationIssue {
  if (typeof value !== 'object' || value === null) return false;
  const v = value as Record<string, unknown>;
  return Array.isArray(v.loc) && typeof v.msg === 'string';
}

/**
 * UX-4: maps a FastAPI 422 body to messages per field, so each error is shown next to its
 * field. The location's first part (`body`, `query`, `path`) is dropped; nested fields are
 * joined with dots. Errors with no field go under the empty key.
 */
export function fieldErrors(error: unknown): Record<string, string[]> {
  const result: Record<string, string[]> = {};
  const detail = error instanceof ApiError ? error.body : error;
  if (typeof detail !== 'object' || detail === null) return result;
  const issues = (detail as { detail?: unknown }).detail;
  if (!Array.isArray(issues)) return result;
  for (const issue of issues) {
    if (!isValidationIssue(issue)) continue;
    const field = issue.loc.slice(1).join('.');
    (result[field] ??= []).push(issue.msg);
  }
  return result;
}
