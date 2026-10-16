/* Once: old photographs of the world's cities on a globe. Tap, search or start from where you are. */
(() => {
  'use strict';

  const PAGE = 24;           // photos shown before "show more"
  const NEAR_PIN_KM = 3;     // a tap this close to a photo opens the photos around it
  const NEAR_CITY_KM = 200;  // otherwise the nearest city's gallery, if it is this close

  const STR = {
    en: {
      search: 'Search a city or a landmark', near: 'Near me', layer: 'Photo layer', more: 'Show more', onMap: 'Show on map',
      h1: 'What did this place look like a hundred years ago?',
      lede: 'Tap anywhere on the globe. The dots are old photographs, from the 1850s to the 1960s. Search a city or a landmark, or start from where you are.',
      count: (n, c, p) => `${n} photographs · ${c} cities · ${p} pinned to the street`,
      all: 'All', photos: (n) => `${n} photo${n === 1 ? '' : 's'}`, city: 'City', place: 'Place', here: 'Here',
      cityNote: 'These photos are from the city; most do not say exactly which street.',
      nearest: (name, km) => `No old photos right here yet. The nearest are in ${name}, ${km} away.`,
      go: 'Open', locating: 'Finding where you are…', noLocation: 'Your location is not available. Search a city instead.',
      by: 'Photo', on: 'Wikimedia Commons', unknownYear: 'year unknown', around: (y) => `around ${y}`, kmAway: (km) => `${km} from your pin`,
      homeH: 'Old photographs of cities, street by street', homeLede: 'Pick a city, then a quarter, and walk it the way it looked a hundred years ago. Every photo is freely licensed.',
      noteTR: 'Every freely licensed old photo we could find: Ottoman-era studios, travellers, archives across Europe. Small towns may have only a few.',
      everyTown: 'Every town and village', countryN: (t, n) => `${t} towns and villages · ${n} photos`, townSearch: 'Find a town or village',
      countryNote: "Photos of the country's listed buildings, street by street, from the 1890s to the 1960s.",
      spots: 'Most photographed places', d3: '3D', d3hint: 'Right-drag to turn and tilt, or use the compass. Click a photo to stand in front of it.',
      d3hintTouch: 'Two fingers to turn and tilt, or the compass. Tap a photo to stand in front of it.',
      deep: 'Cities to walk', fewer: 'Fewer photos so far', areas: 'Quarters', compare: 'Compare with today', compareOff: 'Back to the old photo', pinnedN: (n) => `${n} photos on the map`,
      walks: 'Walk a city', keysHint: '← → to walk · space for auto', walk: 'Walk the city', walkHere: 'Walk from here', auto: 'Auto walk', pause: 'Pause', nextStop: 'Next stop', prevStop: 'Back', walkOn: 'Walk on',
      stopN: (n, all) => `stop ${n} of ${all}`, walkDone: 'You have seen every spot of this city.', noWalk: 'Too few photos with a known spot here to walk.',
      today: 'Today', todayHere: 'Today here', satView: 'Satellite', mapView: 'Map', back: 'Back to the photo', then: 'Then', now: 'Now', lookingToday: 'Looking for recent photos of this place…', noToday: 'No recent photos of this spot on Wikimedia Commons yet.',
    },
    tr: {
      search: 'Şehir ya da yer ara', near: 'Yakınımda', layer: 'Fotoğraf katmanı', more: 'Daha fazla', onMap: 'Haritada göster',
      h1: 'Burası yüz yıl önce nasıl görünüyordu?',
      lede: "Dünyada herhangi bir yere dokun. Noktalar 1850'lerden 1960'lara eski fotoğraflar. Bir şehir ya da yer ara, ya da bulunduğun yerden başla.",
      count: (n, c, p) => `${n} fotoğraf · ${c} şehir · ${p} tanesi sokağına iğnelenmiş`,
      all: 'Tümü', photos: (n) => `${n} fotoğraf`, city: 'Şehir', place: 'Yer', here: 'Burası',
      cityNote: 'Bu fotoğraflar şehre ait; çoğunda hangi sokak olduğu yazmıyor.',
      nearest: (name, km) => `Burada henüz eski fotoğraf yok. En yakını ${name}, ${km} uzakta.`,
      go: 'Aç', locating: 'Konumun bulunuyor…', noLocation: 'Konumuna ulaşılamadı. Onun yerine bir şehir ara.',
      by: 'Fotoğraf', on: 'Wikimedia Commons', unknownYear: 'yılı bilinmiyor', around: (y) => `${y} civarı`, kmAway: (km) => `iğnenden ${km} uzakta`,
      homeH: 'Şehirlerin eski fotoğrafları, sokak sokak', homeLede: 'Bir şehir, sonra bir semt seç ve oranın yüz yıl önceki halini sokak sokak gez. Bütün fotoğraflar serbest lisanslı.',
      noteTR: 'Bulabildiğimiz bütün serbest lisanslı eski fotoğraflar: Osmanlı dönemi stüdyoları, gezginler, Avrupa arşivleri. Küçük yerlerde yalnızca birkaç kare olabilir.',
      everyTown: 'Her kasaba, her köy', countryN: (t, n) => `${t} kasaba ve köy · ${n} fotoğraf`, townSearch: 'Kasaba ya da köy ara',
      countryNote: "Ülkenin tescilli yapılarının fotoğrafları, sokak sokak, 1890'lardan 1960'lara.",
      spots: 'Öne çıkan yerler', d3: '3B', d3hint: 'Sağ tuşla sürükleyerek döndür ve eğ, ya da pusulayı kullan. Bir fotoğrafa tıkla, önünde dur.',
      d3hintTouch: 'İki parmakla döndür ve eğ, ya da pusulayı kullan. Bir fotoğrafa dokun, önünde dur.',
      deep: 'Gezilecek şehirler', fewer: 'Henüz az fotoğraflı', areas: 'Semtler', compare: 'Bugünle karşılaştır', compareOff: 'Eski fotoğrafa dön', pinnedN: (n) => `${n} fotoğraf haritada`,
      walks: 'Bir şehri gez', keysHint: '← → ile yürü · boşluk: otomatik', walk: 'Şehri gez', walkHere: 'Buradan gez', auto: 'Otomatik gez', pause: 'Durdur', nextStop: 'Sonraki durak', prevStop: 'Geri', walkOn: 'Buradan yürü',
      stopN: (n, all) => `${all} noktadan ${n}.`, walkDone: 'Bu şehrin bütün noktalarını gezdin.', noWalk: 'Burada gezilecek kadar yeri belli fotoğraf yok.',
      today: 'Bugün', todayHere: 'Burası bugün', satView: 'Uydu', mapView: 'Harita', back: 'Fotoğrafa dön', then: 'O zaman', now: 'Şimdi', lookingToday: 'Buranın yeni fotoğrafları aranıyor…', noToday: "Wikimedia Commons'ta bu noktanın yeni fotoğrafı henüz yok.",
    },
  };

  const $ = (id) => document.getElementById(id);
  const store = {
    get(k) { try { return JSON.parse(localStorage.getItem(k)); } catch { return null; } },
    set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* private mode */ } },
  };
  let lang = store.get('once-lang') || ((navigator.language || '').toLowerCase().startsWith('tr') ? 'tr' : 'en');
  const t = (k, ...a) => { const v = STR[lang][k] ?? STR.en[k]; return typeof v === 'function' ? v(...a) : v; };
  const fmtN = (n) => n.toLocaleString(lang === 'tr' ? 'tr-TR' : 'en-US');
  const fmtKm = (d) => (d < 1 ? `${Math.round(d * 1000)} m` : `${fmtN(Math.round(d))} km`);
  const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const fold = (s) => String(s).toLocaleLowerCase('tr').normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/ı/g, 'i');
  function km(aLat, aLon, bLat, bLon) {
    const r = Math.PI / 180, dp = (bLat - aLat) * r, dl = (bLon - aLon) * r;
    const h = Math.sin(dp / 2) ** 2 + Math.cos(aLat * r) * Math.cos(bLat * r) * Math.sin(dl / 2) ** 2;
    return 6371 * 2 * Math.asin(Math.min(1, Math.sqrt(h)));
  }

  /* ---------- data ---------- */
  let cities = [];
  let pins = { cities: [], pins: [] };
  let places = null;
  const cityFiles = new Map();
  const cityData = (slug) => {
    if (!cityFiles.has(slug)) cityFiles.set(slug, fetch(`/data/city/${slug}.json`).then((r) => r.json()));
    return cityFiles.get(slug);
  };
  const loadPlaces = () => places || fetch('/data/places.json').then((r) => r.json()).then((d) => { places = d; return d; }).catch(() => (places = []));
  const bySlug = (s) => cities.find((c) => c.slug === s);

  /* ---------- map ---------- */
  const mobile = matchMedia('(max-width: 760px)').matches;
  // street-level base map from OpenFreeMap (OpenStreetMap data, free, no key); our layers go on top
  const map = new maplibregl.Map({
    container: 'map',
    style: '/paper.json',   // OpenFreeMap's Liberty recoloured as an old paper map (scripts/paper_style.py)
    center: [20, 38],
    zoom: mobile ? 1.6 : 2.6,
    minZoom: 1.5,
    maxZoom: 19.5,
    maxPitch: 78,
    attributionControl: false,
  });
  const EMPTY = { type: 'FeatureCollection', features: [] };
  map.on('style.load', () => {
    map.addSource('cities', { type: 'geojson', data: EMPTY });
    map.addSource('pins', { type: 'geojson', data: EMPTY, cluster: true, clusterRadius: 28, clusterMaxZoom: 15 });
    map.addSource('focus', { type: 'geojson', data: EMPTY });
    map.addLayer({ id: 'city-dots', type: 'circle', source: 'cities', maxzoom: 9,
      paint: { 'circle-color': '#8a3b1c', 'circle-opacity': 0.85, 'circle-stroke-color': '#efe6d3', 'circle-stroke-width': 1.5,
        'circle-radius': ['interpolate', ['linear'], ['get', 'n'], 25, 5, 600, 13] } });
    map.addSource('walk', { type: 'geojson', data: EMPTY });
    map.addLayer({ id: 'walk', type: 'line', source: 'walk', layout: { 'line-cap': 'round', 'line-join': 'round' },
      paint: { 'line-color': '#8a3b1c', 'line-width': 3.5, 'line-opacity': 0.85, 'line-dasharray': [1.2, 1.6] } });
    map.addLayer({ id: 'clusters', type: 'circle', source: 'pins', filter: ['has', 'point_count'], minzoom: 7,
      paint: { 'circle-color': '#efe6d3', 'circle-opacity': 0.95, 'circle-stroke-color': '#8a3b1c', 'circle-stroke-width': 2.5,
        'circle-radius': ['step', ['get', 'point_count'], 8, 5, 11, 20, 15] } });
    map.addLayer({ id: 'pin', type: 'circle', source: 'pins', filter: ['!', ['has', 'point_count']], minzoom: 7,
      paint: { 'circle-color': '#8a3b1c', 'circle-radius': 6, 'circle-stroke-color': '#efe6d3', 'circle-stroke-width': 2 } });
    map.addLayer({ id: 'focus', type: 'circle', source: 'focus',
      paint: { 'circle-color': 'rgba(0,0,0,0)', 'circle-radius': 14, 'circle-stroke-color': '#2b1b0e', 'circle-stroke-width': 3 } });
    styleReady = true;
    if (pending) { pending(); pending = null; }
  });
  let styleReady = false, pending = null;
  map.touchZoomRotate.disableRotation();
  map.dragRotate.disable();

  const LAYERS = ['city-dots', 'clusters', 'pin'];
  function setLayer(on) { LAYERS.forEach((l) => map.getLayer(l) && map.setLayoutProperty(l, 'visibility', on ? 'visible' : 'none')); }
  function focusAt(lat, lon) {
    const src = map.getSource('focus');
    if (src) src.setData(lat == null ? { type: 'FeatureCollection', features: [] } : { type: 'Feature', geometry: { type: 'Point', coordinates: [lon, lat] } });
  }

  async function loadData() {
    [cities, pins] = await Promise.all([
      fetch('/data/cities.json').then((r) => r.json()).catch(() => []),
      fetch('/data/pins.json').then((r) => r.json()).catch(() => ({ cities: [], pins: [] })),
    ]);
    const n = cities.reduce((s, c) => s + c.n, 0);
    renderHome();
    $('count').textContent = t('count', fmtN(n), fmtN(cities.length), fmtN(pins.pins.length));
    const put = () => {
      map.getSource('cities').setData({ type: 'FeatureCollection', features: cities.map((c) => ({ type: 'Feature', properties: { slug: c.slug, n: c.n }, geometry: { type: 'Point', coordinates: [c.lon, c.lat] } })) });
      map.getSource('pins').setData({ type: 'FeatureCollection', features: pins.pins.map(([lat, lon, ci, pi]) => ({ type: 'Feature', properties: { c: pins.cities[ci], i: pi }, geometry: { type: 'Point', coordinates: [lon, lat] } })) });
    };
    if (styleReady) put(); else pending = put;
    route();
  }

  /* ---------- panel ---------- */
  let view = null;   // { items: [{slug, i, p}], dec: 'all', shown }
  function openPanel({ kicker, title, sub, items, note, center }) {
    view = { items, dec: 'all', shown: PAGE, center, today: null };
    $('intro').hidden = true;
    $('p-kicker').textContent = kicker || '';
    $('p-title').textContent = title;
    $('p-sub').textContent = sub || t('photos', items.length);
    $('p-note').hidden = !note;
    $('p-note').textContent = note || '';
    const counts = {};
    items.forEach((x) => { counts[x.p.dec] = (counts[x.p.dec] || 0) + 1; });
    const decs = Object.keys(counts).sort();
    $('decades').innerHTML = `<button data-dec="all" class="on">${esc(t('all'))} <small>${items.length}</small></button>` +
      decs.map((d) => `<button data-dec="${d}">${d} <small>${counts[d]}</small></button>`).join('') +
      (center ? `<button data-dec="today">${esc(t('today'))}</button>` : '');
    $('decades').hidden = decs.length < 2 && !center;
    $('p-walk').hidden = !items.some((x) => 'lat' in x.p);
    $('areas').hidden = true;
    $('panel').hidden = false;
    $('grid').scrollTop = 0;
    renderGrid();
  }
  const filtered = () => (view.dec === 'today' ? view.today || [] : view.dec === 'all' ? view.items : view.items.filter((x) => x.p.dec === view.dec));
  function renderGrid() {
    const list = filtered();
    if (view.dec === 'today' && !list.length) {
      $('grid').innerHTML = `<p class="today-msg">${esc(view.today ? t('noToday') : t('lookingToday'))}</p>`;
      $('more').hidden = true;
      return;
    }
    $('grid').innerHTML = list.slice(0, view.shown).map((x, k) => {
      const yr = x.p.y ? x.p.y : x.p.dec;
      return `<button data-k="${k}"><img loading="lazy" src="${esc(thumb(x.p.th, 330))}" alt="${esc(x.p.name)}" /><span><b>${esc(yr)}</b>${esc(caption(x))}</span></button>`;
    }).join('');
    $('more').hidden = list.length <= view.shown;
  }
  // Commons serves any width from the same path; ask for a small one in the grid
  const thumb = (url, w) => url.replace(/\/(\d+)px-([^/]+)$/, `/${w}px-$2`);   // w must be a width Commons serves (330, 500, 960…)
  function closePanel() { $('panel').hidden = true; focusAt(null); view = null; history.replaceState(null, '', location.pathname); }

  // where a city's old photos are: the middle of its pinned photos (the old town), else the city's own point
  function oldCenter(data, c) {
    const pinned = data.filter((p) => 'lat' in p);
    if (pinned.length < 5) return { lat: c.lat, lon: c.lon, r: 1500 };
    const mid = (a) => a.sort((x, y) => x - y)[Math.floor(a.length / 2)];
    return { lat: mid(pinned.map((p) => p.lat)), lon: mid(pinned.map((p) => p.lon)), r: 1200 };
  }
  // the quarters of a city: hand-picked where we know the city, otherwise its most photographed places
  const AREAS = {
    istanbul: [['Sultanahmet', 41.0055, 28.9768, 0.8], ['Eminönü', 41.0170, 28.9705, 0.6], ['Süleymaniye', 41.0160, 28.9640, 0.5],
      ['Galata', 41.0256, 28.9741, 0.6], ['Pera', 41.0335, 28.9775, 0.7], ['Tophane', 41.0270, 28.9820, 0.5], ['Dolmabahçe', 41.0392, 29.0000, 0.7],
      ['Üsküdar', 41.0230, 29.0150, 1.2], ['Boğaz', 41.0850, 29.0550, 4.5]],
  };
  function areasOf(slug, data) {
    if (AREAS[slug]) return AREAS[slug].map(([name, lat, lon, r]) => ({ name, lat, lon, r }));
    const by = new Map();
    data.forEach((p) => { if (p.place && 'lat' in p) by.set(p.place, (by.get(p.place) || []).concat([p])); });
    return [...by.entries()].filter(([, l]) => l.length >= 4).sort((a, b) => b[1].length - a[1].length).slice(0, 8)
      .map(([name, l]) => ({ name, lat: l[0].lat, lon: l[0].lon, r: 0.35 }));
  }
  async function openCity(slug, note) {
    const c = bySlug(slug);
    if (!c) return;
    const data = await cityData(slug);
    openPanel({ kicker: t('city'), title: c.name, items: data.map((p, i) => ({ slug, i, p })), note: note || t('cityNote'), center: oldCenter(data, c) });
    const areas = areasOf(slug, data).map((a) => ({ ...a, n: data.filter((p) => 'lat' in p && km(a.lat, a.lon, p.lat, p.lon) <= a.r).length })).filter((a) => a.n >= 2);
    $('areas').innerHTML = areas.length ? `<small>${esc(t(AREAS[slug] ? 'areas' : 'spots'))}</small>` + areas.map((a, k) => `<button data-area="${k}">${esc(a.name)} <small>${a.n}</small></button>`).join('') : '';
    $('areas').hidden = !areas.length;
    $('areas').onclick = async (e) => {
      const b = e.target.closest('[data-area]');
      if (!b) return;
      const a = areas[+b.dataset.area];
      await fly(a.lat, a.lon, a.r > 2 ? 12.5 : 15);
      const items = data.map((p, i) => ({ slug, i, p })).filter((x) => 'lat' in x.p && km(a.lat, a.lon, x.p.lat, x.p.lon) <= a.r);
      openPanel({ kicker: c.name, title: a.name, items, center: { lat: a.lat, lon: a.lon, r: Math.round(a.r * 1000) } });
      $('areas').hidden = true;
    };
    history.replaceState(null, '', `#c=${slug}`);
    mdHit('city');
  }

  // all photos within radius of a point, nearest first
  async function photosNear(lat, lon, radiusKm) {
    const hits = pins.pins.map(([a, b, ci, pi]) => ({ d: km(lat, lon, a, b), slug: pins.cities[ci], i: pi }))
      .filter((x) => x.d <= radiusKm).sort((a, b) => a.d - b.d);
    const out = [];
    for (const h of hits) {
      const data = await cityData(h.slug);
      out.push({ slug: h.slug, i: h.i, p: data[h.i], d: h.d });
    }
    return out;
  }

  async function openAround(lat, lon, title) {
    const nearest = pins.pins.reduce((best, [a, b]) => Math.min(best, km(lat, lon, a, b)), Infinity);
    if (nearest <= NEAR_PIN_KM) {
      // everything within a short walk of the nearest photo
      const items = await photosNear(lat, lon, Math.max(0.35, nearest + 0.35));
      const named = items.find((x) => x.p.place);
      openPanel({ kicker: t('place'), title: title || (named ? named.p.place : t('here')), items, sub: t('photos', items.length), center: { lat, lon, r: 500 } });
      focusAt(lat, lon);
      history.replaceState(null, '', `#at=${lat.toFixed(5)},${lon.toFixed(5)}`);
      mdHit('place');
      return;
    }
    let best = null;
    for (const c of cities) {
      const d = km(lat, lon, c.lat, c.lon);
      if (!best || d < best.d) best = { c, d };
    }
    if (!best) return;
    if (best.d <= NEAR_CITY_KM) {
      await openCity(best.c.slug, best.d > 15 ? t('kmAway', fmtKm(best.d)) + '. ' + t('cityNote') : null);
      return;
    }
    toast(t('nearest', best.c.name, fmtKm(best.d)), 5000, () => fly(best.c.lat, best.c.lon, 10).then(() => openCity(best.c.slug)));
  }

  function fly(lat, lon, zoom) {
    return new Promise((res) => {
      map.flyTo({ center: [lon, lat], zoom, duration: 1600, padding: mobile ? { bottom: innerHeight * 0.55 } : { right: 460 } });
      map.once('moveend', res);
      setTimeout(res, 2200);   // a hidden tab never finishes the animation; carry on anyway
    });
  }

  /* ---------- clicks on the map ---------- */
  map.on('click', async (e) => {
    if (in3d) {   // in 3D a tap on a sign opens it; the nearest (largest) sign wins where they overlap
      const { clientX: x, clientY: y } = e.originalEvent;
      let hit = null, best = 0;
      signs.forEach((s) => {
        if (s.el.style.display === 'none') return;
        const r = s.el.querySelector('.card').getBoundingClientRect();
        if (x >= r.left && x <= r.right && y >= r.top && y <= r.bottom && r.width > best) { hit = s; best = r.width; }
      });
      if (hit) { openSign(hit); return; }
    }
    if (walk) {   // while walking, a tap on the map goes to the nearest spot
      const k = nearestStop(walk.stops, { lat: e.lngLat.lat, lon: e.lngLat.lng });
      if (km(e.lngLat.lat, e.lngLat.lng, walk.stops[k].lat, walk.stops[k].lon) < 0.6) { setAuto(false); goStop(k); }
      return;
    }
    const box = [[e.point.x - 10, e.point.y - 10], [e.point.x + 10, e.point.y + 10]];
    const hits = map.queryRenderedFeatures(box, { layers: LAYERS.filter((l) => map.getLayer(l)) });
    const cluster = hits.find((f) => f.layer.id === 'clusters');
    const pin = hits.find((f) => f.layer.id === 'pin');
    const dot = hits.find((f) => f.layer.id === 'city-dots');
    if (pin || cluster) {
      const [lon, lat] = (pin || cluster).geometry.coordinates;
      await openAround(lat, lon);
      return;
    }
    if (dot) {
      const c = bySlug(dot.properties.slug);
      if (map.getZoom() < 6) await fly(c.lat, c.lon, 12);
      await openCity(c.slug);
      return;
    }
    await openAround(e.lngLat.lat, ((e.lngLat.lng + 540) % 360) - 180);
  });
  map.on('mouseenter', 'pin', () => { map.getCanvas().style.cursor = 'zoom-in'; });
  map.on('mouseleave', 'pin', () => { map.getCanvas().style.cursor = ''; });

  /* ---------- search ---------- */
  let sel = -1, results = [];
  async function search(q) {
    const f = fold(q.trim());
    if (f.length < 2) { $('hits').hidden = true; results = []; return; }
    await loadPlaces();
    const cityHits = cities.filter((c) => fold(c.name).includes(f)).map((c) => ({ kind: 'city', name: c.name, sub: t('photos', c.n), c, score: fold(c.name).startsWith(f) ? 0 : 1 }));
    const placeHits = (places || []).filter((p) => fold(p.n).includes(f)).map((p) => ({ kind: 'place', name: p.n, sub: (bySlug(p.c) || {}).name || '', p, score: fold(p.n).startsWith(f) ? 2 : 3 }));
    results = [...cityHits, ...placeHits].sort((a, b) => a.score - b.score).slice(0, 8);
    sel = -1;
    $('hits').innerHTML = results.map((r, k) => `<li role="option" data-k="${k}"><span>${esc(r.name)}</span><small>${esc(r.sub)}</small></li>`).join('');
    $('hits').hidden = !results.length;
  }
  async function choose(r) {
    $('hits').hidden = true;
    $('q').blur();
    if (!r) return;
    if (r.kind === 'city') { await fly(r.c.lat, r.c.lon, 12); await openCity(r.c.slug); return; }
    await fly(r.p.lat, r.p.lon, 15);
    const data = await cityData(r.p.c);
    const items = data.map((p, i) => ({ slug: r.p.c, i, p })).filter((x) => x.p.place === r.p.n);
    openPanel({ kicker: t('place'), title: r.p.n, items, sub: `${(bySlug(r.p.c) || {}).name || ''} · ${t('photos', items.length)}` });
    focusAt(r.p.lat, r.p.lon);
    mdHit('search');
  }
  $('q').addEventListener('input', (e) => search(e.target.value));
  $('q').addEventListener('keydown', (e) => {
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
      e.preventDefault();
      sel = Math.max(0, Math.min(results.length - 1, sel + (e.key === 'ArrowDown' ? 1 : -1)));
      [...$('hits').children].forEach((li, k) => li.setAttribute('aria-selected', k === sel));
    } else if (e.key === 'Enter') { choose(results[Math.max(sel, 0)]); } else if (e.key === 'Escape') { $('hits').hidden = true; }
  });
  $('hits').addEventListener('click', (e) => { const li = e.target.closest('li'); if (li) choose(results[+li.dataset.k]); });
  document.addEventListener('click', (e) => { if (!e.target.closest('.search')) $('hits').hidden = true; });

  /* ---------- near me ---------- */
  $('locate').addEventListener('click', () => {
    if (!navigator.geolocation) { toast(t('noLocation')); return; }
    toast(t('locating'), 8000);
    navigator.geolocation.getCurrentPosition(async (pos) => {
      const { latitude: lat, longitude: lon } = pos.coords;
      $('toast').hidden = true;
      await fly(lat, lon, 13);
      await openAround(lat, lon);
      mdHit('near');
    }, () => toast(t('noLocation')), { enableHighAccuracy: false, timeout: 10000, maximumAge: 600000 });
  });

  /* ---------- one photo ---------- */
  let vk = 0;
  function openViewer(k) {
    const list = filtered();
    vk = (k + list.length) % list.length;
    const x = list[vk], p = x.p, c = bySlug(x.slug);
    $('v-img').src = p.th;
    $('v-img').alt = p.name;
    $('v-title').textContent = pretty(p.name);
    const when = p.dec === 'today' ? `${t('today')} · ${p.y}` : p.y ? String(p.y) : t('around', p.dec);
    $('v-meta').textContent = [when, p.place, c && c.name].filter(Boolean).join(' · ');
    $('v-desc').textContent = p.desc && p.desc !== p.name ? p.desc : '';
    $('v-credit').innerHTML = credit(p);
    $('v-map').hidden = !('lat' in p);
    $('v-today').hidden = !('lat' in p) || p.dec === 'today';
    $('v-walk').hidden = !('lat' in p) || p.dec === 'today';
    $('compare').hidden = true;
    $('viewer').querySelector('figure').hidden = false;
    $('viewer').hidden = false;
    mdHit('photo');
  }
  const credit = (p) => `${esc(t('by'))}: ${esc(p.by)} · ${esc(p.lic)} · <a href="${esc(p.src)}" target="_blank" rel="noopener">${esc(t('on'))}</a>`;

  /* ---------- today: recent, freely licensed photos of the same spot from Wikimedia Commons ---------- */
  const FREE = /^(public domain|pd\b|cc0|cc[- ]by(-sa)?([- ][\d.]+)?)/i;
  const plain = (s) => String(s || '').replace(/<[^>]+>/g, '').replace(/\s+/g, ' ').trim();
  const todayCache = new Map();
  async function todayNear(lat, lon, r) {
    const key = `${lat.toFixed(4)},${lon.toFixed(4)},${r}`;
    if (todayCache.has(key)) return todayCache.get(key);
    const qs = new URLSearchParams({ action: 'query', format: 'json', origin: '*', generator: 'geosearch', ggscoord: `${lat}|${lon}`,
      ggsradius: String(r), ggslimit: '50', ggsnamespace: '6', prop: 'imageinfo|coordinates', iiprop: 'url|extmetadata|mime|size',
      iiurlwidth: '960', iiextmetadatafilter: 'DateTimeOriginal|LicenseShortName|Artist|ObjectName|ImageDescription' });
    let out = [];
    try {
      const d = await fetch('https://commons.wikimedia.org/w/api.php?' + qs).then((res) => res.json());
      for (const pg of Object.values((d.query && d.query.pages) || {})) {
        const ii = (pg.imageinfo || [])[0];
        if (!ii || ii.mime !== 'image/jpeg' || (ii.width || 0) < 800 || !ii.thumburl) continue;
        const m = ii.extmetadata || {};
        const lic = plain(m.LicenseShortName && m.LicenseShortName.value);
        const y = +((plain(m.DateTimeOriginal && m.DateTimeOriginal.value).match(/\b(20[1-3]\d)\b/) || [])[1] || 0);
        // places only: no maps or logos, and no events or people (concerts, ceremonies, portraits…)
        const text = pg.title + ' ' + plain(m.ImageDescription && m.ImageDescription.value).slice(0, 300);
        if (!FREE.test(lic) || !y || /\b(map|plan|logo|diagram|coat of arms|flag|interior|selfie|document|concert|festival|ceremon\w*|award\w*|portrait\w*|wedding|protest|match|team|conference|meeting|visit|delegation|people|crowd|tören\w*|ödül\w*|düğün\w*|konser\w*)\b/i.test(text)) continue;
        const co = (pg.coordinates || [])[0];
        out.push({ th: ii.thumburl.split('?')[0], y, dec: 'today', lic, src: ii.descriptionurl,
          name: plain(m.ObjectName && m.ObjectName.value) || pg.title.replace(/^File:/, '').replace(/\.\w+$/, ''),
          by: plain(m.Artist && m.Artist.value).slice(0, 80) || 'Unknown', desc: plain(m.ImageDescription && m.ImageDescription.value).slice(0, 200),
          lat: co ? co.lat : lat, lon: co ? co.lon : lon, d: co ? km(lat, lon, co.lat, co.lon) : r / 1000 });
      }
    } catch (e) { /* offline or Commons busy: show none */ }
    out.sort((a, b) => a.d - b.d || b.y - a.y);
    out = out.slice(0, 30);
    todayCache.set(key, out);
    return out;
  }

  // then and now side by side
  let cmp = null;
  async function openCompare() {
    const p = filtered()[vk].p;
    $('v-today').disabled = true;
    let now = await todayNear(p.lat, p.lon, 300);
    if (!now.length) now = await todayNear(p.lat, p.lon, 800);
    $('v-today').disabled = false;
    if (!now.length) { toast(t('noToday')); return; }
    cmp = { p, now, k: 0 };
    $('c-old').src = p.th;
    $('c-old-cap').innerHTML = `<b>${esc(p.y || t('around', p.dec))} · ${esc(p.place || p.name)}</b>${credit(p)}`;
    $('c-strip').innerHTML = now.length > 1 ? now.map((x, i) => `<button data-i="${i}"${i ? '' : ' class="on"'}><img loading="lazy" src="${esc(thumb(x.th, 330))}" alt="" /></button>`).join('') : '';
    showNow(0);
    $('viewer').querySelector('figure').hidden = true;
    $('compare').hidden = false;
    mdHit('compare');
  }
  function showNow(i) {
    const x = cmp.now[i];
    cmp.k = i;
    $('c-new').src = x.th;
    $('c-new-cap').innerHTML = `<b>${esc(x.y)} · ${esc(x.name)}</b>${credit(x)}`;
    [...$('c-strip').children].forEach((b, j) => b.classList.toggle('on', j === i));
  }
  $('v-today').addEventListener('click', openCompare);
  $('c-strip').addEventListener('click', (e) => { const b = e.target.closest('button[data-i]'); if (b) showNow(+b.dataset.i); });
  $('c-back').addEventListener('click', () => { $('compare').hidden = true; $('viewer').querySelector('figure').hidden = false; });
  $('grid').addEventListener('click', (e) => { const b = e.target.closest('button[data-k]'); if (b) openViewer(+b.dataset.k); });
  $('v-prev').addEventListener('click', () => openViewer(vk - 1));
  $('v-next').addEventListener('click', () => openViewer(vk + 1));
  $('v-close').addEventListener('click', () => { $('viewer').hidden = true; });
  $('v-map').addEventListener('click', () => {
    const p = filtered()[vk].p;
    $('viewer').hidden = true;
    fly(p.lat, p.lon, 16);
    focusAt(p.lat, p.lon);
  });
  document.addEventListener('keydown', (e) => {
    if (walk && $('viewer').hidden) {
      if (e.target.closest && e.target.closest('input')) return;
      if (e.key === 'Escape') endWalk();
      if (e.key === 'ArrowRight') { setAuto(false); forward(); }
      if (e.key === 'ArrowLeft' && walk.back.length) { setAuto(false); goStop(walk.back.pop(), 0, true); }
      if (e.key === ' ') { e.preventDefault(); setAuto(!walk.auto); }
      return;
    }
    if ($('viewer').hidden) { if (e.key === 'Escape' && !$('panel').hidden) closePanel(); return; }
    if (e.key === 'Escape') $('viewer').hidden = true;
    if (e.key === 'ArrowLeft') openViewer(vk - 1);
    if (e.key === 'ArrowRight') openViewer(vk + 1);
  });

  $('decades').addEventListener('click', (e) => {
    const b = e.target.closest('button[data-dec]'); if (!b || !view) return;
    view.dec = b.dataset.dec; view.shown = PAGE;
    [...$('decades').children].forEach((x) => x.classList.toggle('on', x === b));
    $('grid').scrollTop = 0;
    renderGrid();
    if (view.dec === 'today' && !view.today && view.center) {
      const v = view;
      todayNear(v.center.lat, v.center.lon, v.center.r).then((list) => {
        v.today = list.map((p) => ({ p, today: true }));
        if (view === v && view.dec === 'today') renderGrid();
      });
      mdHit('today');
    }
  });
  $('more').addEventListener('click', () => { view.shown += PAGE; renderGrid(); });
  $('p-close').addEventListener('click', closePanel);
  $('layer').addEventListener('change', (e) => setLayer(e.target.checked));

  /* ---------- walk: the city stop by stop, the map following ---------- */
  // A stop is a spot with one or more photos (within 40 m). "Next" goes to the nearest spot not seen yet; the arrows
  // offer the nearest spot in each direction, like the arrows of a street view. Auto walk shows a stop's photos from
  // old to new, then moves on.
  let walk = null;
  const AUTO_MS = 7000;
  const yearOf = (p) => p.y || +String(p.dec).slice(0, 4) || 0;
  function bearing(a, b) {
    const r = Math.PI / 180;
    const y = Math.sin((b.lon - a.lon) * r) * Math.cos(b.lat * r);
    const x = Math.cos(a.lat * r) * Math.sin(b.lat * r) - Math.sin(a.lat * r) * Math.cos(b.lat * r) * Math.cos((b.lon - a.lon) * r);
    return (Math.atan2(y, x) / r + 360) % 360;
  }
  // archive titles carry catalogue codes: "PZ 6192 Constantinople, Turkey, 1890s", "Galata (52557114105)", "… LCCN2003677059"
  const pretty = (n) => String(n || '')
    .replace(/^(?:[A-Z]{1,4}[\s.-]?\d[\w.-]*\s+)+/, '')
    .replace(/\s*\(\d{6,}\)|\s*LCCN\s?\d+|\s*LOC\s+\w+\.\d+/g, '')
    .replace(/,?\s*(1[89]\d0s|ca\.?\s*1[89]\d\d|1[89]\d\d)\s*$/, '')
    .replace(/,\s*(Turkey|Türkiye|Ottoman Empire)\s*$/i, '')
    .replace(/\s{2,}/g, ' ').trim() || String(n || '');
  // survey titles like "Aanzicht" (view) or "Exterieur" say nothing: show the street, else the town
  const GENERIC = /^(aanzicht|exterieur|overzicht|zicht|gezicht|voorgevel|achtergevel|zijgevel|straatbeeld|panorama|view|vue|ansicht)\b/i;
  const caption = (x) => x.p.place || (GENERIC.test(pretty(x.p.name)) ? ((bySlug(x.slug) || {}).name || pretty(x.p.name)) : pretty(x.p.name));
  function stopsOf(slug, data) {
    const stops = [];
    data.forEach((p, i) => {
      if (!('lat' in p)) return;
      let s = stops.find((st) => km(st.lat, st.lon, p.lat, p.lon) < 0.04);
      if (!s) stops.push(s = { lat: p.lat, lon: p.lon, items: [] });
      s.items.push({ slug, i, p });
    });
    stops.forEach((s) => {
      s.items.sort((a, b) => yearOf(a.p) - yearOf(b.p));
      const named = s.items.find((x) => x.p.place);
      s.name = named ? named.p.place : pretty(s.items[0].p.name);
    });
    return stops;
  }
  const nearestStop = (stops, pt) => stops.reduce((b, s, k) => (km(pt.lat, pt.lon, s.lat, s.lon) < km(pt.lat, pt.lon, stops[b].lat, stops[b].lon) ? k : b), 0);

  async function startWalk(slug, from, pick) {
    const c = bySlug(slug);
    if (!c) return;
    const data = await cityData(slug);
    const stops = stopsOf(slug, data);
    if (stops.length < 3) { toast(t('noWalk')); return; }
    const at = nearestStop(stops, from || oldCenter(data, c));
    walk = { slug, city: c.name, stops, at: -1, k: 0, seen: new Set(), trail: [], back: [], auto: false, timer: 0 };
    $('panel').hidden = true;
    $('viewer').hidden = true;
    $('intro').hidden = true;
    $('walk').hidden = false;
    document.body.classList.add('walking');
    const j = pick == null ? 0 : stops[at].items.findIndex((x) => x.i === pick);
    goStop(at, Math.max(0, j));
    mdHit('walk');
  }
  function endWalk() {
    if (!walk) return;
    const w = walk;
    clearTimeout(w.timer);
    walk = null;
    $('walk').hidden = true;
    document.body.classList.remove('walking');
    const src = map.getSource('walk');
    if (src) src.setData(EMPTY);
    openCity(w.slug);
  }
  function goStop(k, j = 0, back = false) {
    const w = walk;
    if (!w || k == null) return;
    if (w.at >= 0 && k !== w.at && !back) w.back.push(w.at);
    w.at = k;
    w.k = j;
    w.seen.add(k);
    if (w.trail[w.trail.length - 1] !== k) w.trail.push(k);
    const s = w.stops[k];
    showWalkPhoto();
    renderNear();
    const src = map.getSource('walk');
    if (src) src.setData(w.trail.length > 1 ? { type: 'Feature', geometry: { type: 'LineString', coordinates: w.trail.map((n) => [w.stops[n].lon, w.stops[n].lat]) } } : EMPTY);
    focusAt(s.lat, s.lon);
    map.flyTo({ center: [s.lon, s.lat], zoom: 16, duration: 1500, essential: true,
      padding: mobile ? { top: innerHeight * 0.62, bottom: 8, left: 8, right: 8 } : { left: Math.min(innerWidth * 0.6, innerWidth - 340), top: 40, bottom: 40, right: 40 } });
    history.replaceState(null, '', `#w=${w.slug}@${s.lat.toFixed(5)},${s.lon.toFixed(5)}`);
  }
  let shown = 0, loadSeq = 0;
  function showPhotoIn(p, when) {
    const imgs = $('walk').querySelectorAll('.w-photo img'), next = imgs[1 - shown], cur = imgs[shown], seq = ++loadSeq;
    const spin = setTimeout(() => $('walk').classList.add('loading'), 250);
    next.onload = () => {
      if (seq !== loadSeq) return;
      clearTimeout(spin);
      $('walk').classList.remove('loading');
      next.classList.remove('kb');
      void next.offsetWidth;   // restart the slow zoom
      next.classList.add('kb', 'in');
      cur.classList.remove('in');
      shown = 1 - shown;
      $('w-bg').style.backgroundImage = `url("${thumb(p.th, 330)}")`;
    };
    next.onerror = next.onload;
    next.alt = p.name || '';
    next.src = p.th;
    $('w-meta').textContent = when;
    $('w-credit').innerHTML = credit(p);
  }
  function showWalkPhoto() {
    const w = walk, s = w.stops[w.at], p = s.items[w.k].p;
    $('w-kicker').textContent = `${w.city} · ${t('stopN', w.seen.size, w.stops.length)}`;
    $('w-title').textContent = s.name;
    showPhotoIn(p, [p.y ? String(p.y) : t('around', p.dec), p.name !== s.name ? p.name : ''].filter(Boolean).join(' · '));
    $('w-years').innerHTML = (s.items.length > 1 ? s.items.map((x, j) => `<button data-j="${j}"${j === w.k ? ' class="on"' : ''} title="${esc(x.p.name)}"><img loading="lazy" src="${esc(thumb(x.p.th, 120))}" alt="" /><b>${esc(x.p.y || x.p.dec)}</b></button>`).join('') : '')
      + `<button data-j="today" class="today"><b>${esc(t('today'))}</b></button>`;
    const on = $('w-years').querySelector('.on');
    if (on) on.scrollIntoView({ block: 'nearest', inline: 'center' });
    const n = nextStop();   // load the next stop's photo ahead
    if (n != null) new Image().src = w.stops[n].items[0].p.th;
    closeCompare();
    // is there a recent photo of this spot to compare with? (asked quietly; the button shows only if there is)
    $('w-compare').hidden = true;
    const here = s;
    // a recent photo taken nearby is not enough (from beside Galata Tower people photograph the Süleymaniye across the
    // water): it must also name the place, so the two pictures show the same thing
    const names = [...new Set(here.items.map((x) => x.p.place).filter(Boolean))].map(fold).filter((n) => n.length >= 4);
    w.now = null;
    if (names.length) todayNear(s.lat, s.lon, 400).then((now) => {
      if (walk !== w || w.stops[w.at] !== here) return;
      // the place must be the subject, not the viewpoint: "Süleymaniye Mosque viewed from Galata Tower" does not count
      const subject = (x, wd) => {
        const t2 = fold(x.name), at = t2.indexOf(wd);
        return at >= 0 && !/\b(from|view from|viewed from|seen from|uzerinden|vom|depuis|desde)\b/.test(t2.slice(0, at)) && !new RegExp(wd + "[a-z']*(den|dan|ten|tan)\\b").test(t2);
      };
      const same = now.find((x) => names.some((n) => subject(x, n)));   // the whole name: "Galata" alone is also a bridge and a quarter
      if (!same) return;
      w.now = same;
      $('w-compare').hidden = false;
    });
  }
  function openCompare() {
    const w = walk;
    if (!w || !w.now) return;
    setAuto(false);
    const p = w.stops[w.at].items[w.k].p;
    $('cmp-old').src = p.th;
    $('cmp-new').src = w.now.th;
    $('cmp-new-cap').innerHTML = `${esc(t('today'))} · ${esc(w.now.y)} · ${credit(w.now)}`;
    $('cmp-range').value = 50;
    $('w-cmp').style.setProperty('--cut', '50%');
    $('w-cmp').hidden = false;
    $('w-compare').querySelector('span').textContent = t('compareOff');
    $('walk').classList.add('comparing');
  }
  function closeCompare() {
    $('w-cmp').hidden = true;
    $('walk').classList.remove('comparing');
    $('w-compare').querySelector('span').textContent = t('compare');
  }
  $('w-compare').addEventListener('click', () => ($('w-cmp').hidden ? openCompare() : closeCompare()));
  $('cmp-range').addEventListener('input', (e) => $('w-cmp').style.setProperty('--cut', `${e.target.value}%`));
  function nextStop() {
    const w = walk, here = w.stops[w.at];
    let best = null, bd = Infinity;
    w.stops.forEach((s, k) => {
      if (w.seen.has(k)) return;
      const d = km(here.lat, here.lon, s.lat, s.lon);
      if (d < bd) { bd = d; best = k; }
    });
    return best;
  }
  function renderNear() {
    const w = walk, here = w.stops[w.at];
    // the nearest spot in each of eight directions, within a long walk
    const dirs = new Map();
    w.stops.map((s, k) => ({ s, k, d: km(here.lat, here.lon, s.lat, s.lon) }))
      .filter((x) => x.k !== w.at && x.d <= 3).sort((a, b) => a.d - b.d)
      .forEach((x) => { const b = bearing(here, x.s), sec = Math.round(b / 45) % 8; if (!dirs.has(sec)) dirs.set(sec, { ...x, b }); });
    const list = [...dirs.values()].sort((a, b) => a.d - b.d).slice(0, 6);
    $('w-near').innerHTML = list.map((x) => `<button data-k="${x.k}"${w.seen.has(x.k) ? ' class="seen"' : ''}>
      <svg viewBox="0 0 24 24" aria-hidden="true" style="transform:rotate(${Math.round(x.b)}deg)"><path d="M12 3l6.5 16L12 15l-6.5 4z"/></svg>
      <span><b>${esc(x.s.name)}</b><small>${esc(fmtKm(x.d))} · ${esc(t('photos', x.s.items.length))}</small></span></button>`).join('');
    $('w-near-label').hidden = !list.length;
  }
  function forward() {
    const w = walk;
    if (!w) return;
    const n = nextStop();
    if (n == null) { toast(t('walkDone')); setAuto(false); return; }
    goStop(n);
  }
  function setAuto(on) {
    const w = walk;
    if (!w) return;
    w.auto = on;
    clearTimeout(w.timer);
    $('w-auto').classList.toggle('on', on);
    $('w-auto').querySelector('span').textContent = on ? t('pause') : t('auto');
    if (on) { w.timer = setTimeout(step, AUTO_MS); restartBar(); } else $('w-bar').classList.remove('run');
  }
  function restartBar() {
    const bar = $('w-bar');
    bar.classList.remove('run');
    void bar.offsetWidth;
    bar.style.animationDuration = `${AUTO_MS}ms`;
    bar.classList.add('run');
  }
  // auto walk: a stop's photos from old to new (three at most), then on to the next stop
  function step() {
    const w = walk;
    if (!w || !w.auto) return;
    const s = w.stops[w.at];
    if (w.k < Math.min(s.items.length, 3) - 1) { w.k++; showWalkPhoto(); } else forward();
    if (walk === w && w.auto) { w.timer = setTimeout(step, AUTO_MS); restartBar(); }
  }
  async function walkToday() {
    const w = walk, s = w.stops[w.at];
    $('w-years').querySelectorAll('button').forEach((b) => b.classList.toggle('on', b.dataset.j === 'today'));
    let now = await todayNear(s.lat, s.lon, 250);
    if (!now.length) now = await todayNear(s.lat, s.lon, 600);
    if (walk !== w || w.stops[w.at] !== s) return;
    if (!now.length) { toast(t('noToday')); showWalkPhoto(); return; }
    const x = now[0];
    showPhotoIn(x, `${t('today')} · ${x.y} · ${x.name}`);
  }
  $('w-near').addEventListener('click', (e) => { const b = e.target.closest('button[data-k]'); if (b) { setAuto(false); goStop(+b.dataset.k); } });
  $('w-years').addEventListener('click', (e) => {
    const b = e.target.closest('button[data-j]');
    if (!b || !walk) return;
    setAuto(false);
    if (b.dataset.j === 'today') { walkToday(); return; }
    walk.k = +b.dataset.j;
    showWalkPhoto();
  });
  $('w-next').addEventListener('click', () => { setAuto(false); forward(); });
  $('w-back').addEventListener('click', () => { if (walk && walk.back.length) { setAuto(false); goStop(walk.back.pop(), 0, true); } });
  $('w-auto').addEventListener('click', () => { if (!walk) return; const on = !walk.auto; setAuto(on); });
  $('w-close').addEventListener('click', endWalk);
  $('p-walk').addEventListener('click', () => {
    if (!view) return;
    const first = view.items.find((x) => 'lat' in x.p) || view.items[0];
    if (first) startWalk(first.slug, view.center || ('lat' in first.p ? first.p : null));
  });
  // Once goes deep before it goes wide: the cities with enough photos on the map come first, as cards to walk;
  // the rest are listed below until their archives are added
  const DEEP = 60;
  // countries whose archives reach every town and village: one card each, the towns inside
  const COUNTRIES = {
    TR: { tr: 'Türkiye', en: 'Türkiye', lat: 39.2, lon: 35.2, zoom: 5.4, note: 'noteTR' },
    NL: { tr: 'Hollanda', en: 'The Netherlands', lat: 52.25, lon: 5.4, zoom: 7, note: 'countryNote' },
  };
  // a country's towns: those gathered for it, and its big cities too
  const townsOf = (cc) => {
    // a big city can also have been gathered as a town (İzmir twice): keep the one with more photos
    const best = new Map();
    cities.filter((c) => c.cc === cc && (c.group === cc || c.nl || !c.group)).forEach((c) => {
      const k = fold(c.name);
      if (!best.has(k) || best.get(k).n < c.n) best.set(k, c);
    });
    return [...best.values()];
  };
  function renderHome() {
    const big = cities.filter((c) => !c.nl && !c.group);
    const deep = big.filter((c) => c.pins >= DEEP).sort((a, b) => (b.slug === 'istanbul') - (a.slug === 'istanbul') || b.pins - a.pins);
    const rest = big.filter((c) => c.pins < DEEP).sort((a, b) => a.name.localeCompare(b.name, lang));
    const countries = Object.keys(COUNTRIES).map((cc) => ({ cc, towns: townsOf(cc) })).filter((x) => x.towns.length);
    $('home-cards').innerHTML = (countries.length ? `<small class="h-label">${esc(t('everyTown'))}</small>` + countries.map(({ cc, towns }) => {
      const hero = towns.slice().sort((a, b) => b.n - a.n).find((c) => c.hero);
      return `<button class="city-card wide" data-country="${cc}">${hero ? `<img loading="lazy" src="${esc(thumb(hero.hero, 500))}" alt="" />` : '<span class="ph"></span>'}
        <span class="cc-text"><b>${esc(COUNTRIES[cc][lang] || COUNTRIES[cc].en)}</b><small>${esc(t('countryN', fmtN(towns.length), fmtN(towns.reduce((s, c) => s + c.n, 0))))}</small></span></button>`;
    }).join('') : '') + `<small class="h-label">${esc(t('deep'))}</small>` + deep.map((c) => `<button class="city-card" data-city="${esc(c.slug)}">
      ${c.hero ? `<img loading="lazy" src="${esc(thumb(c.hero, 500))}" alt="" />` : '<span class="ph"></span>'}
      <span class="cc-text"><b>${esc(c.name)}</b><small>${esc(t('pinnedN', fmtN(c.pins)))} · ${esc(c.from)}–${esc(c.to)}</small></span></button>`).join('');
    $('home-more').innerHTML = `<small class="h-label">${esc(t('fewer'))}</small><p>` + rest.map((c) => `<button data-city="${esc(c.slug)}">${esc(c.name)}</button>`).join(' · ') + '</p>';
  }
  // a country's panel: its towns and villages, the most photographed first, and a filter box
  async function openCountry(cc) {
    const towns = townsOf(cc).sort((a, b) => b.n - a.n);
    const co = COUNTRIES[cc];
    await fly(co.lat, co.lon, co.zoom);
    view = null;
    $('intro').hidden = true;
    $('p-kicker').textContent = t('everyTown');
    $('p-title').textContent = co[lang] || co.en;
    $('p-sub').textContent = t('countryN', fmtN(towns.length), fmtN(towns.reduce((s, c) => s + c.n, 0)));
    ['decades', 'areas', 'p-walk', 'more'].forEach((id) => { $(id).hidden = true; });
    $('p-note').hidden = false;
    $('p-note').textContent = t(co.note);
    const draw = (f) => {
      const list = f ? towns.filter((c) => fold(c.name).includes(f)) : towns;
      $('town-list').innerHTML = list.slice(0, 400).map((c) => `<button data-city="${esc(c.slug)}">${esc(c.name)} <small>${fmtN(c.n)}</small></button>`).join('');
    };
    $('grid').innerHTML = `<div class="towns"><input id="town-q" type="search" placeholder="${esc(t('townSearch'))}" autocomplete="off" /><div id="town-list"></div></div>`;
    draw('');
    $('town-q').addEventListener('input', (e) => draw(fold(e.target.value.trim())));
    $('panel').hidden = false;
    history.replaceState(null, '', `#k=${cc}`);
    mdHit('country');
  }
  $('panel').addEventListener('click', async (e) => {
    const b = e.target.closest('#town-list [data-city]');
    if (!b) return;
    const c = bySlug(b.dataset.city);
    await fly(c.lat, c.lon, 15);
    openCity(c.slug);
  });
  $('intro').addEventListener('click', async (e) => {
    const k = e.target.closest('[data-country]');
    if (k) { openCountry(k.dataset.country); return; }
    const b = e.target.closest('[data-city]');
    if (!b) return;
    const c = bySlug(b.dataset.city);
    const data = await cityData(c.slug);
    const at = oldCenter(data, c);
    await fly(at.lat, at.lon, 13);
    openCity(c.slug);
  });
  $('v-walk').addEventListener('click', () => { const x = filtered()[vk]; if (x && 'lat' in x.p) startWalk(x.slug, x.p, x.i); });

  /* ---------- 3D: the paper map tilted, the buildings raised, the old photos standing where they were taken ---------- */
  // Each spot with photos gets a sign on the street: an HTML marker resized every frame from how many pixels a
  // metre measures at that spot, so near signs are large and far ones small, as if they stood there.
  const SIGN_M = 22;          // a sign is this many metres wide: larger than life, so it reads from down the street
  const SIGN_RADIUS_KM = 1;   // signs within this distance of the centre of the view
  let in3d = false, navCtl = null;
  const signs = new Map();    // key -> { marker, el, lat, lon, items }
  function set3d(on) {
    in3d = on;
    $('d3').classList.toggle('on', on);
    if (!map.getLayer('b3d')) {
      // buildings at their mapped height (OpenStreetMap via OpenFreeMap), in the paper's colours
      map.addLayer({ id: 'b3d', type: 'fill-extrusion', source: 'openmaptiles', 'source-layer': 'building', minzoom: 14,
        paint: { 'fill-extrusion-color': '#e2d2b2', 'fill-extrusion-opacity': 0.88,
          'fill-extrusion-height': ['coalesce', ['get', 'render_height'], 8], 'fill-extrusion-base': ['coalesce', ['get', 'render_min_height'], 0] } },
      map.getLayer('walk') ? 'walk' : undefined);
    }
    map.setLayoutProperty('b3d', 'visibility', on ? 'visible' : 'none');
    if (on) {
      map.dragRotate.enable();
      map.touchZoomRotate.enableRotation();
      map.touchPitch.enable();
      // the whole screen for walking: the drawer and the first card step aside (on a phone they cover half of it)
      $('panel').hidden = true;
      $('intro').hidden = true;
      // a compass to turn and tilt with one finger or a mouse, for those who do not know the two-finger gestures
      if (!navCtl) navCtl = new maplibregl.NavigationControl({ visualizePitch: true, showZoom: !mobile });
      map.addControl(navCtl, 'bottom-right');
      // an empty corner of the city is a dull start: if few photos stand near, go to the busiest few streets around
      const c = map.getCenter();
      const here = pins.pins.filter(([a, b]) => km(c.lat, c.lng, a, b) <= SIGN_RADIUS_KM).length;
      const busy = here < 12 ? busiest(c.lat, c.lng, 12) : null;
      map.easeTo({ pitch: 64, zoom: Math.max(map.getZoom(), 16.4), duration: 1400,
        ...(busy && busy.n > here ? { center: [busy.lon, busy.lat], zoom: 16.6 } : {}) });
      map.once('moveend', refreshSigns);
      setTimeout(refreshSigns, 1400);
      toast(t(matchMedia('(pointer: coarse)').matches ? 'd3hintTouch' : 'd3hint'), 5000);
      mdHit('3d');
    } else {
      map.dragRotate.disable();
      map.touchZoomRotate.disableRotation();
      if (navCtl) map.removeControl(navCtl);
      map.easeTo({ pitch: 0, bearing: 0, duration: 900 });
      signs.forEach((s) => s.marker.remove());
      signs.clear();
    }
  }
  // the ~400 m square with the most photographed spots within reach of a point
  function busiest(lat, lon, reachKm) {
    const cells = new Map();
    for (const [a, b] of pins.pins) {
      if (km(lat, lon, a, b) > reachKm) continue;
      const k = `${Math.round(a * 270)},${Math.round(b * 200)}`;
      const cell = cells.get(k) || { n: 0, lat: 0, lon: 0 };
      cell.n++; cell.lat += a; cell.lon += b;
      cells.set(k, cell);
    }
    let best = null;
    cells.forEach((cell) => { if (!best || cell.n > best.n) best = cell; });
    return best && { lat: best.lat / best.n, lon: best.lon / best.n, n: best.n };
  }
  async function refreshSigns() {
    if (!in3d) return;
    const c = map.getCenter();
    if (map.getZoom() < 14.5) { signs.forEach((s) => s.marker.remove()); signs.clear(); return; }
    // the nearest photographed spots, grouped by 40 m like the walk's stops
    const near = pins.pins.map(([lat, lon, ci, pi]) => ({ lat, lon, slug: pins.cities[ci], i: pi, d: km(c.lat, c.lng, lat, lon) }))
      .filter((x) => x.d <= SIGN_RADIUS_KM).sort((a, b) => a.d - b.d).slice(0, 220);
    const groups = new Map();
    for (const x of near) {
      const key = `${Math.round(x.lat * 2500)},${Math.round(x.lon * 1900)}`;   // about 40 m, like a walk's stop
      if (!groups.has(key)) groups.set(key, []);
      groups.get(key).push(x);
    }
    const keep = new Set([...groups.keys()].slice(0, 70));
    signs.forEach((s, k) => { if (!keep.has(k)) { s.marker.remove(); signs.delete(k); } });
    for (const k of keep) {
      if (signs.has(k)) continue;
      const g = groups.get(k);
      const items = await Promise.all(g.map(async (x) => ({ slug: x.slug, i: x.i, p: (await cityData(x.slug))[x.i] })));
      if (!in3d) return;
      items.sort((a, b) => yearOf(a.p) - yearOf(b.p));
      const p = items[0].p;
      const el = document.createElement('button');
      el.className = 'sign';
      el.innerHTML = `<b class="card"><img src="${esc(thumb(p.th, 330))}" alt="${esc(p.name)}" /><span>${esc(p.y || p.dec)}${items.length > 1 ? ` · ${items.length}` : ''}</span></b><i></i>`;
      const marker = new maplibregl.Marker({ element: el, anchor: 'bottom', pitchAlignment: 'viewport', rotationAlignment: 'viewport' })
        .setLngLat([g[0].lon, g[0].lat]).addTo(map);
      // the sign lets touches through (so dragging over it still moves the map); taps are matched in the map's click
      signs.set(k, { marker, el, lat: g[0].lat, lon: g[0].lon, items });
    }
    sizeSigns();
  }
  function sizeSigns() {
    if (!in3d || !signs.size) return;
    // pixels for SIGN_M metres at each sign, measured across the line of sight
    const b = (map.getBearing() + 90) * Math.PI / 180;
    signs.forEach((s) => {
      const half = SIGN_M / 2;
      const dLat = (half * Math.cos(b)) / 111320, dLon = (half * Math.sin(b)) / (111320 * Math.cos(s.lat * Math.PI / 180));
      const a = map.project([s.lon - dLon, s.lat - dLat]), c = map.project([s.lon + dLon, s.lat + dLat]);
      const w = Math.hypot(c.x - a.x, c.y - a.y);
      // off screen or behind the camera, a sign is hidden rather than drawn somewhere odd
      const at = map.project([s.lon, s.lat]);
      const onScreen = at.x > -w && at.x < innerWidth + w && at.y > 0 && at.y < innerHeight + w;
      const show = onScreen && w >= 18 && w <= innerWidth * 1.1;
      s.el.style.display = show ? '' : 'none';
      if (!show) return;
      s.el.style.width = `${Math.round(w)}px`;
      s.el.style.setProperty('--post', `${Math.round(w * 0.3)}px`);   // the post, a third of the sign's width
      s.el.style.zIndex = String(Math.round(w));   // nearer signs in front of farther ones
      s.el.classList.toggle('small', w < 70);
    });
  }
  // first tap: stand in front of the sign; second tap: the photos of that spot, large
  function openSign(s) {
    const big = parseFloat(s.el.style.width) > innerWidth * 0.35;
    if (!big) {
      map.flyTo({ center: [s.lon, s.lat], zoom: 18.4, pitch: 72, bearing: map.getBearing(), duration: 1400, essential: true });
      return;
    }
    openAround(s.lat, s.lon).then(() => { if (view && view.items.length) openViewer(0); });
  }
  map.on('move', () => { if (in3d) requestAnimationFrame(sizeSigns); });
  map.on('moveend', () => { if (in3d) refreshSigns(); });
  $('d3').addEventListener('click', () => set3d(!in3d));

  /* ---------- small things ---------- */
  function toast(msg, ms = 3500, action) {
    const el = $('toast');
    el.innerHTML = esc(msg) + (action ? ` <button class="chip" id="toast-go">${esc(t('go'))}</button>` : '');
    el.hidden = false;
    if (action) $('toast-go').addEventListener('click', () => { el.hidden = true; action(); });
    clearTimeout(toast.t);
    toast.t = setTimeout(() => { el.hidden = true; }, ms);
  }
  function applyLang() {
    document.documentElement.lang = lang;
    document.querySelectorAll('[data-t]').forEach((el) => { el.textContent = t(el.dataset.t); });
    $('q').placeholder = t('search');
    $('q').setAttribute('aria-label', t('search'));
    document.querySelectorAll('[data-lang]').forEach((b) => b.classList.toggle('on', b.dataset.lang === lang));
    if (cities.length) renderHome();
    if (cities.length) $('count').textContent = t('count', fmtN(cities.reduce((s, c) => s + c.n, 0)), fmtN(cities.length), fmtN(pins.pins.length));
  }
  document.querySelectorAll('[data-lang]').forEach((b) => b.addEventListener('click', () => {
    lang = b.dataset.lang; store.set('once-lang', lang); applyLang();
    // an open panel was written in the old language: open it again from the address
    if (!$('panel').hidden) {
      const c = location.hash.match(/^#c=([\w-]+)/), at = location.hash.match(/^#at=(-?[\d.]+),(-?[\d.]+)/);
      if (c) openCity(c[1]); else if (at) openAround(+at[1], +at[2]);
    }
  }));

  // shared links: #c=istanbul or #at=41.0086,28.9802
  async function route() {
    const h = location.hash.slice(1);
    const c = h.match(/^c=([a-z0-9-]+)$/);
    const at = h.match(/^at=(-?[\d.]+),(-?[\d.]+)$/);
    const w = h.match(/^w=([a-z0-9-]+)@(-?[\d.]+),(-?[\d.]+)$/);
    const k = h.match(/^k=([A-Z]{2})$/);
    if (k && COUNTRIES[k[1]]) { await openCountry(k[1]); return; }
    if (w && bySlug(w[1])) { await startWalk(w[1], { lat: +w[2], lon: +w[3] }); return; }
    if (c && bySlug(c[1])) { const x = bySlug(c[1]); await fly(x.lat, x.lon, 12); await openCity(x.slug); }
    else if (at) { await fly(+at[1], +at[2], 15); await openAround(+at[1], +at[2]); }
  }

  applyLang();
  loadData();
  window.__once = { map, get view() { return view; }, get walk() { return walk; }, openAround, openCity, startWalk };
})();
