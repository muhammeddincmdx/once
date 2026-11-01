// GET /api/photos?before=ISO : approved visitor photos, newest first (no image data; the page asks /api/photo for those)
import { api, json } from '../../lib/once.js';

export const onRequestGet = api(async ({ request, db }) => {
  const before = new URL(request.url).searchParams.get('before') || '9999';
  const { results } = await db.prepare(
    `SELECT p.id, p.title, p.year, p.place, p.lat, p.lon, p.descr, p.license, p.w, p.h, p.created, u.name AS author
     FROM once_photos p JOIN once_users u ON u.sub = p.sub
     WHERE p.status = 'approved' AND u.banned = 0 AND p.created < ?1 ORDER BY p.created DESC LIMIT 48`).bind(before).all();
  return json({ photos: results.map((p) => ({ ...p, author: p.author || 'A visitor' })) }, 200, { 'Cache-Control': 'public, max-age=120' });
}, { auth: false });
