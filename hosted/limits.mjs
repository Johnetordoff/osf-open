// Shared request limits for the hosted Finder sites. DB is a D1 binding.
export class LimitError extends Error {
  constructor(reason, until) {
    super('throttled');
    this.reason = reason;
    this.retryAfterSeconds = Math.max(1, Math.ceil((until - Date.now()) / 1000));
  }
}

export const limitDetails = error => error instanceof LimitError
  ? {reason: error.reason, retryAfterSeconds: error.retryAfterSeconds} : {};

const pause = ms => new Promise(done => setTimeout(done, ms));
const HOUR = 3600000;

async function checkHold(DB, names) {
  for (const name of names) {
    const hold = await DB.prepare('SELECT until_ms FROM provider_hold WHERE source=?').bind(name).first();
    if (hold?.until_ms > Date.now()) throw new LimitError('provider_hold', hold.until_ms);
  }
}

// Take one request slot. Requests that arrive close together wait their turn.
// scope 'site' counts every source together; 'source' counts each one separately.
export async function takeSlot(DB, {source, holds = [source], spacing, perSource, perSite = Infinity, scope = 'source', maxWait = 8000}) {
  const deadline = Date.now() + maxWait;
  await checkHold(DB, holds);
  for (;;) {
    const now = Date.now(), since = now - HOUR, all = scope === 'site' ? 1 : 0;
    const claim = await DB.prepare(`INSERT INTO direct_rate(source,ts) SELECT ?,?
      WHERE (SELECT COUNT(*) FROM direct_rate WHERE source=? AND ts>?)<?
        AND (SELECT COUNT(*) FROM direct_rate WHERE ts>?)<?
        AND NOT EXISTS(SELECT 1 FROM direct_rate WHERE (?=1 OR source=?) AND ts>?)`)
      .bind(source, now, source, since, perSource, since, Number.isFinite(perSite) ? perSite : 1e9, all, source, now - spacing).run();
    if (claim.meta?.changes ?? claim.changes) break;
    // A slot frees when enough of the oldest requests are an hour old.
    const nth = (where, values, limit) => DB.prepare(`SELECT ts FROM direct_rate WHERE ${where} ts>? ORDER BY ts DESC LIMIT 1 OFFSET ?`).bind(...values, since, limit - 1).first();
    const full = [await nth('source=? AND', [source], perSource), Number.isFinite(perSite) ? await nth('', [], perSite) : null].filter(Boolean);
    if (full.length) throw new LimitError('hourly_limit', Math.max(...full.map(row => row.ts)) + HOUR);
    const wait = 100 + Math.random() * 300;
    if (Date.now() + wait > deadline) throw new LimitError('busy', Date.now() + 10000);
    await pause(wait);
  }
  // A source may have asked for a pause while this request waited.
  await checkHold(DB, holds);
  await DB.prepare('DELETE FROM direct_rate WHERE ts<=?').bind(Date.now() - HOUR).run();
}

const FRESH = 6 * HOUR, KEEP = 7 * 24 * HOUR, MAX_BODY = 1500000;

// Reuse a public page that does not depend on what anyone searched for.
// Never pass a key or page that contains a query.
export async function sharedPage(DB, key, load) {
  const saved = await DB.prepare('SELECT body,fetched_ms FROM source_page WHERE key=? AND fetched_ms>?').bind(key, Date.now() - KEEP).first();
  const reuse = () => ({value: JSON.parse(saved.body), retrievedAt: new Date(saved.fetched_ms).toISOString()});
  if (saved && saved.fetched_ms > Date.now() - FRESH) return reuse();
  let value;
  try { value = await load(); } catch (error) {
    // During a limit, a dated older copy is more useful than nothing.
    if (saved && error instanceof LimitError) return reuse();
    throw error;
  }
  const now = Date.now(), body = JSON.stringify(value);
  if (value !== null && new TextEncoder().encode(body).length <= MAX_BODY) {
    await DB.prepare('INSERT INTO source_page VALUES(?,?,?) ON CONFLICT(key) DO UPDATE SET body=excluded.body,fetched_ms=excluded.fetched_ms').bind(key, body, now).run();
    await DB.prepare('DELETE FROM source_page WHERE fetched_ms<=?').bind(now - KEEP).run();
  }
  return {value, retrievedAt: new Date(now).toISOString()};
}
