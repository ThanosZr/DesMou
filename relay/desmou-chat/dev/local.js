// Local stand-in for tests only (tests/test_chat_relay.py): the Worker's own code (gate and
// handle) with an in-memory store, served on 127.0.0.1 by Node's http module. Not Cloudflare:
// no Durable Object, no rate-limiting binding. Prints the port, then serves until killed.
import http from 'node:http';
import { MemoryStore, gate, handle } from '../src/chat.js';

const store = new MemoryStore();
const env = { MAX_EVENTS: process.env.MAX_EVENTS || '100000', BLOCKED_AUTHORS: process.env.BLOCKED_AUTHORS || '' };
const server = http.createServer(async (req, res) => {
  const chunks = [];
  for await (const chunk of req) chunks.push(chunk);
  const body = Buffer.concat(chunks);
  const headers = new Headers();
  for (const [k, v] of Object.entries(req.headers)) if (typeof v === 'string') headers.set(k, v);
  const request = new Request('http://127.0.0.1' + req.url, { method: req.method, headers, body: ['GET', 'HEAD'].includes(req.method) ? undefined : body });
  const response = (await gate(request, env)) || (await handle(request, env, store));
  res.writeHead(response.status, Object.fromEntries(response.headers));
  res.end(Buffer.from(await response.arrayBuffer()));
});
server.listen(0, '127.0.0.1', () => console.log(String(server.address().port)));
