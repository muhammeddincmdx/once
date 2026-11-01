// Once's accounts: the same Google sign-in as Plot (ID token checked against Google's public keys), sessions, and the photo tables.
// Everything lives in the mdworks-stats D1 database under the once_ prefix, so the admin site can moderate it.
// Photos are stored in D1 as small base64 JPEGs (the browser shrinks them first): no R2, so nothing can bill.
// No secret is used anywhere: the Google client id is public and the token is verified with Google's public keys.

export const CLIENT_ID = '165533946517-ko8us98rmihhdncaqvk6mtvqbntg5b1v.apps.googleusercontent.com';
export const COOKIE = 'once_s';
export const SESSION_DAYS = 60;
export const LIMITS = { title: 100, place: 100, descr: 400, image: 900000, thumb: 60000, pending: 5, perDay: 15, total: 300 };
export const LICENSES = ['CC BY 4.0', 'CC BY-SA 4.0', 'CC0 1.0'];
const ORIGINS = ['https://once.mdworks.dev', 'http://localhost:8771'];
const enc = new TextEncoder();

export const json = (data, status = 200, headers = {}) =>
  new Response(JSON.stringify(data), { status, headers: { 'Content-Type': 'application/json', 'Cache-Control': 'no-store', ...headers } });

export const hex = (buf) => [...new Uint8Array(buf)].map((b) => b.toString(16).padStart(2, '0')).join('');
export const sha256 = async (s) => hex(await crypto.subtle.digest('SHA-256', enc.encode(s)));
export const randomHex = (n) => hex(crypto.getRandomValues(new Uint8Array(n)));

export function cookie(request, name) {
  const m = (request.headers.get('Cookie') || '').match(new RegExp('(?:^|;\\s*)' + name + '=([^;]+)'));
  return m ? m[1] : '';
}

// Writes need a same-site Origin header and a JSON body; together with SameSite=Lax this stops cross-site posts.
export function sameOrigin(request) {
  const o = request.headers.get('Origin');
  return !!o && ORIGINS.includes(o);
}

export async function readJson(request, maxBytes = 1500000) {
  if (!sameOrigin(request)) return { error: json({ error: 'bad origin' }, 403) };
  if (!(request.headers.get('Content-Type') || '').includes('application/json')) return { error: json({ error: 'json required' }, 415) };
  const text = await request.text();
  if (text.length > maxBytes) return { error: json({ error: 'too large' }, 413) };
  try { return { data: JSON.parse(text) }; } catch { return { error: json({ error: 'bad json' }, 400) }; }
}

let ready = false;
export async function ensureTables(db) {
  if (ready) return;
  await db.batch([
    db.prepare(`CREATE TABLE IF NOT EXISTS once_users (sub TEXT PRIMARY KEY, name TEXT NOT NULL DEFAULT '', created TEXT NOT NULL, banned INTEGER NOT NULL DEFAULT 0)`),
    db.prepare(`CREATE TABLE IF NOT EXISTS once_sessions (token_hash TEXT PRIMARY KEY, sub TEXT NOT NULL, expires INTEGER NOT NULL)`),
    db.prepare(`CREATE TABLE IF NOT EXISTS once_photos (id TEXT PRIMARY KEY, sub TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'pending', title TEXT NOT NULL,
      year TEXT NOT NULL, place TEXT NOT NULL, lat REAL NOT NULL, lon REAL NOT NULL, descr TEXT NOT NULL DEFAULT '', license TEXT NOT NULL,
      w INTEGER NOT NULL, h INTEGER NOT NULL, created TEXT NOT NULL, reviewed TEXT, reason TEXT NOT NULL DEFAULT '', data TEXT NOT NULL, thumb TEXT NOT NULL)`),
    db.prepare(`CREATE INDEX IF NOT EXISTS once_photos_status ON once_photos (status, created)`),
  ]);
  ready = true;
}

// ---- Google ID token -------------------------------------------------------------------------------------------

const b64u = (s) => Uint8Array.from(atob(s.replace(/-/g, '+').replace(/_/g, '/').padEnd(Math.ceil(s.length / 4) * 4, '=')), (c) => c.charCodeAt(0));
const b64uJson = (s) => JSON.parse(new TextDecoder().decode(b64u(s)));
let keys = null, keysAt = 0;

async function googleKeys(force = false) {
  if (!force && keys && Date.now() - keysAt < 3600e3) return keys;
  const res = await fetch('https://www.googleapis.com/oauth2/v3/certs', { cf: { cacheTtl: 3600, cacheEverything: true } });
  if (!res.ok) throw new Error('keys unavailable');
  keys = (await res.json()).keys; keysAt = Date.now();
  return keys;
}

export async function verifyGoogleToken(token, now = Date.now(), fetchKeys = googleKeys) {
  const parts = String(token || '').split('.');
  if (parts.length !== 3) throw new Error('malformed');
  const header = b64uJson(parts[0]), claims = b64uJson(parts[1]);
  if (header.alg !== 'RS256') throw new Error('alg');
  let list = await fetchKeys();
  let jwk = list.find((k) => k.kid === header.kid);
  if (!jwk) { list = await fetchKeys(true); jwk = list.find((k) => k.kid === header.kid); }
  if (!jwk) throw new Error('unknown key');
  const key = await crypto.subtle.importKey('jwk', { ...jwk, alg: 'RS256', ext: true }, { name: 'RSASSA-PKCS1-v1_5', hash: 'SHA-256' }, false, ['verify']);
  const ok = await crypto.subtle.verify('RSASSA-PKCS1-v1_5', key, b64u(parts[2]), enc.encode(parts[0] + '.' + parts[1]));
  if (!ok) throw new Error('signature');
  if (claims.aud !== CLIENT_ID) throw new Error('audience');
  if (!['https://accounts.google.com', 'accounts.google.com'].includes(claims.iss)) throw new Error('issuer');
  if (!claims.exp || claims.exp * 1000 < now) throw new Error('expired');
  if (!claims.sub) throw new Error('no subject');
  return { sub: String(claims.sub), name: String(claims.name || '').slice(0, 60) };
}

// ---- sessions --------------------------------------------------------------------------------------------------

export async function createSession(db, sub) {
  const token = randomHex(32);
  const expires = Math.floor(Date.now() / 1000) + SESSION_DAYS * 86400;
  await db.prepare('INSERT INTO once_sessions (token_hash, sub, expires) VALUES (?1, ?2, ?3)').bind(await sha256(token), sub, expires).run();
  await db.prepare('DELETE FROM once_sessions WHERE expires < ?1').bind(Math.floor(Date.now() / 1000)).run();
  return { token, maxAge: SESSION_DAYS * 86400 };
}

export const sessionCookie = (token, maxAge) => `${COOKIE}=${token}; Path=/; HttpOnly; Secure; SameSite=Lax; Max-Age=${maxAge}`;

export async function currentUser(request, db) {
  const token = cookie(request, COOKIE);
  if (!/^[0-9a-f]{64}$/.test(token)) return null;
  const row = await db.prepare(
    `SELECT u.sub, u.name, u.banned FROM once_sessions s JOIN once_users u ON u.sub = s.sub WHERE s.token_hash = ?1 AND s.expires > ?2`
  ).bind(await sha256(token), Math.floor(Date.now() / 1000)).first();
  return row && !row.banned ? { sub: row.sub, name: row.name } : null;
}

// Wraps a handler: tables exist, database is bound, a signed-in user (when needed) is passed in.
export function api(handler, { auth = true } = {}) {
  return async (context) => {
    const { request, env } = context;
    if (!env.DB) return json({ error: 'not configured' }, 503);
    await ensureTables(env.DB);
    const user = await currentUser(request, env.DB);
    if (auth && !user) return json({ error: 'sign in' }, 401);
    try { return await handler({ ...context, db: env.DB, user }); }
    catch (e) { return json({ error: 'server error' }, 500); }
  };
}


export const cleanText = (s, max) => String(s ?? '').replace(/[\u0000-\u001f\u007f]/g, ' ').replace(/\s+/g, ' ').trim().slice(0, max);
export const newId = () => randomHex(6);
