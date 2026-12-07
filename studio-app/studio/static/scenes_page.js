// Scenes step (IA v3, build session 8.1). Drawn into the frame's page layer for step "scenes": shell.js asks Studio.scenesStep.html() and calls .wire(layer) after it.
// State lives on the server (scenes_api.py). This file draws it and calls server.act. SEARCH IS ON HOLD (USER 2026-12-03): the Search tab, "Search again", candidates and the bulk search button are drawn but really disabled.
// Part 2 (v3-08b) fills the prompt area, upload-many and the card / diagram drawers: their buttons exist here, disabled with a reason. The hidden preamble never reaches this DOM (R13).
(window.__off = window.__off || {})['scenes'] && window.__off['scenes'].forEach(f => f());
const __mine = window.__off['scenes'] = [];
const on = (t, ev, fn, o) => { t.addEventListener(ev, fn, o); __mine.push(() => t.removeEventListener(ev, fn, o)); };
const Studio = window.Studio = window.Studio || {}, VS = window.VS;
const U = () => Studio.ui;
const esc = s => String(s == null ? '' : s).replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
const info = (t, d) => VS.infoBtn(t, d).replace('<button ', '<button data-vs-offline-ok ');
const online = () => !(Studio.conn && Studio.conn.state !== 'connected');
const NEEDS = 'Needs the server', SEARCH_HOLD = 'Search comes later', NEXT_PART = 'Built in the next part of this step', LATER = 'Built in a later session';
const plural = (n, a, b) => `${n} ${n === 1 ? a : (b || a + 's')}`;
const toast = (kind, title, text, o) => Studio.toast && Studio.toast(Object.assign({kind, title, text: text || ''}, o || {}));
const base = () => ((window.gradio_config && window.gradio_config.root) || location.origin).replace(/\/$/, '');
const fileURL = p => p ? base() + '/gradio_api/file=' + p.split('/').map(encodeURIComponent).join('/') : '';
const mmss = s => { s = Math.round(s || 0); return Math.floor(s / 60) + ':' + String(s % 60).padStart(2, '0'); };
const mb = n => (n / 1048576 >= 10 ? Math.round(n / 1048576) : (n / 1048576).toFixed(1)) + ' MB';
let S = null, R = null, cur = 0, filter = 'all', up = null, busy = 0, polling = false, shown = {ready: 0, total: 0}, dlg = null, pend = [], tween = null, saveT = null;
const $ = (s, r) => (r || R.root).querySelector(s), $$ = (s, r) => [...(r || R.root).querySelectorAll(s)];
const alive = () => !!(R && R.root.isConnected);
const beatOf = n => (S && S.beats || []).find(b => b.beat === n);
const WORD = {ready: 'ready', check: 'ready, with a note', 'needs media': 'needs media', blocked: 'blocked'};

async function call(a) {
  try {
    const r = await Promise.race([server.act(a), new Promise((_, rej) => setTimeout(() => rej(new Error('timeout')), 30000))]);
    if (!r || typeof r !== 'object') throw new Error('not delivered');
    Studio.ok && Studio.ok('scenes'); return r;
  } catch (e) { Studio.fail && Studio.fail('scenes'); return {ok: false, error: 'The server did not answer. Nothing was changed.', offline: true}; }
}
const why = t => String(t || '').replace(/^Not saved:\s*/i, '').split('. ')[0].slice(0, 80);
const save = async a => {
  busy++; Studio.save && Studio.save('saving'); const r = await call(a); busy--;
  if (r.ok === false) Studio.save && Studio.save('error', () => save(a), why(r.error)); else Studio.save && Studio.save('saved');
  return r;
};

// ------------------------------------------------------------------ icons (kit style, added to the frame's set)
function ensureIcons() {
  const I = U() && U().ICON; if (!I) return;
  const add = {upload: '<path d="M12 16V5M7.5 9.5L12 5l4.5 4.5M5 19h14"/>', trash: '<path d="M5.5 7.5h13M10 7.5V5.5h4v2M7.5 7.5l.7 11a1.5 1.5 0 0 0 1.5 1.4h4.6a1.5 1.5 0 0 0 1.5-1.4l.7-11"/>', close: '<path d="M6.5 6.5l11 11M17.5 6.5l-11 11"/>',
    undo: '<path d="M9 7L5 11l4 4M5 11h8a5 5 0 0 1 0 10h-2"/>', lib: '<rect x="4.5" y="5" width="15" height="14" rx="2"/><path d="M4.5 15l4-4 3.5 3.5 2.5-2.5 5 5"/>', ready: '<circle cx="12" cy="12" r="8.5"/><path d="M8.5 12.2l2.4 2.4 4.6-4.9"/>',
    need: '<circle cx="12" cy="12" r="8.5" stroke-dasharray="2.6 3"/>', block: '<circle cx="12" cy="12" r="8.5"/><path d="M9 9l6 6M15 9l-6 6"/>', note: '<path d="M12 4.5l8 14H4z"/><path d="M12 10v4M12 16.4v.1"/>', stale: '<path d="M19 12a7 7 0 1 1-2.2-5.1M19 5v4h-4"/>',
    edit: '<path d="M5 19l1-4L16.5 4.5l3 3L9 18z"/>', film: '<rect x="4.5" y="5.5" width="15" height="13" rx="2"/><path d="M9 5.5v13M15 5.5v13M4.5 10h4.5M15 10h4.5M4.5 14h4.5M15 14h4.5"/>', cards: '<rect x="5" y="6" width="14" height="12" rx="2"/><path d="M8.5 10h7M8.5 13.5h4.5"/>',
    arrow: '<path d="M5 12h14M13 6l6 6-6 6"/>', spark: '<path d="M12 4.5l1.8 5.2 5.2 1.8-5.2 1.8L12 18.5l-1.8-5.2L5 11.5l5.2-1.8z"/>', copy: '<rect x="8.5" y="8.5" width="10" height="11" rx="2"/><path d="M15.5 8.5V6.5a2 2 0 0 0-2-2h-7a2 2 0 0 0-2 2v8a2 2 0 0 0 2 2h2"/>', diagram: '<rect x="4.5" y="4.5" width="6" height="5" rx="1"/><rect x="13.5" y="14.5" width="6" height="5" rx="1"/><path d="M7.5 9.5v3.5h9v1.5"/>'};
  Object.keys(add).forEach(k => { if (!I[k]) I[k] = add[k]; });
}
const gi = c => { const k = c.state === 'ready' ? 'ready' : c.state === 'check' ? 'note' : c.state === 'blocked' ? 'block' : 'need'; return `<span class="scn-g scn-g--${c.state === 'needs media' ? 'need' : c.state}" role="img" aria-label="${esc(WORD[c.state] || c.state)}">${U().xi(k, 15)}</span>`; };

// ------------------------------------------------------------------ layout
function html() {
  ensureIcons();
  return `<div class="scn" id="scn" data-loading="1">
  <aside class="scn-rail" aria-label="Beats">
    <div class="scn-railtop"><div class="scn-head"><span class="vs-cap">Beats${info('One row per beat of the script. The strip shows every beat at once: filled = ready, outlined = needs media, hatched = blocked. Keys: J and K move, Shift J jumps to the next beat that needs media, 1 to 4 pick the filter.', 'scenes-beats')}</span><span class="scn-big" id="scn-big" aria-live="polite"></span></div>
      <div class="scn-ticks" id="scn-ticks" role="img"></div><p class="scn-sub" id="scn-sub"></p>
      <div class="scn-filters" id="scn-filters" role="group" aria-label="Filter beats"></div>
      <button class="vs-btn vs-btn--secondary vs-btn--sm scn-next" id="scn-next" type="button" data-vs-offline-ok>${U().xi('arrow', 14)}<span>Next beat that needs media</span><kbd>J</kbd></button></div>
    <div class="scn-listwrap col" id="scn-listwrap"><div class="scn-list" id="scn-list" role="listbox" aria-label="Beats" tabindex="-1"><div class="vs-skel" style="height:40px"></div></div></div>
  </aside>
  <main class="scn-main col" id="scn-main" aria-label="Beat in focus"><div class="scn-skel"><div class="vs-skel" style="width:40%;height:18px"></div><div class="vs-skel" style="width:80%;height:34px"></div><div class="vs-skel" style="width:100%;height:200px"></div></div></main>
  <aside class="scn-side col" id="scn-side" aria-label="Prompt and source"></aside></div>`;
}
const MENUS = {};
function sel(id, label, opts, val, o) {
  o = o || {}; return `<div class="scn-fld">${o.bare ? `<span class="vs-sr" id="${id}-l">${label}</span>` : `<span class="scn-lab" id="${id}-l">${label}${o.info ? info(o.info[0], o.info[1]) : ''}</span>`}<div class="vs-select" data-vs="select" id="${id}" data-placeholder="${esc(o.ph || 'Choose')}" aria-labelledby="${id}-l"${o.dis ? ' data-disabled' : ''}><span class="vs-select__label">${label}</span><button class="vs-select__btn" type="button"${o.dis ? ' disabled data-vs-tip="' + esc(o.dis) + '"' : ''}><span class="vs-select__val"></span><span class="vs-select__chev" data-vs-icon="chevron"></span></button><div class="vs-list">${opts.map(([v, l]) => `<div role="option" data-value="${esc(v)}"${String(v) === String(val) ? ' data-selected' : ''} data-label="${esc(l)}">${esc(l)}</div>`).join('')}</div></div></div>`;
}
const dis = (id, label, why, ic, cls) => `<button class="vs-btn ${cls || 'vs-btn--secondary'} vs-btn--sm" id="${id}" type="button" disabled data-vs-tip="${esc(why)}" aria-describedby="scn-why">${ic ? U().xi(ic, 14) : ''}<span>${label}</span></button>`;

// ------------------------------------------------------------------ left column
function drawCount(animate) {
  const c = S.counts, big = $('#scn-big'); if (!big) return;
  const to = c.ready, from = shown.ready;
  const paint = n => { big.innerHTML = `<b class="vs-num">${n}</b><span> / ${c.total} ready</span>`; };
  if (tween) cancelAnimationFrame(tween);
  if (!animate || from === to || VS.reduced()) { paint(to); } else { const t0 = performance.now(), d = 480; const f = t => { const k = Math.min(1, (t - t0) / d), e = 1 - Math.pow(1 - k, 3); paint(Math.round(from + (to - from) * e)); if (k < 1) tween = requestAnimationFrame(f); }; tween = requestAnimationFrame(f); }
  shown = {ready: to, total: c.total};
  big.setAttribute('aria-label', `${to} of ${c.total} beats ready`);
  const parts = []; if (c.need) parts.push(c.need + ' need media'); if (c.blocked) parts.push(c.blocked + ' blocked');
  $('#scn-sub').textContent = c.total ? (parts.length ? parts.join(', ') : 'Every beat is ready') : 'No beats yet';
  const tk = $('#scn-ticks'); const had = tk.children.length === S.beats.length;
  const html = S.beats.map(b => `<i class="scn-tick scn-tick--${b.state === 'needs media' ? 'need' : b.state}${b.beat === cur ? ' is-cur' : ''}" data-b="${b.beat}" title="Beat ${b.beat}: ${esc(WORD[b.state] || b.state)}"></i>`).join('');
  if (had) [...tk.children].forEach((el, i) => { const b = S.beats[i], k = 'scn-tick scn-tick--' + (b.state === 'needs media' ? 'need' : b.state) + (b.beat === cur ? ' is-cur' : ''); if (el.className !== k) { el.className = k; el.title = `Beat ${b.beat}: ${WORD[b.state] || b.state}`; } }); else tk.innerHTML = html;
  tk.setAttribute('aria-label', `${to} of ${c.total} beats ready` + (parts.length ? ', ' + parts.join(', ') : ''));
}
const visible = () => (S.beats || []).filter(b => filter === 'all' || (filter === 'need' && b.state === 'needs media') || (filter === 'blocked' && b.state === 'blocked') || (filter === 'cards' && b.filter_card));
function drawFilters() {
  const c = S.counts, F = [['all', 'All', c.total], ['need', 'Need media', c.need], ['blocked', 'Blocked', c.blocked], ['cards', 'Cards', c.cards]];
  $('#scn-filters').innerHTML = F.map(([k, l, n], i) => `<button class="scn-fchip" type="button" data-f="${k}" aria-pressed="${filter === k}" data-vs-offline-ok data-vs-tip="Show ${l.toLowerCase()} (key ${i + 1})">${l}<span class="vs-num">${n}</span></button>`).join('');
  const nx = $('#scn-next'), want = S.next;
  nx.disabled = !want; if (!want) nx.setAttribute('data-vs-tip', 'Every beat already has media or a card'); else nx.removeAttribute('data-vs-tip');
}
function thumbOf(b) {
  const p = b.poster || b.frame; if (p) return `<img src="${esc(fileURL(p))}" alt="" loading="lazy" decoding="async" draggable="false">`;
  return `<span class="scn-th__e">${U().xi(b.kind === 'card' ? 'cards' : b.kind === 'diagram' ? 'diagram' : 'lib', 16)}</span>`;
}
function rowHtml(b) {
  return `<div class="scn-row${b.beat === cur ? ' is-cur' : ''}" role="option" id="scn-r${b.beat}" data-b="${b.beat}" aria-selected="${b.beat === cur}" tabindex="${b.beat === cur ? 0 : -1}" aria-label="Beat ${b.beat}: ${esc(WORD[b.state] || b.state)}. ${esc(b.text.slice(0, 80))}">
    <span class="scn-n">${b.beat}</span><span class="scn-th">${thumbOf(b)}</span><span class="scn-t">${esc(b.text)}</span>${gi(b)}</div>`;
}
function drawList() {
  const box = $('#scn-list'), rows = visible(), top = $('#scn-listwrap').scrollTop;
  box.innerHTML = rows.length ? rows.map(rowHtml).join('') : `<p class="scn-empty">${filter === 'all' ? 'There are no beats yet. The script has to be split into beats first.' : 'No beats match this filter.'}</p>`;
  $('#scn-listwrap').scrollTop = top;
}

// ------------------------------------------------------------------ centre
function stateLine(b) {
  const word = b.state === 'needs media' ? 'Needs media' : b.state === 'check' ? 'Ready, with a note' : b.state === 'blocked' ? 'Blocked' : 'Ready';
  let fix = '';
  if (b.state === 'blocked') {
    if (b.stale) fix = `<button class="vs-btn vs-btn--primary vs-btn--sm" type="button" data-a="confirm">${U().xi('stale', 14)}<span>Still fits</span></button>`;
    else if (b.media && !b.media.origin) fix = `<button class="vs-btn vs-btn--secondary vs-btn--sm" type="button" data-a="fix-source">Say where it comes from</button>`;
    else if (b.media && !b.ptype) fix = `<button class="vs-btn vs-btn--secondary vs-btn--sm" type="button" data-a="fix-ptype">Choose the picture type</button>`;
    else if (b.media && b.ptype === 'photoreal') fix = `<button class="vs-btn vs-btn--secondary vs-btn--sm" type="button" data-a="fix-tag">Set the on-screen tag</button>`;
    else fix = `<button class="vs-btn vs-btn--secondary vs-btn--sm" type="button" data-a="focus-drop">Add a file</button>`;
  }
  return `<div class="scn-state" data-s="${b.state === 'needs media' ? 'need' : b.state}" role="status">${gi(b)}<b>${word}</b>${b.detail ? `<span>${esc(b.detail)}</span>` : ''}${fix}</div>`;
}
function dropHtml(b) {
  const lim = S.limits.mb, why = online() ? '' : ' aria-disabled="true"';
  if (up && up.beat === b.beat) {
    const C = 2 * Math.PI * 26, off = C * (1 - (up.frac || 0));
    return `<div class="scn-drop is-up${up.err ? ' is-err' : ''}" id="scn-drop" tabindex="0" role="group" aria-label="Upload progress" aria-busy="${!up.err}"><svg class="scn-ring" viewBox="0 0 64 64" aria-hidden="true"><circle cx="32" cy="32" r="26" class="scn-ring__bg"/><circle cx="32" cy="32" r="26" class="scn-ring__fg" stroke-dasharray="${C}" stroke-dashoffset="${off}"/></svg>
      <div class="scn-drop__t" role="status">${up.err ? `<b>Could not add ${esc(up.name)}</b><span class="scn-err">${esc(up.err)}</span><span class="scn-row2"><button class="vs-btn vs-btn--secondary vs-btn--sm" type="button" data-a="retry">Retry</button><button class="vs-btn vs-btn--ghost vs-btn--sm" type="button" data-a="dismiss-up">Dismiss</button></span>` : `<b>${up.phase === 'check' ? 'Checking' : 'Uploading'} ${esc(up.name)}</b><span class="vs-num">${up.phase === 'check' ? 'Reading the file and making a preview' : mb(up.sent || 0) + ' of ' + mb(up.size || 0)}</span>`}</div></div>`;
  }
  if (b.media) {
    const m = b.media, vid = m.kind !== 'image', dims = `${m.w} x ${m.h}` + (vid && m.duration ? ` · ${m.duration.toFixed(1)} s` : '');
    const pv = b.poster ? `<img src="${esc(fileURL(b.poster))}" alt="Preview of the media on beat ${b.beat}" draggable="false">` : `<span class="scn-th__e">${U().xi('lib', 28)}</span>`;
    return `<div class="scn-drop has-media" id="scn-drop" tabindex="0" role="button" aria-label="Media on beat ${b.beat}. Drop, paste or press Enter to replace it"${why}><span class="scn-pv">${pv}${vid ? `<span class="scn-kind">${U().xi('film', 13)}${esc(m.kind === 'gif' ? 'GIF' : 'Clip')}</span>` : ''}</span>
      <div class="scn-drop__t"><b class="scn-fn" title="${esc(m.orig_name)}">${esc(m.orig_name || 'media')}</b><span class="vs-num">${dims}</span>${b.dup_of && b.dup_of.length ? `<span class="scn-warn">${U().xi('note', 13)}Same file as beat ${b.dup_of.join(', ')}</span>` : ''}<span class="scn-faint">Drop, paste or choose another file to replace it (you will be asked).</span></div></div>`;
  }
  if (b.kind === 'card' || b.kind === 'diagram') {
    return `<div class="scn-drop has-media is-made" id="scn-drop" tabindex="0" role="button" aria-label="This beat shows a ${b.kind}. Drop or paste a file to replace it"${why}><span class="scn-pv">${b.frame ? `<img src="${esc(fileURL(b.frame))}" alt="The ${b.kind} drawn on beat ${b.beat}" draggable="false">` : ''}</span><div class="scn-drop__t"><b>A ${b.kind} drawn in the app</b><span class="scn-faint">${esc(b.detail)}. Drop a file to use media here instead (you will be asked).</span></div></div>`;
  }
  if (b.kind === 'picture') return `<div class="scn-drop" id="scn-drop" tabindex="0" role="button" aria-label="Archive pick on beat ${b.beat}"${why}><div class="scn-drop__t"><b>${U().xi('lib', 16)} Archive pick</b><span class="scn-faint">${esc(b.detail)}. Picked earlier from the archive search (read only). Drop your own file to use it instead.</span></div></div>`;
  return `<div class="scn-drop is-empty" id="scn-drop" tabindex="0" role="button" aria-label="Drop a picture, clip or GIF for beat ${b.beat}, or press Enter to choose a file"${why}><span class="scn-up">${U().xi('upload', 22)}</span>
    <div class="scn-drop__t"><b>Drop a picture, clip or GIF here</b><span>or paste from the clipboard <kbd>Ctrl V</kbd> · or choose a file</span><span class="scn-faint">One file at a time here. Up to ${lim} MB.</span></div></div>`;
}
function adjustHtml(b) {
  if (!b.media) return '';
  const vid = b.media.kind !== 'image';
  return `<div class="scn-adj" id="scn-adj"><span class="scn-lab">Fit${info('Auto keeps the whole picture when it nearly fits the frame and fills it otherwise. Fit always shows the whole picture with bars; Fill crops to cover the frame.', 'scenes-fit')}</span>
    <div class="vs-seg scn-seg" data-vs="seg" role="radiogroup" aria-label="Fit" id="scn-fit"><i class="vs-seg__thumb"></i>${[['auto', 'Auto'], ['fit', 'Fit'], ['fill', 'Fill']].map(([v, l]) => `<button class="vs-seg__opt" type="button" role="radio" data-value="${v}" aria-checked="${b.fit === v}">${l}</button>`).join('')}</div>
    ${vid ? `<label class="scn-fld scn-fld--in"><span class="scn-lab">Start at (s)</span><input class="scn-in" id="scn-in" type="number" min="0" step="0.1" value="${esc(b.in_s || 0)}" aria-label="Start the clip at this second"></label>` : ''}</div>`;
}
function mainHtml(b) {
  const c = S.counts, st = S.look;
  const miss = c.need;
  const banner = S.banner ? `<div class="scn-banner" id="scn-banner" role="note">${U().xi('info', 16)}<span>This video was made before Looks existed, so no look is chosen. Scenes works without one; prompts get a look once you choose it.</span><button class="vs-btn vs-btn--secondary vs-btn--sm" type="button" data-a="go-look">Choose a look</button><button class="vs-btn vs-btn--ghost vs-btn--sm" type="button" data-a="banner-done" data-vs-offline-ok>Skip</button></div>` : '';
  const lookChip = st.chosen ? `<button class="scn-look" type="button" data-a="go-look" data-vs-offline-ok data-vs-tip="Open the Look step">${U().xi('palette', 13)}<span>Look: ${esc(st.name || 'chosen')}</span></button>` : `<button class="scn-look is-none" type="button" data-a="go-look" data-vs-offline-ok>${U().xi('palette', 13)}<span>No look chosen</span></button>`;
  return `${banner}
  <div class="scn-eyeb"><span class="vs-cap">Step 4 of 8 · Beat ${b.beat} of ${c.total} · ${mmss(b.start_s)}</span>${lookChip}</div>
  <div class="scn-titlerow"><h1 class="scn-h1" id="scn-h1" tabindex="-1" title="${esc(b.text)}">${esc(b.text)}</h1><button class="vs-btn vs-btn--ghost vs-btn--sm" type="button" data-a="edit-text" data-vs-offline-ok data-vs-tip="Opens the Script step">${U().xi('edit', 14)}<span>Edit beat text</span></button></div>
  ${stateLine(b)}
  <div class="scn-bulk"><span class="scn-lab">All beats at once</span>
    ${dis('scn-bsearch', miss ? `Search media for the ${miss} missing` : 'Search media for the missing', SEARCH_HOLD, 'search')}${dis('scn-bcopy', miss ? `Copy prompts for ${miss} missing` : 'Copy prompts for the missing', NEXT_PART, 'copy')}
    ${dis('scn-bmany', 'Upload many, auto-assign', NEXT_PART, 'upload')}${dis('scn-bmake', 'Make cards &amp; diagrams', NEXT_PART, 'cards')}</div>
  <p class="scn-why vs-sr" id="scn-why">This control is unavailable right now. Its tooltip says why.</p>
  ${dropHtml(b)}
  <input type="file" id="scn-file" accept="image/*,video/*,.gif,.webp,.mp4,.mov,.webm" hidden aria-label="Choose a file for this beat" tabindex="-1">
  <div class="scn-acts"><button class="vs-btn vs-btn--secondary vs-btn--sm" id="scn-choose" type="button" data-need-server>${U().xi('upload', 14)}<span>Choose file</span></button>
    <button class="vs-btn vs-btn--secondary vs-btn--sm" id="scn-lib" type="button" data-need-server ${S.library ? '' : 'disabled data-vs-tip="The Library is empty. Add files on the Library page."'}>${U().xi('lib', 14)}<span>From Library${S.library ? ' (' + S.library + ')' : ''}</span></button>
    ${dis('scn-again', 'Search again', SEARCH_HOLD, 'search')}${dis('scn-builder', 'Prompt builder', LATER, 'spark')}${dis('scn-card', 'Make a card', NEXT_PART, 'cards')}${dis('scn-diag', 'Make a diagram', NEXT_PART, 'diagram')}${dis('scn-gif', 'Make a GIF', LATER, 'film')}
    ${b.media ? `<button class="vs-btn vs-btn--ghost vs-btn--sm scn-rm" id="scn-rm" type="button" data-need-server>${U().xi('trash', 14)}<span>Remove media</span></button>` : ''}</div>
  ${adjustHtml(b)}
  <section class="scn-sec" aria-labelledby="scn-tb"><h2 class="vs-cap" id="scn-tb">This beat</h2><div class="scn-two">
    ${sel('scn-tag', 'On-screen tag', S.tags, b.tag, {info: ['A small word drawn in the corner of the picture. AI-made adds the AI label; Legend, Disputed and Reconstruction mark a claim. Realistic AI needs a label before Review. Example: Disputed on a picture of a contested site.', 'scenes-tag'], dis: b.media ? '' : 'Add media to this beat first'})}
    ${sel('scn-pt', 'Picture type', S.ptypes, b.ptype, {info: ['Real is a photo, scan or drawing. AI realistic could be mistaken for a real photo and needs a label. AI stylised is clearly an illustration. Example: a Flow render that looks like a photograph is AI realistic.', 'scenes-ptype'], ph: 'Choose', dis: b.media ? '' : 'Add media to this beat first'})}</div>
    <p class="scn-hint" id="scn-hint">${b.media ? (b.ptype === 'photoreal' ? 'Realistic AI needs an on-screen label before Review, or an explicit "None".' : 'A small label drawn on the picture. Needed for disputed or reconstructed scenes.') : 'Add media first: the tag and the picture type belong to the picture.'}</p></section>
  <section class="scn-sec scn-cand" aria-labelledby="scn-cb"><h2 class="vs-cap" id="scn-cb">Search candidates for this beat</h2>
    <div class="scn-held" role="note">${U().xi('lock', 15)}<span><b>Search comes later.</b> Your own pictures, clips, Library files and cards come first. This area will show licence-safe candidates.</span>${dis('scn-cuse', 'Use', SEARCH_HOLD)}</div></section>`;
}
function drawMain() {
  const b = beatOf(cur), m = $('#scn-main'); if (!b) { m.innerHTML = S.beats.length ? '' : `<div class="scn-closed"><h1 class="scn-h1">No beats yet</h1><p class="scn-lede">The script is split into beats when you press Start process in the Script step.</p><button class="vs-btn vs-btn--secondary" type="button" data-a="edit-text" data-vs-offline-ok>Go to Script</button></div>`; return; }
  const top = m.scrollTop; m.innerHTML = mainHtml(b); VS.init(m); m.scrollTop = top; wireMain(b); applyOnline();
}
function wireMain(b) {
  const tag = $('#scn-tag'), pt = $('#scn-pt');
  if (tag) tag.addEventListener('vs:change', e => { if (e.detail.value !== b.tag) opBeat({op: 'tag', beat: b.beat, value: e.detail.value}, 'Tag saved'); });
  if (pt) pt.addEventListener('vs:change', e => { if (e.detail.value !== b.ptype) opBeat({op: 'ptype', beat: b.beat, value: e.detail.value}, 'Picture type saved'); });
  const fit = $('#scn-fit'); if (fit) fit.addEventListener('click', e => { const o = e.target.closest('.vs-seg__opt'); if (!o || o.dataset.value === b.fit) return; opBeat({op: 'adjust', beat: b.beat, fit: o.dataset.value, in_s: b.in_s}, 'Fit saved'); });
  const inn = $('#scn-in'); if (inn) inn.addEventListener('change', () => opBeat({op: 'adjust', beat: b.beat, fit: b.fit, in_s: inn.value}, 'Start saved'));
  const f = $('#scn-file'); f.onchange = () => { const x = [...f.files]; f.value = ''; if (x.length) giveFiles(x, b.beat); };
  $('#scn-choose').onclick = () => { if (!online()) return; f.click(); };
  $('#scn-lib').onclick = () => openLibrary(b.beat);
  const rm = $('#scn-rm'); if (rm) rm.onclick = () => removeMedia(b.beat);
  const dz = $('#scn-drop');
  if (dz) {
    dz.addEventListener('dragenter', e => { e.preventDefault(); dz.classList.add('over'); }); dz.addEventListener('dragover', e => { e.preventDefault(); dz.classList.add('over'); }); dz.addEventListener('dragleave', e => { if (!dz.contains(e.relatedTarget)) dz.classList.remove('over'); });
    dz.addEventListener('drop', e => { e.preventDefault(); dz.classList.remove('over'); const x = [...(e.dataTransfer.files || [])]; if (x.length) giveFiles(x, b.beat); });
    dz.addEventListener('keydown', e => { if ((e.key === 'Enter' || e.key === ' ') && e.target === dz && !dz.classList.contains('is-up')) { e.preventDefault(); if (online()) $('#scn-file').click(); } });
    dz.addEventListener('click', e => { if (e.target.closest('button')) return; if (!dz.classList.contains('is-up') && online()) $('#scn-file').click(); });
  }
}
function applyOnline() { if (!alive()) return; $$('[data-need-server]').forEach(x => { if (!online()) { x.disabled = true; x.dataset.wasTip = x.getAttribute('data-vs-tip') || ''; x.setAttribute('data-vs-tip', NEEDS); } else if (x.getAttribute('data-vs-tip') === NEEDS) { x.disabled = false; x.setAttribute('data-vs-tip', x.dataset.wasTip || ''); if (!x.dataset.wasTip) x.removeAttribute('data-vs-tip'); } }); const dz = $('#scn-drop'); if (dz) { if (!online()) dz.setAttribute('aria-disabled', 'true'); else dz.removeAttribute('aria-disabled'); } }

// ------------------------------------------------------------------ right column
let promptCache = {};
function sideHtml(b) {
  const m = b.media, ch = S.look.chosen;
  const stale = S.look.stale ? `<p class="scn-stalep">${U().xi('stale', 13)}<span>${plural(S.look.stale, 'copied prompt')} used an older look.</span></p>` : '';
  const originOpts = [['', 'Choose source'], ...S.origins];
  const lic = m ? (m.credit ? [m.credit.licence, m.credit.author && ('by ' + m.credit.author), m.credit.source].filter(Boolean).join(' · ') : (m.licence_note || (m.origin === 'own' ? 'Your own work' : m.origin && m.origin.startsWith('ai_') ? 'AI-made (' + (b.origin_label || '') + ')' : ''))) : '';
  return `<div class="scn-sidehead"><span class="vs-cap">Prompt for your image AI${info('The prompt is built from your look and this beat. You see the part you can change; the hidden instructions are added when you copy. Copying, variants and a per-beat override come in the next part of this step.', 'scenes-prompt')}</span>${dis('scn-bset', 'Beat settings', NEXT_PART, 'sliders', 'vs-btn--ghost')}</div>
  <div class="vs-seg scn-seg scn-tabs" role="tablist" aria-label="Tool" id="scn-tabs" style="--n:3"><i class="vs-seg__thumb"></i><button class="vs-seg__opt" type="button" role="tab" aria-selected="true" data-value="image" aria-controls="scn-pr">Image AI</button><button class="vs-seg__opt" type="button" role="tab" aria-selected="false" data-value="video" disabled data-vs-tip="${NEXT_PART}">Video AI</button><button class="vs-seg__opt" type="button" role="tab" aria-selected="false" data-value="search" disabled data-vs-tip="${SEARCH_HOLD}">Search</button></div>
  <div class="scn-pr" id="scn-pr" role="tabpanel" aria-label="Prompt, visible part"><div class="scn-pr__b" id="scn-prb">${ch ? '<div class="vs-skel" style="height:56px"></div>' : '<p class="scn-faint">Choose a look in the Look step: it is part of every prompt.</p>'}</div></div>
  ${stale}<div class="scn-btnrow"><button class="vs-btn vs-btn--primary scn-copy" type="button" disabled data-vs-tip="${NEXT_PART}" aria-describedby="scn-why">${U().xi('copy', 14)}<span>Copy prompt</span><kbd>C</kbd></button>${dis('scn-var', 'Variants', NEXT_PART, 'spark')}</div>
  <section class="scn-sec"><h2 class="vs-cap">Paste a prompt another AI wrote${info('Use this when another AI wrote a better prompt for this beat. Checked before saving. Built in the next part of this step.', 'scenes-override')}</h2><textarea class="scn-ta" disabled aria-label="Prompt another AI wrote for this beat" placeholder="Paste the prompt or JSON another AI wrote for this beat" data-vs-tip="${NEXT_PART}"></textarea>${dis('scn-ovr', 'Use as this beat\'s prompt', NEXT_PART)}</section>
  <section class="scn-sec scn-meta" aria-label="Source and licence">
    <div class="scn-mrow"><span class="scn-lab">Source${info('Where this file comes from: AI tool, your own work, or another source. Another source needs a licence note: why you may use the file.', 'scenes-source')}</span><div class="scn-mval">${m ? sel('scn-or', 'Source', originOpts, m.origin || '', {ph: 'Choose source', bare: true}) : '<span class="scn-faint">no media yet</span>'}</div></div>
    ${m && m.origin === 'other' ? `<div class="scn-mrow"><span class="scn-lab">Licence note</span><div class="scn-mval"><input class="scn-in" id="scn-lic" type="text" maxlength="300" value="${esc(m.licence_note || '')}" aria-label="Licence note: why you may use this file" placeholder="Where it is from and why you may use it"></div></div>` : ''}
    <div class="scn-mrow"><span class="scn-lab">Licence</span><div class="scn-mval"><span id="scn-licv">${m ? (esc(lic) || '<span class="scn-faint">not set yet</span>') : '—'}</span></div></div>
    ${m && b.credit && b.credit.url ? `<div class="scn-mrow"><span class="scn-lab">Credit</span><div class="scn-mval"><span class="scn-cr">${esc(b.credit.title || '')}${b.credit.author ? ' by ' + esc(b.credit.author) : ''}</span></div></div>` : ''}
    ${m && (b.tag === 'ai' || m.ai_class === 'photoreal') ? `<div class="scn-mrow"><span class="scn-lab">Label text</span><div class="scn-mval"><input class="scn-in" id="scn-lab" type="text" maxlength="60" value="${esc(m.label || '')}" aria-label="On-screen label text" placeholder="${m.ai_class === 'photoreal' ? 'Needed for realistic AI' : 'Label drawn on the picture'}"></div></div>` : ''}
    <div class="scn-mrow"><span class="scn-lab">On screen</span><div class="scn-mval"><b>${esc((S.tags.find(t => t[0] === b.tag) || [0, 'None'])[1])}${b.tag === 'none' ? ' tag' : ''}</b>${m && b.ptype === 'photoreal' && b.claim ? '<span class="scn-faint"> · the AI label stays on realistic AI</span>' : ''}</div></div></section>`;
}
async function drawSide() {
  const b = beatOf(cur), s = $('#scn-side'); if (!b) { s.innerHTML = ''; return; }
  const top = s.scrollTop; s.innerHTML = sideHtml(b); VS.init(s); s.scrollTop = top;
  const or = $('#scn-or'); if (or) or.addEventListener('vs:change', e => { if (e.detail.value && e.detail.value !== (b.media.origin || '')) opBeat({op: 'source', beat: b.beat, origin: e.detail.value}, 'Source saved'); });
  const li = $('#scn-lic'); if (li) li.addEventListener('change', () => opBeat({op: 'source', beat: b.beat, licence_note: li.value}, 'Licence note saved'));
  const lb = $('#scn-lab'); if (lb) lb.addEventListener('change', () => opBeat({op: 'source', beat: b.beat, label: lb.value}, 'Label saved'));
  if (S.look.chosen) { const n = b.beat, r = await call({op: 'prompt', beat: n, tool: 'image'}); if (!alive() || cur !== n) return; const box = $('#scn-prb'); if (!box) return;
    if (r.ok === false) box.innerHTML = `<p class="scn-err">${esc(r.error)}</p>`; else if (!r.chosen) box.innerHTML = '<p class="scn-faint">Choose a look in the Look step: it is part of every prompt.</p>';
    else box.innerHTML = r.segments.map(g => g.kind === 'look' ? `<div><span class="scn-tagw">[look]</span> ${esc(g.text)}</div>` : g.kind === 'beat' ? `<div><span class="scn-tagw">[beat ${g.n || ''}]</span> ${esc(g.text)}</div>` : '').join('') + `<div class="scn-hid">${U().xi('lock', 13)}<span>hidden instructions, ${plural(r.hidden_lines, 'line')}, copied with the prompt</span></div>`; }
}

// ------------------------------------------------------------------ drawing and focus
function drawAll(first) {
  if (!S || !alive()) return;
  if (!beatOf(cur)) cur = (S.beats[0] || {}).beat || 0;
  R.root.removeAttribute('data-loading');
  drawCount(!first); drawFilters(); drawList(); drawMain(); drawSide();
}
function select(n, o) {
  o = o || {}; if (!beatOf(n)) return; const changed = n !== cur; cur = n;
  if (filter !== 'all' && !visible().some(b => b.beat === n)) { filter = 'all'; drawFilters(); }
  $$('.scn-row.is-cur').forEach(r => { r.classList.remove('is-cur'); r.setAttribute('aria-selected', 'false'); r.tabIndex = -1; });
  let row = $('#scn-r' + n); if (!row) { drawList(); row = $('#scn-r' + n); }
  if (row) { row.classList.add('is-cur'); row.setAttribute('aria-selected', 'true'); row.tabIndex = 0; row.scrollIntoView({block: 'nearest'}); if (o.focusRow) row.focus({preventScroll: true}); }
  $$('.scn-tick').forEach(t => t.classList.toggle('is-cur', +t.dataset.b === n));
  if (changed || o.force) { drawMain(); drawSide(); if (changed) prefsSave({beat: n}); const m = $('#scn-main'); if (m && changed) m.scrollTop = 0; }
  if (o.focusDrop) { const dz = $('#scn-drop'); if (dz) dz.focus({preventScroll: true}); }
}
function prefsSave(p) { clearTimeout(saveT); saveT = setTimeout(() => { if (online()) call(Object.assign({op: 'prefs'}, p, {filter, beat: cur})); }, 400); }
const step = d => { const v = visible(); if (!v.length) return; const i = v.findIndex(b => b.beat === cur); select(v[Math.max(0, Math.min(v.length - 1, (i < 0 ? 0 : i + d)))].beat, {focusRow: true}); };
function nextNeeding(from) { const need = S.beats.filter(b => b.state === 'needs media').map(b => b.beat); return need.find(n => n > from) || need[0] || 0; }
function jumpNeeding() { const n = nextNeeding(cur); if (!n) { toast('info', 'Nothing is missing', 'Every beat has media, a card or a diagram.'); return; } select(n, {focusDrop: true}); }
function setFilter(f) { filter = f; drawFilters(); drawList(); const v = visible(); if (v.length && !v.some(b => b.beat === cur)) select(v[0].beat); prefsSave({}); }

// ------------------------------------------------------------------ getting media in
function applyReply(r, label) {
  if (r.beat) { const i = S.beats.findIndex(x => x.beat === r.beat.beat); if (i >= 0) S.beats[i] = r.beat; }
  if (r.counts) S.counts = r.counts; if (r.next !== undefined) S.next = r.next; if (r.sig) S.sig = r.sig;
  try { if (Studio.refresh) Studio.refresh(true); } catch (e) { /* the frame's own poll catches up */ }          // frame row, footer, Home counters follow at once (one derivation: steps.derive)
}
async function opBeat(a, label) {
  const r = await save(a); if (!alive()) return r;
  if (r.ok === false) { toast('error', 'Not saved', r.error || ''); await refresh(true); return r; }
  applyReply(r); drawCount(true); drawFilters(); drawList(); const act = document.activeElement; if (!act || !act.closest || !act.closest('#scn-side input')) { drawMain(); drawSide(); } else drawMain();
  wasReady(r); return r;
}
function wasReady(r) {
  if (!r || !r.beat) return;
  if (r.beat.state === 'ready' && S.next && S.next !== r.beat.beat) toast('ok', `Beat ${r.beat.beat} is ready`, `Beat ${S.next} still needs media.`, {action: {label: 'Next beat that needs media', fn: () => select(S.next, {focusDrop: true})}, key: 'scn-ready'});
}
function undoToast(title, u) {
  if (!u) return; const ids = [u.old, u.new].filter(Boolean); pend.push(...ids);
  const done = () => { const mine = ids.filter(i => pend.includes(i)); pend = pend.filter(i => !ids.includes(i)); if (mine.length && alive()) call({op: 'purge', ids: mine}); };
  toast('ok', title, u.old ? 'The previous file is kept until this message goes away.' : '', {timeout: 9000, key: 'scn-undo' + Math.random(), action: {label: 'Undo', fn: async () => { pend = pend.filter(i => !ids.includes(i)); const r = await save({op: 'undo', beat: u.beat, old: u.old, new: u.new}); if (!alive()) return; if (r.ok === false) { toast('error', 'Could not undo', r.error); return; } applyReply(r); select(u.beat, {force: true}); drawCount(true); drawFilters(); drawList(); toast('ok', 'Undone', ''); }}});
  setTimeout(done, 10500);
}
function giveFiles(files, beat) {
  if (!online()) { toast('warn', 'Not connected', NEEDS); return; }
  if (up && !up.err) { toast('info', 'One upload at a time', 'Wait for the current file.'); return; }
  if (files.length > 1) { toast('info', 'One file at a time', 'Dropping several files at once (Upload many) comes in the next part. Drop one file.'); return; }
  const f = files[0]; if (!/^(image|video)\//.test(f.type) && !/\.(png|jpe?g|webp|gif|mp4|mov|webm|m4v)$/i.test(f.name)) { up = {beat, name: f.name, err: 'This is not a picture, clip or GIF.', file: f}; drawMain(); return; }
  if (f.size > S.limits.mb * 1048576) { up = {beat, name: f.name, err: `${mb(f.size)} is over the ${S.limits.mb} MB limit.`, file: f}; drawMain(); return; }
  if (!f.size) { up = {beat, name: f.name, err: 'The file is empty.', file: f}; drawMain(); return; }
  sendFile(f, beat, {});
}
function xhrUpload(f, onp) {
  return new Promise((res, rej) => { const x = new XMLHttpRequest(), fd = new FormData(); fd.append('files', f, f.name); x.open('POST', base() + '/gradio_api/upload');
    x.upload.onprogress = e => { if (e.lengthComputable) onp(e.loaded, e.total); }; x.onload = () => { if (x.status === 413) rej(new Error('the server refused the file as too large')); else if (x.status >= 200 && x.status < 300) { try { res(JSON.parse(x.responseText)[0]); } catch (e) { rej(new Error('the upload answer was not understood')); } } else rej(new Error(`upload failed (${x.status})`)); };
    x.onerror = () => rej(new Error('the connection dropped during the upload')); x.onabort = () => rej(new Error('upload cancelled')); x.send(fd); });
}
async function sendFile(f, beat, extra) {
  up = {beat, name: f.name, size: f.size, sent: 0, frac: 0, phase: 'send', file: f, path: (extra && extra.path) || null}; select(beat); drawMain(); busy++;
  try {
    if (!up.path) up.path = await xhrUpload(f, (l, t) => { if (!up) return; up.sent = l; up.frac = t ? l / t : 0; const fg = $('.scn-ring__fg'); if (fg) fg.style.strokeDashoffset = (2 * Math.PI * 26) * (1 - up.frac); const tx = $('.scn-drop__t .vs-num'); if (tx) tx.textContent = mb(l) + ' of ' + mb(t); });
    if (!alive()) return; up.phase = 'check'; up.frac = 1; drawMain();
    Studio.save && Studio.save('saving'); const r = await call(Object.assign({op: 'drop', beat, path: up.path, name: f.name}, extra || {}));
    if (!alive()) return;
    if (r.need_choice) { up.phase = 'ask'; busy--; busy++; askReplace(f, beat, r, extra); return; }
    if (r.duplicate) { askDuplicate(f, beat, r, extra); return; }
    if (r.ok === false) { up.err = r.error; Studio.save && Studio.save('error', () => sendFile(f, beat, extra), why(r.error)); drawMain(); return; }
    done(r, beat);
  } catch (e) { if (!alive()) return; up = up && Object.assign(up, {err: (e && e.message || 'upload failed') + '. Nothing was added.'}); Studio.save && Studio.save('error', () => sendFile(f, beat, extra), 'upload failed'); drawMain(); } finally { busy--; }
}
function done(r, beat) {
  up = null; Studio.save && Studio.save('saved'); applyReply(r); const to = r.moved_to || beat; select(to, {force: true}); drawCount(true); drawFilters(); drawList();
  if (r.msg && r.msg.text) toast('ok', r.msg.text, '', {key: 'scn-added'}); undoToast('Replaced the media on beat ' + to, r.undo);
  const fs = $('#scn-or'); if (fs && beatOf(to) && beatOf(to).media && !beatOf(to).media.origin) { const bt = fs.querySelector('button'); if (bt) bt.focus({preventScroll: false}); }
}
async function askReplace(f, beat, r, extra) {
  const choice = await openDialog({title: `Beat ${beat} already has media`, body: `${esc(f.name)} would replace it. The old file is kept until the Undo message goes away.`, buttons: [['replace', 'Replace', 'primary'], ...(r.can_keep ? [['keep', `Keep both: put the new file on beat ${r.next}`, 'secondary']] : []), ['cancel', 'Cancel', 'ghost']], first: 'cancel'});
  if (!alive()) return; if (choice === 'cancel' || !choice) { up = null; drawMain(); toast('info', 'Nothing changed', ''); return; }
  up.phase = 'check'; drawMain(); const x = await call(Object.assign({op: extra && extra.lib ? 'use_library' : 'drop', beat, path: up.path, name: f.name}, extra || {}, {mode: choice}));
  if (!alive()) return; if (x.ok === false) { up.err = x.error; drawMain(); return; } done(x, beat);
}
async function askDuplicate(f, beat, r, extra) {
  const choice = await openDialog({title: 'This file is already in the video', body: `${esc(f.name)} is already used on beat ${r.beats.join(', ')}. Use that same media again, or add the file as a separate copy.`, buttons: [['use', 'Use existing', 'primary'], ['new', 'Add anyway', 'secondary'], ['cancel', 'Cancel', 'ghost']], first: 'use'});
  if (!alive()) return; if (choice === 'cancel' || !choice) { up = null; drawMain(); return; }
  if (choice === 'use') { up = null; const x = await save({op: 'use_existing', beat, media_id: r.media_id}); if (!alive()) return; if (x.need_choice) { drawMain(); toast('info', 'Beat already has media', 'Remove it first, or drop a different file.'); return; } if (x.ok === false) { toast('error', 'Not added', x.error); drawMain(); return; } done(x, beat); return; }
  sendFile(f, beat, Object.assign({}, extra || {}, {dup_ok: true, path: up && up.path}));
}
async function removeMedia(beat) { const r = await save({op: 'remove', beat}); if (!alive()) return; if (r.ok === false) { toast('error', 'Not removed', r.error); return; } applyReply(r); select(beat, {force: true}); drawCount(true); drawFilters(); drawList(); undoToast('Media removed from beat ' + beat, r.undo); }

// ------------------------------------------------------------------ dialogs and the Library picker
function closeDlg(v) { if (!dlg) return; const d = dlg; dlg = null; d.el.remove(); document.removeEventListener('keydown', d.key, true); d.res(v); const dz = alive() && ($('#scn-drop') || $('#scn-choose')); if (dz && d.ret && d.ret.isConnected) d.ret.focus(); else if (dz) dz.focus && dz.focus(); }
function openDialog(o) {
  closeDlg(null); const ret = document.activeElement;
  return new Promise(res => {
    const el = document.createElement('div'); el.className = 'scn-over'; el.setAttribute('role', 'dialog'); el.setAttribute('aria-modal', 'true'); el.setAttribute('aria-labelledby', 'scn-dt');
    el.innerHTML = `<div class="scn-over__c"><h2 id="scn-dt">${esc(o.title)}</h2><p>${o.body}</p><div class="scn-over__b">${o.buttons.map(([k, l, c]) => `<button class="vs-btn vs-btn--${c}" type="button" data-k="${k}">${esc(l)}</button>`).join('')}</div></div>`;
    document.body.appendChild(el); const key = e => { if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); closeDlg('cancel'); } else if (e.key === 'Tab') { const f = [...el.querySelectorAll('button')], i = f.indexOf(document.activeElement); e.preventDefault(); f[(i + (e.shiftKey ? f.length - 1 : 1) + f.length) % f.length].focus(); } };
    document.addEventListener('keydown', key, true); dlg = {el, key, res, ret}; el.querySelectorAll('button').forEach(b => b.onclick = () => closeDlg(b.dataset.k)); (el.querySelector(`[data-k="${o.first}"]`) || el.querySelector('button')).focus();
  });
}
let libRows = [], libT = null;
async function openLibrary(beat) {
  if (!online()) return; closeDlg(null); const ret = document.activeElement;
  const el = document.createElement('div'); el.className = 'scn-over'; el.setAttribute('role', 'dialog'); el.setAttribute('aria-modal', 'true'); el.setAttribute('aria-labelledby', 'scn-lt');
  el.innerHTML = `<div class="scn-over__c scn-lib"><div class="scn-over__h"><h2 id="scn-lt">Use a Library file on beat ${beat}${info('Copies the file into this video with its licence and credit filled in. Nothing is changed in the Library. If the beat already has media you are asked first.', 'scenes-library')}</h2><button class="vs-ibtn" type="button" id="scn-lx" aria-label="Close">${U().xi('close', 16)}</button></div>
    <input class="scn-in" id="scn-lq" type="search" placeholder="Search by name, source or licence" aria-label="Search the Library"><div class="scn-liblist col" id="scn-ll" role="list" aria-live="polite"><div class="vs-skel" style="height:44px"></div></div></div>`;
  document.body.appendChild(el);
  const close = () => { el.remove(); document.removeEventListener('keydown', key, true); dlg = null; if (ret && ret.isConnected) ret.focus(); };
  const key = e => { if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); close(); } else if (e.key === 'Tab') { const f = [...el.querySelectorAll('button:not([disabled]),input')], i = f.indexOf(document.activeElement); e.preventDefault(); f[(i + (e.shiftKey ? f.length - 1 : 1) + f.length) % f.length].focus(); } };
  document.addEventListener('keydown', key, true); dlg = {el, key, res: () => { }, ret, close};
  el.querySelector('#scn-lx').onclick = close; const q = el.querySelector('#scn-lq'); q.focus();
  const load = async () => { const r = await call({op: 'library', q: q.value}); const box = el.querySelector('#scn-ll'); if (!box) return; if (r.ok === false) { box.innerHTML = `<p class="scn-err">${esc(r.error)}</p>`; return; } libRows = r.rows;
    box.innerHTML = r.rows.length ? r.rows.map(x => `<div class="scn-lrow" role="listitem"><span class="scn-lk">${esc(x.kind_label)}</span><span class="scn-ln"><b>${esc(x.name)}</b><small>${esc(x.licence)}${x.used_n ? ' · used in ' + x.used_n + ' video' + (x.used_n === 1 ? '' : 's') : ''}</small></span><button class="vs-btn vs-btn--secondary vs-btn--sm" type="button" data-id="${esc(x.id)}" aria-label="Use ${esc(x.name)} on beat ${beat}">Use here</button></div>`).join('') : `<p class="scn-empty">${q.value ? 'Nothing in the Library matches.' : 'The Library is empty.'}</p>`; };
  q.oninput = () => { clearTimeout(libT); libT = setTimeout(load, 180); }; load();
  el.querySelector('#scn-ll').addEventListener('click', async e => { const bt = e.target.closest('button[data-id]'); if (!bt) return; bt.setAttribute('aria-busy', 'true'); const r = await save({op: 'use_library', beat, id: bt.dataset.id}); if (!alive()) return;
    if (r.need_choice) { close(); const row = libRows.find(x => x.id === bt.dataset.id) || {name: 'The Library file'}; const c = await openDialog({title: `Beat ${beat} already has media`, body: `${esc(row.name)} would replace it. The old file is kept until the Undo message goes away.`, buttons: [['replace', 'Replace', 'primary'], ...(r.can_keep ? [['keep', `Keep both: put it on beat ${r.next}`, 'secondary']] : []), ['cancel', 'Cancel', 'ghost']], first: 'cancel'}); if (c === 'cancel' || !c) return;
      const x = await save({op: 'use_library', beat, id: bt.dataset.id, mode: c}); if (x.ok === false) { toast('error', 'Not added', x.error); return; } done(x, beat); return; }
    bt.removeAttribute('aria-busy'); if (r.ok === false) { toast('error', 'Not added', r.error); return; } close(); done(r, beat); });
}

// ------------------------------------------------------------------ state, polling, wiring
async function refresh(force) {
  const r = await call({op: 'state', sig: force ? '' : S && S.sig, force: !!force}); if (!alive()) return;
  if (r.same) return; if (r.ok === false) { if (!S) showFail(r); return; }
  const first = !S; const prevCur = cur; S = r; if (first) { filter = S.prefs.filter || 'all'; if (!visible().length) filter = 'all'; cur = beatOf(S.prefs.beat) ? S.prefs.beat : 0; if (cur && !visible().some(b => b.beat === cur)) filter = 'all'; shown = {ready: S.counts.ready, total: S.counts.total}; }
  if (r.error) { $('#scn-main').innerHTML = `<p class="scn-err" role="alert">${esc(r.error)}</p>`; return; }
  const typing = !first && document.activeElement && document.activeElement.closest && document.activeElement.closest('#scn-side input, #scn-main input');
  if (first || !typing) drawAll(first); else { drawCount(true); drawFilters(); drawList(); }
}
function showFail(r) { $('#scn-main').innerHTML = `<div class="scn-closed"><p class="scn-err" role="alert">${esc(r.error || 'The Scenes step could not be loaded.')}</p><button class="vs-btn vs-btn--secondary" type="button" id="scn-retry">Retry</button></div>`; $('#scn-retry').onclick = () => { $('#scn-main').innerHTML = '<div class="vs-skel" style="height:80px"></div>'; refresh(true); }; }
async function poll() { if (!alive() || polling || document.hidden || !S || busy || up || dlg || !online()) return; polling = true; try { await refresh(false); } finally { polling = false; } }
function wire(layer) {
  document.querySelectorAll('.scn-over').forEach(e => e.remove());
  R = {root: layer.querySelector('#scn') || layer}; S = null; up = null; dlg = null; busy = 0; promptCache = {};
  const root = R.root;
  root.addEventListener('click', e => {
    const f = e.target.closest('[data-f]'); if (f) { setFilter(f.dataset.f); return; }
    const row = e.target.closest('.scn-row'); if (row) { select(+row.dataset.b, {focusRow: true}); return; }
    const tk = e.target.closest('.scn-tick'); if (tk) { select(+tk.dataset.b, {focusRow: true}); return; }
    if (e.target.closest('#scn-next')) { jumpNeeding(); return; }
    const a = e.target.closest('[data-a]'); if (!a) return; const k = a.dataset.a, b = beatOf(cur);
    if (k === 'confirm') opBeat({op: 'confirm', beat: cur}, 'Still fits');
    else if (k === 'fix-source') { const x = $('#scn-or .vs-select__btn'); if (x) x.focus(); }
    else if (k === 'fix-ptype') { const x = $('#scn-pt .vs-select__btn'); if (x) x.focus(); }
    else if (k === 'fix-tag') { const x = $('#scn-tag .vs-select__btn'); if (x) x.focus(); }
    else if (k === 'focus-drop') { const x = $('#scn-drop'); if (x) x.focus(); }
    else if (k === 'go-look') Studio.go('video', 'look');
    else if (k === 'edit-text') Studio.go('video', 'script');
    else if (k === 'banner-done') save({op: 'banner_done'}).then(r => { if (alive() && r.ok !== false) { S.banner = false; const x = $('#scn-banner'); if (x) x.remove(); } });
    else if (k === 'retry' && up && up.file) { const f2 = up.file, bt = up.beat; up = null; giveFiles([f2], bt); }
    else if (k === 'dismiss-up') { up = null; drawMain(); }
  });
  root.addEventListener('keydown', e => { const row = e.target.closest('.scn-row'); if (row && (e.key === 'ArrowDown' || e.key === 'ArrowUp')) { e.preventDefault(); step(e.key === 'ArrowDown' ? 1 : -1); } else if (row && (e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); select(+row.dataset.b, {focusDrop: true}); } });
  mountHelpKeys();
  const lv = () => { if (!alive() || (Studio.view && Studio.view().step !== 'scenes')) { unmountHelpKeys(); closeDlg(null); document.querySelectorAll('.scn-over').forEach(e => e.remove()); document.removeEventListener('studio:view', lv); } };
  document.addEventListener('studio:view', lv); __mine.push(() => document.removeEventListener('studio:view', lv));
  const whyEl = document.createElement('span'); whyEl.className = 'vs-sr'; root.appendChild(whyEl);
  VS.init(root); refresh(true);
}
const HELP_KEYS = [['J / K', 'Next / previous beat (Scenes)'], ['Shift J', 'Next beat that needs media (Scenes)'], ['T', 'On-screen tag of this beat (Scenes)'], ['Ctrl V', 'Paste an image from the clipboard onto this beat (Scenes)'], ['1 to 4', 'Filter beats: All, Need media, Blocked, Cards (Scenes)']];
function mountHelpKeys() { const dl = document.querySelector('#help-dlg .sh-rows'); if (!dl || dl.querySelector('[data-scn-key]')) return; HELP_KEYS.forEach(([k, d]) => { const r = document.createElement('div'); r.dataset.scnKey = '1'; r.innerHTML = `<dt>${esc(k)}</dt><dd>${esc(d)}</dd>`; dl.appendChild(r); }); }
function unmountHelpKeys() { document.querySelectorAll('[data-scn-key]').forEach(e => e.remove()); }
function typing(t) { return !!(t && t.closest && (t.closest('input,textarea,select,[contenteditable=true]') || t.isContentEditable)); }
function keys(e) {
  if (!alive() || dlg || document.querySelector('.scn-over') || !S) return; const t = e.target;
  if (typing(t) || e.ctrlKey || e.metaKey || e.altKey) return; if (document.querySelector('.vs-layer [role=listbox]:not([hidden]), .vs-modal[open]')) return;
  const k = e.key;
  if (k === 'J' || (k === 'j' && e.shiftKey)) { e.preventDefault(); e.stopPropagation(); jumpNeeding(); }
  else if (k === 'j') { e.preventDefault(); e.stopPropagation(); step(1); }
  else if (k === 'k' || k === 'K') { e.preventDefault(); e.stopPropagation(); step(-1); }
  else if (k === 't' || k === 'T') { e.preventDefault(); e.stopPropagation(); const x = $('#scn-tag .vs-select__btn'); if (x && !x.disabled) { x.focus(); x.click(); } else toast('info', 'Add media first', 'The on-screen tag belongs to the picture.'); }
  else if (/^[1-4]$/.test(k)) { e.preventDefault(); e.stopPropagation(); setFilter(['all', 'need', 'blocked', 'cards'][+k - 1]); }
}
on(window, 'keydown', keys, true);
on(window, 'paste', e => {
  if (!alive() || !S || dlg || document.querySelector('.scn-over') || typing(e.target)) return; const items = [...((e.clipboardData && e.clipboardData.items) || [])].filter(i => i.kind === 'file' && /^image\//.test(i.type));
  if (!items.length) { toast('info', 'No image in the clipboard', 'Copy a picture first, then press Ctrl V.', {key: 'scn-noimg'}); return; } e.preventDefault(); const f = items[0].getAsFile(); if (!f) return;
  giveFiles([new File([f], f.name && f.name !== 'image.png' ? f.name : 'pasted-' + Date.now() + '.png', {type: f.type})], cur);
});
on(window, 'dragover', e => { if (alive() && e.dataTransfer && [...e.dataTransfer.types].includes('Files') && !e.target.closest('#scn-drop')) e.preventDefault(); });
on(window, 'drop', e => { if (alive() && e.dataTransfer && [...e.dataTransfer.types].includes('Files') && !e.target.closest('#scn-drop')) e.preventDefault(); });
on(window, 'beforeunload', e => { if (alive() && (up && !up.err)) { e.preventDefault(); e.returnValue = ''; } });
if (Studio.conn) { Studio.conn.every('scenes', poll, 3000, 3000); Studio.conn.on(() => { if (alive() && S) { applyOnline(); } }); }
Studio.scenesStep = {html, wire, _state: () => S, _cur: () => cur};
Studio.addCommands && Studio.addCommands('scenes', () => { const out = []; if (!alive() || !S) return out; const off = !online(); out.push({label: 'Next beat that needs media', hint: 'Scenes · Shift J', ok: !!S.next, why: 'Every beat has media', run: jumpNeeding}, {label: 'Choose a file for beat ' + cur, hint: 'Scenes', ok: !off, why: NEEDS, run: () => { const f = $('#scn-file'); if (f) f.click(); }}); return out; });
