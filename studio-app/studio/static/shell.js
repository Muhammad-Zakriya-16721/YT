// App header (custom, VS kit): brand, project dropdown, Open, refresh, Saved, Paste JSON, Info popover, tab bar. The Gradio controls it replaces stay as hidden plumbing:
// tabs are switched by clicking Gradio's own (hidden) tab buttons, sections are reloaded through the hidden #btn-reload, Gradio's status textbox is shown as a toast.
const root = element.querySelector('#sh-root') || element;
const VS = window.VS;
const $ = (s, e = root) => e.querySelector(s), $d = id => document.getElementById(id);
const esc = s => String(s == null ? '' : s).replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
const TABS = ['Script', 'Voices', 'Subtitles', 'Visuals', 'Preview', 'Package'];
let S = null, pending = null, sig = '';
const toast = (tone, title, body) => VS.toast({tone, title, body: body || '', timeout: tone === 'bad' ? 8000 : 4500});
const act = a => server.act(a);
root.innerHTML = `<div class="sh" id="topbar" role="banner">
  <button class="sh-brand brand" type="button" aria-label="Voice Studio: all videos">Voice Studio</button>
  <div class="sh-proj" id="sh-projw"></div>
  <button class="vs-btn vs-btn--secondary vs-btn--sm" id="sh-open" type="button">Open</button>
  <button class="vs-ibtn vs-ibtn--outline" id="btn-refresh" type="button" aria-label="Refresh the video list" data-vs-tip="Refresh the video list"><span data-vs-icon="retry" data-size="16"></span></button>
  <span class="sh-spacer"></span>
  <span class="sh-saved" id="sh-saved" aria-live="polite"></span>
  <button class="vs-btn vs-btn--secondary vs-btn--sm" id="btn-paste" type="button">{} Paste JSON</button>
  <button class="vs-ibtn vs-ibtn--outline" id="btn-info" type="button" data-vs-popover="info-pop" aria-expanded="false" aria-haspopup="dialog" aria-controls="info-pop" aria-label="Session info" data-vs-tip="Session info">i</button>
</div>
<nav class="sh-tabs" aria-label="Pages"><div class="vs-tabs__list" role="tablist" id="sh-tabs">${TABS.map((t, i) => `<button class="vs-tabs__tab" role="tab" id="sh-t${i}" data-tab="${t}" aria-selected="false" tabindex="-1" type="button">${t}</button>`).join('')}<i class="vs-tabs__ind" id="sh-ind"></i></div></nav>
<div class="vs-pop vs-pop--panel sh-info" id="info-pop" role="dialog" aria-label="Session info" data-align="end" data-max-h="640" hidden><div class="sh-info__h"><div class="sh-info__t">Session info</div><button class="vs-ibtn vs-ibtn--sm" type="button" id="sh-info-x" aria-label="Close">${VS.icon('close', 14)}</button></div>
  <p class="sh-info__n">Shown only when you ask. Nothing here is needed to make a video.</p><dl class="sh-rows" id="sh-rows"></dl><div class="sh-info__f"><button class="vs-btn vs-btn--secondary vs-btn--sm" id="sh-info-copy" type="button"><span data-vs-icon="copy" data-size="14"></span>Copy as JSON</button></div></div>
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
document.addEventListener('studio:goto', e => pickTab(e.detail, false));
function watchTabs() { const t = document.getElementById('main-tabs'); if (!t) { setTimeout(watchTabs, 300); return; } new MutationObserver(syncTabs).observe(t, {attributes: true, attributeFilter: ['aria-selected'], subtree: true}); syncTabs(); }
watchTabs(); window.addEventListener('resize', () => moveInd(true));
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
setInterval(() => { const p = $d('info-pop'); if (p && !p.hidden && p.getBoundingClientRect().width > 0) fillInfo(); }, 3000);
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
setInterval(() => { const i = document.querySelector('#status-strip input, #status-strip textarea'); if (!i) return; const v = (i.value || '').trim(); if (v && v !== lastStatus) { lastStatus = v; toast(/^error/i.test(v) ? 'bad' : 'info', v.replace(/^ERROR:\s*/, '').slice(0, 280)); } if (!v) lastStatus = ''; }, 500);
// ---------------------------------------------------------------- state
function render() { if (!S) return; drawProjects(); $('#sh-saved').textContent = S.saved || ''; document.body.classList.toggle('sh-ready', true); }
async function refresh() { try { const r = await act({op: 'state'}); if (r && r.state) { S = r.state; render(); const p = $d('info-pop'); if (p && p.hidden) fillInfo(); } } catch (e) { /* retry on the next tick */ } }       // the Info rows are filled while it is closed, so it opens at its full size
refresh(); setTimeout(syncTabs, 800); setInterval(() => { if (!document.hidden) refresh(); }, 2500);
document.addEventListener('click', e => { if (e.target.closest('#topbar .brand')) refresh(); });
