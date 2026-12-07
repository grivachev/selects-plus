// Selects add-on: hover a photo and press Space for a big preview (like Quick Look).
// Space / Esc / click closes it; ← → step through the photos on the page. Clicking a tile still selects it as before.
(() => {
  if (window.__hoverPreview) return; window.__hoverPreview = true;
  const THUMB = /\/api\/thumb\/([0-9a-f]{64})/;
  let mx = -1, my = -1, ov = null, list = [], idx = 0;
  addEventListener('mousemove', e => { mx = e.clientX; my = e.clientY; }, { passive: true });

  const shaOf = img => (img.getAttribute('src') || '').match(THUMB)?.[1];
  const thumbs = () => [...document.querySelectorAll('img')].filter(i => shaOf(i) && i.offsetParent);
  function hovered() {
    if (mx < 0) return null;
    for (const el of document.elementsFromPoint(mx, my)) {
      if (el.tagName === 'IMG' && shaOf(el)) return el;
      const inner = el.querySelectorAll ? [...el.querySelectorAll('img')].filter(shaOf) : [];
      if (inner.length === 1) return inner[0];   // a tile wrapping one photo
      if (inner.length > 1) return null;         // a whole grid: not a single photo
    }
    return null;
  }
  const typing = t => t && (t.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName));

  function show() {
    const img = list[idx], sha = shaOf(img);
    ov.big.src = img.currentSrc || img.src;                 // thumbnail first, instant
    const hi = new Image(); hi.onload = () => { if (shaOf(list[idx]) === sha) ov.big.src = hi.src; };
    hi.src = '/api/preview/' + sha;
    ov.cap.textContent = `${idx + 1} / ${list.length}  ·  Space or Esc to close  ·  ← → next`;
    img.scrollIntoView({ block: 'nearest' });
  }
  function open(img) {
    list = thumbs(); idx = Math.max(0, list.indexOf(img));
    ov = document.createElement('div');
    ov.style.cssText = 'position:fixed;inset:0;z-index:2147483647;background:rgba(0,0,0,.92);display:flex;flex-direction:column;align-items:center;justify-content:center;cursor:zoom-out';
    ov.big = document.createElement('img'); ov.big.style.cssText = 'max-width:94vw;max-height:88vh;object-fit:contain;border-radius:4px';
    ov.cap = document.createElement('div'); ov.cap.style.cssText = 'margin-top:10px;color:#bbb;font:13px -apple-system,Helvetica,sans-serif';
    ov.append(ov.big, ov.cap); ov.onclick = close; document.body.appendChild(ov); show();
  }
  function close() { ov?.remove(); ov = null; }

  addEventListener('keydown', e => {
    if (ov) {                                   // while open, keys act only on the preview
      e.preventDefault(); e.stopImmediatePropagation();
      if (e.key === ' ' || e.key === 'Escape') close();
      else if (e.key === 'ArrowRight' && idx < list.length - 1) { idx++; show(); }
      else if (e.key === 'ArrowLeft' && idx > 0) { idx--; show(); }
      return;
    }
    if (e.key !== ' ' || e.repeat || e.metaKey || e.ctrlKey || e.altKey || typing(e.target)) return;
    const img = hovered(); if (!img) return;    // not over a photo: Space keeps its normal job
    e.preventDefault(); e.stopImmediatePropagation(); open(img);
  }, true);
  addEventListener('keyup', e => { if (e.key === ' ' && (ov || hovered())) { e.preventDefault(); e.stopImmediatePropagation(); } }, true);
})();
