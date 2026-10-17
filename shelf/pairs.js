// Once, then and now: the drag-across comparisons, the cards that turn to today, and the EN/TR switch.
(() => {
  const store = { get: (k) => { try { return localStorage.getItem(k); } catch (e) { return null; } },
                  set: (k, v) => { try { localStorage.setItem(k, v); } catch (e) {} } };

  // language: shared with the map ('once-lang')
  const setLang = (lang) => {
    document.documentElement.lang = lang;
    document.querySelectorAll('[data-en]').forEach((el) => { el.textContent = el.dataset[lang] || el.dataset.en; });
    document.querySelectorAll('.lang button').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.lang === lang)));
  };
  const saved = store.get('once-lang') || ((navigator.language || '').toLowerCase().startsWith('tr') ? 'tr' : 'en');
  setLang(saved);
  document.querySelectorAll('.lang button').forEach((b) => b.addEventListener('click', () => { store.set('once-lang', b.dataset.lang); setLang(b.dataset.lang); }));

  // comparisons: the range input drives --cut; the year labels fade when the line covers them
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  document.querySelectorAll('.cmp').forEach((c) => {
    const r = c.querySelector('input'), l = c.querySelector('.yr.l'), rt = c.querySelector('.yr.r');
    const set = (v) => {
      c.style.setProperty('--cut', v + '%');
      l.style.opacity = v < 12 ? 0 : 1;
      rt.style.opacity = v > 88 ? 0 : 1;
    };
    r.addEventListener('input', () => { c.dataset.touched = 1; set(+r.value); });
    set(+r.value);
    // the big one opens with the old photo whole, then slides to the middle once, to show it moves
    if (c.classList.contains('big') && !reduce) {
      set(100); r.value = 100;
      const img = c.querySelector('.then');
      const go = () => setTimeout(() => {
        if (c.dataset.touched) return;
        const t0 = performance.now(), dur = 1600;
        const step = (now) => {
          if (c.dataset.touched) return;
          const k = Math.min(1, (now - t0) / dur), e = 1 - Math.pow(1 - k, 3);
          const v = 100 - 50 * e;
          r.value = v; set(v);
          if (k < 1) requestAnimationFrame(step);
        };
        requestAnimationFrame(step);
      }, 700);
      img.complete ? go() : img.addEventListener('load', go, { once: true });
    }
  });

  // cards: on a touch screen there is no hover, so each card turns to today while it sits in the middle of the screen
  if (matchMedia('(hover: none)').matches && 'IntersectionObserver' in window) {
    const io = new IntersectionObserver((es) => es.forEach((e) => e.target.classList.toggle('now', e.isIntersecting)),
      { rootMargin: '-40% 0px -40% 0px' });
    document.querySelectorAll('.card').forEach((c) => io.observe(c));
  }
})();
