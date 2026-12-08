// Look step (IA v3, build session 7). Drawn into the frame's page layer for step "look": shell.js asks Studio.lookStep.html() and calls .wire(layer) after it.
// State lives on the server (look_api.py: saved looks + the video's look.json). This file draws it and calls server.act. The hidden preamble TEXT never reaches this page's DOM (R13):
// the prompt text from the server is kept in a closure variable for Copy; the DOM shows a hatched "hidden instructions, N lines" block. No prompt is ever sent to a paid tool.
(window.__off = window.__off || {})['look'] && window.__off['look'].forEach(f => f());
const __mine = window.__off['look'] = [];
const on = (t, ev, fn, o) => { t.addEventListener(ev, fn, o); __mine.push(() => t.removeEventListener(ev, fn, o)); };
const Studio = window.Studio = window.Studio || {}, VS = window.VS;
const U = () => Studio.ui;
const esc = s => String(s == null ? '' : s).replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
const info = (t, d) => VS.infoBtn(t, d).replace('<button ', '<button data-vs-offline-ok ');
const online = () => !(Studio.conn && Studio.conn.state !== 'connected');
const NEEDS = 'Needs the server';
const plural = (n, a, b) => `${n} ${n === 1 ? a : (b || a + 's')}`;
const toast = (kind, title, text, o) => Studio.toast && Studio.toast(Object.assign({kind, title, text: text || ''}, o || {}));
const $ = (s, r) => (r || R.root).querySelector(s), $$ = (s, r) => [...(r || R.root).querySelectorAll(s)];
const MEDIUMS = {engraving: 'Engraving / etching', oil: 'Oil painting', photo: 'Archival photograph', watercolour: 'Watercolour / ink wash', blueprint: 'Technical drawing / blueprint', fresco: 'Fresco / mural', illustration: 'Flat illustration', render3d: '3D render', cinematic: 'Cinematic still'};
const TOOLS = [['image', 'Image'], ['video', 'Video'], ['search', 'Search']];
const HEX = /^#[0-9a-f]{6}$/i;
const base = () => ((window.gradio_config && window.gradio_config.root) || location.origin).replace(/\/$/, '');

let S = null, R = null, tool = 'image', testBeat = 3, last = null, lastCopy = null, draft = null, saveT = null, drawn = '', polling = false, busyOp = '', cmp = null, confirmEl = null, pasted = false, thumbRet = null;
const alive = () => !!(R && R.root.isConnected);

async function call(a) {
  try {
    const r = await Promise.race([(window.Studio && Studio.guard ? Studio.guard('look', x => server.act(x), a) : server.act(a)), new Promise((_, rej) => setTimeout(() => rej(new Error('timeout')), 20000))]);
    if (!r || typeof r !== 'object') throw new Error('not delivered');
    Studio.ok && Studio.ok('look'); return r;
  } catch (e) { Studio.fail && Studio.fail('look'); return {ok: false, error: 'The server did not answer. Nothing was changed.', offline: true}; }
}
const save = async a => {
  Studio.save && Studio.save('saving'); const r = await call(a);
  if (r.ok === false) Studio.save && Studio.save('error', () => save(a), (r.error || '').replace(/^Not saved:\s*/i, '').slice(0, 80)); else Studio.save && Studio.save('saved');
  return r;
};

// ------------------------------------------------------------------ drawn thumbnails (from each look's own palette, not identical cards)
function thumb(lk, variant, w, h) {
  const p = lk.palette || ['#3a3228', '#d9c8a8', '#b5895b'], bg = p[1] || p[0], fg = p[0], ac = p[2] || p[1] || fg, deep = p[3] || fg, dark = lk.lighting === 'dramatic';
  w = w || 84; h = h || 52; const id = 't' + Math.random().toString(36).slice(2, 8);
  let g = '';
  const m = lk.medium;
  if (variant === 'card') g = `<rect width="${w}" height="${h}" fill="${bg}"/><rect x="${w * .12}" y="${h * .2}" width="${w * .52}" height="${h * .14}" fill="${fg}"/><rect x="${w * .12}" y="${h * .45}" width="${w * .76}" height="${h * .06}" fill="${ac}"/><rect x="${w * .12}" y="${h * .58}" width="${w * .6}" height="${h * .06}" fill="${ac}" opacity=".7"/>`;
  else if (variant === 'b') { let a = ''; for (let i = 0; i < 7; i++) a += `<path d="M${w * (.02 + i * .14)} ${h}V${h * .68}a${w * .05} ${w * .05} 0 0 1 ${w * .1} 0V${h}Z" fill="${fg}"/>`; g = `<rect width="${w}" height="${h}" fill="${bg}"/><circle cx="${w * .78}" cy="${h * .24}" r="${h * .12}" fill="${ac}"/><rect y="${h * .62}" width="${w}" height="${h * .38}" fill="${deep}"/>${a}<path d="M0 ${h * .62}H${w}" stroke="${fg}" stroke-width="2"/>`; }
  else if (m === 'blueprint') { let l = ''; for (let x = 0; x <= w; x += w / 8) l += `<path d="M${x} 0V${h}" stroke="${p[1] || '#fff'}" stroke-opacity=".25"/>`; for (let y = 0; y <= h; y += h / 5) l += `<path d="M0 ${y}H${w}" stroke="${p[1] || '#fff'}" stroke-opacity=".25"/>`; g = `<rect width="${w}" height="${h}" fill="${fg}"/>${l}<path d="M${w * .15} ${h * .8}V${h * .35}Q${w * .5} ${h * .05} ${w * .85} ${h * .35}V${h * .8}Z" fill="none" stroke="${bg}" stroke-width="1.6"/><path d="M${w * .5} ${h * .8}V${h * .2}" stroke="${ac}" stroke-width="1.2"/>`; }
  else if (m === 'photo') { let c = ''; for (let i = 0; i < 4; i++) c += `<rect x="${w * (.12 + i * .22)}" y="${h * .22}" width="${w * .1}" height="${h * .58}" fill="${fg}" opacity=".85"/>`; g = `<rect width="${w}" height="${h * .8}" fill="${bg}"/><rect y="${h * .8}" width="${w}" height="${h * .2}" fill="${deep}"/><rect x="${w * .08}" y="${h * .16}" width="${w * .84}" height="${h * .07}" fill="${ac}"/>${c}`; }
  else if (m === 'oil' || m === 'cinematic') g = `<rect width="${w}" height="${h}" fill="${fg}"/><circle cx="${w * .66}" cy="${h * .42}" r="${h * .34}" fill="${ac}" opacity=".9"/><circle cx="${w * .66}" cy="${h * .42}" r="${h * .18}" fill="${p[3] || bg}"/><path d="M0 ${h}V${h * .72}Q${w * .3} ${h * .55} ${w * .6} ${h * .78}T${w} ${h * .7}V${h}Z" fill="${deep}"/>`;
  else { let a = ''; for (let i = 0; i < 4; i++) a += `<path d="M${w * (.08 + i * .22)} ${h}V${h * .55}a${w * .08} ${w * .08} 0 0 1 ${w * .16} 0V${h}Z" fill="${bg}"/>`; g = `<rect width="${w}" height="${h}" fill="${fg}"/><rect width="${w}" height="${h * .3}" fill="${bg}" opacity=".95"/>${a}`; if (m === 'engraving') { let hh = ''; for (let y = h * .1; y < h * .3; y += 3) hh += `<path d="M0 ${y}H${w}" stroke="${fg}" stroke-opacity=".28"/>`; g += hh; } }
  if (dark) g += `<rect width="${w}" height="${h}" fill="#000" opacity=".28"/>`;
  if (lk.grain && lk.grain !== 'none') g += `<rect width="${w}" height="${h}" fill="url(#${id})" opacity="${lk.grain === 'high' ? .5 : .25}"/>`;
  return `<svg class="lp-th" viewBox="0 0 ${w} ${h}" preserveAspectRatio="xMidYMid slice" aria-hidden="true"><defs><pattern id="${id}" width="3" height="3" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r=".6" fill="#000"/></pattern></defs>${g}</svg>`;
}

// ------------------------------------------------------------------ clipboard (secure context + click; the Colab iframe may block it: UNVERIFIED -> fallback, then an honest message)
async function copyText(t) {
  try { if (navigator.clipboard && window.isSecureContext) { await navigator.clipboard.writeText(t); return true; } } catch (e) { }
  try { const ta = document.createElement('textarea'); ta.value = t; ta.setAttribute('readonly', ''); ta.style.cssText = 'position:fixed;left:-9999px;top:0'; document.body.appendChild(ta); ta.select(); const ok = document.execCommand('copy'); ta.remove(); return !!ok; } catch (e) { return false; }
}
async function copyOut(t, label, after) {
  const ok = await copyText(t);
  if (ok) { toast('ok', 'Copied', label); after && after(); } else { toast('warn', 'Could not copy', 'The browser blocked the clipboard. The text is selected in the box: press Ctrl C.'); }
  return ok;
}

// ------------------------------------------------------------------ layout
function ensureIcons() { const I = U() && U().ICON; if (!I) return; const add = {copy: '<rect x="8.5" y="8.5" width="10" height="11" rx="2"/><path d="M15.5 8.5V6.5a2 2 0 0 0-2-2h-7a2 2 0 0 0-2 2v8a2 2 0 0 0 2 2h2"/>', trash: '<path d="M5.5 7.5h13M10 7.5V5.5h4v2M7.5 7.5l.7 11a1.5 1.5 0 0 0 1.5 1.4h4.6a1.5 1.5 0 0 0 1.5-1.4l.7-11"/>', close: '<path d="M6.5 6.5l11 11M17.5 6.5l-11 11"/>', spark: '<path d="M12 4.5l1.8 5.2 5.2 1.8-5.2 1.8L12 18.5l-1.8-5.2L5 11.5l5.2-1.8z"/>', play: '<path d="M8 5.5v13l10.5-6.5z"/>'}; Object.keys(add).forEach(k => { if (!I[k]) I[k] = add[k]; }); }
function html() {
  ensureIcons();
  return `<div class="lp" id="lp" data-loading="1">
  <aside class="lp-rail" aria-label="Saved looks">
    <div class="lp-railhead"><span class="vs-cap">Saved looks${info('A saved look is one picture style. The one this video uses has a check and the word Chosen; the number says how many videos use each look. Keys 1 to 9 choose the look in that row. Manage opens Styles, where looks are renamed, copied and deleted.', 'look-saved')}</span><button class="vs-btn vs-btn--ghost vs-btn--sm" id="lp-manage" type="button" data-vs-offline-ok data-vs-tip="Opens Styles: rename, copy and delete looks">Manage</button></div>
    <div class="lp-railscroll col" id="lp-rail">
      <div class="lp-list" id="lp-list" role="listbox" aria-label="Saved looks" tabindex="-1"></div>
      <div class="lp-props" id="lp-props"></div>
      <div class="lp-railacts"><button class="vs-btn vs-btn--secondary vs-btn--sm" id="lp-ask3" type="button">${U().xi('spark', 14)}<span>Ask AI for 3 more</span></button>
        <button class="vs-btn vs-btn--secondary vs-btn--sm" id="lp-new" type="button" data-need-server>${U().xi('plus', 14)}<span>New look</span></button>
        <button class="vs-btn vs-btn--ghost vs-btn--sm" id="lp-pastej" type="button" data-vs-offline-ok>${U().xi('braces', 14)}<span>Paste a look as JSON</span></button></div>
      <p class="lp-note">Proposals use the script's topic and era. Nothing is generated until you choose one.</p>
    </div>
  </aside>
  <main class="lp-main col" id="lp-main" aria-label="Look">
    <div class="lp-skel" id="lp-skel" aria-hidden="true"><div class="vs-skel" style="width:30%;height:14px"></div><div class="vs-skel" style="width:60%;height:34px"></div><div class="vs-skel" style="width:100%;height:150px"></div></div>
    <div class="lp-body" id="lp-body" hidden>
      <div id="lp-banner" class="lp-bslot"></div>
      <div class="lp-flow" id="lp-flow" hidden></div>
      <div class="lp-eyeb"><span class="vs-cap">Step 3 of 8 · Picture style for this video</span><span class="lp-tools"><button class="vs-btn vs-btn--ghost vs-btn--sm" id="lp-test1" type="button" data-need-server>${U().xi('play', 14)}<span>Test on beat 3</span><kbd>T</kbd></button><button class="vs-btn vs-btn--ghost vs-btn--sm" id="lp-cmp" type="button" data-need-server>${U().xi('grid', 14)}<span>Compare</span></button><button class="vs-btn vs-btn--ghost vs-btn--sm" id="lp-adv" type="button" data-need-server>${U().xi('sliders', 14)}<span>All look settings</span></button>${info('The look is written into every picture, clip and search prompt together with hidden instructions the AI tool needs. Choose it once here; Scenes only uses it. Changing it later marks prompts you already copied as stale.', 'step-look')}</span></div>
      <h1 class="lp-h1" id="lp-h1" tabindex="-1"></h1>
      <p class="lp-lede" id="lp-lede"></p>
      <div class="lp-thumbs" id="lp-thumbs"></div>
      <section class="lp-card" id="lp-quick" aria-label="Quick fields"></section>
      <div class="lp-diff" id="lp-diff" role="status"></div>
      <section class="lp-sec" aria-labelledby="lp-ctn"><div class="vs-cap" id="lp-ctn">What every prompt contains${info('Every prompt is built from four parts. The hatched parts are hidden: they are always copied with the prompt, and readable only in Advanced (All look settings) and in the Styles detail.', 'look-contains')}</div>
        <div class="lp-parts" id="lp-parts"></div><p class="lp-note" id="lp-partsn">Hatched parts are hidden. They are always copied with the prompt. Open all look settings to read or edit them.</p></section>
    </div>
  </main>
  <aside class="lp-side col" id="lp-side" aria-label="Test prompt and AI">
    <div class="vs-cap" id="lp-tcap">Test prompt for beat 3${info('Builds the real prompt with the same function Scenes uses, so you see what the AI tool receives. It never calls a paid tool. Copy puts the whole prompt, hidden instructions included, on the clipboard.', 'look-test')}</div>
    <div class="vs-seg lp-seg" data-vs="seg" role="radiogroup" aria-label="Tool" id="lp-tool"><i class="vs-seg__thumb"></i>${TOOLS.map(([k, l]) => `<button class="vs-seg__opt" type="button" role="radio" data-value="${k}" aria-checked="${k === 'image'}">${l}</button>`).join('')}</div>
    <div class="lp-prompts" id="lp-prompts" aria-live="polite"></div>
    <div class="lp-copyrow"><button class="vs-btn vs-btn--primary lp-copy" id="lp-copy" type="button">${U().xi('copy', 14)}<span id="lp-copy-l">Copy test prompt</span></button></div>
    <p class="lp-stale" id="lp-stale" role="status" hidden></p>
    <div class="lp-sep"></div>
    <div class="vs-cap">Let an AI write the look${info('Copy AI instructions puts the schema, the field help, an example and this video\'s topic on the clipboard. Paste any chat AI\'s answer below. Nothing is called from here.', 'look-ai')}</div>
    <p class="lp-note">Copy the schema, field docs, examples and your script's topic into any chat AI; paste its answer below.</p>
    <button class="vs-btn vs-btn--secondary lp-wide" id="lp-ai" type="button">${U().xi('copy', 14)}<span>Copy AI instructions</span></button>
    <details class="lp-det" id="lp-paste" open><summary>Paste its answer${info('Paste a plain description or JSON. It is checked first; nothing changes until it is valid, and every problem is listed with its field.', 'look-paste')}</summary>
      <label class="vs-sr" for="lp-ta">Pasted look</label><textarea id="lp-ta" class="lp-ta" rows="4" spellcheck="false" placeholder="Paste JSON or a plain description"></textarea>
      <div class="lp-pasterow"><button class="vs-btn vs-btn--secondary vs-btn--sm" id="lp-check" type="button" data-need-server>Check and fill fields</button><span class="lp-note" id="lp-pn">Nothing changes until it is valid.</span></div>
      <ul class="lp-errs" id="lp-errs" role="alert" hidden></ul></details>
    <div class="lp-sep"></div>
    <details class="lp-det" id="lp-advd"><summary>Advanced: save a copy, reset${info('Use this look (the card at the top) saves the filled-in look and chooses it. These two are for the rest: Save as new look keeps a copy under another name, Reset returns this video to the saved version of its look.', 'look-save')}</summary>
      <div class="lp-saverow"><button class="vs-btn vs-btn--secondary" id="lp-savenew" type="button" data-need-server>Save as new look</button><button class="vs-btn vs-btn--ghost" id="lp-reset" type="button" data-need-server>Reset</button></div>
      <p class="lp-note" id="lp-savenote"></p></details>
  </aside>
  <div class="lp-closed" id="lp-closed" hidden><div class="vs-cap">Look</div><h1>Create the video first</h1><p>The Look step sets the picture style of a video. Create the video on the Script step, then come back.</p><button class="vs-btn vs-btn--secondary" type="button" id="lp-closed-go" data-vs-offline-ok>Go to Script</button></div>
</div>`;
}

// ------------------------------------------------------------------ drawing
const cur = () => (draft || (S && S.chosen && S.chosen.look)) || null;
function drawRail() {
  const list = $('#lp-list'); if (!S) return;
  const key = JSON.stringify([S.saved.map(x => [x.id, x.name, x.palette, x.medium, x.used, x.chosen, x.lighting, x.grain]), S.starters]);
  if (list.dataset.k !== key) {
    list.dataset.k = key;
    list.innerHTML = S.saved.length ? S.saved.map((x, i) => `<div class="lp-row${x.chosen ? ' is-chosen' : ''}" role="option" tabindex="${x.chosen || (!S.saved.some(y => y.chosen) && i === 0) ? 0 : -1}" aria-selected="${x.chosen}" data-id="${esc(x.id)}" data-i="${i}">
      <span class="lp-row__th">${thumb(x)}</span><span class="lp-row__t"><b>${esc(x.name)}</b><small>${x.chosen ? '<span class="lp-chosen">Chosen</span> · ' : ''}${x.starter ? 'Starter look · saved when chosen' : x.used ? 'used in ' + plural(x.used, 'video') : 'not used yet'}</small></span>
      ${x.chosen ? `<span class="lp-row__ck" role="img" aria-label="Chosen">${U().xi('done', 16)}</span>` : ''}<button class="lp-row__x vs-ibtn" type="button" aria-label="Delete ${esc(x.name)}" data-del="${esc(x.id)}" ${x.starter ? 'hidden' : ''} data-need-server>${U().xi('trash', 14)}</button></div>`).join('') : `<p class="lp-empty">No looks saved yet.</p>`;
  }
  const pr = $('#lp-props'); const pk = JSON.stringify(S.proposals);
  if (pr.dataset.k !== pk) {
    pr.dataset.k = pk;
    pr.innerHTML = `<div class="vs-cap lp-capgap">Proposed for this script <span class="lp-opt">(optional)</span></div>` + (S.proposals.length ? S.proposals.map((x, i) => `<div class="lp-prop" data-i="${i}"><span class="lp-row__th">${thumb(x, null, 56, 36)}</span><span class="lp-prop__n">${esc(x.name)}<small>${esc(MEDIUMS[x.medium] || x.medium)}</small></span><button class="vs-btn vs-btn--ghost vs-btn--sm" type="button" data-use="${i}" data-need-server>Use</button><button class="vs-ibtn" type="button" aria-label="Dismiss ${esc(x.name)}" data-dis="${i}" data-need-server>${U().xi('close', 14)}</button></div>`).join('') : `<p class="lp-empty">No proposals yet. Press "Ask AI for 3 more", paste the answer on the right, and the three looks appear here.</p>`);
  }
}
function swatchRow(pal) { return pal.map((c, i) => `<span class="lp-chip lp-chip--c" data-i="${i}"><i class="lp-sw" style="background:${esc(c)}" aria-hidden="true"></i><span class="vs-num">${esc(c)}</span><button class="lp-chip__x" type="button" aria-label="Remove colour ${esc(c)}" data-pdel="${i}" ${pal.length <= 3 ? 'disabled data-vs-tip="A look needs at least 3 colours"' : ''}>${U().xi('close', 12)}</button></span>`).join(''); }
const seg = (id, label, opts, val) => `<div class="lp-fld"><span class="lp-lab" id="${id}-l">${label}</span><div class="vs-seg lp-seg" data-vs="seg" role="radiogroup" aria-labelledby="${id}-l" id="${id}"><i class="vs-seg__thumb"></i>${opts.map(([v, l]) => `<button class="vs-seg__opt" type="button" role="radio" data-value="${v}" aria-checked="${v === val}">${l}</button>`).join('')}</div></div>`;
function drawQuick() {
  const box = $('#lp-quick'), lk = cur(); if (!lk) { box.innerHTML = ''; return; }
  const dis = !online();
  box.innerHTML = `<div class="lp-q1"><label class="lp-fld lp-fld--name"><span class="lp-lab">Name</span><input class="lp-in" id="lp-name" type="text" maxlength="60" value="${esc(lk.name)}" autocomplete="off" spellcheck="false"></label>
    <div class="lp-fld"><div class="vs-select" data-vs="select" id="lp-med" data-placeholder="Medium"><span class="vs-select__label">Medium</span><button class="vs-select__btn" type="button"><span class="vs-select__val"></span><span class="vs-select__chev" data-vs-icon="chevron"></span></button><div class="vs-list">${Object.entries(MEDIUMS).map(([k, l]) => `<div role="option" data-value="${k}"${k === lk.medium ? ' data-selected' : ''} data-label="${esc(l)}">${esc(l)}</div>`).join('')}</div></div></div></div>
    <div class="lp-fld"><span class="lp-lab">Palette${info('3 to 6 hex colours like #3a3228. They are listed in the prompt, with the nearest colour name, so the AI keeps to them.', 'look-quick')}</span><div class="lp-chips" id="lp-pal">${swatchRow(lk.palette)}<span class="lp-add"><input class="lp-in lp-in--s" id="lp-hex" type="text" maxlength="7" placeholder="#rrggbb" aria-label="New colour as hex" autocomplete="off" spellcheck="false" ${lk.palette.length >= 6 ? 'disabled data-vs-tip="At most 6 colours"' : ''}><button class="vs-btn vs-btn--ghost vs-btn--sm" id="lp-hexadd" type="button" ${lk.palette.length >= 6 ? 'disabled data-vs-tip="At most 6 colours"' : ''}>${U().xi('plus', 12)}<span>Colour</span></button></span></div><p class="lp-err" id="lp-hexerr" role="alert" hidden></p></div>
    <div class="lp-q3">${seg('lp-lig', 'Lighting', [['soft', 'Soft'], ['dramatic', 'Dramatic']], lk.lighting)}${seg('lp-gr', 'Grain', [['none', 'None'], ['low', 'Low'], ['high', 'High']], lk.grain)}${seg('lp-det', 'Detail', [['low', 'Low'], ['mid', 'Mid'], ['high', 'High']], lk.detail)}</div>
    <div class="lp-fld"><span class="lp-lab">Avoid</span><div class="lp-chips" id="lp-avoid">${lk.avoid.map((a, i) => `<span class="lp-chip"><span>${esc(a)}</span><button class="lp-chip__x" type="button" aria-label="Remove ${esc(a)}" data-adel="${i}">${U().xi('close', 12)}</button></span>`).join('')}<span class="lp-add"><input class="lp-in lp-in--s" id="lp-av" type="text" maxlength="60" placeholder="Add" aria-label="Add to the avoid list" autocomplete="off" ${lk.avoid.length >= 12 ? 'disabled data-vs-tip="At most 12 phrases"' : ''}></span></div></div>`;
  VS.init(box); const med = $('#lp-med'); if (med && med.vs) med.vs.set(lk.medium);
  box.dataset.on = '1'; box.dataset.q = qsig(lk); wireQuick(box);
  if (dis) $$('input,button', box).forEach(b => { if (!b.hasAttribute('data-vs-offline-ok')) { b.disabled = true; b.setAttribute('data-vs-tip', NEEDS); } });
}
function readDraft() { return JSON.parse(JSON.stringify(cur())); }
function edit(fn, now) {
  if (!S || !S.chosen) return; draft = readDraft(); fn(draft); drawLive(); clearTimeout(saveT);
  if (now) flush(); else { saveT = setTimeout(flush, 450); }
}
async function flush() {
  clearTimeout(saveT); saveT = null; if (!draft || !alive()) return; const mine = draft;
  if (!String(mine.name || '').trim()) return;          // an empty name cannot be saved: keep the draft, no error toast (Use this look says why it waits)
  const r = await save({op: 'apply', look: mine});
  if (!alive()) return;
  if (r.ok === false) { toast('error', 'Not saved', r.error || ''); return; }
  if (JSON.stringify(draft) === JSON.stringify(mine)) draft = null; S = r; drawLive(); runTest(true);
}
function wireQuick(box) {
  const nm = $('#lp-name', box); nm.oninput = () => edit(d => { d.name = nm.value; }); nm.onblur = () => { if (saveT) flush(); };
  const med = $('#lp-med', box); med.addEventListener('vs:change', e => { if (e.detail.value !== cur().medium) edit(d => { d.medium = e.detail.value; }, true); });
  [['lp-lig', 'lighting'], ['lp-gr', 'grain'], ['lp-det', 'detail']].forEach(([id, k]) => { const g = $('#' + id, box); g.addEventListener('click', e => { const b = e.target.closest('.vs-seg__opt'); if (!b || b.disabled) return; if (b.dataset.value !== cur()[k]) edit(d => { d[k] = b.dataset.value; }, true); }); });
  const addHex = () => { const i = $('#lp-hex', box), er = $('#lp-hexerr', box); let v = i.value.trim(); if (v && v[0] !== '#') v = '#' + v; if (!HEX.test(v) && !/^#[0-9a-f]{3}$/i.test(v)) { er.hidden = false; er.textContent = 'Use a hex colour like #3a3228 (6 digits).'; i.setAttribute('aria-invalid', 'true'); return; } er.hidden = true; i.removeAttribute('aria-invalid'); const hv = v.length === 4 ? '#' + [...v.slice(1)].map(c => c + c).join('') : v.toLowerCase(); if (cur().palette.includes(hv)) { er.hidden = false; er.textContent = 'That colour is already in the palette.'; return; } edit(d => { d.palette.push(hv); }, true); };
  $('#lp-hexadd', box).onclick = addHex; $('#lp-hex', box).onkeydown = e => { if (e.key === 'Enter') { e.preventDefault(); e.stopPropagation(); addHex(); } };
  $$('[data-pdel]', box).forEach(b => b.onclick = () => edit(d => { d.palette.splice(+b.dataset.pdel, 1); }, true));
  $$('[data-adel]', box).forEach(b => b.onclick = () => edit(d => { d.avoid.splice(+b.dataset.adel, 1); }, true));
  const av = $('#lp-av', box); av.onkeydown = e => { if (e.key === 'Enter') { e.preventDefault(); e.stopPropagation(); const v = av.value.trim(); if (v && !cur().avoid.some(x => x.toLowerCase() === v.toLowerCase())) edit(d => { d.avoid.push(v); }, true); else av.value = ''; } };
}
const qsig = lk => JSON.stringify([lk.palette, lk.avoid, lk.medium, lk.lighting, lk.grain, lk.detail]);
function syncQuick() {                                        // rebuild the quick fields when palette / avoid / segments changed (not for the name: typing must keep its caret)
  const box = $('#lp-quick'), lk = cur(); if (!lk || !box.dataset.on) return; const k = qsig(lk); if (box.dataset.q === k) return;
  const ae = document.activeElement, fid = ae && box.contains(ae) ? ae.id : ''; const nm = $('#lp-name'); const nv = nm ? nm.value : null; drawQuick(); if (nv !== null && document.activeElement !== nm && draft) $('#lp-name').value = lk.name;
  if (fid && $('#' + fid) && !$('#' + fid).disabled) $('#' + fid).focus();
}
function drawLive() {                                         // everything that follows the working copy, without rebuilding the inputs
  if (!alive() || !S) return; const lk = cur(), has = !!lk; syncQuick();
  $('#lp-h1').textContent = has ? 'Look: ' + lk.name : 'Choose a look';
  $('#lp-lede').textContent = has ? 'The look is written into every picture and video prompt, together with hidden instructions the AI tool needs. Choose it once here; Scenes only uses it. Changing it later marks AI prompts as stale.' : 'Pick a saved look, start a new one, or paste a description. Scenes opens when a look is chosen and saved.';
  drawThumbs(lk);
  const d = S.changed || {state: 'none'}, wd = S.wdiff || [];
  let dh = '';
  if (has && S.chosen && S.chosen.id) {
    if (d.state === 'deleted') dh = `<span class="lp-dchip" data-t="warn">${U().xi('warn', 14)}This saved look was deleted. This video keeps its own copy.</span><button class="vs-btn vs-btn--secondary vs-btn--sm" id="lp-keep" type="button" data-need-server>Save this video's look as a new look</button>`;
    else if (d.state === 'changed') dh = `<span class="lp-dchip" data-t="warn">${U().xi('warn', 14)}The saved look changed since you chose it: ${d.diff.map(x => esc(x.field)).join(', ')}.</span><button class="vs-btn vs-btn--secondary vs-btn--sm" id="lp-upd" type="button" data-need-server>Update this video</button><details class="lp-dd"><summary>What differs</summary>${d.diff.map(x => `<div><b>${esc(x.field)}</b> <span class="lp-bf">${esc(JSON.stringify(x.before))}</span> → <span class="lp-af">${esc(JSON.stringify(x.after))}</span></div>`).join('')}</details>`;
    else if (wd.length) dh = `<span class="lp-dchip" data-t="info">${U().xi('info', 14)}${plural(wd.length, 'change')} on this video only: ${wd.map(x => esc(x.field)).join(', ')}. The saved look stays as it is. Save a copy or reset under Advanced on the right.</span>`;
  }
  if (S.rules_changed && S.rules_changed.length) dh += `<span class="lp-dchip" data-t="warn">${U().xi('warn', 14)}The default hidden instructions for ${esc(S.rules_changed.join(', '))} changed.</span><button class="vs-btn vs-btn--secondary vs-btn--sm" id="lp-rules" type="button" data-need-server>Use the new defaults</button>`;
  $('#lp-diff').innerHTML = dh; $('#lp-diff').hidden = !dh;
  const k = $('#lp-keep'); if (k) k.onclick = () => act({op: 'save_new'}, ''); const u = $('#lp-upd'); if (u) u.onclick = () => act({op: 'update_saved'}, 'This video now uses the saved look'); const rl = $('#lp-rules'); if (rl) rl.onclick = () => act({op: 'accept_rules'}, 'Using the new defaults');
  const pre = S.pre || {}; const lines = ((pre[tool] || {}).lines) || 0;
  $('#lp-parts').innerHTML = [['lock', 'Hidden preamble', 'tool rules, aspect, safety', 1], [null, 'Look block', 'this page, as text', 0], ['lock', 'Tool template', 'image / video / search', 1], [null, 'Beat text', 'from Scenes', 0]].map(([ic, t, s, h]) => `<div class="lp-part${h ? ' is-hidden' : ''}" ${h ? 'data-hidden="1"' : ''}><b>${ic ? U().xi(ic, 13) : ''}${t}${h ? '<span class="vs-sr"> (hidden)</span>' : ''}</b><small>${s}</small></div>`).join('');
  $('#lp-tcap').firstChild.textContent = 'Test prompt for beat ' + testBeat; $('#lp-test1 span').textContent = 'Test on beat ' + testBeat;
  const st = S.stale || {}; const sl = $('#lp-stale');
  if (st.stale) { sl.hidden = false; sl.innerHTML = `${U().xi('warn', 14)} ${plural(st.stale, 'copied prompt')} ${st.stale === 1 ? 'is' : 'are'} now stale: the look changed after you copied ${st.stale === 1 ? 'it' : 'them'}. Copy again; Scenes shows the same chip.`; } else if (st.copies) { sl.hidden = false; sl.innerHTML = `${U().xi('done', 14)} ${plural(st.copies, 'prompt')} copied, up to date with this look.`; } else sl.hidden = true;
  drawFlow(lk); const nm0 = $('#lp-name'); if (nm0 && lk && document.activeElement !== nm0 && nm0.value !== lk.name) nm0.value = lk.name;
  const sn = $('#lp-savenew'), rs = $('#lp-reset');
  const dirty = has && ((S.chosen && !S.chosen.id) || wd.length > 0);
  sn.disabled = !has || !online(); sn.title = ''; sn.setAttribute('data-vs-tip', !has ? 'Choose or create a look first' : !online() ? NEEDS : S.chosen && S.chosen.id && !wd.length ? 'Saves a copy under a new name' : 'Saves these fields as a new look in Styles');
  rs.disabled = !has || !wd.length || !online(); rs.setAttribute('data-vs-tip', !has ? 'Choose a look first' : !wd.length ? (S.chosen && !S.chosen.id ? 'This look has no saved version to return to' : 'Nothing changed on this video') : !online() ? NEEDS : 'Return to the saved version');
  $('#lp-savenote').textContent = has ? (S.chosen.id ? 'Saved as "' + S.chosen.name + '" in Styles.' + (wd.length ? ' This video differs in ' + wd.length + (wd.length === 1 ? ' field.' : ' fields.') : '') : 'Not saved yet.') : '';
  ['lp-test1', 'lp-cmp', 'lp-adv', 'lp-copy'].forEach(id => { const b = $('#' + id); if (!b) return; const why = !has ? 'Choose or create a look first' : !online() ? NEEDS : S.beats ? '' : 'This video has no beats yet'; b.disabled = !!why; if (why) b.setAttribute('data-vs-tip', why); else b.removeAttribute('data-vs-tip'); });
  drawFoot();
  $('#lp-ai').disabled = !online(); if (!online()) $('#lp-ai').setAttribute('data-vs-tip', NEEDS); else $('#lp-ai').removeAttribute('data-vs-tip');
}
function drawBanner() {
  const b = $('#lp-banner'); let h = '';
  if (S.damaged) h = `<div class="lp-banner" data-k="bad" role="alert">${U().xi('warn', 16)}<span>This video's look file is damaged and was not changed. Starting over keeps the damaged file as look.json.damaged.</span><button class="vs-btn vs-btn--secondary vs-btn--sm" id="lp-over" type="button" data-need-server>Start over</button></div>`;
  else if (S.banner) h = `<div class="lp-banner" data-k="old" role="status">${U().xi('info', 16)}<span>This video was made before the Look step. Scenes is open either way; pick a look if you want its prompts to carry one. Nothing is assigned for you.</span><button class="vs-btn vs-btn--ghost vs-btn--sm" id="lp-skip" type="button" data-need-server>Not now</button></div>`;
  b.innerHTML = h; const o = $('#lp-over'); if (o) o.onclick = () => act({op: 'start_over'}, 'Started over'); const s = $('#lp-skip'); if (s) s.onclick = () => act({op: 'banner_done'}, '');
}
function drawAll(full) {
  if (!alive() || !S) return;
  R.root.dataset.loading = ''; $('#lp-skel').hidden = true;
  const open = S.open !== false; $('#lp-body').hidden = !open; $('#lp-closed').hidden = open; $('#lp-side').hidden = !open; document.querySelector('.lp-rail').hidden = !open;
  if (!open) return;
  drawBanner(); drawRail(); if (full || !$('#lp-quick').dataset.on || $('#lp-quick').dataset.who !== String(S.chosen && S.chosen.id) + '|' + (S.chosen ? 1 : 0)) { drawQuick(); $('#lp-quick').dataset.who = String(S.chosen && S.chosen.id) + '|' + (S.chosen ? 1 : 0); }
  drawLive(); $$('[data-need-server]').forEach(b => { if (!online()) { b.disabled = true; b.setAttribute('data-vs-tip', NEEDS); } });
}
function mountFoot() { const fx = document.querySelector('#vs-foot .fx'); if (!fx || document.getElementById('lp-combo')) return; const b = document.createElement('button'); b.type = 'button'; b.id = 'lp-combo'; b.className = 'vs-btn vs-btn--secondary lp-combo'; b.innerHTML = `${U().xi('play', 14)}<span>Test look on 3 beats</span>`; b.onclick = () => runTest(false, 'three'); fx.after(b); drawFoot(); }
function unmountFoot() { const b = document.getElementById('lp-combo'); if (b) b.remove(); }
function drawFoot() { const b = document.getElementById('lp-combo'); if (!b || !S) return; const why = !cur() ? 'Choose or create a look first' : !online() ? NEEDS : !S.beats ? 'This video has no beats yet' : ''; b.disabled = !!why; if (why) b.setAttribute('data-vs-tip', why); else b.removeAttribute('data-vs-tip'); }

// ------------------------------------------------------------------ thumbnails (v3-24: buttons: click = enlarge, with "Test on that beat")
const thumbBeats = () => { const n = (S && S.beats) || 0; return [1, n ? Math.min(6, n) : 6]; };
function drawThumbs(lk) {
  const box = $('#lp-thumbs'); box.hidden = !lk; if (!lk) { box.innerHTML = ''; box.dataset.k = ''; return; }
  const [b1, b2] = thumbBeats(), n = (S && S.beats) || 0;
  const key = JSON.stringify([lk.palette, lk.medium, lk.lighting, lk.grain, testBeat, n]); if (box.dataset.k === key) return; box.dataset.k = key;
  const T = [[`Beat ${b1} · arches`, 'a', b1], [`Beat ${b2} · ${(MEDIUMS[lk.medium] || '').split(' ')[0]}`, 'b', b2], ['Title card', 'card', 0]];
  const had = document.activeElement && document.activeElement.closest && document.activeElement.closest('#lp-thumbs') ? document.activeElement.dataset.v : '';
  box.innerHTML = T.map(([l, v, b]) => `<button class="lp-fig" type="button" data-v="${v}" data-b="${b}" aria-pressed="${!!b && b === testBeat}" data-vs-offline-ok data-vs-tip="${b ? 'Enlarge, or test the prompt on beat ' + b : 'Enlarge'}" aria-label="${esc(l)}: enlarge${b ? ', or test the prompt on beat ' + b : ''}">${thumb(lk, v, 260, 150)}<span class="lp-fig__c">${esc(l)}</span></button>`).join('');
  if (had) { const f = box.querySelector(`[data-v="${had}"]`); if (f) f.focus({preventScroll: true}); }
}
function openThumb(v, b) {
  const lk = cur(); if (!lk) return; closeCompare(); const T = {a: 'Beat ' + b + ' · arches', b: 'Beat ' + b + ' · ' + (MEDIUMS[lk.medium] || '').split(' ')[0], card: 'Title card'};
  const d = document.createElement('div'); d.className = 'lp-over'; d.setAttribute('role', 'dialog'); d.setAttribute('aria-modal', 'true'); d.setAttribute('aria-labelledby', 'lp-th-t');
  d.innerHTML = `<div class="lp-over__c lp-big"><div class="lp-over__h"><h2 id="lp-th-t">${esc(T[v])}</h2><button class="vs-ibtn" type="button" id="lp-th-x" aria-label="Close">${U().xi('close', 16)}</button></div>
    <div class="lp-big__i">${thumb(lk, v, 640, 370)}</div>
    <p class="lp-note">${v === 'card' ? 'Title cards are drawn by the app in this look\'s colours (Scenes, Make a card). They have no AI prompt.' : 'A sketch from this look\'s palette, medium and lighting. It shows the mood only; the AI tool makes the real picture.'}</p>
    <div class="lp-over__b">${b && v !== 'card' ? `<button class="vs-btn vs-btn--secondary" type="button" id="lp-th-test" ${online() && S.beats ? '' : 'disabled data-vs-tip="' + (S.beats ? NEEDS : 'This video has no beats yet') + '"'}>Test on beat ${b}</button>` : ''}<button class="vs-btn vs-btn--ghost" type="button" id="lp-th-ok">Close</button></div></div>`;
  document.body.appendChild(d); thumbRet = document.activeElement; const close = () => { d.remove(); if (thumbRet && thumbRet.isConnected) thumbRet.focus(); };
  d.querySelector('#lp-th-x').onclick = close; d.querySelector('#lp-th-ok').onclick = close; d.addEventListener('mousedown', e => { if (e.target === d) close(); });
  const t = d.querySelector('#lp-th-test'); if (t && !t.disabled) t.onclick = () => { testBeat = b; close(); drawLive(); runTest(false); };
  d.addEventListener('keydown', e => { if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); close(); } else if (e.key === 'Tab') { const f = [...d.querySelectorAll('button:not([disabled])')], i = f.indexOf(document.activeElement); e.preventDefault(); f[(i + (e.shiftKey ? f.length - 1 : 1) + f.length) % f.length].focus(); } });
  (t && !t.disabled ? t : d.querySelector('#lp-th-ok')).focus();
}

// ------------------------------------------------------------------ the flow card (v3-24 L1): a filled-in look is not saved yet; Use this look saves it, chooses it, and offers Next
function drawFlow(lk) {
  const box = $('#lp-flow'); if (!box) return; const unsaved = !!lk && !!S.chosen && !S.chosen.id;
  box.hidden = !unsaved; const copy = $('#lp-copy'); if (copy) { copy.classList.toggle('vs-btn--primary', !unsaved); copy.classList.toggle('vs-btn--secondary', unsaved); }
  if (!unsaved) { box.innerHTML = ''; pasted = false; return; }
  const name = lk.name, ae = document.activeElement, typing = ae && ae.id === 'lp-fname';
  if (!box.firstChild) box.innerHTML = `<div class="lp-flow__t" id="lp-flow-t" role="status" tabindex="-1"></div>
    <ol class="lp-flow__s"><li><b>Step 1</b><span>Check the fields below. Change anything you want.</span></li>
      <li><b>Step 2</b><label class="lp-flow__n"><span class="vs-sr">Name of the look</span><input class="lp-in" id="lp-fname" type="text" maxlength="60" autocomplete="off" spellcheck="false" data-vs-offline-ok></label><button class="vs-btn vs-btn--primary" id="lp-use" type="button" data-need-server>${U().xi('done', 14)}<span>Use this look</span></button>${info('A look you pasted or started is only filled in. Use this look saves it in Styles under this name and chooses it for this video. Scenes opens after that.', 'look-use')}</li></ol>`;
  $('#lp-flow-t').textContent = pasted ? `Look “${name}” is filled in.` : `Look “${name}” is not saved yet.`;
  const fn = $('#lp-fname'); if (!typing && fn.value !== name) fn.value = name;
  const u = $('#lp-use'); u.disabled = !online() || !name.trim(); if (u.disabled) u.setAttribute('data-vs-tip', !online() ? NEEDS : 'Give the look a name first'); else u.removeAttribute('data-vs-tip');
}
async function useThis() {
  if (busyOp || !S || !cur()) return; if (saveT || draft) await flush(); if (!alive()) return;
  const name = (($('#lp-fname') || {}).value || '').trim() || cur().name;
  const u = $('#lp-use'); if (u) u.setAttribute('aria-busy', 'true'); const r = await act({op: 'save_new', name}, ''); const u2 = $('#lp-use'); if (u2) u2.removeAttribute('aria-busy'); if (!r || r.ok === false || !alive()) return;
  pasted = false; toast('ok', 'Look saved and chosen', `“${r.chosen ? r.chosen.name : name}” is this video's look.`, {key: 'lp-used', action: {label: 'Next: Scenes', fn: () => Studio.go('video', 'scenes')}});
}

// ------------------------------------------------------------------ test prompts
let promptText = {};                                          // key -> full clipboard text (kept out of the DOM: R13)
async function runTest(quiet, which) {
  if (!alive() || !S || !cur()) { if (alive()) $('#lp-prompts').innerHTML = `<p class="lp-empty">Choose a look to see the prompt it builds.</p>`; return; }
  if (!online()) return;
  const r = await call({op: 'test', tool, which: which || 'one', beat: testBeat}); if (!alive()) return;
  const box = $('#lp-prompts');
  if (r.ok === false) { box.innerHTML = `<p class="lp-err" role="alert">${esc(r.error || 'Could not build the prompt.')} <button class="vs-btn vs-btn--ghost vs-btn--sm" id="lp-retry" type="button">Retry</button></p>`; const rt = $('#lp-retry'); if (rt) rt.onclick = () => runTest(false, which); return; }
  last = r; promptText = {}; r.prompts.forEach(p => { promptText[p.beat] = p.clipboard; });
  box.dataset.n = r.prompts.length; $('#lp-tcap').firstChild.textContent = r.prompts.length > 1 ? 'Test prompts for 3 beats' : 'Test prompt for beat ' + r.prompts[0].beat;
  box.innerHTML = r.prompts.map(p => `<div class="lp-pr" data-beat="${p.beat}"><div class="lp-pr__h"><span>${esc(p.label)}${r.prompts.length > 1 ? ' · beat ' + p.beat : ''}</span><button class="vs-ibtn lp-pr__c" type="button" aria-label="Copy the prompt for beat ${p.beat}" data-cp="${p.beat}">${U().xi('copy', 14)}</button></div><div class="lp-pr__b" tabindex="0">${p.segments.map(s => s.kind === 'hidden' ? '' : '').join('')}${segHtml(p)}</div></div>`).join('');
  $$('[data-cp]', box).forEach(b => b.onclick = () => doCopy(+b.dataset.cp));
  if (which === 'three') { $('#lp-copy-l').textContent = 'Copy all 3 prompts'; } else $('#lp-copy-l').textContent = 'Copy test prompt';
  drawLive();
}
function segHtml(p) {
  let h = '', hid = false;
  p.segments.forEach(s => {
    if (s.kind === 'hidden') { if (!hid) { hid = true; h += `<div class="lp-hid">${U().xi('lock', 13)}<span>hidden instructions, ${plural(p.hidden_lines, 'line')}, copied with the prompt</span></div>`; } }
    else if (s.kind === 'look') h += `<div><span class="lp-tag">[look]</span> ${esc(s.text)}</div>`;
    else if (s.kind === 'beat') h += `<div><span class="lp-tag">[beat ${s.n || ''}]</span> ${esc(s.text)}</div>`;
  });
  return h;
}
async function doCopy(beat) {
  const t = beat ? promptText[beat] : Object.values(promptText).join('\n\n---\n\n'); if (!t) return;
  const ok = await copyOut(t, beat ? 'The prompt for beat ' + beat + ' is on the clipboard' : 'All prompts are on the clipboard', null);
  if (ok) { lastCopy = t; const r = await call({op: 'copied', tool}); if (r.ok && S) { S.stale = {...(S.stale || {}), copies: Math.max(1, (S.stale || {}).copies || 0), stale: r.stale}; refreshState(); } }
}

// ------------------------------------------------------------------ actions
const frameRefresh = () => { try { Studio.refresh && Studio.refresh(true); } catch (e) { /* the frame polls too */ } };          // footer and step row follow at once (one derivation: steps.derive)
async function act(a, okText, opts) {
  if (busyOp) return null; busyOp = a.op; document.body.setAttribute('aria-busy', 'true');
  const r = await save(a); busyOp = ''; document.body.removeAttribute('aria-busy'); if (!alive()) return r;
  if (r.ok === false) { if (!(opts && opts.quiet)) toast('error', 'Not done', r.error || ''); return r; }
  if (r.sig) { draft = null; S = r; drawAll(true); runTest(true); frameRefresh(); } if (okText) toast('ok', okText, '');
  return r;
}
async function refreshState(force) { const r = await call({op: 'state', sig: force ? '' : (S && S.sig) || '', force: !!force}); if (!alive() || r.ok === false || r.same) return; if (!draft && !busyOp) { const was = JSON.stringify(S && S.chosen); S = r; drawAll(was !== JSON.stringify(r.chosen)); } }
function choose(id) {
  const row = S.saved.find(x => x.id === id); if (!row || (row.chosen && !draft)) return;
  act({op: 'choose', id}, '');          // the frame already announces 'Look is done'
}
function openConfirm(title, text, okLabel, onOk) {
  closeConfirm(); const d = document.createElement('div'); d.className = 'lp-confirm'; d.setAttribute('role', 'dialog'); d.setAttribute('aria-modal', 'true'); d.setAttribute('aria-labelledby', 'lp-c-t');
  d.innerHTML = `<div class="lp-confirm__c"><h2 id="lp-c-t">${esc(title)}</h2><p>${esc(text)}</p><div class="lp-confirm__b"><button class="vs-btn vs-btn--secondary" type="button" id="lp-c-no">Cancel</button><button class="vs-btn vs-btn--secondary" type="button" id="lp-c-ok">${esc(okLabel)}</button></div></div>`;
  document.body.appendChild(d); confirmEl = d; const no = d.querySelector('#lp-c-no'); no.focus(); no.onclick = closeConfirm; d.querySelector('#lp-c-ok').onclick = () => { closeConfirm(); onOk(); };
  d.addEventListener('keydown', e => { if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); closeConfirm(); } else if (e.key === 'Tab') { const f = [...d.querySelectorAll('button')]; const i = f.indexOf(document.activeElement); e.preventDefault(); f[(i + (e.shiftKey ? f.length - 1 : 1)) % f.length].focus(); } });
}
function closeConfirm() { if (confirmEl) { confirmEl.remove(); confirmEl = null; } const r = R && R.root.isConnected ? $('#lp-list [aria-selected="true"]') || $('#lp-new') : null; if (r) try { r.focus(); } catch (e) { } }
async function del(id) {
  const row = S.saved.find(x => x.id === id); if (!row) return;
  const r = await call({op: 'delete', id}); if (!alive()) return;
  if (r.need_confirm) { openConfirm('Delete "' + row.name + '"?', r.error + ' You can save a look again from any video that keeps a copy.', 'Delete look', async () => { const q = await save({op: 'delete', id, confirm: true}); if (q.ok) { S = q; draft = null; drawAll(true); toast('ok', 'Look deleted', ''); } else toast('error', 'Not deleted', q.error || ''); }); return; }
  if (r.ok) { S = r; drawAll(true); toast('ok', 'Look deleted', ''); } else toast('error', 'Not deleted', r.error || '');
}
function showErrs(r) {
  const ul = $('#lp-errs'), pn = $('#lp-pn');
  const items = [...(r.errors || []).map(e => `<li data-k="err">${U().xi('warn', 13)}<span>${e.path ? '<code>' + esc(e.path) + '</code> ' : ''}${esc(e.msg)}</span></li>`), ...(r.notes || []).map(n => `<li data-k="note">${U().xi('info', 13)}<span>${esc(n)}</span></li>`)];
  ul.innerHTML = items.join(''); ul.hidden = !items.length;
  pn.textContent = (r.errors || []).length ? 'Not applied: ' + plural(r.errors.length, 'problem') + '. Nothing changed.' : r.applied ? (r.proposed ? r.proposed + ' looks added to the proposals.' : 'Applied to this video.') : 'Nothing changes until it is valid.';
}
async function checkPaste() {
  const t = $('#lp-ta').value; if (!t.trim()) { showErrs({errors: [{path: '', msg: 'Paste a description or JSON first.'}]}); return; }
  const b = $('#lp-check'); b.setAttribute('aria-busy', 'true'); const r = await save({op: 'paste', text: t}); b.removeAttribute('aria-busy'); if (!alive()) return;
  if (r.ok === false) { showErrs({errors: [{path: '', msg: r.error}]}); return; }
  showErrs(r); if (r.applied) { S = r.state; draft = null; pasted = !r.proposed && !(S.chosen && S.chosen.id); $('#lp-ta').value = ''; drawAll(true); runTest(true); frameRefresh(); if (pasted) { const m = $('#lp-main'); if (m) m.scrollTop = 0; const t = $('#lp-flow-t'); if (t) t.focus({preventScroll: true}); } }                       // UX-01: the result line under the box already says it (no toast)
}
async function copyAI(count) { const r = await call({op: 'instructions', count}); if (r.ok === false) { toast('error', 'Could not build the instructions', r.error || ''); return; } copyOut(r.text, count === 3 ? 'Instructions for 3 looks copied. Paste the AI answer on the right.' : 'AI instructions copied. Paste its answer below.'); }

// ------------------------------------------------------------------ compare
function openCompare() {
  closeCompare(); if (!S) return;
  const opts = [{v: '__video__', l: 'This video (' + (cur() ? cur().name : '') + ')'}, ...S.saved.filter(x => !x.starter).map(x => ({v: x.id, l: x.name}))];
  if (opts.length < 2) { toast('info', 'Nothing to compare yet', 'Save a second look first.'); return; }
  cmp = {a: '__video__', b: (opts[1] || opts[0]).v}; const d = document.createElement('div'); d.className = 'lp-over'; d.setAttribute('role', 'dialog'); d.setAttribute('aria-modal', 'true'); d.setAttribute('aria-labelledby', 'lp-cmp-t');
  const sel = (id, v) => `<div class="vs-select" data-vs="select" id="${id}" data-placeholder="Look"><span class="vs-select__label">Look</span><button class="vs-select__btn" type="button"><span class="vs-select__val"></span><span class="vs-select__chev" data-vs-icon="chevron"></span></button><div class="vs-list">${opts.map(o => `<div role="option" data-value="${esc(o.v)}"${o.v === v ? ' data-selected' : ''} data-label="${esc(o.l)}">${esc(o.l)}</div>`).join('')}</div></div>`;
  d.innerHTML = `<div class="lp-over__c"><div class="lp-over__h"><h2 id="lp-cmp-t">Compare two looks${info('Builds the same beat text with two looks side by side. Nothing is saved or copied.', 'look-compare')}</h2><button class="vs-ibtn" type="button" id="lp-cmp-x" aria-label="Close">${U().xi('close', 16)}</button></div>
  <div class="lp-over__sel">${sel('lp-ca', cmp.a)}${sel('lp-cb', cmp.b)}<label class="lp-fld"><span class="lp-lab">Beat</span>${VS.stepper({id: 'lp-cbeat', value: testBeat, min: 1, max: S.beats || 1, step: 1, label: 'Beat to compare'})}</label></div><div class="lp-over__cols" id="lp-cols" aria-live="polite"></div></div>`;
  document.body.appendChild(d); VS.init(d); d.querySelector('#lp-cmp-x').onclick = closeCompare; d.querySelector('#lp-cmp-x').focus();
  d.addEventListener('keydown', e => { if (e.key === 'Escape' && ![...document.querySelectorAll('.vs-layer [role=listbox]:not([hidden])')].some(x => x.getClientRects().length)) { e.preventDefault(); e.stopPropagation(); closeCompare(); } });
  d.querySelector('#lp-ca').addEventListener('vs:change', e => { cmp.a = e.detail.value; runCompare(); }); d.querySelector('#lp-cb').addEventListener('vs:change', e => { cmp.b = e.detail.value; runCompare(); });
  d.querySelector('#lp-cbeat').onchange = e => { testBeat = Math.max(1, Math.min(S.beats || 1, +e.target.value || 3)); runCompare(); };
  runCompare();
}
async function runCompare() {
  const cols = document.getElementById('lp-cols'); if (!cols) return; const r = await call({op: 'compare', a: cmp.a, b: cmp.b, tool, beat: testBeat}); if (!document.getElementById('lp-cols')) return;
  if (r.ok === false) { cols.innerHTML = `<p class="lp-err" role="alert">${esc(r.error)}</p>`; return; }
  cols.innerHTML = r.sides.map(s => `<div class="lp-cc"><div class="lp-cc__t">${thumb(s, null, 120, 72)}<b>${esc(s.name)}</b></div><div class="lp-pr__b">${s.segments.map(g => g.kind === 'hidden' ? '' : g.kind === 'look' ? `<div><span class="lp-tag">[look]</span> ${esc(g.text)}</div>` : g.kind === 'beat' ? `<div><span class="lp-tag">[beat ${g.n || ''}]</span> ${esc(g.text)}</div>` : '').join('')}<div class="lp-hid">${U().xi('lock', 13)}<span>hidden instructions, ${plural(s.hidden_lines, 'line')}, copied with the prompt</span></div></div></div>`).join('');
}
function closeCompare() { document.querySelectorAll('.lp-over').forEach(e => e.remove()); document.querySelectorAll('[data-lp-list]').forEach(e => e.remove()); cmp = null; }

// ------------------------------------------------------------------ wiring
function wire(layer) {
  document.querySelectorAll('.lp-over,.lp-confirm').forEach(e => e.remove());
  R = {root: layer.querySelector('#lp') || layer}; S = null; draft = null; last = null; promptText = {}; busyOp = ''; confirmEl = null;
  const rail = $('#lp-list');
  rail.addEventListener('click', e => { const x = e.target.closest('[data-del]'); if (x) { e.stopPropagation(); del(x.dataset.del); return; } const r = e.target.closest('.lp-row'); if (r) choose(r.dataset.id); });
  rail.addEventListener('keydown', e => { const rows = $$('.lp-row', rail); const i = rows.indexOf(document.activeElement.closest('.lp-row')); if (e.key === 'Enter' || e.key === ' ') { const r = e.target.closest('.lp-row'); if (r && !e.target.closest('button')) { e.preventDefault(); choose(r.dataset.id); } } else if ((e.key === 'ArrowDown' || e.key === 'ArrowUp') && i >= 0) { e.preventDefault(); const n = rows[(i + (e.key === 'ArrowDown' ? 1 : rows.length - 1)) % rows.length]; rows.forEach(r => r.tabIndex = -1); n.tabIndex = 0; n.focus(); } });
  $('#lp-props').addEventListener('click', e => { const u = e.target.closest('[data-use]'), d = e.target.closest('[data-dis]'); if (u) act({op: 'propose_use', i: +u.dataset.use}, 'Look saved and chosen'); else if (d) act({op: 'propose_dismiss', i: +d.dataset.dis}, ''); });
  $('#lp-new').onclick = () => act({op: 'new'}, 'New look started');
  $('#lp-ask3').onclick = () => copyAI(3); $('#lp-ai').onclick = () => copyAI(1);
  $('#lp-pastej').onclick = () => { const d = $('#lp-paste'); d.open = true; $('#lp-ta').focus(); $('#lp-ta').scrollIntoView({block: 'nearest'}); };
  $('#lp-manage').onclick = () => Studio.go('styles');
  $('#lp-check').onclick = checkPaste;
  $('#lp-savenew').onclick = () => act({op: 'save_new'}, '');
  $('#lp-reset').onclick = () => act({op: 'reset'}, 'Back to the saved version');
  $('#lp-test1').onclick = () => runTest(false); $('#lp-cmp').onclick = openCompare; $('#lp-adv').onclick = () => Studio.openInspector && Studio.openInspector('look', {}, {});
  $('#lp-copy').onclick = () => { const n = +($('#lp-prompts').dataset.n || 1); if (!Object.keys(promptText).length) { runTest(false).then(() => doCopy(n > 1 ? 0 : testBeat)); return; } doCopy(n > 1 ? 0 : Object.keys(promptText).map(Number)[0]); };
  $('#lp-tool').addEventListener('click', e => { const b = e.target.closest('.vs-seg__opt'); if (!b || b.disabled) return; tool = b.dataset.value; drawLive(); runTest(true); });
  $('#lp-main').addEventListener('click', e => { const f = e.target.closest('.lp-fig'); if (f) { openThumb(f.dataset.v, +f.dataset.b); return; } if (e.target.closest('#lp-use')) useThis(); });
  $('#lp-main').addEventListener('input', e => { if (e.target.id === 'lp-fname') edit(d => { d.name = e.target.value; }); });
  $('#lp-main').addEventListener('keydown', e => { if (e.target.id === 'lp-fname' && e.key === 'Enter') { e.preventDefault(); e.stopPropagation(); useThis(); } });
  $('#lp-closed-go').onclick = () => Studio.go('video', 'script');
  const why = document.createElement('span'); why.id = 'lp-why'; why.className = 'vs-sr'; why.textContent = 'This control is unavailable right now. Its tooltip says why.'; R.root.appendChild(why);
  mountFoot(); mountHelpKeys();
  const lv = () => { if (!alive() || (Studio.view && Studio.view().step !== 'look')) { unmountFoot(); unmountHelpKeys(); closeCompare(); closeConfirm(); document.removeEventListener('studio:view', lv); } };
  document.addEventListener('studio:view', lv); __mine.push(() => document.removeEventListener('studio:view', lv));
  VS.init(R.root); load();
}
const HELP_KEYS = [['1 to 9', 'Choose the saved look in that row (Look)'], ['T', 'Test prompt on beat 3 (Look)'], ['Ctrl Enter', 'Save the quick fields now (Look)']];
function mountHelpKeys() { const dl = document.querySelector('#help-dlg .sh-rows'); if (!dl || dl.querySelector('[data-lp-key]')) return; HELP_KEYS.forEach(([k, d]) => { const r = document.createElement('div'); r.dataset.lpKey = '1'; r.innerHTML = `<dt>${esc(k)}</dt><dd>${esc(d)}</dd>`; dl.appendChild(r); }); }
function unmountHelpKeys() { document.querySelectorAll('[data-lp-key]').forEach(e => e.remove()); }
async function load() {
  const r = await call({op: 'state'}); if (!alive()) return;
  if (r.ok === false || r.open === false) { const sk = $('#lp-skel'); if (r.offline || (r.error && !/Open or create/.test(r.error))) { sk.hidden = false; sk.innerHTML = `<p class="lp-note">${esc(r.error || 'The look step could not be loaded.')} <button class="vs-btn vs-btn--secondary vs-btn--sm" id="lp-reload" type="button">Retry</button></p>`; $('#lp-reload').onclick = () => { sk.innerHTML = '<div class="vs-skel" style="width:60%;height:30px"></div>'; load(); }; } else { S = {open: false}; drawAll(true); } return; }
  S = r; drawAll(true); runTest(true);
}
async function poll() { if (!alive() || polling || document.hidden || !S || !S.open || draft || busyOp || !online()) return; polling = true; try { await refreshState(false); } finally { polling = false; } }
function keys(e) {
  if (!alive() || confirmEl || document.querySelector('.lp-over')) return; const t = e.target;
  if (e.key === 'Enter' && (e.ctrlKey || e.metaKey) && S && S.open) { if (saveT || draft) { e.preventDefault(); e.stopPropagation(); flush(); } return; }
  if (t && (t.closest('input,textarea,select,[contenteditable=true]') || t.isContentEditable)) return;
  if (e.ctrlKey || e.metaKey || e.altKey) return; if ([...document.querySelectorAll('.vs-layer [role=listbox]:not([hidden]), .vs-modal[open]')].some(x => x.getClientRects().length)) return; if (!S || !S.open) return;
  const k = e.key.toLowerCase();
  if (/^[1-9]$/.test(k)) { const row = S.saved[+k - 1]; if (row) { e.preventDefault(); e.stopPropagation(); choose(row.id); } }
  else if (k === 't') { e.preventDefault(); e.stopPropagation(); const b = $('#lp-test1'); if (!b.disabled) runTest(false); else if (b.dataset.vsTip) toast('info', 'Cannot test now', b.dataset.vsTip); }
}
on(window, 'keydown', keys, true);
if (Studio.conn) { Studio.conn.every('look', poll, 4000, 4000); Studio.conn.on(() => { if (alive() && S && S.open) { drawLive(); $$('[data-need-server]').forEach(b => { if (!online()) { b.disabled = true; b.setAttribute('data-vs-tip', NEEDS); } else if (b.getAttribute('data-vs-tip') === NEEDS) { b.disabled = false; b.removeAttribute('data-vs-tip'); } }); } }); }
Studio.lookStep = {html, wire, _state: () => S, _prompts: () => promptText};
Studio.addCommands && Studio.addCommands('look', () => { const out = []; if (!alive() || !S || !S.open) return out; const off = !online(); out.push({label: 'Test look on beat ' + testBeat, hint: 'Look · T', ok: !off && !!cur(), why: off ? NEEDS : 'Choose a look first', run: () => runTest(false)}, {label: 'Copy AI instructions for a look', hint: 'Look', ok: !off, why: NEEDS, run: () => copyAI(1)}, {label: 'Ask AI for 3 looks', hint: 'Look', ok: !off, why: NEEDS, run: () => copyAI(3)}); return out; });
