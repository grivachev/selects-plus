// Selects add-on (installed by install.sh). Makes Selects and the Timeline page feel like one app:
//  1. Hover a photo + Space = big preview (← → step, Space / Esc / click closes).
//  2. Favourites shared with the Timeline: ☆ on every photo, F on a hovered photo, ★ shown in the preview.
//  3. A "Timeline" section in the left rail, showing the Timeline page inside Selects.
// Favourites live in the Timeline server (127.0.0.1:8766), the single source for both apps.
(() => {
  if (window.__selectsAddon) return; window.__selectsAddon = true;
  const TL = 'http://127.0.0.1:8766';
  const THUMB = /\/api\/(?:thumb|preview)\/([0-9a-f]{64})/;
  const shaOf = img => (img.getAttribute('src') || '').match(THUMB)?.[1];
  const typing = t => t && (t.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName));

  const css = document.createElement('style');
  css.textContent = `
  .zz-star{position:absolute;right:6px;top:4px;z-index:3;font:20px/1 -apple-system,sans-serif;color:#fff;text-shadow:0 0 3px #000,0 0 1px #000;
    opacity:0;cursor:pointer;padding:2px;transition:opacity .1s;user-select:none}
  .zz-host:hover .zz-star{opacity:.8} .zz-star.on{opacity:1!important;color:#ffcc33}
  #zz-ov{position:fixed;inset:0;z-index:2147483646;background:rgba(0,0,0,.92);display:flex;flex-direction:column;align-items:center;justify-content:center;cursor:zoom-out}
  #zz-ov img{max-width:94vw;max-height:88vh;object-fit:contain;border-radius:4px}
  #zz-ov .cap{margin-top:10px;color:#bbb;font:13px -apple-system,Helvetica,sans-serif} #zz-ov .cap b{color:#ffcc33}
  #zz-tl{position:fixed;top:0;height:100vh;border:0;z-index:50;background:#141414;display:none}`;
  document.head.appendChild(css);

  // ---------- favourites (shared with the Timeline) ----------
  let favs = new Set(), tlUp = false;
  async function loadFavs() {
    try { const r = await fetch(TL + '/favs'); favs = new Set(await r.json()); tlUp = true; paintStars(); }
    catch (e) { tlUp = false; }
  }
  async function toggleFav(sha) {
    if (!tlUp) await loadFavs();
    if (!tlUp) { alert('Favourites need the Timeline running — open it from Alfred ("Photo Timeline").'); return; }
    const on = !favs.has(sha); on ? favs.add(sha) : favs.delete(sha); paintStars(); caption();
    try {
      const r = await fetch(`${TL}/fav/${sha}`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ on }) });
      if (!r.ok) throw 0;
    } catch (e) { on ? favs.delete(sha) : favs.add(sha); paintStars(); caption(); alert('Could not save the favourite.'); }
  }
  function tileOf(img) {        // the largest close ancestor that wraps only this one photo (the tile)
    let host = img.parentElement, el = host?.parentElement;
    for (let i = 0; el && i < 2; i++, el = el.parentElement) {
      if ([...el.querySelectorAll('img')].filter(shaOf).length !== 1 || el.offsetWidth > img.offsetWidth * 1.3) break;
      host = el;
    }
    return host;
  }
  function decorate() {
    if (location.pathname.startsWith('/calibrate')) return;
    for (const img of document.querySelectorAll('img')) {
      const sha = shaOf(img); if (!sha || img.closest('#zz-ov') || img.offsetWidth < 60) continue;
      const host = tileOf(img); if (!host) continue;
      let st = host.querySelector(':scope > .zz-star');
      if (st && st.dataset.sha === sha) continue;
      if (!st) {
        if (getComputedStyle(host).position === 'static') host.style.position = 'relative';
        host.classList.add('zz-host');
        st = document.createElement('span'); st.className = 'zz-star'; st.title = 'Favourite (F) — shared with the Timeline';
        st.addEventListener('click', e => { e.preventDefault(); e.stopPropagation(); toggleFav(st.dataset.sha); }, true);
        for (const t of ['mousedown', 'pointerdown', 'dblclick']) st.addEventListener(t, e => e.stopPropagation(), true);
        host.appendChild(st);
      }
      st.dataset.sha = sha;
    }
    paintStars();
  }
  function paintStars() {
    for (const st of document.querySelectorAll('.zz-star')) {
      const on = favs.has(st.dataset.sha); st.classList.toggle('on', on); st.textContent = on ? '★' : '☆';
    }
  }
  let pending = 0;
  new MutationObserver(() => { if (!pending) pending = requestAnimationFrame(() => { pending = 0; decorate(); }); })
    .observe(document.body, { childList: true, subtree: true, attributes: true, attributeFilter: ['src'] });

  // ---------- hover + Space preview ----------
  let mx = -1, my = -1, ov = null, list = [], idx = 0;
  addEventListener('mousemove', e => { mx = e.clientX; my = e.clientY; }, { passive: true });
  const thumbs = () => [...document.querySelectorAll('img')].filter(i => shaOf(i) && i.offsetParent && !i.closest('#zz-ov'));
  function hovered() {
    if (mx < 0 || tlOpen()) return null;
    for (const el of document.elementsFromPoint(mx, my)) {
      if (el.closest?.('#zz-ov')) return null;
      if (el.tagName === 'IMG' && shaOf(el)) return el;
      const inner = el.querySelectorAll ? [...el.querySelectorAll('img')].filter(shaOf) : [];
      if (inner.length === 1) return inner[0];
      if (inner.length > 1) return null;
    }
    return null;
  }
  function caption() {
    if (!ov) return; const sha = shaOf(list[idx]);
    ov.cap.innerHTML = `${favs.has(sha) ? '<b>★ favourite</b> · ' : ''}${idx + 1} / ${list.length} · F favourite · ← → next · Space or Esc close`;
  }
  function show() {
    const img = list[idx], sha = shaOf(img);
    ov.big.src = img.currentSrc || img.src;
    const hi = new Image(); hi.onload = () => { if (ov && shaOf(list[idx]) === sha) ov.big.src = hi.src; };
    hi.src = '/api/preview/' + sha; caption(); img.scrollIntoView({ block: 'nearest' });
  }
  function open(img) {
    list = thumbs(); idx = Math.max(0, list.indexOf(img));
    ov = document.createElement('div'); ov.id = 'zz-ov';
    ov.big = document.createElement('img'); ov.cap = document.createElement('div'); ov.cap.className = 'cap';
    ov.append(ov.big, ov.cap); ov.onclick = close; document.body.appendChild(ov); show();
  }
  function close() { ov?.remove(); ov = null; }

  addEventListener('keydown', e => {
    if (ov) {
      e.preventDefault(); e.stopImmediatePropagation();
      if (e.key === ' ' || e.key === 'Escape') close();
      else if (e.key === 'ArrowRight' && idx < list.length - 1) { idx++; show(); }
      else if (e.key === 'ArrowLeft' && idx > 0) { idx--; show(); }
      else if (e.key === 'f' || e.key === 'F') toggleFav(shaOf(list[idx]));
      return;
    }
    if (e.metaKey || e.ctrlKey || e.altKey || typing(e.target)) return;
    if (e.key === ' ' && !e.repeat) {
      const img = hovered(); if (!img) return;
      e.preventDefault(); e.stopImmediatePropagation(); open(img);
    } else if ((e.key === 'f' || e.key === 'F') && !location.pathname.startsWith('/calibrate')) {
      const img = hovered(); if (!img) return;
      e.preventDefault(); e.stopImmediatePropagation(); toggleFav(shaOf(img));
    }
  }, true);
  addEventListener('keyup', e => { if (e.key === ' ' && (ov || hovered())) { e.preventDefault(); e.stopImmediatePropagation(); } }, true);

  // ---------- Timeline section in the left rail ----------
  let frame = null;
  const tlOpen = () => location.hash === '#timeline';   // a hash, so Selects keeps rendering its own page and rail
  function railLink() {
    const rail = document.querySelector('nav.rail'); if (!rail || rail.querySelector('#zz-tl-link')) return;
    const a = document.createElement('a'); a.id = 'zz-tl-link'; a.className = 'rail-item'; a.href = '#timeline';
    a.title = 'Timeline — every photo in time order, by stop';
    a.innerHTML = '<span class="icon" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></svg></span>Timeline';
    a.addEventListener('click', e => { e.preventDefault(); if (!tlOpen()) history.pushState(history.state, '', location.pathname + location.search + '#timeline'); sync(); });
    const curated = rail.querySelector('a[href="/curated"]');
    curated ? curated.after(a) : rail.prepend(a);
  }
  function sync() {
    railLink();
    const on = tlOpen(), link = document.getElementById('zz-tl-link');
    if (on && !frame) { frame = document.createElement('iframe'); frame.id = 'zz-tl'; frame.src = TL + '/'; document.body.appendChild(frame); }
    if (frame) {
      const rail = document.querySelector('nav.rail'), left = rail ? rail.getBoundingClientRect().right : 80;
      frame.style.left = left + 'px'; frame.style.width = `calc(100vw - ${left}px)`;
      const was = frame.style.display === 'block'; frame.style.display = on ? 'block' : 'none';
      if (on && !was) { frame.contentWindow?.postMessage('tl-refresh', TL); frame.focus(); }
    }
    if (!on && document.title === 'Timeline · Selects') document.title = 'Selects';
    if (on) { document.querySelectorAll('nav.rail .rail-item.is-active').forEach(x => x !== link && x.classList.remove('is-active')); document.title = 'Timeline · Selects'; }
    link?.classList.toggle('is-active', on);
    if (!on) loadFavs();   // coming back from the Timeline: pick up stars set there
  }
  for (const m of ['pushState', 'replaceState']) {
    const orig = history[m]; history[m] = function () { const r = orig.apply(this, arguments); setTimeout(sync); return r; };
  }
  addEventListener('popstate', () => setTimeout(sync)); addEventListener('hashchange', () => setTimeout(sync));
  addEventListener('resize', sync);
  addEventListener('focus', loadFavs);
  new MutationObserver(() => { if (!document.getElementById('zz-tl-link')) railLink(); if (tlOpen()) sync(); })
    .observe(document.body, { childList: true, subtree: true });

  loadFavs(); decorate(); sync();
})();
