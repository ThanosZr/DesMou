// Worker entry (D204): the front door applies the rate limits and refuses browser pages, then one
// Durable Object (SQLite storage, free plan) keeps the whole log, so that every request sees the
// same state. Logic and checks: src/chat.js.
import { SqlStore, gate, handle } from './chat.js';

export class ChatLog {
  constructor(ctx, env) {
    this.env = env;
    this.store = new SqlStore(ctx.storage.sql);
  }

  fetch(request) {
    return handle(request, this.env, this.store);
  }
}

export default {
  async fetch(request, env) {
    const refused = await gate(request, env);
    if (refused) return refused;
    return env.CHAT.get(env.CHAT.idFromName('desmou-chat')).fetch(request);
  },
};
