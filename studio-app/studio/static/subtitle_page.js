// Subtitles step (IA v3.1, build session 13): the live studio. Drawn into the frame's page layer for step "subtitles": shell.js asks Studio.subtitlesStep.html() and calls .wire(layer).
// State lives on the server (subtitle_api.py: the video's style, saved styles, word edits). This file draws it, keeps the unsent draft, and paints captions with SubRender (subtitle_render.js,
// the libass-shaped canvas renderer); a real libass frame from the server replaces the canvas when the picture is still. Every server call goes through Studio.guard('subtitles', ...) (B2).
(window.__off = window.__off || {})['subtitles'] && window.__off['subtitles'].forEach(f => f());
const __mine = window.__off['subtitles'] = [];
const on = (t, ev, fn, o) => { t.addEventListener(ev, fn, o); __mine.push(() => t.removeEventListener(ev, fn, o)); };
const Studio = window.Studio = window.Studio || {}, VS = window.VS, EK = window.EditorKit, SR = window.SubRender;
const U = () => Studio.ui;
const esc = EK.esc;
const info = (t, d) => VS.infoBtn(t, d).replace('<button ', '<button data-vs-offline-ok ');
const online = () => !(Studio.conn && Studio.conn.state !== 'connected');
const NEEDS = 'Needs the server';
const plural = (n, a, b) => `${n} ${n === 1 ? a : (b || a + 's')}`;
const $ = (s, r) => (r || R.root).querySelector(s), $$ = (s, r) => [...(r || R.root).querySelectorAll(s)];
const HEX = /^#[0-9a-f]{6}$/i;
const clamp = EK.clamp;
const fmt = (t, ms) => { if (t == null || !isFinite(t)) return '–'; t = Math.max(0, t); const m = Math.floor(t / 60), s = t - m * 60; return ms ? `${m}:${s.toFixed(2).padStart(5, '0')}` : `${m}:${String(Math.floor(s)).padStart(2, '0')}`; };
const SW = [['White', '#FFFFFF'], ['Cream', '#F4EBD9'], ['Peach', '#E8B796'], ['Gold', '#F2C14E'], ['Green', '#8FBF8F'], ['Sky', '#8FB8E0'], ['Black', '#000000']];
const PRESET_NOTE = 'Underline and Pop are not built: libass cannot underline or scale one word without moving the words after it, so the preview could not match the final video.';

let S = null, R = null, draft = null, hist = null, applyT = null, applyBusy = false, t = 0, beatId = 0, selW = -1, aspect = '16:9', zoom = 'fit', au = null, playing = false, aud = null, bg = null, bgPath = null, bgPic = null;
let cmp = null, tab = 'style', role = 'text_color', cueData = null, cueT = null, trueT = null, trueOn = false, raf = 0, wedit = null, jsonDirty = false, jsonT = null, jsonRes = null, polling = false, drag = null, docsF = null, fontsReady = null;
let contrastRes = null, overlapRes = null, contrastT = null, xf = null, guides = true, lastGeom = null, trueKey = '', busyOp = '', modal = null, fixRes = null, frTotal = 0;
const alive = () => !!(R && R.root.isConnected);

async function call(a) {
  try {
    const r = await Promise.race([(window.Studio && Studio.guard ? Studio.guard('subtitles', x => server.act(x), a) : server.act(a)), new Promise((_, rej) => setTimeout(() => rej(new Error('timeout')), 30000))]);
    if (!r || typeof r !== 'object') throw new Error('not delivered');
    Studio.ok && Studio.ok('subtitles'); return r;
  } catch (e) { Studio.fail && Studio.fail('subtitles'); return {ok: false, error: 'The server did not answer. Nothing was changed.', offline: true}; }
}
const save = async a => {
  Studio.save && Studio.save('saving'); const r = await call(a);
  if (r.ok === false && !r.need_confirm && !r.name_taken) Studio.save && Studio.save('error', () => save(a), (r.error || '').replace(/^Not saved:\s*/i, '').slice(0, 80)); else Studio.save && Studio.save('saved');
  return r;
};

// ------------------------------------------------------------------ style helpers
const cur = () => draft || (S && S.style) || null;
const skey = o => JSON.stringify(o, Object.keys(o).sort().concat(Object.keys(o.box || {}).sort()));
const stable = o => JSON.stringify(sortKeys(o));
const sortKeys = v => Array.isArray(v) ? v.map(sortKeys) : v && typeof v === 'object' ? Object.keys(v).sort().reduce((a, k) => (a[k] = sortKeys(v[k]), a), {}) : v;
const clone = o => JSON.parse(JSON.stringify(o));
const chosenRow = () => S && S.choice && S.choice.id ? S.saved.find(r => r.id === S.choice.id) : null;
const edited = () => { const c = cur(); if (!c || !S) return false; const r = chosenRow(); return r ? stable(c) !== stable(r.data) : !!S.applied; };
const pac = st => [st.max_chars, st.max_lines, st.max_cps, st.min_dur, st.max_dur, st.break_gap].join('|');
const styleName = () => { const r = chosenRow(); return r ? r.name : (S && S.choice && S.choice.name) || 'Made for this video'; };

function setStyle(patch, o) {                                          // o.commit: push to the server after a short pause; o.hist: record for undo
  o = o || {}; const base = clone(cur()), box = patch.box ? Object.assign({}, base.box, patch.box) : base.box;
  const next = Object.assign(base, patch, {box});
  if (stable(next) === stable(cur())) return;
  draft = next; if (o.hist !== false && hist) hist.push(stable(next));
  jsonDirty = false; queueDraw(); drawChip(); drawJson(true); drawStyleVals(); drawFlagsLater(); schedApply(); schedTrue(true); schedContrast();
  if (pac(next) !== (cueData ? cueData.key : pac(S.style))) reqCues();
}
function schedApply() { clearTimeout(applyT); applyT = setTimeout(flushApply, 650); }
async function flushApply() {
  clearTimeout(applyT); applyT = null; if (!draft || applyBusy || !S) return;
  applyBusy = true; const sent = clone(draft); const r = await save({op: 'apply', style: sent}); applyBusy = false; if (!alive()) return;
  if (r.ok === false) { if (draft && stable(draft) === stable(sent) && !r.offline) toastErr(r.error); drawChip(); return; }
  S.style = r.style; S.choice = r.choice; S.applied = true; S.saved = r.saved || S.saved; S.sig = r.sig; S.done = true;
  if (r.cues) { cueData = {key: pac(r.style), cues: r.cues, flags: r.flags, stats: r.stats}; }
  if (draft && stable(draft) === stable(sent)) draft = null; else if (draft) schedApply();
  drawChip(); drawRail(); drawFlags(); drawWords(); drawFoot(); try { Studio.refresh && Studio.refresh(true); } catch (e) { /* the frame's poll catches up */ }
}
const toastErr = m => Studio.toast && Studio.toast({kind: 'error', title: 'Not applied', text: m || ''});
const toastOk = (title, text) => Studio.toast && Studio.toast({kind: 'ok', title, text: text || ''});

// ------------------------------------------------------------------ cues
const cues = () => (cueData && cueData.cues) || (S && S.cues) || [];
function cueIdxAt(tm) {                                                  // the cue on screen at time tm (style shift included), or the last one that started
  const L = cues(), sh = cur().shift; let lo = 0, hi = L.length - 1, best = -1;
  while (lo <= hi) { const m = (lo + hi) >> 1; if (L[m][0] + sh <= tm) { best = m; lo = m + 1; } else hi = m - 1; }
  return best;
}
const liveCue = tm => { const i = cueIdxAt(tm), L = cues(); return i >= 0 && tm < L[i][1] + cur().shift ? i : -1; };
async function reqCues() {
  clearTimeout(cueT); const st = clone(cur());
  cueT = setTimeout(async () => {
    const r = await call({op: 'cues', style: st}); if (!alive() || r.ok === false) return;
    if (pac(cur()) === pac(st)) { cueData = {key: pac(st), cues: r.cues, flags: r.flags, stats: r.stats}; drawWords(); drawFlags(); drawStrip(); queueDraw(); }
  }, 200);
}

// ------------------------------------------------------------------ html
const sel = (id, label, opts, val) => `<div class="vs-select" data-vs="select" id="${id}" data-placeholder="Choose"><span class="vs-select__label">${esc(label)}</span><button class="vs-select__btn" type="button"><span class="vs-select__val"></span><span class="vs-select__chev" data-vs-icon="chevron"></span></button><div class="vs-list">${opts.map(o => `<div role="option" data-value="${esc(o.v)}"${String(o.v) === String(val) ? ' data-selected' : ''} data-label="${esc(o.label)}">${esc(o.label)}${o.sub ? `<small>${esc(o.sub)}</small>` : ''}</div>`).join('')}</div></div>`;
const seg = (id, label, opts, val) => `<div class="vs-seg sb-seg" data-vs="seg" role="radiogroup" aria-label="${esc(label)}" id="${id}"><i class="vs-seg__thumb"></i>${opts.map(([v, l, tip]) => `<button class="vs-seg__opt" type="button" role="radio" data-value="${esc(v)}" aria-checked="${String(v) === String(val)}"${tip ? ` data-vs-tip="${esc(tip)}"` : ''}>${esc(l)}</button>`).join('')}</div>`;
function ensureIcons() { const I = U() && U().ICON; if (!I) return; const add = {copy: '<rect x="8.5" y="8.5" width="10" height="11" rx="2"/><path d="M15.5 8.5V6.5a2 2 0 0 0-2-2h-7a2 2 0 0 0-2 2v8a2 2 0 0 0 2 2h2"/>', spark: '<path d="M12 4.5l1.8 5.2 5.2 1.8-5.2 1.8L12 18.5l-1.8-5.2L5 11.5l5.2-1.8z"/>', play: '<path d="M8 5.5v13l10.5-6.5z"/>', pause: '<path d="M8.5 5.5v13M15.5 5.5v13"/>'}; Object.keys(add).forEach(k => { if (!I[k]) I[k] = add[k]; }); }
function html() {
  ensureIcons();
  return `<div class="sb" id="sb" data-loading="1">
  <aside class="sb-rail" aria-label="Saved styles">
    <div class="sb-railhead"><span class="vs-cap">Saved styles${info('A saved style is a complete caption look. The one this video uses has a check and the word Chosen; the number says how many videos use it. Keys 1 to 9 choose the style in that row. Manage opens Styles, where styles are renamed and copied.', 'subtitle-saved')}</span><button class="vs-btn vs-btn--ghost vs-btn--sm" id="sb-manage" type="button" disabled data-vs-tip="Styles opens in a later step of this build">Manage</button></div>
    <div class="sb-railscroll col" id="sb-railscroll">
      <div class="sb-list" id="sb-list" role="listbox" aria-label="Saved styles" tabindex="-1"></div>
      <div class="sb-railacts"><button class="vs-btn vs-btn--secondary vs-btn--sm" id="sb-new" type="button" data-need-server>${U().xi('plus', 14)}<span>New from scratch</span></button>
        <button class="vs-btn vs-btn--ghost vs-btn--sm" id="sb-pastej" type="button" data-vs-offline-ok>${U().xi('braces', 14)}<span>Paste a style as JSON</span></button></div>
      <p class="sb-note" id="sb-railnote"></p>
    </div>
  </aside>
  <main class="sb-main col" id="sb-main" aria-label="Subtitles">
    <div class="sb-skel" id="sb-skel" aria-hidden="true"><div class="vs-skel" style="width:30%;height:14px"></div><div class="vs-skel" style="width:60%;height:34px"></div><div class="vs-skel" style="width:100%;height:240px"></div></div>
    <div class="sb-body" id="sb-body" hidden>
      <div class="sb-eyeb"><div class="sb-hd"><span class="vs-cap">Step 5 of 8 · Live studio</span><h1 class="sb-h1" id="sb-h1" tabindex="-1">Subtitles</h1></div>
        <span class="sb-tools"><button class="vs-btn vs-btn--ghost vs-btn--sm" id="sb-cmp" type="button" data-need-server aria-pressed="false">${U().xi('grid', 14)}<span>Compare</span><kbd>B</kbd></button>
          <span class="sb-cmpset" id="sb-cmpset" hidden></span><span class="sb-beatw" id="sb-beatw"></span></span></div>
      <div class="sb-banners" id="sb-banners"></div>
      <div class="sb-stagew" id="sb-stagew"><div class="sb-stage" id="sb-stage" data-aspect="16:9">
        <canvas class="sb-cv" id="sb-cv" aria-label="Preview of the caption on this beat's picture" role="img"></canvas><img class="sb-true" id="sb-true" alt="" hidden>
        <div class="sb-ov" id="sb-ov"><div class="sb-safe" id="sb-safe" aria-hidden="true"></div><div class="sb-block" id="sb-block" tabindex="0" role="group" aria-label="Caption block. Arrow keys move it, Shift makes the step bigger" data-vs-tip="Drag to move. Handles: sides = line width, corner = size"><i class="sb-h sb-h--l" data-h="l"></i><i class="sb-h sb-h--r" data-h="r"></i><i class="sb-h sb-h--c" data-h="c"></i></div></div>
        <span class="sb-badge" id="sb-badge" role="status" aria-live="polite"></span><span class="sb-nocap" id="sb-nocap" hidden>No caption at this moment</span>
        <div class="sb-cmpline" id="sb-cmpline" hidden></div>
      </div></div>
      <div class="sb-trans" id="sb-trans">
        <button class="vs-ibtn vs-ibtn--solid sb-play" id="sb-play" type="button" aria-label="Play" data-vs-offline-ok>${U().xi('play', 18)}</button>
        <span class="sb-time" id="sb-time">0:00 / 0:00</span>
        <div class="sb-wave" id="sb-wave" role="slider" tabindex="0" aria-label="Position in the video" aria-valuemin="0" aria-valuemax="100" aria-valuenow="0" data-vs-offline-ok><div class="sb-wave__in" id="sb-wavein"></div><div class="sb-wave__on" id="sb-waveon"></div><i class="sb-wave__head" id="sb-head"></i></div>
        ${seg('sb-asp', 'Preview shape', [['16:9', '16:9'], ['9:16', '9:16']], '16:9')}
        <span class="sb-zoomw">${sel('sb-zoom', 'Preview size', [{v: 'fit', label: 'Fit'}, {v: '1', label: '100%'}, {v: '.5', label: '50%'}, {v: '.25', label: '25%'}, {v: 'phone', label: 'Phone size'}], 'fit')}</span>
      </div>
      <div class="sb-wh"><span class="vs-cap">Words in this line${info('Each word is a chip with its own time. Click a word to fix its text or its start and end; Alt Left / Alt Right move it 10 ms. Amber means it differs from the audio alignment: it shows by how much, and you can accept the audio timing again.', 'subtitle-words')}</span>
        <span class="sb-keys"><kbd>←</kbd><kbd>→</kbd> word <kbd>Alt ←</kbd><kbd>Alt →</kbd> nudge 10 ms <kbd>Enter</kbd> edit</span><span class="sb-amber" id="sb-amber"></span></div>
      <div class="sb-words" id="sb-words" role="listbox" aria-label="Words of this line" aria-orientation="horizontal"></div>
      <div class="sb-strip" id="sb-strip" role="img" aria-label="Captions along the video"></div>
      <p class="sb-status" id="sb-status" role="status" aria-live="polite"></p>
      <p class="sb-status sb-status--w" id="sb-status2" hidden></p>
    </div>
  </main>
  <aside class="sb-side col" id="sb-side" aria-label="Style">
    <div class="sb-tabs"><div class="sb-tablist" role="tablist" aria-label="Style settings" id="sb-tablist">${[['style', 'Style'], ['pacing', 'Pacing'], ['json', 'JSON'], ['docs', 'Docs'], ['ai', 'Ask AI']].map(([k, l]) => `<button class="sb-tab" role="tab" type="button" id="sb-tab-${k}" data-tab="${k}" aria-selected="${k === 'style'}" aria-controls="sb-panel" tabindex="${k === 'style' ? 0 : -1}" data-vs-offline-ok>${l}</button>`).join('')}</div></div>
    <div class="sb-chiprow"><span class="sb-chip" id="sb-chip" role="status"></span><button class="vs-btn vs-btn--ghost vs-btn--sm" id="sb-adv" type="button" data-need-server>${U().xi('sliders', 14)}<span>Open full inspector</span></button></div>
    <div class="sb-panel" id="sb-panel" role="tabpanel" aria-labelledby="sb-tab-style" tabindex="0"></div>
    <div class="sb-savebar"><div class="sb-saverow"><button class="vs-btn vs-btn--primary" id="sb-savenew" type="button" data-need-server>Save as new style</button><button class="vs-btn vs-btn--secondary" id="sb-update" type="button" data-need-server>Update</button></div>
      <p class="sb-note" id="sb-savenote"></p></div>
  </aside>
  <div class="sb-closed" id="sb-closed" hidden><div class="vs-cap">Subtitles</div><h1>Create the video first</h1><p>The Subtitles step styles the captions of a video. Create the video on the Script step, then come back.</p><button class="vs-btn vs-btn--secondary" type="button" id="sb-closed-go" data-vs-offline-ok>Go to Script</button></div>
</div>`;
}

// ------------------------------------------------------------------ left rail
function drawRail() {
  const box = $('#sb-list'); if (!S || !box) return; const rows = S.saved;
  const keep = document.activeElement && box.contains(document.activeElement) ? document.activeElement.closest('.sb-row') && document.activeElement.closest('.sb-row').dataset.id : null;
  box.innerHTML = rows.length ? rows.map((r, i) => `<div class="sb-row${r.chosen ? ' is-chosen' : ''}" role="option" tabindex="${i === 0 ? 0 : -1}" aria-selected="${r.chosen}" data-id="${esc(r.id)}" data-i="${i}">
    <span class="sb-row__t"><b>${esc(r.name)}</b><small>${esc(r.font)} ${r.size}${r.mode === 'none' ? '' : ' · ' + (r.mode === 'karaoke' ? 'karaoke' : 'word highlight')} · ${esc(r.position)}${r.used ? ' · used in ' + plural(r.used, 'video') : ''}${r.chosen && r.edited ? ' · edited' : ''}</small></span>
    ${r.chosen ? `<span class="sb-chosen">${U().xi('done', 14)}<span>Chosen</span></span>` : (i < 9 ? `<kbd class="sb-k">${i + 1}</kbd>` : '')}</div>`).join('') : `<p class="sb-empty">No saved style yet. Edit the style and press Save as new style: it will appear here.</p>`;
  if (keep) { const e = box.querySelector(`.sb-row[data-id="${CSS.escape(keep)}"]`); if (e) e.tabIndex = 0; }
  $('#sb-railnote').textContent = S.pending ? `${plural(S.pending, 'style file')} still to copy to Drive` : '';
}

// ------------------------------------------------------------------ stage (picture + caption canvas)
function queueDraw() { if (raf) return; raf = requestAnimationFrame(() => { raf = 0; paintStage(); }); }
function stageSize() {
  const w = $('#sb-stagew'), v = aspect === '9:16', mh = $('#sb-main').clientHeight; let cw = w.clientWidth - 2, maxH = Math.max(200, mh - 370);
  if (zoom === 'fit') { let W = cw, H = v ? W * 16 / 9 : W * 9 / 16; if (H > maxH) { H = maxH; W = v ? H * 9 / 16 : H * 16 / 9; } return [Math.round(W), Math.round(H)]; }
  const W0 = v ? 1080 : 1920, H0 = v ? 1920 : 1080, f = zoom === 'phone' ? (v ? 360 / 1080 : 360 / 1920) : +zoom; return [Math.round(W0 * f), Math.round(H0 * f)];
}
function paintStage() {
  if (!alive() || !S || !S.open) return; const cv = $('#sb-cv'), stage = $('#sb-stage'); if (!cv) return;
  const [cw, ch] = stageSize(), dpr = window.devicePixelRatio || 1, v = aspect === '9:16', W = v ? 1080 : 1920, H = v ? 1920 : 1080;
  stage.style.width = cw + 'px'; stage.style.height = ch + 'px'; stage.dataset.aspect = aspect;
  if (cv.width !== Math.round(cw * dpr) || cv.height !== Math.round(ch * dpr)) { cv.width = Math.round(cw * dpr); cv.height = Math.round(ch * dpr); }
  const ctx = cv.getContext('2d'), k = cw * dpr / W; ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.clearRect(0, 0, cv.width, cv.height); ctx.setTransform(k, 0, 0, k, 0, 0);
  drawBg(ctx, W, H); const words = S.words, st = cur(); let geom = null;
  const ci = liveCue(t), cue = ci >= 0 ? cues()[ci] : null; $('#sb-nocap').hidden = !!cue || !cues().length;
  const fonts = S.fonts;
  const paintWith = (style, alpha, clipX, clipSide) => {
    if (!cue) return null; ctx.save();
    if (clipX != null) { ctx.beginPath(); if (clipSide === 'l') ctx.rect(0, 0, clipX, H); else ctx.rect(clipX, 0, W - clipX, H); ctx.clip(); }
    const g = SR.paint(ctx, W, H, {st: style, cue, words, t, fonts, alpha, k}); ctx.restore(); return g;
  };
  if (cmp) { const B = cmp.data; paintWith(st, 1, W / 2, 'l'); paintWith(B, 1, W / 2, 'r'); geom = null; }
  else if (xf && !VS.reduced()) { const p = clamp((performance.now() - xf.t0) / 200, 0, 1); paintWith(xf.from, 1 - p, null); geom = paintWith(st, p, null); if (p < 1) queueDraw(); else xf = null; }
  else geom = paintWith(st, 1, null);
  lastGeom = geom; placeBlock(geom, cw, ch, W, H, st, cue);
  if (cmp) { const l = $('#sb-cmpline'); l.hidden = false; l.innerHTML = `<span class="sb-cmplab" style="left:8px">A · ${esc(styleName())}</span><span class="sb-cmplab" style="right:8px">B · ${esc(cmp.name)}</span><i class="sb-cmpdiv"></i>`; } else $('#sb-cmpline').hidden = true;
  drawTimeUI();
}
function drawBg(ctx, W, H) {
  ctx.fillStyle = '#171614'; ctx.fillRect(0, 0, W, H);
  if (bg && bg.complete && bg.naturalWidth) { const s = Math.max(W / bg.naturalWidth, H / bg.naturalHeight), w = bg.naturalWidth * s, h = bg.naturalHeight * s; ctx.drawImage(bg, (W - w) / 2, (H - h) / 2, w, h); }
}
function placeBlock(g, cw, ch, W, H, st, cue) {
  const blk = $('#sb-block'), safe = $('#sb-safe'); safe.style.display = guides ? '' : 'none';
  if (!g || cmp) { blk.style.display = 'none'; return; }
  const k = cw / W; blk.style.display = ''; blk.style.left = (g.rect[0] * k) + 'px'; blk.style.top = (g.rect[1] * k) + 'px'; blk.style.width = ((g.rect[2] - g.rect[0]) * k) + 'px'; blk.style.height = ((g.rect[3] - g.rect[1]) * k) + 'px';
}

// the picture of a beat
async function loadBeatPic(id) {
  bgPic = null; bgPath = null; bg = null; queueDraw(); if (!id) return; const r = await call({op: 'beat_pic', beat: id}); if (!alive() || r.ok === false || beatId !== id) return;
  const p = r.pic && r.pic.path; bgPic = r.pic; if (!p) { queueDraw(); return; }
  const im = new Image(); im.onload = () => { if (beatId === id) { bg = im; bgPath = p; queueDraw(); schedTrue(false); } }; im.onerror = () => { }; im.src = EK.fileURL(p);
}
function gotoBeat(id, keepT) {
  const b = S.beats.find(x => x.id === id); if (!b) return; beatId = id;
  if (!keepT) { const L = cues(), sh = cur().shift; let pick = null; for (let i = 0; i < L.length; i++) { if (L[i][1] + sh > (b.start || 0) && L[i][0] + sh < (b.end == null ? 1e9 : b.end)) { pick = L[i]; break; } } t = pick ? pick[0] + sh + Math.min(0.5, (pick[1] - pick[0]) * 0.4) : (b.start || 0); }
  selW = -1; loadBeatPic(id); drawBeatSel(); drawAll(); schedContrast(); if (au && !playing) { try { au.currentTime = t; } catch (e) { /* not loaded */ } }
}

// ------------------------------------------------------------------ the real libass frame on a still picture
function schedTrue(reset) {
  clearTimeout(trueT); if (reset) hideTrue(); if (window.__sbNoTrue || !online() || playing || cmp || !S || !S.words.length) return;
  trueT = setTimeout(showTrue, 750);
}
function hideTrue() { const im = $('#sb-true'); if (!im) return; im.hidden = true; trueOn = false; $('#sb-badge').textContent = ''; }
async function showTrue() {
  if (!alive() || playing || cmp || draft && applyBusy) return; const ci = liveCue(t); const key = JSON.stringify([stable(cur()), beatId, Math.round(t * 20), aspect, bgPath]);
  const r = await call({op: 'frame', style: cur(), beat: beatId, t, aspect, w: 1280}); if (!alive() || r.ok === false) { if (r.ok === false && !r.offline) $('#sb-badge').textContent = ''; return; }
  if (JSON.stringify([stable(cur()), beatId, Math.round(t * 20), aspect, bgPath]) !== key || playing) return;
  const im = $('#sb-true'); im.onload = () => { if (!alive()) return; im.hidden = false; trueOn = true; $('#sb-badge').textContent = 'Final renderer (libass)'; }; im.src = EK.fileURL(r.path); trueKey = key;
}

// ------------------------------------------------------------------ transport, wave, time
async function loadAudio() {
  const r = await call({op: 'audio'}); if (!alive() || r.ok === false) return; aud = r;
  if (r.have) { au = au || new Audio(); au.preload = 'auto'; au.src = EK.fileURL(r.path) + '?v=' + r.v; au.onended = () => setPlaying(false); au.onpause = () => { if (!au.ended) setPlaying(false); }; au.onerror = () => { aud = Object.assign({}, aud, {have: false, why: 'The combined audio could not be loaded.'}); drawTransport(); }; if (t) try { au.currentTime = t; } catch (e) { /* later */ } }
  drawTransport();
}
const total = () => (aud && aud.have && aud.duration) || (S && S.words.length ? S.words[S.words.length - 1][2] : 0);
function drawTransport() {
  const pb = $('#sb-play'); if (!pb) return; const ok = !!(aud && aud.have) && online();
  pb.disabled = !ok; if (!ok) pb.setAttribute('data-vs-tip', !online() ? NEEDS : (aud && aud.why) || 'No audio yet'); else pb.removeAttribute('data-vs-tip');
  pb.innerHTML = U().xi(playing ? 'pause' : 'play', 18); pb.setAttribute('aria-label', playing ? 'Pause' : 'Play');
  const w = $('#sb-wavein'); if (aud && aud.have && aud.peaks) { const nb = Math.max(40, Math.min(aud.peaks.length, Math.floor(($('#sb-wave').clientWidth || 300) / 4))), key = nb + ':' + aud.v; if (w.dataset.k !== key) { w.dataset.k = key; const k = aud.peaks.length / nb; const fit = Array.from({length: nb}, (_, i) => Math.max(...aud.peaks.slice(Math.floor(i * k), Math.max(Math.floor(i * k) + 1, Math.floor((i + 1) * k))))); const h = fit.map(p => `<i style="--h:${Math.max(6, Math.round(p * 100))}%"></i>`).join(''); w.innerHTML = h; $('#sb-waveon').innerHTML = h; } $('#sb-wave').classList.remove('is-empty'); }
  else { w.innerHTML = ''; $('#sb-waveon').innerHTML = ''; w.dataset.k = ''; $('#sb-wave').classList.add('is-empty'); }
  drawTimeUI();
}
function drawTimeUI() {
  const T = total(), f = T ? clamp(t / T, 0, 1) : 0; const tm = $('#sb-time'); if (tm) tm.textContent = `${fmt(t)} / ${fmt(T)}`;
  const on_ = $('#sb-waveon'), hd = $('#sb-head'), wv = $('#sb-wave'); if (on_) { on_.style.clipPath = `inset(0 ${(100 - f * 100).toFixed(2)}% 0 0)`; hd.style.left = (f * 100).toFixed(2) + '%'; wv.setAttribute('aria-valuenow', Math.round(f * 100)); wv.setAttribute('aria-valuetext', fmt(t) + ' of ' + fmt(T)); }
}
function setPlaying(p) {
  if (p && !(aud && aud.have)) return; playing = p; hideTrue(); clearTimeout(trueT);
  if (au) { if (p) { au.currentTime = t; au.play().catch(() => setPlaying(false)); } else au.pause(); }
  drawTransport(); if (p) tick(); else { schedTrue(false); drawWords(); }
}
function tick() {
  if (!playing || !alive()) return; if (au) t = au.currentTime;
  const bi = S.beats.findIndex(b => b.start != null && t >= b.start && t < (b.end == null ? 1e9 : b.end));
  if (bi >= 0 && S.beats[bi].id !== beatId) { beatId = S.beats[bi].id; drawBeatSel(); loadBeatPic(beatId); }
  paintStage(); drawWordsLive(); requestAnimationFrame(tick);
}
function seek(tm, o) {
  o = o || {}; t = clamp(tm, 0, total() || 1e9); if (au && aud && aud.have) { try { au.currentTime = t; } catch (e) { /* not loaded yet */ } }
  const b = S.beats.find(x => x.start != null && t >= x.start && t < (x.end == null ? 1e9 : x.end)); if (b && b.id !== beatId) { beatId = b.id; drawBeatSel(); loadBeatPic(beatId); }
  hideTrue(); queueDraw(); drawWords(); drawStrip(); if (!playing) schedTrue(false);
}

// ------------------------------------------------------------------ words of the current line
const curCueIdx = () => { const i = cueIdxAt(t); return i; };
function wordsOfCue(i) { const L = cues(); if (i < 0 || !L[i]) return []; const c = L[i], out = []; for (let k = 0; k < c[4]; k++) out.push(c[3] + k); return out; }
const wkey = gi => { const w = S.words[gi]; return w ? w[3] + ':' + w[4] : ''; };
function drawWords() {
  const box = $('#sb-words'); if (!box || !S) return; const ci = curCueIdx(), ws = wordsOfCue(ci);
  if (!ws.length) { box.innerHTML = `<span class="sb-empty">${S.words.length ? 'No line here: press Play or click the waveform.' : 'There are no words yet: make the voice clips on the Voice step first.'}</span>`; drawStatus(); drawAmber(); return; }
  if (selW < ws[0] || selW > ws[ws.length - 1]) selW = ws.find(g => t >= S.words[g][1] + cur().shift - 0.001 && t < S.words[g][2] + cur().shift + 0.001) ?? ws[0];
  box.dataset.cue = ci; const had = document.activeElement && box.contains(document.activeElement) && document.activeElement.dataset.g != null ? +document.activeElement.dataset.g : null;
  box.innerHTML = ws.map(g => { const w = S.words[g], am = S.amber[wkey(g)], est = w[4] < 0; return `<button class="sb-wd${g === selW ? ' is-sel' : ''}${am ? ' is-amber' : ''}${est ? ' is-est' : ''}" type="button" role="option" aria-selected="${g === selW}" data-g="${g}" tabindex="${g === selW ? 0 : -1}">${esc(w[0])}${am ? `<i class="sb-wd__g" aria-hidden="true">${U().xi('warn', 12)}</i><span class="vs-sr"> (differs from the audio timing)</span>` : ''}</button>`; }).join('');
  if (had != null) { const nb = box.querySelector(`.sb-wd[data-g="${had}"]`); if (nb) nb.focus({preventScroll: true}); }
  drawStatus(); drawAmber(); drawStrip();
}
function drawWordsLive() {                                           // while playing: only the playing word's mark and the line change, no rebuild per frame
  const ci = curCueIdx(); const box = $('#sb-words'); if (!box) return; if (String(ci) !== box.dataset.cue) { drawWords(); return; }
  const sh = cur().shift; box.querySelectorAll('.sb-wd').forEach(b => { const w = S.words[+b.dataset.g]; b.classList.toggle('is-now', t >= w[1] + sh && t < w[2] + sh); });
}
function drawStatus() {
  const el = $('#sb-status'), e2 = $('#sb-status2'); if (!el) return; const g = selW, w = S.words[g], st = S.stats, fl = cueData ? cueData.flags : S.flags;
  const lineN = Math.max(1, Math.min(cur().max_lines, st.max_lines || 1));
  el.textContent = (w ? `“${w[0]}” ${fmt(w[1] + cur().shift, true)} – ${fmt(w[2] + cur().shift, true)}` : '') + (w ? '  ·  ' : '') + `Longest line ${st.longest} characters, fits ${plural(Math.max(1, st.max_lines), 'line')}` + (st.flagged ? `  ·  ${plural(st.flagged, 'line')} flagged` : '');
  const am = w && S.amber[wkey(g)]; e2.hidden = !am;
  if (am) e2.textContent = `“${w[0]}” ${am.text ? 'text was changed' : 'timing differs from audio'}${am.d != null && !am.text ? ` by ${Math.abs(am.d).toFixed(2)} s` : ''}${am.ref ? ` (audio alignment: “${am.ref[0]}” ${fmt(am.ref[1], true)})` : ''}`;
}
function drawAmber() {
  const el = $('#sb-amber'); if (!el) return; const n = Object.keys(S.amber).length;
  const ws = wordsOfCue(curCueIdx()).filter(g => S.amber[wkey(g)]);
  el.innerHTML = n ? `<button class="vs-btn vs-btn--ghost vs-btn--sm" id="sb-nextamber" type="button" data-vs-tip="Jump to the next word whose timing or text differs from the audio (N)">${U().xi('warn', 12)}<span>${plural(n, 'difference')} left</span><kbd>N</kbd></button>${ws.length ? `<button class="vs-btn vs-btn--ghost vs-btn--sm" id="sb-acceptline" type="button" data-need-server data-vs-tip="Put the amber words of this line back to the audio alignment">Accept this line</button>` : ''}` : '';
  const b = $('#sb-nextamber'); if (b) b.onclick = nextAmber; const al = $('#sb-acceptline'); if (al) { if (!online()) { al.disabled = true; al.setAttribute('data-vs-tip', NEEDS); } al.onclick = async () => { const r = await wordOp({op: 'word_accept_line', words: ws.map(g => [S.words[g][3], S.words[g][4]])}); if (r.ok === false) toastErr(r.error); }; }
}
function nextAmber() {
  const keys = Object.keys(S.amber); if (!keys.length) return; const idx = S.words.map((w, g) => S.amber[w[3] + ':' + w[4]] ? g : -1).filter(g => g >= 0); if (!idx.length) return;
  const after = idx.find(g => g > selW) ?? idx[0]; const w = S.words[after]; seek(w[1] + cur().shift + 0.02); selW = after; drawWords(); const b = $(`.sb-wd[data-g="${after}"]`); if (b) b.focus({preventScroll: true});
}
function drawStrip() {
  const el = $('#sb-strip'); if (!el || !S) return; const L = cues(), T = total() || 1; const fl = cueData ? cueData.flags : S.flags; const sh = cur().shift;
  if (!L.length) { el.innerHTML = ''; return; } const ci = cueIdxAt(t);
  el.innerHTML = L.map((c, i) => { const cps = (c[2].join(' ').length) / Math.max(.2, c[1] - c[0]); const hot = cps > cur().max_cps ? 3 : cps > cur().max_cps * 0.85 ? 2 : cps > cur().max_cps * 0.6 ? 1 : 0; return `<i class="sb-seg${i === ci ? ' is-cur' : ''}${fl[i] ? ' is-flag' : ''}" data-i="${i}" data-hot="${hot}" style="left:${((c[0] + sh) / T * 100).toFixed(3)}%;width:${Math.max(.15, (c[1] - c[0]) / T * 100).toFixed(3)}%"></i>`; }).join('');
  el.setAttribute('aria-label', `Captions along the video: ${plural(L.length, 'line')}; the fill shows reading speed, hatched lines are flagged`);
}
function drawBeatSel() {
  const w = $('#sb-beatw'); if (!w || !S) return; const bs = S.beats;
  if (!bs.length) { w.innerHTML = `<span class="sb-note">No beats yet</span>`; return; }
  const b = bs.find(x => x.id === beatId) || bs[0];
  const html_ = sel('sb-beat', 'Beat', bs.map(x => ({v: x.id, label: `Beat ${x.id} · ${fmt(x.start)}`, sub: x.text.slice(0, 60)})), b.id);
  if (w.dataset.k === String(bs.length) + ':' + b.id) return; w.dataset.k = String(bs.length) + ':' + b.id; w.innerHTML = html_; VS.init(w);
  const s = $('#sb-beat'); if (s) s.addEventListener('vs:change', e => { const id = +e.detail.value; if (id !== beatId) gotoBeat(id); });
}

// ------------------------------------------------------------------ chip, foot, banners
function drawChip() {
  const c = $('#sb-chip'), b = $('#sb-savenew'), u = $('#sb-update'), nt = $('#sb-savenote'); if (!c || !S) return; const r = chosenRow(), ed = edited();
  let txt, kind;
  if (!S.applied && !draft) { txt = 'No style chosen yet'; kind = 'warn'; }
  else if (draft) { txt = 'Edited, applying…'; kind = 'warn'; }
  else if (!r) { txt = 'Made for this video, not saved as a style'; kind = 'warn'; }
  else if (ed) { txt = 'Edited, not saved'; kind = 'warn'; }
  else { txt = `Chosen: ${r.name}`; kind = 'ok'; }
  c.dataset.k = kind; c.innerHTML = `${U().xi(kind === 'ok' ? 'done' : 'warn', 13)}<span>${esc(txt)}</span>`;
  const why = !online() ? NEEDS : '';
  b.disabled = !!why; why ? b.setAttribute('data-vs-tip', why) : b.removeAttribute('data-vs-tip');
  const uw = why || (!r ? 'Update needs a saved style. Choose one on the left, or use Save as new style.' : '');
  u.disabled = !!uw; u.textContent = r ? `Update “${r.name.length > 18 ? r.name.slice(0, 17) + '…' : r.name}”` : 'Update'; uw ? u.setAttribute('data-vs-tip', uw) : u.removeAttribute('data-vs-tip');
  nt.innerHTML = `<kbd>Ctrl Z</kbd> undo · <kbd>0</kbd> reset to ${r ? 'saved' : 'the applied style'} · ${S.applied ? 'changes apply to this video until saved' : 'nothing is applied to this video yet'}.`;
}
function drawFoot() { /* the shell's footer owns Done / Next; Studio.refresh updates it */ }
function drawBanners() {
  const el = $('#sb-banners'); if (!el || !S) return; const out = [];
  if (S.damaged) out.push(`<div class="sb-banner" data-k="bad" role="alert">${U().xi('warn', 16)}<span>${esc(S.damaged)}</span></div>`);
  (S.notices || []).forEach(n => out.push(`<div class="sb-banner" data-k="warn" role="status">${U().xi('info', 16)}<span>${esc(n.text)}</span><button class="vs-btn vs-btn--ghost vs-btn--sm" type="button" data-dis="${n.at}">Dismiss</button></div>`));
  const est = S.paras.filter(p => p.state === 'estimate'), na = S.paras.filter(p => p.state === 'no_audio');
  if (est.length) out.push(`<div class="sb-banner" data-k="warn" role="status">${U().xi('warn', 16)}<span><b>Timing from script estimate</b> for ${est.length === 1 ? 'paragraph ' + (est[0].pi + 1) : plural(est.length, 'paragraph')}: the words are spread over the clip by length, and the final video shows no captions there until they are aligned.</span>${est.slice(0, 3).map(p => `<button class="vs-btn vs-btn--secondary vs-btn--sm" type="button" data-realign="${p.pi}" data-need-server>Re-align ${p.pi + 1}</button>`).join('')}</div>`);
  if (na.length && S.words.length) out.push(`<div class="sb-banner" data-k="info" role="status">${U().xi('info', 16)}<span>${plural(na.length, 'paragraph')} ${na.length === 1 ? 'has' : 'have'} no audio yet, so ${na.length === 1 ? 'it has' : 'they have'} no captions.</span><button class="vs-btn vs-btn--ghost vs-btn--sm" type="button" data-go="voice">Go to Voice</button></div>`);
  if (S.align && S.align.running) out.push(`<div class="sb-banner" data-k="info" role="status">${U().xi('info', 16)}<span>Aligning words…</span></div>`);
  if (S.align && S.align.failed && S.align.failed.length) out.push(`<div class="sb-banner" data-k="bad" role="alert">${U().xi('warn', 16)}<span>Aligning failed for ${S.align.failed.map(i => 'paragraph ' + (i + 1)).join(', ')}. Try Re-align again.</span></div>`);
  if (S.beats_error) out.push(`<div class="sb-banner" data-k="warn" role="status">${U().xi('warn', 16)}<span>${esc(S.beats_error)}</span></div>`);
  const h = out.join(''); if (el.dataset.h !== h) { el.dataset.h = h; el.innerHTML = h; el.querySelectorAll('[data-dis]').forEach(b => b.onclick = async () => { await call({op: 'dismiss_notice', at: +b.dataset.dis}); refreshState(true); }); el.querySelectorAll('[data-realign]').forEach(b => b.onclick = () => realign(+b.dataset.realign)); el.querySelectorAll('[data-go]').forEach(b => b.onclick = () => Studio.go('video', b.dataset.go)); }
}
async function realign(pi) {
  const b = document.querySelector(`[data-realign="${pi}"]`); if (b) VS.busy && VS.busy(b, true); const r = await save({op: 'realign', pi}); if (b) VS.busy && VS.busy(b, false);
  if (r.ok === false) { toastErr(r.error); return; } S = Object.assign(S, r); drawAll();
}

// ------------------------------------------------------------------ right panel
function tabHtml() {
  const st = cur();
  if (tab === 'style') return styleHtml(st); if (tab === 'pacing') return pacingHtml(st); if (tab === 'json') return jsonHtml(); if (tab === 'docs') return docsHtml(); return aiHtml();
}
const rng = (id, label, v, mn, mx, stp, unit, why) => `<div class="sb-fld"><label class="sb-lab" for="${id}">${esc(label)}${why ? info(why[0], why[1]) : ''}<output class="sb-out" id="${id}-o" for="${id}">${v}${unit ? ' ' + esc(unit) : ''}</output></label><input class="sb-range" id="${id}" type="range" min="${mn}" max="${mx}" step="${stp}" value="${v}" data-f="${id.replace('sb-r-', '')}" data-unit="${esc(unit || '')}"></div>`;
function styleHtml(st) {
  const fam = Object.keys(S.fonts), known = fam.includes(st.font);
  const fopts = fam.map(f => ({v: f, label: f})).concat(known ? [] : [{v: st.font, label: st.font + ' (not installed)'}]);
  const hex = st[role];
  const rolebox = {text_color: 'Text', highlight_color: 'Highlight', outline_color: 'Outline'}; if (st.box.enabled) rolebox.box = 'Box';
  const hv = role === 'box' ? st.box.color : st[role];
  const pal = (S.palette || []).map(h => ['Look', h]);
  return `<div class="sb-grp">
    <div class="sb-fld"><span class="sb-lab">Font${info('Only the fonts that ship with the app are listed, because the final video is drawn with exactly these files. Inter is the default; Source Serif Pro is a serif.', 'subtitle-font')}</span>${sel('sb-font', 'Font', fopts, st.font)}</div>
    ${rng('sb-r-size', 'Size', st.size, 24, 140, 1, 'px', ['Pixels on a 1080 pixel short side: the same on a 16:9 and a 9:16 video. 64 reads well on a phone.', 'subtitle-size'])}
    <div class="sb-two"><div class="sb-fld"><span class="sb-lab">Weight</span>${seg('sb-bold', 'Weight', [['0', 'Regular'], ['1', 'Bold']], st.bold ? '1' : '0')}</div>
      <div class="sb-fld"><span class="sb-lab">Letters</span><div class="sb-sw2"><label class="vs-switch"><input type="checkbox" id="sb-italic" ${st.italic ? 'checked' : ''}><span class="vs-switch__track"><i></i></span><span>Italic</span></label><label class="vs-switch"><input type="checkbox" id="sb-upper" ${st.uppercase ? 'checked' : ''}><span class="vs-switch__track"><i></i></span><span>Capitals</span></label></div></div></div>
    <div class="sb-fld"><span class="sb-lab">Position <small>drag on the picture, or</small></span>${seg('sb-pos', 'Position', [['top', 'Top'], ['middle', 'Middle'], ['bottom', 'Bottom']], st.position)}</div>
    ${rng('sb-r-margin_v', 'Distance from the edge', st.margin_v, 0, 500, 2, 'px')}
    <div class="sb-fld"><span class="sb-lab">Highlight mode${info('Off: plain text. Word: each word takes the highlight colour the moment it is said and keeps it until the line ends. Karaoke: the colour fills each word from left to right while it is said. ' + PRESET_NOTE, 'subtitle-highlight')}</span>${seg('sb-mode', 'Highlight mode', [['none', 'Off'], ['word', 'Word'], ['karaoke', 'Karaoke'], ['underline', 'Underline', 'Not built: ' + PRESET_NOTE], ['pop', 'Pop', 'Not built: ' + PRESET_NOTE]], st.highlight_mode)}</div>
    <div class="sb-fld"><span class="sb-lab">Colours${info('Pick which colour you are setting, then a swatch or a hex value. Text = words not yet spoken, Highlight = the word being spoken, Outline = the edge around the letters.', 'subtitle-colours')}</span>
      ${seg('sb-role', 'Colour to set', Object.entries(rolebox), role)}
      <div class="sb-swatches" id="sb-swatches" role="radiogroup" aria-label="Swatches">${SW.concat(pal).map(([n, h], i) => `<button class="sb-swb${h.toLowerCase() === hv.toLowerCase() ? ' is-on' : ''}" type="button" role="radio" aria-checked="${h.toLowerCase() === hv.toLowerCase()}" data-h="${h}" style="--c:${h}" aria-label="${esc(n)} ${h}" data-vs-tip="${esc(n)} ${h}"></button>`).join('')}</div>
      <div class="sb-hexrow"><label class="vs-sr" for="sb-hex">Hex colour</label><input class="sb-in sb-in--s" id="sb-hex" type="text" value="${esc(hv)}" maxlength="7" spellcheck="false" autocomplete="off" aria-invalid="false"><span class="sb-note" id="sb-hexn">Custom colour as #RRGGBB</span></div></div>
    ${rng('sb-r-outline_width', 'Outline', st.outline_width, 0, 10, 0.5, 'px')}${rng('sb-r-shadow', 'Shadow', st.shadow, 0, 8, 0.5, 'px')}
    <div class="sb-fld"><label class="vs-switch"><input type="checkbox" id="sb-box" ${st.box.enabled ? 'checked' : ''}><span class="vs-switch__track"><i></i></span><span>Box behind the text${info('A filled box instead of an outline. It keeps text readable on busy pictures.', 'subtitle-box')}</span></label></div>
    ${st.box.enabled ? rng('sb-r-box.opacity', 'Box opacity', st.box.opacity, 0, 1, 0.05, '') + rng('sb-r-box.padding', 'Box padding', st.box.padding, 0, 60, 1, 'px') : ''}
    <div class="sb-two"><div class="sb-fld"><span class="sb-lab">Max lines</span>${seg('sb-lines', 'Max lines', [['1', '1'], ['2', '2'], ['3', '3']], st.max_lines)}</div>
      <div class="sb-fld"><span class="sb-lab">Chars per line</span>${seg('sb-chars', 'Characters per line', [['32', '32'], ['42', '42'], ['52', '52']].concat([32, 42, 52].includes(st.max_chars) ? [] : [[String(st.max_chars), String(st.max_chars)]]), st.max_chars)}</div></div>
    ${rng('sb-r-fade_ms', 'Fade in / out', st.fade_ms, 0, 600, 10, 'ms')}
    <div class="sb-contrast" id="sb-contrast" role="status" aria-live="polite"></div>
    <div class="sb-acts"><button class="vs-btn vs-btn--secondary vs-btn--sm" id="sb-short" type="button" data-need-server data-vs-tip="Bigger text in the middle, one short line: for a 9:16 Short">${U().xi('phone', 14)}<span>Shorts style from this</span></button></div>
  </div>`;
}
function pacingHtml(st) {
  const fl = cueData ? cueData.flags : S.flags, keys = Object.keys(fl);
  const L = cues();
  return `<div class="sb-grp">
    <p class="sb-note">How the words are cut into lines. Change a value and the lines re-flow at once. The defaults follow the Netflix English guide (42 characters, 2 lines, 20 characters per second).${info('Lines break at the end of a sentence, at a long pause, and before conjunctions and prepositions; a cue never ends on an article. Reading speed is characters per second.', 'subtitle-pacing')}</p>
    ${rng('sb-r-max_chars', 'Max characters per line', st.max_chars, 16, 70, 1, '')}${rng('sb-r-max_lines', 'Max lines', st.max_lines, 1, 3, 1, '')}${rng('sb-r-max_cps', 'Max characters per second', st.max_cps, 8, 30, 1, '')}
    ${rng('sb-r-min_dur', 'Shortest line', st.min_dur, 0.3, 3, 0.1, 's')}${rng('sb-r-max_dur', 'Longest line', st.max_dur, 2, 12, 0.5, 's')}${rng('sb-r-break_gap', 'A pause this long starts a new line', st.break_gap, 0.1, 2, 0.1, 's')}${rng('sb-r-shift', 'Show captions late by', st.shift, 0, 0.3, 0.02, 's')}
    <div class="sb-sec"><span class="vs-cap">Flags on lines</span><div id="sb-flags" class="sb-flags"></div>
      <div class="sb-acts"><button class="vs-btn vs-btn--secondary vs-btn--sm" id="sb-fix" type="button" data-need-server>${U().xi('spark', 14)}<span>Fix all pacing flags</span></button></div><div id="sb-fixres" class="sb-note" role="status"></div></div>
    <div class="sb-sec"><span class="vs-cap">Cards and labels${info('Checks that no caption covers a title card’s text or picture, or the AI label and claim-tag corners, while that beat is on screen.', 'subtitle-overlap')}</span><div id="sb-overlaps" class="sb-flags"></div></div>
    <div class="sb-sec"><span class="vs-cap">Words${info('Find a misspelt word everywhere and replace it. Text only: the audio and the times do not change. One word at a time.', 'subtitle-words')}</span>
      <div class="sb-fr"><label class="vs-sr" for="sb-find">Find</label><input class="sb-in sb-in--s" id="sb-find" type="text" placeholder="Find" maxlength="60" autocomplete="off"><label class="vs-sr" for="sb-repl">Replace with</label><input class="sb-in sb-in--s" id="sb-repl" type="text" placeholder="Replace with" maxlength="60" autocomplete="off"><label class="vs-check"><input type="checkbox" id="sb-case"><span class="vs-check__box"></span><span>Match case</span></label></div>
      <div class="sb-acts"><button class="vs-btn vs-btn--secondary vs-btn--sm" id="sb-frgo" type="button" data-need-server>Replace everywhere</button><button class="vs-btn vs-btn--ghost vs-btn--sm" id="sb-acceptall" type="button" data-need-server>Accept all audio timing</button></div><div id="sb-frres" class="sb-note" role="status"></div></div>
    <div class="sb-sec"><span class="vs-cap">Subtitle files${info('SRT and VTT upload to YouTube; ASS is what is burned into the video. They use the lines you see here.', 'subtitle-files')}</span><div class="sb-acts"><button class="vs-btn vs-btn--secondary vs-btn--sm" data-exp="srt" type="button" data-need-server>${U().xi('next', 14)}<span>SRT</span></button><button class="vs-btn vs-btn--secondary vs-btn--sm" data-exp="vtt" type="button" data-need-server><span>VTT</span></button><button class="vs-btn vs-btn--secondary vs-btn--sm" data-exp="ass" type="button" data-need-server><span>ASS</span></button></div></div>
  </div>`;
}
const jsonText = () => JSON.stringify(cur(), null, 2);
function jsonHtml() {
  return `<div class="sb-grp"><div class="sb-fld"><label class="sb-lab" for="sb-json">Style as JSON${info('The flat style, exactly as the render reads it. Edit it or paste one: every problem is listed with its line, and nothing is applied until it is valid. Unknown fields are refused.', 'subtitle-json')}</label>
    <textarea class="sb-ta" id="sb-json" rows="16" spellcheck="false" aria-describedby="sb-jerr">${esc(jsonText())}</textarea></div>
    <ul class="sb-errs" id="sb-jerr" role="alert" hidden></ul><ul class="sb-warns" id="sb-jwarn" hidden></ul>
    <div class="sb-acts"><button class="vs-btn vs-btn--secondary vs-btn--sm" id="sb-japply" type="button" disabled data-need-server>Apply JSON</button><button class="vs-btn vs-btn--ghost vs-btn--sm" id="sb-jcopy" type="button" data-vs-offline-ok>${U().xi('copy', 14)}<span>Copy</span></button><button class="vs-btn vs-btn--ghost vs-btn--sm" id="sb-jreset" type="button" data-vs-offline-ok>Revert text</button></div>
    <p class="sb-note" id="sb-jnote">Nothing changes until the JSON is valid and you press Apply.</p></div>`;
}
function docsHtml() {
  if (!docsF) { call({op: 'docs'}).then(r => { if (r.ok !== false) { docsF = r.fields; if (tab === 'docs' && alive()) drawPanel(); } }); return `<div class="sb-grp"><div class="vs-skel" style="height:120px"></div></div>`; }
  return `<div class="sb-grp"><p class="sb-note">Every field of the style. The same help is in the Inspector.</p><dl class="sb-docs">${docsF.map(f => `<div><dt>${esc(f.label)} <code>${esc(f.key)}</code></dt><dd>${esc(f.help)}${f.example ? ` <em>Example: ${esc(f.example)}</em>` : ''}</dd></div>`).join('')}</dl></div>`;
}
function aiHtml() {
  return `<div class="sb-grp"><p class="sb-note">Copy the schema, the field help and your current style into any chat AI, ask it for a caption look, and paste its answer in the JSON tab. Nothing is called from here.${info('The instructions end with your current style so the AI keeps the same flat shape.', 'subtitle-ai')}</p>
    <button class="vs-btn vs-btn--secondary sb-wide" id="sb-ai" type="button" data-need-server>${U().xi('copy', 14)}<span>Copy AI instructions</span></button>
    <button class="vs-btn vs-btn--ghost sb-wide" id="sb-ai2json" type="button" data-vs-offline-ok>Paste the answer in the JSON tab</button><p class="sb-note" id="sb-ain"></p></div>`;
}
function drawPanel() {
  const p = $('#sb-panel'); if (!p || !S) return; p.setAttribute('aria-labelledby', 'sb-tab-' + tab); p.innerHTML = tabHtml(); VS.init(p); wirePanel(); drawFlags(); drawContrast(); drawOverlaps();
  $$('.sb-tab').forEach(b => { const on_ = b.dataset.tab === tab; b.setAttribute('aria-selected', on_); b.tabIndex = on_ ? 0 : -1; });
  if (!online()) $$('[data-need-server]', p).forEach(b => { b.disabled = true; b.setAttribute('data-vs-tip', NEEDS); });
}
function drawStyleVals() {                                                  // keep every control in step with the draft without rebuilding the panel (a slider being dragged keeps focus)
  const st = cur(), p = $('#sb-panel'); if (!p || !st) return;
  if (tab === 'style' || tab === 'pacing') {
    $$('input.sb-range', p).forEach(i => { const f = i.dataset.f, v = f.startsWith('box.') ? st.box[f.slice(4)] : st[f]; if (document.activeElement !== i || +i.value !== v) i.value = v; const o = document.getElementById(i.id + '-o'); if (o) o.textContent = v + (i.dataset.unit ? ' ' + i.dataset.unit : ''); });
    const ssig = [st.font, st.bold, st.italic, st.uppercase, st.position, st.highlight_mode, st.box.enabled, st.max_lines, st.max_chars, role, role === 'box' ? st.box.color : st[role]].join('|');
    if (p.dataset.ssig !== ssig && tab === 'style' && !(document.activeElement && document.activeElement.matches('input[type=range]'))) { p.dataset.ssig = ssig; drawPanel(); }
  }
}

// ------------------------------------------------------------------ panel wiring
function wirePanel() {
  const p = $('#sb-panel');
  p.oninput = e => {
    const i = e.target.closest('input.sb-range'); if (!i) return; const f = i.dataset.f, v = +i.value;
    setStyle(f.startsWith('box.') ? {box: {[f.slice(4)]: v}} : {[f]: v}); const o = document.getElementById(i.id + '-o'); if (o) o.textContent = v + (i.dataset.unit ? ' ' + i.dataset.unit : '');
  };
  p.onchange = e => {
    const t_ = e.target; if (t_.id === 'sb-italic') setStyle({italic: t_.checked}); else if (t_.id === 'sb-upper') setStyle({uppercase: t_.checked}); else if (t_.id === 'sb-box') { setStyle({box: {enabled: t_.checked}}); drawPanel(); }
    else if (t_.id === 'sb-hex') applyHex(t_.value);
  };
  p.addEventListener('vs:change', e => {
    const id = e.target.id, v = e.detail.value;
    if (id === 'sb-font') setStyle({font: v}); else if (id === 'sb-bold') setStyle({bold: v === '1'}); else if (id === 'sb-pos') { setStyle({position: v}, {}); drawPanel(); }
    else if (id === 'sb-mode') { if (v === 'underline' || v === 'pop') { toastErr('Not built: ' + PRESET_NOTE); drawPanel(); return; } xf = {from: clone(cur()), t0: performance.now()}; setStyle({highlight_mode: v}); }
    else if (id === 'sb-role') { role = v; drawPanel(); } else if (id === 'sb-lines') setStyle({max_lines: +v}); else if (id === 'sb-chars') setStyle({max_chars: +v});
  });
  const sw = $('#sb-swatches'); if (sw) sw.onclick = e => { const b = e.target.closest('.sb-swb'); if (b) applyColour(b.dataset.h); };
  const hx = $('#sb-hex'); if (hx) hx.oninput = () => { const ok = HEX.test(hx.value.trim()); hx.setAttribute('aria-invalid', String(!ok && hx.value.trim() !== '')); if (ok) applyColour(hx.value.trim().toUpperCase(), true); };
  const sh = $('#sb-short'); if (sh) sh.onclick = deriveShort;
  const fx = $('#sb-fix'); if (fx) fx.onclick = fixPacing;
  $$('[data-exp]', p).forEach(b => b.onclick = () => exportFile(b.dataset.exp));
  const fg = $('#sb-frgo'); if (fg) fg.onclick = findReplace; const aa = $('#sb-acceptall'); if (aa) aa.onclick = acceptAll;
  const fi = $('#sb-find'); if (fi) fi.oninput = findPreview; const fr = $('#sb-repl'); if (fr) fr.oninput = findPreview;
  const ta = $('#sb-json'); if (ta) wireJson(ta);
  const ai = $('#sb-ai'); if (ai) ai.onclick = copyAI; const a2 = $('#sb-ai2json'); if (a2) a2.onclick = () => setTab('json', true);
}
function applyColour(h, typing) {
  const st = cur(); h = h.toUpperCase(); if (role === 'box') setStyle({box: {color: h}}); else setStyle({[role]: h});
  if (!typing) { const hx = $('#sb-hex'); if (hx) { hx.value = h; hx.setAttribute('aria-invalid', 'false'); } } $$('.sb-swb').forEach(b => { const on_ = b.dataset.h.toLowerCase() === h.toLowerCase(); b.classList.toggle('is-on', on_); b.setAttribute('aria-checked', on_); });
}
function applyHex(v) { v = v.trim(); if (!HEX.test(v)) { const hx = $('#sb-hex'); if (hx) { hx.setAttribute('aria-invalid', 'true'); $('#sb-hexn').textContent = 'Use #RRGGBB, for example #F2C14E'; } return; } applyColour(v.toUpperCase()); $('#sb-hexn').textContent = 'Custom colour as #RRGGBB'; }
function setTab(k, focus) { tab = k; drawPanel(); if (focus) { const e = k === 'json' ? $('#sb-json') : $('#sb-tab-' + k); if (e) e.focus({preventScroll: true}); } }
async function deriveShort() {
  const r = await call({op: 'derive_short', style: cur()}); if (r.ok === false) { toastErr(r.error); return; } xf = {from: clone(cur()), t0: performance.now()}; aspect = '9:16'; syncAspect(); setStyleAll(r.style); toastOk('Shorts style made', 'Check it on the 9:16 preview, then press Save as new style.');
}
function setStyleAll(st) { const d = {}; Object.keys(st).forEach(k => { if (k !== 'box') d[k] = st[k]; }); setStyle(Object.assign(d, {box: st.box})); drawPanel(); }
async function fixPacing() {
  const b = $('#sb-fix'); VS.busy && VS.busy(b, true); const r = await call({op: 'fix_pacing', style: cur()}); VS.busy && VS.busy(b, false); if (r.ok === false) { toastErr(r.error); return; }
  const out = $('#sb-fixres');
  if (!r.changes.length) { out.textContent = r.before ? `Nothing to change by wrapping. ${r.left.length ? 'Still flagged: ' + r.left.join('; ') + '. A reading speed that is too high needs a longer line or a slower voice.' : ''}` : 'No line is flagged: nothing to fix.'; return; }
  setStyleAll(r.style); const out2 = $('#sb-fixres'); if (out2) out2.textContent = `Changed ${r.changes.join(', ')}: ${r.before} flagged lines before, ${r.after} after.${r.left.length ? ' Left: ' + r.left.join('; ') + '.' : ''} Ctrl Z undoes it.`;
}
async function exportFile(kind) {
  const r = await call({op: 'export', kind, style: cur()}); if (r.ok === false) { toastErr(r.error); return; } EK.download(new Blob([r.text], {type: 'text/plain;charset=utf-8'}), r.name); toastOk(`${kind.toUpperCase()} downloaded`, `${plural(r.cues, 'line')} in ${r.name}`);
}
async function copyAI() { const r = await call({op: 'ai'}); if (r.ok === false) { toastErr(r.error); return; } await EK.clip(r.text, 'AI instructions', 'sub-ai'); const n = $('#sb-ain'); if (n) n.textContent = `Copied ${r.text.split('\n').length} lines. Paste the answer in the JSON tab.`; }

// JSON tab
function wireJson(ta) {
  ta.oninput = () => { jsonDirty = true; clearTimeout(jsonT); jsonT = setTimeout(checkJson, 250); $('#sb-japply').disabled = true; };
  $('#sb-japply').onclick = async () => { if (!jsonRes || !jsonRes.valid) return; const st = jsonRes.style; jsonDirty = false; xf = {from: clone(cur()), t0: performance.now()}; setStyleAll(st); jsonRes = null; toastOk('Style applied'); };
  $('#sb-jcopy').onclick = () => EK.clip(ta.value, 'style JSON', 'sub-json'); $('#sb-jreset').onclick = () => { jsonDirty = false; ta.value = jsonText(); checkJson(); };
  ta.addEventListener('paste', () => setTimeout(() => { jsonDirty = true; checkJson(); }, 0));
  if (jsonDirty) checkJson();
}
async function checkJson() {
  const ta = $('#sb-json'); if (!ta) return; const txt = ta.value; const r = await call({op: 'check_json', text: txt}); if (!alive() || !$('#sb-json') || $('#sb-json').value !== txt) return; jsonRes = r;
  const er = $('#sb-jerr'), wa = $('#sb-jwarn'), ap = $('#sb-japply'); if (r.ok === false) { er.hidden = false; er.innerHTML = `<li>${U().xi('warn', 14)}<span>${esc(r.error)}</span></li>`; ap.disabled = true; return; }
  er.hidden = !r.errors.length; er.innerHTML = r.errors.map(e => `<li>${U().xi('warn', 14)}<span>${e.line ? `<b>Line ${e.line}</b> ` : ''}${e.path ? `<code>${esc(e.path)}</code>: ` : ''}${esc(e.msg)}</span></li>`).join('');
  wa.hidden = !r.warnings.length; wa.innerHTML = r.warnings.map(w => `<li>${U().xi('info', 14)}<span>${esc(w)}</span></li>`).join(''); ap.disabled = !r.valid || !online(); ta.setAttribute('aria-invalid', String(!r.valid));
  $('#sb-jnote').textContent = r.valid ? 'Valid. Press Apply JSON to use it.' : `${plural(r.errors.length, 'problem')}: nothing is applied.`;
}
function drawJson(fromStyle) { const ta = $('#sb-json'); if (!ta || !fromStyle || document.activeElement === ta || jsonDirty) return; ta.value = jsonText(); const er = $('#sb-jerr'); if (er) er.hidden = true; const ap = $('#sb-japply'); if (ap) ap.disabled = true; }

// pacing panel extras
function drawFlags() {
  const el = $('#sb-flags'); if (!el || !S) return; const fl = cueData ? cueData.flags : S.flags, L = cues(), keys = Object.keys(fl).map(Number).sort((a, b) => a - b);
  el.innerHTML = keys.length ? keys.slice(0, 40).map(i => `<button class="sb-flag" type="button" data-i="${i}">${U().xi('warn', 12)}<span><b>${fmt(L[i][0] + cur().shift)}</b> ${esc(L[i][2].join(' ').slice(0, 44))}<small>${esc(fl[i].join(', '))}</small></span></button>`).join('') + (keys.length > 40 ? `<p class="sb-note">and ${keys.length - 40} more</p>` : '') : `<p class="sb-ok">${U().xi('done', 14)}<span>No flags: every line fits ${cur().max_lines} lines, ${cur().max_chars} characters and ${cur().max_cps} characters per second.</span></p>`;
  el.querySelectorAll('.sb-flag').forEach(b => b.onclick = () => seek(L[+b.dataset.i][0] + cur().shift + 0.05));
}
let flagsT = null; function drawFlagsLater() { clearTimeout(flagsT); flagsT = setTimeout(() => { drawFlags(); drawStatus(); drawStrip(); overlapLater(); }, 120); }
let ovT = null; function overlapLater() { clearTimeout(ovT); ovT = setTimeout(runOverlaps, 400); }
async function runOverlaps() { if (!alive() || !online() || !S || !S.words.length) return; const r = await call({op: 'overlaps', style: cur(), aspect}); if (!alive() || r.ok === false) return; overlapRes = r.items; drawOverlaps(); }
function drawOverlaps() {
  const el = $('#sb-overlaps'); if (!el) return; if (overlapRes == null) { el.innerHTML = `<p class="sb-note">Checking…</p>`; return; } const L = cues();
  el.innerHTML = overlapRes.length ? overlapRes.slice(0, 20).map(o => `<button class="sb-flag" type="button" data-i="${o.cue}">${U().xi('warn', 12)}<span><b>${L[o.cue] ? fmt(L[o.cue][0] + cur().shift) : ''}</b> ${esc(o.what)}</span></button>`).join('') : `<p class="sb-ok">${U().xi('done', 14)}<span>No line overlaps a card or a label.</span></p>`;
  el.querySelectorAll('.sb-flag').forEach(b => b.onclick = () => { const c = L[+b.dataset.i]; if (c) seek(c[0] + cur().shift + 0.05); });
}
function schedContrast() { clearTimeout(contrastT); contrastT = setTimeout(runContrast, 350); }
async function runContrast() {
  if (!alive() || !online() || !S || !S.open) return; const ci = liveCue(t) >= 0 ? liveCue(t) : cueIdxAt(t); const lines = ci >= 0 ? cues()[ci][2] : ['x'.repeat(30)];
  const r = await call({op: 'contrast', style: cur(), beat: beatId, aspect, lines}); if (!alive() || r.ok === false) return; contrastRes = r; drawContrast();
}
function drawContrast() {
  const el = $('#sb-contrast'); if (!el || !contrastRes) return; const r = contrastRes;
  el.innerHTML = `<span class="sb-cdot" data-ok="${r.fine}" style="--c:${esc(r.region)}"></span><span>${r.fine ? U().xi('done', 13) : U().xi('warn', 13)} Text on this picture: <b>${r.ratio} : 1</b> ${r.fine ? 'readable' : 'low contrast'}${r.box ? ' (box colour)' : ''}</span>${!r.fine && !cur().box.enabled ? `<button class="vs-btn vs-btn--secondary vs-btn--sm" id="sb-addbox" type="button">Add a box</button>` : ''}`;
  const b = $('#sb-addbox'); if (b) b.onclick = () => { setStyle({box: {enabled: true, opacity: 0.6}}); drawPanel(); };
}
async function findPreview() {
  const f = ($('#sb-find') || {}).value || '', r_ = ($('#sb-repl') || {}).value || '', out = $('#sb-frres'), go = $('#sb-frgo'); if (!out) return;
  const bad = /\s/.test(f) || /\s/.test(r_); go.disabled = !f.trim() || !r_.trim() || bad || !online(); if (bad) { out.textContent = 'One word at a time: no spaces.'; return; } if (!f.trim()) { out.textContent = ''; return; }
  const r = await call({op: 'find_replace', find: f, repl: r_ || 'x', case: $('#sb-case').checked, preview: true}); if (!alive() || !$('#sb-frres')) return; out.textContent = r.ok === false ? r.error : r.total ? `${plural(r.total, 'match', 'matches')} in ${plural(r.hits.length, 'paragraph')}` : 'No match';
}
async function findReplace() {
  const r = await save({op: 'find_replace', find: $('#sb-find').value, repl: $('#sb-repl').value, case: $('#sb-case').checked}); if (r.ok === false) { toastErr(r.error); return; } adopt(r); $('#sb-frres').textContent = `Replaced ${plural(r.replaced, 'word')}. Ctrl Z does not undo this; Reset a paragraph in its word editor to go back.`; $('#sb-find').value = ''; $('#sb-repl').value = '';
}
async function acceptAll() { const r = await save({op: 'word_accept_all'}); if (r.ok === false) { toastErr(r.error); return; } adopt(r); $('#sb-frres').textContent = r.accepted ? `Every word is back at its audio timing (${plural(r.accepted, 'paragraph')}).` : 'Nothing differed from the audio.'; }

// ------------------------------------------------------------------ word edit
function openWordEdit(g) {
  const w = S.words[g]; if (!w) return; closeWordEdit();
  if (w[4] < 0) { toastErr('This paragraph’s timing is an estimate from the script. Re-align it first, then edit.'); return; }
  const am = S.amber[wkey(g)], sh = cur().shift, btn = $(`.sb-wd[data-g="${g}"]`);
  const d = document.createElement('div'); d.className = 'sb-wedit'; d.setAttribute('role', 'dialog'); d.setAttribute('aria-label', 'Edit word'); d.dataset.g = g;
  d.innerHTML = `<label class="sb-lab" for="sb-wt">Text</label><input class="sb-in" id="sb-wt" type="text" value="${esc(w[0])}" maxlength="60" autocomplete="off" spellcheck="false">
    <div class="sb-two"><div><label class="sb-lab" for="sb-ws">Start (s)</label><input class="sb-in" id="sb-ws" type="text" inputmode="decimal" value="${(w[1]).toFixed(2)}"></div><div><label class="sb-lab" for="sb-we">End (s)</label><input class="sb-in" id="sb-we" type="text" inputmode="decimal" value="${(w[2]).toFixed(2)}"></div></div>
    <p class="sb-err" id="sb-werr" role="alert" hidden></p><p class="sb-note">A space in the text makes two words. Times are on the video timeline.</p>
    <div class="sb-wact"><button class="vs-btn vs-btn--secondary vs-btn--sm" id="sb-wok" type="button" data-need-server>Apply <kbd>Enter</kbd></button><button class="vs-btn vs-btn--ghost vs-btn--sm" id="sb-wno" type="button" data-vs-offline-ok>Cancel <kbd>Esc</kbd></button>
      <span class="sb-wmore"><button class="vs-btn vs-btn--ghost vs-btn--sm" id="sb-wmerge" type="button" data-need-server>Join with next word</button><button class="vs-btn vs-btn--ghost vs-btn--sm" id="sb-wdel" type="button" data-need-server>Delete word</button>${am ? `<button class="vs-btn vs-btn--ghost vs-btn--sm" id="sb-wacc" type="button" data-need-server>${am.text ? 'Back to the audio’s word' : 'Accept audio timing'}</button>` : ''}<button class="vs-btn vs-btn--ghost vs-btn--sm" id="sb-wreset" type="button" data-need-server data-vs-tip="Remove every edit in this paragraph and use the audio alignment again">Reset paragraph</button><button class="vs-btn vs-btn--ghost vs-btn--sm" id="sb-wrealign" type="button" data-need-server data-vs-tip="Run the aligner on this paragraph's audio again. Your word edits in it are replaced.">Re-align paragraph</button></span></div>`;
  $('#sb-words').after(d); wedit = {g, d}; const t0 = d.querySelector('#sb-wt'); t0.focus({preventScroll: true}); t0.select();
  const submit = async () => {
    const txt = d.querySelector('#sb-wt').value, s = d.querySelector('#sb-ws').value.trim().replace(',', '.'), e = d.querySelector('#sb-we').value.trim().replace(',', '.'); let r;
    const old = S.words[g];
    if (txt.trim() !== old[0]) { r = await wordOp({op: 'word_text', pi: old[3], idx: old[4], text: txt}); if (r.ok === false) return werr(r.error); const ng = g; }
    const w2 = S.words[g]; if (w2 && (Math.abs(parseFloat(s) - (w2[1])) > 0.0005 || Math.abs(parseFloat(e) - w2[2]) > 0.0005) && txt.trim().indexOf(' ') < 0) { r = await wordOp({op: 'word_times', pi: w2[3], idx: w2[4], start: s, end: e}); if (r.ok === false) return werr(r.error); }
    closeWordEdit(); drawWords(); const b = $(`.sb-wd[data-g="${g}"]`); if (b) b.focus({preventScroll: true});
  };
  const werr = m => { const p = d.querySelector('#sb-werr'); p.hidden = false; p.textContent = m; };
  d.onkeydown = e => { if (e.key === 'Enter' && !e.target.closest('button')) { e.preventDefault(); e.stopPropagation(); submit(); } else if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); closeWordEdit(); const b = $(`.sb-wd[data-g="${g}"]`); if (b) b.focus({preventScroll: true}); } };
  d.querySelector('#sb-wok').onclick = submit; d.querySelector('#sb-wno').onclick = () => { closeWordEdit(); if (btn) btn.focus({preventScroll: true}); };
  const op = (name, extra) => async () => { const r = await wordOp(Object.assign({op: name, pi: w[3], idx: w[4]}, extra || {})); if (r.ok === false) return werr(r.error); closeWordEdit(); drawWords(); };
  d.querySelector('#sb-wmerge').onclick = op('word_merge'); d.querySelector('#sb-wdel').onclick = op('word_delete'); d.querySelector('#sb-wreset').onclick = async () => { const r = await wordOp({op: 'word_reset', pi: w[3]}); if (r.ok === false) return werr(r.error); closeWordEdit(); drawWords(); };
  const ac = d.querySelector('#sb-wacc'); if (ac) ac.onclick = op('word_accept'); d.querySelector('#sb-wrealign').onclick = async () => { closeWordEdit(); await realign(w[3]); };
  const dn = $('#sb-wno'); VS.init(d);
}
function closeWordEdit() { if (wedit) { wedit.d.remove(); wedit = null; } }
function adopt(r) {                                                        // take a full state answer from a word op
  const keepT = t; const had = beatId; S = Object.assign(S, r); delete S.ok; cueData = {key: pac(cur()), cues: r.cues, flags: r.flags, stats: r.stats}; t = keepT; drawAll(); schedTrue(true);
}
async function wordOp(a) { const r = await save(a); if (r.ok !== false) { adopt(r); } return r; }
async function nudge(dt) {
  const g = selW, w = S.words[g]; if (!w || w[4] < 0) return; const r = await wordOp({op: 'word_nudge', pi: w[3], idx: w[4], dt}); if (r.ok === false) { toastErr(r.error); return; }
  const ws = S.words[g]; if (ws) seek(ws[1] + cur().shift + 0.02); if (r.note === 'clamped') { const e = $('#sb-status2'); e.hidden = false; e.textContent = 'Stopped at the neighbouring word.'; }
}

// ------------------------------------------------------------------ drag on the picture
function wireStage() {
  const blk = $('#sb-block'), stage = $('#sb-stage');
  const pt = e => { const r = stage.getBoundingClientRect(), v = aspect === '9:16', W = v ? 1080 : 1920, H = v ? 1920 : 1080; return {x: (e.clientX - r.left) / r.width * W, y: (e.clientY - r.top) / r.height * H, W, H}; };
  blk.addEventListener('pointerdown', e => {
    if (e.button !== 0 || !lastGeom) return; const h = e.target.closest('.sb-h'); const p = pt(e); const st = cur(), g = lastGeom;
    drag = {kind: h ? h.dataset.h : 'move', x0: p.x, y0: p.y, st: clone(st), rect: g.rect.slice(), size: st.size, chars: st.max_chars, id: e.pointerId}; blk.setPointerCapture(e.pointerId); blk.dataset.drag = '1'; e.preventDefault(); hideTrue();
  });
  blk.addEventListener('pointermove', e => {
    if (!drag || e.pointerId !== drag.id) return; const p = pt(e), sc = Math.min(p.W, p.H) / 1080, d0 = drag.st;
    if (drag.kind === 'move') {
      const h = drag.rect[3] - drag.rect[1], top = clamp(drag.rect[1] + (p.y - drag.y0), 0, p.H - h), cy = top + h / 2;
      let pos = cy < p.H / 3 ? 'top' : cy > p.H * 2 / 3 ? 'bottom' : 'middle', mv = pos === 'top' ? top / sc : pos === 'bottom' ? (p.H - top - h) / sc : d0.margin_v;
      if (pos === 'middle' && Math.abs(cy - p.H / 2) < p.H * 0.04) { /* snaps to the centre line */ } mv = Math.round(clamp(mv, 0, 500) / 2) * 2;
      if (Math.abs(mv - 70) <= 4 && pos !== 'middle') mv = 70;                                                       // snap to the default margin
      setStyle({position: pos, margin_v: mv}, {hist: false});
    } else if (drag.kind === 'l' || drag.kind === 'r') {
      const w0 = drag.rect[2] - drag.rect[0], dx = (drag.kind === 'r' ? 1 : -1) * (p.x - drag.x0) * 2; const chars = clamp(Math.round(drag.chars * (w0 + dx) / w0), 16, 70); setStyle({max_chars: chars}, {hist: false});
    } else if (drag.kind === 'c') {
      const hh = drag.rect[3] - drag.rect[1], dy = (p.y - drag.y0) * (cur().position === 'top' ? 1 : -1); const size = clamp(Math.round(drag.size * (hh + dy) / hh), 24, 140); setStyle({size}, {hist: false});
    }
  });
  const end = e => { if (!drag || e.pointerId !== drag.id) return; try { blk.releasePointerCapture(e.pointerId); } catch (x) { /* gone */ } delete blk.dataset.drag; if (hist) hist.push(stable(cur())); drag = null; drawPanel(); };
  blk.addEventListener('pointerup', end); blk.addEventListener('pointercancel', end);
  blk.addEventListener('keydown', e => { const big = e.shiftKey ? 10 : 2; let ch = null; if (e.key === 'ArrowUp') ch = cur().position === 'top' ? -big : big; else if (e.key === 'ArrowDown') ch = cur().position === 'top' ? big : -big; if (ch == null) return; e.preventDefault(); e.stopPropagation(); setStyle({margin_v: clamp(cur().margin_v + ch, 0, 500)}); drawPanel(); });
}

// ------------------------------------------------------------------ compare
function setCompare(on_, row) {
  const b = $('#sb-cmp'), set = $('#sb-cmpset');
  if (!on_) { cmp = null; b.setAttribute('aria-pressed', 'false'); set.hidden = true; set.innerHTML = ''; queueDraw(); schedTrue(false); return; }
  const rows = S.saved.filter(r => !r.chosen || edited()); if (!rows.length) { toastErr('Save a style first: Compare needs a second style to put next to this one.'); return; }
  const pick = row || rows[0]; cmp = {id: pick.id, name: pick.name, data: pick.data}; b.setAttribute('aria-pressed', 'true'); hideTrue();
  set.hidden = false; set.innerHTML = `${sel('sb-cmpb', 'B', rows.map(r => ({v: r.id, label: r.name})), pick.id)}<button class="vs-btn vs-btn--secondary vs-btn--sm" id="sb-keepa" type="button">Keep A <kbd>1</kbd></button><button class="vs-btn vs-btn--secondary vs-btn--sm" id="sb-makeb" type="button" data-need-server>Make B the choice <kbd>2</kbd></button>`; VS.init(set);
  $('#sb-cmpb').addEventListener('vs:change', e => { const r = S.saved.find(x => x.id === e.detail.value); if (r) { cmp = {id: r.id, name: r.name, data: r.data}; queueDraw(); } });
  $('#sb-keepa').onclick = () => setCompare(false); $('#sb-makeb').onclick = makeB; queueDraw();
}
async function makeB() { if (!cmp) return; const id = cmp.id; setCompare(false); xf = {from: clone(cur()), t0: performance.now()}; await choose(id); }

// ------------------------------------------------------------------ saving
function openModal(html_, wire_) {
  closeModal(); const d = document.createElement('div'); d.className = 'sb-over'; d.innerHTML = `<div class="sb-over__c" role="dialog" aria-modal="true">${html_}</div>`; document.body.appendChild(d); modal = d;
  d.addEventListener('keydown', e => { if (e.key === 'Escape') { e.stopPropagation(); closeModal(); } }); d.addEventListener('mousedown', e => { if (e.target === d) closeModal(); }); wire_(d); VS.init(d);
  const f = d.querySelector('input,button'); if (f) f.focus({preventScroll: true});
}
function closeModal() { if (modal) { modal.remove(); modal = null; } }
function saveNewDialog(prefill, err) {
  const st = clone(cur()); const r = chosenRow();
  openModal(`<h2>Save as a new style</h2><label class="sb-lab" for="sb-nm">Name</label><input class="sb-in" id="sb-nm" type="text" maxlength="60" value="${esc(prefill || '')}" placeholder="for example Warm serif" autocomplete="off">
    <p class="sb-err" id="sb-nmerr" role="alert" ${err ? '' : 'hidden'}>${esc(err || '')}</p>
    <div class="sb-fld"><span class="sb-lab">Use it for${info('This video only changes this video. Channel default also makes it the style every new video starts from.', 'subtitle-scope')}</span>${seg('sb-scope', 'Use it for', [['video', 'This video only'], ['channel', 'Channel default']], 'video')}</div>
    <div class="sb-wact"><button class="vs-btn vs-btn--primary" id="sb-nmok" type="button">Save</button><button class="vs-btn vs-btn--ghost" id="sb-nmno" type="button">Cancel</button></div>`, d => {
    let scope = 'video'; d.querySelector('#sb-scope').addEventListener('vs:change', e => { scope = e.detail.value; });
    const go = async () => {
      const name = d.querySelector('#sb-nm').value.trim(); if (!name) { const e = d.querySelector('#sb-nmerr'); e.hidden = false; e.textContent = 'Give the style a name.'; return; }
      const res = await save({op: 'save_new', name, style: st, scope}); if (res.ok === false) { const e = d.querySelector('#sb-nmerr'); e.hidden = false; e.innerHTML = esc(res.error) + (res.name_taken ? ` <button class="vs-btn vs-btn--secondary vs-btn--sm" id="sb-nmupd" type="button">Update that style instead</button>` : ''); const u = d.querySelector('#sb-nmupd'); if (u) u.onclick = () => { closeModal(); updateStyle(res.id, name); }; return; }
      closeModal(); draft = null; S = Object.assign(S, res); delete S.ok; cueData = {key: pac(S.style), cues: S.cues, flags: S.flags, stats: S.stats}; drawAll(); toastOk('Style saved', `“${name}” is saved${scope === 'channel' ? ' and is the channel default' : ''}.`); try { Studio.refresh && Studio.refresh(true); } catch (e) { /* poll */ }
    };
    d.querySelector('#sb-nmok').onclick = go; d.querySelector('#sb-nmno').onclick = closeModal; d.querySelector('#sb-nm').onkeydown = e => { if (e.key === 'Enter') { e.preventDefault(); go(); } };
  });
}
async function updateStyle(id, name, confirmed) {
  const r = chosenRow(); id = id || (r && r.id); if (!id) return; flushNow();
  const res = await save({op: 'update', id, style: cur(), name, confirm: !!confirmed});
  if (res.need_confirm) { openModal(`<h2>Update this style?</h2><p>${esc(res.error)}</p><div class="sb-wact"><button class="vs-btn vs-btn--secondary" id="sb-upok" type="button">Update everywhere</button><button class="vs-btn vs-btn--ghost" id="sb-upno" type="button">Cancel</button></div>`, d => { d.querySelector('#sb-upok').onclick = () => { closeModal(); updateStyle(id, name, true); }; d.querySelector('#sb-upno').onclick = closeModal; }); return; }
  if (res.ok === false) { if (res.name_taken) toastErr(res.error); else toastErr(res.error); return; }
  draft = null; S = Object.assign(S, res); delete S.ok; cueData = {key: pac(S.style), cues: S.cues, flags: S.flags, stats: S.stats}; drawAll();
  const nt = $('#sb-savenote'); nt.textContent = `Updated${res.updated ? ` in ${plural(res.updated, 'other video')}` : ''}${res.kept ? `; ${plural(res.kept, 'video')} kept ${res.kept === 1 ? 'its' : 'their'} own edit` : ''}.`;
}
function flushNow() { if (draft) { clearTimeout(applyT); } }
async function choose(id) {
  if (!id || busyOp) return; busyOp = 'choose'; xf = {from: clone(cur()), t0: performance.now()}; flushNow(); draft = null;
  const r = await save({op: 'choose', id}); busyOp = ''; if (!alive()) return; if (r.ok === false) { toastErr(r.error); xf = null; return; }
  S = Object.assign(S, r); delete S.ok; cueData = null; hist = EK.history(60, stable(S.style)); drawAll(); gotoBeat(beatId || (S.beats[0] || {}).id || 0, true); try { Studio.refresh && Studio.refresh(true); } catch (e) { /* poll */ }
}
async function newFromScratch() { const d = {}; const r = await call({op: 'check_json', text: '{}'}); if (r.ok === false || !r.valid) { toastErr('Could not make a default style.'); return; } xf = {from: clone(cur()), t0: performance.now()}; setStyleAll(r.style); toastOk('New style started', 'It starts from the defaults. Press Save as new style to keep it.'); }
function pasteStyle() { setTab('json', true); const ta = $('#sb-json'); if (ta) { ta.select(); } }

// ------------------------------------------------------------------ all drawing
function syncAspect() { const s = $('#sb-asp'); if (s) { s.querySelectorAll('[role=radio]').forEach(o => o.setAttribute('aria-checked', o.dataset.value === aspect)); const i = ['16:9', '9:16'].indexOf(aspect); s.style.setProperty('--i', i); } queueDraw(); schedTrue(true); schedContrast(); overlapLater(); }
function drawAll() {
  if (!alive() || !S) return; drawRail(); drawBanners(); drawBeatSel(); drawChip(); drawWords(); drawStrip(); drawTransport(); drawStyleVals(); if (tab !== 'style' && tab !== 'json' || !$('#sb-panel').children.length) drawPanel(); queueDraw();
}
function showBody() {
  const sk = $('#sb-skel'); if (sk) sk.hidden = true; $('#sb-body').hidden = false; R.root.removeAttribute('data-loading');
}
const REVISION = {};
async function refreshState(force) {
  const r = await call({op: 'state', sig: force ? '' : (S && S.sig) || '', force: !!force}); if (!alive() || r.ok === false || r.same) return;
  if (draft && !force) { S.saved = r.saved; S.pending = r.pending; drawRail(); return; }
  const had = S && S.words && S.words.length; S = r; if (!draft) cueData = null; drawAll(); if (!hist) hist = EK.history(60, stable(S.style));
  if (!had && S.words.length) gotoBeat(beatId || (S.beats[0] || {}).id || 0);
}
async function load() {
  const r = await call({op: 'state'}); if (!alive()) return;
  if (r.ok === false || r.open === false) {
    if (r.offline || (r.error && !/Open or create/.test(r.error))) { const sk = $('#sb-skel'); sk.hidden = false; sk.innerHTML = `<p class="sb-note">${esc(r.error || 'The subtitles step could not be loaded.')} <button class="vs-btn vs-btn--secondary vs-btn--sm" id="sb-reload" type="button">Retry</button></p>`; $('#sb-reload').onclick = () => { sk.innerHTML = '<div class="vs-skel" style="width:60%;height:30px"></div>'; load(); }; }
    else { S = {open: false}; $('#sb-skel').hidden = true; $('#sb-closed').hidden = false; $('#sb-rail') && 0; $$('.sb-rail,.sb-main,.sb-side').forEach(x => x.hidden = true); }
    return;
  }
  S = r; hist = EK.history(60, stable(S.style)); showBody(); fontsReady = SR.ensureFonts(S.fonts, EK.fileURL).then(() => { if (alive()) queueDraw(); });
  drawAll(); drawPanel(); loadAudio(); if (S.beats.length) gotoBeat(S.beats[0].id); else { queueDraw(); } wireStage(); syncAspect(); runOverlaps(); schedContrast();
  const h = $('#sb-h1'); if (h && !document.activeElement || document.activeElement === document.body) { /* leave focus alone: the shell moves it */ }
}

// ------------------------------------------------------------------ keys
const HELP_KEYS = [['Space', 'Play or pause (Subtitles)'], ['Left / Right', 'Previous or next word (Subtitles)'], ['Alt Left / Alt Right', 'Nudge the selected word 10 ms while a word has focus (Subtitles)'], ['Enter', 'Edit the selected word (Subtitles)'], ['N', 'Next word that differs from the audio (Subtitles)'], ['B', 'Compare two styles (Subtitles)'], ['1 / 2', 'In Compare: keep A / make B the choice (Subtitles); else choose the style in row 1 to 9'], ['Ctrl Z', 'Undo the last style change (Subtitles)'], ['0', 'Reset the style to the saved one (Subtitles)'], ['G', 'Show or hide the safe-area guides (Subtitles)']];
function mountHelpKeys() { const dl = document.querySelector('#help-dlg .sh-rows'); if (!dl || dl.querySelector('[data-sb-key]')) return; HELP_KEYS.forEach(([k, d]) => { const r = document.createElement('div'); r.dataset.sbKey = '1'; r.innerHTML = `<dt>${esc(k)}</dt><dd>${esc(d)}</dd>`; dl.appendChild(r); }); }
function unmountHelpKeys() { document.querySelectorAll('[data-sb-key]').forEach(e => e.remove()); }
function keys(e) {
  if (!alive() || modal || !S || !S.open) return; const tg = e.target;
  if (e.key === 'z' && (e.ctrlKey || e.metaKey) && !e.shiftKey && !(tg && tg.closest && tg.closest('input[type=text],textarea'))) { const j = hist && hist.undoStep(); if (j != null) { e.preventDefault(); e.stopPropagation(); applyHist(j); } return; }
  if ((e.key === 'y' && (e.ctrlKey || e.metaKey)) || (e.key === 'Z' && (e.ctrlKey || e.metaKey) && e.shiftKey)) { const j = hist && hist.redoStep(); if (j != null) { e.preventDefault(); e.stopPropagation(); applyHist(j); } return; }
  if (e.altKey && (e.key === 'ArrowLeft' || e.key === 'ArrowRight') && tg && tg.closest && tg.closest('.sb-words')) { e.preventDefault(); e.stopPropagation(); nudge(e.key === 'ArrowLeft' ? -0.01 : 0.01); return; }
  if (tg && (tg.closest('input,textarea,select,[contenteditable=true]') || tg.isContentEditable)) return;
  if (e.ctrlKey || e.metaKey || e.altKey) return; if ([...document.querySelectorAll('.vs-layer [role=listbox]:not([hidden]), .vs-modal[open]')].some(x => x.getClientRects().length && !x.closest('#sb-list') && !x.closest('#sb-words'))) return;
  const k = e.key;
  if (k === ' ' && !(tg && tg.closest('button,[role=radio],[role=tab],[role=option]') && !tg.closest('#sb-words'))) { e.preventDefault(); e.stopPropagation(); if (!$('#sb-play').disabled) setPlaying(!playing); }
  else if (k === 'ArrowRight' || k === 'ArrowLeft') { if (tg && tg.closest('[role=radio],[role=tab],.vs-select,#sb-list,#sb-wave')) return; e.preventDefault(); e.stopPropagation(); stepWord(k === 'ArrowRight' ? 1 : -1); }
  else if (k === 'Enter' && tg && tg.closest('.sb-words') && selW >= 0) { e.preventDefault(); e.stopPropagation(); openWordEdit(selW); }
  else if (k.toLowerCase() === 'b') { e.preventDefault(); e.stopPropagation(); const bt = $('#sb-cmp'); if (!bt.disabled) setCompare(!cmp); }
  else if (cmp && k === '1') { e.preventDefault(); e.stopPropagation(); setCompare(false); } else if (cmp && k === '2') { e.preventDefault(); e.stopPropagation(); makeB(); }
  else if (/^[1-9]$/.test(k)) { const r = S.saved[+k - 1]; if (r) { e.preventDefault(); e.stopPropagation(); choose(r.id); } }
  else if (k === '0') { e.preventDefault(); e.stopPropagation(); resetStyle(); } else if (k.toLowerCase() === 'n') { e.preventDefault(); e.stopPropagation(); nextAmber(); } else if (k.toLowerCase() === 'g') { guides = !guides; queueDraw(); }
}
function applyHist(j) { draft = JSON.parse(j); jsonDirty = false; queueDraw(); drawChip(); drawJson(true); drawStyleVals(); drawPanel(); drawFlagsLater(); schedApply(); schedTrue(true); schedContrast(); if (pac(draft) !== (cueData ? cueData.key : pac(S.style))) reqCues(); }
function resetStyle() { const r = chosenRow(); const base = r ? r.data : S.style; if (stable(base) === stable(cur())) return; setStyleAll(clone(base)); }
function stepWord(d) {
  const L = cues(); let ci = curCueIdx(), ws = wordsOfCue(ci); if (!ws.length) return; let i = ws.indexOf(selW); let g = i < 0 ? ws[0] : ws[i] + d;
  if (g < ws[0] || g > ws[ws.length - 1]) { const nc = ci + d; if (nc < 0 || nc >= L.length) return; ws = wordsOfCue(nc); g = d > 0 ? ws[0] : ws[ws.length - 1]; }
  const w = S.words[g]; if (!w) return; selW = g; seek(w[1] + cur().shift + 0.03); drawWords(); const b = $(`.sb-wd[data-g="${g}"]`); if (b) b.focus({preventScroll: true});
}

// ------------------------------------------------------------------ wire
function wire(layer) {
  document.querySelectorAll('.sb-over,.sb-wedit').forEach(e => e.remove());
  R = {root: layer.querySelector('#sb') || layer}; const unscroll = () => { if (layer.scrollTop) layer.scrollTop = 0; if (R.root.scrollTop) R.root.scrollTop = 0; }; layer.addEventListener('scroll', unscroll); R.root.addEventListener('scroll', unscroll);        // a focus()/fill() must never scroll the layer itself (R1): only columns scroll
 S = null; draft = null; hist = null; cueData = null; cmp = null; wedit = null; modal = null; docsF = null; t = 0; beatId = 0; selW = -1; playing = false; au = null; aud = null; bg = null; contrastRes = null; overlapRes = null; xf = null; jsonRes = null; jsonDirty = false;
  const rail = $('#sb-list');
  rail.addEventListener('click', e => { const r = e.target.closest('.sb-row'); if (r) choose(r.dataset.id); });
  rail.addEventListener('keydown', e => { const rows = $$('.sb-row', rail), i = rows.indexOf(document.activeElement.closest('.sb-row')); if (e.key === 'Enter' || e.key === ' ') { const r = e.target.closest('.sb-row'); if (r) { e.preventDefault(); choose(r.dataset.id); } } else if ((e.key === 'ArrowDown' || e.key === 'ArrowUp') && i >= 0) { e.preventDefault(); const n = rows[(i + (e.key === 'ArrowDown' ? 1 : rows.length - 1)) % rows.length]; rows.forEach(r => r.tabIndex = -1); n.tabIndex = 0; n.focus({preventScroll: true}); } });
  $('#sb-new').onclick = newFromScratch; $('#sb-pastej').onclick = pasteStyle;
  $('#sb-savenew').onclick = () => saveNewDialog('');
  $('#sb-update').onclick = () => updateStyle();
  $('#sb-adv').onclick = () => Studio.openInspector && Studio.openInspector('subtitle_style', {}, {});
  $('#sb-cmp').onclick = () => setCompare(!cmp);
  $('#sb-closed-go').onclick = () => Studio.go('video', 'script');
  $('#sb-tablist').addEventListener('click', e => { const b = e.target.closest('.sb-tab'); if (b) setTab(b.dataset.tab); });
  $('#sb-tablist').addEventListener('keydown', e => { const ts = $$('.sb-tab'), i = ts.indexOf(document.activeElement); if (i < 0) return; const d = { ArrowRight: 1, ArrowLeft: -1 }[e.key]; if (!d) return; e.preventDefault(); const n = ts[(i + d + ts.length) % ts.length]; setTab(n.dataset.tab); n.focus({preventScroll: true}); });
  $('#sb-play').onclick = () => setPlaying(!playing);
  $('#sb-asp').addEventListener('vs:change', e => { aspect = e.detail.value; syncAspect(); }); $('#sb-zoom').addEventListener('vs:change', e => { zoom = e.detail.value; queueDraw(); });
  const wv = $('#sb-wave'); const wpos = e => { const r = wv.getBoundingClientRect(); return clamp((e.clientX - r.left) / r.width, 0, 1); }; let sd = false;
  wv.onpointerdown = e => { if (wv.classList.contains('is-empty')) return; sd = true; wv.setPointerCapture(e.pointerId); seek(wpos(e) * total()); }; wv.onpointermove = e => { if (sd) seek(wpos(e) * total()); }; wv.onpointerup = () => { sd = false; };
  wv.onkeydown = e => { const d = { ArrowRight: 1, ArrowLeft: -1 }[e.key]; if (d && !e.altKey) { e.preventDefault(); e.stopPropagation(); seek(t + d * (e.shiftKey ? 5 : 1)); } else if (e.key === 'Home') { e.preventDefault(); seek(0); } else if (e.key === 'End') { e.preventDefault(); seek(total()); } };
  $('#sb-words').addEventListener('click', e => { const b = e.target.closest('.sb-wd'); if (!b) return; const g = +b.dataset.g; if (g === selW && e.detail === 1 && b === document.activeElement && b.dataset.sel === '1') { openWordEdit(g); return; } selW = g; const w = S.words[g]; seek(w[1] + cur().shift + 0.03); drawWords(); const nb = $(`.sb-wd[data-g="${g}"]`); if (nb) { nb.focus({preventScroll: true}); nb.dataset.sel = '1'; } });
  $('#sb-words').addEventListener('dblclick', e => { const b = e.target.closest('.sb-wd'); if (b) openWordEdit(+b.dataset.g); });
  $('#sb-strip').addEventListener('click', e => { const s = e.target.closest('.sb-seg'); if (s) { const c = cues()[+s.dataset.i]; seek(c[0] + cur().shift + 0.05); } });
  $('#sb-banners').addEventListener('click', () => { });
  if (window.ResizeObserver) { const ro = new ResizeObserver(() => { if (alive() && S && S.open) { queueDraw(); drawTransport(); } }); ro.observe($('#sb-stagew')); ro.observe($('#sb-wave')); __mine.push(() => ro.disconnect()); }
  const why = document.createElement('span'); why.id = 'sb-why'; why.className = 'vs-sr'; why.textContent = 'This control is unavailable right now. Its tooltip says why.'; R.root.appendChild(why);
  mountHelpKeys();
  const lv = () => { if (!alive() || (Studio.view && Studio.view().step !== 'subtitles')) { unmountHelpKeys(); closeModal(); closeWordEdit(); if (au) { try { au.pause(); } catch (e) { /* gone */ } } playing = false; document.removeEventListener('studio:view', lv); } };
  document.addEventListener('studio:view', lv); __mine.push(() => document.removeEventListener('studio:view', lv));
  VS.init(R.root); load();
}
async function poll() { if (!alive() || polling || document.hidden || !S || !S.open || draft || busyOp || !online() || playing || wedit || modal) return; polling = true; try { await refreshState(false); } finally { polling = false; } }
on(window, 'keydown', keys, true);
on(window, 'beforeunload', e => { if (draft && alive()) { e.preventDefault(); e.returnValue = ''; } });
if (Studio.conn) { Studio.conn.every('subtitles', poll, 4000, 4000); Studio.conn.on(() => { if (alive() && S && S.open) { drawChip(); drawTransport(); $$('[data-need-server]').forEach(b => { if (!online()) { b.disabled = true; b.setAttribute('data-vs-tip', NEEDS); } else if (b.getAttribute('data-vs-tip') === NEEDS) { b.disabled = false; b.removeAttribute('data-vs-tip'); } }); if (online()) schedTrue(false); } }); }
// test / parity hook: the canvas renderer at exactly W x H device pixels on the dark card, no picture, no DOM (compared with the libass frame in tests/playwright_subtitles.py)
function paintTo(W, H, style, tm, asp) {
  const v = (asp || aspect) === '9:16', Wl = v ? 1080 : 1920, Hl = v ? 1920 : 1080, cv = document.createElement('canvas'); cv.width = W; cv.height = H; const ctx = cv.getContext('2d'), k = W / Wl;
  ctx.fillStyle = '#171614'; ctx.fillRect(0, 0, W, H); ctx.scale(k, k);
  const ci = (() => { const L = cues(), sh = style.shift; let best = -1; for (let i = 0; i < L.length; i++) if (L[i][0] + sh <= tm) best = i; else break; return best; })(), cue = ci >= 0 ? cues()[ci] : null;
  const g = cue ? SR.paint(ctx, Wl, Hl, {st: style, cue, words: S.words, t: tm, fonts: S.fonts, alpha: 1, k}) : null; return {url: cv.toDataURL('image/png'), rect: g && g.rect};
}
Studio.subtitlesStep = {html, wire, _paintTo: paintTo, _state: () => S, _draft: () => draft, _cur: cur, _t: () => t, _paint: paintStage, _set: setStyle, _seek: seek, _goto: gotoBeat, _flush: flushApply, _cues: cues};
