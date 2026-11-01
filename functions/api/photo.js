// GET /api/photo?id=...&t=1 : the image bytes of an APPROVED photo (t=1 is the small preview). Cached for an hour, so a removed photo is gone soon.
import { api } from '../../lib/once.js';

const fromB64 = (s) => { const bin = atob(s); const out = new Uint8Array(bin.length); for (let i = 0; i < bin.length; i++) out[i] = bin.charCodeAt(i); return out; };

export const onRequestGet = api(async ({ request, db }) => {
  const url = new URL(request.url);
  const id = url.searchParams.get('id') || '', small = url.searchParams.get('t') === '1';
  if (!/^[0-9a-f]{12}$/.test(id)) return new Response('not found', { status: 404 });
  const cache = typeof caches !== 'undefined' ? caches.default : null;
  const key = new Request(url.origin + '/api/photo?id=' + id + (small ? '&t=1' : ''));
  const hit = cache ? await cache.match(key) : null;
  if (hit) return hit;
  const row = await db.prepare(`SELECT p.${small ? 'thumb' : 'data'} AS img FROM once_photos p JOIN once_users u ON u.sub = p.sub WHERE p.id = ?1 AND p.status = 'approved' AND u.banned = 0`).bind(id).first();
  if (!row) return new Response('not found', { status: 404 });
  const res = new Response(fromB64(row.img), { headers: { 'Content-Type': 'image/jpeg', 'Cache-Control': 'public, max-age=3600', 'X-Content-Type-Options': 'nosniff' } });
  if (cache) { try { await cache.put(key, res.clone()); } catch {} }
  return res;
}, { auth: false });
