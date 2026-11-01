// GET /api/me: who is signed in (401 when nobody)
import { api, json } from '../../lib/once.js';

export const onRequestGet = api(async ({ user }) => json({ name: user.name }));
