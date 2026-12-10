// Review step (IA v3.1, build session 15). Drawn into the frame's page layer for step "review": shell.js asks Studio.reviewStep.html() and calls .wire(layer).
// State lives on the server (review_api.py: decisions in review_state.json, checks in ai_report.json). This file draws it, keeps nothing the user typed except an open flag note, paints the caption on the
// beat's picture with SubRender (subtitle_render.js, the Subtitles step's renderer) and plays the whole video in the browser (beat pictures + the combined narration + captions, no render needed).
// Every server call goes through Studio.guard('review', ...) (B2). Page keys: A approve, F flag, J/K previous/next beat, Space play the beat, W watch the whole video.
(window.__off = window.__off || {})['review'] && window.__off['review'].forEach(f => f());
const __mine = window.__off['review'] = [];
const on = (t, ev, fn, o) => { t.addEventListener(ev, fn, o); __mine.push(() => t.removeEventListener(ev, fn, o)); };
const Studio = window.Studio = window.Studio || {}, VS = window.VS, EK = window.EditorKit, SR = window.SubRender;
const U = () => Studio.ui;
const esc = EK.esc;
const info = (t, d) => VS.infoBtn(t, d).replace('<button ', '<button data-vs-offline-ok ');
const online = () => !(Studio.conn && Studio.conn.state !== 'connected');
const NEEDS = 'Needs the server';
const plural = (n, a, b) => `${n} ${n === 1 ? a : (b || a + 's')}`;
const $ = (s, r) => (r || R.root).querySelector(s), $$ = (s, r) => [...(r || R.root).querySelectorAll(s)];
const fmt = t => { if (t == null || !isFinite(t)) return '–'; t = Math.max(0, t); const m = Math.floor(t / 60), s = Math.floor(t - m * 60); return `${m}:${String(s).padStart(2, '0')}`; };
const hhmm = EK.hhmm;
const GLYPH = {approved: 'reviewed', flagged: 'flagged', blocked: 'blocked', changed: 'stale', notes: 'info', todo: 'unreviewed'};
const WORD = {approved: 'approved', flagged: 'flagged', blocked: 'blocked', changed: 'changed since approval', notes: 'has notes', todo: 'not reviewed yet'};
const FILTERS = [['all', 'All'], ['notes', 'Notes'], ['flags', 'Flags'], ['todo', 'To do'], ['changed', 'Changed']];
const FIXES = {scenes: 'Scenes', voice: 'Voice', subtitles: 'Subtitles'};

let S = null, R = null, cur = 0, filter = 'all', det = {}, pd = null, pdSig = '', pdBusy = false, au = null, aud = null, playing = false, raf = 0, bgImg = null, bgPath = '', polling = false, lastSaveT = 0, busy = 0, fontsReady = null;
let flagOpen = false, flagReason = '', modal = null, undoT = 0, undoHtml = '', undoWire = null, undoBeat = null, W = null, packetBusy = false, expanded = false, loadErr = '';
const alive = () => !!(R && R.root.isConnected);
const ic = (n, s) => VS.icon(n, s || 16);

async function call(a) {
  try {
    const r = await Promise.race([(window.Studio && Studio.guard ? Studio.guard('review', x => server.act(x), a) : server.act(a)), new Promise((_, rej) => setTimeout(() => rej(new Error('timeout')), 30000))]);
    if (!r || typeof r !== 'object') throw new Error('not delivered');
    Studio.ok && Studio.ok('review'); return r;
  } catch (e) { Studio.fail && Studio.fail('review'); return {ok: false, error: 'The server did not answer. Nothing was changed.', offline: true}; }
}
const save = async a => {
  Studio.save && Studio.save('saving'); busy++; const r = await call(a); busy--;
  if (r.ok === false && !r.need_flag && !r.need_confirm && !r.blocked && !r.changed && r.field == null) Studio.save && Studio.save('error', () => save(a), (r.error || '').replace(/^Not saved:\s*/i, '').slice(0, 80)); else Studio.save && Studio.save('saved');
  return r;
};
const toast = (kind, title, text, key) => Studio.toast && Studio.toast({kind, title, text: text || '', key});
let opn = 0;                                                                         // decisions are a chain (write, read back, move on): the page is marked busy for all of it, so Studio.idle() and the tests see the real end
const wrapOp = fn => async (...a) => { opn++; if (R) R.root.setAttribute('aria-busy', 'true'); try { return await fn(...a); } finally { opn--; if (!opn && R) R.root.removeAttribute('aria-busy'); } };
const frameRefresh = () => { try { Studio.refresh && Studio.refresh(true); } catch (e) { /* the frame polls too */ } };

// ------------------------------------------------------------------ helpers over the state
const beatOf = id => S && S.beats.find(b => b.id === id);
const idx = id => S ? S.beats.findIndex(b => b.id === id) : -1;
const shownState = b => b.state === 'flagged' ? 'flagged' : b.n_blockers ? 'blocked' : b.state === 'approved' ? 'approved' : b.state === 'changed' ? 'changed' : b.n_notes ? 'notes' : 'todo';
const inFilter = (b, f) => f === 'all' || (f === 'notes' && (b.n_notes || b.n_blockers)) || (f === 'flags' && b.state === 'flagged') || (f === 'todo' && b.state !== 'approved') || (f === 'changed' && b.state === 'changed');
const visible = () => S ? S.beats.filter(b => inFilter(b, filter)) : [];
const fcount = f => S ? S.beats.filter(b => inFilter(b, f)).length : 0;
const titleOf = b => { const w = (b.title || '').split(/\s+/).slice(0, 9).join(' '); return w + (b.title && b.title.split(/\s+/).length > 9 ? '…' : ''); };

// ------------------------------------------------------------------ markup
function html() {
  return `<div class="rv" id="rv" data-loading="1">
  <aside class="rv-rail col" id="rv-rail" aria-label="Checks and beats">
    <div class="rv-card" id="rv-card"></div>
    <div class="rv-sticky"><div class="rv-bh"><span class="vs-cap">Beats${info('Every beat of the video, in order. The glyph and the word say whether it is approved, flagged, blocked, changed since you approved it, or still to do. The line under the title is the flag, blocker or first note.', 'step-review')}</span><span class="rv-cnt vs-num" id="rv-cnt" aria-live="polite"></span></div>
    <div class="rv-filt" id="rv-filt" role="radiogroup" aria-label="Show beats"></div></div>
    <div class="rv-list" id="rv-list" role="listbox" aria-label="Beats" tabindex="-1"></div>
  </aside>
  <main class="rv-main col" id="rv-main" aria-label="Review">
    <div class="rv-skel" id="rv-skel" aria-hidden="true"><div class="vs-skel" style="width:30%;height:14px"></div><div class="vs-skel" style="width:60%;height:34px"></div><div class="vs-skel" style="width:100%;height:240px"></div></div>
    <div class="rv-closed" id="rv-closed" hidden><h1 class="rv-h1">Review</h1><p>There is no video to review yet. Create one on the Script step.</p><button class="vs-btn vs-btn--secondary" id="rv-closed-go" type="button" data-vs-offline-ok>Go to Script</button></div>
    <div class="rv-body" id="rv-body" hidden>
      <div class="rv-banners" id="rv-banners"></div>
      <div class="rv-eyeb"><div class="rv-hd"><span class="vs-cap" id="rv-step"></span><h1 class="rv-h1" id="rv-h1" tabindex="-1"></h1></div>
        <button class="vs-btn vs-btn--ghost vs-btn--sm" id="rv-play" type="button" data-vs-offline-ok>${ic('play', 14)}<span id="rv-playl">Play the beat</span><kbd>Space</kbd></button></div>
      <div class="rv-stagew" id="rv-stagew"><div class="rv-stage" id="rv-stage"><img class="rv-pic" id="rv-pic" alt="" hidden><video class="rv-vid" id="rv-vid" muted playsinline hidden></video><canvas class="rv-cv" id="rv-cv" role="img" aria-label="The caption on this beat's picture"></canvas>
        <span class="rv-chip" id="rv-chip"></span><span class="rv-nocap" id="rv-nocap" hidden>No caption on this beat</span><span class="rv-nopic" id="rv-nopic" hidden></span></div></div>
      <div class="rv-text" id="rv-text"></div>
      <div class="rv-finds" id="rv-finds" aria-live="polite"></div>
    </div>
  </main>
  <aside class="rv-side col" id="rv-side" aria-label="Your decision">
    <div class="rv-dec" id="rv-dec"></div>
    <div class="rv-flagbox" id="rv-flagbox" hidden></div>
    <div class="rv-chk" id="rv-chk"></div>
  </aside>
  <span class="vs-sr" id="rv-why">This control is unavailable right now. Its tooltip says why.</span>
  <div class="vs-sr" id="rv-live" role="status" aria-live="polite"></div>
</div>`;
}

// ------------------------------------------------------------------ the checks card (left, top)
function drawCard() {
  const el = $('#rv-card'); if (!el || !S || !S.panel) return; const p = S.panel, c = S.counts;
  const failed = p.failed && p.failed.length, bl = c.blocked_beats;
  const ran = p.ran_at ? `${plural(c.n, 'beat')} in ${(p.secs || 0) < 1 ? 'under 1 s' : Math.round(p.secs) + ' s'}` : '';
  el.innerHTML = `<div class="rv-card__h"><span class="rv-card__t">${ic('check', 16)}<b>Checks ran first</b></span>${info('These checks need no AI and no key: licence and source, labels, audio against the script, subtitle fit, picture size and timing. Picture against text needs a chat AI: you copy a packet and paste its answer (optional). Each line says what it found; the Why? on a note names the rule.', 'step-review')}</div>
    <p class="rv-card__s">${failed ? `${plural(p.failed.length, 'check')} could not run. You can still review by hand.` : `Licence and source, labels, audio sync, subtitle fit, picture quality. ${esc(ran)}.`}</p>
    <div class="rv-card__c"><span class="rv-pill" data-k="${c.notes ? 'note' : 'ok'}">${plural(c.notes, 'note')}</span><span class="rv-pill" data-k="${bl ? 'bad' : 'ok'}">${plural(bl, 'blocker')}</span><span class="rv-sp"></span>
      <button class="vs-btn vs-btn--ghost vs-btn--sm" id="rv-rerun" type="button" data-need-server>${ic('retry', 14)}<span>Re-run</span></button></div>
    <button class="rv-disc" id="rv-disc" type="button" aria-expanded="${expanded}" aria-controls="rv-rows"><span class="rv-chev">${ic('chevron', 14)}</span><span>${expanded ? 'Hide the details' : 'What each check found'}</span></button>
    <div class="rv-rows" id="rv-rows" ${expanded ? '' : 'hidden'}>${p.rows.map(r => `<div class="rv-prow" data-k="${r.state}"><span class="rv-prow__g">${ic({ok: 'reviewed', notes: 'info', blockers: 'blocked', failed: 'stale', off: 'unreviewed', manual: 'unreviewed'}[r.state] || 'unreviewed', 14)}</span><span class="rv-prow__t"><b>${esc(r.label)}</b><small>${esc(r.summary)}</small></span></div>`).join('')}
      <div class="rv-pacts"><button class="vs-btn vs-btn--secondary vs-btn--sm" id="rv-packet" type="button" data-need-server>${ic('copy', 14)}<span>Copy review packet</span></button>${info('Picture against text needs a chat AI. Copy the packet, paste it into a chat, attach the pictures it names, then paste the JSON answer back with the next button. Anything that is not exactly the list the packet asks for is refused.', 'review-packet')}<button class="vs-btn vs-btn--ghost vs-btn--sm" id="rv-pastebtn" type="button" data-vs-offline-ok>Paste the AI's answer</button></div>
      ${S.chat ? `<p class="rv-note">${S.chat.n ? plural(S.chat.n, 'note') + ' pasted at ' + esc(hhmm(S.chat.at)) : 'An answer with no problems was pasted at ' + esc(hhmm(S.chat.at))}${S.chat.stale ? `, ${S.chat.stale} out of date` : ''}. <button class="rv-link" id="rv-chatclear" type="button" data-need-server>Remove</button></p>` : ''}
      <button class="rv-link" id="rv-export" type="button" data-need-server>Download the review as Markdown</button>
      <button class="rv-link" id="rv-settings" type="button" data-vs-offline-ok data-vs-tip="Which checks block, and what resets an approval">Review settings…</button></div>`;
  $('#rv-rerun').onclick = rerun; $('#rv-disc').onclick = () => { expanded = !expanded; drawCard(); applyOnline(); };
  const pk = $('#rv-packet'); if (pk) { pk.onclick = copyPacket; $('#rv-pastebtn').onclick = openPaste; const cc = $('#rv-chatclear'); if (cc) cc.onclick = clearChat; $('#rv-export').onclick = exportMd; $('#rv-settings').onclick = () => Studio.openInspector && Studio.openInspector('review', {}, {opener: $('#rv-settings')}); }
  applyOnline();
}
async function rerun() {
  const b = $('#rv-rerun'); VS.busy && VS.busy(b, true); const r = await call({op: 'rerun'}); VS.busy && VS.busy(b, false); if (!alive()) return;
  if (r.ok === false) { toast('error', 'Checks did not run', r.error || '', 'rv-rerun'); return; } await refreshState(true); live(r.failed && r.failed.length ? `${plural(r.failed.length, 'check')} could not run.` : 'Checks ran again.');
}
function paintUndo() { const u = $('#rv-undo'); if (!u) return; u.hidden = !undoHtml; u.innerHTML = undoHtml; if (undoHtml && undoWire) undoWire(u); }
function setUndo(html, wire, beat, ms) { undoHtml = html; undoWire = wire; undoBeat = beat == null ? null : beat; clearTimeout(undoT); undoT = setTimeout(() => { undoHtml = ''; undoWire = null; paintUndo(); }, ms || 12000); paintUndo(); }
const live = t => { const e = $('#rv-live'); if (e) { e.textContent = ''; setTimeout(() => { if (e) e.textContent = t; }, 30); } };

// ------------------------------------------------------------------ the beat list (left)
function rowHtml(b) {
  const st = shownState(b), sel = b.id === cur;
  return `<div class="rv-row${sel ? ' is-cur' : ''}" role="option" id="rv-r${b.id}" data-id="${b.id}" data-st="${st}" aria-selected="${sel}" tabindex="${sel ? 0 : -1}" aria-label="Beat ${b.id}: ${esc(titleOf(b))}. ${WORD[st]}${b.line ? '. ' + esc(b.line) : ''}">
    <span class="rv-n vs-num">${b.id}</span><span class="rv-g" aria-hidden="true">${ic(GLYPH[st], 16)}</span><span class="rv-t"><b>${esc(titleOf(b))}</b>${b.line ? `<small>${esc(b.line)}</small>` : ''}</span></div>`;
}
function drawFilters() {
  const el = $('#rv-filt'); if (!el || !S) return;
  el.innerHTML = FILTERS.filter(([k]) => k !== 'changed' || fcount('changed') || filter === 'changed').map(([k, l]) => `<button class="rv-f${filter === k ? ' is-on' : ''}" type="button" role="radio" aria-checked="${filter === k}" data-f="${k}" data-vs-offline-ok>${l} <span class="vs-num">${fcount(k)}</span></button>`).join('');
  $('#rv-cnt').textContent = `${S.counts.approved} of ${S.counts.n} approved`;
}
let listSig = '';
function drawList(keepScroll) {
  const el = $('#rv-list'); if (!el || !S) return; const vs = visible();
  const sig = filter + '|' + cur + '|' + vs.map(b => b.id + b.state + b.n_notes + b.n_blockers + b.line).join(',');
  if (sig === listSig) return; listSig = sig;
  if (!vs.length) { el.innerHTML = `<p class="rv-empty">${filter === 'all' ? 'No beats yet.' : 'No beat matches this filter.'}</p>`; return; }
  const rail = $('#rv-rail'), top = rail.scrollTop; el.innerHTML = vs.map(rowHtml).join(''); rail.scrollTop = keepScroll === false ? Math.min(top, el.offsetTop) : top;
}
function ensureVisible() { const r = $('#rv-r' + cur), rail = $('#rv-rail'); if (!r || !rail) return; const a = r.getBoundingClientRect(), b = rail.getBoundingClientRect(), sh = $('.rv-sticky').getBoundingClientRect().height; if (a.top < b.top + sh) rail.scrollTop = rail.scrollTop - (b.top + sh - a.top) - 4; else if (a.bottom > b.bottom) rail.scrollTop = rail.scrollTop + a.bottom - b.bottom + 4; }          // the sticky filter bar covers the top of the rail: scroll the row clear of it
function patchRow(id) { const b = beatOf(id), e = $('#rv-r' + id); if (!b || !e) return; if (!inFilter(b, filter)) { listSig = ''; drawList(); return; } const t = document.createElement('div'); t.innerHTML = rowHtml(b); e.replaceWith(t.firstElementChild); listSig = ''; }

// ------------------------------------------------------------------ one beat (centre)
async function loadBeat(id) {
  const b = beatOf(id); if (!b) return null; const k = id + ':' + b.key; if (det[k]) return det[k];
  const r = await call({op: 'beat', beat: id}); if (!alive() || r.ok === false) { loadErr = r.error || 'The beat could not be loaded.'; return null; }
  det = Object.assign({}, det); det[k] = r; const ks = Object.keys(det); if (ks.length > 40) delete det[ks[0]]; return r;
}
async function select(id, o) {
  o = o || {}; if (!beatOf(id)) return; stopPlay(); closeFlag(true); const changed = id !== cur; if (changed && undoBeat != null && undoBeat !== id) { undoHtml = ''; undoBeat = null; } cur = id; listSig = ''; drawList(); ensureVisible(); drawDecision(); drawFinds(true);
  const d = await loadBeat(id); if (!alive() || cur !== id) return; drawBeat(d); drawFinds(false); drawDecision(); if (changed && !o.quiet) saveLast(id);
  const nx = S.beats[Math.min(S.beats.length - 1, idx(id) + 1)]; if (nx && nx.id !== id) loadBeat(nx.id);
}
let lastT = 0; function saveLast(id) { clearTimeout(lastT); lastT = setTimeout(() => { if (alive() && online()) call({op: 'last', beat: id}); }, 700); }
function drawBeat(d) {
  const b = beatOf(cur); if (!b) return; $('#rv-step').textContent = `Step 6 of 8 · Beat ${idx(cur) + 1} of ${S.beats.length}`; $('#rv-h1').textContent = titleOf(b) || `Beat ${b.id}`;
  const stage = $('#rv-stage'), pic = $('#rv-pic'), vid = $('#rv-vid'), np = $('#rv-nopic'); stage.dataset.aspect = S.aspect; $('#rv-text').innerHTML = `<p>${esc(b.title && d ? d.text : (d ? d.text : b.title))}</p><small>${fmt(b.start)} to ${fmt(b.end)}${b.end != null && b.start != null ? ` · ${(b.end - b.start).toFixed(1)} s` : ' · no audio yet'} · paragraph ${b.paragraph}</small>`;
  $('#rv-chip').textContent = d ? d.chip.text : ''; $('#rv-chip').hidden = !d;
  pic.hidden = true; vid.hidden = true; np.hidden = true; vid.removeAttribute('src');
  const p = d && d.pic && d.pic.path; if (p) { pic.onerror = () => { pic.hidden = true; np.hidden = false; np.textContent = 'The picture could not be loaded.'; }; pic.src = EK.fileURL(p) + '?v=' + (d.key || ''); pic.hidden = false; bgImg = pic; } else { bgImg = null; np.hidden = false; np.textContent = d && d.chip && d.chip.word === 'no visual' ? 'No visual on this beat yet' : d ? 'No preview for this beat' : 'Loading…'; }
  sizeStage(); paintCap(null);
}
function sizeStage() {
  const w = $('#rv-stagew'), st = $('#rv-stage'); if (!w || !st) return; const v = S && S.aspect === '9:16', cw = Math.max(200, w.clientWidth - 2), mh = Math.max(200, $('#rv-main').clientHeight - 300);
  let Wd = cw, H = v ? Wd * 16 / 9 : Wd * 9 / 16; if (H > mh) { H = mh; Wd = v ? H * 9 / 16 : H * 16 / 9; } st.style.width = Math.round(Wd) + 'px'; st.style.height = Math.round(H) + 'px';
}
function capTime(b) {
  if (!pd || !pd.cues.length || b.start == null) return null; const sh = pd.style.shift || 0, ref = b.start + 0.8;
  let c = pd.cues.find(q => q[0] + sh <= ref && ref < q[1] + sh); if (!c) c = pd.cues.find(q => q[0] + sh >= b.start - 0.05 && q[0] + sh < (b.end == null ? 1e9 : b.end)); return c ? (c[0] + c[1]) / 2 + sh : null;
}
function paintCap(t, target) {                                                       // the caption on the main stage (t = a time, or null = the still preview of this beat)
  const T = target || {cv: $('#rv-cv'), stage: $('#rv-stage'), nocap: $('#rv-nocap'), asp: S && S.aspect}; if (!T.cv || !pd) { if (T.nocap) T.nocap.hidden = true; return; }
  const b = beatOf(cur); const tm = t == null ? (b ? capTime(b) : null) : t; const v = T.asp === '9:16', Wl = v ? 1080 : 1920, Hl = v ? 1920 : 1080, r = T.stage.getBoundingClientRect(), dpr = window.devicePixelRatio || 1;
  if (T.cv.width !== Math.round(r.width * dpr) || T.cv.height !== Math.round(r.height * dpr)) { T.cv.width = Math.round(r.width * dpr); T.cv.height = Math.round(r.height * dpr); }
  const ctx = T.cv.getContext('2d'), k = r.width * dpr / Wl; ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.clearRect(0, 0, T.cv.width, T.cv.height); ctx.setTransform(k, 0, 0, k, 0, 0);
  const sh = pd.style.shift || 0; let ci = -1; if (tm != null) for (let i = 0; i < pd.cues.length; i++) { if (pd.cues[i][0] + sh <= tm) ci = i; else break; } const live = ci >= 0 && tm < pd.cues[ci][1] + sh;
  if (T.nocap) T.nocap.hidden = !!live || !pd.cues.length || t != null; T.cv.dataset.cue = live ? String(ci) : '';
  if (live) SR.paint(ctx, Wl, Hl, {st: pd.style, cue: pd.cues[ci], words: pd.words, t: tm, fonts: pd.fonts, alpha: 1, k});
}
async function loadPlayer(force) {
  if (pdBusy) return; pdBusy = true; try { const r = await call({op: 'player'}); if (!alive() || r.ok === false) return; pd = r; pdSig = r.psig; aud = r.audio; fontsReady = SR.ensureFonts(r.fonts, EK.fileURL).then(() => { if (alive()) paintCap(null); }); paintCap(null); drawChrome(); } finally { pdBusy = false; }
}
function drawFinds(loading) {
  const el = $('#rv-finds'); if (!el) return; const b = beatOf(cur), d = b && det[cur + ':' + b.key]; if (!b) { el.innerHTML = ''; return; }
  if (!d) { el.innerHTML = loading ? '<div class="vs-skel" style="height:64px"></div>' : `<p class="rv-note">${esc(loadErr || 'This beat could not be loaded.')} <button class="vs-btn vs-btn--secondary vs-btn--sm" id="rv-bretry" type="button">Retry</button></p>`; const r = $('#rv-bretry'); if (r) r.onclick = () => { loadErr = ''; select(cur, {quiet: true}); }; return; }
  const fs = d.findings, out = [];
  if (d.flag) out.push(`<div class="rv-find" data-k="flag"><div class="rv-find__h"><span class="rv-find__g">${ic('flagged', 16)}</span><b>${d.flag_changed ? 'Flagged, then changed' : 'Flagged'}</b><span class="rv-find__tag">${esc((S.reasons.find(r => r[0] === d.flag.reason) || [0, ''])[1])}</span></div>${d.flag.note ? `<p>${esc(d.flag.note)}</p>` : ''}
    <div class="rv-find__a">${d.flag_changed ? '<span class="rv-note">The beat changed after you flagged it. Look at it again, then close the flag.</span>' : ''}<button class="vs-btn vs-btn--secondary vs-btn--sm" id="rv-closeflag" type="button" data-need-server>Close the flag (fixed)</button>${fixBtn(d.flag.reason === 'timing' ? 'voice' : d.flag.reason === 'subtitle' ? 'subtitles' : d.flag.reason === 'other' ? '' : 'scenes')}</div></div>`);
  fs.forEach((f, i) => out.push(`<div class="rv-find" data-k="${f.sev}"><div class="rv-find__h"><span class="rv-find__g">${ic(f.sev === 'blocker' ? 'blocked' : 'info', 16)}</span><b>${f.sev === 'blocker' ? 'Blocker' : f.src === 'chat' ? 'Chat AI note' : 'Note'}</b><span class="rv-find__tag">${esc(f.code === 'picture' ? 'picture vs narration' : (f.label || f.code))}</span></div>
    <p>${esc(f.title)}</p>${f.detail ? `<p class="rv-find__d">${esc(f.detail)}</p>` : ''}
    <div class="rv-find__a"><button class="rv-link" type="button" data-why="${i}" aria-expanded="false">Why?</button>${fixBtn(f.fix)}${f.sev === 'blocker' ? '<button class="vs-btn vs-btn--ghost vs-btn--sm" type="button" data-ovr data-need-server>Continue anyway…</button>' : ''}</div><p class="rv-find__w" id="rv-w${i}" hidden>${esc(f.why)}</p></div>`));
  if (!out.length) out.push(`<div class="rv-find" data-k="ok"><div class="rv-find__h"><span class="rv-find__g">${ic('reviewed', 16)}</span><b>Checks found nothing on this beat</b></div><p class="rv-find__d">${S.counts.n ? 'Look at the picture and listen to the beat, then approve it.' : ''}</p></div>`);
  el.innerHTML = out.join('');
  $$('[data-why]', el).forEach(b2 => b2.onclick = () => { const w = $('#rv-w' + b2.dataset.why), open = w.hidden; w.hidden = !open; b2.setAttribute('aria-expanded', String(open)); });
  $$('[data-fix]', el).forEach(b2 => b2.onclick = () => goFix(b2.dataset.fix)); $$('[data-ovr]', el).forEach(b2 => b2.onclick = () => openOverride()); const cf = $('#rv-closeflag'); if (cf) cf.onclick = () => closeFlagServer(d.flag.id); applyOnline();
}
const fixBtn = w => FIXES[w] ? `<button class="vs-btn vs-btn--ghost vs-btn--sm" type="button" data-fix="${w}" data-vs-offline-ok>Open ${FIXES[w]} at this beat</button>` : '';

// ------------------------------------------------------------------ the decision (right)
function drawDecision() {
  const el = $('#rv-dec'); if (!el || !S) return; const b = beatOf(cur); if (!b) { el.innerHTML = ''; return; }
  const d = det[cur + ':' + b.key], blocked = b.n_blockers > 0, appr = b.state === 'approved', flagged = b.state === 'flagged', off = !online();
  const why = off ? NEEDS : blocked ? `Fix this first: ${(d && d.findings.find(f => f.sev === 'blocker') || {title: 'a blocker on this beat'}).title}` : '';
  const lab = appr ? 'Approved' : flagged ? 'Approve and close the flag' : 'Approve beat';
  el.innerHTML = `<span class="vs-cap">Your decision</span>
    <button class="vs-btn vs-btn--primary rv-ap" id="rv-ap" type="button" data-need-server ${why ? `disabled data-vs-tip="${esc(why)}" aria-describedby="rv-why"` : ''}>${ic('check', 16)}<span>${lab}</span><kbd>A</kbd></button>
    <button class="vs-btn vs-btn--secondary rv-fl" id="rv-fl" type="button" data-need-server aria-expanded="${flagOpen}" aria-controls="rv-flagbox" ${off ? `disabled data-vs-tip="${NEEDS}" aria-describedby="rv-why"` : ''}>${ic('flagged', 16)}<span>${flagged ? 'Change the flag…' : 'Flag…'}</span><kbd>F</kbd></button>
    ${appr ? `<p class="rv-hint">Approved${b.approved_at ? ' at ' + esc(hhmm(b.approved_at)) : ''}. <button class="rv-link" id="rv-unap" type="button" data-need-server>Remove the approval</button></p>` : `<p class="rv-hint" id="rv-hint">${blocked ? esc(why) : 'Approve moves to the next beat that is not approved.'}</p>`}
    <p class="rv-keys"><kbd>J</kbd><kbd>K</kbd> previous / next</p><p class="rv-undo" id="rv-undo" hidden></p>`;
  paintUndo(); $('#rv-ap').onclick = () => approve(); $('#rv-fl').onclick = () => toggleFlag(); const u = $('#rv-unap'); if (u) u.onclick = unapprove; applyOnline();
}
async function approve() {
  const b = beatOf(cur); if (!b || !online() || busy) return; const btn = $('#rv-ap'); if (btn && btn.disabled) { shake(); return; }
  if (b.state === 'approved') { goNext(true); return; }
  const r = await save({op: 'approve', beat: b.id, key: b.key, close_flag: b.state === 'flagged'}); if (!alive()) return;
  if (r.changed) { await refreshState(true); toast('info', 'This beat changed', 'The new version is shown. Look at it again.', 'rv-chg'); return; }
  if (r.ok === false) { drawDecision(); const h = $('#rv-hint'); if (h) h.textContent = r.error || ''; live(r.error || ''); return; }
  if (r.state && r.state.ok) adopt(r.state, false, true); else await refreshState(true); if (!alive()) return; frameRefresh(); live(`Beat ${b.id} approved.`);
  if (r.next == null) { select(cur, {quiet: true}); finishToChecklist(); return; } select(r.next);
}
function finishToChecklist() { const w = $('#rv-watch') || $('#rv-chk button'); live('Every beat is approved. The checklist is next.'); const h = $('#rv-chk'); if (h) h.scrollIntoView({block: 'nearest'}); if (w) w.focus({preventScroll: true}); flash($('#rv-chk')); }
function flash(e) { if (e && !VS.reduced()) { e.classList.remove('rv-flash'); void e.offsetWidth; e.classList.add('rv-flash'); } }
function shake() { const b = $('#rv-ap'); if (b) { const h = $('#rv-hint'); if (h) { h.classList.remove('rv-pulse'); void h.offsetWidth; h.classList.add('rv-pulse'); } } }
async function unapprove() { const b = beatOf(cur); if (!b) return; const r = await save({op: 'unapprove', beat: b.id}); if (r.ok === false) { toast('error', 'Not changed', r.error || ''); return; } await refreshState(true); frameRefresh(); }
function goNext(fromApproved) {
  if (!S || !S.beats.length) return; const i = idx(cur), order = S.beats.slice(i + 1).concat(S.beats.slice(0, i + 1)), n = order.find(b => b.state !== 'approved');
  if (n) select(n.id); else finishToChecklist();
}
function step(d) { const vs = visible(), i = vs.findIndex(b => b.id === cur); const t = vs[Math.max(0, Math.min(vs.length - 1, (i < 0 ? 0 : i + d)))]; if (t && t.id !== cur) select(t.id); }

// ---- flag
function toggleFlag() { if (flagOpen) closeFlag(); else openFlag(); }
function openFlag() {
  const b = beatOf(cur); if (!b || !online()) return; flagOpen = true; const d = det[cur + ':' + b.key], old = b.state === 'flagged' && d && d.flag; flagReason = old ? old.reason : ''; const box = $('#rv-flagbox'); box.hidden = false;
  box.innerHTML = `<span class="vs-cap">Flag reason (pick one, add a note)</span><div class="rv-reasons" id="rv-reasons" role="radiogroup" aria-label="Flag reason">${S.reasons.map(([k, l]) => `<button class="rv-reason${flagReason === k ? ' is-on' : ''}" type="button" role="radio" aria-checked="${flagReason === k}" data-r="${k}" tabindex="${flagReason === k || (!flagReason && k === S.reasons[0][0]) ? 0 : -1}">${esc(l)}</button>`).join('')}</div>
    <label class="rv-lab" for="rv-note">Note <small>(needed for Other)</small></label><textarea class="rv-note-in" id="rv-note" rows="3" maxlength="${S.limits.note}" placeholder="What is wrong, in a sentence">${esc(old ? old.note || '' : '')}</textarea>
    <p class="rv-err" id="rv-ferr" role="alert"></p><div class="rv-fa"><button class="vs-btn vs-btn--secondary vs-btn--sm" id="rv-fsave" type="button" data-need-server>${old ? 'Update the flag' : 'Flag this beat'}<kbd>Ctrl Enter</kbd></button><button class="vs-btn vs-btn--ghost vs-btn--sm" id="rv-fcancel" type="button">Cancel<kbd>Esc</kbd></button></div>`;
  drawDecision(); $$('.rv-reason', box).forEach(x => x.onclick = () => pickReason(x.dataset.r)); const rg = $('#rv-reasons');
  rg.addEventListener('keydown', e => { const rs = $$('.rv-reason', rg), i = rs.indexOf(document.activeElement); const dd = {ArrowDown: 1, ArrowRight: 1, ArrowUp: -1, ArrowLeft: -1}[e.key]; if (dd && i >= 0) { e.preventDefault(); e.stopPropagation(); const n = rs[(i + dd + rs.length) % rs.length]; n.focus(); pickReason(n.dataset.r); } });
  $('#rv-note').addEventListener('keydown', e => { if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) { e.preventDefault(); saveFlag(); } });
  $('#rv-fsave').onclick = saveFlag; $('#rv-fcancel').onclick = () => closeFlag(); const first = $('.rv-reason.is-on', box) || $('.rv-reason', box); first.focus(); box.scrollIntoView({block: 'nearest'});
}
function pickReason(k) { flagReason = k; $$('.rv-reason').forEach(x => { const on2 = x.dataset.r === k; x.classList.toggle('is-on', on2); x.setAttribute('aria-checked', String(on2)); x.tabIndex = on2 ? 0 : -1; }); const e = $('#rv-ferr'); if (e) e.textContent = ''; }
function closeFlag(quiet) { if (!flagOpen) return; flagOpen = false; const box = $('#rv-flagbox'); if (box) { box.hidden = true; box.innerHTML = ''; } if (!quiet) { drawDecision(); const f = $('#rv-fl'); if (f) f.focus({preventScroll: true}); } }
async function saveFlag() {
  const b = beatOf(cur); if (!b) return; const e = $('#rv-ferr'); if (!flagReason) { e.textContent = 'Choose a reason first.'; const x = $('.rv-reason'); if (x) x.focus(); return; }
  const note = $('#rv-note').value; if (flagReason === 'other' && !note.trim()) { e.textContent = 'Say what is wrong in the note.'; $('#rv-note').focus(); return; }
  const r = await save({op: 'flag', beat: b.id, key: b.key, reason: flagReason, note}); if (!alive()) return;
  if (r.changed) { closeFlag(true); await refreshState(true); toast('info', 'This beat changed', 'The new version is shown. Flag it again if it is still wrong.', 'rv-chg'); return; }
  if (r.ok === false) { e.textContent = r.error || 'Not flagged.'; return; }
  const fix = r.fix; closeFlag(true); await refreshState(true); frameRefresh(); live(`Beat ${b.id} flagged.`); drawDecision(); if (fix && FIXES[fix]) offerFix(fix, b.id);
}
function offerFix(where, id) { setUndo(`Flagged. <button class="rv-link" id="rv-fixgo" type="button" data-vs-offline-ok>Open ${FIXES[where]} at this beat</button>`, u => { $('#rv-fixgo', u).onclick = () => goFix(where); }, id, 12000); }
async function closeFlagServer(id) { const r = await save({op: 'resolve', flag: id}); if (r.ok === false) { toast('error', 'Not closed', r.error || ''); return; } await refreshState(true); frameRefresh(); }

// ------------------------------------------------------------------ the fix at the beat, and back
async function goFix(where) {
  const b = beatOf(cur); if (!b || !FIXES[where]) return; await call({op: 'fix_go', beat: b.id, where}); Studio.reviewBack = {beat: b.id, where, at: Date.now()};
  Studio.go('video', where); const para = b.paragraph - 1;
  const t0 = Date.now(), tick = setInterval(() => { try { if (Date.now() - t0 > 6000) { clearInterval(tick); return; } if (where === 'subtitles' && Studio.subtitlesStep && Studio.subtitlesStep._state && Studio.subtitlesStep._state() && Studio.subtitlesStep._state().words) { Studio.subtitlesStep._goto(b.id); clearInterval(tick); } else if (where === 'voice' && Studio.voiceStep && Studio.voiceStep._state && Studio.voiceStep._state()) { Studio.voiceStep._select(para); clearInterval(tick); } else if (where === 'scenes') clearInterval(tick); } catch (e) { /* the page is still loading */ } }, 150);
}
function backChip() {
  let c = document.getElementById('rv-back'); const rb = Studio.reviewBack, v = Studio.view && Studio.view(); const show = rb && v && v.page === 'video' && v.step !== 'review';
  if (!show) { if (c) c.remove(); return; } if (!c) { c = document.createElement('button'); c.id = 'rv-back'; c.type = 'button'; c.className = 'vs-btn vs-btn--secondary rv-back'; document.body.appendChild(c); c.onclick = () => { const b = Studio.reviewBack; c.remove(); if (b) Studio.reviewReturn = b.beat; Studio.go('video', 'review'); }; }
  c.innerHTML = `${U().xi('back', 14)}<span>Back to Review · beat ${rb.beat}</span>`;
}
on(document, 'studio:view', () => { backChip(); const v = Studio.view && Studio.view(); if (v && v.step === 'review' && Studio.reviewBack) { Studio.reviewReturn = Studio.reviewBack.beat; Studio.reviewBack = null; backChip(); } });

// ------------------------------------------------------------------ the checklist (right)
function drawChecklist() {
  const el = $('#rv-chk'); if (!el || !S) return; const c = S.counts, off = !online(), done = c.n > 0 && c.approved === c.n, nf = c.flags, bl = c.blocked_beats;
  const row = (ok, text, val, act) => `<div class="rv-ck" data-ok="${ok ? 1 : 0}"><span class="rv-ck__g" aria-hidden="true">${ic(ok ? 'reviewed' : 'unreviewed', 16)}</span><span class="rv-ck__t">${text}</span><span class="rv-ck__v vs-num">${val || ''}</span>${act || ''}</div>`;
  el.innerHTML = `<span class="vs-cap">Before Render${info('Review is done when every beat is approved, no flag is open, nothing is blocked and you watched the whole video once. The Next button at the bottom unlocks then.', 'step-review')}</span>
    ${row(done, 'Every beat reviewed', `${c.approved} / ${c.n}`)}${row(!nf, 'No open flags', nf ? String(nf) : '0')}${row(!bl, 'No blocked beats', bl ? String(bl) : '0')}
    ${row(c.watch, c.watch_old ? 'Watch the whole video again <small>(the video changed)</small>' : 'Watch the whole video once', '', `<button class="vs-btn vs-btn--secondary vs-btn--sm rv-wbtn" id="rv-watch" type="button" data-vs-offline-ok>${c.watch ? 'Watch again' : 'Watch'}<kbd>W</kbd></button>`)}
    <div class="rv-skipw">${S.skipped ? `<p class="rv-note">Review is skipped for this video. Nothing here blocks the next step. <button class="rv-link" id="rv-unskip" type="button" data-need-server>Turn Review back on</button></p>` : `<button class="rv-link" id="rv-skip" type="button" data-need-server>Skip Review for this video</button>`}</div>`;
  $('#rv-watch').onclick = openWatch; const s = $('#rv-skip'); if (s) s.onclick = skip; const u = $('#rv-unskip'); if (u) u.onclick = () => setSkip(false); applyOnline();
}
function skip() { openConfirm('Skip Review for this video?', 'Next and the steps after it will not wait for Review. You can turn it back on here at any time. Your approvals and flags are kept.', 'Skip Review', () => setSkip(true)); }
async function setSkip(on2) { const r = await save({op: 'skip', on: on2}); if (r.ok === false) { toast('error', 'Not changed', r.error || ''); return; } await refreshState(true); frameRefresh(); toast('ok', on2 ? 'Review skipped' : 'Review is on again', ''); }

// ------------------------------------------------------------------ banners, footer
function drawBanners() {
  const el = $('#rv-banners'); if (!el || !S) return; const out = [];
  if (S.damaged) out.push(`<div class="rv-banner" data-k="bad" role="alert">${ic('warn', 16)}<span>${esc(S.damaged)}</span></div>`);
  if (S.older && !S.banner_done) out.push(`<div class="rv-banner" data-k="info" role="status">${ic('info', 16)}<span>This video was made before the Review step, so it is not blocked. You can look it over here, or carry on.</span><button class="vs-btn vs-btn--ghost vs-btn--sm" id="rv-bdone" type="button" data-need-server>Got it</button><button class="vs-btn vs-btn--secondary vs-btn--sm" id="rv-bnext" type="button" data-vs-offline-ok>Continue</button></div>`);
  if (S.panel.failed.length) out.push(`<div class="rv-banner" data-k="warn" role="alert">${ic('warn', 16)}<span>${plural(S.panel.failed.length, 'check')} could not run (${esc(S.panel.failed.map(f => f.check).join(', '))}). You can still review by hand.</span><button class="vs-btn vs-btn--secondary vs-btn--sm" id="rv-bretry2" type="button" data-need-server>Retry</button></div>`);
  if (S.counts.watch_old) out.push(`<div class="rv-banner" data-k="info" role="status">${ic('info', 16)}<span>The video changed after you watched it. Watch it once more before you continue.</span></div>`);
  if (!aud || (pd && !aud.have)) { /* shown in the player and on Play */ }
  el.innerHTML = out.join(''); const b = $('#rv-bdone'); if (b) b.onclick = async () => { await save({op: 'banner_done'}); await refreshState(true); }; const n = $('#rv-bnext'); if (n) n.onclick = () => { const s = (Studio.state() || {}).steps; Studio.go('video', 'package'); }; const r = $('#rv-bretry2'); if (r) r.onclick = rerun; applyOnline();
}
function mountFoot() {
  const fx = document.querySelector('#vs-foot .fx'); if (!fx || document.getElementById('rv-combo')) return; const b = document.createElement('button'); b.type = 'button'; b.id = 'rv-combo'; b.className = 'vs-btn vs-btn--secondary rv-combo'; b.innerHTML = `${ic('check', 14)}<span id="rv-combol">Approve all clean beats</span>`; b.onclick = approveClean; fx.after(b); drawFoot();
}
function unmountFoot() { const b = document.getElementById('rv-combo'); if (b) b.remove(); }
function drawFoot() {
  const b = document.getElementById('rv-combo'); if (!b || !S) return; const n = S.counts.clean, why = !online() ? NEEDS : !S.counts.n ? 'This video has no beats yet' : !n ? (S.counts.approved === S.counts.n ? 'Every beat is approved' : 'Every open beat has a note, a blocker or a flag') : '';
  document.getElementById('rv-combol').textContent = n ? `Approve all clean beats (${n})` : 'Approve all clean beats (0)'; b.disabled = !!why; if (why) { b.setAttribute('data-vs-tip', why); b.setAttribute('aria-describedby', 'ft-why-t'); } else { b.removeAttribute('data-vs-tip'); b.removeAttribute('aria-describedby'); }
}
function approveClean() { const n = S.counts.clean; if (!n) return; openConfirm(`Approve ${plural(n, 'clean beat')}?`, `These ${n === 1 ? 'beat has' : 'beats have'} no notes, no blockers and no flag. You still watch the whole video. You can undo this right after.`, `Approve ${n}`, () => approveCleanRun(n)); }
async function approveCleanRun(n) {
  const r = await save({op: 'approve_clean', expect: n}); if (!alive()) return; if (r.ok === false) { toast('error', 'Not approved', r.error || ''); await refreshState(true); return; }
  await refreshState(true); frameRefresh(); const beats = r.beats;
  setUndo(`${plural(r.count, 'beat')} approved. <button class="rv-link" id="rv-undoall" type="button" data-need-server>Undo</button>`, u => { $('#rv-undoall', u).onclick = () => undoAll(beats); applyOnline(); }, null, 15000);
  live(`${plural(r.count, 'beat')} approved.`); const nx = S.beats.find(b => b.state !== 'approved'); if (nx) select(nx.id); else finishToChecklist();
}
async function undoAll(beats) { const q = await save({op: 'undo_approvals', beats}); if (q.ok === false) { toast('error', 'Not undone', q.error || ''); return; } undoHtml = ''; paintUndo(); await refreshState(true); frameRefresh(); }

// ------------------------------------------------------------------ packet and paste (the optional chat check)
async function copyPacket() { if (packetBusy) return; packetBusy = true; const b = $('#rv-packet'); VS.busy && VS.busy(b, true); const r = await call({op: 'packet'}); VS.busy && VS.busy(b, false); packetBusy = false; if (r.ok === false) { toast('error', 'Packet not made', r.error || ''); return; } await EK.clip(r.text, `review packet (${plural(r.n, 'beat')})`, 'rv-packet'); toast('info', 'Now attach the pictures', 'Paste the packet into a chat AI, attach the picture files it names, then use Paste the AI’s answer.', 'rv-packet2'); }
function openPaste() {
  openModalHtml('Paste the AI’s answer', `<p class="rv-md">The answer must be a JSON list like <code>[{"item": 3, "problem": "The picture shows a wooden frame, not a groove."}]</code>, or <code>[]</code> when nothing is wrong. Anything else is refused as a whole.</p><textarea class="rv-note-in rv-paste" id="rv-pta" rows="8" spellcheck="false" aria-label="The AI's answer"></textarea><p class="rv-err" id="rv-perr" role="alert"></p>`,
    [['Cancel', 'secondary', () => closeModal()], ['Add the notes', 'secondary', () => doPaste(document.getElementById('rv-pta').value, false)]]);
  document.getElementById('rv-pta').focus();
}
async function doPaste(text, replace) {
  const r = await save({op: 'paste', text, replace}); if (!alive()) return;
  if (r.need_confirm) { const keep = text; closeModal(); openConfirm('Replace the earlier notes?', r.error, 'Replace', () => doPaste(keep, true)); return; }
  if (r.ok === false) { const e = document.getElementById('rv-perr'); if (e) e.innerHTML = (r.errors || [r.error]).map(esc).join('<br>'); return; }
  closeModal(); await refreshState(true); toast('ok', r.n ? `${plural(r.n, 'note')} added` : 'Nothing wrong, said the AI', '');
}
function openOverride() {
  const b = beatOf(cur); if (!b) return; openModalHtml('Continue anyway?', `<p>Beat ${b.id} has a blocker. If you continue, the blocker stays listed as a note with your reason, and you can approve the beat. If the beat changes, this is dropped.</p><label class="rv-lab" for="rv-ota">Reason (kept with the review)</label><textarea class="rv-note-in" id="rv-ota" rows="3" maxlength="300"></textarea><p class="rv-err" id="rv-oerr" role="alert"></p>`,
    [['Cancel', 'secondary', closeModal], ['Continue anyway', 'secondary', () => doOverride(b)]]); document.getElementById('rv-ota').focus();
}
async function doOverride(b) { const r = await save({op: 'override', beat: b.id, key: b.key, reason: document.getElementById('rv-ota').value}); if (!alive()) return; if (r.ok === false) { const e = document.getElementById('rv-oerr'); if (e) e.textContent = r.error || ''; return; } closeModal(); await refreshState(true); frameRefresh(); }
async function clearChat() { const r = await save({op: 'clear_chat'}); if (r.ok === false) { toast('error', 'Not removed', r.error || ''); return; } await refreshState(true); }
async function exportMd() { const r = await call({op: 'export_md'}); if (r.ok === false) { toast('error', 'Not exported', r.error || ''); return; } EK.download(new Blob([r.text], {type: 'text/markdown;charset=utf-8'}), r.name); toast('ok', 'Review downloaded', r.name, 'rv-exp'); }

// ------------------------------------------------------------------ dialogs
function openModalHtml(title, body, btns) {
  closeModal(); const d = document.createElement('div'); d.className = 'rv-modal'; d.setAttribute('role', 'dialog'); d.setAttribute('aria-modal', 'true'); d.setAttribute('aria-labelledby', 'rv-m-t');
  d.innerHTML = `<div class="rv-modal__c"><h2 id="rv-m-t">${esc(title)}</h2><div class="rv-modal__b">${body}</div><div class="rv-modal__f">${btns.map((b, i) => `<button class="vs-btn vs-btn--${b[1]}" type="button" data-i="${i}">${esc(b[0])}</button>`).join('')}</div></div>`;
  document.body.appendChild(d); modal = {el: d, opener: document.activeElement}; btns.forEach((b, i) => d.querySelector(`[data-i="${i}"]`).onclick = b[2]);
  d.addEventListener('keydown', e => { if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); closeModal(); } else if (e.key === 'Tab') { const f = [...d.querySelectorAll('button,textarea,input')].filter(x => !x.disabled); const i = f.indexOf(document.activeElement); e.preventDefault(); f[(i + (e.shiftKey ? f.length - 1 : 1)) % f.length].focus(); } });
  const f0 = d.querySelector('textarea,button'); if (f0) f0.focus();
}
function closeModal() { if (!modal) return; const o = modal.opener; modal.el.remove(); modal = null; if (o && o.isConnected) try { o.focus({preventScroll: true}); } catch (e) { /* gone */ } }
function openConfirm(title, text, ok, fn) { openModalHtml(title, `<p>${esc(text)}</p>`, [['Cancel', 'secondary', closeModal], [ok, 'secondary', () => { closeModal(); fn(); }]]); const c = modal && modal.el.querySelector('[data-i="0"]'); if (c) c.focus(); }

// ------------------------------------------------------------------ playing one beat
function audioUrl() { return aud && aud.have ? EK.fileURL(aud.path) + '?v=' + aud.v : ''; }
function ensureAudio() { if (!aud || !aud.have) return null; if (!au || au._u !== audioUrl()) { au = new Audio(); au._u = audioUrl(); au.preload = 'auto'; au.src = au._u; au.onerror = () => { aud = Object.assign({}, aud, {have: false, why: 'The combined audio could not be loaded.'}); stopPlay(); }; } return au; }
function setPlay(p) { playing = p; const l = $('#rv-playl'), b = $('#rv-play'); if (l) { l.textContent = p ? 'Pause' : 'Play the beat'; b.firstElementChild.outerHTML = ic(p ? 'pause' : 'play', 14); } }
function stopPlay() { cancelAnimationFrame(raf); raf = 0; if (au) try { au.pause(); } catch (e) { /* gone */ } if (playing) setPlay(false); const v = $('#rv-vid'); if (v) try { v.pause(); } catch (e) { /* gone */ } paintCap(null); }
function playBeat() {
  const b = beatOf(cur); if (!b) return; if (playing) { stopPlay(); return; }
  const a = ensureAudio(); if (!a || b.start == null) { toast('info', 'No audio to play', aud && aud.why ? aud.why : 'This beat has no audio yet. Make the clip in Voice.', 'rv-noa'); return; }
  const t0 = Math.max(0, b.start - 0.15), t1 = b.end == null ? a.duration : b.end; try { a.currentTime = t0; } catch (e) { /* metadata not loaded yet */ }
  a.play().then(() => { setPlay(true); const tick = () => { if (!alive() || !playing) return; paintCap(a.currentTime); if (a.currentTime >= t1 - 0.02 || a.ended) { stopPlay(); return; } raf = requestAnimationFrame(tick); }; raf = requestAnimationFrame(tick); }).catch(() => toast('error', 'Could not play', 'The browser blocked the audio or the file could not be loaded.', 'rv-noa'));
}

// ------------------------------------------------------------------ watch the whole video (full screen, in the browser)
function openWatch() {
  if (W) return; if (!pd) { toast('info', 'The player is still loading', 'Try again in a moment.', 'rv-wl'); loadPlayer(); return; }
  const a = pd.audio; stopPlay(); const o = document.createElement('div'); o.className = 'rv-watch'; o.setAttribute('role', 'dialog'); o.setAttribute('aria-modal', 'true'); o.setAttribute('aria-label', 'Watch the whole video');
  o.innerHTML = `<div class="rv-w__top"><button class="vs-btn vs-btn--ghost" id="rw-close" type="button" data-vs-offline-ok>${U().xi('back', 16)}<span>Back to Review</span><kbd>Esc</kbd></button><span class="rv-w__title">${esc(S.title)}</span><span class="rv-w__beat vs-num" id="rw-beat"></span></div>
    <div class="rv-w__body"><div class="rv-w__stagew" id="rw-sw"><div class="rv-stage rv-w__stage" id="rw-stage"><img class="rv-pic" id="rw-pic" alt="" hidden><video class="rv-vid" id="rw-vid" muted playsinline hidden></video><canvas class="rv-cv" id="rw-cv" aria-label="Captions"></canvas><span class="rv-nopic" id="rw-nopic" hidden></span><div class="rv-w__end" id="rw-end" hidden><b>That was the whole video.</b><p>Mark it as watched to finish this item of the checklist.</p><div class="rv-w__endb"><button class="vs-btn vs-btn--primary" id="rw-mark" type="button" data-need-server>Mark as watched</button><button class="vs-btn vs-btn--secondary" id="rw-again" type="button" data-vs-offline-ok>Watch again</button></div></div></div></div>
      <nav class="rv-w__chap col" id="rw-chap" aria-label="Chapters"><span class="vs-cap">Beats</span>${pd.beats.map(b => `<button class="rv-w__c" type="button" data-id="${b.id}" ${b.start == null ? 'disabled data-vs-tip="No audio for this beat yet"' : ''}><span class="vs-num">${b.id}</span><span>${esc(b.title)}</span><small class="vs-num">${fmt(b.start)}</small></button>`).join('')}</nav></div>
    <div class="rv-w__bar"><button class="vs-ibtn vs-ibtn--solid rv-w__play" id="rw-play" type="button" aria-label="Play" data-vs-offline-ok>${ic('play', 18)}</button><span class="rv-w__time vs-num" id="rw-time">0:00 / ${fmt(pd.total)}</span>
      <div class="rv-w__seek" id="rw-seek" role="slider" tabindex="0" aria-label="Position in the video" aria-valuemin="0" aria-valuemax="${Math.round(pd.total)}" aria-valuenow="0" data-vs-offline-ok><div class="rv-w__segs" id="rw-segs"></div><i class="rv-w__head" id="rw-head"></i></div>
      <button class="vs-btn vs-btn--ghost vs-btn--sm" id="rw-elsewhere" type="button" data-need-server data-vs-tip="Use this if you watched the video some other way">I watched it another way</button></div>
    ${a && a.have ? '' : `<div class="rv-w__off" role="alert">${esc(a && a.why ? a.why : 'There is no combined narration yet.')} <button class="vs-btn vs-btn--secondary vs-btn--sm" id="rw-voice" type="button" data-vs-offline-ok>Go to Voice</button></div>`}`;
  document.body.appendChild(o); W = {el: o, t: 0, i: -1, playing: false, reached: false, opener: document.activeElement, aud: null, vidKey: ''}; const tot = Math.max(pd.total, 1);
  $('#rw-segs', o).innerHTML = pd.beats.filter(b => b.start != null).map(b => `<i style="left:${(b.start / tot * 100).toFixed(3)}%;width:${(Math.max(0.2, (b.end - b.start)) / tot * 100).toFixed(3)}%" data-st="${b.state}"></i>`).join('');
  const q = s => o.querySelector(s); q('#rw-close').onclick = closeWatch; q('#rw-play').onclick = wToggle; q('#rw-again').onclick = () => { q('#rw-end').hidden = true; wSeek(0); wPlay(); }; q('#rw-mark').onclick = () => markWatched('played'); q('#rw-elsewhere').onclick = () => openConfirm('Mark it as watched?', 'Only do this if you really looked at the whole video some other way.', 'Mark as watched', () => markWatched('confirmed'));
  const vb = q('#rw-voice'); if (vb) vb.onclick = () => { closeWatch(); Studio.go('video', 'voice'); };
  q('#rw-chap').addEventListener('click', e => { const c = e.target.closest('.rv-w__c'); if (c && !c.disabled) { const b = pd.beats.find(x => x.id === +c.dataset.id); q('#rw-end').hidden = true; wSeek(b.start); } });
  const sk = q('#rw-seek'), pos = e => { const r = sk.getBoundingClientRect(); return Math.min(1, Math.max(0, (e.clientX - r.left) / r.width)) * pd.total; }; let sd = false; sk.onpointerdown = e => { sd = true; sk.setPointerCapture(e.pointerId); q('#rw-end').hidden = true; wSeek(pos(e)); }; sk.onpointermove = e => { if (sd) wSeek(pos(e)); }; sk.onpointerup = () => { sd = false; };
  sk.onkeydown = e => { const d = {ArrowRight: 5, ArrowLeft: -5}[e.key]; if (d) { e.preventDefault(); e.stopPropagation(); wSeek(W.t + d); } else if (e.key === 'Home') { e.preventDefault(); wSeek(0); } else if (e.key === 'End') { e.preventDefault(); wSeek(pd.total); } };
  o.addEventListener('keydown', wKeys); window.addEventListener('resize', wDraw); W.rs = () => wDraw(); wSeek(0); applyOnline(); q('#rw-play').focus();
}
function wBeatAt(t) { let k = -1; pd.beats.forEach((b, i) => { if (b.start != null && (i === 0 ? 0 : b.start) <= t + 1e-6) k = i; }); return k; }
function wKeys(e) {
  if (!W) return; if (e.key === 'Escape') { if (modal) return; e.preventDefault(); e.stopPropagation(); closeWatch(); return; } if (modal) return; const tg = e.target;
  if (e.key === ' ' && !(tg.closest && tg.closest('button,[role=slider]') && tg.id !== 'rw-seek')) { e.preventDefault(); e.stopPropagation(); wToggle(); }
  else if (e.key === 'Tab') { const f = [...W.el.querySelectorAll('button:not([disabled]),[role=slider]')].filter(x => x.getClientRects().length); if (!f.length) return; const i = f.indexOf(document.activeElement); if (e.shiftKey && i <= 0) { e.preventDefault(); f[f.length - 1].focus(); } else if (!e.shiftKey && i === f.length - 1) { e.preventDefault(); f[0].focus(); } }
}
function wAudio() { if (W.aud) return W.aud; const a = pd.audio; if (!a || !a.have) return null; const x = new Audio(); x.preload = 'auto'; x.src = EK.fileURL(a.path) + '?v=' + a.v; x.onended = () => { wFinish(); }; x.onerror = () => { pd.audio = Object.assign({}, a, {have: false, why: 'The combined audio could not be loaded.'}); wPause(); toast('error', 'Audio could not be loaded', 'Check your connection and open the player again.', 'rv-wa'); }; W.aud = x; return x; }
function wToggle() { if (W.playing) wPause(); else wPlay(); }
function wPlay() { const x = wAudio(); const e = W.el.querySelector('#rw-end'); if (!x) { const bar = W.el.querySelector('#rw-time'); toast('info', 'No narration to play', pd.audio && pd.audio.why || 'Make the voice first.', 'rv-wa'); return; } if (W.t >= pd.total - 0.05) { W.t = 0; } e.hidden = true; try { x.currentTime = W.t; } catch (er) { /* later */ } x.play().then(() => { W.playing = true; wIcon(); const tick = () => { if (!W || !W.playing) return; W.t = x.currentTime; wDraw(); W.raf = requestAnimationFrame(tick); }; W.raf = requestAnimationFrame(tick); }).catch(() => toast('error', 'Could not play', 'The browser blocked the audio.', 'rv-wa')); }
function wPause() { if (!W) return; W.playing = false; cancelAnimationFrame(W.raf); if (W.aud) try { W.aud.pause(); } catch (e) { /* gone */ } const v = W.el.querySelector('#rw-vid'); if (v) try { v.pause(); } catch (e) { /* gone */ } wIcon(); }
function wIcon() { const b = W && W.el.querySelector('#rw-play'); if (b) { b.innerHTML = ic(W.playing ? 'pause' : 'play', 18); b.setAttribute('aria-label', W.playing ? 'Pause' : 'Play'); } }
function wFinish() { if (!W) return; W.playing = false; W.reached = true; cancelAnimationFrame(W.raf); W.t = pd.total; wDraw(); wIcon(); W.el.querySelector('#rw-end').hidden = false; const m = W.el.querySelector('#rw-mark'); if (m) m.focus(); }
function wSeek(t) { t = Math.max(0, Math.min(pd.total, t)); W.t = t; if (W.aud) try { W.aud.currentTime = t; } catch (e) { /* later */ } wDraw(); }
async function wDraw() {
  if (!W) return; const q = s => W.el.querySelector(s), i = Math.max(0, wBeatAt(W.t)), b = pd.beats[i]; q('#rw-time').textContent = `${fmt(W.t)} / ${fmt(pd.total)}`; q('#rw-head').style.left = (W.t / Math.max(pd.total, 1) * 100) + '%'; q('#rw-seek').setAttribute('aria-valuenow', String(Math.round(W.t))); q('#rw-seek').setAttribute('aria-valuetext', `${fmt(W.t)} of ${fmt(pd.total)}, beat ${b ? b.id : 0}`);
  const sw = q('#rw-sw'), st = q('#rw-stage'), v = pd.aspect === '9:16'; const cw = sw.clientWidth, ch = sw.clientHeight; let Wd = cw, H = v ? Wd * 16 / 9 : Wd * 9 / 16; if (H > ch) { H = ch; Wd = v ? H * 9 / 16 : H * 16 / 9; } st.style.width = Math.round(Wd) + 'px'; st.style.height = Math.round(H) + 'px';
  if (b) { W.el.querySelectorAll('.rv-w__c').forEach(c => { const on2 = +c.dataset.id === b.id; c.classList.toggle('is-cur', on2); if (on2) c.setAttribute('aria-current', 'true'); else c.removeAttribute('aria-current'); }); q('#rw-beat').textContent = `Beat ${b.id} of ${pd.beats.length}`; if (W.i !== b.id) { W.i = b.id; wPic(b.id); const cc = q('.rv-w__c.is-cur'); if (cc && !W.playing) cc.scrollIntoView({block: 'nearest'}); else if (cc) cc.scrollIntoView({block: 'nearest'}); } }
  paintCap(W.t, {cv: q('#rw-cv'), stage: st, nocap: null, asp: pd.aspect});
}
async function wPic(id) {
  const b0 = S.beats.find(x => x.id === id), k = id + ':' + (b0 ? b0.key : ''); let d = det[k]; if (!d) { const r = await call({op: 'beat', beat: id}); if (!W || r.ok === false) return; det[k] = r; d = r; } if (!W || W.i !== id) return;
  const q = s => W.el.querySelector(s), pic = q('#rw-pic'), vid = q('#rw-vid'), np = q('#rw-nopic'); pic.hidden = true; vid.hidden = true; np.hidden = true; const p = d.pic && d.pic.path;
  if (d.preview && d.media && d.media.kind !== 'image') { vid.src = EK.fileURL(d.preview) + '?v=' + d.key; vid.hidden = false; vid.loop = d.media.kind === 'gif'; try { vid.currentTime = 0; if (W.playing) vid.play().catch(() => { }); } catch (e) { /* later */ } }
  else if (p) { pic.onerror = () => { pic.hidden = true; np.hidden = false; np.textContent = 'The picture could not be loaded.'; }; pic.src = EK.fileURL(p) + '?v=' + d.key; pic.hidden = false; } else { np.hidden = false; np.textContent = 'No picture on this beat'; }
  const nx = S.beats[Math.min(S.beats.length - 1, idx(id) + 1)]; if (nx && nx.id !== id) { const kk = nx.id + ':' + nx.key; if (!det[kk]) call({op: 'beat', beat: nx.id}).then(r => { if (r && r.ok !== false) det[kk] = r; }); }
}
function closeWatch() { if (!W) return; wPause(); window.removeEventListener('resize', wDraw); const o = W.opener; W.el.remove(); if (W.aud) { try { W.aud.src = ''; } catch (e) { /* gone */ } } W = null; if (o && o.isConnected) try { o.focus({preventScroll: true}); } catch (e) { /* gone */ } }
async function markWatched(via) {
  const r = await save({op: 'watch_done', via}); if (r.ok === false) { toast('error', 'Not saved', r.error || ''); return; } closeWatch(); await refreshState(true); frameRefresh(); toast('ok', 'Marked as watched', ''); const c = $('#rv-chk'); flash(c);
}

// ------------------------------------------------------------------ state, polling, wiring
function applyOnline() { const off = !online(); $$('[data-need-server]').forEach(b => { if (off) { if (!b.disabled || b.dataset.offv) { b.disabled = true; b.dataset.offv = '1'; b.setAttribute('data-vs-tip', NEEDS); b.setAttribute('aria-describedby', 'rv-why'); } } else if (b.dataset.offv) { b.disabled = false; delete b.dataset.offv; if (b.getAttribute('data-vs-tip') === NEEDS) b.removeAttribute('data-vs-tip'); } }); if (W) W.el.querySelectorAll('[data-need-server]').forEach(b => { b.disabled = off; if (off) b.setAttribute('data-vs-tip', NEEDS); else if (b.getAttribute('data-vs-tip') === NEEDS) b.removeAttribute('data-vs-tip'); }); const f = document.getElementById('rv-combo'); if (f && off) { f.disabled = true; f.setAttribute('data-vs-tip', NEEDS); } else drawFoot(); }
function drawChrome() { drawCard(); drawFilters(); drawList(); drawBanners(); drawChecklist(); drawDecision(); drawFoot(); }
function showBody() { $('#rv-skel').hidden = true; $('#rv-body').hidden = false; R.root.removeAttribute('data-loading'); }
function adopt(r, first, noSelect) {
  S = r; const old = cur; if (!beatOf(cur)) { const want = (Studio.reviewReturn && beatOf(Studio.reviewReturn) ? Studio.reviewReturn : null) || (S.last && beatOf(S.last) ? S.last : null); cur = want || ((S.beats.find(b => b.state !== 'approved') || S.beats[0] || {}).id || 0); Studio.reviewReturn = null; }
  det = {}; listSig = ''; if (filter !== 'all' && !fcount(filter)) filter = 'all';          // a filter that emptied because the state moved on falls back to All (a filter the user just picked may be empty: it says so)
  drawChrome(); if (S.psig !== pdSig && !(S.damaged)) loadPlayer(); if (noSelect) { /* the caller moves on to another beat */ } else if (S.beats.length) select(cur, {quiet: true}); else { drawFinds(false); }          // the beat's details carry its decision state, so every new state reloads them
}
async function refreshState(force) {
  const r = await call({op: 'state', sig: force ? '' : (S && S.sig) || ''}); if (!alive() || r.ok === false || r.same) return; adopt(r, false);
}
async function load() {
  const r = await call({op: 'state'}); if (!alive()) return;
  if (r.ok === false || r.open === false) { if (r.offline || (r.error && !/Open or create/.test(r.error))) { const sk = $('#rv-skel'); sk.hidden = false; sk.innerHTML = `<p class="rv-note">${esc(r.error || 'The review could not be loaded.')} <button class="vs-btn vs-btn--secondary vs-btn--sm" id="rv-reload" type="button">Retry</button></p>`; $('#rv-reload').onclick = () => { sk.innerHTML = '<div class="vs-skel" style="width:60%;height:30px"></div>'; load(); }; } else { S = {open: false}; $('#rv-skel').hidden = true; $('#rv-closed').hidden = false; $$('.rv-rail,.rv-side').forEach(x => x.hidden = true); } return; }
  showBody(); adopt(r, true); loadPlayer();
}
function keys(e) {
  if (!alive() || modal || W || !S || !S.open) return; const tg = e.target; if (tg && (tg.closest('input,textarea,select,[contenteditable=true]') || tg.isContentEditable)) { if (e.key === 'Escape' && flagOpen && tg.closest('#rv-flagbox')) { e.preventDefault(); e.stopPropagation(); closeFlag(); } return; }
  if (e.key === 'Escape' && flagOpen) { e.preventDefault(); e.stopPropagation(); closeFlag(); return; }
  if (e.ctrlKey || e.metaKey || e.altKey) return; if ([...document.querySelectorAll('.vs-layer [role=listbox]:not([hidden]), .vs-modal[open], #cmdk[open], .cmdk')].some(x => x.getClientRects().length && !x.closest('#rv-list'))) return;
  const k = e.key, lk = k.toLowerCase(), onBtn = tg && tg.closest && tg.closest('button,[role=radio],[role=slider]');
  if (lk === 'a') { e.preventDefault(); e.stopPropagation(); approve(); }
  else if (lk === 'f') { e.preventDefault(); e.stopPropagation(); toggleFlag(); }
  else if (lk === 'j') { e.preventDefault(); e.stopPropagation(); step(-1); } else if (lk === 'k') { e.preventDefault(); e.stopPropagation(); step(1); }
  else if (lk === 'w') { e.preventDefault(); e.stopPropagation(); openWatch(); }
  else if (k === ' ' && !onBtn) { e.preventDefault(); e.stopPropagation(); playBeat(); }
  else if ((k === 'ArrowDown' || k === 'ArrowUp') && tg && tg.closest('#rv-list')) { e.preventDefault(); e.stopPropagation(); step(k === 'ArrowDown' ? 1 : -1); const r = $('#rv-r' + cur); if (r) r.focus({preventScroll: true}); }
}
const HELP_KEYS = [['A', 'Approve the beat and go to the next one (Review)'], ['F', 'Flag the beat with a reason (Review)'], ['J / K', 'Previous or next beat (Review)'], ['Space', 'Play the beat (Review)'], ['W', 'Watch the whole video (Review)'], ['Ctrl Enter', 'Save the flag while typing its note (Review)']];
function mountHelpKeys() { const dl = document.querySelector('#help-dlg .sh-rows'); if (!dl || dl.querySelector('[data-rv-key]')) return; HELP_KEYS.forEach(([k, d]) => { const r = document.createElement('div'); r.dataset.rvKey = '1'; r.innerHTML = `<dt>${esc(k)}</dt><dd>${esc(d)}</dd>`; dl.appendChild(r); }); }
function unmountHelpKeys() { document.querySelectorAll('[data-rv-key]').forEach(e => e.remove()); }
function wire(layer) {
  R = {root: layer.querySelector('#rv') || layer}; const unscroll = () => { if (layer.scrollTop) layer.scrollTop = 0; if (R.root.scrollTop) R.root.scrollTop = 0; }; layer.addEventListener('scroll', unscroll); R.root.addEventListener('scroll', unscroll);
  S = null; cur = 0; det = {}; pd = null; pdSig = ''; au = null; aud = null; playing = false; flagOpen = false; modal = null; listSig = ''; loadErr = ''; W = null;
  $('#rv-filt').addEventListener('click', e => { const b = e.target.closest('.rv-f'); if (!b) return; filter = b.dataset.f; listSig = ''; drawFilters(); drawList(false); const v = visible(); if (v.length && !v.some(x => x.id === cur)) select(v[0].id); });
  $('#rv-filt').addEventListener('keydown', e => { const bs = $$('.rv-f'), i = bs.indexOf(document.activeElement), d = {ArrowRight: 1, ArrowLeft: -1}[e.key]; if (i >= 0 && d) { e.preventDefault(); const n = bs[(i + d + bs.length) % bs.length]; n.focus(); n.click(); } });
  const list = $('#rv-list'); list.addEventListener('click', e => { const r = e.target.closest('.rv-row'); if (r) select(+r.dataset.id); });
  list.addEventListener('keydown', e => { const r = e.target.closest('.rv-row'); if ((e.key === 'Enter' || e.key === ' ') && r) { e.preventDefault(); e.stopPropagation(); select(+r.dataset.id); } });
  $('#rv-play').onclick = playBeat; $('#rv-closed-go').onclick = () => Studio.go('video', 'script');
  if (window.ResizeObserver) { const ro = new ResizeObserver(() => { if (alive() && S && S.open) { sizeStage(); paintCap(null); } }); ro.observe($('#rv-stagew')); ro.observe($('#rv-main')); __mine.push(() => ro.disconnect()); }
  mountFoot(); mountHelpKeys(); backChip();
  const lv = () => { if (!alive() || (Studio.view && Studio.view().step !== 'review')) { unmountFoot(); unmountHelpKeys(); stopPlay(); closeWatch(); closeModal(); document.removeEventListener('studio:view', lv); } };
  document.addEventListener('studio:view', lv); __mine.push(() => document.removeEventListener('studio:view', lv));
  VS.init(R.root); load();
}
async function poll() { if (!alive() || polling || document.hidden || !S || !S.open || !online() || busy || modal || W || playing || flagOpen) return; polling = true; try { await refreshState(false); } finally { polling = false; } }
on(window, 'keydown', keys, true);
on(window, 'beforeunload', e => { if (alive() && flagOpen && $('#rv-note') && $('#rv-note').value.trim()) { e.preventDefault(); e.returnValue = ''; } });
if (Studio.conn) { Studio.conn.every('review', poll, 4000, 4000); Studio.conn.on(() => { if (alive() && S && S.open) { applyOnline(); drawFoot(); } }); }
doOverride = wrapOp(doOverride); approve = wrapOp(approve); saveFlag = wrapOp(saveFlag); unapprove = wrapOp(unapprove); closeFlagServer = wrapOp(closeFlagServer); setSkip = wrapOp(setSkip); markWatched = wrapOp(markWatched); doPaste = wrapOp(doPaste); rerun = wrapOp(rerun); clearChat = wrapOp(clearChat); approveCleanRun = wrapOp(approveCleanRun); undoAll = wrapOp(undoAll);
if (Studio.addCommands) Studio.addCommands('review', () => {                          // Ctrl K: Review actions (only while the Review page is the one on screen)
  if (!alive() || !S || !S.open || (Studio.view && Studio.view().step !== 'review')) return []; const off = !online(), b = beatOf(cur), why = off ? NEEDS : '';
  return [{g: 'Do', label: 'Review: approve this beat', kbd: 'A', hint: 'Review', ok: !!b && !off && b.state !== 'approved' && !b.n_blockers, why: why || (b && b.n_blockers ? 'This beat has a blocker' : 'Already approved'), run: () => approve()},
    {g: 'Do', label: 'Review: flag this beat', kbd: 'F', hint: 'Review', ok: !!b && !off, why: why, run: () => openFlag()},
    {g: 'Do', label: 'Review: watch the whole video', kbd: 'W', hint: 'Review', ok: true, run: () => openWatch()},
    {g: 'Do', label: 'Review: approve all clean beats', hint: 'Review', ok: !off && S.counts.clean > 0, why: why || 'No beat is clean right now', run: () => approveClean()},
    {g: 'Do', label: 'Review: run the checks again', hint: 'Review', ok: !off, why: why, run: () => rerun()},
    {g: 'Do', label: 'Review: copy the review packet', hint: 'Chat AI', ok: !off, why: why, run: () => copyPacket()},
    {g: 'Do', label: 'Review: download the review as Markdown', hint: 'File', ok: !off, why: why, run: () => exportMd()},
    {g: 'Do', label: S.skipped ? 'Review: turn Review back on' : 'Review: skip Review for this video', hint: 'Review', ok: !off, why: why, run: () => S.skipped ? setSkip(false) : skip()}];
});
Studio.reviewStep = {html, wire, _state: () => S, _cur: () => cur, _select: select, _det: () => det, _player: () => pd, _watch: () => W, _filter: () => filter};
