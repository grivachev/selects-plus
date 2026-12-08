// Selects add-on (installed by install.sh). Makes Selects and the Timeline page feel like one app:
//  1. Hover a photo + Space = big preview (← → step, Space / Esc / click closes).
//  2. Favourites shared with the Timeline: ☆ on every photo, F on a hovered photo, ★ shown in the preview.
//  3. A "Timeline" section in the left rail, showing the Timeline page inside Selects.
//  4. A tidier rail: Search hidden (it's also top-right), Models / Updates / Theme folded under "More".
//  5. Fix for Selects' Models page, whose layout has no styles (sidebar filled the screen, page looked black).
//  6. Fix for Selects' Dupes page: pictures from libraries other than the active one now show.
// Favourites live in the Timeline server (127.0.0.1:8766), the single source for both apps.
(() => {
  if (window.__selectsAddon) return; window.__selectsAddon = true;
  const TL = 'http://127.0.0.1:8766';
  const THUMB = /\/api\/(?:thumb|preview|editor\/result)\/([0-9a-f]{64})/;   // editor/result = Review's big photo
  const shaOf = img => (img.getAttribute('src') || '').match(THUMB)?.[1];
  // Calibrate uses F itself; Videos are videos (the Timeline and exports handle photos only)
  const skipPage = () => /^\/(calibrate|videos)/.test(location.pathname);
  const typing = t => t && (t.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName));

  // 6. Fix for Selects' Dupes page: it compares every library, but Selects only serves pictures from
  //    the active one, so photos from other libraries showed as a grey "files" box. The Timeline server
  //    serves pictures from any library: fill in the missing thumbnails, and retry broken ones there.
  const LIBIMG = (kind, sha) => `${TL}/libimg/${kind}/${sha}`;
  const realFetch = window.fetch;
  window.fetch = async function (input, init) {
    const res = await realFetch.apply(this, arguments);
    const url = typeof input === 'string' ? input : input?.url || '';
    if (!/\/api\/dedup\/report(\?|$)/.test(url) || !res.ok) return res;
    try {
      const data = await res.clone().json();
      (data?.result?.groups || []).forEach(g => g.members.forEach(m => {
        if (!m.thumb_url && /^[0-9a-f]{64}$/.test(m.sha256 || '')) m.thumb_url = LIBIMG('thumbs', m.sha256);
      }));
      return new Response(JSON.stringify(data), { status: res.status, statusText: res.statusText, headers: res.headers });
    } catch (e) { return res; }
  };
  document.addEventListener('error', e => {   // e.g. the Dupes zoom viewer asking Selects for another library's preview
    const img = e.target;
    if (!(img instanceof HTMLImageElement)) return;
    const src = img.getAttribute('src') || '', m = src.match(/\/api\/(thumb|preview)\/([0-9a-f]{64})/);
    if (!m || img.dataset.zzRetry === src) return;   // retry each failed address once
    img.dataset.zzRetry = src;   // after Selects' own onError, which would otherwise put its address back
    setTimeout(() => { if ((img.getAttribute('src') || '').includes(m[2])) img.src = LIBIMG(m[1] === 'thumb' ? 'thumbs' : 'previews', m[2]); });
  }, true);

  const css = document.createElement('style');
  css.textContent = `
  .zz-star{position:absolute;right:6px;top:4px;z-index:3;font:20px/1 -apple-system,sans-serif;color:#fff;text-shadow:0 0 3px #000,0 0 1px #000;
    opacity:0;cursor:pointer;padding:2px;transition:opacity .1s;user-select:none}
  .zz-host:hover .zz-star{opacity:.8} .zz-star.on{opacity:1!important;color:#ffcc33}
  .zz-star.zz-big{opacity:1;top:auto;bottom:10px;right:10px;font:600 13px/1 -apple-system,sans-serif;padding:7px 11px;border-radius:15px;
    background:rgba(0,0,0,.55);text-shadow:none;backdrop-filter:blur(4px)} .zz-star.zz-big:hover{background:rgba(0,0,0,.75)}
  .app-shell{display:grid;grid-template-columns:var(--rail-w,80px) 1fr;height:100vh;overflow:hidden}
  .app-shell>.app-main{overflow:auto;min-width:0;height:100vh}
  nav.rail a.rail-item[href="/search"]{display:none}
  nav.rail :is(#zz-more,a.rail-item[href="/models"],a.rail-item[href="/updates"],.theme-toggle){order:1}   /* group sits last, below Library */
  nav.rail:not(.zz-more-open) :is(a.rail-item[href="/models"],a.rail-item[href="/updates"],.theme-toggle){display:none}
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
    if (!tlUp) { alert('Favourites need the selects-plus Timeline server. Start it with the "Selects" app or ./launch.sh selects'); return; }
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
    if (skipPage()) { document.querySelectorAll('.zz-star').forEach(x => x.remove()); return; }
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
      st.dataset.sha = sha; st.classList.toggle('zz-big', img.offsetWidth >= 300);   // big photo (Review): always-visible button
    }
    paintStars();
  }
  function paintStars() {
    for (const st of document.querySelectorAll('.zz-star')) {
      const on = favs.has(st.dataset.sha), big = st.classList.contains('zz-big');
      st.classList.toggle('on', on); st.textContent = big ? (on ? '★ Favourite' : '☆ Favourite · F') : (on ? '★' : '☆');
    }
  }
  let pending = 0;
  // setTimeout, not requestAnimationFrame: rAF pauses in background tabs, which left photos without stars
  new MutationObserver(() => { if (!pending) pending = setTimeout(() => { pending = 0; decorate(); tidyRail(); }, 60); })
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
  function bigPhoto() {   // the main photo on pages that show one large photo (Review)
    return [...document.querySelectorAll('img')].find(i => shaOf(i) && i.offsetWidth >= 300 && i.offsetParent && !i.closest('#zz-ov'));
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
    if (skipPage()) return;
    if (e.key === ' ' && !e.repeat) {
      const img = hovered(); if (!img) return;
      e.preventDefault(); e.stopImmediatePropagation(); open(img);
    } else if (e.key === 'f' || e.key === 'F') {
      const img = hovered() || (tlOpen() ? null : bigPhoto()); if (!img) return;   // in Review, F = the photo on screen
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
  // Fold Models / Updates / Theme under one "More" button (open state remembered).
  let userOpen = null, lastPath = location.pathname;
  function tidyRail() {
    if (location.pathname !== lastPath) { lastPath = location.pathname; userOpen = null; }
    const rail = document.querySelector('nav.rail'); if (!rail) return;
    const first = rail.querySelector('a.rail-item[href="/models"]') || rail.querySelector('a.rail-item[href="/updates"]');
    let more = rail.querySelector('#zz-more');
    if (!more && first) {
      more = document.createElement('button'); more.id = 'zz-more'; more.type = 'button'; more.className = 'rail-item';
      more.addEventListener('click', () => {
        userOpen = !rail.classList.contains('zz-more-open'); localStorage.setItem('zz-more', userOpen ? '1' : '0'); tidyRail();
      });
      first.before(more);
    }
    if (!more) return;
    const here = ['/models', '/updates'].includes(location.pathname);   // keep the current page's item visible
    const open = userOpen ?? (here || localStorage.getItem('zz-more') === '1');   // a click wins until you change page
    rail.classList.toggle('zz-more-open', open);
    const label = open ? 'Less' : 'More';
    if (more.dataset.label !== label) {
      more.dataset.label = label; more.title = open ? 'Hide Models, Updates and Theme' : 'Models, Updates and Theme';
      more.innerHTML = `<span class="icon" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">${open ? '<path d="M6 15l6-6 6 6"/>' : '<circle cx="5" cy="12" r="1"/><circle cx="12" cy="12" r="1"/><circle cx="19" cy="12" r="1"/>'}</svg></span>${label}`;
    }
  }
  let wasOn = null;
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
    if (wasOn && !on) loadFavs();   // coming back from the Timeline: pick up stars set there
    wasOn = on; tidyRail();
  }
  for (const m of ['pushState', 'replaceState']) {
    const orig = history[m]; history[m] = function () { const r = orig.apply(this, arguments); setTimeout(sync); return r; };
  }
  addEventListener('popstate', () => setTimeout(sync)); addEventListener('hashchange', () => setTimeout(sync));
  addEventListener('resize', sync);
  addEventListener('focus', loadFavs); document.addEventListener('visibilitychange', () => { if (!document.hidden) loadFavs(); });
  new MutationObserver(() => { if (!document.getElementById('zz-tl-link')) railLink(); })
    .observe(document.body, { childList: true, subtree: true });

  loadFavs(); decorate(); sync();
})();
