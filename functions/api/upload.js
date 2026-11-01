// POST /api/upload: one photo from a signed-in visitor. It waits in the admin's queue; nothing is public until approved.
// The browser has already shrunk it to a JPEG (which also drops camera and GPS data); here it is checked and stored.
import { api, readJson, json, cleanText, newId, LIMITS, LICENSES } from '../../lib/once.js';

const YEAR = /^(1[89]\d\d|20[0-2]\d)$|^(1[89]|20)\d0s$/;
const B64 = /^[A-Za-z0-9+/]+={0,2}$/;

export const onRequestPost = api(async ({ request, db, user }) => {
  const { data, error } = await readJson(request, 1600000);
  if (error) return error;

  const title = cleanText(data.title, LIMITS.title), place = cleanText(data.place, LIMITS.place), descr = cleanText(data.descr, LIMITS.descr);
  const year = String(data.year || '').trim();
  const lat = Number(data.lat), lon = Number(data.lon), w = Math.round(Number(data.w)), h = Math.round(Number(data.h));
  if (title.length < 3) return json({ error: 'Give the photo a title (at least 3 letters).' }, 400);
  if (place.length < 2) return json({ error: 'Say where it was taken.' }, 400);
  if (!YEAR.test(year)) return json({ error: 'Year must be like 1968 or 1960s (1800s to 2020s).' }, 400);
  if (!(lat >= -90 && lat <= 90 && lon >= -180 && lon <= 180) || (lat === 0 && lon === 0)) return json({ error: 'Pick the place on the list so Plot can find it on the map.' }, 400);
  if (!LICENSES.includes(data.license)) return json({ error: 'Choose a licence.' }, 400);
  if (data.rights !== true) return json({ error: 'Please confirm the photo is yours to share.' }, 400);
  if (!(w >= 300 && w <= 4000 && h >= 200 && h <= 4000)) return json({ error: 'The photo is too small or too large.' }, 400);

  const img = String(data.image || ''), thumb = String(data.thumb || '');
  if (!img.startsWith('/9j/') || !B64.test(img) || img.length > LIMITS.image) return json({ error: 'The photo must be a JPEG under about 650 KB.' }, 400);
  if (!thumb.startsWith('/9j/') || !B64.test(thumb) || thumb.length > LIMITS.thumb) return json({ error: 'The preview is missing.' }, 400);

  const c = await db.prepare(
    `SELECT COUNT(*) AS total, SUM(status = 'pending') AS pending, SUM(created > ?2) AS today FROM once_photos WHERE sub = ?1`)
    .bind(user.sub, new Date(Date.now() - 86400e3).toISOString()).first();
  if ((c.pending || 0) >= LIMITS.pending) return json({ error: `You already have ${LIMITS.pending} photos waiting for review. Please wait for those first.` }, 429);
  if ((c.today || 0) >= LIMITS.perDay) return json({ error: 'That is enough for today. Please come back tomorrow.' }, 429);
  if (c.total >= LIMITS.total) return json({ error: 'Photo limit reached.' }, 400);

  const id = newId();
  await db.prepare(`INSERT INTO once_photos (id, sub, title, year, place, lat, lon, descr, license, w, h, created, data, thumb)
                    VALUES (?1, ?2, ?3, ?4, ?5, ?6, ?7, ?8, ?9, ?10, ?11, ?12, ?13, ?14)`)
    .bind(id, user.sub, title, year, place, lat, lon, descr, data.license, w, h, new Date().toISOString(), img, thumb).run();
  return json({ id, status: 'pending' });
});
