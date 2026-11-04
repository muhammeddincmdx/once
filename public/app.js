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
      spots: 'Most photographed places', d3: '3D', d3hint: 'Right-drag to turn and tilt, or use the compass. Click a photo to see the photos of that spot.',
      d3hintTouch: 'Two fingers to turn and tilt, or the compass. Tap a photo to see the photos of that spot.',
      deep: 'Cities to walk', fewer: 'Fewer photos so far', areas: 'Quarters', compare: 'Compare with today', compareOff: 'Back to the old photo', pinnedN: (n) => `${n} photos on the map`,
      walks: 'Walk a city', keysHint: '← → to walk · space for auto', walk: 'Walk the city', walkHere: 'Walk from here', auto: 'Auto walk', pause: 'Pause', nextStop: 'Next stop', prevStop: 'Back', walkOn: 'Walk on',
      stopN: (n, all) => `stop ${n} of ${all}`, walkDone: 'You have seen every spot of this city.', noWalk: 'Too few photos with a known spot here to walk.',
      hint: 'Tap a city. Inside it, gold dots are places with old photos: tap one and watch it change over the years.', panos: 'From above', unknownBy: 'unknown', allPhotos: 'All photos',
      map: 'Map', sideBySide: 'Side by side', copied: 'Link copied', play: 'Play', pause: 'Pause',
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
      spots: 'Öne çıkan yerler', d3: '3B', d3hint: 'Sağ tuşla sürükleyerek döndür ve eğ, ya da pusulayı kullan. Bir fotoğrafa tıkla, o noktanın fotoğrafları açılsın.',
      d3hintTouch: 'İki parmakla döndür ve eğ, ya da pusulayı kullan. Bir fotoğrafa dokun, o noktanın fotoğrafları açılsın.',
      deep: 'Gezilecek şehirler', fewer: 'Henüz az fotoğraflı', areas: 'Semtler', compare: 'Bugünle karşılaştır', compareOff: 'Eski fotoğrafa dön', pinnedN: (n) => `${n} fotoğraf haritada`,
      walks: 'Bir şehri gez', keysHint: '← → ile yürü · boşluk: otomatik', walk: 'Şehri gez', walkHere: 'Buradan gez', auto: 'Otomatik gez', pause: 'Durdur', nextStop: 'Sonraki durak', prevStop: 'Geri', walkOn: 'Buradan yürü',
      stopN: (n, all) => `${all} noktadan ${n}.`, walkDone: 'Bu şehrin bütün noktalarını gezdin.', noWalk: 'Burada gezilecek kadar yeri belli fotoğraf yok.',
      hint: 'Bir şehre dokun. İçeride altın noktalar eski fotoğrafı olan yerler: birine dokun, yıllar içinde nasıl değiştiğini gör.', panos: 'Tepeden', unknownBy: 'bilinmiyor', allPhotos: 'Bütün fotoğraflar',
      map: 'Harita', sideBySide: 'Yan yana gör', copied: 'Bağlantı kopyalandı', play: 'Oynat', pause: 'Durdur',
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
  const DATA_V = 'd9';   // bump when the data changes, so browsers and the CDN fetch it fresh
  let cities = [];
  let pins = { cities: [], pins: [] };
  let places = null;
  const cityFiles = new Map();
  const cityData = (slug) => {
    if (!cityFiles.has(slug)) cityFiles.set(slug, fetch(`/data/city/${slug}.json?${DATA_V}`).then((r) => r.json()));
    return cityFiles.get(slug);
  };
  const loadPlaces = () => places || fetch(`/data/live/places.json?${DATA_V}`).then((r) => r.json()).then((d) => { places = d; return d; }).catch(() => (places = []));
  const bySlug = (s) => cities.find((c) => c.slug === s);

  /* ---------- map ---------- */
  const mobile = matchMedia('(max-width: 760px)').matches;
  // satellite with names on top (scripts/sat_style.py). The open country fills the screen and the map stays on it;
  // the zoom stops where the imagery does, so the ground never turns into something else under the photos.
  const map = new maplibregl.Map({
    container: 'map',
    style: '/sat.json',
    bounds: [[25.6, 35.8], [44.9, 42.2]],   // all of Türkiye on any screen, a phone held upright too
    fitBoundsOptions: { padding: { top: mobile ? 130 : 70, bottom: 20, left: 10, right: 10 } },
    minZoom: 3.4,
    maxZoom: 16,
    maxBounds: [[10, 6], [60, 64]],   // tall enough that a phone held upright can still see the whole country
    maxPitch: 0,
    attributionControl: false,
  });
  const EMPTY = { type: 'FeatureCollection', features: [] };
  map.on('style.load', () => {
    map.addSource('cities', { type: 'geojson', data: EMPTY });
    map.addSource('pins', { type: 'geojson', data: EMPTY, cluster: true, clusterRadius: 28, clusterMaxZoom: 15 });
    map.addSource('focus', { type: 'geojson', data: EMPTY });
    // gold on the ground, with a dark ring so it reads over sea, forest and town alike
    map.addLayer({ id: 'city-dots', type: 'circle', source: 'cities', maxzoom: 9,
      paint: { 'circle-color': '#e8b25a', 'circle-opacity': 0.95, 'circle-stroke-color': '#1b1713', 'circle-stroke-width': 2,
        'circle-radius': ['interpolate', ['linear'], ['get', 'n'], 2, 5, 400, 12] } });
    map.addSource('walk', { type: 'geojson', data: EMPTY });
    map.addLayer({ id: 'walk', type: 'line', source: 'walk', layout: { 'line-cap': 'round', 'line-join': 'round' },
      paint: { 'line-color': '#e8b25a', 'line-width': 3.5, 'line-opacity': 0.9, 'line-dasharray': [1.2, 1.6] } });
    map.addLayer({ id: 'clusters', type: 'circle', source: 'pins', filter: ['has', 'point_count'], minzoom: 9,
      paint: { 'circle-color': '#1b1713', 'circle-opacity': 0.9, 'circle-stroke-color': '#e8b25a', 'circle-stroke-width': 2.5,
        'circle-radius': ['step', ['get', 'point_count'], 9, 5, 12, 20, 16] } });
    map.addLayer({ id: 'cluster-n', type: 'symbol', source: 'pins', filter: ['has', 'point_count'], minzoom: 9,
      layout: { 'text-field': ['get', 'point_count_abbreviated'], 'text-font': ['Noto Sans Bold'], 'text-size': 11, 'text-allow-overlap': true },
      paint: { 'text-color': '#f5eee2' } });
    if (!map.hasImage('cone')) map.addImage('cone', coneImage(), { pixelRatio: 2 });
    map.addLayer({ id: 'cone', type: 'symbol', source: 'pins', minzoom: 12.5,
      filter: ['all', ['!', ['has', 'point_count']], ['>=', ['get', 'd'], 0]],
      layout: { 'icon-image': 'cone', 'icon-anchor': 'bottom', 'icon-rotate': ['get', 'd'], 'icon-rotation-alignment': 'map',
        'icon-allow-overlap': true, 'icon-ignore-placement': true, 'icon-size': ['interpolate', ['linear'], ['zoom'], 12.5, 0.45, 17, 1.1] },
      paint: { 'icon-opacity': ['interpolate', ['linear'], ['zoom'], 12.5, 0, 13.5, 0.95] } });
    map.addLayer({ id: 'pin', type: 'circle', source: 'pins', filter: ['!', ['has', 'point_count']], minzoom: 9,
      paint: { 'circle-color': '#e8b25a', 'circle-radius': 6.5, 'circle-stroke-color': '#1b1713', 'circle-stroke-width': 2 } });
    // places through time: a spot with an old photo is gold, one with only recent photos is pale
    map.addSource('spots', { type: 'geojson', data: EMPTY, cluster: true, clusterRadius: 26, clusterMaxZoom: 14 });
    map.addSource('spots1', { type: 'geojson', data: EMPTY });   // one photo alone: not counted in the groups seen from afar
    map.addLayer({ id: 'spot-cluster', type: 'circle', source: 'spots', filter: ['has', 'point_count'], minzoom: 9,
      paint: { 'circle-color': 'rgba(27,23,19,0.82)', 'circle-stroke-color': '#efe3cc', 'circle-stroke-width': 1.5,
        'circle-radius': ['step', ['get', 'point_count'], 9, 10, 12, 50, 16] } });
    map.addLayer({ id: 'spot-n', type: 'symbol', source: 'spots', filter: ['has', 'point_count'], minzoom: 9,
      layout: { 'text-field': ['get', 'point_count_abbreviated'], 'text-font': ['Noto Sans Bold'], 'text-size': 10, 'text-allow-overlap': true },
      paint: { 'text-color': '#efe3cc' } });
    // a place seen in several periods: a full dot, larger the more periods; one photo alone: a small ring, close up only
    map.addLayer({ id: 'spot', type: 'circle', source: 'spots', filter: ['!', ['has', 'point_count']], minzoom: 9,
      paint: { 'circle-color': ['case', ['<', ['get', 'o'], 1960], '#e8b25a', '#efe3cc'],
        'circle-radius': ['interpolate', ['linear'], ['get', 'p'], 1, 5, 2, 6.5, 4, 9],
        'circle-stroke-color': '#1b1713', 'circle-stroke-width': 1.6 } });
    map.addLayer({ id: 'spot1', type: 'circle', source: 'spots1', minzoom: 14.5,
      paint: { 'circle-color': 'rgba(27,23,19,0.35)', 'circle-radius': 4,
        'circle-stroke-color': ['case', ['<', ['get', 'o'], 1960], '#e8b25a', '#efe3cc'], 'circle-stroke-width': 1.5 } });
    // landmarks: every photo that shows them, from any angle and any year; named on the map
    map.addSource('lms', { type: 'geojson', data: EMPTY });
    map.addLayer({ id: 'lm', type: 'circle', source: 'lms', minzoom: 10,
      paint: { 'circle-color': '#e8b25a', 'circle-radius': ['interpolate', ['linear'], ['get', 'n'], 4, 6, 60, 9, 200, 12],
        'circle-stroke-color': '#fff6e4', 'circle-stroke-width': 2.2 } });
    map.addLayer({ id: 'lm-name', type: 'symbol', source: 'lms', minzoom: 12.5,
      layout: { 'text-field': ['get', 'name'], 'text-font': ['Noto Sans Bold'], 'text-size': 12, 'text-offset': [0, 1.25], 'text-anchor': 'top',
        'text-max-width': 9, 'symbol-sort-key': ['-', 0, ['get', 'n']] },
      paint: { 'text-color': '#fff6e4', 'text-halo-color': 'rgba(10,8,6,0.9)', 'text-halo-width': 1.6 } });
    map.addLayer({ id: 'focus', type: 'circle', source: 'focus',
      paint: { 'circle-color': 'rgba(0,0,0,0)', 'circle-radius': 15, 'circle-stroke-color': '#f5eee2', 'circle-stroke-width': 3 } });
    styleReady = true;
    if (pending) { pending(); pending = null; }
  });
  let styleReady = false, pending = null;
  // a wedge of light from the photographer's spot, the way the camera looked: 60° wide, fading with distance
  function coneImage() {
    const W = 160, H = 160, c = document.createElement('canvas');
    c.width = W; c.height = H;
    const g = c.getContext('2d'), x = W / 2, y = H, r = H - 4, a = Math.PI / 6;
    const fill = g.createRadialGradient(x, y, 4, x, y, r);
    fill.addColorStop(0, 'rgba(232,178,90,0.75)');
    fill.addColorStop(1, 'rgba(232,178,90,0)');
    g.beginPath();
    g.moveTo(x, y);
    g.arc(x, y, r, -Math.PI / 2 - a, -Math.PI / 2 + a);
    g.closePath();
    g.fillStyle = fill;
    g.fill();
    return g.getImageData(0, 0, W, H);
  }
  map.touchZoomRotate.disableRotation();
  map.dragRotate.disable();

  const LAYERS = ['city-dots', 'clusters', 'pin', 'spot-cluster', 'spot', 'spot1', 'lm'];
  function focusAt(lat, lon) {
    const src = map.getSource('focus');
    if (src) src.setData(lat == null ? { type: 'FeatureCollection', features: [] } : { type: 'Feature', geometry: { type: 'Point', coordinates: [lon, lat] } });
  }

  async function loadData() {
    [cities, pins] = await Promise.all([
      fetch(`/data/live/cities.json?${DATA_V}`).then((r) => r.json()).catch(() => []),
      fetch(`/data/live/pins.json?${DATA_V}`).then((r) => r.json()).catch(() => ({ cities: [], pins: [] })),
    ]);
    await loadTimelines();
    const put = () => {
      map.getSource('lms').setData({ type: 'FeatureCollection', features: [...tlPlaces.entries()].flatMap(([city, list]) => list.map((x) =>
        ({ type: 'Feature', properties: { c: city, id: x.id, n: x.n, name: x[lang] || x.tr }, geometry: { type: 'Point', coordinates: [x.lon, x.lat] } }))) });
      const feats = [...tlCells.entries()].flatMap(([city, cells]) => cells.map(([id, lat, lon, n, o, p, tile]) =>
        ({ type: 'Feature', properties: { c: city, id, t: tile, n, o, p }, geometry: { type: 'Point', coordinates: [lon, lat] } })));
      map.getSource('spots').setData({ type: 'FeatureCollection', features: feats.filter((f) => f.properties.n > 1) });
      map.getSource('spots1').setData({ type: 'FeatureCollection', features: feats.filter((f) => f.properties.n === 1) });
      const dots = [...cities.map((c) => (tlIndex.find((x) => x.slug === c.slug) ? { ...c, n: Math.max(c.n, tlIndex.find((x) => x.slug === c.slug).n) } : c)),
        ...tlIndex.filter((x) => !bySlug(x.slug))];
      map.getSource('cities').setData({ type: 'FeatureCollection', features: dots.map((c) => ({ type: 'Feature', properties: { slug: c.slug, n: c.n }, geometry: { type: 'Point', coordinates: [c.lon, c.lat] } })) });
      map.getSource('pins').setData({ type: 'FeatureCollection', features: pins.pins.filter(([, , ci]) => !tlCells.has(pins.cities[ci])).map(([lat, lon, ci, pi, d]) => ({ type: 'Feature', properties: { c: pins.cities[ci], i: pi, d: d ?? -1 }, geometry: { type: 'Point', coordinates: [lon, lat] } })) });
    };
    if (styleReady) put(); else pending = put;
    if (!location.hash) toast(t('hint'), 6000);
    route();
  }

  /* ---------- panel ---------- */
  let view = null;   // { items: [{slug, i, p}], dec: 'all', shown }
  function openPanel({ kicker, title, sub, items, note, center }) {
    view = { items, dec: 'all', shown: PAGE, center, today: null };
    closeTl();
    $('grid').hidden = false;
    $('p-kicker').textContent = kicker || '';
    $('p-title').textContent = title;
    $('p-sub').textContent = sub || t('photos', items.filter((x) => !x.p.pano).length);
    $('p-note').hidden = !note;
    $('p-note').textContent = note || '';
    const counts = {}, street = items.filter((x) => !x.p.pano), panos = items.length - street.length;
    street.forEach((x) => { counts[x.p.dec] = (counts[x.p.dec] || 0) + 1; });
    const decs = Object.keys(counts).sort();
    $('decades').innerHTML = `<button data-dec="all" class="on">${esc(t('all'))} <small>${street.length}</small></button>` +
      decs.map((d) => `<button data-dec="${d}">${d} <small>${counts[d]}</small></button>`).join('') +
      (panos ? `<button data-dec="pano">${esc(t('panos'))} <small>${panos}</small></button>` : '') +
      (center ? `<button data-dec="today">${esc(t('today'))}</button>` : '');
    $('decades').hidden = decs.length < 2 && !center && !panos;
    $('p-walk').hidden = !items.some((x) => 'lat' in x.p);
    $('areas').hidden = true;
    $('panel').hidden = false;
    $('grid').scrollTop = 0;
    renderGrid();
  }
  const filtered = () => (view.dec === 'today' ? view.today || [] : view.dec === 'pano' ? view.items.filter((x) => x.p.pano)
    : view.items.filter((x) => !x.p.pano && (view.dec === 'all' || x.p.dec === view.dec)));
  function renderGrid() {
    const list = filtered();
    if (view.dec === 'today' && !list.length) {
      $('grid').innerHTML = `<p class="today-msg">${esc(view.today ? t('noToday') : t('lookingToday'))}</p>`;
      $('more').hidden = true;
      return;
    }
    $('grid').innerHTML = list.slice(0, view.shown).map((x, k) => {
      const yr = x.p.y ? yearLabel(x.p) : x.p.dec;
      return `<button data-k="${k}"><img loading="lazy" src="${esc(thumb(x.p.th, 330))}" alt="${esc(x.p.name)}" /><span><b>${esc(yr)}</b>${esc(caption(x))}</span></button>`;
    }).join('');
    $('more').hidden = list.length <= view.shown;
  }
  // Commons serves any width from the same path; ask for a small one in the grid
  const thumb = (url, w) => url.replace(/\/(\d+)px-([^/]+)$/, `/${w}px-$2`);   // w must be a width Commons serves (330, 500, 960…)
  function closePanel() { closeTl(); $('panel').hidden = true; focusAt(null); view = null; history.replaceState(null, '', location.pathname); }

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
    const spot = hits.find((f) => f.layer.id === 'spot' || f.layer.id === 'spot1'), group = hits.find((f) => f.layer.id === 'spot-cluster');
    const lm = hits.find((f) => f.layer.id === 'lm');
    if (lm) { await openLandmark(lm.properties.c, lm.properties.id); return; }
    if (spot) { await openSpot(spot.properties.c, spot.properties.t, spot.properties.id); return; }
    if (group) { map.easeTo({ center: group.geometry.coordinates, zoom: Math.min(map.getZoom() + 2.2, 16), duration: 700 }); return; }
    if (pin || cluster) {
      const [lon, lat] = (pin || cluster).geometry.coordinates;
      await openAround(lat, lon);
      return;
    }
    if (dot && tlCells.has(dot.properties.slug)) {   // a timeline city: go in, its places show the way
      const slug = dot.properties.slug, c = bySlug(slug), ti = tlIndex.find((x) => x.slug === slug);
      const at = c && (slug === 'istanbul' || !ti) ? oldCenter(await cityData(c.slug), c) : ti;   // İstanbul: its old town; others: the middle of their area
      await fly(at.lat, at.lon, slug === 'istanbul' ? 14 : 14.5);
      return;
    }
    if (dot) {
      const c = bySlug(dot.properties.slug), at = oldCenter(await cityData(c.slug), c);
      await fly(at.lat, at.lon, Math.max(map.getZoom(), 13));
      await openCity(c.slug);
      return;
    }
    // a tap on bare ground does nothing: only the gold dots open photos
  });
  map.on('mouseenter', 'pin', () => { map.getCanvas().style.cursor = 'zoom-in'; });
  map.on('mouseenter', 'spot', () => { map.getCanvas().style.cursor = 'pointer'; });
  map.on('mouseenter', 'lm', () => { map.getCanvas().style.cursor = 'pointer'; });
  map.on('mouseleave', 'lm', () => { map.getCanvas().style.cursor = ''; });
  map.on('mouseleave', 'spot', () => { map.getCanvas().style.cursor = ''; });
  map.on('mouseleave', 'pin', () => { map.getCanvas().style.cursor = ''; });

  /* ---------- a place through time, full screen: one photo at a time, its photos from the oldest to today on a line of years ---------- */
  let TL_CITIES = ['istanbul'], tlIndex = [];   // the cities with a timeline: data/t/index.json (scripts/build_cities.py)
  const tlName = (c) => (lang === 'en' && c.en) || c.name;   // the world's cities: "Roma" in Turkish, "Rome" in English
  const cityName = (slug) => { const c = bySlug(slug) || tlIndex.find((x) => x.slug === slug); return c ? tlName(c) : ''; };
  const TL_FROM = 1850, TL_TO = new Date().getFullYear();
  const tlCells = new Map(), tlTiles = new Map(), tlPlaces = new Map();
  let tl = null;   // { city, spot: { views, lat, lon }, v, k, lm, pushed }
  async function loadTimelines() {
    tlIndex = await fetch(`/data/t/index.json?${DATA_V}`).then((r) => (r.ok ? r.json() : [])).catch(() => []);
    if (tlIndex.length) TL_CITIES = tlIndex.map((c) => c.slug);
    await Promise.all(TL_CITIES.map((c) => fetch(`/data/t/${c}/cells.json?${DATA_V}`).then((r) => (r.ok ? r.json() : null))
      .then((cells) => { if (cells) tlCells.set(c, cells); }).catch(() => {})
      .then(() => fetch(`/data/t/${c}/places.json?${DATA_V}`)).then((r) => (r && r.ok ? r.json() : null))
      .then((list) => { if (list) tlPlaces.set(c, list); }).catch(() => {})));
  }
  // a photo dated only by the decade its studio worked in reads as that decade: "1890s", in Turkish "1890'lar"
  const TR_DEC = { 0: "'ler", 1: "'lar", 2: "'ler", 3: "'lar", 4: "'lar", 5: "'ler", 6: "'lar", 7: "'ler", 8: "'ler", 9: "'lar" };
  const yearLabel = (p) => (p.c ? (lang === 'tr' ? `${p.y}${TR_DEC[Math.floor(p.y / 10) % 10]}` : `${p.y}s`) : String(p.y));
  // a camera's file name says nothing ("IMG_2041", "DSC01234", "20150812_101112"): name the spot after the nearest known place
  const CAMERA_NAME = /^(img|dsc|dscn|dscf|p[0-9]{3,}|pict|photo|foto|gopr|dji|[0-9]{6,})[ _-]?[0-9]/i;
  // a file name rather than a title: catalogue numbers, underscores, "(3)"
  // a title in a script the reader most likely cannot read (Greek, Cyrillic, Arabic, Georgian, Chinese...) says nothing either:
  // the place's name stands in for it (the world cities, 3 Nov 2026: about 8% of their titles)
  const OTHER_SCRIPT = /[Ͱ-ࣿ฀-๿Ⴀ-ჿ぀-鿿가-힯]/;
  const looksRaw = (n) => !n || CAMERA_NAME.test(n) || OTHER_SCRIPT.test(n) || n.length > 60 ||
    /\d{5,}|_|\(\d{1,3}\)\s*$|^(file|image|img)\b|\b\d{2,5}[a-z]\b|\b(?!1[89]\d\d\b|20[0-3]\d\b)\d{4}\b/i.test(n);
  async function spotName(s, city) {
    const named = s.views.flat().map((x) => pretty(x.name)).find((n) => n && !CAMERA_NAME.test(n) && !OTHER_SCRIPT.test(n) && n.length < 70);
    if (s.name) return s.name[lang] || s.name.tr;   // the landmark its photos are filed under
    const lm = (tlPlaces.get(city) || []).map((x) => ({ x, d: km(s.lat, s.lon, x.lat, x.lon) })).filter((x) => x.d < 0.05).sort((a, b) => a.d - b.d)[0];
    if (lm) return lm.x[lang] || lm.x.tr;
    await loadPlaces();
    const near = (places || []).map((p) => ({ p, d: km(s.lat, s.lon, p.lat, p.lon) })).filter((x) => x.d < 0.25).sort((a, b) => a.d - b.d)[0];
    return near ? near.p.n : named || cityName(city);
  }
  async function openSpot(city, tile, id, fromRoute) {
    const key = `${city}/${tile}`;
    if (!tlTiles.has(key)) tlTiles.set(key, fetch(`/data/t/${city}/${tile}.json?${DATA_V}`).then((r) => r.json()).catch(() => []));
    const spot = (await tlTiles.get(key)).find((x) => x.id === id);
    if (!spot) return;
    openStage({ city, title: await spotName(spot, city), spot, hash: `#s=${city}/${tile}/${id}` }, fromRoute);
    mdHit('spot');
  }
  async function openLandmark(city, id, fromRoute) {
    const x = (tlPlaces.get(city) || []).find((l) => l.id === id);
    if (!x) return;
    const photos = await fetch(`/data/t/${city}/p/${id}.json?${DATA_V}`).then((r) => r.json()).catch(() => []);
    if (!photos.length) return;
    const items = photos.map((p, i) => ({ slug: city, i, lm: true, p: { ...p, dec: `${Math.floor(p.y / 10) * 10}s` } }));
    const lm = { city, id, x, items, lat: x.lat, lon: x.lon };
    openWall(lm, fromRoute);
    mdHit('landmark');
    return lm;
  }

  // all of a place's photos at once, full screen, from the oldest to today, a heading at each decade; a tap opens one large
  let wall = null;   // { ...lm, pushed }
  function openWall(lm, fromRoute) {
    const hash = `#l=${lm.city}/${lm.id}`, pushed = !fromRoute && location.hash !== hash;
    closeTl();
    wall = { ...lm, pushed };
    $('panel').hidden = true;
    $('wl-kicker').textContent = cityName(lm.city);
    $('wl-name').textContent = lm.x[lang] || lm.x.tr;
    $('wl-sub').textContent = `${t('photos', lm.items.length)} · ${lm.x.from}–${lm.x.to}`;
    let dec = null;
    $('wl-grid').innerHTML = lm.items.map((it, k) => {
      const p = it.p, d = Math.floor(p.y / 10) * 10, head = d !== dec ? `<h3>${yearLabel({ y: d, c: 1 })}</h3>` : '';
      dec = d;
      return `${head}<button data-k="${k}"${p.y < 1960 ? ' class="old"' : ''}><img loading="lazy" src="${esc(thumb(p.th, 330))}" alt="" /><b>${esc(yearLabel(p))}</b></button>`;
    }).join('');
    $('wall').hidden = false;
    $('wall').scrollTop = 0;
    document.body.classList.add('staged');
    focusAt(lm.lat, lm.lon);
    if (pushed) history.pushState(null, '', hash); else if (location.hash !== hash) history.replaceState(null, '', hash);
  }
  function closeWall() { if (!wall) return; wall = null; $('wall').hidden = true; if (!tl) document.body.classList.remove('staged'); }
  function leaveWall() {
    if (!wall) return;
    const pushed = wall.pushed;
    closeTl();
    closeWall();
    if (pushed) history.back(); else history.replaceState(null, '', location.pathname);
  }
  function wallPhoto(k, fromRoute) {
    const lm = wall;
    openStage({ city: lm.city, title: lm.x[lang] || lm.x.tr, spot: { views: [lm.items.map((it) => it.p)], lat: lm.lat, lon: lm.lon }, k, lm,
      hash: `#l=${lm.city}/${lm.id}/${k}`, fromWall: true }, fromRoute);
  }
  $('wl-grid').addEventListener('click', (e) => { const b = e.target.closest('button[data-k]'); if (b && wall) wallPhoto(+b.dataset.k); });
  $('wl-close').addEventListener('click', leaveWall);
  // the photo takes the whole screen; the map waits behind it
  function openStage({ city, title, spot, k = 0, lm = null, hash, fromWall = false }, fromRoute) {
    const pushed = !fromRoute && location.hash !== hash;
    tl = { city, spot, v: 0, k, lm, fromWall, pushed: pushed || (tl && tl.pushed) };
    $('st-close-txt').textContent = t(fromWall ? 'allPhotos' : 'map');
    $('panel').hidden = true;
    $('st-kicker').textContent = cityName(city);
    $('st-name').textContent = title;
    $('st-grid').hidden = !lm;
    $('stage').hidden = false;
    document.body.classList.add('staged');
    renderTl();
    focusAt(spot.lat, spot.lon);
    if (pushed) history.pushState(null, '', hash); else if (location.hash !== hash) history.replaceState(null, '', hash);
  }
  function closeTl() { if (!tl) return; stopPlay(); tl = null; $('stage').hidden = true; if (!wall) document.body.classList.remove('staged'); }
  // "← Map": back to where the visitor was, the browser's back button doing the same
  function leaveStage() {
    if (!tl) return;
    const pushed = tl.pushed, back = tl.fromWall && wall ? `#l=${wall.city}/${wall.id}` : location.pathname;
    closeTl();
    if (pushed) history.back(); else history.replaceState(null, '', back);
  }

  // Two images take turns, so one photo fades into the next. A small copy shows at once and the sharp one replaces it as
  // soon as it arrives; the photos on either side are fetched ahead, so moving along the years does not wait.
  let stShown = 0, stSeq = 0;
  function renderTl() {
    const list = tl.spot.views[tl.v], p = list[tl.k];
    const imgs = $('st-photo').querySelectorAll('img'), next = imgs[1 - stShown], cur = imgs[stShown], seq = ++stSeq;
    const full = p.th, small = thumb(p.th, 330);
    $('st-bg').style.backgroundImage = `url("${small}")`;
    const spin = setTimeout(() => $('stage').classList.add('loading'), 300);
    const sharp = new Image();
    sharp.src = full;
    const ready = () => sharp.complete && sharp.naturalWidth > 0;
    next.onload = () => {
      if (seq !== stSeq) return;
      clearTimeout(spin);
      $('stage').classList.remove('loading');
      next.classList.add('in');
      cur.classList.remove('in');
      stShown = 1 - stShown;
      next.onload = null;
      if (next.getAttribute('src') !== full) {
        const up = () => { if (seq === stSeq) next.src = full; };
        if (ready()) up(); else sharp.onload = up;
      }
    };
    next.onerror = next.onload;
    next.alt = looksRaw(pretty(p.name)) ? $('st-name').textContent : pretty(p.name);
    next.src = ready() ? full : small;
    $('st-year').textContent = yearLabel(p);
    $('st-credit').innerHTML = credit(p);
    $('st-count').textContent = `${tl.k + 1} / ${list.length}`;
    const at = (y) => ((Math.max(TL_FROM, y) - TL_FROM) / (TL_TO - TL_FROM)) * 100;
    $('st-track').innerHTML = [1850, 1900, 1950, 2000].map((y) => `<span class="st-tick" style="left:${at(y)}%">${y}</span>`).join('') +
      list.map((x, k) => `<button class="st-dot${k === tl.k ? ' on' : ''}${x.y < 1960 ? ' old' : ''}" data-k="${k}" style="left:${at(x.y + (x.c ? 5 : 0))}%" aria-label="${yearLabel(x)}"></button>`).join('');
    $('st-track').classList.toggle('dense', list.length > 24);
    $('st-prev').disabled = tl.k === 0;
    $('st-next').disabled = tl.k === list.length - 1;
    const vs = tl.spot.views;
    $('st-views').innerHTML = vs.length > 1 ? vs.slice(0, 8).map((v, i) => {
      const a = Math.min(...v.map((x) => x.y)), b = Math.max(...v.map((x) => x.y));
      return `<button data-v="${i}"${i === tl.v ? ' class="on"' : ''}><img src="${esc(thumb(v[0].th, 120))}" alt="" loading="lazy" /><small>${a === b ? a : `${a}–${b}`}</small></button>`;
    }).join('') : '';
    $('st-views').hidden = vs.length < 2;
    for (const i of [tl.k + 1, tl.k - 1, tl.k + 2]) if (list[i]) { new Image().src = list[i].th; new Image().src = thumb(list[i].th, 330); }
  }
  function tlGo(k) {
    if (!tl) return;
    stopPlay();
    const list = tl.spot.views[tl.v];
    const n = Math.max(0, Math.min(list.length - 1, k));
    if (n === tl.k) return;
    tl.k = n;
    renderTl();
  }
  $('st-track').addEventListener('click', (e) => { const b = e.target.closest('[data-k]'); if (b) tlGo(+b.dataset.k); });
  $('st-prev').addEventListener('click', () => tl && tlGo(tl.k - 1));
  $('st-next').addEventListener('click', () => tl && tlGo(tl.k + 1));
  $('st-views').addEventListener('click', (e) => { const b = e.target.closest('[data-v]'); if (b && tl) { stopPlay(); tl.v = +b.dataset.v; tl.k = 0; renderTl(); } });
  $('st-photo').addEventListener('click', (e) => {
    if (!tl || matchMedia('(pointer: coarse)').matches || !e.target.closest('img')) return;
    tlGo(tl.k + 1 < tl.spot.views[tl.v].length ? tl.k + 1 : 0);
  });
  $('st-close').addEventListener('click', leaveStage);
  // the photos side by side; a tap on one opens it here again
  $('st-grid').addEventListener('click', () => {
    if (!tl || !tl.lm) return;
    if (tl.fromWall && wall) { leaveStage(); return; }
    openWall(tl.lm, true);
  });
  function lmTimeline(item) {
    const lm = view.lm, list = lm.items.map((x) => x.p), pushed = view.pushed;
    openStage({ city: lm.city, title: lm.x[lang] || lm.x.tr, spot: { views: [list], lat: lm.lat, lon: lm.lon }, k: Math.max(0, list.indexOf(item.p)), lm, hash: `#l=${lm.city}/${lm.id}` }, true);
    tl.pushed = pushed;
  }

  /* ---------- play: the photos one after another, fast, as if a camera turned round the place through the years ---------- */
  // The order comes from the build (city_places.py play_order): photos that look alike form a view, run from old to new,
  // and the next view is the one most like the last. A spot without one plays from the oldest photo to the newest.
  const PLAY_MS = 850;
  let play = null;   // { order, at, timer }
  const loaded = new Map();
  const preload = (url) => {
    if (!loaded.has(url)) loaded.set(url, new Promise((res) => { const i = new Image(); i.onload = i.onerror = () => res(); i.src = url; }));
    return loaded.get(url);
  };
  function playOrder() {
    const list = tl.spot.views[tl.v], o = tl.lm && tl.lm.x.o;
    return o && o.length === list.length ? o : list.map((_, i) => i);
  }
  function setPlayButton(on) {
    $('st-play-ico').setAttribute('d', on ? 'M7 5h3.5v14H7zM13.5 5H17v14h-3.5z' : 'M8 5.5v13l11-6.5z');
    $('st-play-txt').textContent = t(on ? 'pause' : 'play');
    $('st-play').classList.toggle('on', on);
  }
  function startPlay() {
    if (!tl) return;
    const order = playOrder();
    let at = order.indexOf(tl.k);
    if (at < 0 || at === order.length - 1) at = -1;   // from the start when at the end
    play = { order, at, timer: 0 };
    $('stage').classList.add('playing');
    $('stage').style.setProperty('--play-ms', `${PLAY_MS + 400}ms`);
    setPlayButton(true);
    ahead();
    stepPlay();
    mdHit('play');
  }
  function stopPlay() {
    if (!play) return;
    clearTimeout(play.timer);
    play = null;
    $('stage').classList.remove('playing');
    setPlayButton(false);
  }
  function ahead() {
    const list = tl.spot.views[tl.v];
    for (let j = 1; j <= 8; j++) { const i = play.order[play.at + j]; if (i != null) preload(list[i].th); }
  }
  async function stepPlay() {
    if (!play || !tl) return;
    const me = play, list = tl.spot.views[tl.v];
    if (++me.at >= me.order.length) { stopPlay(); return; }
    const i = me.order[me.at];
    await preload(list[i].th);   // never a blank frame: wait for the photo
    if (play !== me || !tl) return;
    tl.k = i;
    renderTl();
    ahead();
    me.timer = setTimeout(stepPlay, PLAY_MS);
  }
  $('st-play').addEventListener('click', () => (play ? stopPlay() : startPlay()));
  $('st-share').addEventListener('click', async () => {
    const url = location.href, title = `${$('st-name').textContent} · Once`;
    if (navigator.share) { try { await navigator.share({ title, url }); } catch (e) { /* closed */ } return; }
    try { await navigator.clipboard.writeText(url); toast(t('copied'), 2000); } catch (e) { /* no clipboard */ }
  });
  // on a phone the photo follows the finger: a swipe left is later, right is earlier
  let swipeX = null, swipeY = null;
  $('st-photo').addEventListener('touchstart', (e) => { swipeX = e.touches[0].clientX; swipeY = e.touches[0].clientY; }, { passive: true });
  $('st-photo').addEventListener('touchend', (e) => {
    if (swipeX == null || !tl) return;
    const dx = e.changedTouches[0].clientX - swipeX, dy = e.changedTouches[0].clientY - swipeY;
    swipeX = null;
    if (Math.abs(dx) > 40 && Math.abs(dx) > Math.abs(dy)) tlGo(tl.k + (dx < 0 ? 1 : -1));
  });

  /* ---------- search ---------- */
  let sel = -1, results = [];
  async function search(q) {
    const f = fold(q.trim());
    if (f.length < 2) { $('hits').hidden = true; results = []; return; }
    await loadPlaces();
    const cityHits = cities.filter((c) => fold(c.name).includes(f)).map((c) => ({ kind: 'city', name: c.name, sub: t('photos', c.n), c, score: fold(c.name).startsWith(f) ? 0 : 1 }));
    // the timeline cities with no old-style page (the world's): found by either name, opened where their places are
    const tlHits = tlIndex.filter((c) => !bySlug(c.slug) && [c.name, c.en].some((n) => n && fold(n).includes(f)))
      .map((c) => ({ kind: 'tlcity', name: tlName(c), sub: t('photos', c.n), c, score: [c.name, c.en].some((n) => n && fold(n) === f) ? -2 : [c.name, c.en].some((n) => n && fold(n).startsWith(f)) ? 0 : 1 }));
    const placeHits = (places || []).filter((p) => !tlCells.has(p.c) && fold(p.n).includes(f))   // a timeline city answers with its landmarks.map((p) => ({ kind: 'place', name: p.n, sub: (bySlug(p.c) || {}).name || '', p, score: fold(p.n).startsWith(f) ? 2 : 3 }));
    const lmHits = [...tlPlaces.entries()].flatMap(([c, list]) => list.filter((x) => fold(x.tr).includes(f) || fold(x.en).includes(f))
      .map((x) => ({ kind: 'lm', name: x[lang] || x.tr, sub: `${cityName(c)} · ${t('photos', x.n)}`, c, x, score: fold(x[lang] || x.tr).startsWith(f) ? -1 : 0.5 })));
    results = [...lmHits, ...cityHits, ...tlHits, ...placeHits].sort((a, b) => a.score - b.score).slice(0, 8);
    sel = -1;
    $('hits').innerHTML = results.map((r, k) => `<li role="option" data-k="${k}"><span>${esc(r.name)}</span><small>${esc(r.sub)}</small></li>`).join('');
    $('hits').hidden = !results.length;
  }
  async function choose(r) {
    $('hits').hidden = true;
    $('q').blur();
    if (!r) return;
    if (r.kind === 'lm') { await fly(r.x.lat, r.x.lon, 15); await openLandmark(r.c, r.x.id); return; }
    if (r.kind === 'tlcity') { await fly(r.c.lat, r.c.lon, 14.5); mdHit('search'); return; }
    if (r.kind === 'city') { const at = oldCenter(await cityData(r.c.slug), r.c); await fly(at.lat, at.lon, 13); await openCity(r.c.slug); return; }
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
    $('v-title').textContent = OTHER_SCRIPT.test(p.name || '') ? (p.place || (c && c.name) || pretty(p.name)) : pretty(p.name);
    const when = p.dec === 'today' ? `${t('today')} · ${p.y}` : p.y ? String(p.y) : t('around', p.dec);
    $('v-meta').textContent = [when, p.place, c && c.name].filter(Boolean).join(' · ');
    $('v-desc').textContent = p.desc && p.desc !== p.name ? p.desc : '';
    $('v-credit').innerHTML = credit(p);
    $('v-map').hidden = !('lat' in p);
    $('v-today').hidden = !('lat' in p) || p.dec === 'today';
    $('v-walk').hidden = !('lat' in p) || p.dec === 'today' || x.lm;
    $('compare').hidden = true;
    $('viewer').querySelector('figure').hidden = false;
    $('viewer').hidden = false;
    mdHit('photo');
  }
  // some archives put a web address where the photographer's name goes: that is no name
  // and some store it already escaped ("Sebah &amp; Joaillier")
  const unent = (x) => String(x || '').replace(/&amp;/g, '&').replace(/&quot;/g, '"').replace(/&#39;/g, "'");
  const byline = (by) => { by = unent(by).replace(/^(.{3,}?)\1$/, '$1').trim(); return by0(by); };
  const by0 = (by) => (!by || /^unknown( author| photographer)?$|^anonymous$|^anonim$/i.test(by) || /https?:|www\.|\.(gov|org|com)\b/i.test(by) ? t('unknownBy') : by);
  const licName = (l) => (lang === 'tr' && /^public domain$/i.test(l || '') ? 'Kamu malı' : l);
  const credit = (p) => `${esc(t('by'))}: ${esc(byline(p.by))} · ${esc(licName(p.lic))} · <a href="${esc(p.src)}" target="_blank" rel="noopener">${esc(t('on'))}</a>`;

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
  async function viewerToday() {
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
  $('v-today').addEventListener('click', viewerToday);
  $('c-strip').addEventListener('click', (e) => { const b = e.target.closest('button[data-i]'); if (b) showNow(+b.dataset.i); });
  $('c-back').addEventListener('click', () => { $('compare').hidden = true; $('viewer').querySelector('figure').hidden = false; });
  $('grid').addEventListener('click', (e) => {
    const b = e.target.closest('button[data-k]');
    if (!b) return;
    if (view && view.lm) lmTimeline(filtered()[+b.dataset.k]); else openViewer(+b.dataset.k);
  });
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
    if (tl && $('viewer').hidden) {
      if (e.target.closest && e.target.closest('input')) return;
      if (e.key === 'ArrowRight') tlGo(tl.k + 1);
      if (e.key === 'ArrowLeft') tlGo(tl.k - 1);
      if (e.key === ' ') { e.preventDefault(); if (play) stopPlay(); else startPlay(); }
      if (e.key === 'Escape') { if (play) stopPlay(); else leaveStage(); }
      return;
    }
    if (wall && $('viewer').hidden) { if (e.key === 'Escape') leaveWall(); return; }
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
  const caption = (x) => (x.lm ? (looksRaw(pretty(x.p.name)) ? '' : pretty(x.p.name)) : null) ?? x.p.place ?? (CAMERA_NAME.test(pretty(x.p.name)) ? ''   // "IMG_2041" says nothing: the year alone
    : GENERIC.test(pretty(x.p.name)) || OTHER_SCRIPT.test(x.p.name || '') ? ((bySlug(x.slug) || {}).name || pretty(x.p.name)) : pretty(x.p.name));
  function stopsOf(slug, data) {
    const stops = [];
    data.forEach((p, i) => {
      if (!('lat' in p) || p.pano) return;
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
  $('v-walk').addEventListener('click', () => { const x = filtered()[vk]; if (x && 'lat' in x.p) startWalk(x.slug, x.p, x.i); });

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
  }
  document.querySelectorAll('[data-lang]').forEach((b) => b.addEventListener('click', () => {
    lang = b.dataset.lang; store.set('once-lang', lang); applyLang();
    // an open panel was written in the old language: open it again from the address
    if (!$('panel').hidden) {
      const c = location.hash.match(/^#c=([\w-]+)/), at = location.hash.match(/^#at=(-?[\d.]+),(-?[\d.]+)/);
      if (c) openCity(c[1]); else if (at) openAround(+at[1], +at[2]);
    }
  }));

  // the browser's back and forward buttons, and an address changed by hand
  window.addEventListener('popstate', () => {
    closeTl();
    if (!/^#l=/.test(location.hash)) closeWall();
    if (location.hash) { route(); return; }
    if (!$('panel').hidden) { $('panel').hidden = true; view = null; }
    focusAt(null);
  });

  // shared links: #c=istanbul or #at=41.0086,28.9802
  async function route() {
    const h = location.hash.slice(1);
    const c = h.match(/^c=([a-z0-9-]+)$/);
    const at = h.match(/^at=(-?[\d.]+),(-?[\d.]+)$/);
    const w = h.match(/^w=([a-z0-9-]+)@(-?[\d.]+),(-?[\d.]+)$/);
    const sp = h.match(/^s=([a-z0-9-]+)[/]([0-9_]+)[/](-?[0-9]+_-?[0-9]+)$/);
    const lmk = h.match(/^l=([a-z0-9-]+)[/](Q[0-9]+)(?:[/](\d+))?$/);
    if (lmk && tlPlaces.has(lmk[1])) {
      const x = tlPlaces.get(lmk[1]).find((l) => l.id === lmk[2]);
      if (x) {
        if (!wall || wall.id !== x.id) { fly(x.lat, x.lon, 15); await openLandmark(lmk[1], x.id, true); }
        if (lmk[3] != null && wall && wall.items[+lmk[3]]) wallPhoto(+lmk[3], true);
        return;
      }
    }
    if (sp && tlCells.has(sp[1])) {
      const cell = tlCells.get(sp[1]).find((x) => x[0] === sp[3]);
      if (cell) { await fly(cell[1], cell[2], 16); await openSpot(sp[1], sp[2], sp[3], true); return; }
    }
    if (w && bySlug(w[1])) { await startWalk(w[1], { lat: +w[2], lon: +w[3] }); return; }
    if (c && bySlug(c[1])) { const x = bySlug(c[1]), at = oldCenter(await cityData(x.slug), x); await fly(at.lat, at.lon, 13); await openCity(x.slug); }
    else if (at) { await fly(+at[1], +at[2], 15); await openAround(+at[1], +at[2]); }
  }

  applyLang();
  loadData();
  window.__once = { map, get view() { return view; }, get walk() { return walk; }, openAround, openCity, startWalk };
})();
