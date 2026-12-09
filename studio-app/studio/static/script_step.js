// Script step (IA v3, build session 4). Drawn into the frame's page layer for step "script": shell.js asks Studio.scriptStep.html() and calls .wire(layer) after it.
// Two modes. NEW (no video open): the text is a draft that is autosaved on the server every 2 s (script_step_api.draft_put) and mirrored in this browser; Start process creates the video.
// OPEN (a video exists): the same editor edits the paragraphs of that video (count fixed). Saving is honest (R20): the frame's Saved chip says Saving... / Saved hh:mm / Not saved: <reason> from the server's answer only.
// The editor is ONE native textarea over a same-metrics mirror. Numbers and per-paragraph hints are measured from the mirror, so typing stays a native text edit (IME, undo, selection) and nothing re-renders per key except the mirror.
(window.__off = window.__off || {})['scriptstep'] && window.__off['scriptstep'].forEach(f => f());
const __mine = window.__off['scriptstep'] = [];
const on = (t, ev, fn, o) => { t.addEventListener(ev, fn, o); __mine.push(() => t.removeEventListener(ev, fn, o)); };
const Studio = window.Studio = window.Studio || {}, VS = window.VS;
const U = () => Studio.ui;
const esc = s => String(s == null ? '' : s).replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
const layerEl = () => document.getElementById('vs-layer');
const $ = (s, e) => e ? e.querySelector(s) : ((layerEl() && layerEl().querySelector(s)) || document.querySelector(s)), $$ = (s, e) => [...(e || layerEl() || document).querySelectorAll(s)];
const reduced = () => VS && VS.reduced();
const MAXB = 1048576, LS_DRAFT = 'vs-script-draft';
const WS = '[\\t\\n\\v\\f\\r\\x1c-\\x1f \\x85\\xa0\\u1680\\u2000-\\u200a\\u2028\\u2029\\u202f\\u205f\\u3000]';          // the same characters as Python's str.isspace, so paragraph counts agree with the server
const SEP = new RegExp('\\n' + WS + '*\\n', 'g'), ISWS = new RegExp('^' + WS + '$');
const PAUSE = /\[\s*pause[^\]]*\]/gi;
const store = {get: k => { try { return localStorage.getItem(k); } catch (e) { return null; } }, set: (k, v) => { try { localStorage.setItem(k, v); } catch (e) { /* private window */ } }, del: k => { try { localStorage.removeItem(k); } catch (e) { /* private window */ } }};
const fmt = s => { s = Math.max(0, Math.round(s)); return Math.floor(s / 60) + ':' + String(s % 60).padStart(2, '0'); };
const bytes = t => new Blob([t]).size;
const inlineErr = msg => { M.importErr = msg; showNotice(); };
const toast = (kind, title, text, extra) => Studio.toast && Studio.toast(Object.assign({kind, title, text: text || ''}, extra || {}));
const online = () => !(Studio.conn && Studio.conn.state !== 'connected');

// ------------------------------------------------------------------ state
const M = {mode: 'new', loaded: false, I: null, failed: false, text: '', title: '', channel: '', number: 1, aspect: '16:9', voice: '', look: '', saved: [], vtitle: '', vchannel: '', vnumber: 1, audio: [], paras: [],
  ana: new Map(), anaT: 0, saveT: 0, saving: false, dirty: false, lastTs: 0, starting: false, phase: 0, nonce: '', cleanUndo: null, cleanTimer: 0, confirm: null, countErr: '', stash: null, conflict: null, startErr: '', pendingImport: null, hintsOn: true, maxWords: 120, curPara: 0};
const curText = () => (ta && document.body.contains(ta)) ? ta.value : M.text;
let ta = null, mirror = null, scroller = null, numsEl = null, hintsEl = null, rafId = 0, enterAnim = true;

async function call(a) {
  try { const r = await server.act(a); if (!r || typeof r !== 'object') throw new Error('no answer'); Studio.ok && Studio.ok('scriptstep'); return r; }
  catch (e) { Studio.fail && Studio.fail('scriptstep'); return {ok: false, error: 'The server did not answer.', offline: true}; }
}
// ------------------------------------------------------------------ parsing (same rule as session.split_paragraphs)
function parse(text) {
  const out = []; let last = 0, m; SEP.lastIndex = 0;
  const push = (a, b) => { let s = a, e = b; while (s < e && ISWS.test(text[s])) s++; while (e > s && ISWS.test(text[e - 1])) e--; if (e > s) out.push({s, e, t: text.slice(s, e)}); };
  while ((m = SEP.exec(text))) { push(last, m.index); last = m.index + m[0].length; }
  push(last, text.length);
  return out;
}
const wordsOf = t => { const x = t.replace(PAUSE, ' ').trim(); return x ? x.split(/\s+/).length : 0; };
// ------------------------------------------------------------------ page HTML
const seg = (id, label, opts, val, dis) => `<div class="vs-seg" data-vs="seg" role="radiogroup" aria-label="${esc(label)}" id="${id}"><i class="vs-seg__thumb"></i>${opts.map(([k, l]) => `<button class="vs-seg__opt" type="button" role="radio" data-value="${k}" aria-checked="${k === val}"${dis ? ' disabled' : ''}>${esc(l)}</button>`).join('')}</div>`;
const lastLook = () => { const I = M.I || {}; return (I.looks || []).some(x => x.id === I.last_look) ? I.last_look : ''; };
const selectHtml = (id, label, opts, val, ph) => `<div class="vs-select" data-vs="select" id="${id}" data-placeholder="${esc(ph || 'Choose')}"><span class="vs-select__label">${esc(label)}</span>
  <button class="vs-select__btn" type="button"><span class="vs-select__val"></span><span class="vs-select__chev" data-vs-icon="chevron"></span></button>
  <div class="vs-list">${opts.map(o => `<div role="option" data-value="${esc(o.v)}"${o.v === val ? ' data-selected' : ''}${o.label ? ` data-label="${esc(o.label)}"` : ''}>${o.html}</div>`).join('')}</div></div>`;
const info = (t, d) => VS.infoBtn(t, d);
const ico = (n, s) => { const I = U().ICON; if (!I.upload) I.upload = '<path d="M12 16V5M7.5 9.5L12 5l4.5 4.5M5 19h14"/>'; return I[n] ? U().xi(n, s || 14) : VS.icon(n, s || 14); };
function html() {
  return `<div class="ss" id="ss"><div class="ss-skel" id="ss-skel" aria-hidden="true"><div class="vs-skel" style="width:22%;height:14px"></div><div class="vs-skel" style="width:34%;height:34px"></div><div class="vs-skel" style="width:70%"></div><div class="vs-skel" style="width:100%;height:260px;margin-top:14px"></div></div><div class="ss-body" id="ss-body" hidden></div></div>`;
}
function bodyHtml() {
  const open = M.mode === 'open', I = M.I;
  const chans = I.channels.map(c => ({v: c.name, html: esc(c.name) + `<small>next number ${c.next}</small>`, label: c.name})); chans.push({v: '__new', html: '+ New channel…', label: 'New channel'});
  const looks = [{v: '', html: 'No look yet (choose in Look)', label: 'No look yet'}].concat((I.looks || []).map(x => ({v: x.id, label: x.name, html: esc(x.name)})));
  const voices = [{v: '', html: 'No voice yet (choose in Voice)', label: 'No voice yet'}].concat(I.voices.map(v => ({v: v.id, label: v.id, html: esc(v.id) + `<small>${v.consent ? 'consent noted' : 'no consent note'} · ${v.ready ? 'words confirmed' : 'needs transcript'}</small>`})));
  const chVal = chans.some(c => c.v === M.channel) ? M.channel : (M.channel ? '__new' : '');
  const vtitle = open ? M.vtitle : M.title;
  return `<div class="ss-main"><header class="ss-head"><div class="ss-h"><div class="vs-cap" id="ss-eye">Step 1 of 8 · ${open ? esc(M.vtitle) : 'New video'}${info('The Script step. In a new video nothing exists until you press Start process; your text is kept as a draft meanwhile. After that you can edit the text of each paragraph here.', 'step-script')}</div>
      <h1 class="ss-h1">Script</h1><p class="ss-lead">${open ? 'Edit the words of each paragraph. The number of paragraphs is fixed after the video exists, because every paragraph owns one voice clip and the pictures follow the paragraphs. To change the structure, start a new video.' : 'Paste or write the whole script. A blank line starts a new paragraph; each paragraph gets one voice clip. Text can still be edited later.'}</p></div>
      <div class="ss-tools"><button class="vs-btn vs-btn--secondary vs-btn--sm" id="ss-clip" type="button" data-vs-offline-ok>${ico('copy')}Paste from clipboard</button>
        <button class="vs-btn vs-btn--secondary vs-btn--sm" id="ss-file" type="button" data-vs-offline-ok>${ico('upload')}Open .txt / .md</button>
        <button class="vs-btn vs-btn--secondary vs-btn--sm" id="ss-json" type="button">${ico('braces')}Paste JSON</button>${info('Paste from clipboard and Open .txt / .md fill the editor (you are asked before anything is replaced). Paste JSON fills the whole script, title and settings from one JSON text. Files must be UTF-8 text, at most 1 MB.', 'script-import')}</div></header>
    <div class="ss-notice" id="ss-notice" role="status" hidden></div>
    <section class="ss-card" aria-label="Script editor"><div class="ss-scroll col" id="ss-scroll"><div class="ss-doc" id="ss-doc"><ol class="ss-nums" id="ss-nums" aria-hidden="true"></ol>
        <div class="ss-edit"><div class="ss-mirror" id="ss-mirror" aria-hidden="true"></div><textarea class="ss-ta" id="ss-ta" spellcheck="true" aria-label="Script text, one paragraph per blank-line block" aria-describedby="ss-sr" placeholder="Paste or write the narration here.&#10;&#10;A blank line starts the next paragraph. [pause 1.5] adds silence."></textarea></div>
        <div class="ss-hints" id="ss-hints" aria-hidden="true"></div></div></div>
      <div class="ss-bar"><span class="ss-cnt vs-num" id="ss-cnt" aria-live="polite"></span><span class="ss-sp"></span>
        <button class="ss-hintbtn" id="ss-hintbtn" type="button" data-vs-popover="ss-hintpop" aria-haspopup="dialog" aria-expanded="false" hidden></button>
        <button class="vs-btn vs-btn--secondary vs-btn--sm" id="ss-clean" type="button">Clean quotes &amp; spaces</button>
        <button class="vs-btn vs-btn--secondary vs-btn--sm" id="ss-split" type="button">Split long paragraphs…</button>${info('Clean quotes & spaces turns smart quotes into plain ones and removes odd spaces and hidden characters (one undo). Split long paragraphs only suggests cuts at sentence ends; you confirm each one.', 'script-clean')}</div></section>${open ? '' : '<p class="ss-keys" id="ss-keys">Enter = new line, Shift+Enter = new paragraph, blank line = new paragraph</p>'}
      <p class="sr-only" id="ss-sr">Paragraph numbers and hints are shown to the left and right of the text. Use Alt Up and Alt Down to move the paragraph you are in.</p></div>
    <aside class="ss-side col" id="ss-side" aria-label="About this video"><div class="vs-cap ss-cap">About this video ${info('Title, channel, format and voice are stored with the video. The Look is chosen in its own step; here it is only a starting point.', 'script-new')}</div>
      <div class="vs-field" id="ss-title-w"><input class="vs-field__ctl" id="ss-title" placeholder=" " autocomplete="off" maxlength="120" aria-describedby="ss-title-h" value="${esc(vtitle)}"${open ? ' disabled' : ''}><label class="vs-field__label" for="ss-title">Title (working name)</label><i class="vs-field__line"></i></div>
      <div class="vs-help" id="ss-title-h"${open ? '' : ' hidden'}>${open ? 'The title is part of the video\'s folder name, so it cannot be changed after the video is created.' : ''}</div>
      <div class="vs-cap ss-cap2">Channel and episode number ${info('Channel groups your videos: one folder per channel, so for example History and Engineering stay apart. Episode number counts the videos of that channel (EP01, EP02, ...). It is the first part of the video\'s folder name, for example History / EP03_aqueducts-of-rome, and it sorts your list in order. Pick the next free number. It cannot be changed after the video is created, because the folder name is built from it.')}</div>
      <div class="ss-chrow"><div class="ss-ch">${open ? `<span class="vs-select__label ss-lbl">Channel</span><b class="ss-ro" id="ss-ch-ro">${esc(M.vchannel)}</b>` : selectHtml('ss-ch', 'Channel', chans, chVal, 'Choose a channel')}
        </div>
        <div class="ss-no"><span class="vs-select__label ss-lbl">Number</span>${open ? `<b class="ss-ro" id="ss-no-ro">EP${String(M.vnumber).padStart(2, '0')}</b>` : `<div class="vs-stepper" data-vs="stepper"><button class="vs-stepper__b" type="button" data-dir="-1" aria-label="Previous number" data-vs-tip="Previous number. 1 is the lowest."><span data-vs-icon="minus" data-size="14"></span></button><input type="number" id="ss-no" value="${M.number}" min="1" max="999" aria-label="Episode number"><button class="vs-stepper__b" type="button" data-dir="1" aria-label="Next number" data-vs-tip="Next number. 999 is the highest."><span data-vs-icon="plus" data-size="14"></span></button></div>`}</div>${open ? '' : `<div class="vs-field ss-chnew" id="ss-chnew" hidden><input class="vs-field__ctl" id="ss-chnew-in" placeholder=" " autocomplete="off" aria-describedby="ss-ch-h" value="${esc(chVal === '__new' ? M.channel : '')}"><label class="vs-field__label" for="ss-chnew-in">New channel name</label><i class="vs-field__line"></i></div>`}</div>
      <div class="vs-help" id="ss-ch-h" hidden></div>
      <div class="ss-grp"><div class="vs-cap">Format ${info('16:9 is a normal video. 9:16 is a vertical short (up to 3 minutes). You can change it later in Render.', 'script-format')}</div>${seg('ss-fmt', 'Format', [['16:9', '16:9 video'], ['9:16', '9:16 short']], open ? M.vaspect : M.aspect)}</div>
      <div class="ss-grp">${selectHtml('ss-vo', 'Narrator voice', voices, open ? M.vvoice : M.voice, 'Choose a voice')}<div class="vs-help" id="ss-vo-h"${open ? '' : ' hidden'}>${open ? 'Change the narrator in the Voice step.' : ''}</div></div>
      <div class="ss-grp"><div class="ss-look">${selectHtml('ss-look', 'Starting look', looks, open ? '' : (M.look || ''), 'No look yet')}</div><p class="ss-note" id="ss-look-why">${open ? 'Change the look in the Look step.' : 'Sets the picture style used in every AI prompt. You can still change it in the Look step.'}</p></div>
      <div class="ss-grp ss-what" id="ss-what"><div class="vs-cap">${open ? 'This video' : 'What happens when you press Start'}</div>
        ${open ? `<p class="ss-note" id="ss-open-note">Saved in this video as you type. A paragraph that already has a voice clip goes stale when its words change and is remade in Voice.</p>` : `<ol class="ss-steps"><li>The video is created and saved to Drive.</li><li>You land on Voice with the paragraphs ready.</li><li>Make clips one by one or all at once, then continue.</li></ol>`}</div>
      <button class="vs-btn vs-btn--ghost vs-btn--sm ss-adv" id="ss-adv" type="button" data-vs-offline-ok>${ico('sliders')}Script settings: splitting, hints, Start options</button></aside>
    <div class="vs-pop vs-pop--panel ss-hintpop" id="ss-hintpop" role="dialog" aria-label="Writing hints" data-align="end" data-max-h="360" hidden></div>
    <input type="file" id="ss-file-in" accept=".txt,.md,text/plain,text/markdown" hidden data-vs-offline-ok>`;
}
const modalsHtml = () => `<div class="vs-modal" id="ss-dlg-split" hidden><div class="vs-scrim"></div><div class="vs-dialog ss-dlg" aria-labelledby="ss-split-t" style="width:min(680px,94vw)"><h2 id="ss-split-t">Split long paragraphs</h2><p class="ss-note" id="ss-split-d"></p><div class="ss-splits col" id="ss-splits"></div><div class="vs-dialog__foot"><button class="vs-btn vs-btn--ghost" data-vs-close type="button">Cancel</button><span class="sh-spacer"></span><button class="vs-btn vs-btn--primary" id="ss-split-go" type="button">Apply selected</button></div></div></div>
<div class="vs-modal" id="ss-dlg-json" hidden><div class="vs-scrim"></div><div class="vs-dialog ss-dlg" aria-labelledby="ss-json-t" style="width:min(640px,94vw)"><h2 id="ss-json-t">Paste JSON</h2><p class="ss-note">The whole script as JSON: <code>{"title": "...", "paragraphs": ["...", "..."]}</code>. Optional: channel, number, voice, aspect (16:9 or 9:16). Each field is checked; nothing is filled unless all are valid.</p>
  <div class="vs-field" style="margin-top:12px"><textarea class="vs-field__ctl ss-jta" id="ss-json-ta" placeholder=" " spellcheck="false" data-autofocus></textarea><label class="vs-field__label" for="ss-json-ta">JSON</label></div><div class="vs-help" id="ss-json-h" role="alert" hidden></div>
  <div class="vs-dialog__foot"><button class="vs-btn vs-btn--ghost" data-vs-close type="button">Cancel</button><span class="sh-spacer"></span><button class="vs-btn vs-btn--primary" id="ss-json-go" type="button">Fill the script</button></div></div></div>
<div class="ss-drop" id="ss-drop" hidden aria-hidden="true"><div class="ss-drop__in">${'Drop a .txt or .md file to start a script'}</div></div>`;
// ------------------------------------------------------------------ mirror, numbers, hints
const escMirror = s => esc(s).replace(PAUSE, m => `<mark>${m}</mark>`);
let prevText = null, spanEls = [];
const NL = /\n/;
// An edit that stays inside one paragraph (no line break typed or removed, the paragraph keeps its first and last visible character) only rewrites that paragraph's span in the mirror and shifts the
// offsets after it. Everything else (paste, split, move, blank lines) takes the full path. This keeps typing in a 2000-paragraph script cheap.
function tryIncremental(text) {
  if (prevText === null || !M.paras.length || spanEls.length !== M.paras.length || mirror.querySelectorAll('span.p').length !== spanEls.length) return false;
  const old = prevText, lo = Math.min(old.length, text.length); let p = 0;
  while (p < lo && old.charCodeAt(p) === text.charCodeAt(p)) p++;
  let so = old.length, sn = text.length; while (so > p && sn > p && old.charCodeAt(so - 1) === text.charCodeAt(sn - 1)) { so--; sn--; }
  if (NL.test(old.slice(p, so)) || NL.test(text.slice(p, sn))) return false;
  const delta = text.length - old.length; let k = -1;
  for (let i = 0; i < M.paras.length; i++) { const q = M.paras[i]; if (p >= q.s && so <= q.e) { k = i; break; } if (q.s > so) break; }
  if (k < 0) return false;
  const q = M.paras[k], ne = q.e + delta, t = text.slice(q.s, ne);
  if (!t || ISWS.test(t[0]) || ISWS.test(t[t.length - 1])) return false;
  q.t = t; q.e = ne; for (let j = k + 1; j < M.paras.length; j++) { M.paras[j].s += delta; M.paras[j].e += delta; }
  spanEls[k].innerHTML = escMirror(t);
  return true;
}
// A line-break edit (Shift+Enter, Enter, a deleted break, a small paste) re-parses only a WINDOW: the paragraphs the edit touches plus one neighbour on each side (the neighbours' own separators are
// untouched, so the window's edges are paragraph edges) and swaps their mirror nodes. Same result as a full parse (tests fuzz it), without rebuilding 2000 spans.
const WIN_MAX = 40;
function tryWindow(text) {
  if (prevText === null || !M.paras.length || spanEls.length !== M.paras.length || mirror.querySelectorAll('span.p').length !== spanEls.length) return false;
  const old = prevText, n = M.paras.length, lo = Math.min(old.length, text.length); let p = 0;
  while (p < lo && old.charCodeAt(p) === text.charCodeAt(p)) p++;
  let so = old.length, sn = text.length; while (so > p && sn > p && old.charCodeAt(so - 1) === text.charCodeAt(sn - 1)) { so--; sn--; }
  let kl = 0; while (kl < n && M.paras[kl].e < p) kl++;                                  // first paragraph that ends at or after the edit
  let kh = n - 1; while (kh >= 0 && M.paras[kh].s > so) kh--;                            // last paragraph that starts at or before the end of the edit
  const i = Math.max(0, kl - 1), j = Math.min(n - 1, Math.max(kh, kl) + 1);
  if (j - i + 1 > WIN_MAX) return false;
  const delta = text.length - old.length, first = i === 0, last = j === n - 1;
  const ws = first ? 0 : M.paras[i].s, we = last ? text.length : M.paras[j].e + delta;
  if (we < ws) return false;
  const seg = text.slice(ws, we), ps = parse(seg).map(q => ({s: q.s + ws, e: q.e + ws, t: q.t}));
  const rg = document.createRange();
  if (first) rg.setStart(mirror, 0); else rg.setStartBefore(spanEls[i]);
  if (last) rg.setEnd(mirror, mirror.childNodes.length); else rg.setEndAfter(spanEls[j]);
  let h = '', prev = ws;
  ps.forEach(q => { h += esc(text.slice(prev, q.s)) + '<span class="p">' + escMirror(text.slice(q.s, q.e)) + '</span>'; prev = q.e; });
  h += esc(text.slice(prev, we)); if (last && (!text || /\n$/.test(text))) h += '\u200b';
  const tpl = document.createElement('template'); tpl.innerHTML = h; const fresh = [...tpl.content.querySelectorAll('span.p')];
  rg.deleteContents(); rg.insertNode(tpl.content);
  const hc = hintsEl.children;                                                            // the hint boxes of the swapped paragraphs are swapped too, so every later box keeps its paragraph (no repaint of 1000 hints)
  if (hc.length === n) { for (let k = 0; k < j - i + 1; k++) hc[i].remove(); const ref = hc[i] || null; for (let k = 0; k < ps.length; k++) { const hd = document.createElement('div'); hd.className = 'ss-hint'; hintsEl.insertBefore(hd, ref); } }
  M.paras.splice(i, j - i + 1, ...ps); spanEls.splice(i, j - i + 1, ...fresh);
  if (delta) for (let k = i + ps.length; k < M.paras.length; k++) { M.paras[k].s += delta; M.paras[k].e += delta; }
  spanEls.forEach((e, k) => { if (k >= i && e.dataset.i !== String(k)) e.dataset.i = k; });
  return true;
}
function renderDoc() {
  rafId = 0; if (!ta) return;
  const text = ta.value;
  if (tryIncremental(text) || tryWindow(text)) { prevText = text; finishRender(spanEls); return; }
  M.paras = parse(text);
  let h = '', prev = 0;
  M.paras.forEach((p, i) => { h += esc(text.slice(prev, p.s)) + `<span class="p" data-i="${i}">` + escMirror(text.slice(p.s, p.e)) + '</span>'; prev = p.e; });
  h += esc(text.slice(prev)); if (!text || /\n$/.test(text)) h += '​';
  mirror.innerHTML = h; prevText = text; spanEls = [...mirror.querySelectorAll('span.p')];
  finishRender(spanEls);
}
let ro = null;
function remeasure() { if (!ta || !document.body.contains(ta)) return; if (spanEls.length === M.paras.length && spanEls.length && spanEls[0].isConnected) finishRender(spanEls); else schedule(); }
// Number and hint boxes follow their paragraph with one transform each. In a long script a line break shifts every later box, and writing 2000 transforms costs ~70 ms of style work, so boxes near the
// viewport are placed in this frame and the rest in small slices of the next frames (nothing off-screen is seen meanwhile; a newer render cancels the slices and does the diff again).
let placeTok = 0;
function placeOne(i, ys) {
  const li = numsEl.children[i], hd = hintsEl.children[i]; if (!li || !hd) return; const y = ys[i], t = `translateY(${y}px)`;
  if (li.dataset.y !== String(y)) { li.dataset.y = y; li.style.transform = t; } if (hd.dataset.y !== String(y)) { hd.dataset.y = y; hd.style.transform = t; } if (!li.firstChild) li.textContent = i + 1;
}
function placeAll(ys, n) {
  const tok = ++placeTok;
  if (n <= 300 || !scroller) { for (let i = 0; i < n; i++) placeOne(i, ys); return; }
  const top = scroller.scrollTop - 800, bot = scroller.scrollTop + scroller.clientHeight + 800, rest = [];
  for (let i = 0; i < n; i++) { if (ys[i] >= top && ys[i] <= bot) placeOne(i, ys); else rest.push(i); }
  let at = 0; const slice = () => { if (tok !== placeTok || !numsEl) return; const end = Math.min(rest.length, at + 250); for (; at < end; at++) placeOne(rest[at], ys); if (at < rest.length) requestAnimationFrame(slice); };
  if (rest.length) requestAnimationFrame(slice);
}
function finishRender(spans) {
  const docEl = document.getElementById('ss-doc'); if (!docEl) return;                       // a frame callback that outlived its page
  const top0 = docEl.getBoundingClientRect().top, n = spans.length;
  while (numsEl.children.length > n) numsEl.lastChild.remove();
  while (hintsEl.children.length > n) hintsEl.lastChild.remove();
  const addN = n - numsEl.children.length; if (addN > 0) { const f1 = document.createDocumentFragment(); for (let i = 0; i < addN; i++) { const li = document.createElement('li'); li.textContent = numsEl.children.length + i + 1; f1.appendChild(li); } numsEl.appendChild(f1); }
  const addH = n - hintsEl.children.length; if (addH > 0) { const f2 = document.createDocumentFragment(); for (let i = 0; i < addH; i++) { const hd = document.createElement('div'); hd.className = 'ss-hint'; f2.appendChild(hd); } hintsEl.appendChild(f2); }
  const ys = new Array(n); for (let i = 0; i < n; i++) { const r = spans[i].getClientRects()[0]; ys[i] = r ? Math.round(r.top - top0) : 0; }          // read every position first, then write: one layout, not one per paragraph
  placeAll(ys, n);
  paintHints(); paintCounts(); queueAnalyze(); markCur(); footerSync();
}
const schedule = () => { if (!rafId) rafId = requestAnimationFrame(renderDoc); };
function markCur() { if (!ta || !numsEl) return; const c = ta.selectionStart; let k = -1; M.paras.forEach((p, i) => { if (c >= p.s && c <= p.e) k = i; }); if (k < 0) { k = M.paras.findIndex(p => p.s > c); if (k < 0) k = M.paras.length - 1; } if (M.curLi && M.curLi !== numsEl.children[k]) M.curLi.removeAttribute('data-cur'); M.curPara = k; M.curLi = numsEl.children[k] || null; if (M.curLi) M.curLi.setAttribute('data-cur', ''); }
function caretVisible() {                                                       // keep the caret inside the scroll area (a textarea that grows with its text does not scroll its parent by itself)
  const c = ta.selectionEnd, w = document.createTreeWalker(mirror, NodeFilter.SHOW_TEXT); let off = 0, node;
  while ((node = w.nextNode())) { const l = node.nodeValue.length; if (off + l >= c) { const r = document.createRange(); const o = Math.min(c - off, l); r.setStart(node, o); r.setEnd(node, o); let b = r.getBoundingClientRect(); if (!b.height && l) { r.setStart(node, Math.max(0, o - 1)); r.setEnd(node, Math.max(o, 1)); b = r.getBoundingClientRect(); } if (b.height) { const sr = scroller.getBoundingClientRect(), pad = 28; if (b.bottom > sr.bottom - pad) scroller.scrollTop += b.bottom - sr.bottom + pad; else if (b.top < sr.top + pad) scroller.scrollTop -= sr.top + pad - b.top; } return; } off += l; }
}
// ------------------------------------------------------------------ analysis (server) and hint painting
function queueAnalyze() {
  const need = [...new Set(M.paras.map(p => p.t))].filter(t => !M.ana.has(t));
  if (!need.length) return; clearTimeout(M.anaT);
  M.anaT = setTimeout(async () => {
    const list = [...new Set(M.paras.map(p => p.t))].filter(t => !M.ana.has(t)).slice(0, 400); if (!list.length) return;
    if (M.ana.size > 3000) M.ana.clear();
    const r = await call({op: 'analyze', texts: list, max_words: M.maxWords});
    if (r.ok) { list.forEach((t, i) => M.ana.set(t, r.paras[i])); paintHints(); paintCounts(); if (M.ana.size < 3000) queueAnalyze(); }
  }, 250);
}
const hintOf = (p, i) => {
  const a = M.ana.get(p.t), w = a ? a.w : wordsOf(p.t);
  if (M.mode === 'open' && M.saved[i] != null && M.saved[i] !== p.t && M.audio[i]) return {cls: 'warn', ic: 'warn', t: 'clip goes stale', tip: 'This paragraph has a voice clip. Saving the new words marks the clip stale; it is remade in Voice.'};
  if (a && a.too_long) return {cls: 'bad', ic: 'warn', t: `${a.chars.toLocaleString('en')} characters`, tip: `Over the limit of ${I_limit()} characters: split it with a blank line.`};
  if (a && a.read && M.hintsOn !== false) { const r = a.read; return {cls: 'read', ic: '', t: r.n > 1 ? `${r.n} changes read aloud` : `${r.from} → "${r.to}"`, tip: `How it will be read: ${r.from} → "${r.to}"${r.n > 1 ? ` (+${r.n - 1} more)` : ''}`}; }
  const warn = a && a.hints.length && M.hintsOn !== false;
  return {cls: warn ? 'warn' : '', ic: warn ? 'warn' : '', t: `${w} word${w === 1 ? '' : 's'}${a ? ` · ~${Math.round(a.s)} s` : ''}`, tip: warn ? a.hints.map(h => h.text).join(' ') : ''};
};
const I_limit = () => ((M.I && M.I.limits && M.I.limits.para_chars) || 4000).toLocaleString('en');
function paintHints() {
  if (!hintsEl) return;
  M.paras.forEach((p, i) => { const hd = hintsEl.children[i]; if (!hd) return; const a0 = M.ana.get(p.t); if (hd._t === p.t && hd._a === a0 && hd._sv === M.saved[i] && hd._o === M.hintsOn) return; hd._t = p.t; hd._a = a0; hd._sv = M.saved[i]; hd._o = M.hintsOn; const h = hintOf(p, i), key = h.cls + '|' + h.t; if (hd.dataset.k !== key) { hd.dataset.k = key; hd.className = 'ss-hint' + (h.cls ? ' is-' + h.cls : ''); hd.innerHTML = (h.ic ? ico(h.ic, 12) : '') + `<span>${esc(h.t)}</span>`; if (h.tip) hd.setAttribute('title', h.tip); else hd.removeAttribute('title'); } });
  const list = [];
  if (M.hintsOn !== false) M.paras.forEach((p, i) => { const a = M.ana.get(p.t); if (a) a.hints.forEach(h => list.push({i, text: h.text})); });
  M.paras.forEach((p, i) => { const a = M.ana.get(p.t); if (a && a.too_long) list.unshift({i, text: `${a.chars.toLocaleString('en')} characters: over the limit of ${I_limit()}. Split it with a blank line.`, bad: true}); });
  const b = $('#ss-hintbtn'); if (!b) return; b.hidden = !list.length; b.innerHTML = `${ico('warn', 14)}<span class="vs-num">${list.length}</span> hint${list.length === 1 ? '' : 's'}`;
  b.setAttribute('aria-label', `${list.length} writing hint${list.length === 1 ? '' : 's'}`);
  const pop = $('#ss-hintpop'); const sig = JSON.stringify(list); if (pop && pop.dataset.sig !== sig) { pop.dataset.sig = sig; pop.innerHTML = `<div class="vs-cap" style="margin-bottom:8px">Writing hints</div><ul class="ss-hl">${list.map(h => `<li><button type="button" data-para="${h.i}"><b class="vs-num">${h.i + 1}</b><span>${esc(h.text)}</span></button></li>`).join('')}</ul>`; }
  startReason();
}
function paintCounts() {
  const c = $('#ss-cnt'); if (!c) return; const n = M.paras.length; let w = 0, s = 0, all = true;
  M.paras.forEach(p => { const a = M.ana.get(p.t); w += a ? a.w : wordsOf(p.t); if (a) s += a.s; else all = false; });
  c.innerHTML = `<span>${w.toLocaleString('en')} words</span><span>${n} paragraph${n === 1 ? '' : 's'}</span>${n && all ? `<span>~${fmt(s)}</span>` : ''}`;
  M.words = w;
}
function gotoPara(i) { const p = M.paras[i]; if (!p) return; ta.focus({preventScroll: true}); ta.setSelectionRange(p.s, p.s); markCur(); caretVisible(); }
// ------------------------------------------------------------------ text replacement that keeps the native undo stack
function setText(t, keepSel) {
  ta.focus({preventScroll: true}); const was = ta.selectionStart;
  ta.select(); let ok = false; if (t.length + ta.value.length < 300000) { try { ok = t === '' ? document.execCommand('delete') : document.execCommand('insertText', false, t); } catch (e) { ok = false; } }          // keeps the native undo stack; far too slow for a huge text, which is set directly
  if (!ok || ta.value !== t) { ta.value = t; }
  if (keepSel) ta.setSelectionRange(Math.min(was, t.length), Math.min(was, t.length));
  onEdit();
}
// ------------------------------------------------------------------ saving (R20): state comes from answers only
const setSave = (st, retry, why) => Studio.save && Studio.save(st, retry, why);
function backup() { store.set(LS_DRAFT, JSON.stringify({text: ta.value, title: M.title, channel: M.channel, number: M.number, aspect: M.aspect, voice: M.voice, look: M.look, ts: Date.now() / 1000, base: M.lastTs})); }
function onEdit() {
  M.saveErr = ''; if (M.importErr || M.splitMsg) { M.importErr = ''; M.splitMsg = ''; showNotice(); }
  M.text = ta.value; if (M.mode === 'new') backup();
  const tooBig = bytes(M.text) > MAXB; M.tooBig = tooBig;
  M.dirty = true; clearTimeout(M.saveT); M.saveT = setTimeout(saveNow, 2000); setSave('saving');
  if (M.mode === 'open') { openCountCheck(); try { localStorage.setItem('vs-script-open:' + posKey(), JSON.stringify({text: ta.value, ts: Date.now() / 1000})); } catch (e) { /* private window */ } }
  schedule(); caretVisible();
}
function dirtyFields() { M.dirty = true; clearTimeout(M.saveT); M.saveT = setTimeout(saveNow, M.mode === 'new' ? 800 : 0); if (M.mode === 'new') { backup(); setSave('saving'); } footerSync(); }
function openCountCheck() {
  const n = parse(ta.value).length, want = M.saved.length; M.countErr = n !== want ? `This video has ${want} paragraphs; the editor has ${n}. Changing the number of paragraphs needs a new video, so this is not saved.` : '';
  showNotice();
}
function showNotice() {
  const el = $('#ss-notice'); if (!el) return; let h = '', tone = 'info';
  if (M.conflict) { tone = 'warn'; h = `<span>${ico('warn', 14)}<b>This draft was changed in another tab at ${esc(M.conflict.saved_at || '')}.</b> Your text here is not saved.</span><span class="ss-act"><button type="button" class="vs-btn vs-btn--secondary vs-btn--sm" data-act="take-theirs">Use the other text</button><button type="button" class="vs-btn vs-btn--secondary vs-btn--sm" data-act="keep-mine">Keep mine</button></span>`; }
  else if (M.confirm) { tone = 'warn'; const c = M.confirm; h = `<span>${ico('warn', 14)}<b>${esc(c.title)}</b> ${esc(c.body)}</span><span class="ss-act"><button type="button" class="vs-btn vs-btn--secondary vs-btn--sm" data-act="c-replace">${c.open ? 'Replace' : 'Replace the script'}</button>${c.open ? '' : '<button type="button" class="vs-btn vs-btn--secondary vs-btn--sm" data-act="c-append">Add at the end</button>'}<button type="button" class="vs-btn vs-btn--ghost vs-btn--sm" data-act="c-cancel">Cancel</button></span>`; }
  else if (M.countErr) { tone = 'bad'; h = `<span>${ico('warn', 14)}<b>Not saved.</b> ${esc(M.countErr)}</span><span class="ss-act"><button type="button" class="vs-btn vs-btn--secondary vs-btn--sm" data-act="restore">Restore the saved text</button></span>`; }
  else if (M.stash) { h = `<span>${ico('info', 14)}<b>A draft from ${esc(M.stash.saved_at)} is stored</b> (${parse(M.stash.text).length} paragraph${parse(M.stash.text).length === 1 ? '' : 's'}). New video started empty.</span><span class="ss-act"><button type="button" class="vs-btn vs-btn--secondary vs-btn--sm" data-act="restore-stash">Restore that draft</button><button type="button" class="vs-btn vs-btn--ghost vs-btn--sm" data-act="dismiss-stash">Dismiss</button></span>`; }
  else if (M.saveErr) { tone = 'bad'; h = `<span>${ico('warn', 14)}<b>Not saved.</b> ${esc(M.saveErr)}</span><span class="ss-act"><button type="button" class="vs-btn vs-btn--secondary vs-btn--sm" data-act="retry-save">Try again</button></span>`; }
  else if (M.importErr) { tone = 'bad'; h = `<span>${ico('warn', 14)}<b>Not imported.</b> ${esc(M.importErr)}</span><span class="ss-act"><button type="button" class="vs-btn vs-btn--ghost vs-btn--sm" data-act="dismiss-import">Dismiss</button></span>`; }
  else if (M.splitMsg) { h = `<span>${ico('info', 14)}<b>${esc(M.splitMsg)}</b></span><span class="ss-act"><button type="button" class="vs-btn vs-btn--ghost vs-btn--sm" data-act="dismiss-split">Dismiss</button></span>`; }
  else if (M.startErr) { tone = 'bad'; h = `<span>${ico('warn', 14)}<b>${esc(M.startErr)}</b></span><span class="ss-act"><button type="button" class="vs-btn vs-btn--ghost vs-btn--sm" data-act="dismiss-err">Dismiss</button></span>`; }
  const was = el.hidden; if (el.dataset.h === h) return; el.dataset.h = h; el.dataset.tone = tone; el.innerHTML = h; el.hidden = !h;
  if (h && was && !reduced() && el.animate) el.animate([{opacity: 0, transform: 'translateY(-4px)'}, {opacity: 1, transform: 'none'}], {duration: 200, easing: 'cubic-bezier(.2,.8,.2,1)'});
}
async function saveNow(force) {
  clearTimeout(M.saveT); if (!M.dirty && !force) return; if (M.saving) { M.again = true; return; }
  if (M.mode === 'new') {
    if (M.conflict) return;
    M.saving = true; setSave('saving'); const sent = curText(); M.dirty = false; const live = ta && document.body.contains(ta);
    const r = await call({op: 'draft_put', caret: live ? ta.selectionStart : 0, scroll: live ? Math.round(scroller.scrollTop) : 0, text: sent, title: M.title, channel: M.channel, number: M.number, aspect: M.aspect, voice: M.voice, look: M.look, base_ts: M.lastTs, force: force === 'mine'});
    M.saving = false;
    if (r.conflict) { M.conflict = r.draft; M.dirty = true; setSave('error', () => saveNow(), 'changed in another tab'); showNotice(); return; }
    if (!r.ok) { M.dirty = true; setSave('error', () => saveNow(true), r.offline ? 'the server is not reachable' : r.error); }
    else { M.lastTs = r.saved_ts; if (!M.again && curText() === sent) setSave('saved'); else M.dirty = true; }
    footerSync();
  } else {
    if (M.countErr) { setSave('error', null, 'the number of paragraphs changed'); return; }
    const ps = parse(ta.value), changes = []; ps.forEach((p, i) => { if (p.t !== M.saved[i]) changes.push({i, text: p.t}); });
    if (!changes.length) { M.dirty = false; setSave('saved'); return; }
    M.saving = true; M.dirty = false; setSave('saving');
    const r = await call({op: 'edit', changes}); M.saving = false;
    if (!r.ok) { M.dirty = true; const w = r.offline ? 'the server is not reachable' : (r.error || '').replace(/^Not saved:\s*/, ''); setSave('error', () => saveNow(true), w); M.saveErr = r.offline ? '' : (r.error || ''); showNotice(); }
    else { r.video.paragraphs.forEach((t, i) => { M.saved[i] = t; }); M.audio = r.video.audio; setSave('saved'); if (parse(curText()).every((q, i) => q.t === M.saved[i])) store.del('vs-script-open:' + posKey()); M.countErr = ''; M.saveErr = ''; showNotice(); if (ta.value !== r.video.paragraphs.join('\n\n') && parse(ta.value).every((p, i) => p.t === M.saved[i])) { /* only blank-line spacing differs: fine */ } paintHints(); }
  }
  if (M.again) { M.again = false; M.dirty = true; saveNow(); }
}
// ------------------------------------------------------------------ import: clipboard, file, drop, JSON (never overwrites silently)
function offerFill(text, label, o) {
  o = o || {};
  M.importErr = '';
  if (bytes(text) > MAXB) return inlineErr(`${label} is ${Math.round(bytes(text) / 1024).toLocaleString('en')} KB; the limit is 1 MB (1,024 KB). Nothing was changed.`);
  if (!text.trim()) return inlineErr(`${label} is empty. Nothing was changed.`);
  const cur = ta.value.trim();
  if (!cur) return fillNow(text, o);
  const n = parse(ta.value).length, m = parse(text).length;
  M.confirm = {text, title: `Replace ${n} paragraph${n === 1 ? '' : 's'}?`, body: `${label} has ${m} paragraph${m === 1 ? '' : 's'}. You can undo with Ctrl Z.`, open: M.mode === 'open', o};
  showNotice();
}
async function fillNow(text, o) { M.confirm = null; showNotice(); if (o && o.stashFirst && M.mode === 'new' && curText().trim()) { M.again = false; await saveNow(true); const st = await call({op: 'draft_stash'}); if (st.ok && st.stash) toast('info', 'Your current text was kept as a stored draft', 'You can bring it back with Restore that draft.'); } setText(text.replace(/\r\n?/g, '\n')); if (o && o.fields) applyFields(o.fields); ta.setSelectionRange(0, 0); scroller.scrollTop = 0; }
function applyFields(f) { ['title', 'channel', 'number', 'aspect', 'voice'].forEach(k => { if (f[k] != null) M[k] = f[k]; }); paintSide(); dirtyFields(); }
function readFile(f) {
  return new Promise((res, rej) => {
    if (!/\.(txt|md)$/i.test(f.name)) return rej(new Error('Only .txt or .md files can be imported.'));
    if (f.size > MAXB) return rej(new Error(`That file is ${Math.round(f.size / 1024).toLocaleString('en')} KB; the limit is 1 MB (1,024 KB).`));
    if (!f.size) return rej(new Error('That file is empty.'));
    f.arrayBuffer().then(b => { try { res(new TextDecoder('utf-8', {fatal: true}).decode(b)); } catch (e) { rej(new Error('That file is not valid UTF-8 text (a binary or differently encoded file).')); } }, () => rej(new Error('The file could not be read.')));
  });
}
async function importFile(f) { try { offerFill(await readFile(f), f.name); } catch (e) { inlineErr(e.message + ' Nothing was changed.'); } }
async function pasteClip() {
  try { const t = await navigator.clipboard.readText(); offerFill(t, 'The clipboard'); }
  catch (e) { inlineErr('The browser blocked reading the clipboard. Click in the text box and press Ctrl V instead, or allow clipboard access for this page.'); ta.focus(); }
}
function jsonFill() {
  const h = $('#ss-json-h'), raw = $('#ss-json-ta').value; const bad = m => { h.textContent = m; h.hidden = false; h.setAttribute('data-err', ''); return null; };
  let d; try { d = JSON.parse(raw); } catch (e) { return bad('This is not valid JSON: ' + e.message); }
  if (d && d.section === 'script' && d.data) d = d.data;
  if (!d || typeof d !== 'object' || Array.isArray(d)) return bad('Expected one JSON object with a "paragraphs" list.');
  const known = ['title', 'paragraphs', 'text', 'channel', 'number', 'voice', 'aspect', 'look', 'sources']; const extra = Object.keys(d).filter(k => !known.includes(k)); if (extra.length) return bad(`Unknown field "${extra[0]}". Known: title, paragraphs, channel, number, voice, aspect.`);
  let text = null; if (d.paragraphs != null) { if (!Array.isArray(d.paragraphs) || !d.paragraphs.length || d.paragraphs.some(p => typeof p !== 'string' || !p.trim())) return bad('paragraphs must be a list of non-empty text.'); text = d.paragraphs.map(p => p.trim()).join('\n\n'); } else if (typeof d.text === 'string') text = d.text; else return bad('Missing "paragraphs" (a list of text).');
  const f = {}; if (d.title != null) { if (typeof d.title !== 'string' || !d.title.trim()) return bad('title must be text.'); f.title = d.title.trim().slice(0, 120); }
  if (d.channel != null) { if (typeof d.channel !== 'string' || !d.channel.trim()) return bad('channel must be text.'); f.channel = d.channel.trim(); }
  if (d.number != null) { if (!Number.isInteger(d.number) || d.number < 1 || d.number > 999) return bad('number must be a whole number from 1 to 999.'); f.number = d.number; }
  if (d.aspect != null) { if (!['16:9', '9:16'].includes(d.aspect)) return bad('aspect must be "16:9" or "9:16".'); f.aspect = d.aspect; }
  if (d.voice != null) { if (typeof d.voice !== 'string') return bad('voice must be text.'); if (d.voice && !M.I.voices.some(v => v.id === d.voice)) return bad(`The voice "${d.voice}" was not found. Voices: ${M.I.voices.map(v => v.id).join(', ') || 'none saved yet'}.`); f.voice = d.voice; }
  return {text, fields: M.mode === 'open' ? {} : f};
}
// ------------------------------------------------------------------ clean, split
async function doClean() {
  const b = $('#ss-clean'); VS.busy(b, true); const before = ta.value; const r = await call({op: 'clean', text: before}); VS.busy(b, false);
  if (!r.ok) { toast('error', 'Could not clean the text', r.error); return; }
  if (!r.changed) { toast('info', 'Nothing to clean', 'No smart quotes, odd spaces or hidden characters found.'); return; }
  setText(r.text, true);
  const what = r.changes.map(c => `${c.n} ${c.n === 1 ? c.label.replace(/s$/, '') : c.label}`).join(', ');
  toast('ok', 'Cleaned the text', what, {action: {label: 'Undo', fn: () => { setText(before, true); }}});
  b.setAttribute('data-done', ''); setTimeout(() => b.removeAttribute('data-done'), 1200);
}
async function openSplit() {
  const dlg = document.getElementById('ss-dlg-split'); const b = $('#ss-split'); VS.busy(b, true); const text = ta.value; const r = await call({op: 'split', text, max_words: M.maxWords}); VS.busy(b, false);
  if (!r.ok) { toast('error', 'Could not look for splits', r.error); return; }
  const sug = r.suggestions; M.splitFor = {text, sug};
  document.getElementById('ss-split-d').textContent = sug.length ? `${sug.length} paragraph${sug.length === 1 ? ' is' : 's are'} longer than ${r.max_words} words. Cuts are suggested at sentence ends only. Untick what you want to keep as it is.` : `No paragraph is longer than ${r.max_words} words, so there is nothing to split. You can change the limit in Script settings.`;
  document.getElementById('ss-splits').innerHTML = sug.map((s, k) => `<div class="ss-sg"><label class="vs-check"><input type="checkbox" data-k="${k}" ${s.one_sentence ? 'disabled' : 'checked'}><span class="vs-check__box"><svg viewBox="0 0 14 14"><path d="M2.5 7.5l3 3 6-6.5"/></svg></span><b>Paragraph ${s.index + 1}</b> <span class="vs-num">${s.words} words</span></label>
    ${s.one_sentence ? `<p class="ss-note">One very long sentence: there is no safe cut at a sentence end. Shorten it by hand.</p>` : `<ol class="ss-parts">${s.parts.map(p => `<li><span class="vs-num">${wordsOf(p)} words</span>${esc(p.length > 150 ? p.slice(0, 150) + '…' : p)}</li>`).join('')}</ol>`}</div>`).join('');
  const go = document.getElementById('ss-split-go'); go.disabled = !sug.some(s => !s.one_sentence); if (go.disabled) go.setAttribute('data-vs-tip', 'Nothing can be split'); else go.removeAttribute('data-vs-tip');
  VS.init(dlg); VS.open(dlg, b);
}
function applySplit() {
  const f = M.splitFor; if (!f) return; const boxes = $$('#ss-splits input[type=checkbox]', document); const chosen = boxes.filter(c => c.checked).map(c => f.sug[+c.dataset.k]);
  const cur = ta.value; if (cur !== f.text) { toast('error', 'The text changed meanwhile', 'Open Split long paragraphs again.'); VS.close(document.getElementById('ss-dlg-split')); return; }
  const ps = parse(cur); let out = cur, shift = 0, n = 0;
  chosen.forEach(s => { const p = ps[s.index]; if (!p) return; const parts = s.parts.join('\n\n'); out = out.slice(0, p.s + shift) + parts + out.slice(p.e + shift); shift += parts.length - (p.e - p.s); n++; });
  VS.close(document.getElementById('ss-dlg-split')); if (!n) return;
  setText(out, true); toast('ok', `Split ${n} paragraph${n === 1 ? '' : 's'}`, 'Undo with Ctrl Z.');
}
// ------------------------------------------------------------------ move a paragraph (Alt Up / Alt Down)
function moveParagraph(dir) {
  if (M.mode === 'open') { toast('info', 'Paragraphs cannot be moved after the video exists', 'The voice clips belong to their paragraph. Start a new video to reorder.'); return; }
  const text = ta.value, ps = parse(text), k = M.curPara, j = k + dir; if (k < 0 || j < 0 || j >= ps.length) return;
  const a = ps[Math.min(k, j)], b = ps[Math.max(k, j)], mid = text.slice(a.e, b.s);
  const caretOff = ta.selectionStart - ps[k].s; const out = text.slice(0, a.s) + b.t + mid + a.t + text.slice(b.e);
  setText(out); const np = parse(out)[j]; if (np) ta.setSelectionRange(np.s + Math.max(0, Math.min(caretOff, np.e - np.s)), np.s + Math.max(0, Math.min(caretOff, np.e - np.s))); markCur(); caretVisible();
}
// ------------------------------------------------------------------ start process
function problem() {
  if (M.mode !== 'new') return null;
  if (M.starting) return 'Creating the video';
  if (M.tooBig) return 'The script is over 1 MB. Cut it down.';
  if (!ta.value.trim()) return 'Paste a script first';
  const big = M.paras.findIndex(p => p.t.length > ((M.I.limits && M.I.limits.para_chars) || 4000)); if (big >= 0) return `Paragraph ${big + 1} is over ${I_limit()} characters. Split it with a blank line.`;
  if (M.paras.length > ((M.I.limits && M.I.limits.paras) || 2000)) return 'Too many paragraphs (at most 2,000).';
  if (!M.title.trim()) return 'Give the video a title';
  if (!M.channel.trim()) return 'Choose a channel';
  if (!online()) return 'The server is not reachable';
  if (M.conflict) return 'Resolve the draft conflict above first';
  if (M.confirm) return 'Answer the question above first (Replace, Add at the end or Cancel)';
  return null;
}
function startReason() { /* the footer shows it */ footerSync(); }
function footerSync() {
  const v = Studio.view ? Studio.view() : {}; if (!(v.page === 'video' && v.step === 'script') || !$('#ss-ta')) return;
  const next = document.getElementById('ft-next'), l1 = document.getElementById('ft-1'), l2 = document.getElementById('ft-2'); if (!next) return;
  if (M.mode === 'new') {
    const pr = problem(), n = M.paras.length, w = M.words || 0;
    if (n) { l1.innerHTML = `<b class="tone-info">Ready</b> ${n} paragraph${n === 1 ? '' : 's'}, ${w.toLocaleString('en')} word${w === 1 ? '' : 's'}`; l2.innerHTML = `<b>Next</b> Nothing is created yet. Start process makes the video and opens Voice.`; }
    const lab = document.getElementById('ft-next-l');
    if (M.starting) { next.disabled = true; next.setAttribute('aria-busy', 'true'); next.removeAttribute('data-vs-tip'); lab.textContent = `Creating ${M.phase} of 3`; }
    else { next.removeAttribute('aria-busy'); lab.textContent = 'Start process'; next.disabled = !!pr; if (pr) { next.setAttribute('data-vs-tip', pr); next.setAttribute('aria-describedby', 'ft-why-t'); const wt = document.getElementById('ft-why-t'); if (wt) wt.textContent = pr; const wy = document.getElementById('ft-why'); if (wy) wy.hidden = false; } else { next.removeAttribute('data-vs-tip'); next.removeAttribute('aria-describedby'); const wt = document.getElementById('ft-why-t'); if (wt) wt.textContent = 'This is the first step'; } }
  }
}
async function start() {
  if (M.mode !== 'new' || M.starting) return; const pr = problem();
  if (pr) { toast('info', 'Start process is not ready', pr); if (!M.title.trim()) { const t = $('#ss-title'); t && t.focus(); } return; }
  const s = Object.assign({}, M.I.settings || {});
  if (s.split_on_start && !M.splitAsked) { M.splitAsked = true; const r = await call({op: 'split', text: ta.value, max_words: M.maxWords}); if (r.ok && r.suggestions.some(x => !x.one_sentence)) { M.startAfterSplit = true; await openSplit(); toast('info', 'Review the splits, then press Start process again'); return; } }
  M.splitAsked = false; M.starting = true; M.phase = 1; M.startErr = ''; M.nonce = M.nonce || (Date.now() + '-' + Math.random().toString(36).slice(2)); footerSync(); showNotice();
  const fields = {channel: M.channel, number: M.number, title: M.title, voice: M.voice, look: M.look, aspect: M.aspect, text: ta.value, clean: false, nonce: M.nonce};
  let r = await call(Object.assign({op: 'check'}, fields));
  if (r.ok) { M.phase = 2; footerSync(); r = await call(Object.assign({op: 'create'}, fields)); if (r && r.loading && Studio.waitModel && await Studio.waitModel(r.loading)) r = await call(Object.assign({op: 'create'}, fields)); }          // the voice model was unloaded: wait for its load (no lock held), then create (the nonce keeps it once)
  if (!r.ok) { M.starting = false; footerSync(); showErrors(r); return; }
  M.phase = 3; footerSync(); store.del(LS_DRAFT); M.dirty = false; clearTimeout(M.saveT); M.loaded = false; M.nonce = '';
  if (r.note) toast('warn', 'Created, with a note', r.note);
  try { if (Studio.refresh) await Studio.refresh(true); } catch (e) { /* the poll catches up */ }
  const b = document.querySelector('#btn-reload'); if (b) b.click();
  setSave('saved'); toast('ok', `Created "${r.title}"`, `${r.paragraphs} paragraph${r.paragraphs === 1 ? '' : 's'}.${r.cleaned ? ` Cleaned ${r.cleaned} smart quote, space or hidden-character spots first.` : ''} Next: make the voice clips.`);
  M.starting = false; footerSync(); const nb = document.getElementById('ft-next'); if (nb) nb.removeAttribute('aria-busy'); Studio.go('video', 'voice');
}
function showErrors(r) {
  if (r.offline) { M.startErr = 'The server did not answer. Nothing was created. Your text is kept as a draft.'; showNotice(); return; }
  const e = r.errors || {}; let first = null;
  const set = (id, hid, m, wrap) => { const h = $(hid); if (h) { h.textContent = m; h.hidden = false; h.setAttribute('data-err', ''); } const w = wrap && $(wrap); if (w) w.setAttribute('data-invalid', ''); first = first || id; };
  if (e.title) set('#ss-title', '#ss-title-h', e.title, '#ss-title-w'); if (e.channel) set(M.channel && $('#ss-ch') ? '#ss-ch button' : '#ss-chnew-in', '#ss-ch-h', e.channel, '#ss-chnew'); if (e.number) set('#ss-no', '#ss-ch-h', e.number);
  if (e.voice) set('#ss-vo button', '#ss-vo-h', e.voice); if (e.look) set('#ss-look button', '#ss-look-why', e.look); if (e.text) { M.startErr = e.text; showNotice(); if (e.para != null) gotoPara(e.para); first = first || '#ss-ta'; }
  if (!Object.keys(e).length) { M.startErr = r.error || 'The video could not be created.'; showNotice(); }
  const t = first && $(first); if (t) t.focus();
}
// ------------------------------------------------------------------ side panel + fields
function paintSide() {
  if (M.mode !== 'new' || !$('#ss-side')) return;
  const want = {title: M.title, channel: M.channel, number: M.number, voice: M.voice, look: M.look, aspect: M.aspect};     // the controls' own change handlers rewrite M while they are driven below
  const t = $('#ss-title'); if (t && t.value !== want.title) t.value = want.title;
  const ch = $('#ss-ch'); if (ch) { const opts = $$('[role=option]', ch), has = opts.some(o => o.dataset.value === want.channel), val = has ? want.channel : (want.channel ? '__new' : ''); const target = opts.find(o => o.dataset.value === val); if (target && ch.dataset.value !== val) target.click(); const chn = $('#ss-chnew'); chn.hidden = val !== '__new'; if (val === '__new') $('#ss-chnew-in').value = want.channel; }
  const vo = $('#ss-vo'); if (vo) { const o = $$('[role=option]', vo).find(x => x.dataset.value === want.voice); if (o && vo.dataset.value !== want.voice) o.click(); }
  const lo = $('#ss-look'); if (lo) { const o = $$('[role=option]', lo).find(x => x.dataset.value === (want.look || '')); if (o && lo.dataset.value !== (want.look || '')) o.click(); }
  const f = $('#ss-fmt'); if (f) { const bt = $$('[role=radio]', f).find(x => x.dataset.value === want.aspect); if (bt && bt.getAttribute('aria-checked') !== 'true') bt.click(); }
  Object.assign(M, want, {numberTouched: true}); const no = $('#ss-no'); if (no) no.value = want.number;
}
function wireSide() {
  const T = $('#ss-title'); const open = M.mode === 'open';
  if (!open) {
    T.addEventListener('input', () => { M.title = T.value; clearInv('#ss-title-w', '#ss-title-h'); dirtyFields(); });
    const ch = $('#ss-ch'), chn = $('#ss-chnew'), chi = $('#ss-chnew-in'), no = $('#ss-no');
    const showNew = () => { const v = ch.dataset.value; const on = v === '__new'; if (chn.hidden === on) { chn.hidden = !on; if (on && !reduced()) chn.animate([{opacity: 0, transform: 'translateY(-4px)'}, {opacity: 1, transform: 'none'}], {duration: 200}); if (on) setTimeout(() => chi.focus(), 30); } if (v && v !== '__new') { M.channel = v; const c = M.I.channels.find(x => x.name === v); if (c && !M.numberTouched) { M.number = c.next; no.value = c.next; } } else if (v === '__new') M.channel = chi.value; };
    ch.addEventListener('vs:change', () => { showNew(); clearInv(null, '#ss-ch-h'); dirtyFields(); }); chi.addEventListener('input', () => { M.channel = chi.value; clearInv(null, '#ss-ch-h'); dirtyFields(); });
    no.addEventListener('input', () => { M.numberTouched = true; M.number = Math.max(1, Math.min(999, parseInt(no.value, 10) || 1)); clearInv(null, '#ss-ch-h'); dirtyFields(); });
    $('#ss-vo').addEventListener('vs:change', e => { M.voice = e.detail.value || ''; dirtyFields(); });
    const lkSel = $('#ss-look'); if (lkSel) lkSel.addEventListener('vs:change', e => { M.look = e.detail.value || ''; dirtyFields(); });
    if (ch.dataset.value === '__new') chn.hidden = false;
  }
  $('#ss-fmt').addEventListener('vs:change', async e => {
    const v = e.detail.value; if (open) { const r = await call({op: 'format', aspect: v}); if (!r.ok) { setSave('error', null, r.offline ? 'the server is not reachable' : r.error); toast('error', 'The format was not changed', r.error); const b = $$('[role=radio]', $('#ss-fmt')).find(x => x.dataset.value === M.vaspect); b && b.click(); } else { M.vaspect = v; setSave('saved'); } } else { M.aspect = v; dirtyFields(); }
  });
  $('#ss-adv').onclick = () => Studio.openInspector && Studio.openInspector('script', {}, {opener: $('#ss-adv')});
}
function clearInv(w, h) { if (w) { const e = $(w); e && e.removeAttribute('data-invalid'); } if (h) { const e = $(h); if (e && !e.dataset.keep && M.mode === 'new') { e.hidden = true; e.removeAttribute('data-err'); } } }
// ------------------------------------------------------------------ wiring of the whole page
function ensureModals() { if (document.getElementById('ss-modals')) return; const d = document.createElement('div'); d.id = 'ss-modals'; d.innerHTML = modalsHtml(); document.body.appendChild(d); __mine.push(() => d.remove()); VS.init(d); wireModals(); }          // also at load: the drop overlay is needed on Home, before this page was ever opened
async function wire(layer) {
  M.mode = Studio.state && Studio.state() && Studio.state().open ? 'open' : 'new';
  const fresh = !!Studio.fresh; Studio.fresh = false; M.freshNow = fresh;
  clearTimeout(M.saveT);
  if (M.mode === 'new' && M.loaded) { for (let i = 0; i < 80 && M.saving; i++) await new Promise(r => setTimeout(r, 50)); if (M.dirty && M.text) { M.again = false; await saveNow(true); } }          // a write that the blur started is awaited too          // the typed text is on the server BEFORE it is stashed or cleared
  if (!layer.querySelector('#ss')) return;
  ensureModals();
  const same = M.loaded && M.modeLoaded === M.mode && !fresh && M.mode === 'new' && ta !== null;
  if (!same) {
    const r = await call({op: 'init'});
    if (!layer.querySelector('#ss')) return;
    if (!r.ok) {
      const loc = M.mode === 'new' ? readBackup() : null;
      if (!loc) { layer.querySelector('#ss').innerHTML = `<div class="ss-fail" role="alert"><p><b>The Script step could not be loaded.</b> ${esc(r.error || '')}</p><button class="vs-btn vs-btn--secondary" id="ss-retry" type="button">Try again</button></div>`; $('#ss-retry').onclick = () => wire(layer); return; }
      M.I = {channels: [], voices: [], settings: {}, limits: {bytes: MAXB, paras: 2000, para_chars: 4000}, draft: null}; M.offlineInit = true;
    } else { M.I = r; M.offlineInit = false; }
    M.maxWords = (M.I.settings && M.I.settings.split_max_words) || 120; M.hintsOn = !(M.I.settings && M.I.settings.show_hints === false);
    M.conflict = null; M.confirm = null; M.stash = null; M.startErr = ''; M.countErr = ''; M.saveErr = ''; M.nonce = '';
    M.openRestored = false;
    if (!M.voice && M.I.default_voice && (M.I.voices || []).some(v => v.id === M.I.default_voice)) M.voice = M.I.default_voice;          // Voices page: 'Use for new videos'
    if (M.mode === 'open' && M.I.video) { const v = M.I.video; Object.assign(M, {vtitle: v.title, vchannel: v.channel, vnumber: v.number, vaspect: v.aspect, vvoice: v.voice, saved: v.paragraphs.slice(), audio: v.audio}); M.text = v.paragraphs.join('\n\n'); try { const pend = JSON.parse(store.get('vs-script-open:' + posKey()) || 'null'); if (pend && typeof pend.text === 'string' && pend.text !== M.text && parse(pend.text).length === v.paragraphs.length) { M.text = pend.text; M.openRestored = true; } else store.del('vs-script-open:' + posKey()); } catch (e) { /* ignore a broken copy */ } }
    else {
      M.lastTs = 0; M.conflict = null; M.dirty = false;
      if (fresh && M.I.draft && M.I.draft.text.trim()) { const s = await call({op: 'draft_stash'}); if (s.ok && s.stash) M.stash = s.stash; M.I.draft = null; store.del(LS_DRAFT); }
      const d = M.I.draft, loc = readBackup(); let use = d;
      if (loc && !fresh && (!d || (loc.ts > (d.saved_ts || 0) + 0.5 && loc.text !== d.text))) { use = Object.assign({}, loc, {fromLocal: true}); }
      Object.assign(M, {text: '', title: '', channel: '', number: (M.I.channels[0] || {next: 1}).next, aspect: '16:9', voice: '', look: lastLook()});          // UX-02: the default is the look used last
      if (use) Object.assign(M, {text: use.text || '', title: use.title || '', channel: use.channel || '', number: use.number || 1, aspect: use.aspect || '16:9', voice: use.voice || '', look: use.look || ''});
      else if (M.I.channels.length) { /* no channel is chosen for the person: the select shows its placeholder */ }
      M.pos = use && !use.fromLocal ? {caret: use.caret || 0, top: use.scroll || 0} : null; M.lastTs = d ? d.saved_ts || 0 : 0; M.numberTouched = !!use;
      if (fresh && Studio.pendingKind === 'short') M.aspect = '9:16';
      M.pendingLocal = !!(use && use.fromLocal);
    }
    M.loaded = true; M.modeLoaded = M.mode;
  }
  buildPage(layer);
}
function readBackup() { try { const d = JSON.parse(store.get(LS_DRAFT) || 'null'); return d && typeof d.text === 'string' && d.text.trim() ? d : null; } catch (e) { return null; } }
function posKey() { return M.mode === 'open' ? 'v:' + ((M.I && M.I.video && M.I.video.id) || '') : 'new'; }
function savePos() { if (!ta || !scroller) return; try { sessionStorage.setItem('vs-script-pos', JSON.stringify({k: posKey(), caret: ta.selectionStart, top: Math.round(scroller.scrollTop)})); } catch (e) { /* private window */ } }
function restorePos(fresh) {          // F5 / coming back: caret and scroll where they were (this tab: sessionStorage; a draft also keeps them in its file)
  if (fresh) return; let p = null; try { p = JSON.parse(sessionStorage.getItem('vs-script-pos') || 'null'); } catch (e) { p = null; }
  if (!p || p.k !== posKey()) p = M.mode === 'new' ? M.pos : null; if (!p) return;
  const c = Math.max(0, Math.min(p.caret || 0, ta.value.length)); ta.setSelectionRange(c, c); scroller.scrollTop = p.top || 0; markCur();
}
function buildPage(layer) {
  const fresh0 = !!M.freshNow; M.freshNow = false;
  const body = layer.querySelector('#ss-body'), skel = layer.querySelector('#ss-skel'); body.innerHTML = bodyHtml(); VS.init(body);
  ta = $('#ss-ta'); mirror = $('#ss-mirror'); scroller = $('#ss-scroll'); numsEl = $('#ss-nums'); hintsEl = $('#ss-hints');
  ta.value = M.text; skel.hidden = true; body.hidden = false;
  if (ro) ro.disconnect(); if (window.ResizeObserver) { let w0 = 0, rq = 0; ro = new ResizeObserver(() => { const w = mirror.clientWidth; if (w === w0) return; w0 = w; cancelAnimationFrame(rq); rq = requestAnimationFrame(remeasure); }); ro.observe(mirror); __mine.push(() => ro && ro.disconnect()); }
  if (enterAnim && !reduced()) { body.animate([{opacity: 0, transform: 'translateY(6px)'}, {opacity: 1, transform: 'none'}], {duration: 260, easing: 'cubic-bezier(.2,.8,.2,1)'}); }
  if (M.mode === 'open') { const vb = $('#ss-vo .vs-select__btn'); if (vb) { vb.disabled = true; vb.setAttribute('aria-describedby', 'ss-vo-h'); } }
  const lk = $('#ss-look .vs-select__btn'); if (lk && M.mode === 'open') { lk.disabled = true; lk.setAttribute('aria-describedby', 'ss-look-why'); }
  wireSide();
  ta.addEventListener('input', () => { clearErr(); onEdit(); });
  ta.addEventListener('keydown', onTaKey);
  ta.addEventListener('keyup', e => { if (e.key.startsWith('Arrow') || e.key === 'Home' || e.key === 'End' || e.key === 'PageUp' || e.key === 'PageDown') { markCur(); caretVisible(); } });
  ta.addEventListener('click', () => { markCur(); savePos(); });
  let posT = 0; scroller.addEventListener('scroll', () => { clearTimeout(posT); posT = setTimeout(savePos, 250); }, {passive: true}); ta.addEventListener('keyup', () => { clearTimeout(posT); posT = setTimeout(savePos, 250); });
  ta.addEventListener('blur', () => { if (M.dirty) saveNow(); });
  $('#ss-clip').onclick = pasteClip; $('#ss-file').onclick = () => $('#ss-file-in').click(); $('#ss-file-in').onchange = e => { const f = e.target.files[0]; e.target.value = ''; if (f) importFile(f); };
  $('#ss-json').onclick = () => { document.getElementById('ss-json-h').hidden = true; VS.open(document.getElementById('ss-dlg-json'), $('#ss-json')); };
  $('#ss-clean').onclick = doClean; $('#ss-split').onclick = () => { if (M.mode === 'open') { toast('info', 'Splitting needs a new video', 'The number of paragraphs is fixed once the video exists.'); return; } openSplit(); };
  if (M.mode === 'open') { const sb = $('#ss-split'); sb.disabled = true; sb.setAttribute('data-vs-tip', 'The number of paragraphs is fixed after the video exists'); }
  $('#ss-notice').addEventListener('click', onNotice); $('#ss-hintpop').addEventListener('click', e => { const b = e.target.closest('[data-para]'); if (b) { VS.close && document.querySelector('.vs-pop[data-open]') && document.dispatchEvent(new KeyboardEvent('keydown', {key: 'Escape'})); gotoPara(+b.dataset.para); } });
  const card = $('.ss-card'); ['dragenter', 'dragover'].forEach(t => card.addEventListener(t, e => { if ([...(e.dataTransfer.types || [])].includes('Files')) { e.preventDefault(); card.classList.add('is-over'); } }));
  card.addEventListener('dragleave', e => { if (!card.contains(e.relatedTarget)) card.classList.remove('is-over'); });
  card.addEventListener('drop', e => { card.classList.remove('is-over'); const f = e.dataTransfer.files && e.dataTransfer.files[0]; if (f) { e.preventDefault(); e.stopPropagation(); importFile(f); } });
  if (M.pendingImport) { const pi = M.pendingImport; M.pendingImport = null; offerFill(pi.text, pi.name); }
  showNotice(); renderDoc(); restorePos(fresh0); M.hintsOn = !(M.I.settings && M.I.settings.show_hints === false); setTimeout(() => { scroller && ta && ta.focus({preventScroll: true}); }, 0);
  if (M.openRestored) { M.openRestored = false; M.dirty = true; toast('info', 'Restored your last edits', 'They had not reached the server when the page was closed. Saving them now.'); saveNow(true); }
  if (M.mode === 'new' && M.pendingLocal) { M.pendingLocal = false; M.dirty = true; saveNow(true); }
  footerSync();
}
function clearErr() { M.startErr = ''; if ($('#ss-notice') && !M.conflict && !M.confirm && !M.countErr && !M.stash) showNotice(); }
function onNotice(e) {
  const b = e.target.closest('[data-act]'); if (!b) return; const a = b.dataset.act;
  if (a === 'c-cancel') { M.confirm = null; }
  else if (a === 'c-replace') { const c = M.confirm; fillNow(c.text, c.o); return; }
  else if (a === 'c-append') { const c = M.confirm; M.confirm = null; showNotice(); setText(ta.value.replace(/\s+$/, '') + '\n\n' + c.text.replace(/\r\n?/g, '\n')); return; }
  else if (a === 'restore') { M.countErr = ''; setText(M.saved.join('\n\n')); M.dirty = false; setSave('saved'); }
  else if (a === 'dismiss-stash') { M.stash = null; }
  else if (a === 'restore-stash') { const d = M.stash; M.stash = null; showNotice(); if (d) offerFill(d.text, 'The stored draft', {fields: {title: d.title || M.title, channel: d.channel || M.channel, number: d.number || M.number, aspect: d.aspect || M.aspect, voice: d.voice || ''}, stashFirst: true}); return; }
  else if (a === 'dismiss-err') { M.startErr = ''; }
  else if (a === 'dismiss-import') { M.importErr = ''; }
  else if (a === 'dismiss-split') { M.splitMsg = ''; }
  else if (a === 'retry-save') { M.saveErr = ''; showNotice(); saveNow(true); return; }
  else if (a === 'take-theirs') { const d = M.conflict; M.conflict = null; M.lastTs = d.saved_ts || 0; Object.assign(M, {title: d.title || '', channel: d.channel || '', number: d.number || 1, aspect: d.aspect || '16:9', voice: d.voice || ''}); setText(d.text); paintSide(); M.dirty = false; setSave('saved'); }
  else if (a === 'keep-mine') { M.conflict = null; saveNow('mine'); }
  showNotice();
}
function wireModals() {
  const g = id => document.getElementById(id);                         // the kit moves an opened dialog into its own layer, so look it up by id, never inside #ss-modals
  g('ss-split-go').onclick = applySplit;
  g('ss-json-go').onclick = () => { const r = jsonFill(); if (!r) return; VS.close(g('ss-dlg-json')); if (M.mode === 'open') { applyJsonOpen(r.text); return; } offerFill(r.text, 'The pasted JSON', {fields: r.fields}); };
  g('ss-json-ta').addEventListener('input', () => { const h = g('ss-json-h'); if (h) h.hidden = true; });
}
async function applyJsonOpen(text) {
  const ps = text.split(/\n\n/).map(s => s.trim()).filter(Boolean);
  const r = await call({op: 'paste', text: JSON.stringify({section: 'script', name: '', data: {title: M.vtitle, paragraphs: ps}})});
  if (!r.ok) { toast('error', 'The JSON was not applied', r.error); return; }
  r.video.paragraphs.forEach((t, i) => { M.saved[i] = t; }); setText(r.video.paragraphs.join('\n\n')); M.dirty = false; setSave('saved'); toast('ok', 'Applied', (r.toast && r.toast.text) || '');
}
// ------------------------------------------------------------------ whole-page drag and drop of a file (Home or the editor starts a new video)
let dragDepth = 0;
const isFile = e => [...((e.dataTransfer && e.dataTransfer.types) || [])].includes('Files');
const dropAllowed = () => { const v = Studio.view ? Studio.view() : {}; return v.page === 'home'; };
on(document, 'dragenter', e => { if (isFile(e) && dropAllowed()) { dragDepth++; const o = document.getElementById('ss-drop'); if (o) o.hidden = false; e.preventDefault(); } });
on(document, 'dragover', e => { if (isFile(e) && dropAllowed()) e.preventDefault(); });
on(document, 'dragleave', e => { if (isFile(e) && dropAllowed()) { dragDepth = Math.max(0, dragDepth - 1); if (!dragDepth) { const o = document.getElementById('ss-drop'); if (o) o.hidden = true; } } });
on(document, 'drop', async e => {
  const o = document.getElementById('ss-drop'); if (o) o.hidden = true; dragDepth = 0; if (!isFile(e) || !dropAllowed()) return; e.preventDefault();
  const f = e.dataTransfer.files && e.dataTransfer.files[0]; if (!f) return;
  try { const text = await readFile(f); M.pendingImport = {text, name: f.name}; M.loaded = false; if (Studio.newVideo) await Studio.newVideo(); } catch (err) { toast('error', 'Not imported', err.message + ' Nothing was changed.'); }
});
// ------------------------------------------------------------------ Shift+Enter = new paragraph (v3-25)
// Whitespace run around an offset: where it starts/ends and how many line breaks it holds (so we never pile up blank lines and never make an empty paragraph).
function wsBack(t, i) { let n = 0; while (i > 0 && ISWS.test(t[i - 1])) { i--; if (t[i] === '\n') n++; } return {at: i, nl: n}; }
function wsFwd(t, i) { let n = 0; while (i < t.length && ISWS.test(t[i])) { if (t[i] === '\n') n++; i++; } return {at: i, nl: n}; }
// Plan the edit for a caret/selection [s, e): returns {a, b, ins} (replace text[a:b] by ins) or null when nothing should change.
function splitPlan(t, s, e) {
  const sel = e > s;
  while (s > 0 && (t[s - 1] === ' ' || t[s - 1] === '\t')) s--;                 // spaces/tabs before the caret on that line
  while (e < t.length && (t[e] === ' ' || t[e] === '\t')) e++;                  // ... and after it
  const L = wsBack(t, s), R = wsFwd(t, e);
  const lBlock = L.at === 0 || L.nl >= 2, rBlock = R.nl >= 2;                  // paragraph start (or text start) / paragraph end: a break is already there
  const a = lBlock ? s : L.at, b = rBlock ? e : (R.at === t.length ? e : R.at);   // one single line break next to the caret is swallowed so the result is exactly one blank line
  if (lBlock || rBlock) return sel && b > a ? {a, b, ins: ''} : null;
  return {a, b, ins: '\n\n'};
}
function onTaKey(e) {
  if (e.key !== 'Enter' || !e.shiftKey || e.ctrlKey || e.altKey || e.metaKey) return;
  if (e.isComposing || e.keyCode === 229) return;                              // IME: the composition owns Enter
  e.preventDefault();
  if (M.mode === 'open') { M.splitMsg = 'This video already has voice clips: the number of paragraphs cannot change.'; showNotice(); return; }
  splitHere();
}
function splitHere() {
  const t = ta.value, pl = splitPlan(t, ta.selectionStart, ta.selectionEnd); if (!pl) return;
  if (bytes(t) - (pl.b - pl.a) + 2 > MAXB) { toast('error', 'That would make the script over 1 MB'); return; }
  ta.setSelectionRange(pl.a, pl.b); let ok = false;
  try { ok = pl.ins === '' ? document.execCommand('delete') : document.execCommand('insertText', false, pl.ins); } catch (x) { ok = false; }      // native undo: one Ctrl+Z undoes the split
  if (!ok || ta.value !== t.slice(0, pl.a) + pl.ins + t.slice(pl.b)) { ta.value = t.slice(0, pl.a) + pl.ins + t.slice(pl.b); ta.setSelectionRange(pl.a + pl.ins.length, pl.a + pl.ins.length); clearErr(); onEdit(); }          // execCommand fires the input event itself (clearErr + onEdit): only the direct-set fallback calls them
  markCur();
}
// ------------------------------------------------------------------ keys, frame hooks
function active() { const v = Studio.view ? Studio.view() : {}; return v.page === 'video' && v.step === 'script' && !!ta && document.body.contains(ta); }
on(document, 'keydown', e => {          // Escape closes the inline question / error first (capture phase: the frame handles Esc too)
  if (e.key === 'Escape' && active() && (M.confirm || M.importErr || M.startErr) && !document.querySelector('.vs-modal:not([hidden]), .vs-pop[data-open]')) { M.confirm = null; M.importErr = ''; M.startErr = ''; showNotice(); footerSync(); e.preventDefault(); e.stopPropagation(); }
}, true);
on(document, 'keydown', e => {
  if (!active() || document.querySelector('.vs-modal:not([hidden])')) return;
  if (e.ctrlKey && !e.shiftKey && e.key === 'Enter') { e.preventDefault(); start(); }
  else if (e.altKey && (e.key === 'ArrowUp' || e.key === 'ArrowDown') && document.activeElement === ta) { e.preventDefault(); moveParagraph(e.key === 'ArrowUp' ? -1 : 1); }
  else if (e.ctrlKey && e.shiftKey && (e.key === 'V' || e.key === 'v')) { e.preventDefault(); if (document.activeElement === ta) { navigator.clipboard.readText().then(t => { ta.setRangeText ? 0 : 0; const s = ta.selectionStart, en = ta.selectionEnd; if (bytes(ta.value) - (en - s) + bytes(t) > MAXB) { toast('error', 'That would make the script over 1 MB'); return; } document.execCommand('insertText', false, t.replace(/\r\n?/g, '\n')); onEdit(); }, () => toast('info', 'The browser blocked reading the clipboard', 'Press Ctrl V instead.')); } else pasteClip(); }
});
on(window, 'beforeunload', () => { if (M.mode === 'new' && ta && M.dirty) backup(); });
const flushNow = () => { if (ta && document.body.contains(ta) && M.dirty && !M.saving) saveNow(true); };
on(window, 'pagehide', flushNow); on(document, 'visibilitychange', () => { if (document.visibilityState === 'hidden') flushNow(); });
let __alive = true; __mine.push(() => { __alive = false; });
Studio.conn && Studio.conn.on && Studio.conn.on(ev => { if (!__alive) return; if (ev === 'online' && ta && document.body.contains(ta) && M.mode === 'new' && M.dirty) saveNow(true); footerSync(); });          // back online: the unsaved text goes to the server by itself
const unsavedHook = () => !!(ta && document.body.contains(ta) && (M.starting || M.dirty || M.saving || M.conflict || M.countErr));          // joins the frame's tab-close guard (settings.js has its own)
Studio.unsavedHooks = (Studio.unsavedHooks || []).filter(f => !f.__ss); unsavedHook.__ss = 1; Studio.unsavedHooks.push(unsavedHook); __mine.push(() => { Studio.unsavedHooks = (Studio.unsavedHooks || []).filter(f => f !== unsavedHook); });
Studio.startProcess = () => start();
ensureModals();
Studio.scriptStep = {html, wire, _parse: parse, _state: M};
Studio.drawHooks = (Studio.drawHooks || []).filter(f => f.__ss !== 1); const hook = () => footerSync(); hook.__ss = 1; Studio.drawHooks.push(hook); __mine.push(() => { Studio.drawHooks = (Studio.drawHooks || []).filter(f => f !== hook); });
// the page keys appear in the frame's shortcuts overlay (the frame does not know page keys)
(function addHelp() { const dl = document.querySelector('#help-dlg dl.sh-rows'); if (!dl || dl.querySelector('[data-ss]')) return; const add = (k, d) => { const x = document.createElement('div'); x.setAttribute('data-ss', ''); x.innerHTML = `<dt>${k}</dt><dd>${d}</dd>`; dl.appendChild(x); __mine.push(() => x.remove()); }; add('Ctrl Enter', 'Script step: Start process'); add('Ctrl Shift V', 'Script step: paste the clipboard as plain text'); add('Alt Up / Alt Down', 'Script step: move the paragraph you are in'); })();
Studio.addCommands && Studio.addCommands('scriptstep', () => {
  const here = active(), neu = M.mode === 'new';
  return [{g: 'Do', label: 'Start process', hint: 'Script', kbd: 'Ctrl Enter', ok: here && neu && !problem(), why: !here ? 'Open the Script step first' : !neu ? 'The video already exists' : problem(), run: () => start()},
    {g: 'Do', label: 'Paste the script from the clipboard', hint: 'Script', ok: here, why: 'Open the Script step first', run: () => pasteClip()},
    {g: 'Do', label: 'Clean quotes & spaces', hint: 'Script', ok: here && online(), why: !here ? 'Open the Script step first' : 'The server is not reachable', run: () => doClean()},
    {g: 'Do', label: 'Split long paragraphs', hint: 'Script', ok: here && neu && online(), why: !here ? 'Open the Script step first' : !neu ? 'The number of paragraphs is fixed after the video exists' : 'The server is not reachable', run: () => openSplit()}];
});
// first-run demo: a normal video from a short public-domain text (Vitruvius, Morgan translation 1914), deletable like any video
Studio.createDemo = async (btn) => {
  if (btn) VS.busy(btn, true);
  const r = await call({op: 'demo', nonce: 'demo-' + Date.now()});
  if (btn) VS.busy(btn, false);
  if (!r.ok) { toast('error', 'The demo could not be created', r.error || ''); return false; }
  try { if (Studio.refresh) await Studio.refresh(true); } catch (e) { /* the poll catches up */ }
  const b = document.querySelector('#btn-reload'); if (b) b.click();
  toast('ok', 'Demo video created', 'Public-domain text (Vitruvius, 1914 translation). Delete it like any video when you are done.'); Studio.go('video', 'voice'); return true;
};
