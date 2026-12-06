// Local tests of the chat relay (D204/D205): no Cloudflare account, no network, no npm install.
// fixtures.json holds events signed by DesMou's Python code, so these tests also check that the
// Worker's canonical JSON and signature check agree with DesMou's byte for byte.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import worker, { ChatLog } from '../src/index.js';
import { MemoryStore, canonical, checkEvent, gate, handle, sha256, Rejected, BATCH } from '../src/chat.js';

const fixtures = JSON.parse(readFileSync(new URL('./fixtures.json', import.meta.url), 'utf8'));
const entries = Object.entries(fixtures.valid);
const BASE = 'https://desmou-chat.example.workers.dev';
const get = (store, path, env = {}) => handle(new Request(BASE + path), env, store);
const post = (store, events, env = {}, extra = {}) => {
  const body = JSON.stringify({ events });
  return handle(new Request(BASE + '/v1/events', {
    method: 'POST', body, headers: { 'Content-Type': 'application/json', 'Content-Length': String(Buffer.byteLength(body)), ...extra },
  }), env, store);
};

test('canonical JSON is Python json.dumps(sort_keys, compact, ensure_ascii=False)', async () => {
  for (const [id, raw] of entries) {
    assert.equal(canonical(JSON.parse(raw)), raw);
    assert.equal(await sha256(raw), id);
  }
  assert.equal(canonical({ b: 'x\n"\\\t\u0001é🎉', a: null, c: [true, 3] }), '{"a":null,"b":"x\\n\\"\\\\\\t\\u0001é🎉","c":[true,3]}');
  assert.throws(() => canonical({ a: 1.5 }), Rejected);
});

test('every event signed by DesMou is accepted', async () => {
  for (const [id, raw] of entries) assert.equal(await checkEvent(id, raw), fixtures.author);
});

test('D340: a thread message is an ordinary msg.post; the Worker needs no thread rule', async () => {
  const { threads } = fixtures;
  const [[id, raw]] = Object.entries(threads.valid);
  assert.equal(JSON.parse(raw).body.ch, 'exam:3008:2025:winter-degree');
  assert.equal(await checkEvent(id, raw), fixtures.author);
  // The Worker checks a channel id only as a string of 1-80 characters (every copy applies its own grammar): 80 pass, 81 do not.
  const [[atId, atRaw]] = Object.entries(threads.at_the_bound);
  assert.equal(JSON.parse(atRaw).body.ch.length, 80);
  assert.equal(await checkEvent(atId, atRaw), fixtures.author);
  const [[longId, longRaw]] = Object.entries(threads.too_long);
  assert.equal(JSON.parse(longRaw).body.ch.length, 81);
  await assert.rejects(checkEvent(longId, longRaw), (e) => e instanceof Rejected && /ch/.test(e.message));
  // Through the front door: a thread message is stored and served like any other event, the 81-character one is counted as rejected.
  const store = new MemoryStore();
  const r = await post(store, { ...threads.valid, ...threads.too_long });
  assert.equal(r.status, 200);
  assert.deepEqual(await r.json(), { accepted: 1, known: 0, rejected: 1, full: 0 });
  const ids = await (await get(store, '/v1/bucket/' + id.slice(0, 2))).json();
  assert.deepEqual(ids, { ids: [id] });
  assert.deepEqual(await (await get(store, '/v1/events?ids=' + id)).json(), { events: { [id]: raw } });
});

test('forged, changed and malformed events are refused', async () => {
  const [id, raw] = entries[1];
  const event = JSON.parse(raw);
  const cases = [
    ['changed text', { ...event, body: { ...event.body, text: 'forged' } }],
    ['other author', { ...event, author: 'b'.repeat(64) }],
    ['v1', { ...event, v: 1 }],
    ['unknown kind', { ...event, kind: 'msg.pin' }],
    ['extra field', { ...event, extra: 1 }],
    ['long text', { ...event, body: { ...event.body, text: 'x'.repeat(4001) } }],
    ['bad clock', { ...event, lamport: 0 }],
  ];
  for (const [label, changed] of cases) {
    const text = canonical(changed);
    await assert.rejects(checkEvent(await sha256(text), text), Rejected, label);
  }
  await assert.rejects(checkEvent('0'.repeat(64), raw), Rejected, 'id is not the SHA-256');
  await assert.rejects(checkEvent(id, raw.replace('{', '{ ')), Rejected, 'not canonical');
  await assert.rejects(checkEvent(id, raw + ' '), Rejected, 'not canonical');
  const dup = raw.replace('{"at"', '{"at":1,"at"');
  await assert.rejects(checkEvent(await sha256(dup), dup), Rejected, 'duplicate key');
  await assert.rejects(checkEvent(id, 'x'.repeat(16385)), Rejected, 'too large');
});

test('push, then summary, bucket and events like a peer', async () => {
  const store = new MemoryStore();
  let r = await post(store, fixtures.valid);
  assert.deepEqual(await r.json(), { accepted: entries.length, known: 0, rejected: 0, full: 0 });
  r = await post(store, fixtures.valid);
  assert.deepEqual(await r.json(), { accepted: 0, known: entries.length, rejected: 0, full: 0 });
  const summary = await (await get(store, '/v1/summary')).json();
  assert.equal(summary.events, entries.length);
  for (const [bucket, digest] of Object.entries(summary.buckets)) {
    const { ids } = await (await get(store, '/v1/bucket/' + bucket)).json();
    assert.ok(ids.length && ids.every((i) => i.startsWith(bucket)));
    assert.equal(digest, (await sha256(ids.join(''))).slice(0, 16));
  }
  const ids = entries.map(([id]) => id);
  const { events } = await (await get(store, '/v1/events?ids=' + ids.join(','))).json();
  assert.deepEqual(events, fixtures.valid);
});

test('refusals: routes, bodies, sizes, block list, cap', async () => {
  const store = new MemoryStore();
  assert.equal((await get(store, '/')).status, 404);
  assert.equal((await get(store, '/v1/summary?x=1')).status, 404);
  assert.equal((await get(store, '/v1/bucket/zz')).status, 404);
  assert.equal((await get(store, '/v1/events?ids=' + Array(BATCH + 1).fill('a'.repeat(64)).join(','))).status, 400);
  assert.equal((await get(store, '/v1/events?ids=../x')).status, 400);
  assert.equal((await handle(new Request(BASE + '/v1/events', { method: 'DELETE' }), {}, store)).status, 405);
  const wrongType = await handle(new Request(BASE + '/v1/events', { method: 'POST', body: '{"events":{}}', headers: { 'Content-Type': 'text/plain', 'Content-Length': '13' } }), {}, store);
  assert.equal(wrongType.status, 400);
  assert.equal((await post(store, {})).status, 400);
  const tooMany = Object.fromEntries(Array.from({ length: BATCH + 1 }, (_, i) => [i.toString(16).padStart(64, '0'), 'x']));
  assert.equal((await post(store, tooMany)).status, 400);
  // The owner's block list: refused on push, and purged from what was stored.
  const blocked = { BLOCKED_AUTHORS: fixtures.author };
  assert.deepEqual(await (await post(store, fixtures.valid, blocked)).json(), { accepted: 0, known: 0, rejected: entries.length, full: 0 });
  await post(store, fixtures.valid);
  assert.equal(store.count(), entries.length);
  assert.equal((await (await get(store, '/v1/summary', blocked)).json()).events, 0);
  assert.deepEqual((await (await get(store, '/v1/summary', blocked)).json()).buckets, {});
  // The cap.
  const small = new MemoryStore();
  assert.deepEqual(await (await post(small, fixtures.valid, { MAX_EVENTS: '2' })).json(), { accepted: 2, known: 0, rejected: 0, full: entries.length - 2 });
});

test('front door: no browser pages, rate limits per address', async () => {
  assert.equal((await gate(new Request(BASE + '/v1/summary', { headers: { Origin: 'https://example.org' } }), {})).status, 403);
  assert.equal(await gate(new Request(BASE + '/v1/summary'), {}), null);
  const seen = [];
  const limiter = (ok) => ({ limit: async ({ key }) => { seen.push(key); return { success: ok }; } });
  const request = new Request(BASE + '/v1/events', { method: 'POST', headers: { 'CF-Connecting-IP': '203.0.113.7' } });
  assert.equal((await gate(request, { PUSH_LIMITER: limiter(false) })).status, 429);
  assert.equal(await gate(new Request(BASE + '/v1/summary', { headers: { 'CF-Connecting-IP': '203.0.113.8' } }), { READ_LIMITER: limiter(true) }), null);
  assert.deepEqual(seen, ['203.0.113.7', '203.0.113.8']);
});

test('the Worker forwards to one Durable Object; the object keeps the log in SQL', async () => {
  const sql = fakeSql();
  const object = new ChatLog({ storage: { sql } }, {});
  const env = { CHAT: { idFromName: (n) => n, get: () => object } };
  const body = JSON.stringify({ events: fixtures.valid });
  let r = await worker.fetch(new Request(BASE + '/v1/events', { method: 'POST', body, headers: { 'Content-Type': 'application/json', 'Content-Length': String(Buffer.byteLength(body)) } }), env);
  assert.equal((await r.json()).accepted, entries.length);
  r = await worker.fetch(new Request(BASE + '/v1/summary'), env);
  assert.equal((await r.json()).events, entries.length);
  assert.equal((await worker.fetch(new Request(BASE + '/v1/summary', { headers: { Origin: 'x' } }), env)).status, 403);
});

// A tiny stand-in for the Durable Object SQL API (exec(query, ...bindings) -> cursor), enough
// for SqlStore's statements: built on MemoryStore's data so the test checks the wiring.
function fakeSql() {
  const events = new Map(), buckets = new Map(), meta = new Map();
  const cursor = (rows) => ({ toArray: () => rows, one: () => rows[0] });
  return {
    exec(q, ...b) {
      if (q.startsWith('CREATE')) return cursor([]);
      if (q.startsWith('SELECT COUNT(*)')) return cursor([{ n: events.size }]);
      if (q.startsWith('SELECT 1 AS x')) return cursor(events.has(b[0]) ? [{ x: 1 }] : []);
      if (q.startsWith('INSERT OR IGNORE INTO events')) { if (!events.has(b[0])) events.set(b[0], { id: b[0], bucket: b[1], author: b[2], raw: b[3] }); return cursor([]); }
      if (q.startsWith('SELECT id FROM events WHERE bucket')) return cursor([...events.values()].filter((e) => e.bucket === b[0]).map((e) => ({ id: e.id })).sort((x, y) => (x.id < y.id ? -1 : 1)));
      if (q.startsWith('SELECT id, raw FROM events')) return cursor(b.filter((i) => events.has(i)).map((i) => ({ id: i, raw: events.get(i).raw })));
      if (q.startsWith('SELECT bucket, digest')) return cursor([...buckets.entries()].sort().map(([bucket, digest]) => ({ bucket, digest })));
      if (q.startsWith('DELETE FROM buckets')) { buckets.delete(b[0]); return cursor([]); }
      if (q.startsWith('INSERT INTO buckets')) { buckets.set(b[0], b[1]); return cursor([]); }
      if (q.startsWith('SELECT v FROM meta')) return cursor(meta.has(b[0]) ? [{ v: meta.get(b[0]) }] : []);
      if (q.startsWith('INSERT INTO meta')) { meta.set(b[0], b[1]); return cursor([]); }
      if (q.startsWith('SELECT DISTINCT bucket')) return cursor([...new Set([...events.values()].filter((e) => b.includes(e.author)).map((e) => e.bucket))].map((bucket) => ({ bucket })));
      if (q.startsWith('DELETE FROM events')) { for (const [id, e] of events) if (b.includes(e.author)) events.delete(id); return cursor([]); }
      throw new Error('unexpected SQL: ' + q);
    },
  };
}
