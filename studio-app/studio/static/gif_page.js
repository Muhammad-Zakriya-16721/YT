// GIF studio (IA v3, build session 12). A full-screen layer: Studio.gifStudio.open({from, source, beat, type}). Opened from Scenes, the card and diagram editors, the Library and (for session 16) the Render result:
//   Studio.gifStudio.open({from: 'Render', source: {type: 'draft', file: 'draft.mp4'}})  // `from` = the word after "Back to"; `source` = a source object (see gif_api.resolve) or omit it to use the remembered one.
// The server (gif_api.py / gif_core.py) owns every decision: validation, the estimate (model, then a real sample encode), the preview (a real GIF window, cached), the Make job, exports, Library, Use in this video.
// This file draws: source cards, source picker, preview + transport, trim bar, estimate card, options, presets, tabs (Options / JSON / Docs / Ask AI / History). Styles reuse card_page.css (.cd-*) + gif_page.css (.gf-*).
(window.__off = window.__off || {})['gif'] && window.__off['gif'].forEach(f => f());
const __mine = window.__off['gif'] = [];
const on = (t, ev, fn, o) => { t.addEventListener(ev, fn, o); __mine.push(() => t.removeEventListener(ev, fn, o)); };
const Studio = window.Studio = window.Studio || {}, VS = window.VS;
const {esc, fileURL, clamp, typingIn, download, clip} = window.EditorKit;
const toast = (kind, title, text, o) => Studio.toast && Studio.toast(Object.assign({kind, title, text: text || ''}, o || {}));
const online = () => !(Studio.conn && Studio.conn.state !== 'connected');
const reduced = () => !!(VS && VS.reduced && VS.reduced());
const info = (t, d) => VS.infoBtn(t, d).replace('<button ', '<button data-vs-offline-ok ');
const MB = 1048576;
let G = null, rootEl = null, dlg = null, onKey = null, saveT = 0, kickT = 0, pollOn = false, trimDrag = null, upBusy = false;

async function call(a, ms) {
  try {
    const r = await Promise.race([(window.Studio && Studio.guard ? Studio.guard('gif', x => server.act(x), a) : server.act(a)), new Promise((_, rej) => setTimeout(() => rej(new Error('timeout')), ms || 90000))]);
    if (!r || typeof r !== 'object') throw new Error('not delivered');
    Studio.ok && Studio.ok('gif'); return r;
  } catch (e) { Studio.fail && Studio.fail('gif'); return {ok: false, error: 'The server did not answer. Nothing was changed.', offline: true}; }
}
const IC = {back: '<path d="M15 6l-6 6 6 6"/>', play: '<path d="M8 5.5v13l11-6.5z" fill="currentColor"/>', pause: '<path d="M8 5.5v13M16 5.5v13" stroke-width="3"/>', clip: '<rect x="4.5" y="5.5" width="15" height="13" rx="2"/><path d="M9 9h6v6H9z"/>',
  anim: '<path d="M12 4.5l7 4v7l-7 4-7-4v-7z"/><path d="M12 12l7-3.5M12 12v7.5M12 12L5 8.5"/>', pics: '<rect x="4.5" y="5.5" width="15" height="13" rx="2"/><circle cx="9.5" cy="10" r="1.5"/><path d="M5 17l4.5-4.5 3 3 2.5-2.5 4 4"/>',
  up: '<path d="M12 16V5M7.5 9.5L12 5l4.5 4.5M5 19h14"/>', film: '<rect x="4.5" y="4.5" width="15" height="15" rx="2"/><path d="M8.5 4.5v15M15.5 4.5v15M4.5 9h4M4.5 15h4M15.5 9h4M15.5 15h4"/>',
  dl: '<path d="M12 4.5v10M7.5 10.5L12 15l4.5-4.5M5 19h14"/>', gif: '<rect x="3.5" y="7" width="17" height="10" rx="2"/><path d="M9 10.5H7.5v3H9M11.5 10.5v3M14 13.5v-3h2"/>', adv: '<path d="M5 8h9M18 8h1M5 16h1M10 16h9"/><circle cx="16" cy="8" r="2"/><circle cx="8" cy="16" r="2"/>',
  trash: '<path d="M5 7h14M10 7V5h4v2M7 7l1 12h8l1-12"/>', copy: '<rect x="8.5" y="8.5" width="10" height="11" rx="2"/><path d="M15.5 8.5V6.5a2 2 0 0 0-2-2h-7a2 2 0 0 0-2 2v8a2 2 0 0 0 2 2h2"/>', warn: '<path d="M12 4.5l8 14H4z"/><path d="M12 10v4M12 16.4v.1"/>',
  ok: '<circle cx="12" cy="12" r="8.5"/><path d="M8.5 12.2l2.4 2.4 4.6-4.9"/>', spark: '<path d="M12 4.5l1.8 5.2 5.2 1.8-5.2 1.8L12 18.5l-1.8-5.2L5 11.5l5.2-1.8z"/>', plus: '<path d="M12 5v14M5 12h14"/>', x: '<path d="M6.5 6.5l11 11M17.5 6.5l-11 11"/>', lib: '<path d="M5 5.5h4v13H5zM11 5.5h4v13h-4zM17 7l2.5.8-3 11.2-2.5-.8"/>'};
const ic = (k, s) => `<svg class="cd-ic" width="${s || 16}" height="${s || 16}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${IC[k] || ''}</svg>`;
const $ = s => rootEl && rootEl.querySelector(s), $$ = s => rootEl ? [...rootEl.querySelectorAll(s)] : [];
const seg = (id, label, opts, val) => `<div class="vs-seg gf-seg" data-vs="seg" role="radiogroup" aria-label="${esc(label)}" id="${id}"><i class="vs-seg__thumb"></i>${opts.map(([v, l]) => `<button class="vs-seg__opt" type="button" role="radio" data-value="${esc(v)}" aria-checked="${String(v) === String(val)}">${esc(l)}</button>`).join('')}</div>`;
const sel = (id, label, opts, val) => `<div class="vs-select gf-sel" data-vs="select" id="${id}" data-placeholder="Choose" aria-labelledby="${id}-l"><span class="vs-sr" id="${id}-l">${esc(label)}</span><span class="vs-select__label">${esc(label)}</span><button class="vs-select__btn" type="button"><span class="vs-select__val"></span><span class="vs-select__chev" data-vs-icon="chevron"></span></button><div class="vs-list">${opts.map(([v, l]) => `<div role="option" data-value="${esc(v)}"${String(v) === String(val) ? ' data-selected' : ''} data-label="${esc(l)}">${esc(l)}</div>`).join('')}</div></div>`;
const eq = () => '<span class="vs-working__eq" aria-hidden="true"><i></i><i></i><i></i><i></i><i></i></span>';
const mbs = b => b >= 99 * 1024 ? (b / MB).toFixed(b / MB >= 10 ? 1 : 1) + ' MB' : Math.max(1, Math.round(b / 1024)) + ' KB';
const sec = t => (+t).toFixed(1);
const clock = t => { t = Math.max(0, +t || 0); return Math.floor(t / 60) + ':' + (t % 60).toFixed(1).padStart(4, '0'); };
const S = () => G.S, C = () => G.cfg, I = () => G.S && G.S.info, A = () => G.S && G.S.cfg && G.S.cfg.source;
const sig = () => JSON.stringify([C().source, C().trim, C().settings]);
const cap = () => (S().limits.cap_mb) * MB;
const typeOf = () => (C().source || {}).type || null;
const GROUP = {beat: 'clip', anim: 'anim', pictures: 'pics', upload: 'up', draft: 'film', library: 'up'};

// ------------------------------------------------------------------ dialogs
function closeDlg(v) { if (!dlg) return; const d = dlg; dlg = null; document.removeEventListener('keydown', d.key, true); d.el.remove(); if (d.ret && d.ret.isConnected) d.ret.focus(); d.res(v); }
function openDlg(o) {
  closeDlg('cancel'); const ret = document.activeElement;
  return new Promise(res => {
    const el = document.createElement('div'); el.className = 'cd-over'; el.setAttribute('role', 'dialog'); el.setAttribute('aria-modal', 'true'); el.setAttribute('aria-labelledby', 'gf-dt');
    el.innerHTML = `<div class="cd-over__c"><h2 id="gf-dt">${esc(o.title)}</h2><p>${o.body || ''}</p>${o.extra || ''}<div class="cd-over__b">${o.buttons.map(([k, l, c]) => `<button class="vs-btn vs-btn--${c}" type="button" data-k="${k}">${esc(l)}</button>`).join('')}</div></div>`; (rootEl || document.body).appendChild(el);
    if (VS.init) VS.init(el);
    const chosen = {}; el.querySelectorAll('.vs-select[data-f]').forEach(x => x.addEventListener('vs:change', ev => { chosen[x.dataset.f] = ev.detail.value; }));
    const vals = () => { const v = {}; el.querySelectorAll('[data-f]').forEach(f => { v[f.dataset.f] = f.matches('.vs-select') ? (chosen[f.dataset.f] != null ? chosen[f.dataset.f] : ((f.querySelector('[data-selected]') || {}).dataset || {}).value) : f.value; }); return v; };
    const key = e => { if (e.key === 'Escape') { if (el.querySelector('.vs-select.is-open')) return; e.preventDefault(); e.stopPropagation(); closeDlg('cancel'); } else if (e.key === 'Tab') { const f = [...el.querySelectorAll('button:not([disabled]),input,textarea')], i = f.indexOf(document.activeElement); e.preventDefault(); f[(i + (e.shiftKey ? f.length - 1 : 1) + f.length) % f.length].focus(); } e.stopPropagation(); };
    document.addEventListener('keydown', key, true); dlg = {el, key, res, ret};
    el.querySelectorAll('.cd-over__b button').forEach(b => b.onclick = () => closeDlg({k: b.dataset.k, v: vals()}));
    (el.querySelector(`[data-k="${o.first}"]`) || el.querySelector('button')).focus();
  });
}

// ------------------------------------------------------------------ shell
function shell() {
  return `<header class="cd-top"><button class="vs-btn vs-btn--ghost" id="gf-back" type="button" data-vs-offline-ok>${ic('back', 16)}<span>Back to ${esc(G.from)}</span></button><h1 class="cd-title">GIF studio ${info('Turns a clip, a card or diagram animation, pictures, an upload or a range of the draft into a GIF. The size estimate is checked against a real encode.', 'gif-studio')}</h1>
    <span class="cd-chip" id="gf-chip" role="status" aria-live="polite" data-s="clean"><span>Settings are remembered per video</span></span><span class="cd-sp"></span><span class="gf-esc">Esc closes. Settings are remembered per video.</span></header>
  <div class="cd-body"><aside class="cd-left col" aria-label="Source and presets"><div class="cd-h"><span class="vs-cap">Source</span>${info('Choose what the GIF is made from: a clip of this video, a card or diagram animation, pictures in order, an upload, or a range of the rendered draft.', 'gif-source')}</div><div id="gf-src" class="gf-src"></div>
    <div class="cd-h"><span class="vs-cap">Presets</span>${info('Small, Balanced and Best set width, frame rate and colours; the sizes are for this clip. Save your own, or let Best that fits choose for a target size.', 'gif-presets')}</div><div id="gf-pre"></div></aside>
  <main class="cd-mid col" aria-label="Preview and trim"><div class="gf-head"><div><div class="vs-cap">Tools · GIF studio</div><h2 class="gf-h2">Make a GIF</h2></div><button class="vs-btn vs-btn--ghost vs-btn--sm" id="gf-adv" type="button" data-vs-tip="The advanced settings form (Alt .)">${ic('adv', 14)}<span>Advanced</span></button></div>
    <div id="gf-pick" class="gf-pick"></div>
    <div class="gf-stagew"><div class="gf-stage" id="gf-stage"><div class="gf-tag" id="gf-tag"></div><video id="gf-vid" muted playsinline loop preload="auto" aria-label="GIF preview" hidden></video><div class="gf-ph" id="gf-ph" role="status"></div></div></div>
    <div class="gf-tr" id="gf-tr"></div>
    <div class="gf-trim"><div class="gf-trimh"><span class="vs-cap">Trim ${info('The part that becomes the GIF: start and length, at most 10 seconds. Drag the box, drag its edges, type seconds, or press [ and ] at the playhead.', 'gif-trim')}</span><span class="gf-trimf" id="gf-trimf"></span></div><div class="gf-track" id="gf-track" tabindex="0" role="group" aria-label="Trim bar"><div class="gf-win" id="gf-win"><i data-h="l"></i><i data-h="r"></i></div><div class="gf-ph-line" id="gf-pl"></div></div></div>
    <section class="gf-est" id="gf-est" aria-label="Estimated size"></section></main>
  <aside class="cd-right col" aria-label="GIF settings"><div class="cd-tabs" role="tablist" aria-label="GIF settings">${[['opts', 'Options'], ['json', 'JSON'], ['docs', 'Docs'], ['ai', 'Ask AI'], ['hist', 'History']].map(([k, l]) => `<button class="cd-tab" role="tab" type="button" id="gf-t-${k}" data-tab="${k}" aria-selected="false" aria-controls="gf-p-${k}">${l}</button>`).join('')}</div>
    ${['opts', 'json', 'docs', 'ai', 'hist'].map(k => `<div class="cd-pane" id="gf-p-${k}" role="tabpanel" aria-labelledby="gf-t-${k}" hidden></div>`).join('')}</aside></div>`;
}
function chip(state, why) {
  const c = $('#gf-chip'); if (!c) return; const T = {clean: 'Settings are remembered per video', saving: 'Saving settings…', saved: 'Settings saved ' + new Date().toTimeString().slice(0, 5), error: 'Not saved: ' + (why || 'the settings could not be written')};
  c.dataset.s = state; c.querySelector('span').textContent = T[state] || '';
}

// ------------------------------------------------------------------ state from the server
function adopt(r) {
  if (!r || r.same) return; G.S = r; G.cfg = JSON.parse(JSON.stringify(r.cfg)); G.job = r.job; G.aux = r.aux;
}
const why0 = () => !online() ? 'Needs the server' : (!S().ffmpeg ? 'ffmpeg is not installed on this machine' : '');
function paintAll() { paintSrc(); paintPre(); paintPick(); paintTrim(); paintTr(); paintStage(); paintEst(); paintTabs(); }

// ------------------------------------------------------------------ source cards + picker
function srcDefs() {
  const b = S().sources.beats, clips = b.filter(x => x.clip), anims = b.filter(x => x.anim), pics = S().sources.pictures, drafts = S().sources.drafts, t = typeOf(), i = I();
  const d = (type, title, sub, n, whyOff) => ({type, title, sub, n, off: whyOff || ''});
  return [d('beat', 'A clip from this video', t === 'beat' && i ? `beat ${i.beat} · ${sec(i.avail || 0)} s` : `${clips.length} beat${clips.length === 1 ? '' : 's'} with a clip`, clips.length, clips.length ? '' : 'No beat has a clip yet. Add one in Scenes.'),
    d('anim', 'A card or diagram animation', t === 'anim' && i ? `beat ${i.beat} · ${i.kind}` : 'reveal order as frames', anims.length, anims.length ? '' : 'No beat has a card or diagram yet. Make one in Scenes.'),
    d('pictures', 'Pictures in order', t === 'pictures' && i ? i.label : 'seconds each', pics.length, pics.length ? '' : 'This video has no pictures yet. Add some in Scenes.'),
    d('upload', 'Upload a clip or GIF', t === 'upload' && i ? i.label : 'mp4, webm, mov, gif', 1, ''),
    d('draft', 'The whole draft', t === 'draft' && i ? i.label : 'cut a range', drafts.length, drafts.length ? '' : 'Render a draft first, then cut a range of it here.')];
}
function paintSrc() {
  const el = $('#gf-src'); if (!el) return; const t = G.pickType || typeOf(), lib = typeOf() === 'library';
  el.innerHTML = srcDefs().map(s => `<button class="gf-sc${t === s.type ? ' is-on' : ''}" type="button" data-t="${s.type}" aria-pressed="${t === s.type}"${s.off ? ` aria-disabled="true" data-vs-tip="${esc(s.off)}"` : ''}><span class="gf-sci">${ic(GROUP[s.type], 17)}</span><span class="gf-sct"><b>${esc(s.title)}</b><small>${esc(s.sub)}</small></span></button>`).join('')
    + (lib ? `<div class="gf-lib">${ic('lib', 14)}<span>Library file: ${esc((I() || {}).label || '')}</span></div>` : '');
  $$('#gf-src .gf-sc').forEach(b => b.onclick = () => { if (b.getAttribute('aria-disabled') === 'true') { toast('info', b.getAttribute('data-vs-tip'), '', {key: 'gf-off'}); return; } chooseType(b.dataset.t); });
}
async function chooseType(t) {
  G.pickType = t; paintSrc(); paintPick();
  if (t === typeOf() && !(t === 'beat' || t === 'anim') ) return;
  if (t === 'beat' || t === 'anim') { const rows = S().sources.beats.filter(x => t === 'beat' ? x.clip : x.anim); const cur = (Studio.scenesStep && Studio.scenesStep._cur && Studio.scenesStep._cur()) || 0; const row = rows.find(x => x.beat === G.wantBeat) || rows.find(x => x.beat === cur) || rows[0]; if (row) await pickSource({type: t, beat: row.beat}); }
  else if (t === 'pictures') { const ps = S().sources.pictures; await pickSource({type: 'pictures', ids: ps.slice(0, Math.min(3, ps.length)).map(p => p.id), seconds: 1.5}); }
  else if (t === 'draft') { const d = S().sources.drafts[0]; if (d) await pickSource({type: 'draft', file: d.file}); }
}
async function pickSource(src) {
  if (!online()) return; chip('saving'); Studio.save && Studio.save('saving'); const r = await call({op: 'pick', source: src}); if (!G) return;
  if (r.ok === false) { chip('error', r.error); Studio.save && Studio.save('error', () => pickSource(src), 'source', 'Not saved'); toast('error', 'This source cannot be used', r.error, {key: 'gf-src'}); G.err = r.error; paintAll(); return; }
  G.err = null; adopt(r); G.est = null; G.pv = null; G.pickType = null; chip('saved'); Studio.save && Studio.save('saved'); paintAll(); kickAux(0);
}
function paintPick() {
  const el = $('#gf-pick'); if (!el) return; const t = G.pickType || typeOf(); const beats = S().sources.beats;
  if (t === 'beat' || t === 'anim') {
    const rows = beats.filter(x => t === 'beat' ? x.clip : x.anim), cur = typeOf() === t && I() ? I().beat : 0;
    el.innerHTML = `<div class="gf-pr"><span class="vs-cap">${t === 'beat' ? 'Clip of beat' : 'Card or diagram of beat'}</span>${sel('gf-beat', 'Beat', rows.map(x => [x.beat, `Beat ${x.beat} · ${x.kind === 'media' ? (x.media_kind + ' ' + sec(x.dur || 0) + ' s') : x.kind} · ${x.text.slice(0, 44)}`]), cur || (rows[0] && rows[0].beat))}</div>`; VS.init(el);
    $('#gf-beat').addEventListener('vs:change', e => { const n = +e.detail.value; if (!(typeOf() === t && I() && I().beat === n)) pickSource({type: t, beat: n}); });
  } else if (t === 'pictures') {
    const ps = S().sources.pictures, ids = (typeOf() === 'pictures' && C().source.ids) || [], secs = (C().source && C().source.seconds) || 1.5;
    el.innerHTML = `<div class="gf-pr gf-pr--pics"><span class="vs-cap">Pictures, in the order you click them</span><div class="gf-pgrid" role="group" aria-label="Pictures of this video">${ps.map(p => { const k = ids.indexOf(p.id); return `<button type="button" class="gf-pic${k >= 0 ? ' is-on' : ''}" data-id="${esc(p.id)}" aria-pressed="${k >= 0}" aria-label="${esc(p.label)}"><img alt="" src="${fileURL(p.poster)}" loading="lazy">${k >= 0 ? `<b>${k + 1}</b>` : ''}</button>`; }).join('')}</div>
      <label class="gf-secs"><span class="vs-cap">Seconds each</span><span class="cd-step"><button class="vs-ibtn" type="button" data-sd="-0.5" aria-label="Less">−</button><input class="cd-in" id="gf-secs" type="text" inputmode="decimal" value="${secs}" aria-label="Seconds per picture" data-vs-offline-ok><button class="vs-ibtn" type="button" data-sd="0.5" aria-label="More">+</button></span></label></div>`;
    const apply = () => { const sd = clamp(+($('#gf-secs').value) || 1.5, 0.2, 10); const cur = (typeOf() === 'pictures' && C().source.ids) || []; if (cur.length) pickSource({type: 'pictures', ids: cur, seconds: sd}); };
    $$('.gf-pic').forEach(b => b.onclick = () => { let cur = ((typeOf() === 'pictures' && C().source.ids) || []).slice(); const k = cur.indexOf(b.dataset.id); if (k >= 0) cur.splice(k, 1); else cur.push(b.dataset.id); if (!cur.length) { toast('info', 'Keep at least one picture', '', {key: 'gf-p1'}); return; } pickSource({type: 'pictures', ids: cur, seconds: clamp(+($('#gf-secs').value) || 1.5, 0.2, 10)}); });
    $$('[data-sd]').forEach(b => b.onclick = () => { const i = $('#gf-secs'); i.value = clamp((+i.value || 1.5) + +b.dataset.sd, 0.2, 10).toFixed(1).replace(/\.0$/, ''); apply(); }); $('#gf-secs').onchange = apply;
  } else if (t === 'upload') {
    const nm = typeOf() === 'upload' && I() ? I().label : '';
    el.innerHTML = `<div class="gf-pr"><div class="gf-drop${upBusy ? ' is-busy' : ''}" id="gf-drop" tabindex="0" role="button" aria-label="Drop a clip or GIF here, or press Enter to choose a file"${!online() ? ' aria-disabled="true"' : ''}>${ic('up', 18)}<span id="gf-droptx">${upBusy ? 'Checking the file…' : (nm ? 'Using ' + esc(nm) + '. Drop another to replace it.' : 'Drop an mp4, webm, mov or GIF here, or choose a file')}</span><button class="vs-btn vs-btn--secondary vs-btn--sm" type="button" id="gf-choose"${!online() || upBusy ? ' disabled' : ''}${!online() ? ' data-vs-tip="Needs the server"' : ''}>Choose a file</button></div><input type="file" id="gf-file" hidden accept=".mp4,.mov,.webm,.mkv,.m4v,.gif,video/*,image/gif"></div>`;
    const f = $('#gf-file'); $('#gf-choose').onclick = () => f.click(); $('#gf-drop').onkeydown = e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); f.click(); } }; f.onchange = () => { if (f.files[0]) upload(f.files[0]); f.value = ''; };
    const dr = $('#gf-drop'); dr.ondragover = e => { e.preventDefault(); dr.classList.add('is-over'); }; dr.ondragleave = () => dr.classList.remove('is-over'); dr.ondrop = e => { e.preventDefault(); dr.classList.remove('is-over'); if (e.dataTransfer.files[0]) upload(e.dataTransfer.files[0]); };
  } else if (t === 'draft') {
    const ds = S().sources.drafts, cur = typeOf() === 'draft' ? C().source.file : (ds[0] && ds[0].file);
    el.innerHTML = `<div class="gf-pr"><span class="vs-cap">Rendered file</span>${sel('gf-draft', 'Rendered file', ds.map(d => [d.file, `${d.file} · ${sec(d.seconds)} s · ${d.w}x${d.h}`]), cur)}</div>`; VS.init(el);
    $('#gf-draft').addEventListener('vs:change', e => { if (!(typeOf() === 'draft' && C().source.file === e.detail.value)) pickSource({type: 'draft', file: e.detail.value}); });
  } else if (t === 'library') { el.innerHTML = `<div class="gf-pr"><span class="vs-cap">Source</span><span class="gf-libn">${ic('lib', 14)} Library file: ${esc((I() || {}).label || '')}</span></div>`; }
  else el.innerHTML = G.err ? `<p class="gf-hint gf-hint--bad">${ic('warn', 14)} ${esc(G.err)}</p>` : `<p class="gf-hint">Choose a source on the left to start.</p>`;
}
function xhrUpload(f) {
  return new Promise((res, rej) => { const x = new XMLHttpRequest(), fd = new FormData(); fd.append('files', f, f.name); x.open('POST', window.EditorKit.base() + '/gradio_api/upload');
    x.onload = () => { if (x.status === 413) rej(new Error('the server refused the file as too large')); else if (x.status >= 200 && x.status < 300) { try { res(JSON.parse(x.responseText)[0]); } catch (e) { rej(new Error('the upload answer was not understood')); } } else rej(new Error('the upload failed (' + x.status + ')')); };
    x.onerror = () => rej(new Error('the connection dropped during the upload')); x.send(fd); });
}
async function upload(f) {
  if (!online() || upBusy) return; if (!f.size) { toast('error', 'That file is empty', 'Choose another file.', {key: 'gf-up'}); return; } if (!/\.(mp4|mov|webm|mkv|m4v|gif)$/i.test(f.name)) { toast('error', 'Not a clip or GIF', 'Use an mp4, webm, mov or gif file. For pictures use Pictures in order.', {key: 'gf-up'}); return; }
  upBusy = true; paintPick();
  try { const path = await xhrUpload(f); const r = await call({op: 'upload', path, name: f.name}); if (!G) return; upBusy = false;
    if (r.ok === false) { toast('error', 'This file cannot be used', r.error, {key: 'gf-up'}); G.err = r.error; paintAll(); return; }
    G.err = null; adopt(r); G.est = null; G.pv = null; G.pickType = null; paintAll(); kickAux(0);
  } catch (e) { upBusy = false; if (G) { toast('error', 'Upload failed', (e && e.message || '') + '. Nothing was added.', {key: 'gf-up'}); paintPick(); } }
}

// ------------------------------------------------------------------ presets
const same = (a, b) => ['width', 'fps', 'colors', 'dither', 'palette'].every(k => a[k] === b[k]);
function paintPre() {
  const el = $('#gf-pre'); if (!el) return; const sS = C().settings, i = I(), pb = i && i.preset_bytes, names = {small: 'Small', balanced: 'Balanced', best: 'Best'}, pm = i && i.preset_measured;
  const lab = p => `${p.width} px · ${p.fps} fps`;
  el.innerHTML = ['small', 'balanced', 'best'].map(k => { const p = S().presets.builtin[k], on = same(sS, p); return `<button class="gf-pre${on ? ' is-on' : ''}" type="button" data-p="${k}" aria-pressed="${on}"><b>${names[k]}</b><span class="vs-num">${lab(p)}${pb ? ' · ' + (pm ? '' : '~') + mbs(pb[k]) : ''}</span></button>`; }).join('')
    + S().presets.saved.map(p => { const on = same(sS, p.settings); return `<div class="gf-pre gf-pre--s${on ? ' is-on' : ''}"><button type="button" class="gf-pbtn" data-sp="${esc(p.name)}" aria-pressed="${on}"><b>${esc(p.name)}</b><span class="vs-num">saved</span></button><button class="vs-ibtn" type="button" data-del="${esc(p.name)}" aria-label="Delete the preset ${esc(p.name)}" data-vs-tip="Delete this preset">${ic('x', 12)}</button></div>`; }).join('')
    + `<div class="gf-prea"><button class="vs-btn vs-btn--ghost vs-btn--sm" id="gf-psave" type="button"${!online() ? ' disabled data-vs-tip="Needs the server"' : ''}>${ic('plus', 14)}<span>Save current as preset</span></button></div>
    <div class="gf-combo"><button class="vs-btn vs-btn--secondary vs-btn--sm" id="gf-combo" type="button"${why0() || !I() ? ` disabled data-vs-tip="${esc(why0() || 'Choose a source first')}"` : ''}>${ic('spark', 14)}<span>Best that fits ${C().target_mb} MB</span></button><span class="gf-tl">Target</span><span class="cd-step gf-tgt"><button class="vs-ibtn" type="button" data-tg="-0.5" aria-label="Lower the target">−</button><input class="cd-in" id="gf-tg" type="text" inputmode="decimal" value="${C().target_mb}" aria-label="Target size in MB" data-vs-offline-ok><button class="vs-ibtn" type="button" data-tg="0.5" aria-label="Raise the target">+</button></span><span class="gf-mb">MB</span></div>`;
  $$('#gf-pre [data-p]').forEach(b => b.onclick = () => setCfg({settings: S().presets.builtin[b.dataset.p]}));
  $$('#gf-pre [data-sp]').forEach(b => b.onclick = () => setCfg({settings: S().presets.saved.find(p => p.name === b.dataset.sp).settings}));
  $$('#gf-pre [data-del]').forEach(b => b.onclick = async () => { const r = await call({op: 'preset', action: 'delete', name: b.dataset.del}); if (r.ok === false) { toast('error', 'Not deleted', r.error); return; } S().presets.saved = r.saved; paintPre(); toast('info', 'Preset deleted', b.dataset.del, {key: 'gf-pd'}); });
  $('#gf-psave').onclick = savePreset; $('#gf-combo').onclick = () => runCombo();
  const tg = $('#gf-tg'), setT = v => { v = clamp(Math.round(v * 2) / 2, 1, 10); tg.value = v; C().target_mb = v; commitSoon(); paintEst(); };
  $$('[data-tg]').forEach(b => b.onclick = () => setT((+tg.value || 5) + +b.dataset.tg)); tg.onchange = () => setT(+tg.value || 5);
}
async function savePreset() {
  const r = await openDlg({title: 'Save these settings as a preset', body: 'The preset keeps width, frame rate, colours, dither and palette. Every video can use it.', extra: `<label class="cd-f"><span class="cd-lab">Name</span><input class="cd-in" data-f="name" type="text" maxlength="60" placeholder="My loop for lower thirds" aria-label="Preset name"></label>`, buttons: [['save', 'Save preset', 'primary'], ['cancel', 'Cancel', 'ghost']], first: 'save'});
  if (!r || r.k !== 'save') return; const name = (r.v.name || '').trim(); if (!name) { toast('error', 'Give the preset a name', '', {key: 'gf-pn'}); return; }
  const x = await call({op: 'preset', action: 'save', name, settings: C().settings}); if (x.ok === false) { toast('error', 'Not saved', x.error); return; } S().presets.saved = x.saved; paintPre(); toast('ok', 'Preset saved', name, {key: 'gf-pd'});
}
async function runCombo() {
  if (!online() || !I()) return; const b = $('#gf-combo'); if (b) b.setAttribute('aria-busy', 'true'); G.combo = true; chip('saving'); await flush();
  const r = await call({op: 'aux', kind: 'combo', target_mb: C().target_mb}); if (!G) return; if (r.ok === false) { if (b) b.removeAttribute('aria-busy'); G.combo = false; toast('error', 'Could not choose settings', r.error); return; } G.aux = r.aux; poll(true); paintEst();
}

// ------------------------------------------------------------------ settings -> server (debounced), estimate/preview requests (debounced)
function setCfg(patch) {
  if (patch.settings) C().settings = Object.assign({}, C().settings, patch.settings); if (patch.trim) C().trim = Object.assign({}, C().trim, patch.trim);
  G.est = null; paintPre(); paintTrim(); paintTr(); paintStage(); paintEst(); paintOpts(); commitSoon(); kickAux(600);
}
function commitSoon() { chip('saving'); clearTimeout(saveT); saveT = setTimeout(flush, 350); }
async function flush() {
  clearTimeout(saveT); saveT = 0; if (!G || !online()) return; const my = JSON.stringify([C().trim, C().settings, C().target_mb]); Studio.save && Studio.save('saving');
  const r = await call({op: 'set', trim: C().trim, settings: C().settings, target_mb: C().target_mb}); if (!G) return;
  if (r.ok === false) { chip('error', (r.error || '').replace(/^Not saved:\s*/i, '').split('. ')[0].slice(0, 70)); Studio.save && Studio.save('error', flush, 'gif', 'Not saved'); return; }
  const now = JSON.stringify([C().trim, C().settings, C().target_mb]); G.S = Object.assign(G.S, r); if (my === now) { G.cfg = JSON.parse(JSON.stringify(r.cfg)); } chip('saved'); Studio.save && Studio.save('saved'); paintTrim(); paintTr(); paintEst(); paintPre();
}
function kickAux(ms) {
  clearTimeout(kickT); if (!G || !I() || !online() || (G.job && G.job.state === 'running')) return;
  const sg = sig(); G.kickSig = sg; if (G.est && G.est.sig !== sg) G.est = null; paintEst();
  kickT = setTimeout(async () => { if (!G) return; await flush(); if (!G || sig() !== sg) return; const r = await call({op: 'aux', kind: 'preview', playhead: G.play || 0}); if (!G || sig() !== sg) return;
    if (r.ok === false) { if (!r.busy) { G.auxErr = r.error; paintStage(); paintEst(); } return; } G.auxErr = null; G.aux = r.aux; G.auxSig = sg; poll(true); paintStage(); paintEst(); }, ms);
}

// ------------------------------------------------------------------ polling (the connection manager owns the timer)
function poll(on) {
  if (!Studio.conn) return; if (!on) { Studio.conn.stop('gif'); pollOn = false; return; } if (pollOn) return; pollOn = true;
  Studio.conn.every('gif', async () => {
    if (!G) { poll(false); return; } const r = await call({op: 'poll'}, 15000); if (!G || r.ok === false) return; const prevJ = G.job && G.job.state; G.job = r.job; G.aux = r.aux; onAux(); onJob(prevJ);
    if (r.job.state !== 'running' && r.aux.state !== 'running') poll(false);
  }, 600, 0);
}
function onAux() {
  const a = G.aux; if (!a) return; const res = a.result || {};
  if (a.state === 'failed') { G.auxErr = a.error; G.combo = false; }
  if (res.estimate && G.auxSig === sig()) { const first = !G.est || G.est.sig !== sig(); G.est = {bytes: res.estimate.bytes, frames: res.estimate.frames, from: 'sample', sig: sig()}; if (first) refreshInfo(); }
  if (res.preview && G.auxSig === sig() && (!G.pv || G.pv.mp4 !== res.preview.mp4)) { G.pv = Object.assign({sig: sig()}, res.preview); }
  if (a.state === 'done' && res.combo && G.combo) { G.combo = false; const c = res.combo; G.comboNote = c.note || (c.fits ? '' : 'Nothing fits'); toast(c.fits ? 'ok' : 'info', c.fits ? 'Best that fits ' + mbs(c.target) : 'Over the target', c.fits ? `${c.settings.width} px · ${c.settings.fps} fps · ${c.settings.colors} colours, about ${mbs(c.bytes)}` : (c.note || ''), {key: 'gf-combo'}); setCfg({settings: c.settings}); return; }
  if (a.state !== 'running') { const b = $('#gf-combo'); if (b) b.removeAttribute('aria-busy'); }
  paintStage(); paintEst();
}
async function refreshInfo() { const sg = sig(); const r = await call({op: 'state', full: true}); if (!G || r.ok === false || sg !== sig()) return; G.S = Object.assign(G.S, {info: r.info, presets: r.presets, error: r.error}); paintPre(); paintEst(); }
function onJob(prev) {
  const j = G.job; paintEst(); paintTabs();
  if (prev === 'running' && j.state === 'done' && j.result.batch) { const nF = j.result.failed.length; toast(nF ? 'info' : 'ok', `${j.result.items.length} GIF${j.result.items.length === 1 ? '' : 's'} made`, nF ? `${nF} skipped: ${j.result.failed.map(f => 'beat ' + f.beat).join(', ')}. ${j.result.failed[0].error}` : 'Find them in History.', {key: 'gf-done'}); reloadHistory(); return; }
  if (prev === 'running' && j.state === 'done') { const it = j.result.item; G.cur = it.id; if (!S().history.some(h => h.id === it.id)) S().history.push(it); toast('ok', 'GIF saved', `${it.name}.gif · ${mbs(it.bytes)}${it.cached ? ' (reused, not encoded again)' : ''}`, {key: 'gf-done'}); Studio.save && Studio.save('saved'); G.tab = G.tab; paintTabs(); }
  if (prev === 'running' && j.state === 'failed') toast('error', 'GIF not made', j.error, {key: 'gf-fail'});
  if (prev === 'running' && j.state === 'cancelled') toast('info', 'Cancelled', 'Nothing was saved.', {key: 'gf-fail'});
}

// ------------------------------------------------------------------ preview
function paintTr() {
  const el = $('#gf-tr'); if (!el) return; const v = $('#gf-vid'), has = G.pv && v && !v.hidden, i = I(), L = i ? i.length : 0, m = C().settings.mode, on = has && !v.paused;
  const cur = has ? Math.min(L, (G.pv.start || 0) + (v.currentTime || 0)) : 0;
  el.innerHTML = `<button class="gf-play vs-btn vs-btn--primary" id="gf-play" type="button" aria-pressed="${!!on}" aria-label="${on ? 'Pause' : 'Play'} the preview"${!has ? ' disabled data-vs-tip="The preview appears when the settings stop changing"' : ''}>${ic(on ? 'pause' : 'play', 16)}</button><span class="vs-num gf-time" id="gf-time">${clock(cur)} / ${sec(L)}</span><span class="cd-sp"></span>
    <div class="gf-modes" role="radiogroup" aria-label="Play direction">${[['loop', 'Loop'], ['pingpong', 'Ping-pong'], ['reverse', 'Reverse']].map(([k, l]) => `<button class="gf-m${m === k ? ' is-on' : ''}" type="button" role="radio" aria-checked="${m === k}" data-m="${k}">${l}</button>`).join('')}</div>`;
  const p = $('#gf-play'); if (p) p.onclick = togglePlay; $$('.gf-m').forEach(b => b.onclick = () => setCfg({settings: {mode: b.dataset.m}}));
}
function togglePlay() { const v = $('#gf-vid'); if (!v || v.hidden) return; if (v.paused) v.play().catch(() => {}); else v.pause(); paintTr(); }
function paintStage() {
  const st = $('#gf-stage'), v = $('#gf-vid'), ph = $('#gf-ph'), tg = $('#gf-tag'); if (!st) return; const i = I(), s = C().settings;
  st.style.setProperty('--asp', i ? (i.out_w / i.out_h) : 1.7778);
  const run = G.aux && G.aux.state === 'running' && !G.combo;
  { const e = estInfo(); tg.textContent = i ? `preview · ${i.out_w} px · ${s.fps} fps · ${s.loop ? 'loops' : 'plays once'} · ${sec(Math.min(2, C().trim.length))} s shown${e ? ' · full GIF ' + (e.from === 'model' ? '~' : '') + mbs(e.bytes) : ''}` : ''; } tg.hidden = !i;
  const fresh = G.pv && G.pv.sig === sig();
  if (fresh && v.dataset.src !== G.pv.mp4) { v.dataset.src = G.pv.mp4; v.src = fileURL(G.pv.mp4); v.onloadeddata = () => { if (!G) return; v.hidden = false; ph.hidden = true; if (!reduced()) v.play().catch(() => {}); paintTr(); }; v.ontimeupdate = () => { const t = $('#gf-time'); if (t && G.pv && I()) t.textContent = clock(Math.min(I().length, G.pv.start + v.currentTime)) + ' / ' + sec(I().length); const pl = $('#gf-pl'); if (pl && I() && G.pv) pl.style.left = ((C().trim.start + G.pv.start + v.currentTime) / trackLen() * 100) + '%'; }; v.onplay = v.onpause = paintTr; }
  if (G.pv && !fresh) { v.classList.add('is-old'); } else v.classList.remove('is-old');
  const showV = !!G.pv && !!v.dataset.src; v.hidden = !showV; ph.hidden = showV && !run && !G.auxErr;
  ph.innerHTML = G.auxErr ? `<div class="gf-phc" role="alert">${ic('warn', 20)}<p>${esc(G.auxErr)}</p><button class="vs-btn vs-btn--secondary vs-btn--sm" type="button" id="gf-retry">Retry</button></div>`
    : run ? `<div class="gf-phc">${eq()}<p>Encoding the preview at these settings…</p></div>` : !i ? `<div class="gf-phc"><p>${esc(G.err || 'Choose a source to see a preview.')}</p></div>` : !online() ? `<div class="gf-phc"><p>The server is not reachable. A preview that was already made keeps playing.</p></div>` : `<div class="gf-phc"><p>The preview appears when the settings stop changing.</p></div>`;
  const rt = $('#gf-retry'); if (rt) rt.onclick = () => { G.auxErr = null; kickAux(0); };
  if (G.auxErr && !showV) ph.hidden = false;
}

// ------------------------------------------------------------------ trim
const trackLen = () => Math.max(((I() && I().avail) || 10), C().trim.start + C().trim.length, 0.5);
function paintTrim() {
  const f = $('#gf-trimf'), w = $('#gf-win'); if (!f) return; loadStrip(); const i = I(), t = C().trim, T = trackLen(); const max = S().limits.max_s;
  f.innerHTML = `<label>start <input class="cd-in gf-n" id="gf-ts" type="text" inputmode="decimal" value="${sec(t.start)}" aria-label="Trim start in seconds" data-vs-offline-ok> s</label><label>length <input class="cd-in gf-n" id="gf-tl" type="text" inputmode="decimal" value="${sec(t.length)}" aria-label="Trim length in seconds" data-vs-offline-ok> s</label><span>max ${max} s</span>`;
  w.style.left = (t.start / T * 100) + '%'; w.style.width = Math.max(1.5, t.length / T * 100) + '%'; $('#gf-track').setAttribute('aria-disabled', i ? 'false' : 'true');
  const bad = G.S.error && /past the end/.test(G.S.error) ? G.S.error : ''; f.dataset.bad = bad ? '1' : ''; f.title = bad;
  const num = (el, fn) => el.onchange = () => { const v = +String(el.value).replace(',', '.'); if (!isFinite(v)) { el.value = sec(t[fn]); return; } fn === 'start' ? setStart(v) : setLen(v); };
  num($('#gf-ts'), 'start'); num($('#gf-tl'), 'length');
}
async function loadStrip() {
  const tr = $('#gf-track'); if (!tr || !I() || !online()) return; const k = JSON.stringify(C().source) + '|' + Math.round(trackLen()); if (G.stripKey === k) return; G.stripKey = k;
  const r = await call({op: 'strip'}, 60000); if (!G || G.stripKey !== k) return; let im = $('#gf-strip');
  if (r.ok === false) { if (im) im.remove(); return; } if (!im) { im = document.createElement('img'); im.id = 'gf-strip'; im.className = 'gf-strip'; im.alt = ''; im.draggable = false; tr.insertBefore(im, tr.firstChild); } im.src = fileURL(r.path);
}
const maxEnd = () => (I() && I().avail) || 1e9;
function setStart(v) { const t = C().trim; v = clamp(v, 0, Math.max(0, maxEnd() - 0.1)); setCfg({trim: {start: +v.toFixed(2), length: clamp(Math.min(t.length, maxEnd() - v), 0.1, S().limits.max_s)}}); }
function setLen(v) { const t = C().trim; v = clamp(v, 0.1, S().limits.max_s); if (t.start + v > maxEnd()) v = Math.max(0.1, maxEnd() - t.start); setCfg({trim: {length: +v.toFixed(2)}}); }
function wireTrim() {
  const tr = $('#gf-track'); const px = e => { const r = tr.getBoundingClientRect(); return clamp((e.clientX - r.left) / r.width, 0, 1) * trackLen(); };
  tr.addEventListener('pointerdown', e => { if (!I()) return; const h = e.target.dataset && e.target.dataset.h; const t = C().trim; trimDrag = {mode: h || (e.target.closest('#gf-win') ? 'move' : 'seek'), x0: px(e), s0: t.start, l0: t.length}; tr.setPointerCapture(e.pointerId);
    if (trimDrag.mode === 'seek') { const t0 = px(e); G.play = clamp(t0 - t.start, 0, t.length); seekTo(); trimDrag = null; } e.preventDefault(); });
  tr.addEventListener('pointermove', e => { if (!trimDrag) return; const d = px(e) - trimDrag.x0, m = trimDrag.mode, T = maxEnd(), t = C().trim; let s = trimDrag.s0, l = trimDrag.l0;
    if (m === 'move') s = clamp(s + d, 0, Math.max(0, T - l)); else if (m === 'l') { const e0 = s + l; s = clamp(s + d, 0, e0 - 0.1); l = e0 - s; } else if (m === 'r') l = clamp(l + d, 0.1, Math.min(S().limits.max_s, T - s));
    l = Math.min(l, S().limits.max_s); C().trim = {start: +s.toFixed(2), length: +l.toFixed(2)}; paintTrim(); paintTr(); });
  const end = () => { if (!trimDrag) return; trimDrag = null; setCfg({trim: C().trim}); }; tr.addEventListener('pointerup', end); tr.addEventListener('pointercancel', end);
  tr.addEventListener('keydown', e => { if (!I()) return; const st = e.shiftKey ? 1 : 0.1, t = C().trim; if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') { e.preventDefault(); e.stopPropagation(); const d = (e.key === 'ArrowLeft' ? -st : st); e.altKey ? setLen(t.length + d) : setStart(t.start + d); } });
}
function seekTo() { const v = $('#gf-vid'); const i = I(); if (!i) return; const t = C().trim; const pl = $('#gf-pl'); if (pl) pl.style.left = ((t.start + G.play) / trackLen() * 100) + '%'; kickAux(250); }
function setIn() { const i = I(); if (!i) return; const v = $('#gf-vid'), t = C().trim, at = t.start + (G.pv && v ? (G.pv.start + (v.currentTime || 0)) : (G.play || 0)); const e0 = t.start + t.length; if (at >= e0 - 0.1) { toast('info', 'The start must be before the end', '', {key: 'gf-in'}); return; } setCfg({trim: {start: +at.toFixed(2), length: +Math.min(e0 - at, S().limits.max_s).toFixed(2)}}); }
function setOut() { const i = I(); if (!i) return; const v = $('#gf-vid'), t = C().trim, at = t.start + (G.pv && v ? (G.pv.start + (v.currentTime || 0)) : (G.play || 0)); if (at <= t.start + 0.1) { toast('info', 'The end must be after the start', '', {key: 'gf-in'}); return; } setCfg({trim: {length: +Math.min(at - t.start, S().limits.max_s).toFixed(2)}}); }

// ------------------------------------------------------------------ estimate card
function estInfo() {
  const i = I(); if (!i) return null; const s = C().settings; let bytes, from;
  if (G.est && G.est.sig === sig()) { bytes = G.est.bytes; from = 'sample'; }
  else if (i.measured_bytes != null && G.kickSig === undefined) { bytes = i.measured_bytes; from = 'sample'; }
  else { bytes = i.model_bytes; from = 'model'; }
  return {bytes, from, frames: i.frames, colors: s.colors};
}
function paintEst() {
  const el = $('#gf-est'); if (!el) return; const e = estInfo(), j = G.job, run = G.aux && G.aux.state === 'running' && !G.combo;
  if (!e) { el.innerHTML = `<div class="vs-cap">Estimated size</div><p class="gf-hint">${esc(G.err || 'Choose a source to see the size.')}</p>`; paintOpts(); return; }
  const c = cap(), over = e.bytes > c, near = !over && e.bytes > c * 0.9, fill = clamp(e.bytes / c, 0.02, 1), tgt = C().target_mb * MB;
  const status = over ? `<span class="gf-ok gf-ok--bad">${ic('warn', 14)} Over the ${S().limits.cap_mb} MB limit</span>` : near ? `<span class="gf-ok gf-ok--warn">${ic('warn', 14)} Close to the ${S().limits.cap_mb} MB limit</span>` : `<span class="gf-ok">${ic('ok', 14)} Under the ${S().limits.cap_mb} MB limit</span>`;
  el.innerHTML = `<div class="gf-estrow"><div><span class="vs-cap">Estimated size</span><b class="vs-num gf-big" id="gf-estn">${e.from === 'model' ? '~' : ''}${mbs(e.bytes)}</b></div><div><span class="vs-cap">Frames</span><b class="vs-num gf-big">${e.frames}</b></div><div><span class="vs-cap">Colours</span><b class="vs-num gf-big">${e.colors}</b></div><div class="gf-sp">${status}</div></div>
    <div class="gf-bar" role="img" aria-label="${mbs(e.bytes)} of ${S().limits.cap_mb} MB"><i style="transform:scaleX(${fill})" data-bad="${over ? 1 : ''}"></i><span style="left:${clamp(tgt / c, 0, 1) * 100}%" title="Target ${C().target_mb} MB"></span></div>
    <p class="gf-src-note">${run ? eq() + ' Measuring a real sample…' : e.from === 'sample' ? 'Measured: two real sample encodes at these settings.' : 'Model guess: rough. The measured number replaces it in a moment.'} ${info('Where the number comes from: a quick model first, then a real encode of two short samples at your exact settings. A GIF over the limit is never saved.', 'gif-estimate')}</p>
    ${over ? `<div class="gf-warn" role="alert">${ic('warn', 14)}<span>Too big for the ${S().limits.cap_mb} MB limit. ${G.suggest ? 'Try ' + G.suggest : 'Lower the width, frame rate or colours, shorten the trim, or press Best that fits.'}</span><button class="vs-btn vs-btn--secondary vs-btn--sm" id="gf-fix" type="button"${why0() ? ' disabled' : ''}>Use Best that fits</button></div>` : ''}`;
  const fx = $('#gf-fix'); if (fx) fx.onclick = () => { C().target_mb = Math.min(C().target_mb, 9); runCombo(); }; paintOpts();
}

// ------------------------------------------------------------------ options (right, tab 1) + make / download / library / use
function paintOpts() {
  const p = $('#gf-p-opts'); if (!p || p.hidden && !G.built) return; const s = C().settings, o = S().options, e = estInfo(), j = G.job || {}, running = j.state === 'running', off = why0(), over = e && e.bytes > cap();
  const reason = off || (!I() ? 'Choose a source first' : (over ? 'Over the size limit: lower a setting or press Best that fits' : (G.aux && G.aux.state === 'running' && G.combo ? 'Choosing settings' : '')));
  const item = curItem();
  if (!G.built) { G.built = true; p.innerHTML = `<div class="gf-o" id="gf-o"><div id="gf-ctl"></div><div id="gf-act"></div></div>`; }
  const ctl = `<div class="cd-f"><span class="cd-lab">Width</span>${seg('gf-w', 'Width', o.widths.map(w => [w, w]), s.width)}</div><div class="cd-f"><span class="cd-lab">Frame rate</span>${seg('gf-f', 'Frame rate', o.fps.map(w => [w, w]), s.fps)}</div>
    <div class="gf-dp"><div class="cd-f"><span class="cd-lab">Dither ${info('How colours missing from the palette are faked: flat, patterned (small) or smooth (bigger).', 'gif-dither')}</span>${sel('gf-d', 'Dither', Object.entries(o.dithers), s.dither)}</div><div class="cd-f"><span class="cd-lab">Palette</span>${sel('gf-pa', 'Palette', Object.entries(o.palettes), s.palette)}</div></div>
    <div class="cd-f"><span class="cd-lab">Colours ${info('Fewer colours make a smaller file and show bands in gradients. 256 looks best.', 'gif-options')}</span>${seg('gf-c', 'Colours', o.colors.map(w => [w, w]), s.colors)}</div>
    <label class="gf-sw"><span class="vs-switch"><input type="checkbox" id="gf-loop" ${s.loop ? 'checked' : ''}><span class="vs-switch__track"><i></i></span></span><span>Loop forever <small>${s.loop ? 'On' : 'Off: plays once'}</small></span></label><hr class="gf-hr">`;
  const c1 = $('#gf-ctl'); if (c1.dataset.h !== ctl && !c1.querySelector('.vs-select.is-open')) { c1.dataset.h = ctl; c1.innerHTML = ctl; VS.init(c1);
    $('#gf-w').addEventListener('vs:change', ev => setCfg({settings: {width: +ev.detail.value}})); $('#gf-f').addEventListener('vs:change', ev => setCfg({settings: {fps: +ev.detail.value}})); $('#gf-c').addEventListener('vs:change', ev => setCfg({settings: {colors: +ev.detail.value}}));
    $('#gf-d').addEventListener('vs:change', ev => setCfg({settings: {dither: ev.detail.value}})); $('#gf-pa').addEventListener('vs:change', ev => setCfg({settings: {palette: ev.detail.value}})); $('#gf-loop').onchange = ev => setCfg({settings: {loop: ev.target.checked}}); }
  const html = `<button class="vs-btn vs-btn--primary gf-make" id="gf-make" type="button"${running ? ' aria-busy="true"' : ''}${reason && !running ? ` disabled data-vs-tip="${esc(reason)}"` : ''}>${running ? `${eq()}<span>Encoding ${Math.round((j.progress || 0) * 100)}% · ${Math.round(j.elapsed || 0)} s</span>` : `${ic('gif', 16)}<span>Make GIF</span>`}</button>
    ${running ? `<div class="gf-prog"><i style="transform:scaleX(${clamp(j.progress || 0.03, 0.03, 1)})"></i></div><button class="vs-btn vs-btn--ghost vs-btn--sm gf-cancel" id="gf-cancel" type="button">Cancel</button>` : ''}
    ${j.state === 'failed' ? `<div class="gf-fail" role="alert">${ic('warn', 14)}<div><b>The GIF was not made.</b><pre>${esc(j.error)}</pre></div><button class="vs-btn vs-btn--secondary vs-btn--sm" id="gf-retry2" type="button">Retry</button></div>` : ''}
    <div class="cd-row2 gf-two"><button class="vs-btn vs-btn--secondary" id="gf-dl" type="button"${!item || off ? ` disabled data-vs-tip="${esc(off || 'Make the GIF first')}"` : ''}>${ic('dl', 14)}<span>Download</span></button><button class="vs-btn vs-btn--secondary" id="gf-lib" type="button"${!item || off ? ` disabled data-vs-tip="${esc(off || 'Make the GIF first')}"` : ''}><span>Save to Library</span></button></div>
    <button class="vs-btn vs-btn--ghost gf-use" id="gf-use" type="button"${!item || off ? ` disabled data-vs-tip="${esc(off || 'Make the GIF first')}"` : ''}><span>Use in this video (as MP4)</span></button>
    ${item ? `<p class="gf-made">${ic('ok', 13)} ${esc(item.name)}.gif · ${mbs(item.bytes)} · ${item.frames} frames</p>` : ''}
    <p class="gf-note">YouTube does not accept GIF files for upload. Use a GIF for sharing, previews and the Library. Inside the video the app uses an MP4 copy.</p>`;
  const o2 = $('#gf-act'); if (o2.dataset.h === html) return; o2.dataset.h = html; o2.innerHTML = html; VS.init(o2);
  $('#gf-make').onclick = make; const cn = $('#gf-cancel'); if (cn) cn.onclick = async () => { await call({op: 'cancel'}); }; const rt = $('#gf-retry2'); if (rt) rt.onclick = make;
  $('#gf-dl').onclick = () => downloadItem(item, 'gif'); $('#gf-lib').onclick = () => toLibrary(item); $('#gf-use').onclick = () => useInVideo(item);
}
const curItem = () => { const h = S().history; return h.find(x => x.id === G.cur) || h[h.length - 1] || null; };
async function make() {
  if (!online() || (G.job && G.job.state === 'running')) return; const b = $('#gf-make'); await flush(); if (!G) return; if (b) b.setAttribute('aria-busy', 'true');
  const r = await call({op: 'make', estimate: estInfo() && estInfo().bytes}); if (!G) return;
  if (r.ok === false) { toast('error', 'GIF not made', r.error, {key: 'gf-fail'}); paintOpts(); return; } G.job = r.job; poll(true); paintOpts(); paintEst();
}
async function downloadItem(it, kind) { if (!it) return; const r = await call({op: 'file', id: it.id, kind}); if (r.ok === false) { toast('error', 'No file', r.error); return; } const a = document.createElement('a'); a.href = fileURL(r.path); a.download = r.name; document.body.appendChild(a); a.click(); a.remove(); toast('ok', 'Download started', r.name, {key: 'gf-dlt'}); }
const LICS = ['Own', 'CC0', 'Public domain', 'CC BY', 'AI-made', 'Other'];
async function toLibrary(it) {
  if (!it || !online()) return; const c = await call({op: 'library_check', id: it.id}); if (c.ok === false) { toast('error', 'Cannot check the Library', c.error); return; }
  const lic = c.licence; let fields = null, dup = !!c.duplicate;
  const form = lic.known ? `<p class="gf-licn">${ic('ok', 14)} Licence: <b>${esc(lic.note)}</b>${lic.fields.licence === 'CC BY' ? `<br><small>Credit: ${esc(lic.fields.title)} by ${esc(lic.fields.author)}</small>` : ''}</p>${c.duplicate ? `<p class="gf-dupn">${ic('warn', 14)} The Library already holds the same file (“${esc(c.duplicate.name)}”). You can still add it.</p>` : ''}`
    : `<p class="gf-licn">${ic('warn', 14)} ${esc(lic.note)}</p><label class="cd-f"><span class="cd-lab">Licence</span>${sel('gf-lic', 'Licence', LICS.map(x => [x, x]), 'Own').replace('class="vs-select gf-sel"', 'class="vs-select gf-sel" data-f="licence"')}</label><label class="cd-f"><span class="cd-lab">Source (where it comes from)</span><input class="cd-in" data-f="source" type="text" maxlength="200" aria-label="Source"></label><div class="cd-row2"><label class="cd-f"><span class="cd-lab">Author</span><input class="cd-in" data-f="author" type="text" maxlength="120" aria-label="Author"></label><label class="cd-f"><span class="cd-lab">Title</span><input class="cd-in" data-f="title" type="text" maxlength="160" aria-label="Title"></label></div><label class="cd-f"><span class="cd-lab">Source link (CC BY)</span><input class="cd-in" data-f="source_url" type="text" maxlength="400" aria-label="Source link"></label><label class="cd-f"><span class="cd-lab">Licence note (Other)</span><input class="cd-in" data-f="licence_note" type="text" maxlength="300" aria-label="Licence note"></label>${c.duplicate ? `<p class="gf-dupn">${ic('warn', 14)} The Library already holds the same file.</p>` : ''}`;
  const r = await openDlg({title: 'Save the GIF to the Library', body: 'It is added with the licence its source carries.', extra: form, buttons: [['go', 'Save to Library', 'primary'], ['cancel', 'Cancel', 'ghost']], first: 'go'}); if (!r || r.k !== 'go') return;
  const f = lic.known ? undefined : r.v; const x = await call({op: 'library_save', id: it.id, fields: f, duplicate_ok: true});
  if (x.ok === false) { toast('error', 'Not saved to the Library', x.error); return; } toast('ok', 'Saved to the Library', `${x.saved.name} · ${x.saved.licence}`, {key: 'gf-lib'});
}
async function useInVideo(it, mode) {
  if (!it || !online()) return; let beat = G.useBeat || (I() && I().beat) || ((Studio.scenesStep && Studio.scenesStep._cur && Studio.scenesStep._cur()) || 0);
  if (!mode) { const rows = S().sources.beats; const r = await openDlg({title: 'Use the MP4 on which beat?', body: 'The MP4 copy is added as a looping clip. If the beat already has media you are asked before it is replaced.', extra: `<label class="cd-f"><span class="cd-lab">Beat</span>${sel('gf-ub', 'Beat', rows.map(x => [x.beat, `Beat ${x.beat} · ${x.text.slice(0, 50)}`]), beat || (rows[0] && rows[0].beat)).replace('class="vs-select gf-sel"', 'class="vs-select gf-sel" data-f="beat"')}</label>`, buttons: [['go', 'Use it', 'primary'], ['cancel', 'Cancel', 'ghost']], first: 'go'}); if (!r || r.k !== 'go') return; beat = +r.v.beat || beat; }
  G.useBeat = beat; const x = await call({op: 'use', id: it.id, beat, mode});
  if (x.need_choice) { const r = await openDlg({title: `Beat ${beat} already has media`, body: 'The MP4 would replace it. The old file is kept until the Undo message goes away.', buttons: [['replace', 'Replace it', 'primary'], ['cancel', 'Cancel', 'ghost']], first: 'cancel'}); if (r && r.k === 'replace') return useInVideo(it, 'replace'); return; }
  if (x.ok === false) { toast('error', 'Not used', x.error); return; } toast('ok', `Beat ${x.beat ? x.beat.beat : beat} now has the clip`, 'It loops to fill the beat.', {key: 'gf-use'}); document.dispatchEvent(new CustomEvent('studio:gif-used', {detail: {beat, reply: x}}));
}

// ------------------------------------------------------------------ tabs: JSON, Docs, Ask AI, History
function paintTabs() {
  const tab = G.tab || 'opts'; $$('.cd-tab').forEach(b => { const on = b.dataset.tab === tab; b.setAttribute('aria-selected', on); b.tabIndex = on ? 0 : -1; }); $$('.cd-pane').forEach(p => { p.hidden = p.id !== 'gf-p-' + tab; });
  if (tab === 'opts') paintOpts(); if (tab === 'json') paintJson(); if (tab === 'docs') paintDocs(); if (tab === 'ai') paintAI(); if (tab === 'hist') paintHist();
}
function docOf() { return {source: C().source, trim: C().trim, settings: C().settings, target_mb: C().target_mb}; }
function paintJson() {
  const p = $('#gf-p-json'); if (!p) return; if (!p.dataset.built) { p.dataset.built = 1; p.innerHTML = `<p class="cd-mut">Everything about this GIF as JSON. Edit it, or paste one from an AI chat: it is checked as you type, and Apply stays off until it is valid. An upload cannot be written here.</p><textarea class="cd-in cd-json" id="gf-json" spellcheck="false" aria-label="GIF JSON" data-vs-offline-ok></textarea><div id="gf-jerr" class="cd-jerr" role="status"></div><div class="cd-jb"><button class="vs-btn vs-btn--primary vs-btn--sm" id="gf-japply" type="button" disabled data-vs-tip="Nothing to apply yet">Apply</button><button class="vs-btn vs-btn--ghost vs-btn--sm" id="gf-jcopy" type="button">${ic('copy', 14)}<span>Copy JSON</span></button><button class="vs-btn vs-btn--ghost vs-btn--sm" id="gf-jreset" type="button">Reset settings</button></div>`;
    const t = $('#gf-json'); let jt = 0; t.addEventListener('input', () => { clearTimeout(jt); jt = setTimeout(checkJson, 400); }); t.addEventListener('paste', () => setTimeout(() => { clearTimeout(jt); checkJson(); }, 0));
    $('#gf-japply').onclick = async () => { const r = await call({op: 'json_apply', text: $('#gf-json').value}); if (r.ok === false) { toast('error', 'Not applied', r.error); return; } adopt(r); G.est = null; G.pv = null; paintAll(); kickAux(0); toast('ok', 'Applied', '', {key: 'gf-ja'}); $('#gf-jerr').innerHTML = ''; };
    $('#gf-jcopy').onclick = () => clip(JSON.stringify(docOf(), null, 2), 'the GIF JSON', 'gf-copy'); $('#gf-jreset').onclick = async () => { const r = await call({op: 'reset'}); if (r.ok === false) { toast('error', 'Not reset', r.error); return; } adopt(r); G.est = null; paintAll(); kickAux(0); toast('info', 'Settings reset', 'Width 480, 12 fps, 256 colours.', {key: 'gf-ja'}); }; }
  const t = $('#gf-json'); if (t && document.activeElement !== t) { t.value = JSON.stringify(docOf(), null, 2); $('#gf-jerr').innerHTML = ''; const b = $('#gf-japply'); b.disabled = true; b.setAttribute('data-vs-tip', 'Nothing to apply yet'); }
}
async function checkJson() {
  const t = $('#gf-json'), er = $('#gf-jerr'), b = $('#gf-japply'); if (!t) return; const r = await call({op: 'json_check', text: t.value}); if (!G || !$('#gf-json')) return;
  if (r.ok === false) { er.innerHTML = `<p class="cd-err">${esc(r.error)}</p>`; return; }
  const ch = t.value.trim() !== JSON.stringify(docOf(), null, 2).trim();
  er.innerHTML = r.valid ? `<p class="cd-okl">${ic('ok', 14)} Valid${ch ? '' : '. Nothing changed.'}</p>` : `<p class="cd-err">${ic('warn', 14)} ${r.errors.length} problem${r.errors.length === 1 ? '' : 's'}. Nothing is applied.</p><ul class="cd-errl">${r.errors.map(e => `<li><code>${esc(e.path || 'json')}</code> ${esc(e.msg)}</li>`).join('')}</ul>`;
  b.disabled = !(r.valid && ch); b.setAttribute('data-vs-tip', r.valid ? (ch ? 'Apply this JSON' : 'Nothing to apply yet') : 'Fix the problems first');
}
function paintDocs() {
  const p = $('#gf-p-docs'); if (!p || p.dataset.done) return; p.dataset.done = 1;
  p.innerHTML = `<h3 class="cd-h3">Keys</h3><table class="cd-keys">${[['Space', 'play or pause the preview'], ['[ and ]', 'set the trim start and end at the playhead'], ['Ctrl Enter', 'make the GIF'], ['Alt .', 'the advanced settings form'], ['Esc', 'go back'], ['Arrows on the trim bar', 'move the start (Alt: change the length, Shift: whole seconds)']].map(([k, d]) => `<tr><td><kbd>${esc(k)}</kbd></td><td>${esc(d)}</td></tr>`).join('')}</table>
  <h3 class="cd-h3">Good to know</h3><ul class="cd-dl"><li>The size follows width times frame rate. The fastest way to a smaller file is a lower width or frame rate.</li><li>YouTube does not accept GIF files. The MP4 copy next to every GIF is what you use inside the video.</li><li>The same settings on the same clip are never encoded twice.</li><li>A GIF over ${S().limits.cap_mb} MB is not saved.</li></ul><button class="vs-btn vs-btn--secondary vs-btn--sm" type="button" id="gf-doc">Read the GIF docs</button>`;
  $('#gf-doc').onclick = () => { if (VS.onDoc) VS.onDoc('gif-studio'); else toast('info', 'The docs are not available here', '', {key: 'gf-doc'}); };
}
function paintAI() {
  const p = $('#gf-p-ai'); if (!p || p.dataset.done) return; p.dataset.done = 1;
  p.innerHTML = `<p>Ask a chat AI to pick the settings. Copy the instructions, paste them into the chat, then paste its JSON answer below.</p><button class="vs-btn vs-btn--primary vs-btn--sm" type="button" id="gf-aicopy">${ic('copy', 14)}<span>Copy the AI instructions</span></button><label class="cd-f gf-aip"><span class="cd-lab">Paste the AI's answer</span><textarea class="cd-in cd-ta" id="gf-aipaste" rows="6" spellcheck="false" aria-label="AI answer" data-vs-offline-ok></textarea></label><div id="gf-aierr" class="cd-jerr" role="status"></div><button class="vs-btn vs-btn--secondary vs-btn--sm" type="button" id="gf-aiuse">Use this answer</button>`;
  $('#gf-aicopy').onclick = async e => { const b = e.currentTarget; b.setAttribute('aria-busy', 'true'); const r = await call({op: 'ai'}); b.removeAttribute('aria-busy'); if (r.ok === false) { toast('error', 'Not copied', r.error); return; } clip(r.text, 'the AI instructions', 'gf-copy'); };
  $('#gf-aiuse').onclick = async () => { const t = $('#gf-aipaste').value; if (!t.trim()) { $('#gf-aierr').innerHTML = `<p class="cd-mut">Paste the AI's answer first.</p>`; return; } const text = window.EditorKit.stripFence(t); const r = await call({op: 'json_apply', text}); if (r.ok === false) { $('#gf-aierr').innerHTML = `<p class="cd-err">${ic('warn', 14)} ${esc(r.error)}</p>`; return; } adopt(r); G.est = null; G.pv = null; paintAll(); kickAux(0); $('#gf-aipaste').value = ''; $('#gf-aierr').innerHTML = `<p class="cd-okl">${ic('ok', 14)} Applied.</p>`; };
}
async function reloadHistory() { const r = await call({op: 'state', full: true}); if (!G || r.ok === false) return; G.S = Object.assign(G.S, {history: r.history}); paintHist(); paintOpts(); }
async function batchAll() {
  const n = S().sources.beats.filter(x => x.anim).length, s = C().settings; const r = await openDlg({title: `Make a GIF of every card and diagram?`, body: `${n} GIF${n === 1 ? '' : 's'}, one per card or diagram, at ${s.width} px, ${s.fps} fps, ${s.colors} colours. Each uses the length of its own animation. A GIF that comes out over the limit is skipped and listed.`, buttons: [['go', `Make ${n}`, 'primary'], ['cancel', 'Cancel', 'ghost']], first: 'go'}); if (!r || r.k !== 'go') return;
  await flush(); const x = await call({op: 'batch'}); if (!G) return; if (x.ok === false) { toast('error', 'Not started', x.error); return; } G.job = x.job; poll(true); paintOpts(); paintEst();
}
function paintHist() {
  const p = $('#gf-p-hist'); if (!p) return; const h = S().history.slice().reverse(); const nA = S().sources.beats.filter(x => x.anim).length, offB = why0() || ((G.job && G.job.state === 'running') ? 'A GIF is being made' : '');
  p.innerHTML = (nA ? `<button class="vs-btn vs-btn--secondary vs-btn--sm gf-batch" id="gf-batch" type="button"${offB ? ` disabled data-vs-tip="${esc(offB)}"` : ''}>${ic('gif', 14)}<span>One GIF for every card and diagram (${nA})</span></button>` : '') + (h.length ? `<p class="cd-mut">GIFs made in this video, newest first. They live in the exports folder.</p><ul class="gf-hl">${h.map(it => `<li class="gf-hi${it.id === (curItem() || {}).id ? ' is-cur' : ''}"><img alt="" data-gif="${esc(it.id)}"><div class="gf-hm"><b title="${esc(it.name)}.gif">${esc(it.name)}.gif</b><small>${mbs(it.bytes)} · ${it.frames} frames · ${it.w} px · ${esc(it.label)}</small><span class="gf-ha"><button class="vs-btn vs-btn--ghost vs-btn--sm" type="button" data-a="sel" data-id="${esc(it.id)}">Select</button><button class="vs-btn vs-btn--ghost vs-btn--sm" type="button" data-a="gif" data-id="${esc(it.id)}">GIF</button><button class="vs-btn vs-btn--ghost vs-btn--sm" type="button" data-a="mp4" data-id="${esc(it.id)}">MP4</button><button class="vs-ibtn" type="button" data-a="del" data-id="${esc(it.id)}" aria-label="Delete ${esc(it.name)}" data-vs-tip="Delete this GIF and its MP4">${ic('trash', 13)}</button></span></div></li>`).join('')}</ul>` : `<p class="cd-mut">Nothing made yet. Your GIFs appear here with Download, MP4 and Delete.</p>`);
  { const b = $('#gf-batch'); if (b) b.onclick = batchAll; }
  $$('#gf-p-hist img[data-gif]').forEach(async im => { const r = await call({op: 'file', id: im.dataset.gif, kind: 'gif'}); if (r.ok !== false && im.isConnected) im.src = fileURL(r.path); else im.remove(); });
  $$('#gf-p-hist [data-a]').forEach(b => b.onclick = async () => { const it = S().history.find(x => x.id === b.dataset.id); if (!it) return; const a = b.dataset.a;
    if (a === 'sel') { G.cur = it.id; paintHist(); paintOpts(); return; } if (a === 'gif' || a === 'mp4') { downloadItem(it, a); return; }
    const c = await openDlg({title: 'Delete this GIF?', body: `${esc(it.name)}.gif and its MP4 copy are removed from the exports folder. A copy already in the Library or on a beat stays.`, buttons: [['go', 'Delete', 'primary'], ['cancel', 'Keep', 'ghost']], first: 'cancel'}); if (!c || c.k !== 'go') return;
    const r = await call({op: 'delete', id: it.id}); if (r.ok === false) { toast('error', 'Not deleted', r.error); return; } adopt(r); if (G.cur === it.id) G.cur = null; paintHist(); paintOpts(); toast('info', 'Deleted', it.name, {key: 'gf-del'}); });
}

// ------------------------------------------------------------------ keys, close, open
onKey = e => {
  if (!G || dlg) return; if (Studio.inspector && Studio.inspector.open && !(e.altKey && e.key === '.')) return;
  if (document.querySelector('.vs-modal:not([hidden])')) return;                  // a kit modal (the docs reader) is on top: it owns the keys
  const t = e.target, typing = typingIn(t), mod = e.ctrlKey || e.metaKey, k = e.key;
  if (k === 'Escape') { if (rootEl.querySelector('.vs-select.is-open,.vs-pop:not([hidden])')) return; if (typing) { t.blur(); e.preventDefault(); e.stopPropagation(); return; } e.preventDefault(); e.stopPropagation(); close(); return; }
  if (e.altKey && k === '.' && !mod) { e.preventDefault(); e.stopPropagation(); if (Studio.openInspector) Studio.openInspector('gif', {}, {opener: document.activeElement}); return; }
  if (mod && k === 'Enter') { e.preventDefault(); e.stopPropagation(); const b = $('#gf-make'); if (b && !b.disabled) make(); return; }
  if (typing) { e.stopPropagation(); return; }
  if (t.id === 'gf-track' && k.startsWith('Arrow')) return;                       // the trim bar handles its own arrows
  if (!mod && !e.altKey) {
    if (k === ' ' && !(t.closest && t.closest('button,[role=tab],[role=radio],[role=option],summary,a,.vs-select'))) { e.preventDefault(); e.stopPropagation(); togglePlay(); return; }
    if (k === '[') { e.preventDefault(); e.stopPropagation(); setIn(); return; } if (k === ']') { e.preventDefault(); e.stopPropagation(); setOut(); return; }
    if (k === '?') { e.preventDefault(); e.stopPropagation(); G.tab = 'docs'; paintTabs(); const b = $('#gf-t-docs'); if (b) b.focus(); return; }
  }
  if (mod || k === 'Tab' || k === 'F5' || (k.length > 1 && !k.startsWith('Arrow'))) { if (mod && !'sdzy'.includes(k.toLowerCase())) e.stopPropagation(); return; }
  e.stopPropagation();
};
async function close() {
  if (!G) return; await flush(); if (!G) return; closeDlg('cancel'); poll(false); clearTimeout(kickT); clearTimeout(saveT); const el = rootEl, ret = G.ret, run = G.job && G.job.state === 'running';
  document.removeEventListener('keydown', onKey, true); document.body.classList.remove('gf-on'); G = null; rootEl = null; el.classList.remove('is-open');
  const gone = () => el.remove(); if (reduced()) gone(); else setTimeout(gone, 220); if (ret && ret.isConnected) ret.focus();
  if (run) toast('info', 'The GIF keeps being made', 'Open the GIF studio again to see it finish.', {key: 'gf-bg'});
}
async function open(o) {
  o = o || {}; if (G) { if (o.source) await pickSource(o.source); return; } const ret = document.activeElement;
  G = {from: o.from || 'Scenes', ret, S: null, cfg: null, tab: 'opts', est: null, pv: null, play: 0, wantBeat: o.beat || 0}; rootEl = document.createElement('div'); rootEl.className = 'cd gf'; rootEl.setAttribute('role', 'dialog'); rootEl.setAttribute('aria-modal', 'true'); rootEl.setAttribute('aria-label', 'GIF studio'); rootEl.setAttribute('aria-busy', 'true');
  rootEl.innerHTML = `<div class="cd-load" role="status"><span class="vs-working__eq" aria-hidden="true"><i></i><i></i><i></i><i></i><i></i></span><span>Opening the GIF studio…</span></div>`; document.body.appendChild(rootEl); document.body.classList.add('gf-on'); requestAnimationFrame(() => rootEl && rootEl.classList.add('is-open'));
  document.addEventListener('keydown', onKey, true);
  const r = await call({op: 'state', full: true}); if (!rootEl) return;
  if (r.ok === false) { rootEl.innerHTML = `<div class="cd-load" role="alert"><p>${esc(r.error || 'Could not open the GIF studio.')}</p><button class="vs-btn vs-btn--secondary" type="button" id="gf-x">Back to ${esc(G.from)}</button></div>`; $('#gf-x').onclick = () => close(); return; }
  adopt(r); if (r.job && r.job.state !== 'running' && r.job.state !== 'idle' && (r.job.age || 0) > 120) { call({op: 'clear_job'}); G.job = {state: 'idle'}; }          // a result or error older than two minutes is not shown again (the History tab has the files)
  rootEl.setAttribute('aria-busy', 'false'); rootEl.innerHTML = shell(); VS.init(rootEl); wire(); if (r.job && r.job.state === 'running') poll(true);
  if (o.source) await pickSource(o.source); else if (o.type) await chooseType(o.type); else if (!A()) { const t0 = S().sources.beats.some(x => x.clip) ? 'beat' : S().sources.beats.some(x => x.anim) ? 'anim' : null; if (t0) await chooseType(t0); }
  paintAll(); if (A() && !o.source) kickAux(0); chip('clean'); const f = $('#gf-src .gf-sc'); if (f) f.focus({preventScroll: true});
}
function wire() {
  $('#gf-back').onclick = close; $('#gf-adv').onclick = () => { if (Studio.openInspector) Studio.openInspector('gif', {}, {opener: document.activeElement}); else toast('info', 'The advanced form is not available here', '', {key: 'gf-adv'}); };
  $$('.cd-tab').forEach(b => b.addEventListener('click', () => { G.tab = b.dataset.tab; paintTabs(); })); rootEl.querySelector('.cd-tabs').addEventListener('keydown', e => { if (e.key === 'ArrowRight' || e.key === 'ArrowLeft') { const ks = ['opts', 'json', 'docs', 'ai', 'hist'], i = ks.indexOf(G.tab), j = (i + (e.key === 'ArrowRight' ? 1 : ks.length - 1)) % ks.length; G.tab = ks[j]; paintTabs(); $('#gf-t-' + ks[j]).focus(); e.preventDefault(); } });
  wireTrim(); on(window, 'online', () => paintAll());
}
on(window, 'beforeunload', e => { if (G && G.job && G.job.state === 'running') { e.preventDefault(); e.returnValue = ''; } });
if (Studio.conn) Studio.conn.on(() => { if (G && rootEl) { paintOpts(); paintPre(); paintStage(); paintPick(); } });
if (Studio.addCommands) Studio.addCommands('gif', () => [{g: 'Make', label: 'Make a GIF', hint: 'GIF studio', ok: !!(Studio.state && Studio.state() && Studio.state().open) && online(), why: !online() ? 'The server is not reachable' : 'Open a video first', run: () => open({from: 'where you were'})}]);
Studio.gifStudio = {open, close, isOpen: () => !!G, _state: () => G};
