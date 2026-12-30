// A fake GitHub for the end-to-end tests (SEC-17, D-16, risk R4): no real GitHub, accounts or
// secrets. Test-only; it is never built into the SPA or packaged, and the backend refuses to
// start in production with any GitHub but the real one (backend/app/config.py).
//
// It answers the three calls sign-in makes (token exchange, profile, token revocation), checks
// the client credentials and PKCE like GitHub does, and serves an authorize page where a test
// types any GitHub login and clicks Authorize or Cancel. Each login is a different user, so
// tests running in parallel do not share one. Run with `node e2e/fake-github.ts`; Playwright
// starts it (playwright.config.ts).
import { createHash, randomBytes } from 'node:crypto';
import { createServer, type IncomingMessage, type ServerResponse } from 'node:http';

export const FAKE_GITHUB_PORT = 8002;
export const FAKE_GITHUB_URL = `http://127.0.0.1:${FAKE_GITHUB_PORT}`;
export const FAKE_CLIENT_ID = 'e2e-client-id';
export const FAKE_CLIENT_SECRET = 'e2e-not-a-real-secret';

interface Profile {
  id: number;
  login: string;
  name: string | null;
  avatar_url: string;
}

interface Grant {
  profile: Profile;
  codeChallenge: string;
  redirectUri: string;
}

const grants = new Map<string, Grant>();
const tokens = new Map<string, Profile>();

/** A stable numeric id per login, so signing in again finds the same user. */
function profileFor(login: string, name: string): Profile {
  const id = createHash('sha256').update(login).digest().readUIntBE(0, 6);
  return { id, login, name: name || null, avatar_url: `https://avatars.example/u/${id}` };
}

function pkceChallenge(verifier: string): string {
  return createHash('sha256').update(verifier).digest('base64url');
}

function escapeHtml(value: string): string {
  return value.replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
}

async function readBody(request: IncomingMessage): Promise<string> {
  const chunks: Buffer[] = [];
  for await (const chunk of request) chunks.push(chunk as Buffer);
  return Buffer.concat(chunks).toString('utf8');
}

function send(response: ServerResponse, status: number, body = '', type = 'text/plain'): void {
  response.writeHead(status, { 'Content-Type': type });
  response.end(body);
}

function redirect(response: ServerResponse, location: string): void {
  response.writeHead(302, { Location: location });
  response.end();
}

/** GitHub's "Authorize application" page, reduced to a login field and two buttons. */
function authorizePage(query: URLSearchParams, response: ServerResponse): void {
  if (query.get('client_id') !== FAKE_CLIENT_ID || query.get('code_challenge_method') !== 'S256') {
    send(response, 400, 'bad authorize request');
    return;
  }
  const hidden = ['redirect_uri', 'state', 'code_challenge']
    .map((key) => `<input type="hidden" name="${key}" value="${escapeHtml(query.get(key) ?? '')}">`)
    .join('');
  const page = `<!doctype html><html lang="en"><head><meta charset="utf-8">
<title>Fake GitHub · Authorize</title></head><body><main>
<h1>Authorize DevBox.ai (fake GitHub for tests)</h1>
<form method="post" action="/login/oauth/authorize/decide">${hidden}
<label>GitHub login <input name="login" required></label>
<label>Display name <input name="name"></label>
<button name="decision" value="approve">Authorize</button>
<button name="decision" value="cancel" formnovalidate>Cancel</button>
</form></main></body></html>`;
  send(response, 200, page, 'text/html; charset=utf-8');
}

/** The user's choice on the authorize page: back to the portal with a code or an error. */
function decide(form: URLSearchParams, response: ServerResponse): void {
  const redirectUri = form.get('redirect_uri') ?? '';
  if (!redirectUri.endsWith('/api/v1/auth/github/callback')) {
    send(response, 400, 'bad redirect_uri');
    return;
  }
  const back = new URL(redirectUri);
  back.searchParams.set('state', form.get('state') ?? '');
  if (form.get('decision') === 'approve') {
    const code = randomBytes(10).toString('hex');
    const profile = profileFor(form.get('login') ?? '', form.get('name') ?? '');
    grants.set(code, { profile, codeChallenge: form.get('code_challenge') ?? '', redirectUri });
    back.searchParams.set('code', code);
  } else {
    back.searchParams.set('error', 'access_denied');
  }
  redirect(response, back.toString());
}

/** POST /login/oauth/access_token: a code and its PKCE verifier for a token, once. */
function exchange(form: URLSearchParams, response: ServerResponse): void {
  const grant = grants.get(form.get('code') ?? '');
  grants.delete(form.get('code') ?? '');
  const valid =
    grant !== undefined &&
    form.get('client_id') === FAKE_CLIENT_ID &&
    form.get('client_secret') === FAKE_CLIENT_SECRET &&
    form.get('redirect_uri') === grant.redirectUri &&
    pkceChallenge(form.get('code_verifier') ?? '') === grant.codeChallenge;
  if (!valid) {
    // GitHub answers a bad code with 200 and an error body.
    send(response, 200, JSON.stringify({ error: 'bad_verification_code' }), 'application/json');
    return;
  }
  const token = `gho_fake${randomBytes(16).toString('hex')}`;
  tokens.set(token, grant.profile);
  send(
    response,
    200,
    JSON.stringify({ access_token: token, token_type: 'bearer', scope: '' }),
    'application/json',
  );
}

function profile(request: IncomingMessage, response: ServerResponse): void {
  const token = request.headers.authorization?.replace(/^Bearer /, '') ?? '';
  const user = tokens.get(token);
  if (user === undefined) send(response, 401, '{"message":"Bad credentials"}', 'application/json');
  else send(response, 200, JSON.stringify(user), 'application/json');
}

async function revoke(request: IncomingMessage, response: ServerResponse): Promise<void> {
  const expected = `Basic ${Buffer.from(`${FAKE_CLIENT_ID}:${FAKE_CLIENT_SECRET}`).toString('base64')}`;
  if (request.headers.authorization !== expected) {
    send(response, 401);
    return;
  }
  const { access_token: token } = JSON.parse(await readBody(request)) as { access_token: string };
  tokens.delete(token);
  send(response, 204);
}

async function handle(request: IncomingMessage, response: ServerResponse): Promise<void> {
  const url = new URL(request.url ?? '/', FAKE_GITHUB_URL);
  const route = `${request.method} ${url.pathname}`;
  if (route === 'GET /') send(response, 200, 'fake GitHub');
  else if (route === 'GET /login/oauth/authorize') authorizePage(url.searchParams, response);
  else if (route === 'POST /login/oauth/authorize/decide')
    decide(new URLSearchParams(await readBody(request)), response);
  else if (route === 'POST /login/oauth/access_token')
    exchange(new URLSearchParams(await readBody(request)), response);
  else if (route === 'GET /user') profile(request, response);
  else if (route === `DELETE /applications/${FAKE_CLIENT_ID}/token`)
    await revoke(request, response);
  else send(response, 404);
}

if (import.meta.url === `file://${process.argv[1]}`) {
  createServer((request, response) => {
    handle(request, response).catch(() => send(response, 500));
  }).listen(FAKE_GITHUB_PORT, '127.0.0.1');
}
