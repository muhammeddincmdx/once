/* Once: sign-in, adding a photo, the visitor gallery. Everything a visitor wrote is put on the page with textContent. */
(function () {
  var CLIENT = '165533946517-ko8us98rmihhdncaqvk6mtvqbntg5b1v.apps.googleusercontent.com', FLAG = 'once.acct';
  function el(tag, cls, text) { var n = document.createElement(tag); if (cls) n.className = cls; if (text != null) n.textContent = text; return n; }
  function $(id) { return document.getElementById(id); }
  function flag(v) { try { if (v) localStorage.setItem(FLAG, '1'); else localStorage.removeItem(FLAG); } catch (e) {} }
  function hasFlag() { try { return !!localStorage.getItem(FLAG); } catch (e) { return false; } }
  function api(path, method, body) {
    var opt = { method: method || 'GET', credentials: 'same-origin', headers: {} };
    if (body !== undefined) { opt.headers['Content-Type'] = 'application/json'; opt.body = JSON.stringify(body); }
    return fetch(path, opt).then(function (r) { return r.json().catch(function () { return {}; }).then(function (d) { d.__status = r.status; return d; }); });
  }
  function googleButton(host) {
    function render() {
      window.google.accounts.id.initialize({ client_id: CLIENT, callback: function (res) {
        api('/api/login', 'POST', { credential: res.credential }).then(function (d) {
          if (d.__status === 200) { flag(true); location.reload(); } else host.append(el('p', 'msg bad', 'Sign-in did not work. Please try again.'));
        });
      } });
      window.google.accounts.id.renderButton(host, { theme: 'filled_black', size: 'large', text: 'signin_with', shape: 'pill' });
    }
    if (window.google && window.google.accounts) return render();
    var s = document.createElement('script'); s.src = 'https://accounts.google.com/gsi/client'; s.async = true; s.onload = render;
    s.onerror = function () { host.append(el('p', 'msg bad', 'Google sign-in could not load.')); };
    document.head.append(s);
  }

  // ---- /add/
  function addPage(root) {
    var me = hasFlag() ? api('/api/mine') : Promise.resolve({ __status: 401 });
    me.then(function (d) {
      root.textContent = '';
      if (d.__status !== 200) {
        flag(false);
        var b = el('div', 'box');
        b.append(el('p', '', 'Sign in with Google to add a photo. Once keeps only your Google account number and the name on the account, never your email. Every photo is checked by a person before it appears.'));
        var g = el('div'); g.style.marginTop = '12px'; b.append(g); root.append(b); googleButton(g);
        return;
      }
      form(root, d);
      mine(root, d);
    });
  }

  function form(root, info) {
    var f = el('form', 'box'); f.noValidate = true;
    function lab(text, node) { var l = el('label'); l.append(text, node); return l; }
    var file = el('input'); file.type = 'file'; file.accept = 'image/jpeg,image/png,image/webp'; file.id = 'file';
    var prev = el('img'); prev.id = 'preview'; prev.alt = 'Preview of your photo';
    var title = el('input'); title.type = 'text'; title.maxLength = 100; title.placeholder = 'e.g. Market square after the rain';
    var year = el('input'); year.type = 'text'; year.maxLength = 5; year.placeholder = '1968 or 1960s';
    var placeQ = el('input'); placeQ.type = 'text'; placeQ.maxLength = 100; placeQ.placeholder = 'City or place, e.g. Konya, Türkiye';
    var find = el('button', 'btn ghost', 'Find on map'); find.type = 'button'; find.style.marginTop = '8px';
    var hits = el('ul', 'hits'); hits.hidden = true;
    var picked = el('p', 'picked'); picked.hidden = true;
    var place = { name: '', lat: null, lon: null };
    function search() {
      var q = placeQ.value.trim(); if (q.length < 2) return; find.disabled = true; hits.textContent = '';
      fetch('https://nominatim.openstreetmap.org/search?format=json&limit=5&q=' + encodeURIComponent(q)).then(function (r) { return r.json(); }).then(function (list) {
        find.disabled = false; hits.hidden = !list.length;
        if (!list.length) { picked.hidden = false; picked.style.color = '#e58a7a'; picked.textContent = 'No place found. Try the city and country.'; return; }
        picked.hidden = true;
        list.forEach(function (p) { var li = el('li'), b = el('button', '', p.display_name); b.type = 'button';
          b.addEventListener('click', function () { place = { name: p.display_name, lat: parseFloat(p.lat), lon: parseFloat(p.lon) }; hits.hidden = true; picked.hidden = false; picked.style.color = ''; picked.textContent = 'Location set: ' + p.display_name; });
          li.append(b); hits.append(li); });
      }).catch(function () { find.disabled = false; picked.hidden = false; picked.textContent = 'The place search is not reachable right now.'; });
    }
    find.addEventListener('click', search);
    placeQ.addEventListener('keydown', function (e) { if (e.key === 'Enter') { e.preventDefault(); search(); } });
    var lic = el('select'); ['CC BY-SA 4.0', 'CC BY 4.0', 'CC0 1.0'].forEach(function (x) { var o = el('option', '', x); o.value = x; lic.append(o); });
    var descr = el('textarea'); descr.maxLength = 400; descr.placeholder = 'What is in the photo? Who took it? (optional)';
    var rights = el('input'); rights.type = 'checkbox';
    var rl = el('label', 'check'); rl.append(rights, 'This photo is mine (I took it, or I own the rights) and I allow Once to show it publicly under the licence above, with my name as the credit.');
    var go = el('button', 'btn', 'Send for review'); go.type = 'submit';
    var msg = el('p', 'msg'); msg.setAttribute('aria-live', 'polite');
    f.append(lab('Photo (JPEG, PNG or WebP)', file), prev, lab('Title', title));
    var r2 = el('div', 'row2'); r2.append(lab('Year or decade', year), lab('Licence', lic)); f.append(r2);
    var pl = lab('Where was it taken?', placeQ); pl.append(find, hits, picked); f.append(pl, lab('Description', descr), rl, go, msg);
    file.addEventListener('change', function () { var x = file.files[0]; if (!x) return; prev.src = URL.createObjectURL(x); prev.style.display = 'block'; });

    function shrink(img, max, q) { var s = Math.min(1, max / Math.max(img.naturalWidth, img.naturalHeight)); var c = document.createElement('canvas');
      c.width = Math.round(img.naturalWidth * s); c.height = Math.round(img.naturalHeight * s); c.getContext('2d').drawImage(img, 0, 0, c.width, c.height);
      return { w: c.width, h: c.height, b64: c.toDataURL('image/jpeg', q).split(',')[1] }; }
    f.addEventListener('submit', function (e) {
      e.preventDefault(); msg.className = 'msg'; msg.textContent = '';
      function bad(t) { msg.className = 'msg bad'; msg.textContent = t; }
      if (!file.files[0]) return bad('Choose a photo first.');
      if (title.value.trim().length < 3) return bad('Give the photo a title.');
      if (!/^((1[89]|20)\d\d|(1[89]|20)\d0s)$/.test(year.value.trim())) return bad('Year must look like 1968 or 1960s.');
      if (place.lat == null) return bad('Search the place and pick it from the list.');
      if (!rights.checked) return bad('Please confirm the photo is yours to share.');
      go.disabled = true; msg.textContent = 'Preparing the photo...';
      var img = new Image();
      img.onload = function () {
        var big, tries = [[1600, .82], [1600, .7], [1280, .7], [1024, .65]];
        for (var i = 0; i < tries.length; i++) { big = shrink(img, tries[i][0], tries[i][1]); if (big.b64.length <= 880000) break; }
        if (big.b64.length > 880000) { go.disabled = false; return bad('This photo is too large even after shrinking. Try a smaller one.'); }
        if (big.w < 300 || big.h < 200) { go.disabled = false; return bad('The photo is too small (at least 300 x 200 pixels).'); }
        var th = shrink(img, 420, .7);
        msg.textContent = 'Sending...';
        api('/api/upload', 'POST', { image: big.b64, thumb: th.b64, w: big.w, h: big.h, title: title.value, year: year.value.trim(), place: place.name, lat: place.lat, lon: place.lon, descr: descr.value, license: lic.value, rights: rights.checked })
          .then(function (d) { go.disabled = false; if (d.id) { msg.className = 'msg ok'; msg.textContent = 'Thank you. Your photo is waiting for review and will appear once it is approved.'; setTimeout(function () { location.reload(); }, 1800); } else bad(d.error || 'Could not send the photo.'); });
      };
      img.onerror = function () { go.disabled = false; bad('That file could not be read as a photo.'); };
      img.src = prev.src;
    });
    root.append(f);
  }

  function mine(root, info) {
    root.append(el('h2', '', 'Your photos'));
    if (!info.photos.length) root.append(el('p', 'lead', 'Nothing yet. Photos you send show up here with their status.'));
    var ul = el('ul', 'mine');
    info.photos.forEach(function (p) {
      var li = el('li'), left = el('div'); left.append(el('b', '', p.title), el('br'), el('small', '', p.place + ' · ' + p.year));
      if (p.status === 'rejected' && p.reason) left.append(el('br'), el('small', '', 'Reason: ' + p.reason));
      var right = el('div'); right.style.cssText = 'display:flex;gap:12px;align-items:center';
      right.append(el('span', 'tag ' + p.status, p.status === 'pending' ? 'waiting for review' : p.status));
      var del = el('button', 'link', 'Delete'); del.type = 'button';
      del.addEventListener('click', function () { if (!del.dataset.s) { del.dataset.s = 1; del.textContent = 'Tap again'; return; } api('/api/mine?id=' + p.id, 'DELETE').then(function () { li.remove(); }); });
      right.append(del); li.append(left, right); ul.append(li);
    });
    root.append(ul);
    var acct = el('div'); acct.style.cssText = 'margin-top:28px;display:flex;gap:18px;flex-wrap:wrap;font-size:13px';
    var out = el('button', 'link', 'Sign out'); out.type = 'button'; out.addEventListener('click', function () { api('/api/logout', 'POST', {}).then(function () { flag(false); location.reload(); }); });
    var dl = el('button', 'link', 'Delete my account and photos'); dl.type = 'button';
    dl.addEventListener('click', function () { if (!dl.dataset.s) { dl.dataset.s = 1; dl.textContent = 'Tap again to delete everything'; return; } api('/api/mine', 'POST', { action: 'delete-account' }).then(function () { flag(false); location.href = '/'; }); });
    acct.append(out, dl); root.append(acct);
  }

  // ---- /people/
  function gallery(root) {
    var dlg = el('dialog'); var form = el('form'); form.method = 'dialog'; var x = el('button', 'btn ghost', 'Close'); form.append(x);
    var big = el('img'), cap = el('div', 'cap'); dlg.append(form, big, cap); document.body.append(dlg);
    var gal = el('div', 'gal'), more = el('button', 'btn ghost', 'Show more'), last = null;
    more.type = 'button'; more.style.marginTop = '12px'; more.hidden = true;
    function open(p) {
      big.src = '/api/photo?id=' + p.id; big.alt = p.title; cap.textContent = '';
      var h = el('h3', '', p.title); var meta = el('p', '', p.place + ' · ' + p.year);
      cap.append(h, meta); if (p.descr) cap.append(el('p', '', p.descr));
      var c = el('p', '', 'Photo by ' + p.author + ' · licence ' + p.license + ' · '); var m = el('a', '', 'Open this place on the map'); m.href = '/#at=' + p.lat + ',' + p.lon; c.append(m); cap.append(c);
      if (dlg.showModal) dlg.showModal(); else dlg.setAttribute('open', '');
    }
    function load() {
      api('/api/photos' + (last ? '?before=' + encodeURIComponent(last) : '')).then(function (d) {
        var ps = d.photos || [];
        if (!ps.length && !last) { root.append(el('p', 'lead', 'No visitor photos yet. Be the first: add one from your own collection.')); return; }
        ps.forEach(function (p) { var a = el('a'); a.href = '#'; var im = el('img'); im.src = '/api/photo?id=' + p.id + '&t=1'; im.alt = p.title; im.loading = 'lazy'; im.width = 420; im.height = Math.round(420 * p.h / p.w);
          var s = el('small'); s.append(el('b', '', p.title), p.place + ' · ' + p.year); a.append(im, s); a.addEventListener('click', function (e) { e.preventDefault(); open(p); }); gal.append(a); last = p.created; });
        more.hidden = ps.length < 48;
      });
    }
    more.addEventListener('click', load);
    root.append(gal, more); load();
  }

  var add = $('add'), people = $('people');
  if (add) addPage(add);
  if (people) gallery(people);
})();
