// POST /api/logout
import { api, sameOrigin, json, cookie, sha256, COOKIE } from '../../lib/once.js';

export const onRequestPost = api(async ({ request, db }) => {
  if (!sameOrigin(request)) return json({ error: 'bad origin' }, 403);
  const token = cookie(request, COOKIE);
  if (token) await db.prepare('DELETE FROM once_sessions WHERE token_hash = ?1').bind(await sha256(token)).run();
  return json({ ok: true }, 200, { 'Set-Cookie': `${COOKIE}=; Path=/; HttpOnly; Secure; SameSite=Lax; Max-Age=0` });
}, { auth: false });
