// POST /api/login {credential}: a Google ID token from "Sign in with Google". Checked against Google's public keys.
import { api, readJson, verifyGoogleToken, createSession, sessionCookie, json } from '../../lib/once.js';

export const onRequestPost = api(async ({ request, db }) => {
  const { data, error } = await readJson(request, 8000);
  if (error) return error;
  let who;
  try { who = await verifyGoogleToken(data.credential); } catch { return json({ error: 'invalid sign-in' }, 401); }
  await db.prepare(`INSERT INTO once_users (sub, name, created) VALUES (?1, ?2, ?3) ON CONFLICT(sub) DO UPDATE SET name = ?2`)
    .bind(who.sub, who.name, new Date().toISOString()).run();
  const u = await db.prepare('SELECT banned FROM once_users WHERE sub = ?1').bind(who.sub).first();
  if (u.banned) return json({ error: 'blocked' }, 403);
  const s = await createSession(db, who.sub);
  return json({ name: who.name }, 200, { 'Set-Cookie': sessionCookie(s.token, s.maxAge) });
}, { auth: false });
