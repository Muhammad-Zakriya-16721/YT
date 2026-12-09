// ================================================================ Styles page (IA v3 session 14; spec/styles.md, mockup V3_13b). Runs inside shell.js's scope (act, esc, xi, VS, Studio, conn, toast, closePops, $d).
// All data lives on the server (styles_lib.py: subtitles, looks, cards, diagrams). This file draws one list of every kind, filters/searches/sorts it LOCALLY (one read of the style folders per load)
// and sends one `act` per action. Rename = display name only; delete = synced record + Undo for 30 days, the Drive copy stays; hidden look preambles are drawn ONLY in the detail panel (R13).
(() => {
const KINDS = [['subtitles', 'Subtitles'], ['looks', 'Looks'], ['cards', 'Cards'], ['diagrams', 'Diagrams']];
const ONE = {subtitles: 'subtitle style', looks: 'look', cards: 'card style', diagrams: 'diagram design'};
const LBL = {subtitles: 'Subtitle style', looks: 'Look', cards: 'Card style', diagrams: 'Diagram design'};
const STEP = {subtitles: 'subtitles', looks: 'look', cards: 'scenes', diagrams: 'scenes'};
const SECTION = {subtitles: 'style_subtitle', looks: 'style_look', cards: 'style_card', diagrams: 'style_diagram'};
const PAGE_N = 60, MAX_IMPORT = 5 * 1024 * 1024;
const base = () => ((window.gradio_config && window.gradio_config.root) || location.origin).replace(/\/$/, '');
const fileURL = p => p ? base() + '/gradio_api/file=' + p.split('/').map(encodeURIComponent).join('/') : '';
const KEEP = 'vs-styles-view', keep = () => { try { return JSON.parse(sessionStorage.getItem(KEEP) || '{}') || {}; } catch (e) { return {}; } };          // F5 returns to the same tab, sort and filter
const Y0 = keep(), pickv = (v, ok, d) => (ok.includes(v) ? v : d);
const Y = {kind: pickv(Y0.kind, ['', 'subtitles', 'looks', 'cards', 'diagrams'], ''), q: '', sort: pickv(Y0.sort, ['recent', 'used', 'name'], 'recent'), used: pickv(Y0.used, ['', 'yes', 'no'], ''), view: 'styles', shown: PAGE_N, sel: null, data: null, state: 'loading', err: '', root: null, detail: null, dkey: '', deleted: null, thumbs: {}, tq: [], trun: 0, tfail: {}};
const $ = (s, r) => (r || Y.root).querySelector(s), $$ = (s, r) => [...(r || Y.root).querySelectorAll(s)];
const online = () => conn.state === 'connected', OFFWHY = 'The app is not reachable: changes need the server';
const sel = (id, label, opts, val) => `<div class="vs-select" data-vs="select" id="${id}" data-placeholder="${esc(label)}"><span class="vs-select__label">${esc(label)}</span><button class="vs-select__btn" type="button"><span class="vs-select__val"></span><span class="vs-select__chev" data-vs-icon="chevron"></span></button><div class="vs-list">${opts.map(([v, t]) => `<div role="option" data-value="${esc(v)}" data-label="${esc(t)}"${v === val ? ' data-selected' : ''}>${esc(t)}</div>`).join('')}</div></div>`;
const ico = {
  dots: '<circle cx="5.5" cy="12" r="1.5" fill="currentColor"/><circle cx="12" cy="12" r="1.5" fill="currentColor"/><circle cx="18.5" cy="12" r="1.5" fill="currentColor"/>',
  copy: '<rect x="8.5" y="8.5" width="10" height="11" rx="2"/><path d="M15.5 8.5V6.5a2 2 0 0 0-2-2h-7a2 2 0 0 0-2 2v8a2 2 0 0 0 2 2h2"/>',
  edit: '<path d="M5 19l1-4 9.5-9.5a1.8 1.8 0 0 1 2.5 0l.5.5a1.8 1.8 0 0 1 0 2.5L9 18z"/>',
  trash: '<path d="M5 7h14M9.5 7V5h5v2M7 7l.8 12h8.4L17 7"/>', down: '<path d="M12 4.5v10M7.5 10.5L12 15l4.5-4.5M5 19.5h14"/>', up: '<path d="M12 15V5M7.5 9L12 4.5 16.5 9M5 19.5h14"/>',
  undo: '<path d="M9 7L5 11l4 4"/><path d="M5 11h9a5 5 0 0 1 0 10h-3"/>', film: '<rect x="4" y="6" width="16" height="12" rx="2"/><path d="M8 6v12M16 6v12"/>', star: '<path d="M12 4.5l2.3 4.8 5.2.7-3.8 3.6.9 5.2L12 16.3 7.4 18.8l.9-5.2L4.5 10l5.2-.7z"/>'
};
const ic = (n, s) => `<svg class="vs-i" viewBox="0 0 24 24" aria-hidden="true" style="width:${s || 16}px;height:${s || 16}px;fill:none;stroke:currentColor;stroke-width:1.6;stroke-linecap:round;stroke-linejoin:round">${ico[n] || ''}</svg>`;
const plural = (n, w) => `${n} ${w}${n === 1 ? '' : 's'}`;
const ago = t => { const s = Math.max(0, Date.now() / 1000 - t); return s < 90 ? 'just now' : s < 5400 ? Math.round(s / 60) + ' min ago' : s < 129600 ? Math.round(s / 3600) + ' h ago' : Math.round(s / 86400) + ' days ago'; };
const key = r => r.kind + ':' + r.id;
const rows = () => (Y.data ? Y.data.rows : []);
const find = k => rows().find(r => key(r) === k);
const kindName = k => (KINDS.find(x => x[0] === k) || [0, ''])[1];

function html() {
  return `<div class="sys" id="sys"><section class="sym" aria-label="Styles"><div class="syh"><div><div class="vs-cap">Global · Styles ${VS.infoBtn('One place for your subtitle styles, looks, card styles and diagram designs. A video keeps its own copy of the style it uses, so changing or deleting a style here never changes a finished video.', 'styles-page')}</div><h1>Styles</h1></div><span class="fx"></span>
    <label class="vs-search sq" data-vs="search">${xi('search', 14)}<input id="sy-q" type="search" placeholder="Search styles" autocomplete="off" aria-label="Search styles" data-vs-tip="Press / to search"><kbd aria-hidden="true">/</kbd></label>
    <button class="vs-btn vs-btn--secondary" id="sy-io" type="button" data-vs-popover="sy-iopop" aria-haspopup="menu" aria-expanded="false">${ic('down', 14)}<span>Import / export</span></button>
    <button class="vs-btn vs-btn--primary" id="sy-new" type="button" data-vs-popover="sy-newpop" aria-haspopup="menu" aria-expanded="false">${xi('plus', 14)}<span>New style</span></button></div>
    <div class="syf" id="sy-f"></div><div class="col" id="sy-col" tabindex="-1"></div><div class="ft2" id="sy-ft"></div></section>
    <aside class="syd col" id="sy-d" aria-label="Details"></aside>
    <div class="vs-pop vs-pop--panel menu3" id="sy-newpop" role="menu" aria-label="New style" data-align="end" hidden><div class="mh">New</div>${KINDS.map(([k, t]) => `<button class="mi" role="menuitem" type="button" data-new="${k}">${xi('plus', 16)}<span><b>New ${ONE[k]}</b><small>${{subtitles: 'Starts from the default caption look', looks: 'Medium, palette and the hidden prompt text', cards: 'A title card you can change', diagrams: 'Two nodes and a link'}[k]}</small></span></button>`).join('')}</div>
    <div class="vs-pop vs-pop--panel menu3" id="sy-iopop" role="menu" aria-label="Import and export" data-align="end" hidden><div class="mh">Styles file ${VS.infoBtn('A styles file is JSON. Export all saves every style in one file; Import reads it back and asks before it replaces anything.', 'styles-import')}</div>
      <button class="mi" role="menuitem" type="button" id="sy-imp">${ic('up', 16)}<span><b>Import styles…</b><small>From a styles file or one style file</small></span></button><button class="mi" role="menuitem" type="button" id="sy-exp">${ic('down', 16)}<span><b>Export all styles</b><small>Every kind, one JSON file</small></span></button></div>
    <div class="vs-pop vs-pop--panel menu3" id="sy-rowpop" role="menu" aria-label="Style actions" data-align="end" data-max-h="560" hidden></div></div>`;
}
function wire(layer) {
  document.querySelectorAll('#sy-newpop,#sy-rowpop,#sy-iopop').forEach(x => { if (!layer.contains(x)) x.remove(); });
  Y.root = layer; Y.shown = PAGE_N;
  $('#sy-q').value = Y.q; $('#sy-q').oninput = e => { Y.q = e.target.value; Y.shown = PAGE_N; const prev = Y.sel; keepSel(); paintList(); if (Y.sel !== prev) paintDetail(); };
  $('#sy-q').onkeydown = e => { if (e.key === 'Escape' && Y.q) { e.stopPropagation(); Y.q = ''; e.target.value = ''; Y.shown = PAGE_N; const prev = Y.sel; keepSel(); paintList(); if (Y.sel !== prev) paintDetail(); } };
  $('#sy-imp').onclick = () => { closePops(); importDialog(); }; $('#sy-exp').onclick = () => { closePops(); exportFile(null); };
  $$('#sy-newpop [data-new]').forEach(b => b.onclick = () => { closePops(); newStyle(b.dataset.new); });
  layer.onkeydown = onKey; $('#sy-rowpop').onclick = e => { const m = e.target.closest('[data-act]'); if (m && !m.disabled) { closePops(); doAct(m.dataset.act, m.dataset.k, m.dataset.id); } };          // the kit moves the popover out of the page layer, so the listener sits on the popover itself
  const dr = e => { if (e.dataTransfer && [...e.dataTransfer.types].includes('Files')) e.preventDefault(); };
  layer.ondragover = dr; layer.ondrop = e => { if (e.dataTransfer && e.dataTransfer.files[0]) { e.preventDefault(); importDialog(e.dataTransfer.files[0]); } };
  syncOnline(); paintFilters(); paintList(); paintDetail(); load();
}
function syncOnline() {
  const on = online(); [['#sy-new', 'New style'], ['#sy-io', 'Import / export']].forEach(([s, t]) => { const b = $(s); if (!b) return; b.disabled = !on; if (!on) b.setAttribute('data-vs-tip', OFFWHY); else b.removeAttribute('data-vs-tip'); });
  const ex = $('#sy-exp'); if (ex) { const none = Y.data && !Y.data.rows.length; ex.disabled = !!none; if (none) ex.setAttribute('data-vs-tip', 'There is nothing to export yet'); else ex.removeAttribute('data-vs-tip'); }
}
async function load(keep) {
  Y.dtoken = '';                                                  // a reload may change who uses a style: the detail is asked for again
  if (!Y.data) { Y.state = 'loading'; paintList(); }
  try {
    const r = await act({op: 'sty_list'});
    if (!r.ok) { if (!Y.data) { Y.state = 'error'; Y.err = r.error || 'The styles could not be read.'; } else Y.state = 'ready'; }
    else { Y.data = r; Y.state = 'ready'; Y.open = !!r.open; if (Y.sel && !find(Y.sel)) Y.sel = null; if (!Y.sel && rows()[0] && !keep) Y.sel = key(visible()[0] || rows()[0]); }
  } catch (e) { if (!Y.data) { Y.state = 'error'; Y.err = 'The app did not answer. The styles need the server.'; } else Y.state = 'ready'; }
  syncOnline(); paintFilters(); paintList(); paintDetail(); if (Studio.updateAdv) Studio.updateAdv();
}
// ---------------------------------------------------------------- filter + sort (local)
function visible() {
  const q = Y.q.trim().toLowerCase();
  let a = rows().filter(r => (!Y.kind || r.kind === Y.kind) && (!q || r.name.toLowerCase().includes(q) || r.summary.toLowerCase().includes(q) || kindName(r.kind).toLowerCase().includes(q)));
  if (Y.used === 'no') a = a.filter(r => r.used_n === 0); else if (Y.used === 'yes') a = a.filter(r => r.used_n);
  if (Y.sort === 'name') a = a.slice().sort((x, y) => x.name.localeCompare(y.name)); else if (Y.sort === 'used') a = a.slice().sort((x, y) => (y.used_n || 0) - (x.used_n || 0) || x.name.localeCompare(y.name));
  return a;
}
function paintFilters() {
  const f = $('#sy-f'); if (!f) return; try { sessionStorage.setItem(KEEP, JSON.stringify({kind: Y.kind, sort: Y.sort, used: Y.used})); } catch (e) { /* private window: the view is simply not remembered */ } const c = (Y.data && Y.data.counts) || {}, tot = KINDS.reduce((n, [k]) => n + (c[k] || 0), 0), dn = (Y.data && Y.data.deleted_n) || 0;
  f.innerHTML = `<div class="sg"><button class="kc" type="button" data-kind="" aria-pressed="${Y.view === 'styles' && !Y.kind}">All <b>${Y.data ? tot : '–'}</b></button>` + KINDS.map(([k, t]) => `<button class="kc" type="button" data-kind="${k}" aria-pressed="${Y.view === 'styles' && Y.kind === k}">${t} <b>${c[k] == null ? '–' : c[k]}</b></button>`).join('')
    + `</div><div class="sg">` + (Y.view === 'styles' ? sel('sy-used', 'Used in', [['', 'Used in: any'], ['yes', 'Used in a video'], ['no', 'Not used yet']], Y.used) + sel('sy-sort', 'Sort', [['recent', 'Newest first'], ['used', 'Most used'], ['name', 'Name']], Y.sort) : '')
    + `<button class="kc" type="button" data-view="deleted" aria-pressed="${Y.view === 'deleted'}" data-vs-tip="Deleted styles stay here for 30 days. The Drive copy is never removed.">${ic('undo', 13)} Recently deleted <b>${dn}</b></button></div>`;
  $$('.kc[data-kind]').forEach(b => b.onclick = () => { Y.view = 'styles'; Y.kind = b.dataset.kind; Y.shown = PAGE_N; paintFilters(); keepSel(); paintList(); paintDetail(); });
  $$('.kc[data-view]').forEach(b => b.onclick = () => { Y.view = Y.view === 'deleted' ? 'styles' : 'deleted'; Y.shown = PAGE_N; paintFilters(); if (Y.view === 'deleted') loadDeleted(); else { paintList(); paintDetail(); } });
  [['sy-used', 'used'], ['sy-sort', 'sort']].forEach(([id, k]) => { const e = $('#' + id); if (e) e.addEventListener('vs:change', ev => { Y[k] = ev.detail.value; Y.shown = PAGE_N; keepSel(); paintList(); paintDetail(); }); });
}
function keepSel() { const v = visible(); if (!v.length) { Y.sel = null; } else if (!Y.sel || !v.find(r => key(r) === Y.sel)) Y.sel = key(v[0]); if (Studio.updateAdv) Studio.updateAdv(); }
// ---------------------------------------------------------------- thumbnails: real previews by each kind's own renderer, two at a time
function thumbBox(r) {
  if (r.kind === 'looks') return `<div class="sy-pal" role="img" aria-label="Palette: ${esc((r.palette || []).join(', '))}">${(r.palette || []).map(c => `<i style="background:${esc(c)}"></i>`).join('')}</div>`;
  const u = Y.thumbs[r.key];
  if (u) return `<img class="on" alt="Preview of ${esc(r.name)}" src="${fileURL(u)}" data-key="${esc(r.key)}">`;
  if (Y.tfail[r.key]) return `<span class="no" title="${esc(Y.tfail[r.key])}">${esc(r.name)}</span>`;          // a clean tile with the style's name, never a broken image
  return `<span class="wait" data-key="${esc(r.key)}" aria-hidden="true"></span>`;
}
function queueThumb(r) { if (r.kind !== 'looks' && !Y.tq.find(x => x.key === r.key) && !Y.thumbs[r.key] && !Y.tfail[r.key]) { Y.tq.push({key: r.key, kind: r.kind, id: r.id}); setTimeout(pumpThumbs, 0); } }
// previews render only for rows that are (nearly) on screen, two at a time, so 200 styles never start 200 renders
function observeThumbs() {
  if (Y.io) { Y.io.disconnect(); Y.io = null; } const boxes = $$('#sy-col .th[data-thumb]'); if (!boxes.length) return;
  if (!window.IntersectionObserver) { boxes.forEach(b => { const r = rows().find(x => x.key === b.dataset.thumb); if (r) queueThumb(r); }); return; }
  Y.io = new IntersectionObserver(es => es.forEach(en => { if (!en.isIntersecting) return; Y.io && Y.io.unobserve(en.target); const r = rows().find(x => x.key === en.target.dataset.thumb); if (r) queueThumb(r); }), {root: $('#sy-col'), rootMargin: '240px'});
  boxes.forEach(b => Y.io.observe(b));
}
async function pumpThumbs() {
  while (Y.trun < 2 && Y.tq.length) {
    const t = Y.tq.shift(); Y.trun++;
    (async () => {
      try { const r = await act({op: 'sty_thumb', kind: t.kind, id: t.id}); if (r.ok) Y.thumbs[t.key] = r.path; else Y.tfail[t.key] = r.error || 'The preview could not be drawn.'; } catch (e) { Y.tfail[t.key] = 'The app did not answer.'; }
      Y.trun--; paintThumb(t.key); pumpThumbs();
    })();
  }
}
function paintThumb(k) {
  document.querySelectorAll('[data-thumb="' + k + '"]').forEach(box => { const r = rows().find(x => x.key === k); if (r) box.innerHTML = thumbBox(r); });          // the list, the detail panel and the Compare dialog
}
// ---------------------------------------------------------------- the list
function useText(r) { return r.kind === 'diagrams' ? 'Copied into a beat' : r.used_n ? 'Used in ' + plural(r.used_n, 'video') : 'Not used yet'; }
function row(r) {
  const on = Y.sel === key(r), kn = LBL[r.kind];
  return `<li class="syr" tabindex="${on ? 0 : -1}" data-k="${r.kind}" data-id="${esc(r.id)}" aria-current="${on}" role="listitem"><div class="th" data-thumb="${esc(r.key)}">${thumbBox(r)}</div>
    <div><div class="nm">${esc(r.name)}</div><div class="sub">${Y.kind ? '' : esc(kn) + ' · '}${esc(r.summary)}</div></div>
    ${r.default ? `<span class="chp ok" data-vs-tip="${r.kind === 'looks' ? 'New videos start with this look' : 'New videos start with this caption style'}">${xi('done', 12)}<span>${r.kind === 'looks' ? 'Starting look' : 'Default'}</span></span>` : '<span></span>'}
    <span class="use-t"${r.used_titles && r.used_titles.length ? ` data-vs-tip="${esc(r.used_titles.join(', ') + (r.used_n > r.used_titles.length ? ' and ' + (r.used_n - r.used_titles.length) + ' more' : ''))}"` : ''}>${esc(useText(r))}</span>
    <button class="vs-btn vs-btn--ghost vs-btn--sm" type="button" data-edit data-vs-tip="${esc(editLabel(r.kind))}">${ic('edit', 13)}<span>Edit</span></button>
    <button class="vs-btn vs-btn--ghost vs-btn--sm more" type="button" data-more data-vs-popover="sy-rowpop" aria-haspopup="menu" aria-expanded="false" aria-label="More actions for ${esc(r.name)}">${ic('dots', 16)}</button></li>`;
}
function badRow(b) {
  return `<li class="syr bad" data-bad="${b.kind}:${esc(b.id)}" role="listitem"><div class="th">${xi('warn', 20)}</div><div><div class="nm">${esc(b.file)}</div><div class="sub">${esc(LBL[b.kind])} · cannot be read: ${esc(b.error)}</div></div>
    <button class="vs-btn vs-btn--secondary vs-btn--sm" type="button" data-repair>Repair…</button><button class="vs-btn vs-btn--ghost vs-btn--sm" type="button" data-rmbad>Remove…</button></li>`;
}
function paintList() {
  const col = $('#sy-col'), ft = $('#sy-ft'); if (!col) return;
  if (Y.view === 'deleted') { paintDeleted(); return; }
  if (Y.state === 'loading') { VS.skeleton(col, 6); ft.textContent = ''; return; }
  if (Y.state === 'error') { col.innerHTML = `<div class="err" role="alert">${xi('warn', 16)}<span>${esc(Y.err)}</span></div><div class="btns"><button class="vs-btn vs-btn--secondary" id="sy-retry" type="button">Try again</button></div>`; ft.textContent = ''; $('#sy-retry').onclick = () => { Y.state = 'loading'; Y.data = null; paintList(); load(); }; return; }
  const v = visible(), shown = v.slice(0, Y.shown), q = Y.q.trim().toLowerCase(), bad = ((Y.data && Y.data.bad) || []).filter(b => (!Y.kind || b.kind === Y.kind) && !Y.used && (!q || b.file.toLowerCase().includes(q))), off = !online();
  const filtered = Y.q || Y.used, c = (Y.data && Y.data.counts) || {}, none = Y.kind ? !c[Y.kind] : !KINDS.some(([k]) => c[k]);
  let h = off ? `<div class="off" role="status">${xi('wifi', 14)}<span>The app is not reachable. This is the list from a moment ago; changes are paused until it is back.</span></div>` : '';
  if (bad.length) h += `<div class="grp">Needs attention · ${bad.length}</div><ul class="syl" role="list" aria-label="Files that cannot be read">${bad.map(badRow).join('')}</ul>`;
  if (!v.length && !bad.length) {
    h += none ? emptyKind() : `<div class="empty"><h2>Nothing matches</h2><p>Change the search or the filters.</p><button class="vs-btn vs-btn--secondary" id="sy-clr" type="button">Clear search and filters</button></div>`;
    col.innerHTML = h; ft.textContent = ''; const x = $('#sy-clr'); if (x) x.onclick = () => { Y.q = ''; Y.used = ''; Y.kind = ''; $('#sy-q').value = ''; paintFilters(); keepSel(); paintList(); paintDetail(); }; wireEmpty(); return;
  }
  if (v.length) h += (bad.length ? `<div class="grp">Styles · ${v.length}</div>` : '') + `<ul class="syl" role="list" aria-label="${Y.kind ? kindName(Y.kind) : 'All styles'}">${shown.map(row).join('')}</ul>`;
  col.innerHTML = h; wireRows(); observeThumbs();
  ft.innerHTML = `<span>${v.length ? `Showing ${shown.length} of ${plural(v.length, 'style')}` : ''}${Y.data && Y.data.pending ? `${v.length ? ' · ' : ''}${plural(Y.data.pending, 'style file')} still to copy to Drive` : ''}</span>${v.length > shown.length ? '<button class="vs-btn vs-btn--secondary vs-btn--sm" id="sy-more" type="button">Show more</button>' : ''}`;
  const m = $('#sy-more'); if (m) m.onclick = () => { Y.shown += PAGE_N; paintList(); }; void filtered;
}
function emptyKind() {
  const k = Y.kind;
  const why = {'': 'Styles appear here when you save one in a studio, or you can start one from here. A style is a complete look you can reuse in any video.', subtitles: 'A subtitle style is a complete caption look: font, size, colours, highlight, position. Save one from the Subtitles studio, or start one here.',
    looks: 'A look is the picture style of a video: medium, palette and the hidden prompt text copied with every prompt. Save one from the Look step, or start one here.', cards: 'A card style is the layout, colours and animation of a title, quote or chapter card. Save one from the card editor, or start one here.',
    diagrams: 'A diagram design is a whole diagram you can use again. Save one from the diagram editor, or start one here.'}[k || ''];
  return `<div class="empty"><h2>${k ? `No ${kindName(k).toLowerCase()} yet` : 'No styles yet'}</h2><p>${why}</p><div class="btns">${k ? `<button class="vs-btn vs-btn--secondary" id="sy-e-new" data-k="${k}" type="button" ${online() ? '' : `disabled data-vs-tip="${OFFWHY}"`}>New ${ONE[k]}</button>` : ''}<button class="vs-btn vs-btn--secondary" id="sy-e-imp" type="button" ${online() ? '' : `disabled data-vs-tip="${OFFWHY}"`}>Import a styles file…</button></div></div>`;
}
function wireEmpty() { const a = $('#sy-e-new'); if (a) a.onclick = () => newStyle(a.dataset.k); const b = $('#sy-e-imp'); if (b) b.onclick = () => importDialog(); }
function wireRows() {
  $$('.syr:not(.bad)').forEach(li => {
    li.onclick = e => { if (e.target.closest('[data-edit],[data-more]')) return; pick(li.dataset.k + ':' + li.dataset.id); };
    li.ondblclick = e => { if (!e.target.closest('[data-edit],[data-more]')) doAct('edit', li.dataset.k, li.dataset.id); };
  });
  $$('[data-edit]').forEach(b => b.onclick = e => { e.stopPropagation(); const li = b.closest('.syr'); pick(li.dataset.k + ':' + li.dataset.id); doAct('edit', li.dataset.k, li.dataset.id); });
  $$('[data-more]').forEach(b => b.addEventListener('click', () => { const li = b.closest('.syr'); fillMenu(li.dataset.k, li.dataset.id); pick(li.dataset.k + ':' + li.dataset.id, true); }));
  $$('.syr.bad').forEach(li => { const [k, id] = li.dataset.bad.split(/:(.*)/s); const rp = li.querySelector('[data-repair]'), rm = li.querySelector('[data-rmbad]');
    [rp, rm].forEach(b => { if (!online()) { b.disabled = true; b.setAttribute('data-vs-tip', OFFWHY); } }); rp.onclick = () => repairDialog(k, id); rm.onclick = () => deleteDialog({kind: k, id, name: li.querySelector('.nm').textContent, used_n: 0, broken: true}); });
  $$('.syr:not(.bad)').forEach(li => { li.setAttribute('aria-label', (find(li.dataset.k + ':' + li.dataset.id) || {}).name || ''); });
}
function pick(k, noFocus) {
  Y.sel = k; $$('.syr:not(.bad)').forEach(li => { const on = li.dataset.k + ':' + li.dataset.id === k; li.setAttribute('aria-current', on); li.tabIndex = on ? 0 : -1; }); paintDetail(); if (Studio.updateAdv) Studio.updateAdv();
}
// ---------------------------------------------------------------- the row menu
function menuItem(act, k, id, icon, label, sub, dis) {
  const tip = dis || sub;          // one line per item keeps the menu short (R1: no scrolling inside it); the explanation is the tooltip
  return `<button class="mi" role="menuitem" type="button" data-act="${act}" data-k="${k}" data-id="${esc(id)}" ${dis ? 'disabled aria-disabled="true"' : ''} ${tip ? `data-vs-tip="${esc(tip)}"` : ''}>${ic(icon, 16)}<span><b>${esc(label)}</b></span></button>`;
}
function fillMenu(k, id) {
  const r = find(k + ':' + id), p = document.getElementById('sy-rowpop'); if (!r || !p) return; const off = online() ? '' : OFFWHY, two = k === 'subtitles' || k === 'looks';
  p.innerHTML = `<div class="mh">${esc(r.name)}</div>` + menuItem('edit', k, id, 'edit', editLabel(k), editWhere(k)) + menuItem('dup', k, id, 'copy', 'Duplicate', 'Makes “' + r.name.slice(0, 30) + ' copy”', off) + menuItem('rename', k, id, 'edit', 'Rename…', 'Display name only; videos keep working', off)
    + menuItem('compare', k, id, 'copy', 'Compare with…', 'Side by side, with every field that differs', off || (rows().filter(x => x.kind === k).length < 2 ? 'Needs a second ' + ONE[k] + ' to compare with' : '')) + (two ? menuItem('apply', k, id, 'film', 'Use in videos…', 'Choose the videos that switch to it', off) : '') + (two ? menuItem('default', k, id, 'star', k === 'looks' ? 'Use as starting look' : 'Use as channel default', r.default ? 'It is already the one' : 'For new videos', off || (r.default ? 'It is already the one new videos start with' : '')) : '')
    + menuItem('inspect', k, id, 'edit', 'Open in settings', 'Form, JSON, docs, AI', '') + menuItem('export', k, id, 'down', 'Export JSON', 'One file you can import again', off) + menuItem('delete', k, id, 'trash', 'Delete…', 'Undo for 30 days', off);
}
const hasEditor = k => (k === 'cards' || k === 'diagrams') && !!(Studio.state() && Studio.state().open) && online();
const editLabel = k => hasEditor(k) ? 'Edit in editor' : 'Edit in settings';
const editWhere = k => (k === 'cards' || k === 'diagrams') ? (hasEditor(k) ? 'Opens the ' + (k === 'cards' ? 'card' : 'diagram') + ' editor for this style only: no beat of your video changes.' : 'Open a video to edit with the live editor. Until then Edit opens the settings: form, JSON, docs and AI.')
  : 'Opens the settings: form, JSON, docs and AI. “Use in videos…” tries it on a real video.';
// ---------------------------------------------------------------- the detail panel
async function paintDetail() {
  const d = $('#sy-d'); if (!d) return;
  if (Y.view === 'deleted') { d.innerHTML = `<div class="vs-cap">Recently deleted ${VS.infoBtn('A deleted style waits here for 30 days. Videos that used it keep their own copy, and the copy on Drive is never removed.', 'styles-deleted')}</div><p class="note">Deleted styles stay here for 30 days. Restore puts the style back with its name; if that name is taken now, it comes back as “name (2)”.</p><p class="note">The copy on Drive is never removed, so nothing is lost even after the 30 days.</p>`; return; }
  const r = Y.sel && find(Y.sel);
  if (!r) { d.innerHTML = `<div class="vs-cap">Details</div><p class="note">${Y.state === 'ready' ? (rows().length ? 'Choose a style to see its preview, where it is used and its settings.' : 'Nothing to show yet.') : ''}</p>`; return; }
  const k = key(r), token = Y.dkey = k + '@' + r.saved;
  if (Y.detail && Y.detail.kind === r.kind && Y.detail.id === r.id && Y.detail.saved === r.saved && (!online() || Y.dtoken === token)) { drawDetail(Y.detail, r); return; }          // same style, nothing changed: no second request (and none while offline)
  if (!online()) { d.innerHTML = `<div class="vs-cap">${esc(LBL[r.kind])} · ${esc(r.name)}</div><div class="sph" data-thumb="${esc(r.key)}">${thumbBox(r)}</div><p class="note">The app is not reachable. The details of this style need the server.</p>`; return; }
  d.innerHTML = `<div class="vs-cap">${esc(LBL[r.kind])}</div><div class="sph" data-thumb="${esc(r.key)}">${thumbBox(r)}</div><div class="vs-skel" style="height:90px;margin-top:16px"></div>`;
  let x; try { x = await act({op: 'sty_get', kind: r.kind, id: r.id}); } catch (e) { x = {ok: false, error: 'The app did not answer.'}; }
  if (Y.dkey !== token || !document.body.contains(d)) return;
  if (!x.ok) { d.innerHTML = `<div class="vs-cap">${esc(LBL[r.kind])}</div><div class="err" role="alert">${xi('warn', 16)}<span>${esc(x.error)}</span></div><div class="btns"><button class="vs-btn vs-btn--secondary vs-btn--sm" id="sy-reload" type="button">Reload the list</button></div>`; $('#sy-reload').onclick = () => load(true); return; }
  Y.detail = x.style; Y.dtoken = token; Y.open = !!x.open; drawDetail(x.style, r);
}
function drawDetail(s, r) {
  const d = $('#sy-d'); if (!d) return; const off = online() ? '' : OFFWHY, two = s.can_default;
  const used = s.kind === 'diagrams' ? 'Designs are copied into a beat when you use one. Videos keep their own copy, so there is no count.' : s.used_in.length ? `<ul class="used">${s.used_in.slice(0, 8).map(u => `<li><button class="link" type="button" data-vid="${esc(u.vid)}" data-vs-tip="Open this video at its ${s.kind === 'looks' ? 'Look' : s.kind === 'subtitles' ? 'Subtitles' : 'Scenes'} step">${esc(u.title)}</button>${u.n > 1 ? ` <span class="use-t">${u.n} cards</span>` : ''}</li>`).join('')}${s.used_in.length > 8 ? `<li class="use-t">and ${s.used_in.length - 8} more</li>` : ''}</ul>` : 'No video on this machine uses it yet.';
  d.innerHTML = `<div class="vs-cap">${esc(LBL[s.kind])} · ${esc(s.name)}</div><div class="sph" data-thumb="${esc(r.key)}">${thumbBox(r)}</div>
    <dl class="kv"><dt>Name</dt><dd>${esc(s.name)}</dd><dt>Kind</dt><dd>${esc(LBL[s.kind])}</dd><dt>Summary</dt><dd>${esc(s.summary)}</dd><dt>Used in</dt><dd>${used}</dd>${two ? `<dt>${s.kind === 'looks' ? 'Starts' : 'Default'}</dt><dd>${s.default ? (s.kind === 'looks' ? 'New videos start with this look' : 'New videos start with this caption style') : 'No'}</dd>` : ''}<dt>Saved</dt><dd>${esc(ago(s.saved))}</dd></dl>
    ${s.kind === 'looks' ? lookExtras(s) : ''}
    <div class="btns"><button class="vs-btn vs-btn--secondary fx" id="sy-d-edit" type="button">${ic('edit', 14)}<span>${esc(editLabel(s.kind))}</span></button><button class="vs-btn vs-btn--secondary fx" id="sy-d-dup" type="button" ${off ? `disabled data-vs-tip="${off}"` : ''}>${ic('copy', 14)}<span>Duplicate</span></button></div>
    <div class="btns"><button class="vs-btn vs-btn--ghost vs-btn--sm" id="sy-d-insp" type="button" data-vs-tip="Open in settings: form, JSON, docs, AI (Alt .)">${xi('braces', 13)}<span>Settings</span></button><button class="vs-btn vs-btn--ghost vs-btn--sm" id="sy-d-rn" type="button" ${off ? `disabled data-vs-tip="${off}"` : ''}>Rename…</button><button class="vs-btn vs-btn--ghost vs-btn--sm" id="sy-d-del" type="button" ${off ? `disabled data-vs-tip="${off}"` : ''}>${ic('trash', 13)}<span>Delete…</span></button></div>
    <p class="why" id="sy-d-why">${esc(editWhere(s.kind))}</p>`;
  $('#sy-d-edit').onclick = () => doAct('edit', s.kind, s.id); $('#sy-d-dup').onclick = () => doAct('dup', s.kind, s.id); $('#sy-d-insp').onclick = () => doAct('inspect', s.kind, s.id); $('#sy-d-rn').onclick = () => doAct('rename', s.kind, s.id); $('#sy-d-del').onclick = () => doAct('delete', s.kind, s.id);
  $$('[data-vid]', d).forEach(b => b.onclick = () => { if (Studio.openVideo) Studio.openVideo(b.dataset.vid, STEP[s.kind]); });
}
function lookExtras(s) {
  const pal = s.palette || [], P = s.preambles || {}, names = {image: 'Image prompts', video: 'Video prompts', search: 'Search prompts'};
  return `<div class="vs-cap" style="margin-top:16px">Palette</div><div class="sy-sw" aria-label="Palette">${pal.map(c => `<span><i style="background:${esc(c)}"></i>${esc(c)}</span>`).join('')}</div>
    <div class="pre"><h4>Prompt block: visible to you here only ${VS.infoBtn('Every prompt for this look gets this hidden text added when you copy it. Pages other than this panel and the settings panel show only a locked block. “Default” means the look has no text of its own and follows the app-wide default.', 'insp-preambles')}</h4>
    ${['image', 'video', 'search'].map(t => `<details><summary>${names[t]} · ${P[t] && P[t].from === 'look' ? 'this look’s own text' : 'app default'}</summary><pre>${esc((P[t] && P[t].text) || '')}</pre></details>`).join('')}</div>`;
}
// ---------------------------------------------------------------- actions
function modal(inner, label) {
  let m = document.getElementById('sy-modal'); if (m) m.remove();
  m = document.createElement('div'); m.className = 'vs-modal'; m.id = 'sy-modal'; m.hidden = true; m.innerHTML = `<div class="vs-scrim"></div><div class="vs-dialog sydlg" role="dialog" aria-label="${esc(label)}">${inner}</div>`; document.body.appendChild(m); VS.init(m); return m;
}
const openM = (m, opener) => VS.open(m, opener || document.activeElement), closeM = m => VS.close(m);
const saving = () => Studio.save && Studio.save('saving'), saved = () => Studio.save && Studio.save('ok'), failed = msg => Studio.save && Studio.save('error', null, msg);
async function call(a) { try { return await act(a); } catch (e) { return {ok: false, error: 'The app did not answer. Try again.'}; } }
function doAct(a, k, id) {
  const r = find(k + ':' + id) || (Y.detail && Y.detail.kind === k && Y.detail.id === id ? Y.detail : null); if (!r) return;
  if (['dup', 'rename', 'apply', 'default', 'export', 'delete', 'compare'].includes(a) && !online()) { toast('warn', 'The app is not reachable', 'Changes to styles need the server.'); return; }
  if (a === 'edit') return edit(r); if (a === 'inspect') return inspect(r);
  if (a === 'dup') return duplicate(r); if (a === 'rename') return renameDialog(r); if (a === 'delete') return usedCount(r) > 0 ? deleteDialog(r) : doDelete(r);
  if (a === 'compare') return compareDialog(r); if (a === 'apply') return applyDialog(r); if (a === 'default') return setDefault(r); if (a === 'export') return exportFile([{kind: k, id}]);
}
function inspect(r, tab) { Y.sel = key(r); Studio.openInspector(SECTION[r.kind], {id: r.id}, {opener: document.activeElement, tab: tab || 'form'}); }
function edit(r) {
  const open = Studio.state() && Studio.state().open;
  if ((r.kind === 'cards' || r.kind === 'diagrams') && open && online()) {
    const ed = r.kind === 'cards' ? Studio.cardEditor : Studio.diagramEditor; if (ed && ed.open) { const b = (Studio.scenesStep && Studio.scenesStep._cur && Studio.scenesStep._cur()) || 1; ed.open(r.kind === 'cards' ? {beat: b, style: r.id} : {beat: b, design: r.id}); return; }
  }
  inspect(r);
}
async function newStyle(kind) {
  if (!online()) { toast('warn', 'The app is not reachable', 'Changes to styles need the server.'); return; }
  saving(); const r = await call({op: 'sty_new', kind}); if (!r.ok) { failed(r.error); toast('error', 'Could not create the style', r.error); return; } saved();
  Y.view = 'styles'; Y.kind = kind; Y.q = ''; Y.used = ''; const q = $('#sy-q'); if (q) q.value = ''; Y.sel = kind + ':' + r.style.id; await load(true); toast('ok', 'Created', r.style.name); const row = find(Y.sel); if (row) inspect(row);
}
async function duplicate(r) {
  saving(); const x = await call({op: 'sty_dup', kind: r.kind, id: r.id}); if (!x.ok) { failed(x.error); toast('error', 'Not duplicated', x.error); return; } saved();
  Y.sel = r.kind + ':' + x.style.id; await load(true); toast('ok', 'Duplicated', x.style.name); focusRow();
}
function focusRow() { const li = $$('.syr:not(.bad)').find(l => l.dataset.k + ':' + l.dataset.id === Y.sel); if (li) { li.scrollIntoView({block: 'nearest'}); } }
function renameDialog(r) {
  const op = document.activeElement, m = modal(`<h3>Rename ${esc(ONE[r.kind])}</h3><p>Only the name shown in lists changes. Videos that use it keep working, because they point to it by its id, not its name.</p>
    <div class="fld"><div class="vs-field"><input class="vs-field__ctl" id="rn-n" placeholder=" " maxlength="60" value="${esc(r.name)}" autocomplete="off"><label class="vs-field__label">Name</label><i class="vs-field__line"></i></div></div><div class="msg" id="rn-e" role="alert" hidden></div>
    <div class="vs-dialog__foot"><button class="vs-btn vs-btn--ghost" type="button" data-x>Cancel</button><button class="vs-btn vs-btn--primary" id="rn-go" type="button">Rename</button></div>`, 'Rename');
  openM(m, op); const inp = m.querySelector('#rn-n'), go = m.querySelector('#rn-go'), err = m.querySelector('#rn-e'); setTimeout(() => { inp.focus(); inp.select(); }, 60); m.querySelector('[data-x]').onclick = () => closeM(m);
  const run = async () => { if (go.getAttribute('aria-busy')) return; const n = inp.value.trim(); if (!n) { err.hidden = false; err.textContent = 'Give the style a name.'; return; } if (n === r.name) { closeM(m); return; } VS.busy(go, true); saving();
    const old = r.name, x = await call({op: 'sty_rename', kind: r.kind, id: r.id, name: n}); VS.busy(go, false); if (!x.ok) { err.hidden = false; err.textContent = x.error; failed(x.error); inp.focus(); return; } saved(); closeM(m); await load(true);
    toast2('Renamed to “' + x.style.name + '”', 'Only the name changed.', () => renameBack(r.kind, r.id, old)); };
  go.onclick = run; inp.onkeydown = e => { if (e.key === 'Enter') { e.preventDefault(); run(); } };
}
async function renameBack(kind, id, name) {
  if (!online()) { toast('warn', 'The app is not reachable', 'Undo needs the server.'); return; }
  saving(); const x = await call({op: 'sty_rename', kind, id, name}); if (!x.ok) { failed(x.error); toast('error', 'Could not undo the rename', x.error); return; } saved(); await load(true); toast('ok', 'Name put back', x.style.name);
}
function usedCount(r) { return r.used_n != null ? r.used_n : (r.used_in ? r.used_in.length : 0); }
// a style no video uses is deleted at once (Undo for 30 days); one that is in use asks first
async function doDelete(r) {
  if (Y.deleting) return; Y.deleting = true; saving();
  try {
    const x = await call({op: 'sty_delete', kind: r.kind, id: r.id}); if (!x.ok) { failed(x.error); toast('error', 'Not deleted', x.error); return x; } saved();
    if (Y.sel === r.kind + ':' + r.id) Y.sel = null; await load(); keepSel(); paintList(); paintDetail();
    toast2('Deleted “' + x.name + '”', x.used_n ? `Used in ${plural(x.used_n, 'video')}; they keep their copy. Undo stays for 30 days.` : 'Undo stays for 30 days.', () => restore(r.kind, r.id, x.name)); return x;
  } finally { Y.deleting = false; }
}
function deleteDialog(r) {
  const op = document.activeElement, used = usedCount(r), broken = !!r.broken;
  const m = modal(`<h3>Delete ${esc(r.name)}?</h3><p>${broken ? 'This file cannot be read. It is moved to Recently deleted as plain text, so you can still get it back.' : used ? `It is used in ${plural(used, 'video')}. Those videos keep their own copy and do not change.` : 'No video on this machine uses it.'} You can undo this for 30 days in Recently deleted. A copy of the file is kept, and the copy on Drive is never removed.</p>
    <div class="msg" id="dl-e" role="alert" hidden></div><div class="vs-dialog__foot"><button class="vs-btn vs-btn--ghost" type="button" data-x data-autofocus>Keep it</button><button class="vs-btn vs-btn--secondary" id="dl-go" type="button">${used ? 'Delete anyway' : 'Delete'}</button></div>`, 'Delete style');
  openM(m, op); m.querySelector('[data-x]').onclick = () => closeM(m);
  m.querySelector('#dl-go').onclick = async () => { const b = m.querySelector('#dl-go'); if (b.getAttribute('aria-busy')) return; VS.busy(b, true); const x = await doDelete(r); VS.busy(b, false);
    if (!x || !x.ok) { const e = m.querySelector('#dl-e'); if (e && x) { e.hidden = false; e.textContent = x.error; } return; } closeM(m); };
}
function toast2(title, text, undo) { Studio.toast({kind: 'ok', title, text, key: 'sy-del-' + Date.now(), timeout: 9000, action: undo ? {label: 'Undo', fn: undo} : null}); }          // a key of its own: a repeated key would merge two deletes into one toast that keeps the FIRST Undo
async function restore(kind, id, name) {
  if (!online()) { toast('warn', 'The app is not reachable', 'Undo needs the server. It is still in Recently deleted.'); return; }
  saving(); const x = await call({op: 'sty_restore', kind, id}); if (!x.ok) { failed(x.error); toast('error', 'Not restored', x.error); return; } saved(); Y.sel = kind + ':' + x.style.id; if (Y.view === 'deleted') { await loadDeleted(); } await load(true); paintList(); toast('ok', 'Restored', x.style.name);
}
async function setDefault(r) {
  saving(); const x = await call({op: 'sty_default', kind: r.kind, id: r.id}); if (!x.ok) { failed(x.error); toast('error', 'Not set', x.error); return; } saved(); await load(true); toast('ok', r.kind === 'looks' ? 'New videos start with this look' : 'New videos start with this caption style', r.name);
}
// Use in videos: search, tick videos, see what each has now, never replace a video's own edits without a clear confirm, a result for every video, one-step Undo
async function applyDialog(r) {
  const op = document.activeElement, noun = r.kind === 'looks' ? 'look' : 'caption style';
  const m = modal(`<h3>Use “${esc(r.name)}” in videos</h3><p>The videos you tick switch to this ${esc(noun)}. Each video gets its own copy, as when you choose it in the step.${r.kind === 'looks' ? ' Prompts you already copied are marked as needing a fresh copy; nothing is regenerated.' : ''}</p>
    <label class="vs-search" data-vs="search">${xi('search', 14)}<input id="ap-q" type="search" placeholder="Search videos" autocomplete="off" aria-label="Search videos"></label>
    <div class="bl" id="ap-l" role="group" aria-label="Videos"><div class="vs-skel" style="height:30px"></div></div>
    <label class="vs-check" id="ap-ok-w" hidden><input type="checkbox" id="ap-ok"><span class="vs-check__box" aria-hidden="true"></span><span><b>Replace their own edits</b><small id="ap-ok-t"></small></span></label>
    <div id="ap-res" hidden></div><div class="msg" id="ap-e" role="alert" hidden></div>
    <div class="vs-dialog__foot"><button class="vs-btn vs-btn--ghost" type="button" data-x>Cancel</button><button class="vs-btn vs-btn--primary" id="ap-go" type="button" disabled aria-describedby="ap-why">Use in 0 videos</button></div><p class="why" id="ap-why">Tick at least one video.</p>`, 'Use in videos');
  m.querySelector('.sydlg').classList.add('wide'); openM(m, op); m.querySelector('[data-x]').onclick = () => closeM(m);
  const x = await call({op: 'sty_videos', kind: r.kind, id: r.id}); const l = m.querySelector('#ap-l'); if (!x.ok) { l.innerHTML = `<p>${esc(x.error)}</p>`; return; }
  if (!x.videos.length) { l.innerHTML = '<p>There is no video on this machine yet. Create one first.</p>'; m.querySelector('#ap-q').closest('label').hidden = true; return; }
  const V = x.videos, go = m.querySelector('#ap-go'), why = m.querySelector('#ap-why'), okw = m.querySelector('#ap-ok-w'), ok = m.querySelector('#ap-ok'); let q = '';
  const ticked = () => [...l.querySelectorAll('input:checked')].map(i => i.value), byId = id => V.find(v => v.vid === id);
  const draw = () => {
    const keep = new Set(ticked()), shown = V.filter(v => !q || v.title.toLowerCase().includes(q));
    l.innerHTML = shown.length ? shown.map(v => { const off = v.damaged || v.uses;
      return `<label class="vs-check"><input type="checkbox" value="${esc(v.vid)}" ${off ? 'disabled' : ''} ${keep.has(v.vid) ? 'checked' : ''}><span class="vs-check__box" aria-hidden="true"></span><span><b>${esc(v.title)}${v.open ? ' · open now' : ''}</b><small>${v.damaged ? esc(v.now) + ': it is kept as it is' : v.uses ? 'Already uses it' : v.now ? 'Now: ' + esc(v.now) : r.kind === 'looks' ? 'No look chosen yet' : 'Default caption style'}${v.edits && !v.damaged ? ' · has its own edits' : ''}</small></span></label>`; }).join('') : '<p>No video matches.</p>'; sync();
  };
  const sync = () => {
    const t = ticked(), ed = t.filter(id => (byId(id) || {}).edits); go.textContent = 'Use in ' + plural(t.length, 'video'); okw.hidden = !ed.length;
    if (ed.length) m.querySelector('#ap-ok-t').textContent = `${plural(ed.length, 'ticked video')} ${ed.length === 1 ? 'has' : 'have'} changes of ${ed.length === 1 ? 'its' : 'their'} own on top of the copy: ${ed.map(id => byId(id).title).join(', ')}. They stay as they are unless you tick this.`;
    const needOk = ed.length && !ok.checked; go.disabled = !t.length || !!needOk; why.hidden = !!t.length && !needOk; why.textContent = !t.length ? 'Tick at least one video.' : 'Tick “Replace their own edits” or untick the videos that have them.';
  };
  l.onchange = sync; ok.onchange = sync; m.querySelector('#ap-q').oninput = e => { q = e.target.value.trim().toLowerCase(); draw(); }; draw();
  go.onclick = async () => {
    if (go.getAttribute('aria-busy')) return; const vids = ticked(); VS.busy(go, true); saving(); const y = await call({op: 'sty_apply', kind: r.kind, id: r.id, vids, replace_edits: ok.checked}); VS.busy(go, false);
    if (!y.ok) { const e = m.querySelector('#ap-e'); e.hidden = false; e.textContent = y.error; failed(y.error); return; } saved(); await load(true); if (Studio.refresh) Studio.refresh();
    const res = m.querySelector('#ap-res'); res.hidden = false; ['#ap-l', '#ap-ok-w', '#ap-q'].forEach(sl => { const e = m.querySelector(sl); if (e) (sl === '#ap-q' ? e.closest('label') : e).hidden = true; });
    res.innerHTML = `<div class="its">${y.done.map(d => `<div class="it"><div><div class="nm">${esc(d.title)}</div><div class="st">Switched to “${esc(r.name)}”</div></div><span class="chp ok">${xi('done', 12)}<span>Applied</span></span></div>`).join('')}${y.skipped.map(d => `<div class="it"><div><div class="nm">${esc(d.title)}</div><div class="st">${esc(d.why)}</div></div><span class="chp">${xi('dash', 12)}<span>Skipped</span></span></div>`).join('')}${y.failed.map(d => `<div class="it"><div><div class="nm">${esc(d.title)}</div><div class="st">${esc(d.error)}</div></div><span class="chp warn">${xi('warn', 12)}<span>Failed</span></span></div>`).join('')}</div>`;
    const foot = m.querySelector('.vs-dialog__foot'); foot.innerHTML = `${y.undo ? '<button class="vs-btn vs-btn--secondary" id="ap-undo" type="button">' + ic('undo', 14) + '<span>Undo</span></button>' : ''}<button class="vs-btn vs-btn--primary" type="button" data-x data-autofocus>Done</button>`; m.querySelector('h3').textContent = `Used in ${plural(y.done.length, 'video')}`; m.querySelector('p').textContent = y.done.length ? `${plural(y.skipped.length, 'video')} skipped, ${y.failed.length} failed.` : 'Nothing was changed.'; why.hidden = true;
    foot.querySelector('[data-x]').onclick = () => closeM(m); const u = foot.querySelector('#ap-undo'); if (u) u.onclick = async () => { VS.busy(u, true); const z = await undoApply(y.undo); VS.busy(u, false); if (z) closeM(m); };
    toast2(`Now used in ${plural(y.done.length, 'video')}`, y.undo ? 'Undo puts them back as they were.' : (y.skipped.length ? y.skipped.length + ' skipped.' : ''), y.undo ? () => undoApply(y.undo) : null);
  };
}
async function undoApply(token) {
  if (!online()) { toast('warn', 'The app is not reachable', 'Undo needs the server.'); return false; } saving(); const z = await call({op: 'sty_apply_undo', token}); if (!z.ok) { failed(z.error); toast('error', 'Could not undo', z.error); return false; }
  saved(); await load(true); if (Studio.refresh) Studio.refresh(); toast(z.failed.length ? 'warn' : 'ok', `Put ${plural(z.restored, 'video')} back`, z.failed.map(f => f.vid + ': ' + f.error).join(' · ')); return true;
}
// Compare two styles of one kind: both previews, then every field that differs (a look's hidden prompt text is never shown here)
async function compareDialog(r) {
  const others = rows().filter(x => x.kind === r.kind && x.id !== r.id); if (!others.length) { toast('info', 'Nothing to compare with', 'There is only one ' + ONE[r.kind] + '.'); return; }
  const op = document.activeElement; let other = others[0];
  const side = (x, id) => { queueThumb(x); return `<div class="cmp-s" id="${id}"><div class="sph" data-thumb="${esc(x.key)}">${thumbBox(x)}</div><div class="cmp-n">${esc(x.name)}</div></div>`; };
  const m = modal(`<h3>Compare ${esc(ONE[r.kind])}s</h3><p>The preview of each, then every field that is different. Nothing is changed here.</p><div class="cmp" id="cp-v">${side(r, 'cp-a')}${side(other, 'cp-b')}</div>
    ${sel('cp-pick', 'Compare with', others.map(x => [x.id, x.name]), other.id)}<div id="cp-t" role="status" aria-live="polite"></div><div class="msg" id="cp-e" role="alert" hidden></div>
    <div class="vs-dialog__foot"><button class="vs-btn vs-btn--secondary" type="button" data-x data-autofocus>Close</button></div>`, 'Compare styles'); m.querySelector('.sydlg').classList.add('wide');
  openM(m, op); m.querySelector('[data-x]').onclick = () => closeM(m);
  async function run() {
    const t = m.querySelector('#cp-t'), e = m.querySelector('#cp-e'); e.hidden = true; t.innerHTML = '<div class="vs-skel" style="height:60px"></div>';
    m.querySelector('#cp-b').outerHTML = side(other, 'cp-b'); const x = await call({op: 'sty_compare', kind: r.kind, id: r.id, other: other.id});
    if (!x.ok) { t.innerHTML = ''; e.hidden = false; e.textContent = x.error; return; }
    t.innerHTML = (x.diffs.length ? `<table class="cmp-t"><thead><tr><th>Field</th><th>${esc(x.a.name)}</th><th>${esc(x.b.name)}</th></tr></thead><tbody>${x.diffs.map(d => `<tr><td class="mono">${esc(d.path)}</td><td>${esc(d.a)}</td><td>${esc(d.b)}</td></tr>`).join('')}</tbody></table>` : '<p class="why">No field differs: only the name.</p>') + (x.note ? `<p class="why">${esc(x.note)}</p>` : '');
  }
  const pk = m.querySelector('#cp-pick'); pk.addEventListener('vs:change', ev => { other = others.find(o => o.id === ev.detail.value) || other; run(); }); run();
}
// Repair a broken file
async function repairDialog(kind, id) {
  const op = document.activeElement, x = await call({op: 'sty_raw', kind, id}); if (!x.ok) { toast('error', 'Cannot open the file', x.error); return; }
  const m = modal(`<h3>Repair ${esc(id)}.json</h3><p>Fix the JSON so it is a ${esc(ONE[kind])}, then save. The broken text is kept next to the file, so nothing is lost.</p><textarea id="rp-t" spellcheck="false" aria-label="File text"></textarea><div class="msg" id="rp-e" role="alert" hidden></div>
    <div class="vs-dialog__foot"><button class="vs-btn vs-btn--ghost" type="button" data-x>Cancel</button><button class="vs-btn vs-btn--primary" id="rp-go" type="button">Check and save</button></div>`, 'Repair file');
  m.querySelector('#rp-t').value = x.text; openM(m, op); m.querySelector('[data-x]').onclick = () => closeM(m);
  m.querySelector('#rp-go').onclick = async () => { const b = m.querySelector('#rp-go'), t = m.querySelector('#rp-t').value; if (b.getAttribute('aria-busy')) return; VS.busy(b, true); saving(); const y = await call({op: 'sty_repair', kind, id, text: t}); VS.busy(b, false);
    if (!y.ok) { const e = m.querySelector('#rp-e'); e.hidden = false; e.textContent = y.error; failed(y.error); return; } saved(); closeM(m); Y.sel = kind + ':' + id; await load(true); toast('ok', 'Repaired', y.style.name); };
}
// Export
function saveText(name, text) { const blob = new Blob([text], {type: 'application/json'}); if (window.EditorKit && EditorKit.download) { EditorKit.download(blob, name); return; } const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = name; document.body.appendChild(a); a.click(); setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 500); }
async function exportFile(items) {
  if (!online()) { toast('warn', 'The app is not reachable', 'Export needs the server.'); return; }
  const x = await call({op: 'sty_export', items}); if (!x.ok) { toast('error', 'Nothing exported', x.error); return; } saveText(x.name, x.text); toast('ok', 'Exported', x.name);
}
// Import with a collision dialog
function importDialog(file0) {
  const op = document.activeElement; let text = null, items = null;
  const m = modal(`<h3>Import styles ${VS.infoBtn('Choose a styles file exported here, or a single style file. Nothing is changed until you press Import. A style with the same name asks you what to do: update it, save the new one beside it, or skip.', 'styles-import')}</h3>
    <div id="im-top"><div class="drop" id="im-drop"><p style="margin:0">Drop a .json file here</p><button class="vs-btn vs-btn--secondary" id="im-pick" type="button">Choose a file</button><input type="file" id="im-file" accept=".json,application/json" hidden></div></div>
    <div id="im-list" hidden></div><div class="msg" id="im-e" role="alert" hidden></div>
    <div class="vs-dialog__foot"><button class="vs-btn vs-btn--ghost" type="button" data-x>Cancel</button><button class="vs-btn vs-btn--primary" id="im-go" type="button" disabled aria-describedby="im-why">Import</button></div><p class="why" id="im-why" style="font:12px var(--vs-ui);color:var(--vs-faint);margin:6px 0 0">Choose a file first.</p>`, 'Import styles');
  openM(m, op); m.querySelector('[data-x]').onclick = () => closeM(m);
  const err = msg => { const e = m.querySelector('#im-e'); e.hidden = !msg; e.textContent = msg || ''; };
  const pickF = m.querySelector('#im-file'); m.querySelector('#im-pick').onclick = () => pickF.click(); pickF.onchange = () => pickF.files[0] && start(pickF.files[0]);
  const drop = m.querySelector('#im-drop'); drop.ondragover = e => { e.preventDefault(); drop.classList.add('over'); }; drop.ondragleave = () => drop.classList.remove('over'); drop.ondrop = e => { e.preventDefault(); e.stopPropagation(); drop.classList.remove('over'); if (e.dataTransfer.files[0]) start(e.dataTransfer.files[0]); };
  async function start(f) {
    err(''); if (f.size > MAX_IMPORT) { err('That file is bigger than 5 MB. A styles file is small: this is probably not one.'); return; }
    try { text = await f.text(); } catch (e) { err('The file could not be read.'); return; }
    const x = await call({op: 'sty_import_check', text}); if (!x.ok) { text = null; err(x.error); return; } items = x.items; draw(f.name);
  }
  const NAMES = {new: 'New', same_name: 'Same name', same: 'Identical', invalid: 'Cannot import'};
  function draw(fn) {
    const l = m.querySelector('#im-list'); l.hidden = false; m.querySelector('#im-top').innerHTML = `<p style="margin:0 0 6px">${xi('done', 14)} ${esc(fn)} · ${plural(items.length, 'style')}</p>`;
    l.innerHTML = `<div class="its">${items.map(it => `<div class="it"><div><div class="nm">${esc(it.name)}</div><div class="st">${it.kind ? esc(LBL[it.kind]) + ' · ' : ''}${esc(NAMES[it.status])}${it.error ? ': ' + esc(it.error) : ''}${it.summary ? ' · ' + esc(it.summary) : ''}</div></div>
      ${it.status === 'invalid' ? '<span class="chp warn">' + xi('warn', 12) + '<span>Skipped</span></span>' : sel('im-d' + it.i, 'Action', it.status === 'new' ? [['new', 'Add'], ['skip', 'Skip']] : [['new', 'Save as new'], ['update', 'Update the existing one'], ['skip', 'Skip']], it.status === 'same' ? 'skip' : 'new')}</div>`).join('')}</div>`;
    VS.init(l); const go = m.querySelector('#im-go'), sync = () => { const n = items.filter(it => it.status !== 'invalid' && (dec(it.i) !== 'skip')).length; go.disabled = !n; go.textContent = n ? 'Import ' + plural(n, 'style') : 'Import'; m.querySelector('#im-why').hidden = !!n; if (!n) m.querySelector('#im-why').textContent = 'Nothing is set to import.'; };
    items.forEach(it => { const e = m.querySelector('#im-d' + it.i); if (e) e.addEventListener('vs:change', sync); }); sync();
  }
  const dec = i => { const e = m.querySelector('#im-d' + i); if (!e) return 'skip'; const v = e.querySelector('[data-selected]'); return e.getAttribute('data-value') || (v && v.dataset.value) || 'skip'; };          // the kit moves the option list out of the select while it is open: its own data-value is the truth
  m.querySelector('#im-go').onclick = async () => { const go = m.querySelector('#im-go'), d = {}; if (go.getAttribute('aria-busy')) return; items.forEach(it => { if (it.status !== 'invalid') d[it.i] = dec(it.i); }); VS.busy(go, true); saving(); const x = await call({op: 'sty_import_apply', text, decisions: d}); VS.busy(go, false);
    if (!x.ok) { err(x.error); failed(x.error); return; } saved(); if (x.failed.length) { err(x.failed.map(f => `Item ${f.i + 1}: ${f.error}`).join(' · ')); } else closeM(m); await load(true);
    toast(x.failed.length ? 'warn' : 'ok', 'Imported', [x.added && plural(x.added, 'added'), x.updated && plural(x.updated, 'updated'), x.skipped && x.skipped + ' skipped', x.failed.length && x.failed.length + ' failed'].filter(Boolean).join(' · ')); };
  if (file0) start(file0);
}
// ---------------------------------------------------------------- Recently deleted
async function loadDeleted() {
  Y.deleted = Y.deleted || null; paintList();
  const x = await call({op: 'sty_deleted'}); if (Y.view !== 'deleted') return; Y.deleted = x.ok ? x.items : []; Y.derr = x.ok ? '' : x.error; if (Y.data && x.ok) Y.data.deleted_n = x.items.length; paintFilters(); paintList(); paintDetail();
}
function paintDeleted() {
  const col = $('#sy-col'), ft = $('#sy-ft'); if (!col) return; ft.textContent = '';
  if (Y.derr) { col.innerHTML = `<div class="err" role="alert">${xi('warn', 16)}<span>${esc(Y.derr)}</span></div>`; return; }
  if (!Y.deleted) { VS.skeleton(col, 4); return; }
  if (!Y.deleted.length) { col.innerHTML = `<div class="empty"><h2>Nothing deleted in the last 30 days</h2><p>When you delete a style it waits here for 30 days, so you can put it back. The copy on Drive is never removed.</p></div>`; return; }
  col.innerHTML = `<ul class="syl" role="list" aria-label="Recently deleted">${Y.deleted.map(d => `<li class="syr" style="grid-template-columns:minmax(0,1fr) auto auto" data-dk="${d.kind}" data-did="${esc(d.id)}"><div><div class="nm">${esc(d.name)}</div><div class="sub">${esc(LBL[d.kind])} · deleted ${esc(ago(d.at))}${d.used_n ? ' · was used in ' + plural(d.used_n, 'video') : ''}</div></div>
    <span class="use-t">${d.days_left} day${d.days_left === 1 ? '' : 's'} left</span><button class="vs-btn vs-btn--secondary vs-btn--sm" type="button" data-restore ${online() ? '' : `disabled data-vs-tip="${OFFWHY}"`}>${ic('undo', 13)}<span>Restore</span></button></li>`).join('')}</ul>`;
  $$('[data-restore]').forEach(b => b.onclick = () => { const li = b.closest('.syr'); VS.busy(b, true); restore(li.dataset.dk, li.dataset.did).then(() => VS.busy(b, false)); });
}
// ---------------------------------------------------------------- keys: Up/Down move, Enter edit, F2 rename, Delete delete, / search
function onKey(e) {
  if (e.defaultPrevented || e.ctrlKey || e.metaKey || e.altKey) return; const t = e.target, typing = t.matches && t.matches('input,textarea,[contenteditable]');
  if (typing || document.querySelector('.vs-modal:not([hidden])') || Y.view !== 'styles') return;
  const lis = $$('.syr:not(.bad)'); if (!lis.length) return; const i = lis.findIndex(l => l.dataset.k + ':' + l.dataset.id === Y.sel), cur = lis[i];
  if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { e.preventDefault(); const n = lis[Math.max(0, Math.min(lis.length - 1, (i < 0 ? 0 : i) + (e.key === 'ArrowDown' ? 1 : -1)))]; pick(n.dataset.k + ':' + n.dataset.id); n.focus(); n.scrollIntoView({block: 'nearest'}); }
  else if (!t.closest('.syr') && !t.matches('.col')) return;
  else if (e.key === 'Enter' && cur && !t.closest('button')) { e.preventDefault(); doAct('edit', cur.dataset.k, cur.dataset.id); }
  else if (e.key === 'F2' && cur) { e.preventDefault(); doAct('rename', cur.dataset.k, cur.dataset.id); }
  else if ((e.key === 'd' || e.key === 'D') && cur && !e.shiftKey) { e.preventDefault(); doAct('dup', cur.dataset.k, cur.dataset.id); }
  else if (e.key === 'Delete' && cur) { e.preventDefault(); doAct('delete', cur.dataset.k, cur.dataset.id); }
}
document.addEventListener('keydown', e => { if (e.key !== '/' || e.defaultPrevented || e.ctrlKey || e.metaKey || e.altKey || !Y.root || !document.body.contains(Y.root) || Studio.view().page !== 'styles') return; const t = e.target; if (t.matches && t.matches('input,textarea,[contenteditable]')) return; if (document.querySelector('.vs-modal:not([hidden]), #insp[data-open]')) return; e.preventDefault(); const q = document.getElementById('sy-q'); if (q) q.focus(); });
// ---------------------------------------------------------------- hooks
Studio.pages = Studio.pages || {};
Studio.pages.styles = {html, wire, refresh: () => { if (Y.root && document.body.contains(Y.root) && Studio.view().page === 'styles') { syncOnline(); load(true); } },
  section: () => { const r = Y.sel && find(Y.sel); return r && Y.view === 'styles' ? {section: SECTION[r.kind], ctx: {id: r.id}} : null; }};
Studio.stylesState = Y;
document.addEventListener('studio:conn', () => { if (!Y.root || !document.body.contains(Y.root) || Studio.view().page !== 'styles') return; const on = online(); if (on === Y.wasOn) return; Y.wasOn = on; syncOnline(); if (on) { Y.dtoken = ''; load(true); } else { paintList(); paintDetail(); } });          // only when it changes: no repaint loop while the connection manager keeps probing
document.addEventListener('studio:card-done', () => { if (Studio.view().page === 'styles') Studio.pages.styles.refresh(); });
document.addEventListener('studio:style-changed', async e => {
  if (Studio.view().page !== 'styles') return; await load(true); const d = e.detail || {}; if (!d.kind || !d.id) return;          // from an editor's "Update style": say who uses it and offer the next step in the same toast
  const r = find(d.kind + ':' + d.id); if (!r) return; const n = r.used_n || 0, two = d.kind === 'looks' || d.kind === 'subtitles';
  Studio.toast({kind: 'ok', title: 'Style “' + r.name + '” updated', text: d.kind === 'diagrams' ? 'Designs are copied into a beat, so no video changes.' : n ? `Used in ${plural(n, 'video')}; they keep their own copy.` : 'No video uses it yet.', key: 'sy-upd-' + Date.now(), timeout: 9000, action: two ? {label: 'Apply to other videos…', fn: () => applyDialog(r)} : null});
});
Studio.addCommands && Studio.addCommands('styles', () => {
  const on = conn.state === 'connected', go = fn => () => { Studio.go('styles'); setTimeout(fn, 160); };
  const out = KINDS.map(([k]) => ({g: 'Open', label: 'New ' + ONE[k], hint: 'Styles', ok: on, why: OFFWHY, run: go(() => newStyle(k))}));
  out.push({g: 'Open', label: 'Import styles…', hint: 'Styles', ok: on, why: OFFWHY, run: go(() => importDialog())}, {g: 'Open', label: 'Export all styles', hint: 'Styles', ok: on, why: OFFWHY, run: go(() => exportFile(null))});
  rows().slice(0, 80).forEach(r => out.push({g: 'Open', label: 'Edit style: ' + r.name, hint: LBL[r.kind], ok: on, why: OFFWHY, run: go(() => { Y.view = 'styles'; Y.kind = ''; Y.q = ''; Y.sel = key(r); paintFilters(); paintList(); paintDetail(); edit(r); })}));
  return out;
});
})();
