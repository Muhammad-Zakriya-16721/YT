// Home, Video home and the read-only Preview of a locked step (IA v3, build session 3). Drawn into the frame's page layer (#vs-layer): shell.js asks Studio.pageHtml(view, P) for the HTML and
// calls Studio.pageWire(layer, view) after it. The video list and every strip come from the server (home_api -> steps.derive); Video home and Preview use the frame's own state (Studio.state()),
// so the numbers on all pages and in the footer are one derivation. Nothing here changes data except opening a video / starting a new one.
(window.__off = window.__off || {})['home'] && window.__off['home'].forEach(f => f());
const __mine = window.__off['home'] = [];
const Studio = window.Studio = window.Studio || {}, VS = window.VS;
const esc = s => String(s == null ? '' : s).replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
const store = {get: k => { try { return localStorage.getItem(k); } catch (e) { return null; } }, set: (k, v) => { try { localStorage.setItem(k, v); } catch (e) { /* private window */ } }};
const U = () => Studio.ui;
const layerEl = () => document.getElementById('vs-layer');
const SORTS = {recent: 'Last edited', name: 'Name', status: 'Needs work first'};
const WORD = {done: 'done', progress: 'in progress', attn: 'needs attention', todo: 'not started', locked: 'locked', notbuilt: 'not built yet'};
const STORAGE = {local: {word: 'Local', icon: 'disk', tone: 'neutral'}, drive: {word: 'On Drive only', icon: 'cloud', tone: 'info'}, restoring: {word: 'Restoring…', icon: 'sync', tone: 'warn'}};   // only 'local' is live (Storage session 19 wires the rest)
const CONN = {connected: ['ok', 'Server running'], reconnecting: ['warn', 'Reconnecting'], stopped: ['warn', 'Server stopped'], offline: ['warn', 'No internet']};
let H = null, V = null, vSig = '', vFor = null, voices = null, loadFail = false, filter = '', flt = 'all', sel = 0, animate = false, lastHtml = '', menuTrigger = null, lastKind = '';
let sort = store.get('vs-home-sort'); if (!SORTS[sort]) sort = 'recent';
if (['all', 'active', 'done'].includes(store.get('vs-home-flt'))) flt = store.get('vs-home-flt');
let hSig = '';
const icons = () => {
  const I = U().ICON;
  if (!I.disk) Object.assign(I, {
    disk: '<rect x="4" y="6.5" width="16" height="11" rx="2.5"/><circle cx="16.5" cy="12" r=".9" fill="currentColor"/><path d="M7.5 12h5"/>', sync: '<path d="M5 12a7 7 0 0 1 12-4.9L19 9M19 4.5V9h-4.5M19 12a7 7 0 0 1-12 4.9L5 15M5 19.5V15h4.5"/>',
    more: '<circle cx="6" cy="12" r="1.3" fill="currentColor"/><circle cx="12" cy="12" r="1.3" fill="currentColor"/><circle cx="18" cy="12" r="1.3" fill="currentColor"/>', eye: '<path d="M3.5 12S7 6 12 6s8.5 6 8.5 6-3.5 6-8.5 6-8.5-6-8.5-6z"/><circle cx="12" cy="12" r="2.4"/>'});
};
// R11: while the server is unreachable the frame disables every button in the page layer that talks to it. These controls work locally (navigation, search, filter, sort, docs, inspector), so they stay enabled.
const okOffline = r => r && r.querySelectorAll('[data-vs-info], .vs-seg__opt, .vs-select__btn, [data-go], [data-prev], [data-insp], [data-page]').forEach(b => { if (!b.hasAttribute('data-vs-offline-ok')) b.setAttribute('data-vs-offline-ok', ''); });
const kind = v => v.page === 'home' ? 'home' : v.preview ? 'preview' : 'videohome';
const P = () => (Studio.state && Studio.state()) || null;
const cur = () => Studio.view ? Studio.view() : {page: 'home', step: null};
const active = () => { const l = layerEl(), v = cur(); return !!(l && !l.hidden && l.querySelector('#hp-root') && (v.page === 'home' || (v.page === 'video' && (v.step === 'home' || v.preview)))); };
// ------------------------------------------------------------------ pieces
const chipHtml = (st, word, tone, icon) => `<span class="vs-chip" data-tone="${tone}">${icon || U().sg(st)}<span>${esc(word)}</span></span>`;
const storageChip = p => Studio.storage && Studio.storage.chip ? Studio.storage.chip(p) : (() => { const s = STORAGE[p.storage] || STORAGE.local; return chipHtml('', s.word, s.tone, U().xi(s.icon, 12)); })();
const segTip = s => `${s.label}: ${WORD[s.state]}${s.count ? ' ' + s.count : ''}${s.state === 'locked' ? '. ' + s.reason : s.state === 'notbuilt' ? '' : s.state === 'done' ? '' : '. ' + s.line}`;
const frac = s => { const m = /^(\d+)\/(\d+)$/.exec(s.count || ''); return s.state === 'done' ? 1 : m && +m[2] ? +m[1] / +m[2] : .5; };
const stripLabel = p => 'Steps: ' + p.steps.map(s => `${s.label} ${WORD[s.state]}${s.count ? ' ' + s.count : ''}`).join(', ');
const strip = (p, big) => `<span class="hp-strip${big ? ' big' : ''}" role="img" aria-label="${esc(stripLabel(p))}">${p.steps.map(s => `<i class="hp-seg" aria-hidden="true" data-state="${s.state}" data-step="${s.key}" data-vs-tip="${esc(segTip(s))}" style="--f:${frac(s).toFixed(3)}"></i>`).join('')}</span>`;
const progChip = p => p.missing ? chipHtml('attn', 'No project file', 'bad') : p.broken ? chipHtml('attn', 'Unreadable', 'bad') : p.finished ? chipHtml('done', 'Done', 'ok') : p.attn ? chipHtml('attn', 'Needs attention', 'warn') : p.done_n || p.steps.some(s => s.state === 'progress') ? chipHtml('progress', 'In progress', 'warn') : chipHtml('todo', 'Not started', 'neutral');
const info = (t, d) => VS.infoBtn(t, d);
const showArch = () => !(Studio.prefs && Studio.prefs.show_archived === false);
let selMode = false; const picked = new Set(); let showDel = store.get('vs-home-showdel') === '1';
function visible() {
  const q = filter.trim().toLowerCase();
  let l = (H ? H.projects : []).filter(p => (showArch() || (p.storage !== 'drive' && p.storage !== 'restoring')) && (flt === 'all' || (flt === 'done') === p.finished) && (!q || (p.title + ' ' + p.channel + ' ' + p.status).toLowerCase().includes(q)));
  if (sort === 'name') l = l.slice().sort((a, b) => a.title.localeCompare(b.title));
  else if (sort === 'status') l = l.slice().sort((a, b) => (b.attn - a.attn) || (a.done_n - b.done_n) || (b.mtime - a.mtime));
  else l = l.slice().sort((a, b) => b.mtime - a.mtime);
  return l;
}
const counts = () => { const l = H ? H.projects : []; return {all: l.length, active: l.filter(p => !p.finished).length, done: l.filter(p => p.finished).length}; };
// ------------------------------------------------------------------ Home
function rowHtml(p, i, tab) {
  const t = `${esc(p.channel)} · ${p.paras} paragraph${p.paras === 1 ? '' : 's'}`;
  const arch = p.storage === 'drive' || p.storage === 'restoring';
  return `<li class="hp-row${selMode ? ' sm' : ''}${arch ? ' arch' : ''}" style="--i:${Math.min(i, 12)}"${p.current ? ' data-cur' : ''} data-id="${esc(p.id)}" data-title="${esc(p.title)}">${selMode ? `<label class="vs-check hp-ck"><input type="checkbox" data-pick="${esc(p.id)}" ${picked.has(p.id) ? 'checked' : ''} aria-label="Select ${esc(p.title)}"${p.current ? ' disabled aria-disabled="true" data-vs-tip="This video is open. Open another one first."' : ''}><span class="vs-check__box"></span></label>` : ''}<div class="t"><button class="hp-open" type="button" data-open="${esc(p.id)}" tabindex="${tab}" aria-label="Open ${esc(p.title)} at ${esc(p.step_label)}. ${esc(p.status)}"><b>${esc(p.title)}</b></button><small>${t}<span class="edm"> · ${esc(p.edited)}</span>. ${esc(p.status)}${p.approx ? ' (estimated from files: open it for exact numbers)' : ''}</small></div>
    ${p.broken ? '<span></span>' : strip(p)}<span class="stc">${progChip(p)}</span><span class="sto">${storageChip(p)}</span><span class="ed">${esc(p.edited)}</span>
    <button class="vs-ibtn vs-ibtn--sm mn" type="button" data-menu="${esc(p.id)}" data-vs-popover="hp-menu" tabindex="${tab}" aria-haspopup="menu" aria-expanded="false" aria-label="Actions for ${esc(p.title)}" data-vs-tip="Open at a step, archive, duplicate, delete">${U().xi('more', 16)}</button></li>`;
}
function bulkHtml() {
  if (!selMode) return '';
  const n = picked.size, off = n ? '' : ' aria-disabled="true" data-vs-tip="Tick one or more videos first"';
  return `<div class="hp-bulk" role="toolbar" aria-label="Selected videos"><b>${n} selected</b><button class="vs-btn vs-btn--secondary vs-btn--sm" type="button" data-bulk="archive"${off}>Archive</button><button class="vs-btn vs-btn--secondary vs-btn--sm" type="button" data-bulk="delete"${off}>Delete</button><button class="vs-btn vs-btn--ghost vs-btn--sm" type="button" data-bulk="clear">Cancel</button></div>`;
}
function listHtml() {
  if (loadFail && !H) return `<div class="empty-s" role="status"><p>The video list could not be loaded.</p><button class="vs-btn vs-btn--secondary" type="button" data-retry>Try again</button></div>`;
  if (!H) return `<div class="skel-rows" aria-hidden="true">${Array.from({length: 5}, (_, i) => `<div class="vs-skel" style="height:58px;margin-bottom:8px;width:${100 - i * 3}%"></div>`).join('')}</div>`;
  const l = visible();
  if (!l.length) return `<div class="empty-s" role="status"><p>${H.projects.length ? 'No video matches. Clear the search or the filter.' : 'No videos yet. Start one with New video.'}</p></div>`;
  sel = Math.max(0, Math.min(sel, l.length - 1));
  return `<ul class="hp-rows" aria-label="All videos">${l.map((p, i) => rowHtml(p, i, i === sel ? 0 : -1)).join('')}</ul>` + delHtml();
}
function delHtml() {
  const d = (H && H.deleted) || []; if (!showDel) return '';
  return `<div class="vs-cap sec" style="margin-top:18px">Deleted ${info('Deleted videos wait here for 30 days and can only be restored. Nothing on Drive is deleted by the app.', 'recently-deleted')}</div>` + (d.length ? `<ul class="hp-rows del" aria-label="Deleted videos">${d.map(x => `<li class="hp-row del" data-id="${esc(x.id)}"><div class="t"><b class="dt">${esc(x.title)}</b><small>${esc(x.channel)} · deleted ${esc(x.edited)}${x.purged ? '. Local copy removed, the files are still on Drive' : ''}</small></div>${chipHtml('', 'Deleted', 'neutral', U().xi('trash', 12))}<button class="vs-btn vs-btn--secondary vs-btn--sm" type="button" data-undel="${esc(x.id)}" aria-label="Restore ${esc(x.title)}">Restore</button></li>`).join('')}</ul>` : '<div class="empty-s" role="status"><p>Nothing deleted.</p></div>');
}
function contHtml() {
  if (!H || !H.projects.length) return '';
  const byTime = H.projects.slice().sort((a, b) => b.mtime - a.mtime), lo = H.last_opened && H.projects.find(x => x.id === H.last_opened);
  const bad = x => x.broken || x.missing || x.storage === 'damaged' || x.storage === 'restoring';
  const p = (lo && !bad(lo) ? lo : null) || byTime.find(x => !bad(x) && x.storage !== 'drive' && x.storage !== 'restoring') || byTime.find(x => !bad(x)) || lo || byTime[0];       // what you worked on last; a Drive-only stub only when it IS the last one you opened
  return `<section class="cont" aria-label="Continue where you left off"><div class="cmain"><div class="vs-cap sec" id="hp-lasthint">${(!H.open && lo && p.id === lo.id && !p.broken) ? `Last time you worked on <b style="text-transform:none;letter-spacing:0">${esc(p.title)}</b> (${esc(p.step_label)} step).` : 'Continue where you left off'} ${info('Opens your most recent video at the step you left. The line under the title is the exact next thing to do. Nothing opens by itself after a restart.', 'home-continue')}</div>
    <h2>${esc(p.title)}</h2><p>${esc(p.status)}</p>${p.broken ? '' : strip(p, true) + `<ol class="hp-lab" aria-hidden="true">${p.steps.map(s => `<li${s.key === p.step ? ' data-cur' : ''}>${esc(s.label)}</li>`).join('')}</ol>`}</div>
    <div class="cact">${bad(p) ? `<button class="vs-btn vs-btn--primary" type="button" disabled aria-disabled="true" data-vs-tip="${esc(p.status)}" aria-describedby="cont-why">Continue</button><small class="why" id="cont-why">${esc(p.status)}</small>` : `<button class="vs-btn vs-btn--primary" type="button" data-cont="${esc(p.id)}" data-step="${p.step}">Continue: ${esc(p.step_label)} ${U().xi('next', 14)}</button>`}<button class="vs-btn vs-btn--ghost" type="button" data-cont-home="${esc(p.id)}">Open video overview</button></div></section>`;
}
function connHtml() { const [tone, w] = CONN[(Studio.conn && Studio.conn.state) || 'connected'] || CONN.connected; return `<div class="cn" data-tone="${tone}">${U().xi(tone === 'ok' ? 'done' : 'warn', 16)}<span><b>${w}</b></span></div>`; }
const nVoices = () => voices == null ? 'Voices' : `${voices} voice${voices === 1 ? '' : 's'} saved`;
document.addEventListener('studio:voicecount', e => { voices = e.detail.n; const v = document.querySelector('#hp-voices'); if (v) v.textContent = nVoices(); });          // Voices page changed the count
function homeHtml() {
  const c = counts(), segs = [['all', 'All'], ['active', 'Active'], ['done', 'Done']];
  return `<div class="hp${animate ? ' hp-enter' : ''}"><main class="hpm" aria-label="Your videos"><div class="hphead"><div><div class="vs-cap sec">Welcome back ${info('Every video is listed here with its eight steps. Click a row to open it where you stopped.', 'home-list')}</div><h1>Your videos</h1></div>
    <div class="tools"><label class="srch vs-search" data-vs="search">${U().xi('search', 14)}<input id="hp-q" type="search" placeholder="Search videos" aria-label="Search videos" autocomplete="off" value="${esc(filter)}"><kbd aria-hidden="true">/</kbd></label>
    <div class="vs-seg" data-vs="seg" role="radiogroup" aria-label="Filter videos" id="hp-flt" style="--vs-seg-min:72px"><i class="vs-seg__thumb"></i>${segs.map(([k, l]) => `<button class="vs-seg__opt" type="button" role="radio" data-value="${k}" aria-checked="${k === flt}">${l}<em id="hp-n-${k}">${c[k]}</em></button>`).join('')}</div>
    <div class="vs-select" data-vs="select" id="hp-sort" data-placeholder="Sort"><span class="vs-select__label">Sort</span><button class="vs-select__btn" type="button" aria-label="Sort videos"><span class="vs-select__val"></span><span class="vs-select__chev" data-vs-icon="chevron"></span></button><div class="vs-list">${Object.entries(SORTS).map(([k, l]) => `<div role="option" data-value="${k}" data-label="${l}"${k === sort ? ' data-selected' : ''}>${l}</div>`).join('')}</div></div>
    ${info('Search filters by title, channel and status text. Sort is remembered. Done means every step that is built is done. Select lets you archive or delete several videos at once. Deleted videos are kept 30 days.', 'home-search')}</div></div><div id="hp-bulk">${bulkHtml()}</div>
    <div id="hp-cont">${contHtml()}</div>
    <div class="hp-lh"><div class="vs-cap sec">All videos ${info('Each strip shows the 8 steps: filled = done, partly filled clay = in progress, hatched = needs attention, outline = not started or locked, dotted = not built yet. Hover a segment for its name and what is missing. Click it to open that step.', 'home-strip')}</div><div class="hp-lt">    <label class="hp-sa" data-vs-tip="List deleted videos (they offer Restore only)"><span>Show deleted</span><span class="vs-switch"><input type="checkbox" role="switch" id="hp-sd" ${showDel ? 'checked' : ''} aria-label="Show deleted videos"><span class="vs-switch__track"><i></i></span></span></label><label class="hp-sa" data-vs-tip="List videos that are on Drive only"><span>Show archived</span><span class="vs-switch"><input type="checkbox" role="switch" id="hp-sa" ${showArch() ? 'checked' : ''} aria-label="Show archived videos"><span class="vs-switch__track"><i></i></span></span></label>    <button class="vs-btn vs-btn--ghost vs-btn--sm" type="button" id="hp-selmode" aria-pressed="${selMode}" aria-label="${selMode ? 'Done selecting' : 'Select videos'}" data-vs-tip="Select several videos to archive or delete">${U().xi('check', 14)}<span>${selMode ? 'Done selecting' : 'Select'}</span></button>    <button class="vs-btn vs-btn--ghost vs-btn--sm" type="button" id="hp-trash" aria-label="Recently deleted" data-vs-tip="Recently deleted: kept 30 days">${U().xi('trash', 14)}<span>Recently deleted</span></button></div></div>
    <div id="hp-l">${listHtml()}</div>
    <p class="hp-key"><span><kbd>/</kbd> search</span><span><kbd>N</kbd> new video</span><span><kbd>Up</kbd><kbd>Down</kbd> select</span><span><kbd>Enter</kbd> open</span></p></main>
    <aside class="hps" aria-label="Start and studio"><div class="grp"><div class="vs-cap sec">Start something ${info('A new video or short always starts empty on the Script step. Nothing of another video is kept.', 'home-new')}</div>
      <button class="vs-btn vs-btn--secondary" type="button" data-new>${U().xi('video', 16)}<span>New video</span></button><button class="vs-btn vs-btn--secondary" type="button" data-new-short>${U().xi('phone', 16)}<span>New short (9:16)</span></button></div>
    <div class="grp"><div class="vs-cap sec">Studio ${info('Voices, Styles and Library are shared by all videos.', 'home-studio')}</div>
      <button class="slink" type="button" data-page="voices">${U().xi('mic', 18)}<span><b>Voices</b><small id="hp-voices">${nVoices()}</small></span></button><button class="slink" type="button" data-page="styles">${U().xi('palette', 18)}<span><b>Styles</b><small>Caption, card and look styles</small></span></button><button class="slink" type="button" data-page="library">${U().xi('grid', 18)}<span><b>Library</b><small>Reusable media</small></span></button></div>
    <div class="grp"><div class="vs-cap sec">Connection</div><div id="hp-conn">${connHtml()}</div></div>
    <div class="grp"><div class="vs-cap sec">About hints</div><p class="note">Hints and next steps appear only inside the video you have open, never for another video.</p></div></aside></div>`;
}
function paintHome() {                                                  // live update: only the regions that change, so the search box, the filter and the sort never lose focus
  const l = layerEl(); if (!l || !l.querySelector('#hp-l')) return;
  const html = listHtml(), c = contHtml(), n = counts(); const sig = html + c + bulkHtml(); const bk = l.querySelector('#hp-bulk'); if (bk && bk.innerHTML !== bulkHtml()) { bk.innerHTML = bulkHtml(); VS.init(bk); okOffline(bk); }
  if (sig !== hSig) { hSig = sig; const hadFocus = l.contains(document.activeElement) && document.activeElement.closest('.hp-rows'); const k = hadFocus && document.activeElement.dataset.open;
    l.querySelector('#hp-l').innerHTML = html; l.querySelector('#hp-cont').innerHTML = c; VS.init(l); okOffline(l); if (k) { const b = [...l.querySelectorAll('.hp-open')].find(x => x.dataset.open === k); b && b.focus(); } }
  Object.keys(n).forEach(k => { const e = l.querySelector('#hp-n-' + k); if (e && e.textContent !== String(n[k])) e.textContent = n[k]; });
  const v = l.querySelector('#hp-voices'); if (v) v.textContent = nVoices();
  const cn = l.querySelector('#hp-conn'); if (cn) cn.innerHTML = connHtml();
}
async function load() {
  try { const r = await server.state(null); if (r && r.projects) { H = r; loadFail = false; Studio.ok && Studio.ok(); } }
  catch (e) { Studio.fail && Studio.fail(); if (!H) loadFail = true; }
  if (active() && kind(cur()) === 'home') paintHome();
}
// ------------------------------------------------------------------ Video home (the open video; derived state comes from the frame)
const stepsOf = () => { const p = P(); return p && p.steps ? p.steps : null; };
const blocker = d => d.steps.find(s => s.unlocked && !s.done && s.state !== 'notbuilt' && !s.optional) || null;
function hintsOf(d) {
  const out = [];
  d.steps.forEach(s => { if (s.state === 'locked' || s.state === 'notbuilt') return; s.footer.missing.forEach(m => out.push({tone: 'warn', t: m.text.charAt(0).toUpperCase() + m.text.slice(1), step: s.key, label: s.label})); });
  if (V && V.open && V.paras && V.heard < V.audio_ok) out.push({tone: 'info', t: `${V.audio_ok - V.heard} clip${V.audio_ok - V.heard === 1 ? '' : 's'} not heard back`, sub: 'Optional. Listening is your check.', step: 'voice', label: 'Voice'});
  return out;
}
function videoHtml() {
  const p = P(), d = stepsOf(); if (!p || !d || !p.open) return `<div class="hp one${animate ? ' hp-enter' : ''}"><main class="hpm"><div class="empty-s"><p>No video is open.</p></div></main></div>`;
  const U_ = U(), cs = d.steps.find(s => s.key === d.current), lab = d.steps.map(s => s.label);
  const fin = d.steps.every(s => s.done || s.state === 'notbuilt' || s.key === 'package' || s.optional) && cs.key === 'package';
  const head = fin ? 'All built steps are done' : cs.footer.missing.length ? cs.footer.missing[0].text.charAt(0).toUpperCase() + cs.footer.missing[0].text.slice(1) : cs.footer.text;
  const sub = cs.footer.text + (cs.footer.missing.length > 1 ? `. ${cs.footer.missing.length - 1} more thing${cs.footer.missing.length > 2 ? 's' : ''} to do in ${cs.label}` : '') + '.';
  const aspect = V && V.open ? V.aspect : '';
  const hints = hintsOf(d), vv = V && V.open ? V : null;
  const kv = (k, inner) => `<dt>${k}</dt><dd>${inner}</dd>`;
  const link = (id, txt, sec, off, why) => off ? `<span class="vlink" id="${id}" aria-disabled="true" data-vs-tip="${esc(why)}" tabindex="0">${esc(txt)}</span>` : `<button class="vlink" type="button" data-insp="${sec}" id="${id}">${esc(txt)}${U_.xi('chev', 12)}</button>`;
  return `<div class="hp${animate ? ' hp-enter' : ''}"><main class="hpm" aria-label="Video overview"><div class="vs-cap sec">Video overview ${info('The overview of this video: the next best action, every step with its real numbers, and what needs attention. It reads the same state as the step row and the footer.', 'video-home')}</div>
    <h1>${esc(p.title)}</h1><div class="vh-meta">${aspect ? chipHtml('', aspect, 'neutral', U_.xi('video', 12)) : ''}${progChip({finished: fin, attn: d.steps.some(s => s.state === 'attn'), done_n: d.done_n, steps: d.steps})}${vv && vv.voice ? chipHtml('', vv.voice, 'neutral', U_.xi('mic', 12)) : ''}${storageChip({storage: 'local', pending: Studio.storage && Studio.storage.drive ? Studio.storage.drive.open_pending : null})}${info('Where this video lives. Local: the files are on this runtime (the tick means Drive has them too). On Drive only: archived, the local copy was removed. Restoring: copying back from Drive.', 'storage-state')}</div>
    <section class="nba" aria-label="Next best action"><div><div class="vs-cap sec">Next best action ${info('The single most useful thing to do now, taken from the step you are on. Continue opens that step.', 'video-next')}</div><h2>${esc(head)}</h2><p>${esc(sub)}</p></div>
      <div class="cact" style="display:flex;flex-direction:column;gap:8px"><button class="vs-btn vs-btn--primary" type="button" data-go="${cs.key}" data-fk="nba">Continue: ${esc(cs.label)} ${U_.xi('next', 14)}</button>${cs.key === 'scenes' ? `<button class="vs-btn vs-btn--secondary" type="button" disabled aria-disabled="true" aria-describedby="sam-why" data-vs-tip="Archive search is coming later">Search all missing</button><small class="why" id="sam-why">Archive search is coming later.</small>` : ''}</div>
      <div class="vs-progress" role="progressbar" aria-valuemin="0" aria-valuemax="${d.total}" aria-valuenow="${d.done_n}" aria-label="Steps done"><div class="vs-progress__fill" style="--p:${(d.done_n / d.total).toFixed(3)}"></div></div><div class="num"${d.steps.some(x => x.state === 'notbuilt') ? ' data-vs-tip="Review and Package are not built yet, so this counter tops out at 6 for now." tabindex="0"' : ''}>${d.done_n} of ${d.total} steps done</div></section>
    <div class="vs-cap sec">The 8 steps ${info('Strict forward order: a step opens when the one before it is done. Finished steps stay open. A locked step shows a read-only preview of what it needs.', 'steps')}</div>
    <ol class="hp-steps">${d.steps.map((s, i) => `<li class="hp-st" style="--i:${i}"${s.key === d.current ? ' data-cur' : ''}><span class="n">${i + 1}</span>${U_.sg(s.state)}<div class="tt"><b>${esc(s.label)}${s.count ? ` <span class="num" style="font:12px var(--vs-mono);color:var(--vs-faint)">${esc(s.count)}</span>` : ''}</b><small>${esc(s.footer.text)}${s.state === 'locked' ? `</small><small class="why">${esc(s.reason)}.` : ''}</small>${s.footer.missing.length && s.state !== 'locked' && s.state !== 'notbuilt' ? `<div class="cs">${s.footer.missing.map(m => `<button type="button" data-go="${m.step}">${esc(m.text)}</button>`).join('')}</div>` : ''}</div>
      <span class="act">${s.state === 'locked' ? `<button class="vs-btn vs-btn--ghost vs-btn--sm" type="button" data-prev="${s.key}" data-fk="p-${s.key}" aria-label="Preview ${esc(s.label)}">Preview</button>` : s.key === d.current ? `<button class="vs-btn vs-btn--secondary vs-btn--sm" type="button" data-go="${s.key}" data-fk="c-${s.key}">Continue ${U_.xi('next', 12)}</button>` : `<button class="vs-btn vs-btn--ghost vs-btn--sm" type="button" data-go="${s.key}" data-fk="o-${s.key}" aria-label="Open ${esc(s.label)}">Open</button>`}</span></li>`).join('')}</ol></main>
    <aside class="hps" aria-label="This video"><div class="grp"><div class="vs-cap sec">This video ${info('Click a value to change it in the Section Inspector. Changing the voice marks existing clips stale.', 'video-panel')}</div><dl class="kv">
      ${kv('Narrator', vv ? link('vp-voice', vv.voice || 'Not set', 'voice') : '<span class="vs-skel" style="display:block;height:18px;width:90px"></span>')}
      ${kv('Look', vv ? (vv.look ? link('vp-look', vv.look, 'look') : `<button class="vlink" type="button" data-go-step="look" id="vp-look">Not chosen${U_.xi('chev', 12)}</button>`) : '<span class="vs-skel" style="display:block;height:18px;width:90px"></span>')}
      ${kv('Subtitles', vv ? link('vp-sub', vv.subtitles ? 'Style applied' : 'Not chosen', 'subtitle_style') : '<span class="vs-skel" style="display:block;height:18px;width:90px"></span>')}
      ${kv('Output', vv ? link('vp-out', `${vv.aspect} · ${vv.resolution}${vv.rendered.length ? ' · rendered' : ''}`, 'render') : '<span class="vs-skel" style="display:block;height:18px;width:110px"></span>')}</dl></div>
    ${Studio.storage ? Studio.storage.filesHtml() : ''}
    <div class="grp"><div class="vs-cap sec">Hints for this video ${info('Warnings and notes about this video only, each with a link to where it is fixed.', 'video-hints')}</div>
      ${hints.length ? `<ul class="hints">${hints.map(h => `<li data-tone="${h.tone}">${U_.xi(h.tone === 'warn' ? 'warn' : 'info', 16)}<span><b>${esc(h.t)}</b>${h.sub ? esc(h.sub) + ' ' : ''}<button type="button" data-go="${h.step}">Fix in ${esc(h.label)}</button></span></li>`).join('')}</ul>` : '<p class="note">Nothing needs attention.</p>'}</div></aside></div>`;
}
// ------------------------------------------------------------------ Preview of a locked step: read only, no inputs, no server calls
function previewHtml(v) {
  const d = stepsOf(), U_ = U(); if (!d) return `<div class="hp one"><main class="hpm"><div class="empty-s"><p>No video is open.</p></div></main></div>`;
  const s = d.steps.find(x => x.key === v.step), i = d.steps.indexOf(s), b = blocker(d), bi = b ? d.steps.indexOf(b) : -1;
  const miss = b ? b.footer.missing : [];
  return `<div class="hp one${animate ? ' hp-enter' : ''}"><main class="hpm"><div class="pv"><div class="vs-cap sec">Preview · step ${i + 1} of ${d.total} ${info('A read-only look at a locked step: what it is for and what opens it. Nothing here changes your video.', 'locked-preview')}</div>
    <h1>${esc(s.label)}</h1><div class="vh-meta">${chipHtml('locked', 'Locked', 'warn')}${chipHtml('', 'Read only', 'neutral', U_.xi('eye', 12))}</div>
    <p class="note" style="font-size:15px;margin-top:14px">${esc(U_.STEP_INFO[s.key] || '')}</p>
    <section class="why" aria-label="Why this step is locked"><div class="vs-cap">Why it is locked</div><p><b>${esc(s.reason || 'An earlier step is not done yet.')}.</b></p>
      ${b ? `<p>${esc(b.label)} still needs:</p>${miss.length ? `<ul>${miss.map(m => `<li>${esc(m.text)}</li>`).join('')}</ul>` : `<ul><li>${esc(b.footer.text)}</li></ul>`}<button class="vs-btn vs-btn--primary" type="button" data-go="${b.key}" data-fk="pv-go">${U_.xi('next', 14)}<span>Go to ${esc(b.label)}</span></button>` : ''}</section>
    <div class="ro">${U_.xi('lock', 16)}<span>This is a preview. There is nothing to edit here yet, and nothing you do on this page changes the video.</span></div></div></main></div>`;
}
// ------------------------------------------------------------------ frame hooks
Studio.pageHtml = (v) => {
  icons(); const k = kind(v); animate = true; lastKind = k;
  let h = k === 'home' ? homeHtml() : k === 'videohome' ? videoHtml() : previewHtml(v);
  lastHtml = h; hSig = k === 'home' ? listHtml() + contHtml() : '';
  queueMicrotask(() => { const l = layerEl(); if (l) l.scrollTop = 0; });                       // a page opened from a scrolled page starts at its top (the frame resets only the Gradio container)
  return `<div id="hp-root" data-kind="${k}">${h}</div>`;
};
function ensureData() {
  const k = kind(cur());
  if (k === 'home') { if (!H) load(); else load(); if (voices == null && Studio.ui) Studio.ui.act({op: 'voices'}).then(r => { voices = r.n; paintHome(); }).catch(() => { }); }
  if (k === 'videohome') { loadV(true); if (Studio.storage) Studio.storage.filesMount(layerEl()); }
}
async function loadV(force) {
  const p = P(); if (!p || !p.open) return; if (!force && vSig === p.sig && vFor === p.current) return;
  vSig = p.sig; vFor = p.current;
  try { const r = await server.video(null); if (r && r.open) { V = r; Studio.ok && Studio.ok(); if (active() && kind(cur()) === 'videohome') repaint(); } } catch (e) { Studio.fail && Studio.fail(); }
}
function repaint() {
  const l = layerEl(); if (!l || !active()) return; const v = cur(), k = kind(v); if (k === 'home') return;
  animate = false; const html = k === 'videohome' ? videoHtml() : previewHtml(v); if (html === lastHtml) return; lastHtml = html;
  const fk = document.activeElement && l.contains(document.activeElement) ? document.activeElement.dataset.fk : null, top = l.scrollTop;
  l.querySelector('#hp-root').innerHTML = html; VS.init(l); okOffline(l); if (k === 'videohome' && Studio.storage) Studio.storage.filesMount(l); l.scrollTop = top; if (fk) { const b = l.querySelector(`[data-fk="${fk}"]`); b && b.focus(); }
}
Studio.pageDraw = () => {                                                                   // called by the frame whenever its state may have changed
  if (!active()) return; const k = kind(cur()); const p = P();
  if (k === 'home') { if (p && p.sig !== hSig2) { hSig2 = p.sig; load(); } paintHome(); } else if (k === 'videohome') { loadV(false); repaint(); } else repaint();
};
let hSig2 = '';
Studio.homeTitle = id => ((H && H.projects.find(p => p.id === id)) || {}).title || null;
async function bulkArchive(ids) {
  let ok = 0, bad = [];
  for (const id of ids) { const r = await Studio.archiveJob([id]); if (r.ok) ok++; else bad.push((H.projects.find(x => x.id === id) || {}).title + ': ' + r.error); }
  Studio.toast({kind: bad.length ? 'warn' : 'ok', title: `Archived ${ok} of ${ids.length}`, text: bad.length ? bad.join(' ') : 'Drive holds an exact copy of each.', timeout: bad.length ? 0 : 5000}); picked.clear(); load();
}
document.addEventListener('studio:storage-changed', () => { if (active() && kind(cur()) === 'home') load(); }); __mine.push(() => { });
function openAt(id, step) { return Studio.openVideo(id, step); }
function menuFor(id) {
  const p = H && H.projects.find(x => x.id === id); if (!p) return '';
  const head = p.steps.length ? `<div class="vs-cap mh">Open at step ${info('Opens the video on that step. A locked step is listed but disabled and says why. Archive, Duplicate and Delete are below the steps.', 'home-menu')}</div>` : `<button type="button" role="menuitem" aria-disabled="true" data-vs-tip="This video is stored on Drive and has no step summary, so its steps are not known here. Open the video to restore it first.">${U().xi('lock', 16)}<span>Steps unknown until restored</span></button>`;
  return `${head}${p.steps.map(s => `<button type="button" role="menuitem" data-mstep="${s.key}"${s.unlocked ? '' : ` aria-disabled="true" data-vs-tip="${esc(s.reason)}"`}>${U().sg(s.state)}<span>${esc(s.label)}</span><small>${s.unlocked ? esc(s.count) : 'Locked'}</small></button>`).join('')}
    <hr><button type="button" role="menuitem" data-mhome>${U().xi('home', 16)}<span>Open video overview</span></button>${Studio.storage ? Studio.storage.menuHtml({...p, bytes: p.bytes}) : ''}`;
}
function menuEl() {
  let m = document.getElementById('hp-menu');
  if (!m) { m = document.createElement('div'); m.id = 'hp-menu'; m.className = 'vs-pop hp-menu'; m.setAttribute('role', 'menu'); m.setAttribute('aria-label', 'Video actions'); m.setAttribute('data-align', 'end'); m.setAttribute('data-max-h', '480'); m.hidden = true; document.body.appendChild(m);
    m.addEventListener('click', e => { const b = e.target.closest('button'); if (!b || b.getAttribute('aria-disabled') === 'true') return; const id = m.dataset.id, t = menuTrigger; if (t) t.click(); if (b.dataset.mstep) openAt(id, b.dataset.mstep); else if (b.dataset.mhome) openAt(id, 'home'); else if (b.dataset.sto) { const p = H && H.projects.find(x => x.id === id); if (p && Studio.storage) Studio.storage.menuAction(b.dataset.sto, {id: p.id, title: p.title, bytes: p.bytes || null}); } }); }
  return m;
}
const typing = t => t && t.matches && t.matches('input,textarea,select,[contenteditable],[role=combobox]');
function prepMenu(b) { const m = menuEl(); if (m.hasAttribute('data-open')) return; m.dataset.id = b.dataset.menu; m.innerHTML = menuFor(b.dataset.menu); menuTrigger = b; }
Studio.pageWire = (l) => {
  icons(); ensureData(); okOffline(l);
  if (Studio.conn) Studio.conn.every('home', () => { const k = kind(cur()); if (active() && k === 'home') return load(); }, 5000);
  if (l._hp) { const q = l.querySelector('#hp-q'); return; } l._hp = 1;
  l.addEventListener('click', e => {
    const t = e.target; let b; const cl = sel => { const x = t.closest(sel); return x && l.contains(x) ? x : null; };       // body itself carries data-page: never match above the layer
    if ((b = cl('[data-menu]'))) { prepMenu(b); return; }                                                         // the kit opens the popover in the capture phase, before this runs: it was prepared on pointerdown/focus
    if ((b = cl('.hp-seg[data-step]'))) { const row = b.closest('.hp-row, .cont'); const id = row && (row.dataset.id || (row.querySelector('[data-cont]') || {dataset: {}}).dataset.cont); const p = H && H.projects.find(x => x.id === id); const s = p && p.steps.find(x => x.key === b.dataset.step); if (p) openAt(id, s && s.unlocked ? s.key : 'home'); return; }
    if ((b = cl('[data-cont]'))) { openAt(b.dataset.cont, b.dataset.step); return; }
    if ((b = cl('[data-cont-home]'))) { openAt(b.dataset.contHome, 'home'); return; }
    if ((b = cl('[data-open]'))) { const p = H && H.projects.find(x => x.id === b.dataset.open); openAt(b.dataset.open, p ? p.step : null); return; }
    if ((b = cl('[data-bulk]'))) { if (b.getAttribute('aria-disabled') === 'true') return; const ids = [...picked], t = ids.map(i => (H.projects.find(x => x.id === i) || {}).title || i);
      if (b.dataset.bulk === 'clear') { selMode = false; picked.clear(); paintHome(); } else if (b.dataset.bulk === 'delete') { Studio.storage.remove(ids, t).then(() => { picked.clear(); load(); }); } else if (b.dataset.bulk === 'archive') { bulkArchive(ids); } return; }
    if ((b = cl('[data-undel]'))) { VS.busy(b, true); Studio.ui.act({op: 'sto_undo_delete', id: b.dataset.undel}).then(r => { VS.busy(b, false); if (r.ok) { Studio.toast({kind: 'ok', title: 'Restored', text: 'It is back in your list.'}); load(); } else Studio.toast({kind: 'error', title: 'Not restored', text: r.error}); }).catch(() => { VS.busy(b, false); Studio.toast({kind: 'error', title: 'Not restored', text: 'The app did not answer.'}); }); return; }
    if (cl('#hp-selmode')) { selMode = !selMode; if (!selMode) picked.clear(); hSig = ''; paintHome(); return; }
    if (cl('#hp-trash')) { Studio.storage && Studio.storage.trash(); return; }
    if (cl('[data-new-short]')) { Studio.newVideo('short'); return; }
    if (cl('[data-new]')) { Studio.newVideo(); return; }
    if ((b = cl('[data-page]'))) { Studio.go(b.dataset.page); return; }
    if (cl('[data-retry]')) { loadFail = false; load(); return; }
    if ((b = cl('[data-go]'))) { Studio.go('video', b.dataset.go); return; }
    if ((b = cl('[data-prev]'))) { Studio.go('video', b.dataset.prev, {preview: true}); return; }
    if ((b = cl('[data-insp]'))) { Studio.openInspector && Studio.openInspector(b.dataset.insp); return; }
  });
  ['pointerdown', 'focusin', 'mouseover'].forEach(ev => l.addEventListener(ev, e => { const b = e.target.closest && e.target.closest('[data-menu]'); if (b && l.contains(b)) prepMenu(b); }));
  l.addEventListener('input', e => { if (e.target.id === 'hp-q') { filter = e.target.value; sel = 0; paintHome(); } });
  l.addEventListener('change', e => { const t = e.target; if (t.id === 'hp-sa') { Studio.setPref('show_archived', t.checked); paintHome(); } else if (t.id === 'hp-sd') { showDel = t.checked; store.set('vs-home-showdel', showDel ? '1' : '0'); hSig = ''; paintHome(); } else if (t.dataset && t.dataset.pick) { t.checked ? picked.add(t.dataset.pick) : picked.delete(t.dataset.pick); paintHome(); } });
  l.addEventListener('vs:change', e => { const t = e.target; if (t.id === 'hp-flt') { flt = e.detail.value; store.set('vs-home-flt', flt); sel = 0; paintHome(); } else if (t.id === 'hp-sort') { sort = e.detail.value; store.set('vs-home-sort', sort); paintHome(); } });
  l.addEventListener('keydown', e => {
    const o = e.target.closest && e.target.closest('.hp-open'); if (!o || (e.key !== 'ArrowDown' && e.key !== 'ArrowUp')) return;
    const bs = [...l.querySelectorAll('.hp-open')], i = bs.indexOf(o), n = bs[i + (e.key === 'ArrowDown' ? 1 : -1)]; if (!n) return; e.preventDefault();
    bs.forEach(x => { x.tabIndex = -1; const m = x.closest('.hp-row').querySelector('.mn'); m && (m.tabIndex = -1); }); n.tabIndex = 0; const m = n.closest('.hp-row').querySelector('.mn'); m && (m.tabIndex = 0); sel = bs.indexOf(n); n.focus(); n.scrollIntoView({block: 'nearest'});
  });
};
const onKey = e => {
  if (!active() || kind(cur()) !== 'home' || typing(e.target) || e.ctrlKey || e.metaKey || e.altKey) return;
  if (e.key === '/' && !document.querySelector('.vs-modal[data-open], .vs-pop[data-open]')) { const q = layerEl().querySelector('#hp-q'); if (q) { e.preventDefault(); q.focus(); } }
};
document.addEventListener('keydown', onKey); __mine.push(() => document.removeEventListener('keydown', onKey));
const onConn = () => { if (active() && kind(cur()) === 'home') paintHome(); };
document.addEventListener('studio:conn', onConn); __mine.push(() => document.removeEventListener('studio:conn', onConn));
// the quick-actions palette gets the video home entry
if (Studio.addCommands) Studio.addCommands('home', () => { const p = P(), v = cur(); return [{g: 'Jump to', label: 'Go to video overview', hint: 'Overview', ok: !!(p && p.open) && !(v.page === 'video' && v.step === 'home'), why: !(p && p.open) ? 'Open or create a video first' : 'You are already here', run: () => Studio.go('video', 'home')}]; });
// the frame may have drawn before this script ran: ask it to draw the page layer again
if (Studio.view && Studio.go && Studio.ui) { const v = Studio.view(); if (v.page === 'home' || v.step === 'home' || v.preview) Studio.go(v.page, v.step, {noFocus: true, force: true, preview: v.preview}); }
