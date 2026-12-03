// App header (custom, VS kit): brand, project dropdown, Open, refresh, Saved, Paste JSON, Info popover, tab bar. The Gradio controls it replaces stay as hidden plumbing:
// tabs are switched by clicking Gradio's own (hidden) tab buttons, sections are reloaded through the hidden #btn-reload, Gradio's status textbox is shown as a toast.
// Gradio re-runs this script when it re-mounts the component (e.g. after a lost connection): undo the previous run's global listeners and timers first.
(window.__off = window.__off || {})['shell'] && window.__off['shell'].forEach(f => f());
const __mine = window.__off['shell'] = [];
const on = (t, ev, fn, o) => { t.addEventListener(ev, fn, o); __mine.push(() => t.removeEventListener(ev, fn, o)); };
const every = (fn, ms) => { const id = setInterval(fn, ms); __mine.push(() => clearInterval(id)); return id; };
let __alive = true; __mine.push(() => { __alive = false; });
const root = element.querySelector('#sh-root') || element;
const VS = window.VS;
const $ = (s, e = root) => e.querySelector(s), $d = id => document.getElementById(id);
const esc = s => String(s == null ? '' : s).replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
const TABS = ['Script', 'Voices', 'Subtitles', 'Visuals', 'Preview', 'Package'];
let S = null, pending = null, sig = '';
const Studio = window.Studio = window.Studio || {};
const toast = (tone, title, body) => Studio.toast({kind: tone === 'bad' ? 'error' : tone, title, text: body || ''});
const act = async a => { const r = await server.act(a); if (!r || typeof r !== 'object') throw new Error('no answer'); return r; };
root.innerHTML = `<div class="sh" id="topbar" role="banner">
  <button class="sh-brand brand" type="button" aria-label="Voice Studio: all videos">Voice Studio</button>
  <div class="sh-proj" id="sh-projw"></div>
  <button class="vs-btn vs-btn--secondary vs-btn--sm" id="sh-open" type="button">Open</button>
  <button class="vs-ibtn vs-ibtn--outline" id="btn-refresh" type="button" aria-label="Refresh the video list" data-vs-tip="Refresh the video list"><span data-vs-icon="retry" data-size="16"></span></button>
  <span class="sh-spacer"></span>
  <span class="sh-saved" id="sh-saved" aria-live="polite"></span>
  <button class="vs-ibtn vs-ibtn--outline st-bell" id="st-bell" type="button" data-vs-popover="st-hist" aria-expanded="false" aria-haspopup="dialog" aria-controls="st-hist" aria-label="Notifications" data-vs-tip="Notifications"><span data-vs-icon="bell" data-size="16"></span><i class="st-dot" id="st-dot" hidden></i></button>
  <button class="vs-ibtn vs-ibtn--outline" id="btn-settings" type="button" data-vs-popover="st-set" aria-expanded="false" aria-haspopup="dialog" aria-controls="st-set" aria-label="Settings" data-vs-tip="Settings"><span data-vs-icon="gear" data-size="16"></span></button>
  <button class="vs-btn vs-btn--secondary vs-btn--sm" id="btn-paste" type="button">{} Paste JSON</button>
  <button class="vs-ibtn vs-ibtn--outline" id="btn-info" type="button" data-vs-popover="info-pop" aria-expanded="false" aria-haspopup="dialog" aria-controls="info-pop" aria-label="Session info" data-vs-tip="Session info">i</button>
</div>
<nav class="sh-tabs" aria-label="Pages"><div class="vs-tabs__list" role="tablist" id="sh-tabs">${TABS.map((t, i) => `<button class="vs-tabs__tab" role="tab" id="sh-t${i}" data-tab="${t}" aria-selected="false" tabindex="-1" type="button">${t}</button>`).join('')}<i class="vs-tabs__ind" id="sh-ind"></i></div></nav>
<div class="vs-pop vs-pop--panel sh-info" id="info-pop" role="dialog" aria-label="Session info" data-align="end" data-max-h="640" hidden><div class="sh-info__h"><div class="sh-info__t">Session info</div><button class="vs-ibtn vs-ibtn--sm" type="button" id="sh-info-x" aria-label="Close">${VS.icon('close', 14)}</button></div>
  <p class="sh-info__n">Shown only when you ask. Nothing here is needed to make a video.</p><dl class="sh-rows" id="sh-rows"></dl><div class="sh-info__f"><button class="vs-btn vs-btn--secondary vs-btn--sm" id="sh-info-copy" type="button"><span data-vs-icon="copy" data-size="14"></span>Copy as JSON</button></div></div>
<div class="vs-pop vs-pop--panel st-hist" id="st-hist" role="dialog" aria-label="Notifications" data-align="end" data-max-h="560" hidden><div class="sh-info__h"><div class="sh-info__t">Notifications</div><button class="vs-btn vs-btn--ghost vs-btn--sm" id="st-hist-clear" type="button">Clear</button></div><ol class="st-list" id="st-list" aria-label="Last 30 notifications"></ol>
  <label class="vs-switch st-quietrow"><input type="checkbox" role="switch" id="st-quiet-h"><span class="vs-switch__track"><i></i></span>Quiet mode: only errors pop up</label></div>
<div class="vs-pop vs-pop--panel st-set" id="st-set" role="dialog" aria-label="Settings" data-align="end" data-max-h="620" hidden><div class="sh-info__h"><div class="sh-info__t">Settings</div></div>
  <div class="st-row"><span class="vs-cap">Motion</span><div class="vs-seg" data-vs="seg" role="radiogroup" aria-label="Motion" id="st-motion"><i class="vs-seg__thumb"></i><button class="vs-seg__opt" role="radio" data-value="system" aria-checked="true" type="button">System</button><button class="vs-seg__opt" role="radio" data-value="reduce" aria-checked="false" type="button">Reduce</button><button class="vs-seg__opt" role="radio" data-value="full" aria-checked="false" type="button">Full</button></div></div>
  <div class="st-row"><span class="vs-cap">Editor text size</span><div class="vs-seg" data-vs="seg" role="radiogroup" aria-label="Editor text size" id="st-size"><i class="vs-seg__thumb"></i><button class="vs-seg__opt" role="radio" data-value="S" aria-checked="false" type="button">S</button><button class="vs-seg__opt" role="radio" data-value="M" aria-checked="true" type="button">M</button><button class="vs-seg__opt" role="radio" data-value="L" aria-checked="false" type="button">L</button></div></div>
  <div class="st-row"><span class="vs-cap">Density</span><div class="vs-seg" data-vs="seg" role="radiogroup" aria-label="Density" id="st-density"><i class="vs-seg__thumb"></i><button class="vs-seg__opt" role="radio" data-value="comfortable" aria-checked="true" type="button">Comfortable</button><button class="vs-seg__opt" role="radio" data-value="compact" aria-checked="false" type="button">Compact</button></div></div>
  <div class="st-row"><span class="vs-cap">Listen-through speed</span><div class="vs-seg" data-vs="seg" role="radiogroup" aria-label="Listen-through speed" id="st-speed"><i class="vs-seg__thumb"></i>${[0.75, 1, 1.25, 1.5, 2].map(v => `<button class="vs-seg__opt" role="radio" data-value="${v}" aria-checked="${v === 1}" type="button">${v}×</button>`).join('')}</div></div>
  <label class="vs-switch st-quietrow"><input type="checkbox" role="switch" id="st-quiet"><span class="vs-switch__track"><i></i></span>Quiet mode: only errors pop up</label>
  <label class="vs-switch st-quietrow"><input type="checkbox" role="switch" id="st-chime"><span class="vs-switch__track"><i></i></span>Soft chime when audio finishes</label></div>
<div class="vs-modal" id="st-pal" hidden><div class="vs-scrim"></div><div class="vs-dialog st-pal" aria-label="Quick actions"><div class="vs-field"><input class="vs-field__ctl" id="st-pal-in" placeholder=" " autocomplete="off" data-autofocus role="combobox" aria-expanded="true" aria-controls="st-pal-list" aria-autocomplete="list"><label class="vs-field__label" for="st-pal-in">Type a command or a paragraph number</label><i class="vs-field__line"></i></div><ul class="st-pal__list" id="st-pal-list" role="listbox" aria-label="Quick actions"></ul><div class="st-pal__f">↑↓ choose · Enter run · Esc close</div></div></div>
<div class="st-recon" id="st-recon" role="status" hidden><span class="vs-working__eq" aria-hidden="true"><i></i><i></i><i></i></span><span id="st-recon-t">Reconnecting… your text is kept in the editor.</span></div>
<div class="vs-modal" id="sh-dlg" hidden><div class="vs-scrim"></div><div class="vs-dialog sh-dlg" aria-labelledby="sh-dlg-t" aria-describedby="sh-dlg-d"><h2 id="sh-dlg-t">Paste JSON</h2><p id="sh-dlg-d">One section <code>{"section":…,"name":…,"data":{…}}</code> or a list of them. Nothing is applied unless every part is valid.</p>
  <div class="vs-field" style="margin-top:14px"><textarea class="vs-field__ctl sh-json" id="sh-json" placeholder=" " data-autofocus spellcheck="false"></textarea><label class="vs-field__label" for="sh-json">JSON</label><i class="vs-field__line"></i></div><div class="vs-help" id="sh-json-h" hidden></div>
  <div class="vs-dialog__foot sh-dlg__foot"><div class="vs-select sh-ai" data-vs="select" id="sh-ai-sel" data-placeholder="AI instructions for…"><span class="vs-select__label">AI instructions for</span><button class="vs-select__btn" type="button"><span class="vs-select__val"></span><span class="vs-select__chev" data-vs-icon="chevron"></span></button><div class="vs-list" id="sh-ai-list"></div></div>
  <button class="vs-btn vs-btn--secondary" id="sh-ai-go" type="button"><span data-vs-icon="copy" data-size="14"></span>Copy AI instructions</button><span class="sh-spacer"></span><button class="vs-btn vs-btn--ghost" data-vs-close type="button">Cancel</button><button class="vs-btn vs-btn--primary" id="sh-json-go" type="button">Apply</button></div></div></div>`;
VS.init(root);
// ---------------------------------------------------------------- tabs: custom bar over Gradio's hidden tab buttons
const gradioTab = n => [...document.querySelectorAll('#main-tabs button[role=tab]')].find(b => b.textContent.trim() === n);
const tabBtns = () => [...root.querySelectorAll('#sh-tabs [role=tab]')];
function moveInd(instant) { const sel = tabBtns().find(b => b.getAttribute('aria-selected') === 'true'), ind = $('#sh-ind'); if (!sel) { ind.style.opacity = 0; return; } ind.style.opacity = 1; if (instant || VS.reduced()) ind.setAttribute('data-instant', ''); else ind.removeAttribute('data-instant'); ind.style.transform = `translateX(${sel.offsetLeft}px) scaleX(${sel.offsetWidth / 100})`; if (instant) requestAnimationFrame(() => ind.removeAttribute('data-instant')); }
let syncing = false;
function syncTabs() { if (syncing) return; syncing = true; try { const g = [...document.querySelectorAll('#main-tabs button[role=tab]')].find(b => b.getAttribute('aria-selected') === 'true'); const name = g ? g.textContent.trim() : null; tabBtns().forEach(b => { const on = b.dataset.tab === name; if (b.getAttribute('aria-selected') !== String(on)) b.setAttribute('aria-selected', on); b.tabIndex = on ? 0 : -1; }); moveInd(false); } finally { syncing = false; } }
function pickTab(n, focus) { const g = gradioTab(n); if (g) g.click(); tabBtns().forEach(b => { const on = b.dataset.tab === n; b.setAttribute('aria-selected', on); b.tabIndex = on ? 0 : -1; if (on && focus) b.focus(); }); moveInd(false); document.dispatchEvent(new CustomEvent('studio:tab', {detail: n})); }
$('#sh-tabs').addEventListener('click', e => { const b = e.target.closest('[role=tab]'); if (b) pickTab(b.dataset.tab, false); });
$('#sh-tabs').addEventListener('keydown', e => { const bs = tabBtns(), i = bs.indexOf(document.activeElement); if (i < 0) return; const k = {ArrowRight: i + 1, ArrowLeft: i - 1, Home: 0, End: bs.length - 1}[e.key]; if (k == null) return; e.preventDefault(); pickTab(bs[(k + bs.length) % bs.length].dataset.tab, true); });
on(document, 'studio:goto', e => pickTab(e.detail, false));
function watchTabs() { const t = document.getElementById('main-tabs'); if (!t) { setTimeout(watchTabs, 300); return; } new MutationObserver(syncTabs).observe(t, {attributes: true, attributeFilter: ['aria-selected'], subtree: true}); syncTabs(); }
watchTabs(); on(window, 'resize', () => moveInd(true));
// ---------------------------------------------------------------- projects: custom dropdown from the server list, Open applies it
function drawProjects() {
  const w = $('#sh-projw'); if (w.querySelector('[aria-expanded=true]')) return;
  const opts = S.projects.map(p => `<div role="option" data-value="${esc(p.id)}"${(pending || S.current) === p.id ? ' data-selected' : ''} data-label="${esc(p.title)}">${esc(p.title)}<small>${esc(p.channel)} · ${p.paras} paragraphs</small></div>`).join('') || '<div role="option" aria-disabled="true" data-value="">No videos yet</div>';
  const key = JSON.stringify([S.projects.map(p => p.id + p.title), S.current, pending]); if (w.dataset.k === key) return; w.dataset.k = key;
  w.innerHTML = `<div class="vs-select" data-vs="select" id="video-pick" data-placeholder="Open a video…"><span class="vs-select__label sr-only">Video</span><button class="vs-select__btn" type="button"><span class="vs-select__val"></span><span class="vs-select__chev" data-vs-icon="chevron"></span></button><div class="vs-list">${opts}</div></div>`;
  VS.init(w); $('#video-pick').addEventListener('vs:change', () => { const v = $('#video-pick').dataset.value; pending = v && v !== S.current ? v : null; });
}
async function openPending() {
  const id = pending || ($('#video-pick') && $('#video-pick').dataset.value); if (!id) { toast('info', 'Choose a video first.'); return; } if (id === S.current) { toast('info', 'That video is already open.'); document.dispatchEvent(new CustomEvent('studio:opened')); return; }
  VS.busy($('#sh-open'), true);
  try { const r = await act({op: 'open', id}); if (r.ok === false) { toast('bad', r.error || 'Could not open the video.'); return; } pending = null; if (r.state) { S = r.state; sig = ''; } const b = document.querySelector('#btn-reload'); if (b) b.click(); document.dispatchEvent(new CustomEvent('studio:opened')); toast('ok', 'Opened ' + (r.state ? r.state.title : 'video')); render(); }
  finally { VS.busy($('#sh-open'), false); }
}
$('#sh-open').onclick = openPending;
$('#btn-refresh').onclick = async () => { await refresh(); const b = $('#btn-refresh'); if (!VS.reduced() && b.animate) $('svg', b).animate([{transform: 'rotate(0)'}, {transform: 'rotate(360deg)'}], {duration: 500, easing: 'cubic-bezier(.2,.8,.2,1)'}); };
// ---------------------------------------------------------------- info popover
let infoRaw = null;
async function fillInfo() { const r = await act({op: 'info'}); const d = $d('sh-rows'); infoRaw = r.raw || null; d.innerHTML = r.rows && r.rows.length ? r.rows.map(([k, v]) => `<div><dt>${esc(k)}</dt><dd class="vs-num">${esc(v)}</dd></div>`).join('') : `<p class="sh-info__n">${esc(r.note || 'No information yet.')}</p>`; $d('sh-info-copy').disabled = !infoRaw; }
$('#btn-info').addEventListener('click', fillInfo); $d('sh-info-x').onclick = () => { $('#btn-info').click(); };
every(() => { const p = $d('info-pop'); if (p && !p.hidden && p.getBoundingClientRect().width > 0) fillInfo(); }, 3000);
$d('sh-info-copy').onclick = async () => { if (!infoRaw) return; await copyText(JSON.stringify(infoRaw, null, 2), 'session info as JSON'); };
// ---------------------------------------------------------------- copy helper, paste dialog
async function copyText(t, what) { try { await navigator.clipboard.writeText(t); toast('ok', `Copied ${what}.`); } catch (e) { const x = document.createElement('textarea'); x.value = t; x.style.cssText = 'position:fixed;left:0;top:0;opacity:.01'; document.body.appendChild(x); x.select(); let ok = false; try { ok = document.execCommand('copy'); } catch (e2) { } x.remove(); toast(ok ? 'ok' : 'bad', ok ? `Copied ${what}.` : 'Copy was blocked by the browser. Select the text and copy it by hand.'); } }
let aiSec = 'all';
function drawAi() { const old = $d('sh-ai-sel'); if (!old || old.dataset.built) return; const opts = ['all'].concat(S.sections).map(x => `<div role="option" data-value="${esc(x)}"${x === 'all' ? ' data-selected' : ''} data-label="${x === 'all' ? 'All sections' : esc(x)}">${x === 'all' ? 'All sections' : esc(x)}</div>`).join(''); const par = old.parentNode; const h = document.createElement('div'); h.innerHTML = `<div class="vs-select sh-ai" data-vs="select" id="sh-ai-sel" data-built="1"><span class="vs-select__label">AI instructions for</span><button class="vs-select__btn" type="button"><span class="vs-select__val"></span><span class="vs-select__chev" data-vs-icon="chevron"></span></button><div class="vs-list">${opts}</div></div>`; const n = h.firstChild; par.replaceChild(n, old); VS.init(par); n.addEventListener('vs:change', () => { aiSec = n.dataset.value || 'all'; }); }
window.studioPaste = () => { if (S) drawAi(); $d('sh-json-h').hidden = true; $d('sh-json').parentNode.removeAttribute('data-invalid'); VS.open('sh-dlg', $('#btn-paste')); };
$('#btn-paste').onclick = () => window.studioPaste();
$d('sh-json-go').onclick = async () => { const b = $d('sh-json-go'); VS.busy(b, true); const h = $d('sh-json-h'); try { const r = await act({op: 'paste', text: $d('sh-json').value}); if (r.ok) { VS.close($d('sh-dlg')); toast('ok', (r.lines || ['Applied.']).join(' · ').slice(0, 240)); const rb = document.querySelector('#btn-reload'); if (rb) rb.click(); document.dispatchEvent(new CustomEvent('studio:changed')); } else { h.textContent = r.error || 'Could not apply.'; h.hidden = false; $d('sh-json').parentNode.setAttribute('data-invalid', ''); } } finally { VS.busy(b, false); } };
$d('sh-ai-go').onclick = async () => { const r = await act({op: 'ai', section: aiSec}); if (r.ok) copyText(r.text, 'AI instructions'); else toast('bad', r.error); };
// ---------------------------------------------------------------- Gradio's status textbox (other tabs still write there): show each new message as a toast
let lastStatus = '';
every(() => { const i = document.querySelector('#status-strip input, #status-strip textarea'); if (!i) return; const v = (i.value || '').trim(); if (v && v !== lastStatus) { lastStatus = v; toast(/^error/i.test(v) ? 'bad' : 'info', v.replace(/^ERROR:\s*/, '').slice(0, 280)); } if (!v) lastStatus = ''; }, 500);
// ---------------------------------------------------------------- state
let saveSt = 'saved', saveRetry = null;
function render() { if (!S) return; drawProjects(); if (saveSt === 'saved') $('#sh-saved').textContent = S.saved || ''; document.body.classList.toggle('sh-ready', true); }
async function refresh() { try { const r = await act({op: 'state'}); if (r && r.state) { S = r.state; render(); const p = $d('info-pop'); if (p && p.hidden) fillInfo(); } } catch (e) { /* retry on the next tick */ } }       // the Info rows are filled while it is closed, so it opens at its full size
refresh(); setTimeout(syncTabs, 800); every(() => { if (!document.hidden) refresh(); }, 2500);
on(document, 'click', e => { if (e.target.closest('#topbar .brand')) refresh(); });

// ================================================================ Studio: shared notifications, prefs, commands, connection, title, save state (used by every page)
Studio.prefs = Object.assign(Studio.prefs || {}, {motion: 'system', text_size: 'M', density: 'comfortable', quiet: false, listen_speed: 1, chime: false}, Studio.prefs || {});
const hist = [], liveT = new Map(); let unread = 0;
const TONE = {error: 'bad', ok: 'ok', info: 'info', warn: 'warn'}, TIMEOUT = {error: 0, ok: 4000, info: 6000, warn: 8000};
function anyOverlay() { return !!document.querySelector('.vs-modal:not([hidden]), .vs-pop[data-open]'); }
Studio.toast = function (o) {
  const kind = o.kind || 'info', title = o.title || o.text || '', body = o.title ? (o.text || '') : '', now = new Date();
  hist.unshift({t: now, kind, title, body, para: o.para == null ? null : o.para}); if (hist.length > 30) hist.pop(); unread++; drawHist();
  if (Studio.prefs.quiet && kind !== 'error') return null;
  const key = o.key || [kind, title, body].join('|'), old = liveT.get(key);
  if (old && old.isConnected && !old._gone) { old._n = (old._n || 1) + 1; const t = old.querySelector('.vs-toast__t'); if (t) t.textContent = `${title} ×${old._n}`; return old; }
  const n = VS.toast({tone: TONE[kind] || 'info', title, body, timeout: o.timeout != null ? o.timeout : TIMEOUT[kind]});
  if (o.action) { const b = document.createElement('button'); b.type = 'button'; b.className = 'vs-btn vs-btn--secondary vs-btn--sm st-act'; b.textContent = o.action.label; b.onclick = () => { o.action.fn(); n.dismiss(); }; n.querySelector('div').appendChild(b); }
  liveT.set(key, n);
  const alive = () => [...liveT.values()].filter(x => x.isConnected && !x._gone);
  while (alive().length > 4) alive()[0].dismiss();
  clearBtn(); return n;
};
function liveToasts() { return [...liveT.values()].filter(x => x.isConnected && !x._gone); }
function clearBtn() { setTimeout(() => { let b = $d('st-clear'); if (!b) { b = document.createElement('button'); b.id = 'st-clear'; b.type = 'button'; b.className = 'vs-btn vs-btn--ghost vs-btn--sm st-clear'; b.textContent = 'Clear all'; b.onclick = () => liveToasts().forEach(n => n.dismiss()); document.body.appendChild(b); }
  const l = liveToasts(); b.hidden = l.length < 2; const box = document.querySelector('.vs-toasts'); if (box && l.length >= 2) b.style.bottom = (innerHeight - box.getBoundingClientRect().top + 8) + 'px'; }, 60); }
every(clearBtn, 700);
on(document, 'keydown', e => { if (e.key === 'Escape' && !e.defaultPrevented && !anyOverlay()) { const l = liveToasts(); if (l.length) { l[l.length - 1].dismiss(); } } });
const GL = {error: 'blocked', ok: 'reviewed', info: 'info', warn: 'flagged'};
function drawHist() {
  const dot = $d('st-dot'); if (dot) dot.hidden = unread === 0; const l = $d('st-list'); if (!l) return;
  l.innerHTML = hist.length ? hist.map((h, i) => `<li class="st-item" data-tone="${TONE[h.kind] || 'info'}"><span class="st-item__i">${VS.icon(GL[h.kind] || 'info', 15)}</span><div class="st-item__b"><div class="st-item__t">${esc(h.title)}</div>${h.body ? `<div class="st-item__s">${esc(h.body)}</div>` : ''}<div class="st-item__m"><span class="vs-num">${String(h.t.getHours()).padStart(2, '0')}:${String(h.t.getMinutes()).padStart(2, '0')}</span>${h.para != null ? `<button class="st-jump" type="button" data-p="${h.para}">Paragraph ${h.para + 1}</button>` : ''}</div></div></li>`).join('') : '<li class="sh-info__n">Nothing yet. Finished and failed actions are listed here.</li>';
  $$$('.st-jump', l).forEach(b => b.onclick = () => { document.dispatchEvent(new CustomEvent('studio:jump', {detail: {para: +b.dataset.p}})); const t = $('#st-bell'); t && t.click(); });
}
function $$$(s, e) { return [...(e || document).querySelectorAll(s)]; }
$('#st-bell').addEventListener('click', () => { unread = 0; drawHist(); });
$d('st-hist-clear').onclick = () => { hist.length = 0; drawHist(); };
// ---- preferences: applied at once, saved on the server (small JSON), cached in localStorage only as a convenience
function applyPrefs() {
  const p = Studio.prefs, r = document.documentElement; VS.setMotion(p.motion); r.dataset.textSize = p.text_size; r.dataset.density = p.density;
  const set = (id, v) => { const g = $d(id); if (!g) return; $$$('[role=radio]', g).forEach(b => b.setAttribute('aria-checked', String(b.dataset.value) === String(v))); const i = $$$('[role=radio]', g).findIndex(b => String(b.dataset.value) === String(v)); g.style.setProperty('--i', i < 0 ? 0 : i); };
  set('st-motion', p.motion); set('st-size', p.text_size); set('st-density', p.density); set('st-speed', p.listen_speed); $d('st-quiet').checked = !!p.quiet; $d('st-quiet-h').checked = !!p.quiet; $d('st-chime').checked = !!p.chime;
  try { localStorage.setItem('vs-prefs', JSON.stringify(p)); } catch (e) { /* private window: ignore */ }
  document.dispatchEvent(new CustomEvent('studio:prefs', {detail: p}));
}
Studio.setPref = async function (k, v) { Studio.prefs[k] = v; applyPrefs(); try { const r = await act({op: 'prefs_set', key: k, value: v}); if (r.ok === false) toast('bad', r.error || 'The setting was not saved.'); } catch (e) { toast('bad', 'The setting was not saved: the app did not answer.'); } };
try { const c = JSON.parse(localStorage.getItem('vs-prefs') || 'null'); if (c) Object.assign(Studio.prefs, c); } catch (e) { /* no cache */ }
applyPrefs();
act({op: 'prefs_get'}).then(r => { if (r && r.prefs) { Object.assign(Studio.prefs, r.prefs); applyPrefs(); } }).catch(() => { });
[['st-motion', 'motion'], ['st-size', 'text_size'], ['st-density', 'density'], ['st-speed', 'listen_speed']].forEach(([id, k]) => $d(id).addEventListener('vs:change', e => { const v = e.detail.value; Studio.setPref(k, k === 'listen_speed' ? +v : v); }));
$d('st-quiet').addEventListener('change', e => Studio.setPref('quiet', e.target.checked)); $d('st-quiet-h').addEventListener('change', e => Studio.setPref('quiet', e.target.checked)); $d('st-chime').addEventListener('change', e => { Studio.setPref('chime', e.target.checked); if (e.target.checked) Studio.chime(true); });
Studio.chime = function (force) { if (!Studio.prefs.chime && !force) return; try { const A = window.AudioContext || window.webkitAudioContext, c = new A(), t = c.currentTime; [660, 880].forEach((f, i) => { const o = c.createOscillator(), g = c.createGain(); o.frequency.value = f; o.type = 'sine'; g.gain.setValueAtTime(0.0001, t + i * 0.16); g.gain.exponentialRampToValueAtTime(0.08, t + i * 0.16 + 0.02); g.gain.exponentialRampToValueAtTime(0.0001, t + i * 0.16 + 0.35); o.connect(g); g.connect(c.destination); o.start(t + i * 0.16); o.stop(t + i * 0.16 + 0.4); }); setTimeout(() => c.close(), 900); } catch (e) { /* no WebAudio */ } };
// ---- connection banner, tab title, save state, leave-page warning
const fails = (window.__studioFails = window.__studioFails || new Set());        // global: survives a re-mount of this component
setTimeout(() => showRecon(), 0); every(() => showRecon(), 500);
const okT = {};
Studio.fail = src => { clearTimeout(okT[src]); fails.add(src); showRecon(); };
Studio.ok = src => { if (!fails.has(src)) return; clearTimeout(okT[src]); okT[src] = setTimeout(() => { fails.delete(src); showRecon(); }, 1500); };      // hysteresis: the banner does not flicker on one lucky answer
function showRecon() { const b = $d('st-recon'); const on = fails.size > 0; if (b.hidden === !on) return; b.hidden = !on; if (on) { VS.reduced() || !b.animate || b.animate([{opacity: 0, transform: 'translate(-50%,-8px)'}, {opacity: 1, transform: 'translate(-50%,0)'}], {duration: 200, easing: 'cubic-bezier(.2,.8,.2,1)'}); } else toast('ok', 'Back online.'); }
Studio.title = t => { document.title = t ? `${t} · Voice Studio` : 'Voice Studio'; };
Studio.save = (st, retry) => { saveSt = st; saveRetry = retry || null; const e = $('#sh-saved'); if (!e) return; if (st === 'saving') e.textContent = 'Saving…'; else if (st === 'error') { e.innerHTML = '<button class="sh-retry" type="button">Not saved · Retry</button>'; e.firstChild.onclick = () => saveRetry && saveRetry(); } else { const d = new Date(); e.textContent = `Saved ${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`; } };
Studio.busyLocal = false;
on(window, 'beforeunload', e => { if (Studio.busyLocal || (S && S.busy)) { e.preventDefault(); e.returnValue = ''; } });
// ---- command palette (Ctrl+K): base commands here, pages add theirs with Studio.addCommands(id, () => [...])
const cmdSources = {};
Studio.addCommands = (id, fn) => { cmdSources[id] = fn; };
const pageCmd = (label, run, hint) => ({label, run, hint});
function allCommands() {
  const c = TABS.map(t => pageCmd('Go to ' + t, () => pickTab(t, false), 'page'));
  c.push(pageCmd('Paste JSON', () => window.studioPaste(), 'dialog'), pageCmd('Session info', () => $('#btn-info').click(), 'popover'), pageCmd('Notifications', () => $('#st-bell').click(), 'popover'), pageCmd('Settings', () => $('#btn-settings').click(), 'popover'),
    pageCmd(Studio.prefs.quiet ? 'Turn quiet mode off' : 'Turn quiet mode on', () => Studio.setPref('quiet', !Studio.prefs.quiet), 'notifications'));
  Object.values(cmdSources).forEach(f => { try { c.push(...f()); } catch (e) { /* a page without state yet */ } });
  return c;
}
let palItems = [], palSel = 0;
function drawPal() {
  const q = ($d('st-pal-in').value || '').trim().toLowerCase(), list = $d('st-pal-list'); let items = allCommands();
  if (/^\d+$/.test(q)) items.unshift(pageCmd('Go to paragraph ' + q, () => document.dispatchEvent(new CustomEvent('studio:jump', {detail: {para: +q - 1, tab: true}})), 'paragraph'));
  const toks = q.split(/\s+/).filter(Boolean); palItems = items.filter(c => toks.every(t => c.label.toLowerCase().includes(t))).slice(0, 12); palSel = Math.min(palSel, Math.max(0, palItems.length - 1));
  list.innerHTML = palItems.length ? palItems.map((c, i) => `<li role="option" id="st-po${i}" class="st-po" aria-selected="${i === palSel}"><span>${esc(c.label)}</span><small>${esc(c.hint || '')}</small></li>`).join('') : '<li class="sh-info__n" style="padding:10px 12px">Nothing matches.</li>';
  $d('st-pal-in').setAttribute('aria-activedescendant', palItems.length ? 'st-po' + palSel : '');
}
function runPal(i) { const c = palItems[i]; if (!c) return; VS.close($d('st-pal')); setTimeout(() => c.run(), 60); }
Studio.openPalette = () => { $d('st-pal-in').value = ''; palSel = 0; drawPal(); VS.open('st-pal', document.activeElement); };
$d('st-pal-in').addEventListener('input', () => { palSel = 0; drawPal(); });
$d('st-pal-in').addEventListener('keydown', e => { if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { e.preventDefault(); palSel = (palSel + (e.key === 'ArrowDown' ? 1 : -1) + palItems.length) % Math.max(1, palItems.length); drawPal(); const o = $d('st-po' + palSel); o && o.scrollIntoView({block: 'nearest'}); } else if (e.key === 'Enter') { e.preventDefault(); runPal(palSel); } });
$d('st-pal-list').addEventListener('click', e => { const li = e.target.closest('.st-po'); if (li) runPal(+li.id.replace('st-po', '')); });
on(document, 'keydown', e => { if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') { e.preventDefault(); if ($d('st-pal').hidden) Studio.openPalette(); } });
// poll failures feed the banner
const _refresh = refresh; refresh = async function () { try { const r = await act({op: 'state'}); if (r && r.state) { S = r.state; render(); Studio.ok('shell'); const p = $d('info-pop'); if (p && p.hidden) fillInfo(); } } catch (e) { Studio.fail('shell'); } };
Studio.addCommands('shell-jump', () => []);
on(document, 'studio:jump', e => { if (e.detail && e.detail.tab) pickTab('Script', false); });
