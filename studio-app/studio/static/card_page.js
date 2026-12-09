// Card editor (IA v3, build session 10, cut 10.1). A full-screen layer opened from Scenes ("Make a card"): Studio.cardEditor.open({beat}).
// State lives in this file only while editing; the server (card_api.py) validates, renders the PNG with the SAME text engine as Render (cards.py) and saves styles (queued for Drive).
// The canvas below draws the document with the same rules as cards.render(): frame-pixel geometry, per-character advances (no kerning), greedy wrap, auto-fit steps of 4 %.
(window.__off = window.__off || {})['card'] && window.__off['card'].forEach(f => f());
const __mine = window.__off['card'] = [];
const on = (t, ev, fn, o) => { t.addEventListener(ev, fn, o); __mine.push(() => t.removeEventListener(ev, fn, o)); };
const Studio = window.Studio = window.Studio || {}, VS = window.VS;
const {esc, base, fileURL, stripFence, typingIn, download} = window.EditorKit;
const toast = (kind, title, text, o) => Studio.toast && Studio.toast(Object.assign({kind, title, text: text || ''}, o || {}));
const online = () => !(Studio.conn && Studio.conn.state !== 'connected');
const reduced = () => VS && VS.reduced && VS.reduced();
const {clamp, hhmm} = window.EditorKit;
const info = (t, d) => VS.infoBtn(t, d).replace('<button ', '<button data-vs-offline-ok ');

async function call(a) {
  try {
    const r = await Promise.race([(window.Studio && Studio.guard ? Studio.guard('card', x => server.act(x), a) : server.act(a)), new Promise((_, rej) => setTimeout(() => rej(new Error('timeout')), 30000))]);
    if (!r || typeof r !== 'object') throw new Error('not delivered');
    Studio.ok && Studio.ok('card'); return r;
  } catch (e) { Studio.fail && Studio.fail('card'); return {ok: false, error: 'The server did not answer. Nothing was changed.', offline: true}; }
}

// ------------------------------------------------------------------ fonts and the text engine (mirror of cards.py: width_of / wrap / layout_text)
const ICONSVG = {close: '<path d="M6.5 6.5l11 11M17.5 6.5l-11 11"/>', back: '<path d="M15 6l-6 6 6 6"/>', eye: '<path d="M3 12s3.5-6 9-6 9 6 9 6-3.5 6-9 6-9-6-9-6z"/><circle cx="12" cy="12" r="2.6"/>', eyeoff: '<path d="M3 12s3.5-6 9-6 9 6 9 6-3.5 6-9 6-9-6-9-6z"/><path d="M4 4l16 16"/>', lock: '<rect x="6" y="11" width="12" height="8" rx="2"/><path d="M9 11V8a3 3 0 0 1 6 0v3"/>', unlock: '<rect x="6" y="11" width="12" height="8" rx="2"/><path d="M9 11V8a3 3 0 0 1 5.6-1.5"/>',
  text: '<path d="M6 7V5.5h12V7M12 5.5V18.5M9.5 18.5h5"/>', image: '<rect x="4.5" y="5.5" width="15" height="13" rx="2"/><circle cx="9" cy="10" r="1.4"/><path d="M5 17l4.5-4.5 3 3 2.5-2.5 4 4"/>', shape: '<rect x="5" y="5" width="9" height="9" rx="1.5"/><circle cx="15" cy="15" r="4.5"/>', rule: '<path d="M4 12h16"/>', icon: '<path d="M12 4.5l2.2 5 5.3.5-4 3.6 1.2 5.2-4.7-2.8-4.7 2.8 1.2-5.2-4-3.6 5.3-.5z"/>', frame: '<path d="M5 9V5h4M15 5h4v4M19 15v4h-4M9 19H5v-4"/>', grid: '<path d="M4.5 9h15M4.5 15h15M9 4.5v15M15 4.5v15"/>',
  plus: '<path d="M12 5v14M5 12h14"/>', minus: '<path d="M5 12h14"/>', undo: '<path d="M9 7L5 11l4 4M5 11h8a5 5 0 0 1 0 10h-2"/>', redo: '<path d="M15 7l4 4-4 4M19 11h-8a5 5 0 0 0 0 10h2"/>', copy: '<rect x="8.5" y="8.5" width="10" height="11" rx="2"/><path d="M15.5 8.5V6.5a2 2 0 0 0-2-2h-7a2 2 0 0 0-2 2v8a2 2 0 0 0 2 2h2"/>', play: '<path d="M8 5.5v13l10.5-6.5z"/>', warn: '<path d="M12 4.5l8 14H4z"/><path d="M12 10v4M12 16.4v.1"/>', ok: '<circle cx="12" cy="12" r="8.5"/><path d="M8.5 12.2l2.4 2.4 4.6-4.9"/>', down: '<path d="M6 10l6 6 6-6"/>', up: '<path d="M6 14l6-6 6 6"/>',
  film: '<rect x="4.5" y="5.5" width="15" height="13" rx="2"/><path d="M9 5.5v13M15 5.5v13"/>', shield: '<path d="M12 4l7 3v5c0 4-3 7-7 8-4-1-7-4-7-8V7z"/>', download: '<path d="M12 4.5v11M7.5 11l4.5 4.5 4.5-4.5M5 19h14"/>', json: '<path d="M9 5H7.5A1.5 1.5 0 0 0 6 6.5v3A2 2 0 0 1 4.5 12 2 2 0 0 1 6 14v3.5A1.5 1.5 0 0 0 7.5 19H9M15 5h1.5A1.5 1.5 0 0 1 18 6.5v3a2 2 0 0 0 1.5 2.5A2 2 0 0 0 18 14v3.5a1.5 1.5 0 0 1-1.5 1.5H15"/>'};
const ic = (k, s) => `<svg class="cd-ic" width="${s || 16}" height="${s || 16}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${ICONSVG[k] || ''}</svg>`;

const FACE = {}, advs = {}, mets = {};
let fontsReady = null;
function loadFonts(fonts) {
  if (fontsReady) return fontsReady;
  fontsReady = Promise.all(fonts.map(async f => {
    const ff = new FontFace('CardInter-' + f.face, `url(${fileURL(f.path)})`); await ff.load(); document.fonts.add(ff); FACE[f.face] = f.label;
  })).then(() => true, () => { fontsReady = null; return false; });
  return fontsReady;
}
const scratch = document.createElement('canvas').getContext('2d');
function adv(face, ch) { const k = face + ch; if (!(k in advs)) { scratch.font = `1000px "CardInter-${face}"`; scratch.fontKerning = 'none'; advs[k] = scratch.measureText(ch).width / 1000; } return advs[k]; }
function met(face) { if (!mets[face]) { scratch.font = `1000px "CardInter-${face}"`; const m = scratch.measureText('x'); mets[face] = [m.fontBoundingBoxAscent / 1000, m.fontBoundingBoxDescent / 1000]; } return mets[face]; }
const widthOf = (face, s, size, track) => { let w = 0; for (const c of s) w += adv(face, c) * size + track * size / 100; return s ? w - track * size / 100 : 0; };
function wrap(face, text, size, track, boxW) {
  const lines = [];
  for (const para of text.split('\n')) { let cur = ''; for (const word of para.split(' ')) { const t = cur ? cur + ' ' + word : word; if (cur && widthOf(face, t, size, track) > boxW) { lines.push(cur); cur = word; } else cur = t; } lines.push(cur); }
  return lines;
}
function layoutText(L, W, H) {
  const unit = Math.min(W, H) / 1080; let size = L.size * unit; const txt = L.upper ? L.text.toUpperCase() : L.text, bw = L.w / 100 * W, bh = L.h / 100 * H; let lines;
  for (;;) {
    lines = wrap(L.face, txt, size, L.track, bw);
    const fits = lines.length * size * L.line <= bh + 0.5 && Math.max(0, ...lines.map(s => widthOf(L.face, s, size, L.track))) <= bw + 0.5;
    if (!L.fit || fits || size <= 8 * unit) break; size *= 0.96;
  }
  const [a, d] = met(L.face); return {size, lines, lh: size * L.line, asc: a * size, desc: d * size};
}
function animAt(doc, t) { const a = doc.animation; if (t == null || a.in === 'none' || a.ms <= 0) return [1, 0]; const p = clamp(t * 1000 / a.ms, 0, 1), e = p * p * (3 - 2 * p); return a.in === 'fade' ? [e, 0] : [e, (1 - e) * 4]; }

// Draws the document at frame-pixel geometry (the caller has scaled ctx). imgs = {media id: HTMLImageElement | null}.
function drawDoc(ctx, doc, W, H, o) {
  o = o || {}; const unit = Math.min(W, H) / 1080, [alpha, dy] = animAt(doc, o.t), bg = doc.layers[0], icons = o.icons || {};
  ctx.save(); ctx.fillStyle = bg.fill; ctx.fillRect(0, 0, W, H); ctx.fontKerning = 'none';
  if (bg.border_color && bg.border_w > 0) { const ins = bg.inset / 100 * Math.min(W, H), lw = Math.max(1, Math.round(bg.border_w * unit)); ctx.strokeStyle = bg.border_color; ctx.lineWidth = lw; ctx.strokeRect(ins + lw / 2, ins + lw / 2, W - 2 * ins - lw, H - 2 * ins - lw); }
  for (const L of doc.layers.slice(1)) {
    if (L.hidden || L.opacity <= 0) continue;
    const cx = L.x / 100 * W, cy = (L.y + dy) / 100 * H; ctx.save(); ctx.globalAlpha = L.opacity / 100 * alpha;
    if (L.type === 'text') {
      const t = layoutText(L, W, H), bw = L.w / 100 * W, top = cy - t.lines.length * t.lh / 2;
      for (const pass of L.shadow ? ['shadow', 'main'] : ['main']) {
        const off = pass === 'shadow' ? t.size * 0.05 : 0; ctx.fillStyle = pass === 'shadow' ? 'rgba(0,0,0,.45)' : L.color; ctx.font = `${t.size}px "CardInter-${L.face}"`; ctx.textBaseline = 'alphabetic';
        t.lines.forEach((line, i) => {
          let x = L.align === 'left' ? cx - bw / 2 : L.align === 'right' ? cx + bw / 2 - widthOf(L.face, line, t.size, L.track) : cx - widthOf(L.face, line, t.size, L.track) / 2; const y = top + i * t.lh + t.lh / 2 + (t.asc - t.desc) / 2;
          for (const ch of line) { if (ch !== ' ') ctx.fillText(ch, x + off, y + off); x += adv(L.face, ch) * t.size + L.track * t.size / 100; }
        });
      }
    } else if (L.type === 'shape') {
      const bw = L.w / 100 * W, bh = L.h / 100 * H, sw = L.stroke ? L.stroke_w * unit : 0;
      const path = i => { const x0 = cx - bw / 2 + i, y0 = cy - bh / 2 + i, w = bw - 2 * i, h = bh - 2 * i; ctx.beginPath(); if (L.shape === 'ellipse') ctx.ellipse(cx, cy, Math.max(w / 2, 0.1), Math.max(h / 2, 0.1), 0, 0, Math.PI * 2); else { const r = L.shape === 'rect' ? Math.min(L.radius * unit, bw / 2, bh / 2) : 0; if (r > 0) ctx.roundRect(x0, y0, w, h, Math.max(r - i, 0)); else ctx.rect(x0, y0, w, h); } };
      if (L.fill) { path(0); ctx.fillStyle = L.fill; ctx.fill(); } if (sw > 0) { path(sw / 2); ctx.strokeStyle = L.stroke; ctx.lineWidth = sw; ctx.stroke(); }   // the outline lies INSIDE the box, as the Python renderer draws it
    } else if (L.type === 'icon') {
      const sz = L.size * unit, x0 = cx - sz / 2, y0 = cy - sz / 2, p = q => [x0 + q[0] / 100 * sz, y0 + q[1] / 100 * sz]; ctx.fillStyle = L.color; ctx.strokeStyle = L.color;
      for (const it of ((icons[L.icon] || {}).items || [])) {
        if (it.poly) { ctx.beginPath(); it.poly.forEach((q, i) => { const [a, b] = p(q); i ? ctx.lineTo(a, b) : ctx.moveTo(a, b); }); ctx.closePath(); ctx.fill(); }
        else if (it.circle) { const [a, b] = p(it.circle); ctx.beginPath(); ctx.arc(a, b, it.circle[2] / 100 * sz, 0, Math.PI * 2); ctx.fill(); }
        else if (it.ring) { const [a, b] = p(it.ring), w = Math.max(1, it.ring[3] / 100 * sz), r = it.ring[2] / 100 * sz; ctx.lineWidth = w; ctx.beginPath(); ctx.arc(a, b, r - w / 2, 0, Math.PI * 2); ctx.stroke(); }
      }
    } else if (L.type === 'image') {
      const bw = L.w / 100 * W, bh = L.h / 100 * H, im = (o.imgs || {})[L.media_id]; ctx.beginPath(); ctx.rect(cx - bw / 2, cy - bh / 2, bw, bh); ctx.clip();
      if (im && im.naturalWidth) { const k = L.fit === 'cover' ? Math.max(bw / im.naturalWidth, bh / im.naturalHeight) : Math.min(bw / im.naturalWidth, bh / im.naturalHeight), w = im.naturalWidth * k, h = im.naturalHeight * k; ctx.drawImage(im, cx - w / 2, cy - h / 2, w, h); }
      else { ctx.fillStyle = '#3c3a36'; ctx.fillRect(cx - bw / 2, cy - bh / 2, bw, bh); ctx.strokeStyle = '#6e6860'; ctx.lineWidth = 2; for (let k = -bh; k < bw; k += 24) { ctx.beginPath(); ctx.moveTo(cx - bw / 2 + k, cy + bh / 2); ctx.lineTo(cx - bw / 2 + k + bh, cy - bh / 2); ctx.stroke(); } }
    }
    ctx.restore();
  }
  ctx.restore();
}

// ------------------------------------------------------------------ document helpers
const TYPE_LABEL = {background: 'Background', text: 'Text', image: 'Image', shape: 'Shape', icon: 'Icon'};
const clone = x => JSON.parse(JSON.stringify(x));
const nid = doc => { let n = 1; const ids = new Set(doc.layers.map(l => l.id)); while (ids.has('l' + n)) n++; return 'l' + n; };
const NEWL = {
  text: {type: 'text', name: 'Text', text: 'New text', face: 'bold', size: 60, color: '#ebe6dd', align: 'center', line: 1.15, track: 0, upper: false, shadow: false, fit: true, x: 50, y: 50, w: 70, h: 16, opacity: 100, hidden: false, locked: false},
  shape: {type: 'shape', name: 'Shape', shape: 'rect', fill: '#d08a5c', stroke: null, stroke_w: 2, radius: 0, x: 50, y: 50, w: 30, h: 14, opacity: 100, hidden: false, locked: false},
  rule: {type: 'shape', name: 'Rule line', shape: 'rule', fill: '#d08a5c', stroke: null, stroke_w: 2, radius: 0, x: 50, y: 58, w: 14, h: 0.5, opacity: 100, hidden: false, locked: false},
  icon: {type: 'icon', name: 'Icon', icon: 'star', color: '#d08a5c', size: 90, x: 50, y: 50, opacity: 100, hidden: false, locked: false},
  image: {type: 'image', name: 'Image', media_id: '', x: 50, y: 50, w: 40, h: 40, fit: 'cover', opacity: 100, hidden: false, locked: false},
};
// box of a layer in percent of the frame: [cx, cy, w, h]
function boxOf(L, W, H) { if (L.type === 'icon') { const u = Math.min(W, H) / 1080; return [L.x, L.y, L.size * u / W * 100, L.size * u / H * 100]; } if (L.type === 'background') return [50, 50, 100, 100]; return [L.x, L.y, L.w, L.h]; }
function setBox(L, W, H, b) { L.x = +b[0].toFixed(2); L.y = +b[1].toFixed(2); if (L.type === 'icon') { const u = Math.min(W, H) / 1080; L.size = clamp(Math.round(b[2] / 100 * W / u), 8, 600); } else if (L.type !== 'background') { L.w = clamp(+b[2].toFixed(2), 0.2, 200); L.h = clamp(+b[3].toFixed(2), 0.1, 200); } }
const labelOf = L => L.name || (L.type === 'text' ? (L.text || 'Text').slice(0, 24) : TYPE_LABEL[L.type]);
const lum = h => { const c = [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16) / 255).map(v => v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4); return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]; };
function hsl2hex(h, s, l) { s /= 100; l /= 100; const k = n => (n + h / 30) % 12, a = s * Math.min(l, 1 - l), f = n => l - a * Math.max(-1, Math.min(k(n) - 3, Math.min(9 - k(n), 1))); return '#' + [f(0), f(8), f(4)].map(v => Math.round(v * 255).toString(16).padStart(2, '0')).join(''); }
function hex2hsl(hx) { const r = parseInt(hx.slice(1, 3), 16) / 255, g = parseInt(hx.slice(3, 5), 16) / 255, b = parseInt(hx.slice(5, 7), 16) / 255, mx = Math.max(r, g, b), mn = Math.min(r, g, b), l = (mx + mn) / 2; let h = 0, s = 0; if (mx !== mn) { const d = mx - mn; s = l > 0.5 ? d / (2 - mx - mn) : d / (mx + mn); h = mx === r ? (g - b) / d + (g < b ? 6 : 0) : mx === g ? (b - r) / d + 2 : (r - g) / d + 4; h *= 60; } return [Math.round(h), Math.round(s * 100), Math.round(l * 100)]; }
const normHex = s => { s = String(s || '').trim(); if (/^[0-9a-f]{3}$|^[0-9a-f]{6}$/i.test(s)) s = '#' + s; if (!/^#([0-9a-f]{3}|[0-9a-f]{6})$/i.test(s)) return null; s = s.toLowerCase(); return s.length === 4 ? '#' + [...s.slice(1)].map(c => c + c).join('') : s; };

// ------------------------------------------------------------------ editor state
let E = null;       // null = closed
let dlg = null, rootEl = null, onKey = null;
const $ = s => rootEl && rootEl.querySelector(s), $$ = s => rootEl ? [...rootEl.querySelectorAll(s)] : [];
const selL = () => E && E.doc.layers.find(l => l.id === E.sel);
const dirty = () => E && E.json() !== E.baseline;
const snapshot = () => JSON.stringify(E.doc);

function chip(state, why) { E.chip = {state, why, t: Date.now() / 1000}; const c = $('#cd-chip'); if (!c) return; const T = {clean: 'No changes yet', edited: 'Edited, draft not saved', saving: 'Saving draft…', saved: 'Draft saved ' + hhmm(), error: 'Not saved: ' + (why || 'the draft could not be written'), used: 'Used on beat ' + E.beat + ' · ' + hhmm()}; c.dataset.s = state; c.querySelector('span').textContent = T[state] || ''; const r = $('#cd-retry'); if (r) r.hidden = state !== 'error'; }
let chkT = null, draftT = null, draftBusy = false;
function commit(label, o) {
  o = o || {}; const before = E.cur; if (before === snapshot()) return;
  E.undo.push(before); if (E.undo.length > 100) E.undo.shift(); E.redo = []; E.cur = snapshot(); E.hist.unshift({label, json: E.cur, t: Date.now() / 1000}); E.hist.length = Math.min(E.hist.length, 40);
  afterChange(o);
}
function afterChange(o) {
  o = o || {}; chip('edited'); drawCanvas(); if (!o.keepPanel) drawLayers(); if (!o.keepPanel) drawPanel(); drawBar(); drawJson(o.fromJson);
  clearTimeout(chkT); chkT = setTimeout(runCheck, 350); clearTimeout(draftT); draftT = setTimeout(saveDraft, 1100);
}
async function runCheck() { if (!E) return; const r = await call({op: 'check', doc: E.doc}); if (!E || !r.ok) return; E.warn = r.warnings || []; drawWarn(); }
async function saveDraft() {
  if (!E || draftBusy || E.styleEdit) return; if (!dirty()) { return; } draftBusy = true; chip('saving'); Studio.save && Studio.save('saving');
  const r = await call({op: 'draft', beat: E.beat, doc: E.doc}); draftBusy = false; if (!E) return;
  if (r.ok === false) { chip('error', (r.error || '').replace(/^Not saved:\s*/i, '').split('. ')[0].slice(0, 80)); Studio.save && Studio.save('error', saveDraft, 'draft', 'Not saved'); } else { chip('saved'); E.pending = r.pending || 0; Studio.save && Studio.save('saved'); }
}
function undo() { if (!E || !E.undo.length) return; E.redo.push(E.cur); E.cur = E.undo.pop(); E.doc = JSON.parse(E.cur); if (!selL()) E.sel = E.doc.layers[E.doc.layers.length - 1].id; afterChange(); }
function redo() { if (!E || !E.redo.length) return; E.undo.push(E.cur); E.cur = E.redo.pop(); E.doc = JSON.parse(E.cur); if (!selL()) E.sel = E.doc.layers[E.doc.layers.length - 1].id; afterChange(); }
function restoreHist(i) { const h = E.hist[i]; if (!h) return; E.doc = JSON.parse(h.json); if (!selL()) E.sel = E.doc.layers[E.doc.layers.length - 1].id; commit('Restored "' + h.label + '"'); }

// ------------------------------------------------------------------ canvas
function drawCanvas(o) {
  const cv = $('#cd-cv'); if (!cv || !E || !fontsReady) return; const {w: W, h: H} = E.frame, rect = cv.getBoundingClientRect(), dpr = window.devicePixelRatio || 1;
  const cw = Math.max(2, Math.round(rect.width * dpr)); if (cv.width !== cw || cv.height !== Math.round(cw * H / W)) { cv.width = cw; cv.height = Math.round(cw * H / W); }
  const ctx = cv.getContext('2d'); ctx.setTransform(cv.width / W, 0, 0, cv.width / W, 0, 0); drawDoc(ctx, E.doc, W, H, {t: o && o.t, imgs: E.imgs, icons: E.icons}); drawSel();
}
function ensureImgs() { if (!E) return; const have = E.imgs; for (const L of E.doc.layers) if (L.type === 'image' && L.media_id && !(L.media_id in have)) { have[L.media_id] = null; const m = E.media.find(x => x.id === L.media_id); if (!m) continue; const im = new Image(); im.onload = () => { have[L.media_id] = im; drawCanvas(); }; im.src = fileURL(m.full || m.path); } }
function drawSel() {
  const box = $('#cd-sel'), L = selL(); if (!box) return; if (!L || L.type === 'background' || L.hidden) { box.hidden = true; return; }
  const [cx, cy, w, h] = boxOf(L, E.frame.w, E.frame.h); box.hidden = false; Object.assign(box.style, {left: (cx - w / 2) + '%', top: (cy - h / 2) + '%', width: w + '%', height: h + '%'}); box.dataset.locked = L.locked ? '1' : '';
  const g = $('#cd-guides'); if (g && !E.drag) g.innerHTML = '';
}
function drawZones() { const z = $('#cd-zones'); if (!z) return; z.hidden = !E.zones; z.innerHTML = E.zones ? E.safe.map(s => `<div class="cd-zone" style="left:${s.x}%;top:${s.y}%;width:${s.w}%;height:${s.h}%"><span>${esc(s.name)}</span></div>`).join('') : ''; }
function stagePt(e) { const r = $('#cd-stage').getBoundingClientRect(); return [(e.clientX - r.left) / r.width * 100, (e.clientY - r.top) / r.height * 100, r]; }
function pickAt(px, py) { const {w: W, h: H} = E.frame; for (let i = E.doc.layers.length - 1; i >= 1; i--) { const L = E.doc.layers[i]; if (L.hidden) continue; const [cx, cy, w, h] = boxOf(L, W, H); if (Math.abs(px - cx) <= w / 2 && Math.abs(py - cy) <= h / 2) return L; } return E.doc.layers[0]; }
function snapVal(v, edges, guides, axis) {       // edges: candidate positions of the dragged box ([value]) -> best correction; collects guide lines
  let best = null; const thr = 1.2, cand = [50, 0, 100]; if (E.grid) for (let g = 5; g < 100; g += 5) cand.push(g);
  for (const e of edges) for (const c of cand) { const d = c - e; if (Math.abs(d) <= thr && (best === null || Math.abs(d) < Math.abs(best.d))) best = {d, c}; }
  if (best) { guides.push({axis, at: best.c}); return v + best.d; } return v;
}
function guidesHtml(gs) { return gs.map(g => g.axis === 'x' ? `<i class="cd-gl cd-gl--v" style="left:${g.at}%"></i>` : `<i class="cd-gl cd-gl--h" style="top:${g.at}%"></i>`).join(''); }
function onDown(e) {
  if (!E || e.button > 0) return; const stage = $('#cd-stage'); const hd = e.target.closest('[data-h]'); const [px, py] = stagePt(e); stage.focus({preventScroll: true});
  let L = selL(); if (!hd) { const S0 = L && L.type !== 'background' && !L.hidden ? boxOf(L, E.frame.w, E.frame.h) : null; L = S0 && Math.abs(px - S0[0]) <= S0[2] / 2 && Math.abs(py - S0[1]) <= S0[3] / 2 ? L : pickAt(px, py); if (L.id !== E.sel) { E.sel = L.id; drawLayers(); drawPanel(); drawSel(); } }
  if (!L || L.type === 'background') return; if (L.locked) { toast('info', 'This layer is locked', 'Unlock it in the layers list to move it.', {key: 'cd-lock'}); return; }
  e.preventDefault(); stage.setPointerCapture(e.pointerId); E.drag = {mode: hd ? 'resize' : 'move', h: hd && hd.dataset.h, px, py, start: boxOf(L, E.frame.w, E.frame.h), before: snapshot(), id: L.id, moved: false};
}
function onMove(e) {
  const d = E && E.drag; if (!d) return; const [px, py] = stagePt(e), L = selL(), {w: W, h: H} = E.frame, gs = []; let [cx, cy, w, h] = d.start; const dx = px - d.px, dy = py - d.py; if (Math.abs(dx) + Math.abs(dy) > 0.2) d.moved = true;
  if (d.mode === 'move') { cx = snapVal(cx + dx, [cx + dx - w / 2, cx + dx, cx + dx + w / 2], gs, 'x'); cy = snapVal(cy + dy, [cy + dy - h / 2, cy + dy, cy + dy + h / 2], gs, 'y'); }
  else { let l = cx - w / 2, r = cx + w / 2, t = cy - h / 2, b = cy + h / 2; if (d.h.includes('w')) l = snapVal(l + dx, [l + dx], gs, 'x'); if (d.h.includes('e')) r = snapVal(r + dx, [r + dx], gs, 'x'); if (d.h.includes('n')) t = snapVal(t + dy, [t + dy], gs, 'y'); if (d.h.includes('s')) b = snapVal(b + dy, [b + dy], gs, 'y'); if (r - l < 0.5) { if (d.h.includes('w')) l = r - 0.5; else r = l + 0.5; } if (b - t < 0.3) { if (d.h.includes('n')) t = b - 0.3; else b = t + 0.3; } cx = (l + r) / 2; cy = (t + b) / 2; w = r - l; h = b - t; }
  setBox(L, W, H, [cx, cy, w, h]); $('#cd-guides').innerHTML = guidesHtml(gs) + (gs.length ? `<b class="cd-gtip">${Math.round(cx)}% · ${Math.round(cy)}%</b>` : ''); drawCanvas(); if (!reduced() || true) syncFields();
}
function onUp(e) { const d = E && E.drag; if (!d) return; E.drag = null; $('#cd-guides').innerHTML = ''; try { $('#cd-stage').releasePointerCapture(e.pointerId); } catch (x) { } if (d.moved) { const now = snapshot(); E.doc = JSON.parse(d.before); E.cur = E.cur; E.doc = JSON.parse(now); E.undo.push(d.before); if (E.undo.length > 100) E.undo.shift(); E.redo = []; E.cur = now; E.hist.unshift({label: d.mode === 'move' ? 'Moved' : 'Resized', json: now, t: Date.now() / 1000}); afterChange({keepPanel: true}); syncFields(); } }
function nudge(dx, dy) { const L = selL(); if (!L || L.type === 'background') return; if (L.locked) { toast('info', 'This layer is locked', 'Unlock it first.', {key: 'cd-lock'}); return; } L.x = +clamp(L.x + dx, -50, 150).toFixed(2); L.y = +clamp(L.y + dy, -50, 150).toFixed(2); commit('Nudged'); }

// ------------------------------------------------------------------ layer operations
function addLayer(kind, extra) {
  if (E.doc.layers.length >= 40) { toast('error', 'At most 40 layers', 'Delete one first.'); return; }
  const L = Object.assign(clone(NEWL[kind]), extra || {}); L.id = nid(E.doc); E.doc.layers.push(L); E.sel = L.id; commit('Added ' + labelOf(L).toLowerCase()); focusField(kind === 'text' ? '#cd-f-text' : null);
}
function delLayer(id) { const i = E.doc.layers.findIndex(l => l.id === id); if (i < 1) { toast('info', 'The background stays', 'Change its colour instead.', {key: 'cd-bg'}); return; } const L = E.doc.layers[i]; E.doc.layers.splice(i, 1); E.sel = E.doc.layers[Math.min(i, E.doc.layers.length - 1)].id; commit('Deleted ' + labelOf(L).toLowerCase()); toast('ok', 'Layer deleted', 'Press Ctrl Z to bring it back.', {key: 'cd-del'}); }
function dupLayer(id) { const i = E.doc.layers.findIndex(l => l.id === id); if (i < 1) return; if (E.doc.layers.length >= 40) { toast('error', 'At most 40 layers', ''); return; } const L = clone(E.doc.layers[i]); L.id = nid(E.doc); L.x = +clamp(L.x + 2, -50, 150).toFixed(2); L.y = +clamp(L.y + 2, -50, 150).toFixed(2); L.name = (L.name || labelOf(L)) + ' copy'; E.doc.layers.splice(i + 1, 0, L); E.sel = L.id; commit('Duplicated'); }
function moveLayer(id, dir) { const a = E.doc.layers, i = a.findIndex(l => l.id === id), j = i + dir; if (i < 1 || j < 1 || j >= a.length) return; [a[i], a[j]] = [a[j], a[i]]; commit('Reordered'); const el = $(`.cd-lrow[data-id="${id}"]`); if (el) el.focus(); }
function align(how) {
  const L = selL(); if (!L || L.type === 'background' || L.locked) return; const [cx, cy, w, h] = boxOf(L, E.frame.w, E.frame.h);
  if (how === 'l') L.x = +(w / 2).toFixed(2); else if (how === 'c') L.x = 50; else if (how === 'r') L.x = +(100 - w / 2).toFixed(2); else if (how === 't') L.y = +(h / 2).toFixed(2); else if (how === 'm') L.y = 50; else if (how === 'b') L.y = +(100 - h / 2).toFixed(2); commit('Aligned');
}
function distribute() {
  const ls = E.doc.layers.slice(1).filter(l => !l.hidden && !l.locked); if (ls.length < 3) { toast('info', 'Distribute needs three layers', 'Add more layers, then try again.', {key: 'cd-dist'}); return; }
  const s = ls.slice().sort((a, b) => a.y - b.y), y0 = s[0].y, y1 = s[s.length - 1].y; s.forEach((l, i) => { l.y = +(y0 + (y1 - y0) * i / (s.length - 1)).toFixed(2); }); commit('Distributed vertically');
}
function focusField(sel) { if (!sel) return; setTimeout(() => { const f = $(sel); if (f) { f.focus(); if (f.select) f.select(); } }, 30); }

// ------------------------------------------------------------------ dialogs
function closeDlg(v) { if (!dlg) return; const d = dlg; dlg = null; document.removeEventListener('keydown', d.key, true); d.el.remove(); if (d.ret && d.ret.isConnected) d.ret.focus(); d.res(v); }
function openDlg(o) {
  closeDlg('cancel'); const ret = document.activeElement;
  return new Promise(res => {
    const el = document.createElement('div'); el.className = 'cd-over'; el.setAttribute('role', 'dialog'); el.setAttribute('aria-modal', 'true'); el.setAttribute('aria-labelledby', 'cd-dt');
    el.innerHTML = `<div class="cd-over__c"><h2 id="cd-dt">${esc(o.title)}</h2><p>${o.body || ''}</p>${o.extra || ''}<div class="cd-over__b">${o.buttons.map(([k, l, c]) => `<button class="vs-btn vs-btn--${c}" type="button" data-k="${k}">${esc(l)}</button>`).join('')}</div></div>`;
    (rootEl || document.body).appendChild(el);
    const key = e => { if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); closeDlg('cancel'); } else if (e.key === 'Enter' && e.target.matches('input') && o.enter) { e.preventDefault(); e.stopPropagation(); closeDlg({k: o.enter, v: el.querySelector('input') && el.querySelector('input').value}); } else if (e.key === 'Tab') { const f = [...el.querySelectorAll('button:not([disabled]),input')], i = f.indexOf(document.activeElement); e.preventDefault(); f[(i + (e.shiftKey ? f.length - 1 : 1) + f.length) % f.length].focus(); } e.stopPropagation(); };
    document.addEventListener('keydown', key, true); dlg = {el, key, res, ret};
    el.querySelectorAll('.cd-over__b button').forEach(b => b.onclick = () => closeDlg(o.input ? {k: b.dataset.k, v: (el.querySelector('input') || {}).value} : b.dataset.k));
    (el.querySelector('input') || el.querySelector(`[data-k="${o.first}"]`) || el.querySelector('button')).focus();
  });
}

// ------------------------------------------------------------------ drawing the page
function shell() {
  return `<header class="cd-top"><button class="vs-btn vs-btn--ghost" id="cd-back" type="button" data-vs-offline-ok>${ic('back', 16)}<span>Back to Scenes</span></button><h1 class="cd-title">Card editor <span>· beat <b id="cd-beatn"></b></span>${info('A card is a stack of layers: a background, then text, pictures, shapes and icons. Drag on the canvas or use the fields on the right. Done puts the card on this beat.', 'card-editor')}</h1>
    <span class="cd-chip" id="cd-chip" role="status" aria-live="polite" data-s="clean"><span>No changes yet</span></span><button class="vs-btn vs-btn--ghost vs-btn--sm" id="cd-retry" type="button" hidden>Retry</button><span class="cd-sp"></span>
    <button class="vs-btn vs-btn--secondary" id="cd-paste" type="button">${ic('json', 14)}<span>Paste JSON</span></button><button class="vs-btn vs-btn--primary" id="cd-done" type="button"><span>Done, use this card</span></button></header>
  <div class="cd-body"><aside class="cd-left col" aria-label="Layers and styles"><div class="vs-cap">Kit</div><div class="cd-kit" role="toolbar" aria-label="Add a layer">
      ${[['frame', 'Background', 'Select the background (colour and border)'], ['text', 'Text', 'Add a text layer'], ['image', 'Image', 'Add a picture from this video or the Library'], ['shape', 'Shape', 'Add a rectangle or ellipse'], ['rule', 'Rule line', 'Add a thin line'], ['icon', 'Icon', 'Add an icon']].map(([k, l, t]) => `<button class="cd-kb" type="button" data-kit="${k}" aria-label="${l}" data-vs-tip="${t}">${ic(k === 'frame' ? 'frame' : k, 18)}</button>`).join('')}<button class="cd-kb" type="button" id="cd-gridb" aria-pressed="false" aria-label="Snap grid" data-vs-tip="Show a snap grid (never drawn on the card)">${ic('grid', 18)}</button></div>
    <div class="cd-h"><span class="vs-cap">Layers</span>${info('The top of the list is the front. Drag rows, or use Alt Up / Alt Down, to change the order. The eye hides a layer, the lock stops it moving.', 'card-layers')}</div><div class="cd-layers" id="cd-layers" role="listbox" aria-label="Layers" aria-describedby="cd-lhelp"></div><p class="cd-sr" id="cd-lhelp">Up and Down select a layer. Alt Up and Alt Down move it in front or behind.</p>
    <div class="cd-h"><span class="vs-cap">Saved card styles</span>${info('A style is a whole card look you can use again in any video: layers, colours and animation (never a picture). Click one to use its look here. Your texts stay.', 'card-styles')}</div><div id="cd-styles"></div>
    <div class="cd-h"><span class="vs-cap">Palette from the look</span></div><div id="cd-pal" class="cd-pal"></div>
    <div class="cd-h"><span class="vs-cap">Starting points</span></div><div class="cd-starts" id="cd-starts"></div></aside>
  <main class="cd-mid col" aria-label="Canvas"><div class="cd-stagew" id="cd-stagew"><div class="cd-stage" id="cd-stage" tabindex="0" role="application" aria-label="Card canvas" aria-describedby="cd-chelp"><canvas id="cd-cv" aria-hidden="true"></canvas><div class="cd-gridov" id="cd-gridov" hidden></div><div class="cd-zones" id="cd-zones" hidden></div><div class="cd-guides" id="cd-guides"></div>
      <div class="cd-selbox" id="cd-sel" hidden>${['nw', 'n', 'ne', 'e', 'se', 's', 'sw', 'w'].map(h => `<i class="cd-h-${h}" data-h="${h}"></i>`).join('')}</div></div></div>
    <p class="cd-sr" id="cd-chelp">Press Tab to walk the layers. Arrow keys move the selected layer by 1 percent, with Shift by 5. Alt Up and Alt Down change the order. Delete removes it. Control D copies it.</p>
    <div class="cd-bar" id="cd-bar"></div><div class="cd-warn" id="cd-warn" role="status" aria-live="polite"></div>
    <div class="cd-h"><span class="vs-cap">Cards in this video</span>${info('The cards already on beats of this video. Click one to edit it (this card is kept as a draft). The plus copies the current card to the next beat that has nothing yet.', 'card-strip')}</div><div class="cd-strip" id="cd-strip"></div></main>
  <aside class="cd-right col" aria-label="Layer settings"><div class="cd-tabs" role="tablist" aria-label="Card settings">${[['layer', 'Layer'], ['json', 'JSON'], ['docs', 'Docs'], ['ai', 'Ask AI'], ['hist', 'History']].map(([k, l]) => `<button class="cd-tab" role="tab" type="button" id="cd-t-${k}" data-tab="${k}" aria-controls="cd-p-${k}">${l}</button>`).join('')}</div>
    <div class="cd-pane" id="cd-p-layer" role="tabpanel" aria-labelledby="cd-t-layer"></div><div class="cd-pane" id="cd-p-json" role="tabpanel" aria-labelledby="cd-t-json" hidden></div><div class="cd-pane" id="cd-p-docs" role="tabpanel" aria-labelledby="cd-t-docs" hidden></div><div class="cd-pane" id="cd-p-ai" role="tabpanel" aria-labelledby="cd-t-ai" hidden></div><div class="cd-pane" id="cd-p-hist" role="tabpanel" aria-labelledby="cd-t-hist" hidden></div></aside></div>`;
}
function drawTabs() { $$('.cd-tab').forEach(b => { const a = b.dataset.tab === E.tab; b.setAttribute('aria-selected', a); b.tabIndex = a ? 0 : -1; $('#cd-p-' + b.dataset.tab).hidden = !a; }); if (E.tab === 'json') drawJson(); if (E.tab === 'hist') drawHist(); if (E.tab === 'docs') drawDocs(); if (E.tab === 'ai') drawAI(); }
function drawLayers() {
  const el = $('#cd-layers'); if (!el) return; const ws = new Set((E.warn || []).map(w => w.layer));
  el.innerHTML = E.doc.layers.map((L, i) => ({L, i})).reverse().map(({L, i}) => `<div class="cd-lrow${L.id === E.sel ? ' is-sel' : ''}${L.hidden ? ' is-off' : ''}" role="option" id="cd-lr-${L.id}" aria-selected="${L.id === E.sel}" tabindex="${L.id === E.sel ? 0 : -1}" data-id="${L.id}" draggable="${i > 0}"><span class="cd-lt">${ic(L.type === 'background' ? 'frame' : L.type === 'shape' && L.shape === 'rule' ? 'rule' : L.type, 14)}</span><span class="cd-ln">${esc(labelOf(L))}</span>${ws.has(L.id) ? `<span class="cd-lw" data-vs-tip="${esc((E.warn.find(w => w.layer === L.id) || {}).msg || '')}" role="img" aria-label="Warning: ${esc((E.warn.find(w => w.layer === L.id) || {}).msg || '')}">${ic('warn', 14)}</span>` : ''}${i > 0 ? `<button class="vs-ibtn cd-lb" type="button" data-act="lock" aria-pressed="${L.locked}" aria-label="${L.locked ? 'Unlock' : 'Lock'} ${esc(labelOf(L))}" data-vs-tip="${L.locked ? 'Unlock' : 'Lock'}">${ic(L.locked ? 'lock' : 'unlock', 14)}</button><button class="vs-ibtn cd-lb" type="button" data-act="hide" aria-pressed="${L.hidden}" aria-label="${L.hidden ? 'Show' : 'Hide'} ${esc(labelOf(L))}" data-vs-tip="${L.hidden ? 'Show' : 'Hide'}">${ic(L.hidden ? 'eyeoff' : 'eye', 14)}</button>` : ''}</div>`).join('');
  $$('.cd-lb').forEach(b => { b.tabIndex = -1; });
  const gb = $('#cd-gridb'); if (gb) gb.setAttribute('aria-pressed', !!E.grid);
}
const fld = (id, label, inner, o) => `<div class="cd-f${o && o.cls ? ' ' + o.cls : ''}"><label class="cd-lab" for="${id}">${label}</label>${inner}</div>`;
const num = (id, v, mn, mx, st) => `<input class="cd-in vs-num" id="${id}" type="number" value="${v}" min="${mn}" max="${mx}" step="${st || 1}" data-vs-offline-ok>`;
const rng = (id, v, mn, mx, st) => `<input class="cd-rng" id="${id}" type="range" value="${v}" min="${mn}" max="${mx}" step="${st || 1}">`;
function selHtml(id, label, opts, val) { return `<div class="cd-f"><span class="cd-lab" id="${id}-l">${label}</span><div class="vs-select" data-vs="select" id="${id}" aria-labelledby="${id}-l"><span class="vs-select__label">${label}</span><button class="vs-select__btn" type="button"><span class="vs-select__val"></span><span class="vs-select__chev" data-vs-icon="chevron"></span></button><div class="vs-list">${opts.map(([v, l]) => `<div role="option" data-value="${esc(v)}"${String(v) === String(val) ? ' data-selected' : ''} data-label="${esc(l)}">${esc(l)}</div>`).join('')}</div></div></div>`; }
function colourHtml(id, label, val, allowNone) {
  const pal = [...new Set([...(E.palette.colours || []), ...E.recent])].slice(0, 12), v = val || '';
  return `<div class="cd-f cd-col" data-col="${id}"><span class="cd-lab">${label}</span><div class="cd-sw" role="group" aria-label="${label} colours">${allowNone ? `<button class="cd-swb cd-swb--none${!v ? ' is-on' : ''}" type="button" data-c="" aria-label="${label}: none" data-vs-tip="None"></button>` : ''}${pal.map(c => `<button class="cd-swb${c === v ? ' is-on' : ''}" type="button" data-c="${c}" style="background:${c}" aria-label="${label} ${c}" data-vs-tip="${c}"></button>`).join('')}<button class="cd-swb cd-swb--cus" type="button" data-c="custom" aria-expanded="false">Custom…</button></div><div class="cd-cus" hidden><div class="cd-hex"><span class="cd-dot" style="background:${v || 'transparent'}"></span><input class="cd-in vs-num" type="text" value="${v}" maxlength="7" aria-label="${label} hex" placeholder="#d08a5c" data-vs-offline-ok></div>${rng('', hex2hsl(v || '#808080')[0], 0, 360).replace('class="cd-rng"', 'class="cd-rng" data-hsl="0" aria-label="Hue"')}${rng('', hex2hsl(v || '#808080')[1], 0, 100).replace('class="cd-rng"', 'class="cd-rng" data-hsl="1" aria-label="Saturation"')}${rng('', hex2hsl(v || '#808080')[2], 0, 100).replace('class="cd-rng"', 'class="cd-rng" data-hsl="2" aria-label="Lightness"')}</div></div>`;
}
function drawPanel() {
  const p = $('#cd-p-layer'), L = selL(); if (!p || !L) return; const t = L.type, ws = (E.warn || []).filter(w => w.layer === L.id); let h = '';
  h += `<div class="cd-lh"><b>${esc(TYPE_LABEL[t])}</b>${L.id !== 'bg' && t !== 'background' ? `<span class="cd-lhb"><button class="vs-ibtn" type="button" data-act="dup" aria-label="Duplicate layer (Ctrl D)" data-vs-tip="Duplicate (Ctrl D)">${ic('copy', 15)}</button><button class="vs-ibtn" type="button" data-act="del" aria-label="Delete layer (Delete)" data-vs-tip="Delete (Del)">${ic('close', 15)}</button></span>` : ''}</div>`;
  if (ws.length) h += `<ul class="cd-wl">${ws.map(w => `<li>${ic('warn', 14)}<span>${esc(w.msg)}</span></li>`).join('')}</ul>`;
  if (t !== 'background') h += fld('cd-f-name', 'Name', `<input class="cd-in" id="cd-f-name" data-k="name" type="text" maxlength="40" value="${esc(L.name)}" placeholder="${esc(TYPE_LABEL[t])}" data-vs-offline-ok>`);
  if (t === 'text') {
    h += fld('cd-f-text', 'Text', `<textarea class="cd-in cd-ta" id="cd-f-text" data-k="text" rows="3" maxlength="400" spellcheck="true" data-vs-offline-ok>${esc(L.text)}</textarea>`);
    h += `<div class="cd-row2">${selHtml('cd-f-face', 'Font', E.fonts.map(f => [f.face, f.label]), L.face)}${fld('cd-f-size', 'Size', `<div class="cd-step"><button class="vs-ibtn" type="button" data-step="-2" aria-label="Smaller">${ic('minus', 14)}</button>${num('cd-f-size', L.size, 8, 300)}<button class="vs-ibtn" type="button" data-step="2" aria-label="Larger">${ic('plus', 14)}</button></div>`)}</div>`;
    h += colourHtml('color', 'Colour', L.color) + `<div class="cd-f"><span class="cd-lab" id="cd-al-l">Align</span><div class="cd-seg" role="radiogroup" aria-labelledby="cd-al-l">${['left', 'center', 'right'].map(a => `<button type="button" role="radio" aria-checked="${L.align === a}" data-align="${a}" class="${L.align === a ? 'is-on' : ''}">${a[0].toUpperCase() + a.slice(1)}</button>`).join('')}</div></div>`;
    h += `<div class="cd-row2">${fld('cd-f-line', `Line height <output class="vs-num">${L.line}</output>`, rng('cd-f-line', L.line, 0.8, 2, 0.05))}${fld('cd-f-track', `Letter spacing <output class="vs-num">${L.track}</output>`, rng('cd-f-track', L.track, -10, 50, 1))}</div>`;
    h += `<div class="cd-checks">${[['upper', 'Capitals'], ['shadow', 'Soft shadow'], ['fit', 'Shrink to fit the box']].map(([k, l]) => `<label class="cd-ck"><input type="checkbox" data-ck="${k}" ${L[k] ? 'checked' : ''}><span>${l}</span></label>`).join('')}</div>`;
  } else if (t === 'shape') {
    h += selHtml('cd-f-shape', 'Kind', [['rect', 'Rectangle'], ['ellipse', 'Ellipse'], ['rule', 'Rule line']], L.shape) + colourHtml('fill', 'Fill', L.fill, true) + colourHtml('stroke', 'Outline', L.stroke, true);
    h += `<div class="cd-row2">${fld('cd-f-stroke_w', 'Outline width', num('cd-f-stroke_w', L.stroke_w, 0, 40))}${L.shape === 'rect' ? fld('cd-f-radius', 'Corner radius', num('cd-f-radius', L.radius, 0, 200)) : ''}</div>`;
  } else if (t === 'icon') {
    h += `<div class="cd-f"><span class="cd-lab" id="cd-ic-l">Icon</span><div class="cd-icons" role="radiogroup" aria-labelledby="cd-ic-l">${Object.entries(E.icons).map(([k, v]) => `<button type="button" role="radio" aria-checked="${L.icon === k}" class="cd-icb${L.icon === k ? ' is-on' : ''}" data-icon="${k}" aria-label="${esc(v.name)}" data-vs-tip="${esc(v.name)}"><svg viewBox="0 0 100 100" width="26" height="26" aria-hidden="true" fill="currentColor" stroke="currentColor" stroke-width="0">${iconSvg(v)}</svg></button>`).join('')}</div></div>`;
    h += colourHtml('color', 'Colour', L.color) + fld('cd-f-size', 'Size', `<div class="cd-step"><button class="vs-ibtn" type="button" data-step="-4" aria-label="Smaller">${ic('minus', 14)}</button>${num('cd-f-size', L.size, 8, 600)}<button class="vs-ibtn" type="button" data-step="4" aria-label="Larger">${ic('plus', 14)}</button></div>`);
  } else if (t === 'image') {
    const all = [...E.media.map(m => ({...m, src: 'video'})), ...E.library.map(m => ({...m, src: 'lib'}))];
    h += `<div class="cd-f"><span class="cd-lab" id="cd-im-l">Picture ${info('Pictures already added to this video, then your Library. A Library picture is copied into this video first, with its source and licence, so credits still work.', 'card-image')}</span><div class="cd-imgs" role="radiogroup" aria-labelledby="cd-im-l">${all.length ? all.map(m => `<button type="button" role="radio" aria-checked="${m.src === 'video' && m.id === L.media_id}" class="cd-imb${m.src === 'video' && m.id === L.media_id ? ' is-on' : ''}" data-${m.src === 'video' ? 'media' : 'lib'}="${esc(m.id)}" aria-label="${esc(m.name)}${m.src === 'lib' ? ' (Library)' : ''}" data-vs-tip="${esc(m.name)}${m.src === 'lib' ? ' · Library' : ''}"><img alt="" src="${fileURL(m.path)}" loading="lazy"></button>`).join('') : '<p class="cd-mut">No pictures yet. Add one in Scenes or the Library, then come back.</p>'}</div></div>`;
    h += selHtml('cd-f-fit', 'Fit', [['cover', 'Fill the box (crop)'], ['contain', 'Show all of it']], L.fit);
  } else if (t === 'background') {
    h += colourHtml('fill', 'Background colour', L.fill) + colourHtml('border_color', 'Border', L.border_color, true) + `<div class="cd-row2">${fld('cd-f-border_w', 'Border width', num('cd-f-border_w', L.border_w, 0, 40))}${fld('cd-f-inset', 'Margin (%)', num('cd-f-inset', L.inset, 0, 20, 0.5))}</div>`;
  }
  if (t !== 'background') {
    h += `<div class="cd-sect vs-cap">Position <span class="cd-mut">percent of the frame, centre of the layer</span></div><div class="cd-row4">${[['x', 'X'], ['y', 'Y']].concat(t !== 'icon' ? [['w', 'W'], ['h', 'H']] : []).map(([k, l]) => fld('cd-f-' + k, l, num('cd-f-' + k, L[k], k === 'x' || k === 'y' ? -50 : 0.1, k === 'x' || k === 'y' ? 150 : 200, 0.5))).join('')}</div>`;
    h += `<div class="cd-align" role="group" aria-label="Align">${[['l', 'Align left edge'], ['c', 'Centre horizontally'], ['r', 'Align right edge'], ['t', 'Align top edge'], ['m', 'Centre vertically'], ['b', 'Align bottom edge']].map(([k, l]) => `<button class="vs-ibtn" type="button" data-align-to="${k}" aria-label="${l}" data-vs-tip="${l}"><svg class="cd-ic" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" aria-hidden="true">${{l: '<path d="M5 4v16M9 8h9M9 14h6"/>', c: '<path d="M12 4v16M6 8h12M8 14h8"/>', r: '<path d="M19 4v16M6 8h9M9 14h6"/>', t: '<path d="M4 5h16M8 9v9M14 9v6"/>', m: '<path d="M4 12h16M8 6v12M14 8v8"/>', b: '<path d="M4 19h16M8 6v9M14 9v6"/>'}[k]}</svg></button>`).join('')}<button class="vs-btn vs-btn--ghost vs-btn--sm" type="button" data-act="dist" data-vs-tip="Space the layers evenly from top to bottom">Distribute</button></div>`;
    h += fld('cd-f-opacity', `Opacity <output class="vs-num">${L.opacity}</output>`, rng('cd-f-opacity', L.opacity, 0, 100, 1));
  }
  h += animHtml() + saveHtml();
  p.innerHTML = h; VS.init(p); wirePanel(p);
}
function iconSvg(v) { return (v.items || []).map(it => it.poly ? `<polygon points="${it.poly.map(q => q.join(',')).join(' ')}"/>` : it.circle ? `<circle cx="${it.circle[0]}" cy="${it.circle[1]}" r="${it.circle[2]}"/>` : it.ring ? `<circle cx="${it.ring[0]}" cy="${it.ring[1]}" r="${it.ring[2] - it.ring[3] / 2}" fill="none" stroke="currentColor" stroke-width="${it.ring[3]}"/>` : '').join(''); }
function animHtml() {
  const a = E.doc.animation; return `<div class="cd-sect vs-cap">Animation ${info('How the card appears. Fade and Rise take the time you set, then the card holds still. Preview plays it here. With reduced motion on, the card just appears.', 'card-animation')}</div>
  <div class="cd-row3">${selHtml('cd-a-in', 'Appears', [['none', 'At once'], ['fade', 'Fade in'], ['rise', 'Rise and fade']], a.in)}${fld('cd-a-ms', 'Time (ms)', num('cd-a-ms', a.ms, 0, 3000, 50))}${fld('cd-a-hold', 'Hold (s)', num('cd-a-hold', a.hold, 0, 30, 0.5))}</div><button class="vs-btn vs-btn--secondary vs-btn--sm" type="button" id="cd-prev">${ic('play', 14)}<span>Preview animation</span></button>`;
}
function saveHtml() {
  const sid = E.doc.style, st = E.styles.find(s => s.id === sid), off = !online() ? 'Needs the server' : '';
  return `<div class="cd-sect vs-cap">Save and reuse ${info('Save this card as a style to use it in other videos. If the name is taken you are asked: update that style, or pick another name. Nothing is overwritten silently.', 'card-styles')}</div>
  ${st ? `<button class="vs-btn vs-btn--secondary cd-wide" type="button" id="cd-upd" ${off ? 'disabled data-vs-tip="' + off + '"' : ''}>Update style “${esc(st.name)}”</button>` : ''}<button class="vs-btn vs-btn--secondary cd-wide" type="button" id="cd-new" ${off ? 'disabled data-vs-tip="' + off + '"' : ''}>Save as new style…</button>
  <button class="vs-btn vs-btn--ghost cd-wide" type="button" id="cd-all" ${off || !E.styles.length && !E.doc.style && false ? 'disabled' : ''} data-vs-tip="Give every card in this video the look of the card you are editing. Texts stay.">Apply this look to all cards in the video</button>`;
}
function setField(k, v, label) { const L = selL(); if (!L) return; L[k] = v; commit(label || 'Changed ' + k); }
function syncFields() { const L = selL(); if (!L) return; for (const k of ['x', 'y', 'w', 'h', 'size']) { const i = $('#cd-f-' + k); if (i && document.activeElement !== i && k in L) i.value = L[k]; } }
function wirePanel(p) {
  const L = selL(); if (!L) return; const num2 = (id, k, o) => { const i = p.querySelector('#' + id); if (!i) return; i.addEventListener('change', () => { const v = parseFloat(i.value); if (isNaN(v)) { i.value = L[k]; return; } L[k] = clamp(v, +i.min, +i.max); i.value = L[k]; commit('Changed ' + k, {keepPanel: true}); drawPanelLater(); }); };
  p.querySelectorAll('[data-k]').forEach(i => i.addEventListener('input', () => { L[i.dataset.k] = i.value; if (E.typeT) clearTimeout(E.typeT); E.typeT = setTimeout(() => commit('Edited ' + i.dataset.k, {keepPanel: true}), 250); drawCanvas(); if (i.dataset.k === 'name' || i.dataset.k === 'text') drawLayersSoft(); }));
  ['size', 'x', 'y', 'w', 'h', 'radius', 'stroke_w', 'border_w', 'inset'].forEach(k => num2('cd-f-' + k, k)); ['ms', 'hold'].forEach(k => { const i = p.querySelector('#cd-a-' + k); if (i) i.addEventListener('change', () => { E.doc.animation[k] = clamp(parseFloat(i.value) || 0, 0, k === 'ms' ? 3000 : 30); commit('Animation', {keepPanel: true}); }); });
  p.querySelectorAll('input[type=range]').forEach(i => { if (i.dataset.hsl != null) return; i.addEventListener('input', () => { const k = i.id.replace('cd-f-', ''); L[k] = parseFloat(i.value); const o = i.closest('.cd-f').querySelector('output'); if (o) o.textContent = i.value; drawCanvas(); i.dataset.dirty = 1; }); i.addEventListener('change', () => commit('Changed ' + i.id.replace('cd-f-', ''), {keepPanel: true})); });
  p.querySelectorAll('[data-step]').forEach(b => b.addEventListener('click', () => { const i = p.querySelector('#cd-f-size'); L.size = clamp(L.size + (+b.dataset.step), +i.min, +i.max); i.value = L.size; commit('Size', {keepPanel: true}); }));
  p.querySelectorAll('[data-align]').forEach(b => b.addEventListener('click', () => { L.align = b.dataset.align; commit('Aligned text'); }));
  p.querySelectorAll('[data-ck]').forEach(c => c.addEventListener('change', () => { L[c.dataset.ck] = c.checked; commit('Changed ' + c.dataset.ck, {keepPanel: true}); }));
  p.querySelectorAll('[data-icon]').forEach(b => b.addEventListener('click', () => { L.icon = b.dataset.icon; commit('Icon'); }));
  p.querySelectorAll('[data-media]').forEach(b => b.addEventListener('click', () => { L.media_id = b.dataset.media; ensureImgs(); commit('Picture'); }));
  p.querySelectorAll('[data-lib]').forEach(b => b.addEventListener('click', async () => { b.setAttribute('aria-busy', 'true'); const r = await call({op: 'library_use', id: b.dataset.lib}); b.removeAttribute('aria-busy'); if (r.ok === false) { toast('error', 'Not added', r.error); return; } E.media.push(r.media); L.media_id = r.media.id; ensureImgs(); commit('Picture from the Library'); toast('ok', 'Picture added to this video', 'Its source and licence came with it.'); }));
  const sh = p.querySelector('#cd-f-shape'); if (sh) sh.addEventListener('vs:change', e => { L.shape = e.detail.value; if (L.shape === 'rule') { L.h = Math.min(L.h, 1); } commit('Shape'); });
  const fa = p.querySelector('#cd-f-face'); if (fa) fa.addEventListener('vs:change', e => { L.face = e.detail.value; commit('Font'); }); const ft = p.querySelector('#cd-f-fit'); if (ft) ft.addEventListener('vs:change', e => { L.fit = e.detail.value; commit('Fit'); });
  const ai = p.querySelector('#cd-a-in'); if (ai) ai.addEventListener('vs:change', e => { E.doc.animation.in = e.detail.value; commit('Animation'); });
  p.querySelectorAll('.cd-col').forEach(c => wireColour(c, L)); p.querySelectorAll('[data-act]').forEach(b => b.addEventListener('click', () => { const a = b.dataset.act; if (a === 'dup') dupLayer(L.id); else if (a === 'del') delLayer(L.id); else if (a === 'dist') distribute(); }));
  p.querySelectorAll('[data-align-to]').forEach(b => b.addEventListener('click', () => align(b.dataset.alignTo)));
  const pv = p.querySelector('#cd-prev'); if (pv) pv.addEventListener('click', previewAnim); const nw = p.querySelector('#cd-new'); if (nw) nw.addEventListener('click', () => saveStyle('new')); const up = p.querySelector('#cd-upd'); if (up) up.addEventListener('click', () => saveStyle('update')); const al = p.querySelector('#cd-all'); if (al) al.addEventListener('click', applyAll);
}
let softT = null; function drawPanelLater() { clearTimeout(softT); softT = setTimeout(() => { if (E) drawPanel(); }, 0); }
function drawLayersSoft() { const L = selL(), r = $(`.cd-lrow[data-id="${L && L.id}"] .cd-ln`); if (r) r.textContent = labelOf(L); }
function wireColour(c, L) {
  const k = c.dataset.col, set = v => { L[k] = v || null; if (v) { E.recent = [v, ...E.recent.filter(x => x !== v)].slice(0, 6); } commit('Colour', {keepPanel: false}); }; const cus = c.querySelector('.cd-cus'), hex = c.querySelector('.cd-hex input');
  c.querySelectorAll('.cd-swb').forEach(b => b.addEventListener('click', () => { if (b.dataset.c === 'custom') { cus.hidden = !cus.hidden; b.setAttribute('aria-expanded', !cus.hidden); if (!cus.hidden) hex.focus(); return; } set(b.dataset.c); }));
  hex.addEventListener('change', () => { const v = normHex(hex.value); if (!v) { hex.setAttribute('aria-invalid', 'true'); hex.value = L[k] || ''; toast('error', 'Not a colour', 'Use a hex colour like #d08a5c.', {key: 'cd-hex'}); return; } hex.removeAttribute('aria-invalid'); set(v); });
  c.querySelectorAll('[data-hsl]').forEach(r => { r.addEventListener('input', () => { const [h, s, l] = [...c.querySelectorAll('[data-hsl]')].map(x => +x.value), v = hsl2hex(h, s, l); L[k] = v; hex.value = v; c.querySelector('.cd-dot').style.background = v; drawCanvas(); }); r.addEventListener('change', () => commit('Colour', {keepPanel: true})); });
}
function drawBar() {
  const b = $('#cd-bar'); if (!b) return; const off = !online();
  b.innerHTML = `<button class="vs-btn vs-btn--ghost vs-btn--sm" type="button" id="cd-undo" ${E.undo.length ? '' : 'disabled data-vs-tip="Nothing to undo"'} aria-label="Undo (Ctrl Z)">${ic('undo', 14)}<span>Undo</span></button><button class="vs-btn vs-btn--ghost vs-btn--sm" type="button" id="cd-redo" ${E.redo.length ? '' : 'disabled data-vs-tip="Nothing to redo"'} aria-label="Redo (Ctrl Y)">${ic('redo', 14)}<span>Redo</span></button>
  <span class="cd-hint">Drag to move · arrows nudge 1% (Shift 5%) · Ctrl D copies · snaps to the centre and edges</span><span class="cd-sp"></span>
  <button class="vs-btn vs-btn--ghost vs-btn--sm" type="button" id="cd-zb" aria-pressed="${!!E.zones}" data-vs-tip="Show where Render draws the AI label (top left) and the claim tag (top right)">${ic('shield', 14)}<span>Safe zones</span></button>
  <span class="cd-zoom" role="group" aria-label="Zoom"><button class="vs-ibtn" type="button" id="cd-zo" aria-label="Zoom out" ${E.zoom <= 50 ? 'disabled data-vs-tip="Smallest"' : ''}>${ic('minus', 14)}</button><button class="vs-btn vs-btn--ghost vs-btn--sm vs-num" type="button" id="cd-zf" data-vs-tip="Fit to the window">${E.zoom}%</button><button class="vs-ibtn" type="button" id="cd-zi" aria-label="Zoom in" ${E.zoom >= 200 ? 'disabled data-vs-tip="Largest"' : ''}>${ic('plus', 14)}</button></span>
  <button class="vs-btn vs-btn--ghost vs-btn--sm" type="button" id="cd-gif" data-vs-tip="${online() && Studio.gifStudio ? 'Make a GIF of this card\'s animation (uses the card saved on this beat)' : 'Needs the server'}"${online() && Studio.gifStudio ? '' : ' disabled'}>${ic('film', 14)}<span>Make GIF</span></button>`;
  $('#cd-gif').onclick = () => { if (!Studio.gifStudio) return; if (dirty()) toast('info', 'The GIF uses the card saved on this beat', 'Changes you have not saved with Done are not in it.', {key: 'cd-gif'}); Studio.gifStudio.open({from: 'Card editor', source: {type: 'anim', beat: E.beat}}); };
  $('#cd-undo').onclick = undo; $('#cd-redo').onclick = redo; $('#cd-zb').onclick = () => { E.zones = !E.zones; drawZones(); drawBar(); }; $('#cd-zo').onclick = () => zoom(-25); $('#cd-zi').onclick = () => zoom(25); $('#cd-zf').onclick = () => { E.zoom = 100; applyZoom(); drawBar(); };
}
function zoom(d) { E.zoom = clamp(E.zoom + d, 50, 200); applyZoom(); drawBar(); }
function applyZoom() { const w = $('#cd-stagew'); if (w) { w.style.setProperty('--z', E.zoom / 100); } setTimeout(drawCanvas, 0); }
function drawWarn() { const w = $('#cd-warn'); if (!w) return; w.innerHTML = (E.warn || []).map(x => `<span class="cd-wchip" data-k="${x.kind}">${ic('warn', 13)}<span>${esc(x.msg)}</span></span>`).join(''); drawLayers(); const p = $('#cd-p-layer'); if (p && !p.contains(document.activeElement)) drawPanel(); }
function drawStyles() {
  const el = $('#cd-styles'); if (!el) return; el.innerHTML = E.styles.length ? E.styles.map(s => `<button class="cd-srow${s.id === E.doc.style ? ' is-on' : ''}" type="button" data-sid="${esc(s.id)}" aria-label="Use style ${esc(s.name)}"><span class="cd-sn">${esc(s.name)}</span><span class="cd-su vs-num">${s.used} ${s.used === 1 ? 'card' : 'cards'}</span></button>`).join('') : `<p class="cd-mut">No saved styles yet. Make a card you like, then Save as new style.</p>`;
  el.querySelectorAll('[data-sid]').forEach(b => b.onclick = () => useStyle(E.styles.find(s => s.id === b.dataset.sid)));
  const pe = E.pending ? `<p class="cd-mut" role="status">${E.pending} style file${E.pending === 1 ? '' : 's'} waiting to be copied to Drive.</p>` : ''; el.insertAdjacentHTML('beforeend', pe);
}
function drawPal() { const el = $('#cd-pal'); if (!el) return; const c = E.palette.colours || []; el.innerHTML = c.length ? c.map(x => `<button class="cd-swb" type="button" style="background:${x}" data-c="${x}" aria-label="Use ${x} on the selected layer" data-vs-tip="${x}"></button>`).join('') + `<span class="cd-mut">${esc(E.palette.look || '')}</span>` : '<p class="cd-mut">No look chosen yet, so the starting points use the app colours.</p>';
  el.querySelectorAll('[data-c]').forEach(b => b.onclick = () => { const L = selL(); if (!L) return; const k = L.type === 'background' ? 'fill' : L.type === 'shape' ? 'fill' : 'color'; L[k] = b.dataset.c; commit('Colour'); }); }
function drawStarts() { const el = $('#cd-starts'); if (!el) return; el.innerHTML = [['title', 'Title'], ['quote', 'Quote'], ['chapter', 'Chapter'], ['fact', 'Fact']].map(([k, l]) => `<button class="cd-start" type="button" data-start="${k}" aria-label="Start from ${l}"><canvas width="144" height="81" data-prev="${k}"></canvas><span>${l}</span></button>`).join('');
  el.querySelectorAll('[data-start]').forEach(b => b.onclick = () => useStart(b.dataset.start)); el.querySelectorAll('canvas[data-prev]').forEach(cv => { const d = E.starts[cv.dataset.prev]; if (!d || !fontsReady) return; const {w: W, h: H} = E.frame; const ctx = cv.getContext('2d'); cv.width = 144; cv.height = Math.round(144 * H / W); ctx.setTransform(cv.width / W, 0, 0, cv.width / W, 0, 0); drawDoc(ctx, d, W, H, {icons: E.icons}); }); }
function drawStrip() {
  const el = $('#cd-strip'); if (!el) return; el.innerHTML = E.cards.map(c => `<button class="cd-th${c.beat === E.beat ? ' is-on' : ''}" type="button" data-beat="${c.beat}" aria-label="Edit the card on beat ${c.beat}: ${esc(c.title)}">${c.path ? `<img alt="" src="${fileURL(c.path)}">` : ''}<span>Beat ${c.beat}</span></button>`).join('') + `<button class="cd-th cd-th--add" type="button" id="cd-dupn" aria-label="Copy this card to the next empty beat" data-vs-tip="Copy this card to the next empty beat">${ic('plus', 18)}</button>`;
  el.querySelectorAll('[data-beat]').forEach(b => b.onclick = () => { if (+b.dataset.beat !== E.beat) switchBeat(+b.dataset.beat); }); $('#cd-dupn').onclick = dupNext;
}
function drawJson(fromJson) {
  const p = $('#cd-p-json'); if (!p || E.tab !== 'json') return; const ta = $('#cd-json'); const txt = JSON.stringify(E.doc, null, 2);
  if (ta) { if (!fromJson && document.activeElement !== ta) ta.value = txt; return; }
  p.innerHTML = `<p class="cd-mut">The whole card as text. Edit it here, or paste JSON from an AI: a valid card replaces this one at once, an invalid one changes nothing and tells you which field is wrong. ${info('Fields and limits are listed under Docs. Unknown fields are refused so a typo never goes unnoticed.', 'card-json')}</p><textarea class="cd-in cd-json" id="cd-json" spellcheck="false" aria-label="Card JSON" aria-describedby="cd-jerr">${esc(txt)}</textarea><div class="cd-jerr" id="cd-jerr" role="status" aria-live="polite"></div>
  <div class="cd-jb"><button class="vs-btn vs-btn--secondary vs-btn--sm" type="button" id="cd-jcopy">${ic('copy', 14)}<span>Copy JSON</span></button><button class="vs-btn vs-btn--secondary vs-btn--sm" type="button" id="cd-jdl">${ic('download', 14)}<span>Download JSON</span></button><button class="vs-btn vs-btn--secondary vs-btn--sm" type="button" id="cd-png">${ic('download', 14)}<span>Download PNG</span></button></div>`;
  const t = $('#cd-json'); t.addEventListener('input', () => { clearTimeout(E.jT); E.jT = setTimeout(() => applyJson(t.value), 400); });
  $('#cd-jcopy').onclick = () => clip(JSON.stringify(E.doc, null, 2), 'the card JSON'); $('#cd-jdl').onclick = () => download(new Blob([JSON.stringify(E.doc, null, 2)], {type: 'application/json'}), `card-beat${E.beat}.json`); $('#cd-png').onclick = downloadPng;
}
async function applyJson(text) {
  const err = $('#cd-jerr'); let d; try { d = JSON.parse(stripFence(text)); } catch (e) { if (err) err.innerHTML = `<p class="cd-err">${ic('warn', 14)} This is not valid JSON yet: ${esc(String(e.message).slice(0, 120))}. The card is unchanged.</p>`; return; }
  const r = await call({op: 'check', doc: d, strict: true}); if (!E) return; if (!r.ok) { if (err) err.innerHTML = `<p class="cd-err">${esc(r.error)}</p>`; return; }
  if (!r.valid) { if (err) err.innerHTML = `<p class="cd-err">${ic('warn', 14)} ${r.errors.length} problem${r.errors.length === 1 ? '' : 's'}. The card is unchanged.</p><ul class="cd-errl">${r.errors.map(e => `<li><code>${esc(e.path || 'card')}</code> ${esc(e.msg)}</li>`).join('')}</ul>`; return; }
  if (err) err.innerHTML = (r.notes || []).map(n => `<p class="cd-mut">${esc(n)}</p>`).join('') || `<p class="cd-okl">${ic('ok', 14)} Valid. The card was updated.</p>`; r.doc.style = E.doc.style; E.doc = r.doc; if (!selL()) E.sel = E.doc.layers[E.doc.layers.length - 1].id; ensureImgs(); commit('JSON edit', {fromJson: true});
}
function drawHist() { const p = $('#cd-p-hist'); if (!p) return; p.innerHTML = E.hist.length ? `<p class="cd-mut">Click a step to go back to it. It becomes a new step, so nothing is lost.</p><ol class="cd-hl">${E.hist.map((h, i) => `<li><button type="button" class="cd-hb" data-i="${i}"><span>${esc(h.label)}</span><span class="vs-num cd-mut">${hhmm(h.t)}</span></button></li>`).join('')}</ol>` : '<p class="cd-mut">Nothing changed yet.</p>'; p.querySelectorAll('[data-i]').forEach(b => b.onclick = () => restoreHist(+b.dataset.i)); }
function drawDocs() {
  const p = $('#cd-p-docs'); if (!p || p.dataset.done) return; p.dataset.done = 1;
  p.innerHTML = `<h3 class="cd-h3">Keys</h3><table class="cd-keys">${[['Tab / Shift Tab', 'next / previous layer (canvas focused)'], ['Arrows', 'move 1%, with Shift 5%'], ['Alt Up / Alt Down', 'bring forward / send back'], ['Ctrl D', 'duplicate layer'], ['Ctrl Z / Ctrl Y', 'undo / redo (100 steps)'], ['Ctrl S', 'save as a style'], ['Delete', 'delete layer'], ['Alt .', 'open the full inspector'], ['Esc', 'close a dialog, then leave']].map(([k, d]) => `<tr><td><kbd>${k}</kbd></td><td>${d}</td></tr>`).join('')}</table>
  <h3 class="cd-h3">Good to know</h3><ul class="cd-dl"><li>Positions are percent of the frame, so a card keeps its look in 16:9 and 9:16.</li><li>Only the Inter fonts that ship with the app are available, so what you see is exactly what Render draws.</li><li>Text shrinks to fit its box unless you untick it.</li><li>The corners marked under Safe zones are where Render may write the AI label and the claim tag.</li><li>A picture that is removed from the video shows a hatched box, and the card cannot be used until you fix it.</li></ul>
  <button class="vs-btn vs-btn--secondary vs-btn--sm" type="button" id="cd-doc">Read the card docs</button> <button class="vs-btn vs-btn--ghost vs-btn--sm" type="button" id="cd-insp" data-vs-tip="The advanced form of the card saved on this beat (Alt .)">Open full inspector</button>`; $('#cd-insp').onclick = openInsp; $('#cd-doc').onclick = () => { const b = rootEl.querySelector('.vs-info-btn[data-doc]'); if (b) b.click(); };
}
async function drawAI() {
  const p = $('#cd-p-ai'); if (!p) return; p.innerHTML = `<p>Ask a chat AI to design the card. The instructions include this beat's text, the look's colours and the card format, so the answer can be pasted straight into the JSON tab.</p><button class="vs-btn vs-btn--primary vs-btn--sm" type="button" id="cd-aicopy">${ic('copy', 14)}<span>Copy AI instructions</span></button><ol class="cd-dl"><li>Press the button, paste into your AI chat.</li><li>Copy the JSON it answers with.</li><li>Press Paste JSON at the top (or the JSON tab) and paste it. Mistakes are listed per field.</li></ol>`;
  $('#cd-aicopy').onclick = async e => { const b = e.currentTarget; b.setAttribute('aria-busy', 'true'); const r = await call({op: 'ai', beat: E.beat}); b.removeAttribute('aria-busy'); if (r.ok === false) { toast('error', 'Not copied', r.error); return; } clip(r.text, 'the AI instructions'); };
}
async function clip(t, what) { try { await navigator.clipboard.writeText(t); toast('ok', 'Copied ' + what, '', {key: 'cd-copy'}); } catch (e) { const x = document.createElement('textarea'); x.value = t; x.style.cssText = 'position:fixed;left:0;top:0;opacity:.01'; document.body.appendChild(x); x.select(); let ok = false; try { ok = document.execCommand('copy'); } catch (e2) { } x.remove(); toast(ok ? 'ok' : 'error', ok ? 'Copied ' + what : 'Copy was blocked by the browser', ok ? '' : 'Select the text and copy it by hand.', {key: 'cd-copy'}); } }
async function downloadPng(e) { const b = e && e.currentTarget; if (b) b.setAttribute('aria-busy', 'true'); const r = await call({op: 'png', beat: E.beat, doc: E.doc}); if (b) b.removeAttribute('aria-busy'); if (r.ok === false) { toast('error', 'No PNG', r.error); return; } const a = document.createElement('a'); a.href = fileURL(r.path); a.download = r.name; document.body.appendChild(a); a.click(); a.remove(); toast('ok', 'PNG ready', `${r.w} x ${r.h}, drawn the way Render draws it.`, {key: 'cd-png'}); }

// ------------------------------------------------------------------ actions
function previewAnim() {
  const a = E.doc.animation; if (reduced() || a.in === 'none' || a.ms <= 0) { drawCanvas(); toast('info', reduced() ? 'Reduced motion is on' : 'No animation set', reduced() ? 'The card appears at once.' : 'Choose Fade in or Rise to preview.', {key: 'cd-prev'}); return; }
  const t0 = performance.now(), step = now => { if (!E) return; const t = (now - t0) / 1000; drawCanvas({t}); if (t * 1000 < a.ms + 80) requestAnimationFrame(step); else drawCanvas(); }; requestAnimationFrame(step);
}
function useStart(k) { const d = clone(E.starts[k]); if (!d) return; d.style = ''; E.doc = d; E.sel = d.layers[1] ? d.layers[1].id : d.layers[0].id; ensureImgs(); commit('Starting point: ' + k); toast('ok', 'Started from ' + k, 'Ctrl Z brings your old card back.', {key: 'cd-start'}); }
function useStyle(s) {
  if (!s) return; const d = clone(s.doc), cur = E.doc.layers.filter(l => l.type === 'text'); let i = 0; d.layers.forEach(l => { if (l.type === 'text') { const c = cur[i++]; if (c) l.text = c.text; } }); d.layers.push(...E.doc.layers.filter(l => l.type === 'image')); d.style = s.id; d.name = s.name; E.doc = d; E.sel = d.layers[d.layers.length - 1].id; ensureImgs(); commit('Style: ' + s.name); toast('ok', 'Using “' + s.name + '”', 'Your texts stayed. Ctrl Z undoes it.', {key: 'cd-style'});
}
function openInsp() { if (!Studio.openInspector || !E || E.loading) return; if (dirty()) toast('info', 'The full inspector shows the card saved on this beat', 'Your changes here are not in it until you press Done.', {key: 'cd-insp'}); Studio.openInspector('card', {beat: E.beat}, {opener: document.activeElement}); }
async function saveStyle(mode, name) {
  if (!online()) return; let nm = name; const st = E.styles.find(s => s.id === E.doc.style);
  if (mode === 'new' && !nm) { const r = await openDlg({title: 'Save as new style', body: 'Give this card look a name. It is saved on this machine and copied to Drive.', input: true, enter: 'save', extra: `<label class="cd-f"><span class="cd-lab">Name</span><input class="cd-in" type="text" maxlength="60" value="" placeholder="Engraved title" aria-label="Style name"></label>`, buttons: [['save', 'Save style', 'primary'], ['cancel', 'Cancel', 'ghost']], first: 'save'}); if (!r || r === 'cancel' || r.k !== 'save') return; nm = (r.v || '').trim(); if (!nm) { toast('error', 'A style needs a name', '', {key: 'cd-nm'}); return saveStyle('new'); } }
  if (mode === 'update') nm = nm || (st && st.name); E.busy = true; Studio.save && Studio.save('saving'); const r = await call({op: 'style_save', doc: E.doc, name: nm, mode, id: mode === 'update' ? E.doc.style : undefined}); E.busy = false;
  if (r.name_taken) { const c = await openDlg({title: 'A style called “' + nm + '” already exists', body: 'Update it with this card, or keep both by choosing another name. Nothing is overwritten unless you say so.', buttons: [['update', 'Update “' + nm + '”', 'primary'], ['rename', 'Pick another name', 'secondary'], ['cancel', 'Cancel', 'ghost']], first: 'rename'}); if (c === 'update') { E.doc.style = r.id; const r2 = await call({op: 'style_save', doc: E.doc, name: nm, mode: 'update', id: r.id}); return styleDone(r2, nm); } if (c === 'rename') return saveStyle('new'); return; }
  styleDone(r, nm);
}
function styleDone(r, nm) { if (r.ok === false) { Studio.save && Studio.save('error', () => saveStyle('new', nm), 'style', 'Not saved'); toast('error', 'Style not saved', r.error); return; } Studio.save && Studio.save('saved'); E.styles = r.styles; E.pending = r.pending; const s = E.styles.find(x => x.id === r.id); E.doc.style = r.id; E.doc.name = nm; commit('Saved style ' + nm); drawStyles(); toast('ok', 'Style “' + nm + '” saved', r.pending ? 'Copying to Drive: ' + r.pending + ' file waiting.' : 'Use it from any video.', {key: 'cd-sstyle'}); }
async function applyAll() {
  const n = E.cards.filter(c => c.beat !== E.beat).length; if (!n) { toast('info', 'No other cards yet', 'Make cards on other beats first.', {key: 'cd-all'}); return; }
  const c = await openDlg({title: `Give ${n} other card${n === 1 ? '' : 's'} this look?`, body: 'Backgrounds, fonts, colours and decorations come from this card. Each card keeps its own texts and pictures. This cannot be undone in one step.', buttons: [['go', `Apply to ${n} card${n === 1 ? '' : 's'}`, 'primary'], ['cancel', 'Cancel', 'ghost']], first: 'cancel'}); if (c !== 'go') return;
  const r = await call({op: 'apply_all', doc: E.doc, except: E.beat}); if (r.ok === false) { toast('error', 'Not applied', r.error); return; } toast(r.skipped && r.skipped.length ? 'info' : 'ok', `Look applied to ${r.beats.length} card${r.beats.length === 1 ? '' : 's'}`, 'Beats ' + r.beats.join(', ') + (r.skipped && r.skipped.length ? '. Not changed: beat ' + r.skipped.map(x => x.beat).join(', ') + ' (' + r.skipped[0].why.slice(0, 80) + ')' : '')); await refreshStrip();
}
async function dupNext() { if (!online()) return; await flushDraft(); const r = await call({op: 'dup_next', beat: E.beat, doc: E.doc}); if (r.ok === false) { toast('info', 'Not copied', r.error); return; } toast('ok', 'Copied to beat ' + r.beat, 'Edit it from the strip below.'); await refreshStrip(); }
async function refreshStrip() { const r = await call({op: 'open', beat: E.beat}); if (r.ok && E) { E.cards = r.cards; E.styles = r.styles; drawStrip(); drawStyles(); } }
async function flushDraft() { clearTimeout(draftT); if (dirty()) await saveDraft(); }
async function switchBeat(n) { if (!online() || E.styleEdit) return; await flushDraft(); const keep = E; await open({beat: n, onDone: keep.onDone, _swap: true}); }
async function done(mode) {
  if (E.styleEdit) return doneStyle();
  if (!online()) return; const b = $('#cd-done'); b.setAttribute('aria-busy', 'true'); clearTimeout(draftT); const r = await call({op: 'done', beat: E.beat, doc: E.doc, mode}); b.removeAttribute('aria-busy'); if (!E) return;
  if (r.need_choice) { const c = await openDlg({title: `Beat ${E.beat} already has media`, body: 'The card would replace it. The old file is kept until the Undo message goes away.', buttons: [['replace', 'Replace with the card', 'primary'], ['cancel', 'Cancel', 'ghost']], first: 'cancel'}); if (c === 'replace') return done('replace'); return; }
  if (r.ok === false) { toast('error', 'Card not used', r.error); return; }
  chip('used'); const cb = E.onDone, beat = E.beat; E.baseline = E.json(); close(true); if (cb) cb(r, beat); document.dispatchEvent(new CustomEvent('studio:card-done', {detail: {beat, reply: r}}));
}
async function back() {
  if (dirty()) { const c = await openDlg({title: 'Leave without using this card?', body: 'You changed this card and did not press Done. If you leave, those changes are discarded.', buttons: [['stay', 'Keep editing', 'primary'], ['leave', 'Discard and leave', 'secondary']], first: 'stay'}); if (c !== 'leave') return; if (!E.styleEdit) await call({op: 'draft_clear', beat: E.beat}); }
  close(false);
}
// v3-14: opened from the Styles page for ONE saved style: the editor shows the pure style, no draft is written, the beat is never touched, Done becomes Update style
function styleMode() {
  const h = $('.cd-title'), name = E.styleEdit.name; h.firstChild.textContent = 'Editing style: '; const t = $('#cd-beatn').parentElement; t.textContent = name; t.style.color = 'var(--vs-text)';
  const chip = document.createElement('span'); chip.className = 'cd-chip'; chip.setAttribute('data-s', 'clean'); chip.id = 'cd-stylechip'; chip.innerHTML = '<span>Style only: no beat of your video changes</span>'; h.insertAdjacentElement('afterend', chip);
  $('#cd-done span').textContent = 'Update style'; $('#cd-back span').textContent = 'Back to Styles';
}
async function doneStyle() {
  if (!online()) return; const b = $('#cd-done'), st = E.styleEdit; b.setAttribute('aria-busy', 'true'); const r = await call({op: 'style_save', doc: E.doc, name: st.name, mode: 'update', id: st.id}); b.removeAttribute('aria-busy'); if (!E) return;
  if (r.ok === false) { toast('error', 'Style not saved', r.error); return; }
  E.baseline = E.json(); close(true); document.dispatchEvent(new CustomEvent('studio:style-changed', {detail: {kind: 'cards', id: st.id}}));          // the Styles page shows the toast (who uses it, Apply to other videos)
}
function close(used) { if (!E) return; closeDlg('cancel'); document.removeEventListener('keydown', onKey, true); document.body.classList.remove('cd-on'); const el = rootEl, ret = E.ret; clearTimeout(draftT); clearTimeout(chkT); E = null; rootEl = null; el.classList.remove('is-open'); const gone = () => el.remove(); if (reduced()) gone(); else setTimeout(gone, 200); if (ret && ret.isConnected) ret.focus(); }

// ------------------------------------------------------------------ keys
onKey = e => {
  if (!E || dlg || (Studio.gifStudio && Studio.gifStudio.isOpen())) return; if (Studio.inspector && Studio.inspector.open && !(e.altKey && e.key === '.')) return;     // the full inspector is on top: it owns the keys (Esc closes it)
  const t = e.target, typing = typingIn(t), mod = e.ctrlKey || e.metaKey, k = e.key;
  if (e.altKey && k === '.' && !mod) { e.preventDefault(); e.stopPropagation(); openInsp(); return; }
  if (k === 'Escape') { if (rootEl.querySelector('.vs-select.is-open,.vs-pop:not([hidden])')) return; e.preventDefault(); e.stopPropagation(); back(); return; }
  if (mod && k.toLowerCase() === 's') { e.preventDefault(); e.stopPropagation(); saveStyle(E.doc.style ? 'update' : 'new'); return; }
  if (typing) { e.stopPropagation(); return; }
  if (mod && k.toLowerCase() === 'z') { e.preventDefault(); e.stopPropagation(); e.shiftKey ? redo() : undo(); return; }
  if (mod && k.toLowerCase() === 'y') { e.preventDefault(); e.stopPropagation(); redo(); return; }
  if (mod && k.toLowerCase() === 'd') { e.preventDefault(); e.stopPropagation(); dupLayer(E.sel); return; }
  const onStage = t.closest && t.closest('#cd-stage'), onRow = t.closest && t.closest('.cd-lrow');
  if (onStage || onRow || t === document.body) {
    if (k === 'Delete' || k === 'Backspace') { e.preventDefault(); e.stopPropagation(); delLayer(E.sel); return; }
    if (e.altKey && (k === 'ArrowUp' || k === 'ArrowDown')) { e.preventDefault(); e.stopPropagation(); moveLayer(E.sel, k === 'ArrowUp' ? 1 : -1); return; }
    if (onRow && (k === 'ArrowUp' || k === 'ArrowDown')) { e.preventDefault(); e.stopPropagation(); const a = E.doc.layers, i = a.findIndex(l => l.id === E.sel), j = clamp(i + (k === 'ArrowUp' ? 1 : -1), 0, a.length - 1); E.sel = a[j].id; drawLayers(); drawPanel(); drawSel(); const r = $(`.cd-lrow[data-id="${E.sel}"]`); if (r) r.focus(); return; }
    if (onStage && k.startsWith('Arrow')) { e.preventDefault(); e.stopPropagation(); const s = e.shiftKey ? 5 : 1; nudge(k === 'ArrowLeft' ? -s : k === 'ArrowRight' ? s : 0, k === 'ArrowUp' ? -s : k === 'ArrowDown' ? s : 0); return; }
    if (onStage && k === 'Tab') { const a = E.doc.layers, i = a.findIndex(l => l.id === E.sel), j = i + (e.shiftKey ? -1 : 1); if (j >= 0 && j < a.length) { e.preventDefault(); e.stopPropagation(); E.sel = a[j].id; drawLayers(); drawPanel(); drawSel(); const L = selL(); const live = $('#cd-live'); if (live) live.textContent = 'Selected ' + labelOf(L); } return; }
  }
  if (k === '?' && !mod) { e.preventDefault(); e.stopPropagation(); E.tab = 'docs'; drawTabs(); const b = $('#cd-t-docs'); if (b) b.focus(); return; }
  if (mod || k === 'Tab' || k === 'F5' || (k.length > 1 && !k.startsWith('Arrow') && k !== 'Delete')) { if (mod && !'sdzy'.includes(k.toLowerCase())) e.stopPropagation(); return; }
  e.stopPropagation();   // the card editor is full screen: the frame's single-key shortcuts stay quiet
};

// ------------------------------------------------------------------ open / build
async function open(o) {
  o = o || {}; if (E && !o._swap) return; const ret = document.activeElement;
  if (!o._swap) {
    rootEl = document.createElement('div'); rootEl.className = 'cd'; rootEl.setAttribute('role', 'dialog'); rootEl.setAttribute('aria-modal', 'true'); rootEl.setAttribute('aria-label', 'Card editor'); rootEl.setAttribute('aria-busy', 'true');
    rootEl.innerHTML = `<div class="cd-load" role="status"><span class="vs-working__eq" aria-hidden="true"><i></i><i></i><i></i><i></i><i></i></span><span>Opening the card editor…</span></div>`; document.body.appendChild(rootEl); document.body.classList.add('cd-on'); requestAnimationFrame(() => rootEl && rootEl.classList.add('is-open'));
    E = {loading: true, ret, onDone: o.onDone}; document.addEventListener('keydown', onKey, true);
  }
  const r = await call({op: 'open', beat: o.beat, style: o.style}); if (!rootEl) return;
  if (r.ok === false) { rootEl.innerHTML = `<div class="cd-load" role="alert"><p>${esc(r.error || 'Could not open the card editor.')}</p><button class="vs-btn vs-btn--secondary" type="button" id="cd-x">Back to Scenes</button></div>`; $('#cd-x').onclick = () => { E = E || {}; close(false); }; E = E || {}; return; }
  const ok = await loadFonts(r.fonts); if (!ok) { rootEl.innerHTML = `<div class="cd-load" role="alert"><p>The fonts could not be loaded, so the card cannot be drawn exactly. Try again.</p><button class="vs-btn vs-btn--secondary" type="button" id="cd-x">Back to Scenes</button></div>`; $('#cd-x').onclick = () => { E = E || {}; close(false); }; E = E || {}; return; }
  const doc0 = r.draft && r.draft.doc && !o._swap ? r.draft.doc : r.doc, keepRet = E ? E.ret : ret, onDone = E ? E.onDone : o.onDone;
  E = {beat: r.beat.n, beatText: r.beat.text, doc: doc0, frame: r.frame, fonts: r.fonts, icons: r.icons, palette: r.palette, styles: r.styles, cards: r.cards, media: r.media, library: r.library, warn: r.warnings, pending: r.pending, safe: r.safe, starts: r.starts, imgs: {}, recent: [], sel: doc0.layers[Math.min(1, doc0.layers.length - 1)].id,
       undo: [], redo: [], hist: [], tab: 'layer', grid: false, zones: false, zoom: 100, ret: keepRet, onDone, baseline: '', cur: '', json: null, styleEdit: r.style_edit || null};
  E.json = snapshot; E.baseline = JSON.stringify(r.doc); E.cur = snapshot();
  rootEl.setAttribute('aria-busy', 'false'); rootEl.innerHTML = shell(); VS.init(rootEl); $('#cd-beatn').textContent = E.beat; if (E.styleEdit) styleMode();
  const asp = E.frame.w / E.frame.h; $('#cd-stage').style.aspectRatio = `${E.frame.w} / ${E.frame.h}`; $('#cd-stagew').style.setProperty('--asp', asp);
  wireShell(); drawLayers(); drawPanel(); drawBar(); drawStyles(); drawPal(); drawStarts(); drawStrip(); drawTabs(); drawWarn(); drawZones(); ensureImgs(); applyZoom(); setTimeout(drawCanvas, 0);
  if (r.draft && !o._swap && JSON.stringify(r.draft.doc) !== JSON.stringify(r.doc)) { chip('edited'); toast('info', 'Opened your draft', 'Saved ' + hhmm(r.draft.ts) + '. Back discards it.', {key: 'cd-draft'}); } else chip('clean');
  const st = $('#cd-stage'); if (st) st.focus({preventScroll: true}); const live = document.createElement('div'); live.id = 'cd-live'; live.className = 'cd-sr'; live.setAttribute('aria-live', 'polite'); rootEl.appendChild(live);
  onOffline();
}
function onOffline() { if (!E || !rootEl) return; const off = !online(); const d = $('#cd-done'); if (d) { d.disabled = off; if (off) d.setAttribute('data-vs-tip', 'Needs the server'); else d.removeAttribute('data-vs-tip'); } }
function wireShell() {
  $('#cd-back').onclick = back; $('#cd-done').onclick = () => done(); $('#cd-retry').onclick = saveDraft; $('#cd-paste').onclick = () => { E.tab = 'json'; drawTabs(); const t = $('#cd-json'); if (t) { t.focus(); t.select(); } };
  $$('.cd-tab').forEach(b => b.addEventListener('click', () => { E.tab = b.dataset.tab; drawTabs(); })); $('#cd-p-layer').parentElement.querySelector('.cd-tabs').addEventListener('keydown', e => { if (e.key === 'ArrowRight' || e.key === 'ArrowLeft') { const ks = ['layer', 'json', 'docs', 'ai', 'hist'], i = ks.indexOf(E.tab), j = (i + (e.key === 'ArrowRight' ? 1 : ks.length - 1)) % ks.length; E.tab = ks[j]; drawTabs(); $('#cd-t-' + ks[j]).focus(); } });
  $$('[data-kit]').forEach(b => b.addEventListener('click', () => { const k = b.dataset.kit; if (k === 'frame') { E.sel = E.doc.layers[0].id; drawLayers(); drawPanel(); drawSel(); E.tab = 'layer'; drawTabs(); } else if (k === 'image') { addLayer('image'); } else addLayer(k); }));
  $('#cd-gridb').onclick = () => { E.grid = !E.grid; $('#cd-gridov').hidden = !E.grid; drawLayers(); };
  const lay = $('#cd-layers'); lay.addEventListener('click', e => { const row = e.target.closest('.cd-lrow'); if (!row) return; const b = e.target.closest('[data-act]'); const L = E.doc.layers.find(l => l.id === row.dataset.id); if (b && L) { if (b.dataset.act === 'lock') { L.locked = !L.locked; commit(L.locked ? 'Locked' : 'Unlocked'); } else { L.hidden = !L.hidden; commit(L.hidden ? 'Hidden' : 'Shown'); } return; } E.sel = row.dataset.id; drawLayers(); drawPanel(); drawSel(); const r = $(`.cd-lrow[data-id="${E.sel}"]`); if (r) r.focus(); });
  let dragId = null; lay.addEventListener('dragstart', e => { const r = e.target.closest('.cd-lrow'); if (!r) return; dragId = r.dataset.id; e.dataTransfer.effectAllowed = 'move'; e.dataTransfer.setData('text/plain', dragId); r.classList.add('is-drag'); });
  lay.addEventListener('dragover', e => { if (!dragId) return; e.preventDefault(); const r = e.target.closest('.cd-lrow'); lay.querySelectorAll('.is-over').forEach(x => x.classList.remove('is-over')); if (r && r.dataset.id !== 'bg' && E.doc.layers.findIndex(l => l.id === r.dataset.id) > 0) r.classList.add('is-over'); });
  lay.addEventListener('drop', e => { e.preventDefault(); const r = e.target.closest('.cd-lrow'); if (!dragId || !r) return; const a = E.doc.layers, from = a.findIndex(l => l.id === dragId), to = a.findIndex(l => l.id === r.dataset.id); dragId = null; if (from < 1 || to < 1 || from === to) { drawLayers(); return; } const [m] = a.splice(from, 1); a.splice(to, 0, m); commit('Reordered'); });
  lay.addEventListener('dragend', () => { dragId = null; lay.querySelectorAll('.is-drag,.is-over').forEach(x => x.classList.remove('is-drag', 'is-over')); });
  const st = $('#cd-stage'); st.addEventListener('pointerdown', onDown); st.addEventListener('pointermove', onMove); st.addEventListener('pointerup', onUp); st.addEventListener('pointercancel', onUp);
  st.addEventListener('dblclick', e => { const L = selL(); if (L && L.type === 'text') { E.tab = 'layer'; drawTabs(); focusField('#cd-f-text'); } });
  if (window.ResizeObserver) { const ro = new ResizeObserver(() => drawCanvas()); ro.observe(st); __mine.push(() => ro.disconnect()); }
}
on(window, 'beforeunload', e => { if (E && E.doc && (dirty() && E.chip && E.chip.state !== 'saved' || E.busy)) { e.preventDefault(); e.returnValue = ''; } });
if (Studio.conn) Studio.conn.on(() => onOffline());
Studio.cardEditor = {open, close: () => close(false), isOpen: () => !!E, _state: () => E, _draw: (doc, W, H, icons, t) => { const cv = document.createElement('canvas'); cv.width = W; cv.height = H; drawDoc(cv.getContext('2d'), doc, W, H, {icons, t}); return cv.toDataURL('image/png'); }, _fonts: loadFonts, _layout: layoutText};
