// Diagram editor (IA v3, build session 11). A full-screen layer opened from Scenes ("Make a diagram"): Studio.diagramEditor.open({beat}).
// The document is NODES + LINKS + a reveal order (studio/diagram_doc.py). Every pixel on the canvas is a PNG from the server's real renderer (diagram.render_frame, the one Render uses),
// so the editor cannot differ from the video; the SVG on top only draws handles (drag a node, drag from its edge to link, double-click a link to bend). Styles reuse card_page.css (.cd-*).
(window.__off = window.__off || {})['diagram'] && window.__off['diagram'].forEach(f => f());
const __mine = window.__off['diagram'] = [];
const on = (t, ev, fn, o) => { t.addEventListener(ev, fn, o); __mine.push(() => t.removeEventListener(ev, fn, o)); };
const Studio = window.Studio = window.Studio || {}, VS = window.VS;
const {esc, fileURL, clamp, hhmm, stripFence, typingIn, download, clip} = window.EditorKit;
const toast = (kind, title, text, o) => Studio.toast && Studio.toast(Object.assign({kind, title, text: text || ''}, o || {}));
const online = () => !(Studio.conn && Studio.conn.state !== 'connected');
const reduced = () => VS && VS.reduced && VS.reduced();
const info = (t, d) => VS.infoBtn(t, d).replace('<button ', '<button data-vs-offline-ok ');
const $ = s => rootEl && rootEl.querySelector(s), $$ = s => rootEl ? [...rootEl.querySelectorAll(s)] : [];
const clone = o => JSON.parse(JSON.stringify(o));
let E = null, rootEl = null, dlg = null, onKey = null, chkT = null, draftT = null, draftBusy = false, chkSeq = 0, playT = null;

async function call(a) {
  try {
    const r = await Promise.race([(window.Studio && Studio.guard ? Studio.guard('diagram', x => server.act(x), a) : server.act(a)), new Promise((_, rej) => setTimeout(() => rej(new Error('timeout')), 60000))]);
    if (!r || typeof r !== 'object') throw new Error('not delivered');
    Studio.ok && Studio.ok('diagram'); return r;
  } catch (e) { Studio.fail && Studio.fail('diagram'); return {ok: false, error: 'The server did not answer. Nothing was changed.', offline: true}; }
}
const IC = {back: '<path d="M15 6l-6 6 6 6"/>', json: '<path d="M9 5H7.5A1.5 1.5 0 0 0 6 6.5v3A2 2 0 0 1 4.5 12 2 2 0 0 1 6 14v3.5A1.5 1.5 0 0 0 7.5 19H9M15 5h1.5A1.5 1.5 0 0 1 18 6.5v3a2 2 0 0 0 1.5 2.5A2 2 0 0 0 18 14v3.5a1.5 1.5 0 0 1-1.5 1.5H15"/>',
  node: '<rect x="4.5" y="7" width="15" height="10" rx="2"/>', pipe: '<path d="M4 15h6l4-6h6"/><circle cx="4" cy="15" r="1.2"/><circle cx="20" cy="9" r="1.2"/>', tank: '<path d="M6 5.5h12v13H6z"/><path d="M6 12c2-1.3 4 1.3 6 0s4-1.3 6 0"/>', valve: '<path d="M5 6l14 12V6L5 18z"/>', arrow: '<path d="M4 12h14M13 6l6 6-6 6"/>', label: '<path d="M6 7V5.5h12V7M12 5.5V18.5M9.5 18.5h5"/>', arch: '<path d="M4 19v-4a8 8 0 0 1 16 0v4"/>', ground: '<path d="M3 10h18v9H3z"/><path d="M7 10l3 4M13 10l3 4"/>', dimension: '<path d="M4 12h16M4 8v8M20 8v8"/>',
  grid: '<path d="M4.5 9h15M4.5 15h15M9 4.5v15M15 4.5v15"/>', undo: '<path d="M9 7L5 11l4 4M5 11h8a5 5 0 0 1 0 10h-2"/>', redo: '<path d="M15 7l4 4-4 4M19 11h-8a5 5 0 0 0 0 10h2"/>', copy: '<rect x="8.5" y="8.5" width="10" height="11" rx="2"/><path d="M15.5 8.5V6.5a2 2 0 0 0-2-2h-7a2 2 0 0 0-2 2v8a2 2 0 0 0 2 2h2"/>', play: '<path d="M8 5.5v13l10.5-6.5z"/>', stop: '<rect x="7" y="7" width="10" height="10" rx="1.5"/>',
  warn: '<path d="M12 4.5l8 14H4z"/><path d="M12 10v4M12 16.4v.1"/>', ok: '<circle cx="12" cy="12" r="8.5"/><path d="M8.5 12.2l2.4 2.4 4.6-4.9"/>', trash: '<path d="M5 7h14M10 7V5h4v2M7 7l1 12h8l1-12"/>', up: '<path d="M6 14l6-6 6 6"/>', down: '<path d="M6 10l6 6 6-6"/>', layout: '<rect x="4" y="5" width="6" height="5" rx="1"/><rect x="14" y="5" width="6" height="5" rx="1"/><rect x="9" y="14" width="6" height="5" rx="1"/>', download: '<path d="M12 4.5v11M7.5 11l4.5 4.5 4.5-4.5M5 19h14"/>', plus: '<path d="M12 5v14M5 12h14"/>', minus: '<path d="M5 12h14"/>', swap: '<path d="M7 8h11l-3-3M17 16H6l3 3"/>', fit: '<path d="M5 9V5h4M15 5h4v4M19 15v4h-4M9 19H5v-4"/>'};
const ic = (k, s) => `<svg class="cd-ic" width="${s || 16}" height="${s || 16}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${IC[k] || ''}</svg>`;
const KITS = [['node', 'Node', 'A box with a name: a place, a thing, a tank on the plan'], ['pipe', 'Pipe', 'Link tool: click one node, then another (or drag from a node edge) to join them with a pipe'], ['tank', 'Tank', 'A tank whose water level fills during the reveal'], ['valve', 'Valve', 'A valve or junction symbol'],
  ['arrow', 'Arrow', 'Link tool: like Pipe but a thin arrow'], ['label', 'Label', 'Free text'], ['arch', 'Arch', 'A semicircle arch'], ['ground', 'Ground', 'A strip of earth'], ['dimension', 'Dimension', 'A measuring line with end ticks']];
const NODE_LABEL = {node: 'Node', tank: 'Tank', valve: 'Valve', label: 'Label', arch: 'Arch', ground: 'Ground', dimension: 'Dimension'};

// ------------------------------------------------------------------ document helpers
const snapshot = () => JSON.stringify(E.doc);
const dirty = () => E && snapshot() !== E.baseline;
const node = id => E.doc.nodes.find(n => n.id === id), link = id => E.doc.links.find(l => l.id === id);
const sizeOf = n => { const d = E.sizes[n.kind] || [24, 10]; return [n.w || d[0], n.h || d[1]]; };
const boxOf = n => { const [w, h] = sizeOf(n); return [n.x == null ? 0 : n.x, n.y == null ? 0 : n.y, w, h]; };
const nameOf = id => { const n = node(id); return n ? (n.text || n.id) : id; };
const labelOf = it => it.type === 'node' ? (node(it.id).text || NODE_LABEL[node(it.id).kind] + ' ' + it.id) : (() => { const l = link(it.id); return `Link: ${nameOf(l.from)} → ${nameOf(l.to)}`; })();
function nid(prefix) { const ids = new Set([...E.doc.nodes, ...E.doc.links].map(x => x.id)); let i = 1; while (ids.has(prefix + i)) i++; return prefix + i; }
const sel = () => E.sel && (E.sel.type === 'node' ? node(E.sel.id) : link(E.sel.id));
const snapV = v => E.snap ? Math.round(v / 2) * 2 : Math.round(v * 10) / 10;
function chip(state, why) {
  E.chip = {state, why}; const c = $('#cd-chip'); if (!c) return; const T = {clean: 'No changes yet', edited: 'Edited, draft not saved', saving: 'Saving draft…', saved: 'Draft saved ' + hhmm(), error: 'Not saved: ' + (why || 'the draft could not be written'), used: 'Used on beat ' + E.beat + ' · ' + hhmm()};
  c.dataset.s = state; c.querySelector('span').textContent = T[state] || ''; const r = $('#cd-retry'); if (r) r.hidden = state !== 'error';
}
function commit(label, o) {
  o = o || {}; if (!E.hist.push(snapshot())) return; E.log.unshift({label, json: E.hist.cur, t: Date.now() / 1000}); E.log.length = Math.min(E.log.length, 40); E.frames = null; afterChange(o);
}
function afterChange(o) {
  o = o || {}; chip('edited'); drawAll(o); schedCheck(60); clearTimeout(draftT); draftT = setTimeout(saveDraft, 1100);
}
function restoreSnap(j) { E.doc = JSON.parse(j); if (E.sel && !sel()) E.sel = null; E.frames = null; afterChange(); }
function undo() { const j = E.hist.undoStep(); if (j) restoreSnap(j); }
function redo() { const j = E.hist.redoStep(); if (j) restoreSnap(j); }

// ------------------------------------------------------------------ server check (compiled picture, errors, routes)
function schedCheck(ms) { clearTimeout(chkT); chkT = setTimeout(runCheck, ms); }
async function runCheck() {
  if (!E) return; const seq = ++chkSeq; const r = await call({op: 'check', doc: E.doc, strict: false}); if (!E || seq !== chkSeq) return;
  if (r.ok === false) { E.chk = {valid: false, errors: [{path: '', msg: r.error, id: ''}], warnings: [], routes: {}, png: E.chk && E.chk.png}; } else E.chk = Object.assign({}, r, {png: r.png || (E.chk && E.chk.png)});
  drawImg(); drawOverlay(); drawElems(); drawWarn(); drawReveal(); drawPanel(true); drawBar(); onOffline();
}
function errFor(id) { return ((E.chk && E.chk.errors) || []).filter(e => e.id === id); }

// ------------------------------------------------------------------ canvas: picture + SVG handles
const U = e => { const r = $('#cd-stage').getBoundingClientRect(); return [(e.clientX - r.left) / r.width * 160, (e.clientY - r.top) / r.height * 90]; };
function drawImg() {
  const im = $('#cd-img'); if (!im) return; const c = E.chk; im.dataset.stale = c && c.valid ? '0' : '1';
  if (E.playing) return; if (c && c.png && im.getAttribute('src') !== c.png) im.src = c.png;
  const m = $('#cd-msg'); if (m) m.hidden = !!(c && c.valid); if (m && c && !c.valid) m.innerHTML = `${ic('warn', 14)} <span>${c.errors.length ? esc(c.errors[0].msg) : 'The diagram cannot be drawn yet'}${c.errors.length > 1 ? ` (+${c.errors.length - 1} more)` : ''}. The picture shows the last drawing that worked.</span>`;
}
function drawOverlay() {
  const svg = $('#cd-ov'); if (!svg) return; const routes = (E.chk && E.chk.routes) || {}; let h = '';
  if (E.grid) for (let x = 10; x < 160; x += 10) h += `<path class="dg-gl" d="M${x} 0V90"/>`; if (E.grid) for (let y = 10; y < 90; y += 10) h += `<path class="dg-gl" d="M0 ${y}H160"/>`;
  for (const l of E.doc.links) {
    const pts = routes[l.id]; if (!pts) continue; const s = E.sel && E.sel.type === 'link' && E.sel.id === l.id, bad = errFor(l.id).length;
    h += `<polyline class="dg-lk${s ? ' is-sel' : ''}${bad ? ' is-bad' : ''}" data-l="${l.id}" points="${pts.map(p => p.map(v => +v.toFixed(2)).join(',')).join(' ')}"/>`;
    if (s && l.route !== 'elbow') { const m = pts[Math.floor(pts.length / 2)]; h += `<circle class="dg-bend" data-bend="${l.id}" cx="${m[0]}" cy="${m[1]}" r="1.7"/>`; }
  }
  for (const n of E.doc.nodes) {
    const [x, y, w, hh] = boxOf(n), s = E.sel && E.sel.type === 'node' && E.sel.id === n.id, bad = errFor(n.id).length;
    h += `<g class="dg-nd${s ? ' is-sel' : ''}${bad ? ' is-bad' : ''}${E.linkFrom === n.id ? ' is-from' : ''}"><rect class="dg-nb" data-n="${n.id}" x="${x}" y="${y}" width="${w}" height="${hh}"/><rect class="dg-ne" data-e="${n.id}" x="${x - 1.2}" y="${y - 1.2}" width="${w + 2.4}" height="${hh + 2.4}"/>${s ? `<rect class="dg-rz" data-rz="${n.id}" x="${x + w - 1.5}" y="${y + hh - 1.5}" width="3" height="3"/>` : ''}</g>`;
  }
  if (E.drag && E.drag.mode === 'link') h += `<line class="dg-rb" x1="${E.drag.x0}" y1="${E.drag.y0}" x2="${E.drag.x}" y2="${E.drag.y}"/>`;
  svg.innerHTML = h;
}
function pick(e) { const t = document.elementFromPoint(e.clientX, e.clientY); return t && t.closest ? t : null; }
function onDown(e) {
  if (e.button !== 0 || E.playing) return; const t = e.target, [px, py] = U(e), st = $('#cd-stage'); const d = t.dataset || {};
  if (E.tool && (d.n || d.e)) { e.preventDefault(); linkClick(d.n || d.e); return; }
  if (E.tool) { E.tool = null; drawKit(); drawBar(); }
  if (d.bend) { e.preventDefault(); st.setPointerCapture(e.pointerId); E.drag = {mode: 'bend', id: d.bend, before: snapshot()}; return; }
  if (d.rz) { e.preventDefault(); st.setPointerCapture(e.pointerId); const n = node(d.rz); E.drag = {mode: 'resize', id: n.id, before: snapshot(), x0: boxOf(n)[0], y0: boxOf(n)[1]}; return; }
  if (d.e && !d.n) { e.preventDefault(); st.setPointerCapture(e.pointerId); const n = node(d.e), b = boxOf(n); E.drag = {mode: 'link', from: n.id, x0: px, y0: py, x: px, y: py}; select({type: 'node', id: n.id}); return; }
  if (d.n) { e.preventDefault(); st.setPointerCapture(e.pointerId); const n = node(d.n), b = boxOf(n); select({type: 'node', id: n.id}); E.drag = {mode: 'move', id: n.id, ox: px - b[0], oy: py - b[1], before: snapshot(), moved: false, sx: px, sy: py}; return; }
  if (d.l) { e.preventDefault(); select({type: 'link', id: d.l}); return; }
  select(null);
}
function onMove(e) {
  const d = E.drag; if (!d) return; const [px, py] = U(e);
  if (d.mode === 'move') { const n = node(d.id); if (!d.moved && Math.hypot(px - d.sx, py - d.sy) < 0.6) return; d.moved = true; const [, , w, h] = boxOf(n); n.x = clamp(snapV(px - d.ox), 0, 160 - w); n.y = clamp(snapV(py - d.oy), 0, 90 - h); drawOverlay(); drawPanel(true); schedCheck(70); }
  else if (d.mode === 'resize') { const n = node(d.id), [x, y] = boxOf(n); n.w = +clamp(snapV(px - x), 3, 160 - x).toFixed(1); n.h = +clamp(snapV(py - y), 0, 90 - y).toFixed(1); if (n.kind === 'dimension') n.h = 0; drawOverlay(); drawPanel(true); schedCheck(70); }
  else if (d.mode === 'bend') { const l = link(d.id); l.bend = [+clamp(px, 0, 160).toFixed(1), +clamp(py, 0, 90).toFixed(1)]; if (l.route === 'elbow') l.route = 'curve'; schedCheck(70); drawOverlay(); }
  else if (d.mode === 'link') { d.x = px; d.y = py; drawOverlay(); }
}
function onUp(e) {
  const d = E && E.drag; if (!d) return; E.drag = null; try { $('#cd-stage').releasePointerCapture(e.pointerId); } catch (x) { }
  if (d.mode === 'link') { const t = pick(e), to = t && t.dataset && (t.dataset.n || t.dataset.e); if (to && to !== d.from) addLink(d.from, to); else drawOverlay(); return; }
  if (d.mode === 'move' && !d.moved) { drawOverlay(); return; }
  commit(d.mode === 'move' ? 'Moved ' + nameOf(d.id) : d.mode === 'resize' ? 'Resized ' + nameOf(d.id) : 'Bent link');
}
function linkClick(id) {
  if (!E.linkFrom) { E.linkFrom = id; drawOverlay(); drawBar(); return; }
  if (E.linkFrom === id) { E.linkFrom = null; drawOverlay(); drawBar(); return; } const from = E.linkFrom; E.linkFrom = null; addLink(from, id);
}
function addLink(from, to) {
  if (E.doc.links.length >= E.limits.links) { toast('error', `At most ${E.limits.links} links`, 'Delete one first.'); return; }
  const l = {id: nid('l'), from, to, kind: E.tool === 'arrow' ? 'arrow' : 'pipe', label: '', thickness: E.tool === 'arrow' ? 2 : 3, route: 'straight', flow: false, head: 'end', pressure: false, bend: null};
  E.doc.links.push(l); E.doc.reveal.push(l.id); E.sel = {type: 'link', id: l.id}; E.tab = 'item'; commit('Linked ' + nameOf(from) + ' to ' + nameOf(to));
}
function select(s) { E.sel = s; if (s) { E.tab = E.tab === 'item' || !E.tab ? 'item' : E.tab; } drawElems(); drawOverlay(); drawPanel(); drawTabs(); }
function addNode(kind) {
  if (E.doc.nodes.length >= E.limits.nodes) { toast('error', `At most ${E.limits.nodes} nodes`, 'Delete one first.'); return; }
  const [w, h] = E.sizes[kind], k = E.doc.nodes.length; let x = 12 + (k * 22) % 120, y = 20 + Math.floor(k * 22 / 120) * 18;
  y = Math.min(y, 90 - 12 - h); const n = {id: nid(kind === 'node' ? 'n' : kind.slice(0, 1)), kind, x, y, w: 0, h: 0, text: kind === 'ground' ? '' : NODE_LABEL[kind], size: 3.5, color: 'ink', fill: null, level: 0.7};
  if (kind === 'valve') n.text = '';
  E.doc.nodes.push(n); E.doc.reveal.push(n.id); E.sel = {type: 'node', id: n.id}; E.tab = 'item'; commit('Added ' + NODE_LABEL[kind].toLowerCase()); focusField('#dg-f-text');
}
function delItem(s) {
  if (!s) return; if (s.type === 'node') { const n = node(s.id); if (!n) return; const lost = E.doc.links.filter(l => l.from === s.id || l.to === s.id); E.doc.nodes = E.doc.nodes.filter(x => x.id !== s.id); E.doc.reveal = E.doc.reveal.filter(x => x !== s.id); commit('Deleted ' + (n.text || n.id)); if (lost.length) toast('info', `${lost.length} link${lost.length === 1 ? '' : 's'} lost an end`, 'They show a red chip. Delete them or Ctrl Z.', {key: 'dg-dang'}); else toast('ok', 'Deleted', 'Press Ctrl Z to bring it back.', {key: 'dg-del'}); }
  else { E.doc.links = E.doc.links.filter(x => x.id !== s.id); E.doc.reveal = E.doc.reveal.filter(x => x !== s.id); commit('Deleted link'); toast('ok', 'Link deleted', 'Press Ctrl Z to bring it back.', {key: 'dg-del'}); }
  E.sel = null; drawAll();
}
function dupNode(id) { const n = node(id); if (!n || E.doc.nodes.length >= E.limits.nodes) return; const c = clone(n); c.id = nid(c.id.replace(/\d+$/, '') || 'n'); c.x = +clamp((n.x || 0) + 4, 0, 150).toFixed(1); c.y = +clamp((n.y || 0) + 4, 0, 80).toFixed(1); E.doc.nodes.push(c); E.doc.reveal.push(c.id); E.sel = {type: 'node', id: c.id}; commit('Duplicated'); }
function nudge(dx, dy) { const s = E.sel; if (!s || s.type !== 'node') return; const n = node(s.id), [, , w, h] = boxOf(n); n.x = +clamp((n.x || 0) + dx, 0, 160 - w).toFixed(1); n.y = +clamp((n.y || 0) + dy, 0, 90 - h).toFixed(1); commit('Moved ' + nameOf(n.id)); }
function focusField(s) { setTimeout(() => { const f = $(s); if (f) { f.focus(); if (f.select) f.select(); } }, 30); }

// ------------------------------------------------------------------ dialogs
function closeDlg(v) { if (!dlg) return; const d = dlg; dlg = null; document.removeEventListener('keydown', d.key, true); d.el.remove(); if (d.ret && d.ret.isConnected) d.ret.focus(); d.res(v); }
function openDlg(o) {
  closeDlg('cancel'); const ret = document.activeElement;
  return new Promise(res => {
    const el = document.createElement('div'); el.className = 'cd-over'; el.setAttribute('role', 'dialog'); el.setAttribute('aria-modal', 'true'); el.setAttribute('aria-labelledby', 'dg-dt');
    el.innerHTML = `<div class="cd-over__c"><h2 id="dg-dt">${esc(o.title)}</h2><p>${o.body || ''}</p>${o.extra || ''}<div class="cd-over__b">${o.buttons.map(([k, l, c]) => `<button class="vs-btn vs-btn--${c}" type="button" data-k="${k}">${esc(l)}</button>`).join('')}</div></div>`; (rootEl || document.body).appendChild(el);
    const key = e => { if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); closeDlg('cancel'); } else if (e.key === 'Enter' && e.target.matches('input') && o.enter) { e.preventDefault(); e.stopPropagation(); closeDlg({k: o.enter, v: el.querySelector('input').value}); } else if (e.key === 'Tab') { const f = [...el.querySelectorAll('button:not([disabled]),input')], i = f.indexOf(document.activeElement); e.preventDefault(); f[(i + (e.shiftKey ? f.length - 1 : 1) + f.length) % f.length].focus(); } e.stopPropagation(); };
    document.addEventListener('keydown', key, true); dlg = {el, key, res, ret};
    el.querySelectorAll('.cd-over__b button').forEach(b => b.onclick = () => closeDlg(o.input ? {k: b.dataset.k, v: (el.querySelector('input') || {}).value} : b.dataset.k));
    (el.querySelector('input') || el.querySelector(`[data-k="${o.first}"]`) || el.querySelector('button')).focus();
  });
}

// ------------------------------------------------------------------ page
function shell() {
  return `<header class="cd-top"><button class="vs-btn vs-btn--ghost" id="cd-back" type="button" data-vs-offline-ok>${ic('back', 16)}<span>Back to Scenes</span></button><h1 class="cd-title">Diagram editor <span>· beat <b id="cd-beatn"></b></span>${info('A diagram is made of nodes (boxes, tanks, valves, labels) joined by links (pipes, arrows). The reveal order says what appears when. What you see is drawn by the same renderer as the video.', 'diagram-editor')}</h1>
    <span class="cd-chip" id="cd-chip" role="status" aria-live="polite" data-s="clean"><span>No changes yet</span></span><button class="vs-btn vs-btn--ghost vs-btn--sm" id="cd-retry" type="button" hidden>Retry</button><span class="cd-sp"></span>
    <button class="vs-btn vs-btn--secondary" id="cd-paste" type="button">${ic('json', 14)}<span>Paste JSON</span></button><button class="vs-btn vs-btn--primary" id="cd-done" type="button"><span>Done, use this diagram</span></button></header>
  <div class="cd-body"><aside class="cd-left col" aria-label="Kit, elements and reveal order"><div class="cd-h"><span class="vs-cap">Kit</span>${info('Click a shape to add it. Pipe and Arrow are link tools: click one node, then another. You can also drag from the edge of a node to another node.', 'diagram-kit')}</div><div class="cd-kit" id="dg-kit" role="toolbar" aria-label="Add to the diagram"></div>
    <div class="cd-h"><span class="vs-cap" id="dg-count">Elements</span>${info('Nodes and links you can select. A link with a missing end shows a red chip: delete it or join it to a node again.', 'diagram-elements')}</div>
    <input class="cd-in" id="dg-q" type="search" placeholder="Filter (press /)" aria-label="Filter elements" data-vs-offline-ok><div class="cd-layers" id="dg-elems" role="listbox" aria-label="Elements"></div>
    <div class="cd-h"><span class="vs-cap">Reveal order</span>${info('The order things appear in the video, one after another. Drag a row, or press Alt Up / Alt Down. Elements outside the list are there from the first frame.', 'diagram-reveal')}</div><div class="cd-layers" id="dg-reveal" aria-label="Reveal order"></div><div class="dg-step" id="dg-step"></div>
    <div class="cd-h"><span class="vs-cap">Saved designs</span>${info('A design is a whole diagram you can use again in any video. Click one to use it here.', 'diagram-designs')}</div><div id="dg-designs"></div>
    <div class="cd-h"><span class="vs-cap">Starting points</span></div><div id="dg-starts" class="dg-starts"></div></aside>
  <main class="cd-mid col" aria-label="Canvas"><div class="cd-stagew" id="cd-stagew"><div class="cd-stage dg-stage" id="cd-stage" tabindex="0" role="application" aria-label="Diagram canvas" aria-describedby="dg-help" style="aspect-ratio:16/9;--asp:1.7778"><img id="cd-img" alt="The diagram as it will be drawn in the video" draggable="false"><svg id="cd-ov" viewBox="0 0 160 90" preserveAspectRatio="none" aria-hidden="true"></svg></div></div>
    <div class="dg-msg cd-wchip" id="cd-msg" role="status" hidden></div>
    <section class="dg-beat" aria-label="What is said while this diagram is on screen"><div class="vs-cap">Beat <span id="dg-bn"></span> says (about <span id="dg-bs"></span> s)</div><p id="dg-bt"></p></section>
    <p class="cd-hint" id="dg-help">Drag a node to move it · drag from a node edge to add a link · double-click a link to bend it · Space plays the reveal</p>
    <div class="cd-bar" id="cd-bar"></div><div class="cd-warn" id="cd-warn" role="status" aria-live="polite"></div></main>
  <aside class="cd-right col" aria-label="Item settings"><div class="cd-tabs" role="tablist" aria-label="Diagram settings">${[['item', 'Item'], ['json', 'JSON'], ['docs', 'Docs'], ['ai', 'Ask AI'], ['hist', 'History']].map(([k, l]) => `<button class="cd-tab" role="tab" type="button" id="cd-t-${k}" data-tab="${k}" aria-selected="false" aria-controls="cd-p-${k}">${l}</button>`).join('')}</div>
    ${['item', 'json', 'docs', 'ai', 'hist'].map(k => `<div class="cd-pane" id="cd-p-${k}" role="tabpanel" aria-labelledby="cd-t-${k}" hidden></div>`).join('')}</aside></div>`;
}
function drawAll(o) { o = o || {}; drawElems(); drawReveal(); drawOverlay(); drawBar(); drawJson(o.fromJson); drawHist(); drawWarn(); if (!o.keepPanel) drawPanel(); drawImg(); }
function drawKit() {
  $('#dg-kit').innerHTML = KITS.map(([k, l, tip]) => `<button class="cd-kb" type="button" data-kit="${k}" aria-label="${l}" data-vs-tip="${esc(tip)}"${(k === 'pipe' || k === 'arrow') ? ` aria-pressed="${E.tool === k}"` : ''}>${ic(k, 18)}</button>`).join('');
  $$('[data-kit]').forEach(b => b.onclick = () => { const k = b.dataset.kit; if (k === 'pipe' || k === 'arrow') { E.tool = E.tool === k ? null : k; E.linkFrom = null; drawKit(); drawBar(); drawOverlay(); } else addNode(k); });
}
function drawElems() {
  const el = $('#dg-elems'); if (!el) return; const q = ($('#dg-q').value || '').toLowerCase(), n = E.doc.nodes.length, m = E.doc.links.length; $('#dg-count').textContent = `Elements · ${n} node${n === 1 ? '' : 's'}, ${m} link${m === 1 ? '' : 's'}`;
  const rows = [...E.doc.nodes.map(x => ({type: 'node', id: x.id, kind: x.kind})), ...E.doc.links.map(x => ({type: 'link', id: x.id, kind: x.kind}))].filter(r => !q || (labelOf(r) + ' ' + r.kind).toLowerCase().includes(q) || (q === 'link' && r.type === 'link') || (q === 'node' && r.type === 'node'));
  el.innerHTML = rows.length ? rows.map(r => { const s = E.sel && E.sel.id === r.id, bad = errFor(r.id); return `<div class="cd-lrow${s ? ' is-sel' : ''}" role="option" id="dg-el-${r.id}" aria-selected="${!!s}" tabindex="${s ? 0 : -1}" data-t="${r.type}" data-id="${r.id}"><span class="cd-lt">${ic(r.type === 'link' ? (r.kind === 'arrow' ? 'arrow' : 'pipe') : r.kind, 16)}</span><span class="cd-ln">${esc(labelOf(r))}</span>${bad.length ? `<span class="dg-err" title="${esc(bad[0].msg)}">${ic('warn', 13)}<span>${r.type === 'link' ? 'missing end' : 'problem'}</span></span>` : ''}</div>`; }).join('') : `<p class="cd-mut">${q ? 'Nothing matches.' : 'Empty. Add a node from the Kit, or use a starting point.'}</p>`;
  if (E.doc.imported) el.innerHTML += `<div class="dg-imp" id="dg-imp"><span>${ic('warn', 13)} Imported part: ${E.doc.imported.elements.length} elements, ${E.doc.imported.steps.length} steps (old format, not editable here)</span><button class="vs-btn vs-btn--ghost vs-btn--sm" type="button" id="dg-impx" data-vs-tip="Delete the imported part and keep only nodes and links">Remove</button></div>`;
  el.querySelectorAll('.cd-lrow').forEach(r => r.onclick = () => select({type: r.dataset.t, id: r.dataset.id}));
  const ix = $('#dg-impx'); if (ix) ix.onclick = async () => { const c = await openDlg({title: 'Remove the imported part?', body: `It holds ${E.doc.imported.elements.length} drawn elements from the old editor. Ctrl Z brings it back.`, buttons: [['go', 'Remove it', 'primary'], ['cancel', 'Keep it', 'ghost']], first: 'cancel'}); if (c !== 'go') return; E.doc.imported = null; commit('Removed the imported part'); };
}
function drawReveal() {
  const el = $('#dg-reveal'); if (!el) return; const all = new Set([...E.doc.nodes, ...E.doc.links].map(x => x.id)), inR = E.doc.reveal.filter(i => all.has(i) || true), out = [...all].filter(i => !E.doc.reveal.includes(i));
  const row = (id, i) => { const ok = all.has(id), r = {type: node(id) ? 'node' : 'link', id}; return `<div class="cd-lrow dg-rv${E.sel && E.sel.id === id ? ' is-sel' : ''}" tabindex="0" draggable="true" data-id="${id}" data-i="${i}" role="listitem"><span class="cd-lt vs-num">${i + 1}.</span><span class="cd-ln">${ok ? esc(labelOf(r)) : esc(id) + ' (gone)'}</span><button class="vs-ibtn" type="button" data-rm="${id}" aria-label="Show from the first frame instead" data-vs-tip="Show from the start">${ic('minus', 13)}</button></div>`; };
  el.innerHTML = (inR.length ? inR.map(row).join('') : '<p class="cd-mut">Nothing is revealed one by one: everything is there from the first frame.</p>') + (out.length ? `<p class="cd-mut dg-from">From the first frame:</p>` + out.map(id => `<div class="cd-lrow" data-id="${id}"><span class="cd-ln">${esc(labelOf({type: node(id) ? 'node' : 'link', id}))}</span><button class="vs-ibtn" type="button" data-add="${id}" aria-label="Reveal it in the order" data-vs-tip="Add to the reveal">${ic('plus', 13)}</button></div>`).join('') : '');
  el.querySelectorAll('[data-rm]').forEach(b => b.onclick = e => { e.stopPropagation(); E.doc.reveal = E.doc.reveal.filter(x => x !== b.dataset.rm); commit('Shown from the start'); });
  el.querySelectorAll('[data-add]').forEach(b => b.onclick = () => { E.doc.reveal.push(b.dataset.add); commit('Added to the reveal'); });
  el.querySelectorAll('.dg-rv').forEach(r => { r.onclick = e => { if (!e.target.closest('button') && (node(r.dataset.id) || link(r.dataset.id))) select({type: node(r.dataset.id) ? 'node' : 'link', id: r.dataset.id}); }; });
  let dragId = null; el.ondragstart = e => { const r = e.target.closest('.dg-rv'); if (!r) return; dragId = r.dataset.id; e.dataTransfer.effectAllowed = 'move'; e.dataTransfer.setData('text/plain', dragId); r.classList.add('is-drag'); };
  el.ondragover = e => { if (!dragId) return; e.preventDefault(); el.querySelectorAll('.is-over').forEach(x => x.classList.remove('is-over')); const r = e.target.closest('.dg-rv'); if (r) r.classList.add('is-over'); };
  el.ondrop = e => { e.preventDefault(); const r = e.target.closest('.dg-rv'); if (!dragId || !r) return; const a = E.doc.reveal, f = a.indexOf(dragId), t = a.indexOf(r.dataset.id); dragId = null; if (f < 0 || t < 0 || f === t) { drawReveal(); return; } const [m] = a.splice(f, 1); a.splice(t, 0, m); commit('Reordered the reveal'); };
  el.ondragend = () => { dragId = null; el.querySelectorAll('.is-drag,.is-over').forEach(x => x.classList.remove('is-drag', 'is-over')); };
  el.onkeydown = e => { const r = e.target.closest('.dg-rv'); if (!r || !e.altKey || (e.key !== 'ArrowUp' && e.key !== 'ArrowDown')) return; e.preventDefault(); e.stopPropagation(); const a = E.doc.reveal, i = a.indexOf(r.dataset.id), j = i + (e.key === 'ArrowUp' ? -1 : 1); if (j < 0 || j >= a.length) return; [a[i], a[j]] = [a[j], a[i]]; commit('Reordered the reveal'); const nr = el.querySelector(`.dg-rv[data-id="${r.dataset.id}"]`); if (nr) nr.focus(); };
  const st = $('#dg-step'); st.innerHTML = `<label class="cd-f"><span class="cd-lab">Seconds between reveal steps <output>${E.doc.step}</output></span><input class="cd-rng" id="dg-stepr" type="range" min="0.2" max="5" step="0.1" value="${E.doc.step}" aria-label="Seconds between reveal steps"></label><div class="cd-jb"><button class="vs-btn vs-btn--ghost vs-btn--sm" type="button" id="dg-fit" data-vs-tip="Spread the reveal over this beat's narration (it ends 1.5 s before the beat does)">${ic('fit', 14)}<span>Fit to beat (${Math.round(E.beat_s)} s)</span></button></div>`;
  const r = $('#dg-stepr'); r.oninput = () => { E.doc.step = +r.value; r.closest('.cd-f').querySelector('output').textContent = r.value; }; r.onchange = () => commit('Reveal speed'); $('#dg-fit').onclick = fitBeat;
}
async function fitBeat() { const r = await call({op: 'fit', beat: E.beat, doc: E.doc}); if (r.ok === false) { toast('error', 'Not fitted', r.error); return; } E.doc.step = r.step; commit('Fitted to the beat'); toast('ok', `Step set to ${r.step} s`, `The reveal ends about 1.5 s before the beat's ${Math.round(r.est_s)} s.`, {key: 'dg-fit'}); }
function drawBar() {
  const b = $('#cd-bar'); if (!b) return; const off = !online();
  b.innerHTML = `<button class="vs-btn vs-btn--ghost vs-btn--sm" id="dg-undo" type="button" ${E.hist.undo.length ? '' : 'disabled data-vs-tip="Nothing to undo"'}>${ic('undo', 14)}<span>Undo</span></button><button class="vs-btn vs-btn--ghost vs-btn--sm" id="dg-play" type="button" aria-pressed="${!!E.playing}" ${(E.chk && E.chk.valid) ? '' : 'disabled data-vs-tip="Fix the red items first"'}>${ic(E.playing ? 'stop' : 'play', 14)}<span>${E.playing ? 'Stop' : 'Play reveal'}</span></button>
    <button class="vs-btn vs-btn--ghost vs-btn--sm" id="dg-snap" type="button" aria-pressed="${!!E.snap}">${ic('grid', 14)}<span>Grid snap</span></button><button class="vs-btn vs-btn--ghost vs-btn--sm" id="dg-gridb" type="button" aria-pressed="${!!E.grid}" data-vs-tip="Show a grid every 10 units (editor only)"><span>Show grid</span></button>
    <button class="vs-btn vs-btn--ghost vs-btn--sm" id="dg-gif" type="button" data-vs-tip="${online() && Studio.gifStudio ? 'Make a GIF of the reveal (uses the diagram saved on this beat)' : 'Needs the server'}"${online() && Studio.gifStudio ? '' : ' disabled'}>${ic('play', 14)}<span>Make GIF</span></button><button class="vs-btn vs-btn--ghost vs-btn--sm" id="dg-lay" type="button" data-vs-tip="Place nodes in columns following the links (Shift: only nodes that have no place yet)">${ic('layout', 14)}<span>Auto-layout</span></button><button class="vs-btn vs-btn--ghost vs-btn--sm" id="dg-ord" type="button" data-vs-tip="Reveal things in the order the beat's narration mentions them">${ic('up', 14)}<span>Order by the text</span></button><button class="vs-btn vs-btn--ghost vs-btn--sm" id="dg-rec" type="button" data-vs-tip="Use the video's Look colours for the paper and the ink">${ic('ok', 14)}<span>Look colours</span></button><button class="vs-btn vs-btn--ghost vs-btn--sm" id="dg-dupn" type="button" data-vs-tip="Copy this diagram to the next beat that has nothing yet">${ic('plus', 14)}<span>To next beat</span></button>${E.tool ? `<span class="dg-tool" role="status">${E.linkFrom ? 'Now click the node to join it to' : 'Click the first node'} · Esc cancels</span>` : ''}`;
  $('#dg-undo').onclick = undo; $('#dg-play').onclick = togglePlay; $('#dg-snap').onclick = () => { E.snap = !E.snap; drawBar(); }; $('#dg-gridb').onclick = () => { E.grid = !E.grid; drawBar(); drawOverlay(); };
  $('#dg-gif').onclick = () => { if (!Studio.gifStudio) return; if (dirty()) toast('info', 'The GIF uses the diagram saved on this beat', 'Changes you have not saved with Done are not in it.', {key: 'dg-gif'}); Studio.gifStudio.open({from: 'Diagram editor', source: {type: 'anim', beat: E.beat}}); }; $('#dg-lay').onclick = e => layout(!e.shiftKey); $('#dg-dupn').onclick = dupNext; $('#dg-ord').onclick = orderByText; $('#dg-rec').onclick = recolour;
}
async function layout(all) { const r = await call({op: 'layout', doc: E.doc, all}); if (r.ok === false) { toast('error', 'Not laid out', r.error); return; } E.doc = r.doc; commit('Auto-layout'); toast('ok', 'Nodes placed', 'Ctrl Z undoes it.', {key: 'dg-lay'}); }
async function orderByText() { const r = await call({op: 'order', beat: E.beat, doc: E.doc}); if (r.ok === false) { toast('error', 'Not ordered', r.error); return; } E.doc = r.doc; commit('Reveal order from the text'); toast(r.mentioned ? 'ok' : 'info', r.mentioned ? `${r.mentioned} of ${r.nodes} nodes found in the text` : 'The text names none of the nodes', r.mentioned ? 'The reveal follows the narration. Drag rows to change it.' : 'The order of the list was kept.', {key: 'dg-ord'}); }
async function recolour() { const r = await call({op: 'recolour', doc: E.doc}); if (r.ok === false) { toast('error', 'Not changed', r.error); return; } if (!r.changed) { toast('info', 'Colours unchanged', r.why, {key: 'dg-rec'}); return; } E.doc = r.doc; commit('Look colours'); toast('ok', 'Using the colours of ' + (r.look || 'the look'), 'Ctrl Z undoes it.', {key: 'dg-rec'}); }
async function dupNext() { if (!online()) return; await flushDraft(); const r = await call({op: 'dup_next', beat: E.beat, doc: E.doc}); if (r.ok === false) { toast('info', 'Not copied', r.error); return; } toast('ok', 'Copied to beat ' + r.beat, 'Open it from Scenes to edit.'); }
function drawWarn() {
  const w = $('#cd-warn'); if (!w) return; const ws = ((E.chk && E.chk.warnings) || []), es = (E.chk && E.chk.errors) || [];
  w.innerHTML = es.slice(0, 4).map(e => `<span class="cd-wchip dg-echip">${ic('warn', 13)}${esc(e.msg)}</span>`).join('') + ws.slice(0, 4).map(x => `<span class="cd-wchip">${ic('warn', 13)}${esc(x)}</span>`).join('');
}
function drawTabs() { $$('.cd-tab').forEach(b => { const a = b.dataset.tab === E.tab; b.setAttribute('aria-selected', a); b.tabIndex = a ? 0 : -1; $('#cd-p-' + b.dataset.tab).hidden = !a; }); if (E.tab === 'json') drawJson(); if (E.tab === 'hist') drawHist(); if (E.tab === 'docs') drawDocs(); if (E.tab === 'ai') drawAI(); if (E.tab === 'item') drawPanel(); }
function drawDesigns() {
  const d = $('#dg-designs'); d.innerHTML = (E.designs.length ? E.designs.map(s => `<button class="cd-srow${E.design === s.id ? ' is-on' : ''}" type="button" data-d="${s.id}"><span class="cd-sn">${esc(s.name)}</span><span class="cd-su">${s.doc.nodes.length} nodes</span></button>`).join('') : '<p class="cd-mut">No saved designs yet. Save this one from the Item tab.</p>') + (E.bad.length ? `<p class="cd-mut">${E.bad.length} design file${E.bad.length === 1 ? '' : 's'} could not be read: ${esc(E.bad.join(', '))}</p>` : '');
  d.querySelectorAll('[data-d]').forEach(b => b.onclick = () => { const s = E.designs.find(x => x.id === b.dataset.d); if (s) useDoc(s.doc, s.name, s.id); });
  const st = $('#dg-starts'); st.innerHTML = Object.keys(E.starts).map(k => `<button class="cd-srow" type="button" data-s="${k}"><span class="cd-sn">${esc(E.starts[k].title || (k === 'flow' ? 'Two places, one pipe' : k))}</span>${E.starts[k].imported ? '<span class="cd-su">imported</span>' : ''}</button>`).join(''); st.querySelectorAll('[data-s]').forEach(b => b.onclick = () => useDoc(E.starts[b.dataset.s], '', '', true));
}
async function useDoc(d, name, id, start) { E.doc = Object.assign(clone(d), {name: name || ''}); E.design = id || ''; if (start && !E.doc.imported && E.doc.nodes.length > 1) { const r = await call({op: 'order', beat: E.beat, doc: E.doc}); if (r.ok && r.mentioned > 1) E.doc = r.doc; } E.sel = null; commit(name ? 'Design: ' + name : 'Starting point'); toast('ok', name ? 'Using “' + name + '”' : 'Starting point loaded', 'Ctrl Z undoes it.', {key: 'dg-use'}); }

// ------------------------------------------------------------------ right panel
const fld = (id, label, inner) => `<div class="cd-f"><label class="cd-lab" for="${id}">${label}</label>${inner}</div>`;
const num = (id, v, mn, mx, st) => `<input class="cd-in vs-num" id="${id}" type="number" value="${v}" min="${mn}" max="${mx}" step="${st || 1}" data-vs-offline-ok>`;
function selHtml(id, label, opts, val) { return `<div class="cd-f"><span class="cd-lab" id="${id}-l">${label}</span><div class="vs-select" data-vs="select" id="${id}" aria-labelledby="${id}-l"><span class="vs-select__label">${label}</span><button class="vs-select__btn" type="button"><span class="vs-select__val"></span><span class="vs-select__chev" data-vs-icon="chevron"></span></button><div class="vs-list">${opts.map(([v, l]) => `<div role="option" data-value="${esc(v)}"${String(v) === String(val) ? ' data-selected' : ''} data-label="${esc(l)}">${esc(l)}</div>`).join('')}</div></div></div>`; }
const seg = (id, opts, val) => `<div class="cd-seg" id="${id}" role="group">${opts.map(([v, l]) => `<button type="button" data-v="${v}" class="${String(val) === String(v) ? 'is-on' : ''}" aria-pressed="${String(val) === String(v)}">${l}</button>`).join('')}</div>`;
function colourHtml(id, label, val, none) {
  const pal = [...new Set([...Object.keys(E.palette.names || {}), ...(E.palette.colours || [])])], v = val || '';
  return `<div class="cd-f cd-col" data-col="${id}"><span class="cd-lab">${label}</span><div class="cd-sw" role="group" aria-label="${label}">${none ? `<button class="cd-swb cd-swb--none${!v ? ' is-on' : ''}" type="button" data-c="" aria-label="${label}: none" data-vs-tip="None"></button>` : ''}${pal.map(c => `<button class="cd-swb${v === c ? ' is-on' : ''}" type="button" data-c="${esc(c)}" aria-label="${label}: ${esc(c)}" data-vs-tip="${esc(c)}" style="background:${esc((E.palette.names || {})[c] || c)}"></button>`).join('')}</div></div>`;
}
function drawPanel(soft) {
  const p = $('#cd-p-item'); if (!p) return; if (soft && p.contains(document.activeElement) && p.dataset.id === (E.sel && E.sel.id)) { syncFields(p); return; }
  const it = sel(); p.dataset.id = E.sel ? E.sel.id : ''; let h = '';
  if (!it) h += `<p class="cd-mut">Nothing selected. Click a node or a link on the canvas or in the list. Press <kbd>?</kbd> for the keys.</p>`;
  else if (E.sel.type === 'node') {
    const n = it, ers = errFor(n.id), [w, hh] = sizeOf(n);
    h += `<div class="cd-lh"><b>${NODE_LABEL[n.kind]}: ${esc(n.id)}</b><span class="cd-lhb"><button class="vs-ibtn" type="button" data-act="dup" aria-label="Duplicate" data-vs-tip="Duplicate">${ic('copy', 15)}</button><button class="vs-ibtn" type="button" data-act="del" aria-label="Delete" data-vs-tip="Delete (Delete key)">${ic('trash', 15)}</button></span></div>`;
    if (ers.length) h += `<ul class="cd-wl">${ers.map(e => `<li>${ic('warn', 14)}<span>${esc(e.msg)}</span></li>`).join('')}</ul>`;
    h += fld('dg-f-text', n.kind === 'dimension' ? 'Text (empty = its length)' : 'Text', `<input class="cd-in" id="dg-f-text" data-k="text" type="text" maxlength="60" value="${esc(n.text)}" data-vs-offline-ok>`);
    h += selHtml('dg-f-kind', 'Kind', Object.entries(NODE_LABEL), n.kind) + `<div class="cd-row4">${fld('dg-f-x', 'X', num('dg-f-x', +(n.x || 0).toFixed(1), 0, 160, 0.5))}${fld('dg-f-y', 'Y', num('dg-f-y', +(n.y || 0).toFixed(1), 0, 90, 0.5))}${fld('dg-f-w', 'W', num('dg-f-w', +w.toFixed(1), 1, 160, 0.5))}${fld('dg-f-h', 'H', num('dg-f-h', +hh.toFixed(1), 0, 90, 0.5))}</div>`;
    h += fld('dg-f-size', 'Text size', num('dg-f-size', n.size, 2.5, 12, 0.5));
    if (n.kind === 'tank') h += `<div class="cd-f"><label class="cd-lab" for="dg-f-level">Water level <output>${Math.round(n.level * 100)}%</output></label><input class="cd-rng" id="dg-f-level" type="range" min="0" max="1" step="0.05" value="${n.level}"></div>`;
    h += colourHtml('color', 'Colour', n.color) + (['node', 'valve', 'ground'].includes(n.kind) ? colourHtml('fill', 'Fill', n.fill, true) : '');
  } else {
    const l = it, ers = errFor(l.id);
    h += `<div class="cd-lh"><b>Link: ${esc(nameOf(l.from))} → ${esc(nameOf(l.to))}</b><span class="cd-lhb"><button class="vs-ibtn" type="button" data-act="swap" aria-label="Swap direction" data-vs-tip="Swap direction">${ic('swap', 15)}</button><button class="vs-ibtn" type="button" data-act="del" aria-label="Delete" data-vs-tip="Delete (Delete key)">${ic('trash', 15)}</button></span></div>`;
    if (ers.length) h += `<ul class="cd-wl">${ers.map(e => `<li>${ic('warn', 14)}<span>${esc(e.msg)}</span></li>`).join('')}</ul>`;
    const nodes = E.doc.nodes.map(n => [n.id, n.text || n.id]);
    h += fld('dg-f-label', 'Label', `<input class="cd-in" id="dg-f-label" data-k="label" type="text" maxlength="60" value="${esc(l.label)}" data-vs-offline-ok>`);
    h += `<div class="cd-row2">${selHtml('dg-f-lkind', 'Kind', [['pipe', 'Pipe'], ['arrow', 'Arrow']], l.kind)}<div class="cd-f"><span class="cd-lab">Thickness</span><div class="cd-step"><button class="vs-ibtn" type="button" data-step="-1" aria-label="Thinner">${ic('minus', 14)}</button>${num('dg-f-th', l.thickness, 1, 10, 1)}<button class="vs-ibtn" type="button" data-step="1" aria-label="Thicker">${ic('plus', 14)}</button></div></div></div>`;
    h += `<div class="cd-row2">${selHtml('dg-f-from', 'From', nodes.some(x => x[0] === l.from) ? nodes : [[l.from, l.from + ' (missing)'], ...nodes], l.from)}${selHtml('dg-f-to', 'To', nodes.some(x => x[0] === l.to) ? nodes : [[l.to, l.to + ' (missing)'], ...nodes], l.to)}</div>`;
    h += `<div class="cd-f"><span class="cd-lab">Route</span>${seg('dg-f-route', [['straight', 'Straight'], ['curve', 'Curve'], ['elbow', 'Elbow']], l.route)}</div>`;
    h += `<div class="cd-checks"><label class="cd-ck"><input type="checkbox" data-ck="flow" ${l.flow ? 'checked' : ''}><span>Show water flowing <small class="cd-mut">animates in the video</small></span></label><label class="cd-ck"><input type="checkbox" data-ck="pressure" ${l.pressure ? 'checked' : ''}><span>Under pressure <small class="cd-mut">the water draws in twice as fast</small></span></label></div>`;
    h += `<div class="cd-f"><span class="cd-lab">Arrow head</span>${seg('dg-f-head', [['none', 'None'], ['end', 'End'], ['both', 'Both']], l.head)}</div>`;
  }
  h += `<div class="cd-sect"><span class="vs-cap">Save and reuse</span>${info('Save this diagram as a design to use it in other videos. Designs are kept in styles/diagrams and copied to Drive.', 'diagram-designs')}</div>`;
  const cur = E.design && E.designs.find(s => s.id === E.design);
  h += `${cur ? `<button class="vs-btn vs-btn--secondary cd-wide" type="button" id="dg-upd">Update design “${esc(cur.name)}”</button>` : ''}<button class="vs-btn vs-btn--secondary cd-wide" type="button" id="dg-new">Save as new design…</button><button class="vs-btn vs-btn--ghost cd-wide" type="button" disabled data-vs-tip="Coming later: saved designs will be listed in Styles > Diagrams once the Styles page exists. They already sync to Drive, so nothing is lost.">Coming later: reuse in other videos</button>`;
  h += `<div class="cd-sect"><span class="vs-cap">${it ? 'JSON preview' : 'Diagram'}</span></div><pre class="dg-pre" id="dg-pre"></pre>`;
  h += `<div class="cd-jb dg-foot"><button class="vs-btn vs-btn--ghost vs-btn--sm" type="button" id="dg-reset">Reset</button><button class="vs-btn vs-btn--ghost vs-btn--sm" type="button" id="dg-diff">Diff</button><button class="vs-btn vs-btn--ghost vs-btn--sm" type="button" id="dg-undo2" ${E.hist.undo.length ? '' : 'disabled data-vs-tip="Nothing to undo"'}>Undo</button><button class="vs-btn vs-btn--ghost vs-btn--sm" type="button" id="dg-redo2" ${E.hist.redo.length ? '' : 'disabled data-vs-tip="Nothing to redo"'}>Redo</button></div><button class="vs-btn vs-btn--ghost vs-btn--sm dg-insp" type="button" id="dg-insp" data-vs-tip="The advanced form of the diagram saved on this beat (Alt .)">Open full inspector</button>`;
  p.innerHTML = h; VS.init(p); wirePanel(p); drawPre();
}
function drawPre() { const pre = $('#dg-pre'); if (!pre) return; const it = sel(); pre.textContent = JSON.stringify(it || E.doc, (k, v) => (k === 'nodes' || k === 'links') && !it ? v.map(x => x.id) : v, 1).replace(/\n\s+(?=[\d"\-]+,?\n?)/g, ' ').slice(0, 1200); }
function syncFields(p) {
  const it = sel(); if (!it) return; p.querySelectorAll('input[id^="dg-f-"]').forEach(i => { if (document.activeElement === i) return; const k = i.id.replace('dg-f-', ''); if (E.sel.type === 'node') { const [x, y, w, h] = boxOf(it); const v = {x, y, w, h}[k]; if (v != null) i.value = +v.toFixed(1); } }); drawPre();
}
function wirePanel(p) {
  const it = sel(); const q = s => p.querySelector(s);
  p.querySelector('[data-act="del"]') && (p.querySelector('[data-act="del"]').onclick = () => delItem(E.sel)); p.querySelector('[data-act="dup"]') && (p.querySelector('[data-act="dup"]').onclick = () => dupNode(E.sel.id));
  p.querySelector('[data-act="swap"]') && (p.querySelector('[data-act="swap"]').onclick = () => { const t = it.from; it.from = it.to; it.to = t; commit('Swapped direction'); });
  if (it) {
    p.querySelectorAll('input[data-k]').forEach(i => { i.addEventListener('input', () => { it[i.dataset.k] = i.value; schedCheck(250); drawElems(); drawOverlay(); }); i.addEventListener('change', () => commit('Changed ' + i.dataset.k, {keepPanel: true})); });
    const n2 = (id, f) => { const i = q('#' + id); if (!i) return; i.addEventListener('change', () => { const v = parseFloat(i.value); if (isNaN(v)) { i.value = ''; return; } f(clamp(v, +i.min, +i.max)); commit('Changed ' + id.replace('dg-f-', ''), {keepPanel: true}); }); };
    if (E.sel.type === 'node') { n2('dg-f-x', v => { it.x = v; }); n2('dg-f-y', v => { it.y = v; }); n2('dg-f-w', v => { it.w = v; }); n2('dg-f-h', v => { it.h = v; }); n2('dg-f-size', v => { it.size = v; }); const lv = q('#dg-f-level'); if (lv) { lv.oninput = () => { it.level = +lv.value; lv.closest('.cd-f').querySelector('output').textContent = Math.round(lv.value * 100) + '%'; schedCheck(80); }; lv.onchange = () => commit('Water level', {keepPanel: true}); }
      const k = q('#dg-f-kind'); if (k) k.addEventListener('vs:change', ev => { it.kind = ev.detail.value; it.w = 0; it.h = 0; commit('Changed kind'); }); }
    else { n2('dg-f-th', v => { it.thickness = v; }); p.querySelectorAll('[data-step]').forEach(b => b.onclick = () => { it.thickness = clamp(it.thickness + +b.dataset.step, 1, 10); commit('Thickness'); });
      const k = q('#dg-f-lkind'); if (k) k.addEventListener('vs:change', ev => { it.kind = ev.detail.value; commit('Changed kind'); }); const fr = q('#dg-f-from'), to = q('#dg-f-to'); if (fr) fr.addEventListener('vs:change', ev => { it.from = ev.detail.value; commit('Changed start'); }); if (to) to.addEventListener('vs:change', ev => { it.to = ev.detail.value; commit('Changed end'); });
      p.querySelectorAll('#dg-f-route button').forEach(b => b.onclick = () => { it.route = b.dataset.v; if (b.dataset.v !== 'curve' && b.dataset.v !== 'straight') it.bend = null; commit('Route: ' + b.dataset.v); }); p.querySelectorAll('#dg-f-head button').forEach(b => b.onclick = () => { it.head = b.dataset.v; commit('Arrow head: ' + b.dataset.v); });
      p.querySelectorAll('[data-ck]').forEach(c => c.addEventListener('change', () => { it[c.dataset.ck] = c.checked; commit('Changed ' + c.dataset.ck, {keepPanel: true}); })); }
    p.querySelectorAll('.cd-col').forEach(c => c.querySelectorAll('[data-c]').forEach(b => b.onclick = () => { it[c.dataset.col] = b.dataset.c || null; commit('Colour'); }));
  }
  const nw = q('#dg-new'), up = q('#dg-upd'); if (nw) nw.onclick = () => saveDesign('new'); if (up) up.onclick = () => saveDesign('update');
  q('#dg-insp').onclick = openInsp; q('#dg-reset').onclick = reset; q('#dg-diff').onclick = showDiff; q('#dg-undo2').onclick = undo; q('#dg-redo2').onclick = redo;
}
function openInsp() {
  if (!Studio.openInspector) { toast('info', 'The advanced form is not available here', '', {key: 'dg-insp'}); return; }
  if (dirty()) toast('info', 'The full inspector shows the diagram saved on this beat', 'Your changes here are not in it until you press Done.', {key: 'dg-insp'});
  Studio.openInspector('diagram', {beat: E.beat}, {opener: document.activeElement});
}
async function reset() { if (!dirty()) { toast('info', 'Nothing to reset', 'The diagram is as it was when you opened it.', {key: 'dg-rst'}); return; } const c = await openDlg({title: 'Reset to how it was?', body: 'Goes back to the diagram you opened. Ctrl Z brings your changes back.', buttons: [['go', 'Reset', 'primary'], ['cancel', 'Keep editing', 'ghost']], first: 'cancel'}); if (c !== 'go') return; E.doc = JSON.parse(E.baseline); E.sel = null; commit('Reset'); }
function diffList() {
  const a = JSON.parse(E.baseline), b = E.doc, out = []; const idx = d => Object.fromEntries([...d.nodes.map(x => [x.id, x]), ...d.links.map(x => [x.id, x])]), A = idx(a), B = idx(b);
  for (const id in B) { if (!A[id]) out.push('+ added ' + id); else if (JSON.stringify(A[id]) !== JSON.stringify(B[id])) out.push('~ changed ' + id + ': ' + Object.keys(B[id]).filter(k => JSON.stringify(A[id][k]) !== JSON.stringify(B[id][k])).join(', ')); } for (const id in A) if (!B[id]) out.push('- removed ' + id);
  if (JSON.stringify(a.reveal) !== JSON.stringify(b.reveal)) out.push('~ reveal order changed'); for (const k of ['title', 'duration', 'step', 'background', 'label']) if (a[k] !== b[k]) out.push(`~ ${k}: ${a[k]} → ${b[k]}`); return out;
}
async function showDiff() { const d = diffList(); await openDlg({title: d.length ? `${d.length} change${d.length === 1 ? '' : 's'} since you opened it` : 'No changes', body: d.length ? '' : 'The diagram is as it was when you opened it.', extra: d.length ? `<ul class="cd-errl">${d.slice(0, 30).map(x => `<li><code>${esc(x)}</code></li>`).join('')}</ul>` : '', buttons: [['ok', 'Close', 'primary']], first: 'ok'}); }
async function saveDesign(mode, name) {
  if (!online()) return; let nm = name; const cur = E.designs.find(s => s.id === E.design);
  if (mode === 'new' && !nm) { const r = await openDlg({title: 'Save as new design', body: 'Give this diagram a name. It is saved on this machine and copied to Drive.', input: true, enter: 'save', extra: `<label class="cd-f"><span class="cd-lab">Name</span><input class="cd-in" type="text" maxlength="60" placeholder="Inverted siphon" aria-label="Design name"></label>`, buttons: [['save', 'Save design', 'primary'], ['cancel', 'Cancel', 'ghost']], first: 'save'}); if (!r || r === 'cancel' || r.k !== 'save') return; nm = (r.v || '').trim(); if (!nm) { toast('error', 'A design needs a name', '', {key: 'dg-nm'}); return saveDesign('new'); } }
  if (mode === 'update') nm = nm || (cur && cur.name); Studio.save && Studio.save('saving'); const r = await call({op: 'design_save', doc: E.doc, name: nm, mode, id: mode === 'update' ? E.design : undefined});
  if (r.name_taken) { const c = await openDlg({title: 'A design called “' + nm + '” already exists', body: 'Update it with this diagram, or keep both by choosing another name. Nothing is overwritten unless you say so.', buttons: [['update', 'Update “' + nm + '”', 'primary'], ['rename', 'Pick another name', 'secondary'], ['cancel', 'Cancel', 'ghost']], first: 'rename'}); if (c === 'update') { E.design = r.id; const r2 = await call({op: 'design_save', doc: E.doc, name: nm, mode: 'update', id: r.id}); return designDone(r2, nm); } if (c === 'rename') return saveDesign('new'); return; }
  designDone(r, nm);
}
function designDone(r, nm) { if (r.ok === false) { Studio.save && Studio.save('error', () => saveDesign('new', nm), 'design', 'Not saved'); toast('error', 'Design not saved', r.error); return; } Studio.save && Studio.save('saved'); E.designs = r.designs; E.bad = r.bad_designs || []; E.pending = r.pending; E.design = r.id; E.doc.name = nm; commit('Saved design ' + nm); drawDesigns(); toast('ok', 'Design “' + nm + '” saved', r.pending ? 'Copying to Drive: ' + r.pending + ' file waiting.' : 'Use it from any video.', {key: 'dg-sd'}); }

// ------------------------------------------------------------------ json / history / docs / ask AI
function drawJson(fromJson) {
  const p = $('#cd-p-json'); if (!p) return; if (!p.dataset.built) { p.dataset.built = 1;
    p.innerHTML = `<p class="cd-mut">The whole diagram as JSON. Edit it, or paste one from an AI chat: it is checked as you type and changed only when it is valid. The picture follows.</p><textarea class="cd-in cd-json" id="cd-json" spellcheck="false" aria-label="Diagram JSON" data-vs-offline-ok></textarea><div id="cd-jerr" class="cd-jerr" aria-live="polite"></div><div class="cd-jb"><button class="vs-btn vs-btn--secondary vs-btn--sm" type="button" id="cd-jcopy">${ic('copy', 14)}<span>Copy JSON</span></button><button class="vs-btn vs-btn--secondary vs-btn--sm" type="button" id="cd-jdl">${ic('download', 14)}<span>Download .json</span></button><button class="vs-btn vs-btn--secondary vs-btn--sm" type="button" id="cd-png">${ic('download', 14)}<span>Download PNG</span></button></div>`;
    const t = $('#cd-json'); let jt = null; t.addEventListener('input', () => { clearTimeout(jt); jt = setTimeout(() => applyJson(t.value), 500); }); t.addEventListener('paste', () => setTimeout(() => { clearTimeout(jt); applyJson(t.value); }, 0));
    $('#cd-jcopy').onclick = () => clip(JSON.stringify(E.doc, null, 2), 'the diagram JSON', 'dg-copy'); $('#cd-jdl').onclick = () => download(new Blob([JSON.stringify(E.doc, null, 2)], {type: 'application/json'}), `diagram-beat${E.beat}.json`); $('#cd-png').onclick = downloadPng; }
  const t = $('#cd-json'); if (t && !fromJson && document.activeElement !== t) t.value = JSON.stringify(E.doc, null, 2);
}
async function applyJson(text, errSel) {
  const err = $(errSel || '#cd-jerr'); let d; try { d = JSON.parse(stripFence(text)); } catch (e) { if (err) err.innerHTML = `<p class="cd-err">${ic('warn', 14)} This is not valid JSON yet: ${esc(String(e.message).slice(0, 120))}. The diagram is unchanged.</p>`; return false; }
  const r = await call({op: 'check', doc: d, strict: false, png: false}); if (!E) return false; if (!r.ok) { if (err) err.innerHTML = `<p class="cd-err">${esc(r.error)}</p>`; return false; }
  if (!r.doc) { if (err) err.innerHTML = `<p class="cd-err">${ic('warn', 14)} ${r.errors.length} problem${r.errors.length === 1 ? '' : 's'}. The diagram is unchanged.</p><ul class="cd-errl">${r.errors.map(e => `<li><code>${esc(e.path || 'diagram')}</code> ${esc(e.msg)}</li>`).join('')}</ul>`; return false; }
  if (JSON.stringify(r.doc) === snapshot()) { if (err) err.innerHTML = `<p class="cd-okl">${ic('ok', 14)} Valid. Nothing changed.</p>`; return true; }
  const keep = E.doc.name; E.doc = r.doc; if (!E.doc.name) E.doc.name = keep; if (E.sel && !sel()) E.sel = null;
  if (err) err.innerHTML = (r.errors.length ? `<p class="cd-err">${ic('warn', 14)} Used, but ${r.errors.length} item${r.errors.length === 1 ? ' needs' : 's need'} fixing before Done.</p><ul class="cd-errl">${r.errors.map(e => `<li><code>${esc(e.path)}</code> ${esc(e.msg)}</li>`).join('')}</ul>` : `<p class="cd-okl">${ic('ok', 14)} Valid. The diagram was updated.</p>`) + (r.notes || []).map(n => `<p class="cd-mut">${esc(n)}</p>`).join(''); commit('JSON edit', {fromJson: true}); return true;
}
function drawHist() { const p = $('#cd-p-hist'); if (!p) return; p.innerHTML = E.log.length ? `<p class="cd-mut">Click a step to go back to it. It becomes a new step, so nothing is lost.</p><ol class="cd-hl">${E.log.map((h, i) => `<li><button type="button" class="cd-hb" data-i="${i}"><span>${esc(h.label)}</span><span class="vs-num cd-mut">${hhmm(h.t)}</span></button></li>`).join('')}</ol>` : '<p class="cd-mut">Nothing changed yet.</p>'; p.querySelectorAll('[data-i]').forEach(b => b.onclick = () => { const h = E.log[+b.dataset.i]; if (!h) return; E.doc = JSON.parse(h.json); E.sel = null; commit('Restored "' + h.label + '"'); }); }
function drawDocs() {
  const p = $('#cd-p-docs'); if (!p || p.dataset.done) return; p.dataset.done = 1;
  p.innerHTML = `<h3 class="cd-h3">Keys</h3><table class="cd-keys">${[['Space', 'play the reveal'], ['Arrows', 'move the selected node 1 unit, with Shift 5'], ['Delete', 'delete the selected item'], ['Alt Up / Alt Down', 'move a reveal row (focus it first)'], ['Ctrl Z / Ctrl Y', 'undo / redo (100 steps)'], ['Ctrl S', 'save as a design'], ['Alt .', 'open the full inspector'], ['/', 'filter the elements'], ['Esc', 'cancel the link tool, close a dialog, then leave']].map(([k, d]) => `<tr><td><kbd>${k}</kbd></td><td>${d}</td></tr>`).join('')}</table>
  <h3 class="cd-h3">Good to know</h3><ul class="cd-dl"><li>The canvas is 160 by 90 units. Everything must stay inside it, and text may not overlap other text that is on screen at the same time.</li><li>A link from a node you later delete keeps a red chip until you delete it or join it again. Done stays off until nothing is red.</li><li>The picture is drawn by the same code as the video, so spacing and text are exactly what viewers see.</li><li>Reveal speed and Fit to beat change when things appear, never what they look like.</li><li>Reduced motion only changes this preview: it steps from one reveal state to the next. The video is not affected.</li></ul>
  <button class="vs-btn vs-btn--secondary vs-btn--sm" type="button" id="dg-doc">Read the diagram docs</button>`; $('#dg-doc').onclick = () => { const b = rootEl.querySelector('.vs-info-btn[data-doc]'); if (b) b.click(); };
}
async function drawAI() {
  const p = $('#cd-p-ai'); if (!p || p.dataset.done) return; p.dataset.done = 1; p.innerHTML = `<p>Ask a chat AI to draw the diagram. The instructions include this beat's text, the look's colours, the format and a worked example, so the answer can be pasted straight into the JSON tab.</p><button class="vs-btn vs-btn--primary vs-btn--sm" type="button" id="dg-aicopy">${ic('copy', 14)}<span>Copy AI instructions</span></button><ol class="cd-dl"><li>Press the button, paste into your AI chat.</li><li>Copy the JSON it answers with.</li><li>Paste it below. Mistakes are listed per field and nothing changes until it is valid.</li></ol><label class="cd-f"><span class="cd-lab">Paste the AI's answer ${info('Paste the JSON a chat AI wrote. It is checked first; the diagram changes only when it is valid, and every problem is listed with its field. A diagram in the old element format is imported as it is.', 'diagram-ai')}</span><textarea class="cd-in cd-ta" id="dg-aipaste" rows="5" spellcheck="false" placeholder="Paste JSON here" data-vs-offline-ok></textarea></label><div class="cd-jb"><button class="vs-btn vs-btn--secondary vs-btn--sm" type="button" id="dg-aiuse">Check and use</button></div><div id="dg-aierr" class="cd-jerr" aria-live="polite"></div>`; VS.init(p);
  $('#dg-aiuse').onclick = async () => { const t = $('#dg-aipaste').value; if (!t.trim()) { $('#dg-aierr').innerHTML = `<p class="cd-mut">Paste the AI's answer first.</p>`; return; } const ok = await applyJson(t, '#dg-aierr'); if (ok) $('#dg-aipaste').value = ''; };
  $('#dg-aicopy').onclick = async e => { const b = e.currentTarget; b.setAttribute('aria-busy', 'true'); const r = await call({op: 'ai', beat: E.beat}); b.removeAttribute('aria-busy'); if (r.ok === false) { toast('error', 'Not copied', r.error); return; } clip(r.text, 'the AI instructions', 'dg-copy'); };
}
async function downloadPng(e) { const b = e && e.currentTarget; if (b) b.setAttribute('aria-busy', 'true'); const r = await call({op: 'png', beat: E.beat, doc: E.doc}); if (b) b.removeAttribute('aria-busy'); if (r.ok === false) { toast('error', 'No PNG', r.error); return; } const a = document.createElement('a'); a.href = fileURL(r.path); a.download = r.name; document.body.appendChild(a); a.click(); a.remove(); toast('ok', 'PNG ready', `${r.w} x ${r.h}, the final frame as the video draws it.`, {key: 'dg-png'}); }

// ------------------------------------------------------------------ play the reveal
async function togglePlay() {
  if (E.playing) { stopPlay(); return; } if (!E.chk || !E.chk.valid) return; const b = $('#dg-play'); b.setAttribute('aria-busy', 'true');
  if (!E.frames) { const r = await call({op: 'frames', doc: E.doc}); if (!E) return; b.removeAttribute('aria-busy'); if (r.ok === false) { toast('error', 'No preview', r.error); return; } E.frames = r; }
  b.removeAttribute('aria-busy'); const f = E.frames, im = $('#cd-img'); E.playing = true; drawBar(); const t0 = performance.now();
  if (reduced()) { const marks = [0, ...E.doc.reveal.map((_, i) => Math.min(f.frames.length - 1, Math.round(((i + 1) * E.doc.step + 0.8) * f.fps)))]; let k = 0; const step = () => { if (!E || !E.playing) return; im.src = f.frames[marks[k]]; if (++k >= marks.length) { stopPlay(); return; } playT = setTimeout(step, 900); }; step(); return; }
  const tick = () => { if (!E || !E.playing) return; const i = Math.floor((performance.now() - t0) / 1000 * f.fps); if (i >= f.frames.length) { stopPlay(); return; } im.src = f.frames[i]; playT = requestAnimationFrame(tick); }; tick();
}
function stopPlay() { if (!E) return; cancelAnimationFrame(playT); clearTimeout(playT); E.playing = false; const im = $('#cd-img'); if (im && E.chk && E.chk.png) im.src = E.chk.png; drawBar(); }

// ------------------------------------------------------------------ draft, done, back, close
async function saveDraft() {
  if (!E || draftBusy || E.styleEdit || !dirty()) return; draftBusy = true; chip('saving'); Studio.save && Studio.save('saving'); const r = await call({op: 'draft', beat: E.beat, doc: E.doc}); draftBusy = false; if (!E) return;
  if (r.ok === false) { chip('error', (r.error || '').replace(/^Not saved:\s*/i, '').split('. ')[0].slice(0, 80)); Studio.save && Studio.save('error', saveDraft, 'draft', 'Not saved'); } else { chip('saved'); E.pending = r.pending || 0; Studio.save && Studio.save('saved'); }
}
async function flushDraft() { clearTimeout(draftT); if (dirty()) await saveDraft(); }
async function done(mode, ack) {
  if (E.styleEdit) return doneStyle();
  if (!online()) return; stopPlay(); const b = $('#cd-done'); b.setAttribute('aria-busy', 'true'); clearTimeout(draftT); const r = await call({op: 'done', beat: E.beat, doc: E.doc, mode, ack}); b.removeAttribute('aria-busy'); if (!E) return;
  if (r.need_ack) { const c = await openDlg({title: 'Check before using this diagram', body: 'These may look wrong in the video. You can still use it.', extra: `<ul class="cd-errl">${r.warnings.map(w => `<li>${esc(w)}</li>`).join('')}</ul>`, buttons: [['fix', 'Keep editing', 'primary'], ['go', 'Use it anyway', 'secondary']], first: 'fix'}); if (c === 'go') return done(mode, true); return; }
  if (r.need_choice) { const c = await openDlg({title: `Beat ${E.beat} already has media`, body: 'The diagram would replace it. The old file is kept until the Undo message goes away.', buttons: [['replace', 'Replace with the diagram', 'primary'], ['cancel', 'Cancel', 'ghost']], first: 'cancel'}); if (c === 'replace') return done('replace', ack); return; }
  if (r.ok === false) { toast('error', 'Diagram not used', r.error); return; }
  chip('used'); const cb = E.onDone, beat = E.beat; E.baseline = snapshot(); close(true); if (cb) cb(r, beat); document.dispatchEvent(new CustomEvent('studio:diagram-done', {detail: {beat, reply: r}}));
}
async function back() {
  if (dirty()) { const c = await openDlg({title: 'Leave without using this diagram?', body: 'You changed this diagram and did not press Done. If you leave, those changes are discarded.', buttons: [['stay', 'Keep editing', 'primary'], ['leave', 'Discard and leave', 'secondary']], first: 'stay'}); if (c !== 'leave') return; if (!E.styleEdit) await call({op: 'draft_clear', beat: E.beat}); }
  close(false);
}
// v3-14: opened from the Styles page for ONE saved design: the editor shows the pure design, no draft is written, the beat is never touched, Done becomes Update design
function styleMode() {
  const h = $('.cd-title'), name = E.styleEdit.name; h.firstChild.textContent = 'Editing design: '; const t = $('#cd-beatn').parentElement; t.textContent = name; t.style.color = 'var(--vs-text)';
  const chip = document.createElement('span'); chip.className = 'cd-chip'; chip.setAttribute('data-s', 'clean'); chip.id = 'cd-stylechip'; chip.innerHTML = '<span>Design only: no beat of your video changes</span>'; h.insertAdjacentElement('afterend', chip);
  $('#cd-done span').textContent = 'Update design'; $('#cd-back span').textContent = 'Back to Styles';
}
async function doneStyle() {
  if (!online()) return; const b = $('#cd-done'), st = E.styleEdit; if (E.chk && E.chk.errors && E.chk.errors.length) { toast('error', 'Fix the diagram first', E.chk.errors[0].msg, {key: 'dg-sdone'}); return; }
  b.setAttribute('aria-busy', 'true'); const r = await call({op: 'design_save', doc: E.doc, name: st.name, mode: 'update', id: st.id}); b.removeAttribute('aria-busy'); if (!E) return;
  if (r.ok === false) { toast('error', 'Design not saved', r.error); return; }
  E.baseline = snapshot(); close(true); document.dispatchEvent(new CustomEvent('studio:style-changed', {detail: {kind: 'diagrams', id: st.id}}));          // the Styles page shows the toast
}
function close(used) { if (!E) return; stopPlay(); closeDlg('cancel'); document.removeEventListener('keydown', onKey, true); document.body.classList.remove('cd-on'); const el = rootEl, ret = E.ret; clearTimeout(draftT); clearTimeout(chkT); E = null; rootEl = null; el.classList.remove('is-open'); const gone = () => el.remove(); if (reduced()) gone(); else setTimeout(gone, 200); if (ret && ret.isConnected) ret.focus(); }
function onOffline() { if (!E || !rootEl) return; const off = !online(); const d = $('#cd-done'); if (d) { const bad = !(E.chk && E.chk.valid); d.disabled = off || bad; if (off) d.setAttribute('data-vs-tip', 'Needs the server'); else if (bad) d.setAttribute('data-vs-tip', 'Fix the red items first'); else d.removeAttribute('data-vs-tip'); } }

// ------------------------------------------------------------------ keys
onKey = e => {
  if (!E || dlg || (Studio.gifStudio && Studio.gifStudio.isOpen())) return; if (Studio.inspector && Studio.inspector.open && !(e.altKey && e.key === '.')) return;           // the full inspector is on top: it owns the keys (Esc closes it)
  const t = e.target, typing = typingIn(t), mod = e.ctrlKey || e.metaKey, k = e.key;
  if (k === 'Escape' && t.id === 'dg-q') { e.preventDefault(); e.stopPropagation(); t.value = ''; drawElems(); t.blur(); return; }
  if (k === 'Escape') { if (rootEl.querySelector('.vs-select.is-open,.vs-pop:not([hidden])')) return; e.preventDefault(); e.stopPropagation(); if (E.playing) { stopPlay(); return; } if (E.tool) { E.tool = null; E.linkFrom = null; drawKit(); drawBar(); drawOverlay(); return; } back(); return; }
  if (e.altKey && k === '.' && !mod) { e.preventDefault(); e.stopPropagation(); openInsp(); return; }
  if (mod && k.toLowerCase() === 's') { e.preventDefault(); e.stopPropagation(); saveDesign(E.design ? 'update' : 'new'); return; }
  if (typing) { e.stopPropagation(); return; }
  if (e.altKey && t.closest && t.closest('.dg-rv') && k.startsWith('Arrow')) return;            // the reveal row handles Alt Up / Alt Down itself
  if (mod && k.toLowerCase() === 'z') { e.preventDefault(); e.stopPropagation(); e.shiftKey ? redo() : undo(); return; }
  if (mod && k.toLowerCase() === 'y') { e.preventDefault(); e.stopPropagation(); redo(); return; }
  if (!mod && k === '/') { e.preventDefault(); e.stopPropagation(); const q = $('#dg-q'); if (q) q.focus(); return; }
  const ok = t === document.body || (t.closest && (t.closest('#cd-stage') || t.closest('.cd-lrow') || t.closest('.dg-rv'))), onBtn = t.closest && t.closest('button,[role=tab],summary,a');
  if (ok && !onBtn || (ok && t.closest('.cd-lrow'))) {
    if (k === ' ') { e.preventDefault(); e.stopPropagation(); togglePlay(); return; }
    if (k === 'Delete' || k === 'Backspace') { if (E.sel) { e.preventDefault(); e.stopPropagation(); delItem(E.sel); } return; }
    if (k.startsWith('Arrow') && !e.altKey && E.sel && E.sel.type === 'node' && t.closest('#cd-stage')) { e.preventDefault(); e.stopPropagation(); const s = e.shiftKey ? 5 : 1; nudge(k === 'ArrowLeft' ? -s : k === 'ArrowRight' ? s : 0, k === 'ArrowUp' ? -s : k === 'ArrowDown' ? s : 0); return; }
  }
  if (k === '?' && !mod) { e.preventDefault(); e.stopPropagation(); E.tab = 'docs'; drawTabs(); const b = $('#cd-t-docs'); if (b) b.focus(); return; }
  if (mod || k === 'Tab' || k === 'F5' || (k.length > 1 && !k.startsWith('Arrow') && k !== 'Delete')) { if (mod && !'sdzy'.includes(k.toLowerCase())) e.stopPropagation(); return; }
  e.stopPropagation();
};

// ------------------------------------------------------------------ open
async function open(o) {
  o = o || {}; if (E) return; const ret = document.activeElement;
  rootEl = document.createElement('div'); rootEl.className = 'cd dg'; rootEl.setAttribute('role', 'dialog'); rootEl.setAttribute('aria-modal', 'true'); rootEl.setAttribute('aria-label', 'Diagram editor'); rootEl.setAttribute('aria-busy', 'true');
  rootEl.innerHTML = `<div class="cd-load" role="status"><span class="vs-working__eq" aria-hidden="true"><i></i><i></i><i></i><i></i><i></i></span><span>Opening the diagram editor…</span></div>`; document.body.appendChild(rootEl); document.body.classList.add('cd-on'); requestAnimationFrame(() => rootEl && rootEl.classList.add('is-open'));
  E = {loading: true, ret, onDone: o.onDone}; document.addEventListener('keydown', onKey, true);
  const r = await call({op: 'open', beat: o.beat, design: o.design}); if (!rootEl) return;
  if (r.ok === false) { rootEl.innerHTML = `<div class="cd-load" role="alert"><p>${esc(r.error || 'Could not open the diagram editor.')}</p><button class="vs-btn vs-btn--secondary" type="button" id="cd-x">Back to Scenes</button></div>`; $('#cd-x').onclick = () => close(false); return; }
  const doc0 = r.draft && r.draft.doc ? r.draft.doc : r.doc;
  E = {beat: r.beat.n, beatText: r.beat.text, beat_s: r.beat.est_s, doc: doc0, baseline: JSON.stringify(r.doc), frame: r.frame, palette: r.palette, designs: r.designs, bad: r.bad_designs || [], starts: r.starts, sizes: r.sizes, limits: r.limits, pending: r.pending, chk: r.check, ret, onDone: E.onDone,
       sel: null, tab: 'item', snap: true, grid: false, tool: null, linkFrom: null, playing: false, frames: null, design: r.design_edit ? r.design_edit.id : '', log: [], drag: null, chip: null, styleEdit: r.design_edit || null};
  E.hist = window.EditorKit.history(100, JSON.stringify(doc0)); rootEl.setAttribute('aria-busy', 'false'); rootEl.innerHTML = shell(); VS.init(rootEl); $('#cd-beatn').textContent = E.beat; if (E.styleEdit) styleMode(); $('#dg-bn').textContent = E.beat; $('#dg-bs').textContent = Math.round(E.beat_s); $('#dg-bt').textContent = E.beatText;
  wireShell(); drawKit(); drawDesigns(); drawAll(); drawTabs(); schedCheck(10);
  if (r.legacy) toast('info', 'This diagram was made with the old editor', 'It cannot be edited as nodes and links. Saving here starts a new nodes/links diagram and replaces it.', {key: 'dg-legacy'});
  if (r.draft && JSON.stringify(r.draft.doc) !== JSON.stringify(r.doc)) { chip('edited'); toast('info', 'Opened your draft', 'Saved ' + hhmm(r.draft.ts) + '. Back discards it.', {key: 'dg-draft'}); } else chip('clean');
  const st = $('#cd-stage'); if (st) st.focus({preventScroll: true}); onOffline();
}
function wireShell() {
  $('#cd-back').onclick = back; $('#cd-done').onclick = () => done(); $('#cd-retry').onclick = saveDraft; $('#cd-paste').onclick = () => { E.tab = 'json'; drawTabs(); const t = $('#cd-json'); if (t) { t.focus(); t.select(); } };
  $$('.cd-tab').forEach(b => b.addEventListener('click', () => { E.tab = b.dataset.tab; drawTabs(); })); rootEl.querySelector('.cd-tabs').addEventListener('keydown', e => { if (e.key === 'ArrowRight' || e.key === 'ArrowLeft') { const ks = ['item', 'json', 'docs', 'ai', 'hist'], i = ks.indexOf(E.tab), j = (i + (e.key === 'ArrowRight' ? 1 : ks.length - 1)) % ks.length; E.tab = ks[j]; drawTabs(); $('#cd-t-' + ks[j]).focus(); } });
  const st = $('#cd-stage'); st.addEventListener('pointerdown', onDown); st.addEventListener('pointermove', onMove); st.addEventListener('pointerup', onUp); st.addEventListener('pointercancel', onUp);
  st.addEventListener('dblclick', e => { const l = e.target.dataset && e.target.dataset.l; if (!l) return; const L = link(l), [px, py] = U(e); L.bend = [+px.toFixed(1), +py.toFixed(1)]; if (L.route === 'elbow') L.route = 'curve'; commit('Bent link'); });
  $('#dg-q').addEventListener('input', drawElems); $('#dg-q').addEventListener('keydown', e => { if (e.key === 'Escape') { e.stopPropagation(); e.target.value = ''; drawElems(); e.target.blur(); } });
}
on(window, 'beforeunload', e => { if (E && E.doc && dirty() && E.chip && E.chip.state !== 'saved') { e.preventDefault(); e.returnValue = ''; } });
if (Studio.conn) Studio.conn.on(() => onOffline());
Studio.diagramEditor = {open, close: () => close(false), isOpen: () => !!E, _state: () => E};
