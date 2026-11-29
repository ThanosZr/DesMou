// DesMou submission relay (Cloudflare Worker): the logic. src/index.js is the Worker entry, which
// must export only its handler (workerd treats every named export of the entry as an entrypoint).
//
// DesMou submission relay (Cloudflare Worker).
//
// Lets a DesMou user without a GitHub account send a solution for review: the Worker checks
// the package, then opens a pull request in ONE sandbox repository as a GitHub App. It never
// merges; people review every PR. The App's private key lives only in Cloudflare secrets.
//
// Request:  POST /submit, Content-Type: application/json, body = submission (see SCHEMA).
// Response: 201 {status:"received", reference} | 4xx {error} | 429 | 502 {error:"upstream"}.
// No submission content, address or header is logged.

export const SCHEMA = 'desmou-submission-v1';
const ALLOWED = /^[a-z0-9][a-z0-9._-]{0,63}(\/[a-z0-9][a-z0-9._-]{0,63}){0,3}$/i; // up to 4 levels
const EXTENSIONS = ['.md', '.tex', '.txt', '.png', '.jpg', '.jpeg', '.pdf'];
// No @ (mentions), # (issue links), [ ] (links), < > or | (HTML, tables) in the free-text fields.
const TEXT_FIELD = /^[\p{L}\p{N} .,:;()\/+'"&_-]{1,120}$/u;
// Names Git for Windows refuses to check out (core.protectNTFS): a device name with any
// extension, or a part ending in a dot. The DesMou package refuses them too (D138, D163).
const DEVICE = /^(?:con|prn|aux|nul|com[0-9]|lpt[0-9])(?:\..*)?$/i;

export class Rejected extends Error {
  constructor(status, error) { super(error); this.status = status; this.error = error; }
}

function base64ToBytes(text) {
  if (typeof text !== 'string' || !/^[A-Za-z0-9+/]*={0,2}$/.test(text) || text.length % 4) {
    throw new Rejected(400, 'file content must be base64');
  }
  const raw = atob(text);
  const out = new Uint8Array(raw.length);
  for (let i = 0; i < raw.length; i++) out[i] = raw.charCodeAt(i);
  return out;
}

// Validate the whole package before any call to GitHub. Returns a normalized copy.
export function validate(body, limits) {
  if (!body || typeof body !== 'object' || Array.isArray(body)) throw new Rejected(400, 'body must be a JSON object');
  const keys = Object.keys(body).sort().join(',');
  const expected = 'client,course,exam,files,license,problem,schema,title';
  if (keys !== expected) throw new Rejected(400, 'fields must be exactly: ' + expected);
  if (body.schema !== SCHEMA) throw new Rejected(400, 'unknown schema');
  if (!limits.licenses.includes(body.license)) throw new Rejected(400, 'the license must be one of: ' + limits.licenses.join(', '));
  const text = {};
  for (const field of ['course', 'exam', 'problem', 'title']) {
    // NFC first: Greek typed or copied on macOS may arrive decomposed (a letter and a
    // combining accent), which is the same text and was refused (D163).
    const value = typeof body[field] === 'string' ? body[field].normalize('NFC') : null;
    if (value === null || !TEXT_FIELD.test(value)) throw new Rejected(400, field + ' is missing or has characters that are not allowed');
    text[field] = value;
  }
  if (typeof body.client !== 'string' || !/^DesMou [0-9]+\.[0-9]+\.[0-9]+$/.test(body.client)) throw new Rejected(400, 'client must be "DesMou x.y.z"');
  if (!Array.isArray(body.files) || body.files.length < 1 || body.files.length > limits.maxFiles) {
    throw new Rejected(400, 'between 1 and ' + limits.maxFiles + ' files');
  }
  let total = 0;
  const seen = new Set();
  const files = body.files.map((f) => {
    if (!f || typeof f !== 'object' || Object.keys(f).sort().join(',') !== 'content,path') throw new Rejected(400, 'each file is {path, content}');
    const path = f.path;
    if (typeof path !== 'string' || !ALLOWED.test(path) || path.split('/').some((p) => p === '.' || p === '..' || p.startsWith('.') || p.endsWith('.') || DEVICE.test(p))) {
      throw new Rejected(400, 'file path not allowed');
    }
    if (!EXTENSIONS.some((e) => path.toLowerCase().endsWith(e))) throw new Rejected(400, 'file type not allowed');
    const key = path.toLowerCase();
    if (seen.has(key)) throw new Rejected(400, 'duplicate file path');
    seen.add(key);
    const bytes = base64ToBytes(f.content);
    total += bytes.length;
    if (total > limits.maxBytes) throw new Rejected(413, 'package larger than ' + limits.maxBytes + ' bytes');
    return { path, content: f.content, size: bytes.length };
  });
  return { ...text, client: body.client, license: body.license, files, total };
}

// ---------------------------------------------------------------- GitHub App authentication

function pemToPkcs8(pem) {
  if (!pem.includes('BEGIN PRIVATE KEY')) throw new Error('the App key must be PKCS#8 (openssl pkcs8 -topk8 -nocrypt)');
  const b64 = pem.replace(/-----[^-]+-----/g, '').replace(/\s+/g, '');
  return base64ToBytes(b64).buffer;
}

function b64url(bytes) {
  let s = '';
  for (const b of new Uint8Array(bytes)) s += String.fromCharCode(b);
  return btoa(s).replace(/=+$/, '').replace(/\+/g, '-').replace(/\//g, '_');
}

// RS256 JWT for the App: issued 60 s in the past for clock drift, valid 9 minutes (GitHub allows 10).
export async function appJwt(appId, pem, now = Math.floor(Date.now() / 1000)) {
  const key = await crypto.subtle.importKey('pkcs8', pemToPkcs8(pem), { name: 'RSASSA-PKCS1-v1_5', hash: 'SHA-256' }, false, ['sign']);
  const enc = new TextEncoder();
  const head = b64url(enc.encode(JSON.stringify({ alg: 'RS256', typ: 'JWT' })));
  const body = b64url(enc.encode(JSON.stringify({ iat: now - 60, exp: now + 540, iss: String(appId) })));
  const signature = await crypto.subtle.sign('RSASSA-PKCS1-v1_5', key, enc.encode(head + '.' + body));
  return head + '.' + body + '.' + b64url(signature);
}

async function github(method, path, token, body, scheme = 'token') {
  const response = await fetch('https://api.github.com' + path, {
    method,
    headers: {
      Accept: 'application/vnd.github+json',
      Authorization: scheme + ' ' + token,
      'User-Agent': 'desmou-submission-relay',
      'X-GitHub-Api-Version': '2022-11-28',
      ...(body ? { 'Content-Type': 'application/json' } : {}),
    },
    body: body ? JSON.stringify(body) : undefined,
  });
  if (!response.ok) throw new Error('GitHub ' + method + ' ' + path.split('?')[0] + ' -> ' + response.status);
  return response.status === 204 ? null : response.json();
}

// ---------------------------------------------------------------- pull request

export async function openPullRequest(env, sub, reference, date = new Date()) {
  const owner = env.REPO_OWNER, repo = env.REPO_NAME, base = env.BASE_BRANCH || 'main';
  const jwt = await appJwt(env.GITHUB_APP_ID, env.GITHUB_APP_PRIVATE_KEY);
  // Installation token limited to the one sandbox repository.
  const { token } = await github('POST', '/app/installations/' + env.GITHUB_INSTALLATION_ID + '/access_tokens', jwt,
    { repositories: [repo], permissions: { contents: 'write', pull_requests: 'write' } }, 'Bearer');
  const r = '/repos/' + owner + '/' + repo;
  const head = await github('GET', r + '/git/ref/heads/' + encodeURIComponent(base), token);
  const baseCommit = await github('GET', r + '/git/commits/' + head.object.sha, token);
  const dir = 'submissions/' + date.toISOString().slice(0, 7) + '/' + reference;
  const meta = { schema: SCHEMA, reference, course: sub.course, exam: sub.exam, problem: sub.problem, title: sub.title,
    client: sub.client, license: sub.license, files: sub.files.map((f) => ({ path: f.path, bytes: f.size })) };
  const tree = [{ path: dir + '/submission.json', mode: '100644', type: 'blob',
    sha: (await github('POST', r + '/git/blobs', token, { content: JSON.stringify(meta, null, 2) + '\n', encoding: 'utf-8' })).sha }];
  for (const f of sub.files) {
    const blob = await github('POST', r + '/git/blobs', token, { content: f.content, encoding: 'base64' });
    tree.push({ path: dir + '/' + f.path, mode: '100644', type: 'blob', sha: blob.sha });
  }
  const newTree = await github('POST', r + '/git/trees', token, { base_tree: baseCommit.tree.sha, tree });
  const commit = await github('POST', r + '/git/commits', token,
    { message: 'Submission ' + reference + ': ' + sub.title, tree: newTree.sha, parents: [head.object.sha] });
  const branch = 'submissions/' + reference;
  await github('POST', r + '/git/refs', token, { ref: 'refs/heads/' + branch, sha: commit.sha });
  const pr = await github('POST', r + '/pulls', token, {
    title: '[' + sub.course + '] ' + sub.title, head: branch, base,
    body: ['Submitted through DesMou without a GitHub account (relay, reference `' + reference + '`).', '',
      '| Field | Value |', '|---|---|', '| Course | ' + sub.course + ' |', '| Exam | ' + sub.exam + ' |',
      '| Problem | ' + sub.problem + ' |', '| Files | ' + sub.files.length + ' (' + sub.total + ' bytes) |',
      '| License | ' + sub.license + ' |', '', 'Needs review before any merge. No author identity is recorded by the relay.'].join('\n'),
  });
  // Moderation (R58): the configured reviewers are asked to review. Best effort: the PR
  // exists either way, so a refused request (e.g. a login without access) is not an error.
  const reviewers = list(env.REVIEWERS);
  if (reviewers.length) {
    try { await github('POST', r + '/pulls/' + pr.number + '/requested_reviewers', token, { reviewers }); } catch {}
  }
  return pr.number;
}

// ---------------------------------------------------------------- entry point

// Comma-separated Worker variable -> trimmed non-empty items.
export function list(value) {
  return String(value || '').split(',').map((x) => x.trim()).filter(Boolean);
}

// Accepted licences (R58): LICENSE_IDS, or the earlier single LICENSE_ID, or CC-BY-SA-4.0.
export function licenses(env) {
  const ids = list(env.LICENSE_IDS);
  return ids.length ? ids : list(env.LICENSE_ID).length ? list(env.LICENSE_ID) : ['CC-BY-SA-4.0'];
}

function json(status, data) {
  return new Response(JSON.stringify(data), { status, headers: { 'Content-Type': 'application/json; charset=utf-8', 'Cache-Control': 'no-store' } });
}

export async function handle(request, env) {
  const url = new URL(request.url);
  if (url.pathname !== '/submit') return json(404, { error: 'not found' });
  if (request.method !== 'POST') return json(405, { error: 'POST only' });
  if (!(request.headers.get('Content-Type') || '').startsWith('application/json')) return json(415, { error: 'application/json only' });
  const limits = { maxBytes: Number(env.MAX_BYTES || 1048576), maxFiles: Number(env.MAX_FILES || 10), licenses: licenses(env) };
  const declared = Number(request.headers.get('Content-Length') || 0);
  if (declared > limits.maxBytes * 1.4 + 4096) return json(413, { error: 'request too large' });
  if (env.RATE_LIMITER) {
    const { success } = await env.RATE_LIMITER.limit({ key: request.headers.get('CF-Connecting-IP') || 'unknown' });
    if (!success) return json(429, { error: 'too many submissions; try again later' });
  }
  let body;
  try {
    const text = await request.text();
    if (text.length > limits.maxBytes * 1.4 + 4096) return json(413, { error: 'request too large' });
    body = JSON.parse(text);
  } catch {
    return json(400, { error: 'invalid JSON' });
  }
  let sub;
  try {
    sub = validate(body, limits);
  } catch (e) {
    if (e instanceof Rejected) return json(e.status, { error: e.error });
    throw e;
  }
  const reference = crypto.randomUUID().replace(/-/g, '').slice(0, 12);
  try {
    await openPullRequest(env, sub, reference);
  } catch {
    // The reason stays out of the response and the logs (it may name the repository setup).
    return json(502, { error: 'upstream', reference });
  }
  // "received" means a PR exists for review, not that the solution is accepted.
  return json(201, { status: 'received', reference });
}
