// SEC-3 and UX-4: the API client attaches the CSRF header on writes and maps 422s to fields.
import { afterEach, describe, expect, it, vi } from 'vitest';

import { ApiError, createApiClient, fieldErrors, setCsrfToken, unwrap } from '@/api/client';

function recordingFetch() {
  const calls: Request[] = [];
  const fetch = vi.fn(async (input: Request) => {
    calls.push(input);
    return new Response('{}', { status: 200, headers: { 'content-type': 'application/json' } });
  });
  return { calls, fetch: fetch as unknown as typeof globalThis.fetch };
}

afterEach(() => setCsrfToken(null));

describe('API client', () => {
  it.each(['POST', 'PUT', 'PATCH', 'DELETE'] as const)(
    'sends X-CSRF-Token on %s',
    async (method) => {
      setCsrfToken('token-123');
      const { calls, fetch } = recordingFetch();
      const client = createApiClient({ baseUrl: 'http://t', fetch });
      // Write endpoints arrive in step 8; the middleware works on any path and method.
      await client.request(method as never, '/api/v1/health' as never);
      expect(calls[0]?.headers.get('X-CSRF-Token')).toBe('token-123');
    },
  );

  it('does not send the token on GET', async () => {
    setCsrfToken('token-123');
    const { calls, fetch } = recordingFetch();
    await createApiClient({ baseUrl: 'http://t', fetch }).GET('/api/v1/health');
    expect(calls[0]?.headers.get('X-CSRF-Token')).toBeNull();
  });

  it('sends no token when signed out', async () => {
    const { calls, fetch } = recordingFetch();
    await createApiClient({ baseUrl: 'http://t', fetch }).request('POST' as never, '/x' as never);
    expect(calls[0]?.headers.has('X-CSRF-Token')).toBe(false);
  });

  it('sends cookies only to its own origin', async () => {
    const { calls, fetch } = recordingFetch();
    await createApiClient({ baseUrl: 'http://t', fetch }).GET('/api/v1/health');
    expect(calls[0]?.credentials).toBe('same-origin');
  });

  it('unwrap throws ApiError with the status', () => {
    const response = new Response(null, { status: 404 });
    expect(() => unwrap({ error: { detail: 'App not found' }, response })).toThrow(ApiError);
    try {
      unwrap({ error: { detail: 'x' }, response });
    } catch (err) {
      expect((err as ApiError).status).toBe(404);
    }
    expect(unwrap({ data: { ok: 1 }, response: new Response(null, { status: 200 }) })).toEqual({
      ok: 1,
    });
  });

  it('maps FastAPI 422 errors to field messages', () => {
    const body = {
      detail: [
        { loc: ['body', 'name'], msg: 'String should have at most 80 characters', type: 'x' },
        { loc: ['body', 'name'], msg: 'Second problem', type: 'x' },
        { loc: ['body', 'tags', 2], msg: 'Too long', type: 'x' },
        { loc: ['body'], msg: 'Invalid body', type: 'x' },
        { nonsense: true },
      ],
    };
    expect(fieldErrors(new ApiError(422, body))).toEqual({
      name: ['String should have at most 80 characters', 'Second problem'],
      'tags.2': ['Too long'],
      '': ['Invalid body'],
    });
    expect(fieldErrors({ detail: 'Not a list' })).toEqual({});
    expect(fieldErrors(null)).toEqual({});
  });
});
