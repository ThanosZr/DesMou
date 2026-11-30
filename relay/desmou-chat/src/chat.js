// DesMou chat relay (USER D204, threat model D205 in docs/DESMOU_CHAT.md): an always-on copy of the
// chat's signed event log on the owner's Cloudflare account. It keeps an event only when its bytes
// are canonical JSON, its id is their SHA-256, it is a v2 event of a known kind with fields in
// bounds, and its Ed25519 signature is valid; it never changes or signs anything. DesMou copies push
// what the relay lacks and pull what they lack with the same summary / bucket / events exchange as
// between peers on one network (desmou/community/lan.py).
//
// Storage is behind a small interface (SqlStore for the Durable Object, MemoryStore for tests), so
// the same code runs in the Worker and under `node --test`, with no account and no network.

export const KINDS = {
  'category.create': ['name'], 'category.rename': ['cat', 'name'], 'category.move': ['before', 'cat'], 'category.delete': ['cat'],
  'channel.create': ['cat', 'name', 'topic'], 'channel.rename': ['ch', 'name'], 'channel.topic': ['ch', 'topic'],
  'channel.move': ['before', 'cat', 'ch'], 'channel.delete': ['ch'],
  'msg.post': ['ch', 'reply', 'text'], 'msg.edit': ['msg', 'text'], 'msg.delete': ['msg'], 'msg.react': ['emoji', 'msg', 'on'],
  'profile.set': ['color', 'name'],
};
// Upper bounds only (every DesMou copy checks the exact rules again before it stores an event).
const FIELDS = { name: 50, topic: 300, text: 4000, cat: 80, ch: 80, msg: 64, before: 80, reply: 64, emoji: 16 };
const NULLABLE = new Set(['before', 'reply', 'topic']);
export const MAX_EVENT = 16384;
export const BATCH = 64;
export const MAX_BODY = 1048576;
export const MAX_BUCKET_IDS = 8192;
const HEX64 = /^[0-9a-f]{64}$/;
const SIG = /^[0-9a-f]{128}$/;
const BUCKET = /^[0-9a-f]{2}$/;
const COLOR = /^#[0-9a-f]{6}$/;
const encoder = new TextEncoder();

export class Rejected extends Error {
  constructor(status, reason) {
    super(reason);
    this.status = status;
  }
}

const hex = (buffer) => [...new Uint8Array(buffer)].map((b) => b.toString(16).padStart(2, '0')).join('');
const bytes = (text) => Uint8Array.from(text.match(/../g), (h) => parseInt(h, 16));
export const sha256 = async (text) => hex(await crypto.subtle.digest('SHA-256', encoder.encode(text)));

// Python's json.dumps(sort_keys=True, separators=(',', ':'), ensure_ascii=False) for the value
// types of chat events (keys are ASCII, numbers are integers).
export function canonical(value) {
  if (value === null) return 'null';
  if (typeof value === 'boolean') return value ? 'true' : 'false';
  if (typeof value === 'number') {
    if (!Number.isSafeInteger(value)) throw new Rejected(400, 'number');
    return String(value);
  }
  if (typeof value === 'string') return JSON.stringify(value);
  if (Array.isArray(value)) return '[' + value.map(canonical).join(',') + ']';
  if (typeof value === 'object') {
    return '{' + Object.keys(value).sort().map((k) => JSON.stringify(k) + ':' + canonical(value[k])).join(',') + '}';
  }
  throw new Rejected(400, 'type');
}

function checkBody(kind, body) {
  const fields = KINDS[kind];
  if (!fields || typeof body !== 'object' || body === null || Array.isArray(body)) throw new Rejected(400, 'kind');
  const keys = Object.keys(body).sort();
  if (keys.join(',') !== fields.join(',')) throw new Rejected(400, 'fields');
  for (const key of keys) {
    const v = body[key];
    if (key === 'on') {
      if (typeof v !== 'boolean') throw new Rejected(400, 'on');
    } else if (key === 'color') {
      if (typeof v !== 'string' || !COLOR.test(v)) throw new Rejected(400, 'color');
    } else if (v === null) {
      if (!NULLABLE.has(key)) throw new Rejected(400, key);
    } else if (typeof v !== 'string' || v.length === 0 || [...v].length > FIELDS[key]) {
      throw new Rejected(400, key);
    }
  }
}

// The event's author if `text` is exactly the signed v2 event `id`; Rejected otherwise.
export async function checkEvent(id, text) {
  if (typeof id !== 'string' || !HEX64.test(id) || typeof text !== 'string' || encoder.encode(text).length > MAX_EVENT) {
    throw new Rejected(400, 'size');
  }
  let event;
  try {
    event = JSON.parse(text);
  } catch {
    throw new Rejected(400, 'json');
  }
  if (typeof event !== 'object' || event === null || Array.isArray(event)) throw new Rejected(400, 'object');
  if (Object.keys(event).sort().join(',') !== 'at,author,body,kind,lamport,sig,v' || event.v !== 2) throw new Rejected(400, 'shape');
  if (typeof event.author !== 'string' || !HEX64.test(event.author) || typeof event.sig !== 'string' || !SIG.test(event.sig)) {
    throw new Rejected(400, 'key');
  }
  if (!Number.isSafeInteger(event.lamport) || event.lamport < 1 || !Number.isSafeInteger(event.at) || event.at < 0) {
    throw new Rejected(400, 'clock');
  }
  checkBody(event.kind, event.body);
  if (canonical(event) !== text) throw new Rejected(400, 'canonical');
  if ((await sha256(text)) !== id) throw new Rejected(400, 'id');
  const { sig, ...unsigned } = event;
  const key = await crypto.subtle.importKey('raw', bytes(event.author), { name: 'Ed25519' }, false, ['verify']);
  if (!(await crypto.subtle.verify({ name: 'Ed25519' }, key, bytes(sig), encoder.encode(canonical(unsigned))))) {
    throw new Rejected(400, 'signature');
  }
  return event.author;
}

const json = (status, value) => new Response(value === undefined ? null : JSON.stringify(value), {
  status, headers: { 'Content-Type': 'application/json; charset=utf-8', 'Cache-Control': 'no-store' },
});

async function digest(store, bucket) {
  const ids = store.ids(bucket);
  store.setDigest(bucket, ids.length ? (await sha256(ids.join(''))).slice(0, 16) : null);
}

const blockedList = (env) => (env.BLOCKED_AUTHORS || '').split(',').map((a) => a.trim()).filter((a) => HEX64.test(a));

// The owner's block list (BLOCKED_AUTHORS): applied to the stored log once whenever it changes.
async function applyBlockList(store, env) {
  const list = blockedList(env);
  const key = list.slice().sort().join(',');
  if (store.meta('blocked') === key) return new Set(list);
  for (const bucket of store.purge(list)) await digest(store, bucket);
  store.setMeta('blocked', key);
  return new Set(list);
}

// One request against the log (the Worker's front door has already applied rate limits).
export async function handle(request, env, store) {
  const url = new URL(request.url);
  const path = url.pathname;
  try {
    const blocked = await applyBlockList(store, env);
    if (request.method === 'GET') {
      if (path === '/v1/summary' && !url.search) return json(200, { events: store.count(), buckets: store.digests() });
      if (path.startsWith('/v1/bucket/') && !url.search && BUCKET.test(path.slice(11))) {
        return json(200, { ids: store.ids(path.slice(11)).slice(0, MAX_BUCKET_IDS) });
      }
      if (path === '/v1/events') {
        const all = url.searchParams.getAll('ids');
        const ids = all.length === 1 ? all[0].split(',') : [];
        if ([...url.searchParams.keys()].some((k) => k !== 'ids') || ids.length < 1 || ids.length > BATCH || !ids.every((i) => HEX64.test(i))) {
          return json(400, { error: 'ids' });
        }
        return json(200, { events: Object.fromEntries(store.get(ids).map((r) => [r.id, r.raw])) });
      }
      return json(404, { error: 'not found' });
    }
    if (request.method === 'POST' && path === '/v1/events' && !url.search) {
      const length = Number(request.headers.get('Content-Length'));
      if (!(request.headers.get('Content-Type') || '').startsWith('application/json') || !Number.isSafeInteger(length) || length < 2 || length > MAX_BODY) {
        return json(400, { error: 'body' });
      }
      const text = new TextDecoder('utf-8', { fatal: true }).decode(await request.arrayBuffer());
      if (encoder.encode(text).length > MAX_BODY) return json(400, { error: 'body' });
      let body;
      try {
        body = JSON.parse(text);
      } catch {
        return json(400, { error: 'json' });
      }
      const events = body && typeof body === 'object' && !Array.isArray(body) && Object.keys(body).join() === 'events' ? body.events : null;
      if (!events || typeof events !== 'object' || Array.isArray(events) || Object.keys(events).length < 1 || Object.keys(events).length > BATCH) {
        return json(400, { error: 'events' });
      }
      const max = Number(env.MAX_EVENTS || 100000);
      const result = { accepted: 0, known: 0, rejected: 0, full: 0 };
      const touched = new Set();
      for (const [id, raw] of Object.entries(events)) {
        if (typeof id === 'string' && HEX64.test(id) && store.has(id)) {
          result.known += 1;
          continue;
        }
        let author;
        try {
          author = await checkEvent(id, raw);
        } catch (error) {
          if (!(error instanceof Rejected)) throw error;
          result.rejected += 1;
          continue;
        }
        if (blocked.has(author)) {
          result.rejected += 1;
          continue;
        }
        if (store.count() >= max) {
          result.full += 1;
          continue;
        }
        store.put(id, id.slice(0, 2), author, raw);
        touched.add(id.slice(0, 2));
        result.accepted += 1;
      }
      for (const bucket of touched) await digest(store, bucket);
      return json(200, result);
    }
    return json(request.method === 'GET' || request.method === 'POST' ? 404 : 405, { error: 'method' });
  } catch (error) {
    if (error instanceof Rejected) return json(error.status, { error: error.message });
    if (error instanceof TypeError) return json(400, { error: 'encoding' });
    throw error;
  }
}

// The Worker's front door: no browser pages (every cross-origin fetch carries Origin), and the
// per-address rate limits (D205) before anything reaches the Durable Object.
export async function gate(request, env) {
  if (request.headers.get('Origin') !== null) return json(403, { error: 'origin' });
  const address = request.headers.get('CF-Connecting-IP') || 'unknown';
  const limiter = request.method === 'POST' ? env.PUSH_LIMITER : env.READ_LIMITER;
  if (limiter && !(await limiter.limit({ key: address })).success) return json(429, { error: 'rate' });
  return null;
}

export class SqlStore {
  constructor(sql) {
    this.sql = sql;
    sql.exec('CREATE TABLE IF NOT EXISTS events (id TEXT PRIMARY KEY, bucket TEXT NOT NULL, author TEXT NOT NULL, raw TEXT NOT NULL)');
    sql.exec('CREATE INDEX IF NOT EXISTS events_bucket ON events (bucket, id)');
    sql.exec('CREATE INDEX IF NOT EXISTS events_author ON events (author)');
    sql.exec('CREATE TABLE IF NOT EXISTS buckets (bucket TEXT PRIMARY KEY, digest TEXT NOT NULL)');
    sql.exec('CREATE TABLE IF NOT EXISTS meta (k TEXT PRIMARY KEY, v TEXT NOT NULL)');
  }
  count() { return this.sql.exec('SELECT COUNT(*) AS n FROM events').one().n; }
  has(id) { return this.sql.exec('SELECT 1 AS x FROM events WHERE id = ?', id).toArray().length > 0; }
  put(id, bucket, author, raw) { this.sql.exec('INSERT OR IGNORE INTO events (id, bucket, author, raw) VALUES (?, ?, ?, ?)', id, bucket, author, raw); }
  ids(bucket) { return this.sql.exec('SELECT id FROM events WHERE bucket = ? ORDER BY id', bucket).toArray().map((r) => r.id); }
  get(ids) { return this.sql.exec(`SELECT id, raw FROM events WHERE id IN (${ids.map(() => '?').join(',')})`, ...ids).toArray(); }
  digests() { return Object.fromEntries(this.sql.exec('SELECT bucket, digest FROM buckets ORDER BY bucket').toArray().map((r) => [r.bucket, r.digest])); }
  setDigest(bucket, value) {
    if (value === null) this.sql.exec('DELETE FROM buckets WHERE bucket = ?', bucket);
    else this.sql.exec('INSERT INTO buckets (bucket, digest) VALUES (?, ?) ON CONFLICT (bucket) DO UPDATE SET digest = excluded.digest', bucket, value);
  }
  meta(k) { const rows = this.sql.exec('SELECT v FROM meta WHERE k = ?', k).toArray(); return rows.length ? rows[0].v : null; }
  setMeta(k, v) { this.sql.exec('INSERT INTO meta (k, v) VALUES (?, ?) ON CONFLICT (k) DO UPDATE SET v = excluded.v', k, v); }
  purge(authors) {
    if (!authors.length) return [];
    const marks = authors.map(() => '?').join(',');
    const buckets = this.sql.exec(`SELECT DISTINCT bucket FROM events WHERE author IN (${marks})`, ...authors).toArray().map((r) => r.bucket);
    this.sql.exec(`DELETE FROM events WHERE author IN (${marks})`, ...authors);
    return buckets;
  }
}

export class MemoryStore {
  constructor() { this.events = new Map(); this.buckets = new Map(); this.kv = new Map(); }
  count() { return this.events.size; }
  has(id) { return this.events.has(id); }
  put(id, bucket, author, raw) { if (!this.events.has(id)) this.events.set(id, { id, bucket, author, raw }); }
  ids(bucket) { return [...this.events.values()].filter((e) => e.bucket === bucket).map((e) => e.id).sort(); }
  get(ids) { return ids.filter((i) => this.events.has(i)).map((i) => ({ id: i, raw: this.events.get(i).raw })); }
  digests() { return Object.fromEntries([...this.buckets.entries()].sort()); }
  setDigest(bucket, value) { if (value === null) this.buckets.delete(bucket); else this.buckets.set(bucket, value); }
  meta(k) { return this.kv.has(k) ? this.kv.get(k) : null; }
  setMeta(k, v) { this.kv.set(k, v); }
  purge(authors) {
    const set = new Set(authors), buckets = new Set();
    for (const [id, e] of this.events) if (set.has(e.author)) { buckets.add(e.bucket); this.events.delete(id); }
    return [...buckets];
  }
}
