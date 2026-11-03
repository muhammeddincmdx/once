// GET /api/mine : my uploads and where they stand. DELETE /api/mine?id= removes one of mine. POST /api/mine {action:'delete-account'} removes everything of mine.
import { api, json, readJson, sameOrigin, cleanText } from '../../lib/once.js';

export const onRequestGet = api(async ({ db, user }) => {
  const { results } = await db.prepare('SELECT id, title, year, place, status, reason, created FROM once_photos WHERE sub = ?1 ORDER BY created DESC').bind(user.sub).all();
  return json({ name: user.name, photos: results });
});

export const onRequestDelete = api(async ({ request, db, user }) => {
  if (!sameOrigin(request)) return json({ error: 'bad origin' }, 403);
  const id = new URL(request.url).searchParams.get('id') || '';
  await db.prepare('DELETE FROM once_photos WHERE id = ?1 AND sub = ?2').bind(id, user.sub).run();
  return json({ ok: true });
});

export const onRequestPost = api(async ({ request, db, user }) => {
  const { data, error } = await readJson(request, 2000);
  if (error) return error;
  if (cleanText(data.action, 30) !== 'delete-account') return json({ error: 'unknown action' }, 400);
  await db.batch([
    db.prepare('DELETE FROM once_photos WHERE sub = ?1').bind(user.sub),
    db.prepare('DELETE FROM once_sessions WHERE sub = ?1').bind(user.sub),
    // a blocked sender's row stays, otherwise signing in again would create a fresh unblocked one
    db.prepare('DELETE FROM once_users WHERE sub = ?1 AND banned = 0').bind(user.sub),
  ]);
  return json({ ok: true }, 200, { 'Set-Cookie': 'once_s=; Path=/; HttpOnly; Secure; SameSite=Lax; Max-Age=0' });
});
