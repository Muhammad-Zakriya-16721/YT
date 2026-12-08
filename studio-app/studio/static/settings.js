// ================================================================ Settings page (IA v3 session 18; spec/settings.md, mockup V3_23). Runs inside shell.js's scope (act, esc, xi, VS, Studio, conn, toast, copyText, applyPrefs).
// Preferences are saved server-side (shared/ui_prefs.json on Drive); localStorage is only a cache (shell.js). While the server is away the controls stay usable: the change is kept here and sent when it is back.
// The All-preferences-as-JSON button opens the Section Inspector section `app_prefs` (studio/schemas/app_prefs.json). The Wikimedia contact is never read, shown or sent by this page.
(() => {
const SECS = [['appearance', 'Appearance and motion'], ['notifications', 'Notifications'], ['shortcuts', 'Keyboard shortcuts'], ['connection', 'Connection'], ['backup', 'Backup and export'], ['storage', 'Storage and memory'], ['about', 'About']];
const KEYS = [['Everywhere', [['Ctrl K', 'Quick actions'], ['?', 'This list of keys'], ['Esc', 'Close the top overlay'], ['N / Shift N', 'New video / new short (not on the Voice step, where N is the page key)'], ['Alt Right / Alt Left', 'Next / previous step of the open video']]],
  ['Advanced settings (Inspector)', [['Alt .', 'Open the advanced settings of this step'], ['1 to 5', 'Form, JSON, Docs, Ask AI, History'], ['Ctrl Enter', 'Apply'], ['Ctrl S', 'Save as preset'], ['Ctrl Z / Ctrl Shift Z', 'Undo / redo'], ['Alt R', 'Reset all'], ['/', 'Search the docs']]],
  ['Script and Voice', [['Ctrl Enter', 'Make audio for the paragraph']]], ['Library', [['/', 'Search the library'], ['Up / Down', 'Move between files'], ['Enter', 'Go to the file details'], ['U', 'Use the file in a beat']]]];
const BK_NOTE = {project: 'Scripts, settings, beats and caption timings of every video.', media: 'Pictures, GIFs and clips you uploaded to a video.', library: 'The Library, saved presets and channel defaults.', audio: 'Large. Off by default: the caption timings in the project files depend on this audio, so a restore without it needs the clips made again.', renders: 'Large. Off by default: the draft and final videos can be rendered again.'};
const base = () => ((window.gradio_config && window.gradio_config.root) || location.origin).replace(/\/$/, '');
const fileURL = p => p ? base() + '/gradio_api/file=' + p.split('/').map(encodeURIComponent).join('/') : '';
const size = n => n >= 1073741824 ? (n / 1073741824).toFixed(2) + ' GB' : n >= 1048576 ? (n / 1048576).toFixed(1) + ' MB' : n >= 1024 ? Math.round(n / 1024) + ' KB' : n + ' B';
const T = {root: null, sec: 'appearance', pend: {}, note: '', warn: false, conn: null, bk: null, bkOn: {}, bkSt: null, keyQ: ''};
const $ = (s, r) => (r || T.root).querySelector(s), $$ = (s, r) => [...(r || T.root).querySelectorAll(s)];
try { const s = localStorage.getItem('vs-settings-sec'); if (s && SECS.some(x => x[0] === s)) T.sec = s; } catch (e) { /* no storage */ }
const seg = (id, label, opts, val) => `<div class="vs-seg" data-vs="seg" role="radiogroup" aria-label="${esc(label)}" id="${id}"><i class="vs-seg__thumb"></i>${opts.map(([v, t]) => `<button class="vs-seg__opt" role="radio" data-value="${esc(v)}" aria-checked="${String(val) === String(v)}" type="button" data-vs-offline-ok>${esc(t)}</button>`).join('')}</div>`;
const sw = (id, on, label) => `<label class="vs-switch"><input type="checkbox" role="switch" id="${id}" ${on ? 'checked' : ''} aria-label="${esc(label)}" data-vs-offline-ok><span class="vs-switch__track"><i></i></span></label>`;
const prow = (title, desc, ctl, info) => `<div class="row"><div class="tx"><b>${title}${info ? ' ' + VS.infoBtn(info[0], info[1]) : ''}</b>${desc ? `<small>${desc}</small>` : ''}</div>${ctl}</div>`;
const jsonBtn = () => `<div class="acts"><button class="vs-btn vs-btn--secondary vs-btn--sm" id="st-json" type="button">${xi('sliders', 13)}<span>All app preferences as JSON (inspector)</span></button></div>`;

function html() {
  return `<div class="sts" id="sts"><nav class="nv col" aria-label="Settings sections"><div class="vs-cap">Settings</div>${SECS.map(([k, t]) => `<button type="button" data-sec="${k}" aria-current="${T.sec === k}" data-vs-offline-ok>${t}</button>`).join('')}</nav><main class="col body" id="st-body" tabindex="-1"></main></div>`;
}
function wire(layer) {
  T.root = layer; $$('[data-sec]').forEach(b => b.onclick = () => go(b.dataset.sec)); paint();
  if (T.sec === 'connection') loadConn(); if (T.sec === 'backup') loadBackup();
}
function go(k) { T.sec = k; try { localStorage.setItem('vs-settings-sec', k); } catch (e) { /* no storage */ } $$('[data-sec]').forEach(b => b.setAttribute('aria-current', b.dataset.sec === k)); paint(); if (k === 'connection') loadConn(); if (k === 'backup') loadBackup(); const b = $('#st-body'); if (b) b.scrollTop = 0; }
function paint() {
  const b = $('#st-body'); if (!b) return; const p = Studio.prefs; let h = '';
  const head = (t, lead) => `<h1>${t}</h1><p class="lead">${lead}</p>`;
  if (T.sec === 'appearance') h = head('Appearance and motion', 'Saved on Drive with your studio, so every device you open it on looks the same.') + prow('Motion', 'Follows your system by default. Reduce removes movement and keeps essential progress.', seg('st-p-motion', 'Motion', [['system', 'System'], ['reduce', 'Reduce'], ['full', 'Full']], p.motion), ['System follows your computer setting. Reduce and Full override it, here and in every window.', 'app_prefs:motion'])
    + prow('Density', 'Compact fits more rows on screen.', seg('st-p-density', 'Density', [['comfortable', 'Comfortable'], ['compact', 'Compact']], p.density), ['How tightly rows and controls are spaced.', 'app_prefs:density']) + prow('Script text size', 'Size of the script and editor text.', seg('st-p-text_size', 'Script text size', [['S', 'S'], ['M', 'M'], ['L', 'L']], p.text_size), ['Changes the script and editor text only.', 'app_prefs:text_size'])
    + prow('Listening speed', 'Playback speed of voice clips in the Voice step.', seg('st-p-listen_speed', 'Listening speed', [['0.75', '0.75'], ['1', '1'], ['1.25', '1.25'], ['1.5', '1.5'], ['2', '2']], p.listen_speed), ['Only the playback in the app. The files are not changed.', 'app_prefs:listen_speed']);
  if (T.sec === 'notifications') h = head('Notifications', 'What pops up while you work. The bell keeps the history either way.') + prow('Quiet mode', 'Only errors pop up. The bell history still records everything.', sw('st-p-quiet', p.quiet, 'Quiet mode') + `<span class="st">${p.quiet ? 'On' : 'Off'}</span>`, ['Hides success and info pop-ups. Errors always show.', 'app_prefs:quiet'])
    + prow('Soft completion chime', 'Off by default. A short sound when a long job ends; generated in the browser, no files.', sw('st-p-chime', p.chime, 'Completion chime') + `<span class="st">${p.chime ? 'On' : 'Off'}</span>`, ['A two-note sound made in your browser when a long job ends.', 'app_prefs:chime'])
    + prow('Ask before leaving while a job runs', 'The browser asks before you close or reload the page while a voice clip or render is running.', sw('st-p-leave_warn', p.leave_warn !== false, 'Ask before leaving') + `<span class="st">${p.leave_warn !== false ? 'On' : 'Off'}</span>`, ['Protects a running job from an accidental close.', 'app_prefs:leave_warn']);
  if (T.sec === 'shortcuts') h = head('Keyboard shortcuts', 'Every key the app listens for. Single keys only work when the cursor is not in a text box.') + `<div class="vs-field" style="max-width:420px;margin:0 0 14px"><input class="vs-field__ctl" id="st-kq" placeholder=" " value="${esc(T.keyQ)}" autocomplete="off" aria-label="Search the shortcuts"><label class="vs-field__label" for="st-kq">Search the shortcuts</label><i class="vs-field__line"></i></div>`
    + KEYS.map(([g, rows]) => `<div class="vs-cap" style="margin:18px 0 4px" data-g="${esc(g)}">${esc(g)}</div><table class="keys" aria-label="${esc(g)}"><tbody>${rows.map(([k, d]) => `<tr data-k="${esc((k + ' ' + d + ' ' + g).toLowerCase())}"><td>${k.split(' / ').map(x => `<kbd>${esc(x)}</kbd>`).join(' / ')}</td><td>${esc(d)}</td></tr>`).join('')}</tbody></table>`).join('') + '<p class="saved" id="st-kn" hidden>No key matches.</p>';
  if (T.sec === 'connection') h = head('Connection', 'What the studio server is doing right now.') + `<div id="st-conn"></div>`;
  if (T.sec === 'backup') h = head('Backup and export', 'One zip with all your videos, to keep or move to another machine.') + `<div id="st-bk"></div>`;
  if (T.sec === 'storage') h = head('Storage and memory', 'What is loaded on this runtime, what is on Drive, and when idle videos and AI models are cleared.') + (Studio.storage ? Studio.storage.settingsHtml() : '');
  if (T.sec === 'about') h = head('About', 'Voice Studio, the narration and video workshop.') + `<div class="card2"><div class="row"><b>App</b><div class="tx">Voice Studio · IA v3</div></div><div class="row"><b>Your files</b><div class="tx">Videos, voices, presets and the Library live in the VoxCPM_Studio folder on your Drive.</div></div><div class="row"><b>Docs</b><div class="tx">Every (i) button opens a short page about that thing.</div></div></div>`;
  if (['appearance', 'notifications'].includes(T.sec)) h += `<p class="saved${T.warn ? ' warn' : ''}" id="st-note" role="status" aria-live="polite">${esc(T.note)}</p>` + jsonBtn();
  b.innerHTML = `<div class="sec">${h}</div>`; wireSec();
}
function wireSec() {
  if (T.sec === 'storage' && Studio.storage) Studio.storage.settingsWire(T.root);
  ['motion', 'density', 'text_size', 'listen_speed'].forEach(k => { const e = $('#st-p-' + k); if (e) e.addEventListener('vs:change', ev => save(k, k === 'listen_speed' ? +ev.detail.value : ev.detail.value)); });
  ['quiet', 'chime', 'leave_warn'].forEach(k => { const e = $('#st-p-' + k); if (e) e.addEventListener('change', () => { if (k === 'chime' && e.checked) Studio.chime(true); save(k, e.checked); }); });
  const j = $('#st-json'); if (j) j.onclick = () => Studio.openInspector('app_prefs', {}, {opener: j});
  const kq = $('#st-kq'); if (kq) { const f = () => { T.keyQ = kq.value; const q = kq.value.trim().toLowerCase(); let n = 0; $$('tr[data-k]').forEach(r => { const on = !q || r.dataset.k.includes(q); r.hidden = !on; if (on) n++; }); $$('table.keys').forEach(t => { const any = [...t.querySelectorAll('tr')].some(r => !r.hidden); t.hidden = !any; t.previousElementSibling.hidden = !any; }); $('#st-kn').hidden = n > 0; }; kq.oninput = f; f(); }
}
// ---- preferences: applied at once, sent to the server, kept and re-sent when the server is away
function note(t, warn) { T.note = t; T.warn = !!warn; const n = $('#st-note'); if (n) { n.textContent = t; n.classList.toggle('warn', !!warn); } }
async function save(k, v) {
  Studio.prefs[k] = v; applyPrefs(); note('Saving…'); Studio.save && Studio.save('saving');
  try { const r = await act({op: 'prefs_set', key: k, value: v}); if (r.ok === false) { note(r.error || 'The setting was not saved.', true); Studio.save && Studio.save('error', () => save(k, v), r.error || 'the server refused it'); return; } delete T.pend[k]; Studio.save && Studio.save(Object.keys(T.pend).length ? 'error' : 'ok', () => flush(), 'waiting for the server'); note(Object.keys(T.pend).length ? 'Saved on Drive. Other changes are waiting for the server.' : 'Saved on Drive just now.', !!Object.keys(T.pend).length); }
  catch (e) { T.pend[k] = v; Studio.save && Studio.save('error', () => flush(), 'the server is not reachable'); note('Saved in this browser. It will be sent to Drive when the server is back.', true); }
}
async function flush() { Studio.save && Studio.save('saving'); for (const [k, v] of Object.entries(T.pend)) { try { const r = await act({op: 'prefs_set', key: k, value: v}); if (r.ok !== false) delete T.pend[k]; } catch (e) { Studio.save && Studio.save('error', () => flush(), 'the server is not reachable'); return; } } Studio.save && Studio.save('ok'); if (T.root && document.body.contains(T.root)) note('Saved on Drive just now.'); }
document.addEventListener('studio:conn', () => { if (conn.state === 'connected') { if (Object.keys(T.pend).length) flush(); if (T.root && document.body.contains(T.root)) { if (T.sec === 'connection') loadConn(); if (T.sec === 'backup') loadBackup(); } } else if (T.root && T.sec === 'connection') drawConn(); });
document.addEventListener('studio:prefs', () => { if (T.root && document.body.contains(T.root) && ['appearance', 'notifications'].includes(T.sec) && !T.root.contains(document.activeElement)) { const n = T.note, w = T.warn; paint(); note(n, w); } });
// ---- connection
async function loadConn() { try { const r = await act({op: 'set_connection'}); T.conn = r.ok ? r : null; if (r.ok && Studio.nbApply) Studio.nbApply(r.notebook || ''); } catch (e) { /* drawConn shows the last known values */ } drawConn(); }
const upFmt = s => { s = Math.max(0, Math.round(s || 0)); const h = Math.floor(s / 3600), m = Math.floor(s % 3600 / 60); return h ? `${h} h ${m} min` : m ? `${m} min` : `${s} s`; };
const gbFmt = b => (b / 1073741824).toFixed(b >= 1.07e11 ? 0 : 1) + ' GB';
const gpuTx = d => !d ? 'The server did not answer yet.' : d.gpu ? `${esc(d.gpu.name)} · ${(d.gpu.used_mb / 1024).toFixed(1)} of ${(d.gpu.total_mb / 1024).toFixed(1)} GB in use${d.gpu.util != null ? ' · ' + Math.round(d.gpu.util) + ' % busy' : ''}` : esc(d.gpu_reason || 'No GPU in this runtime');
function drawConn() {
  const c = $('#st-conn'); if (!c) return; const d = T.conn, st = {connected: 'Connected', reconnecting: 'Reconnecting', stopped: 'Stopped', offline: 'No internet'}[conn.state] || conn.state;
  const drive = !d ? 'Not known: the server did not answer yet.' : !d.has_video ? 'Open a video to see its Drive copy.' : d.drive_pending ? `${esc(d.drive)}, ${d.drive_pending} waiting` : `${esc(d.drive)}: nothing waiting`;
  c.innerHTML = `${d && d.drive_pending > 0 ? `<div class="warnbox" role="status">${xi('warn', 16)}<span><b>${d.drive_pending} file${d.drive_pending === 1 ? ' is' : 's are'} not on Drive yet.</b> Keep the notebook running until this number is 0.</span></div>` : ''}<div class="card2"><div class="row"><b>Connection</b><div class="tx">${st}${conn.state === 'connected' ? '' : ' (the values below may be old)'}</div></div>
    <div class="row"><b>Server</b><div class="tx">${d ? 'Running since ' + esc(d.server_since) + ' (up ' + upFmt(d.uptime_s) + ')' : 'The server did not answer yet.'}</div></div>
    <div class="row"><b>GPU</b><div class="tx">${gpuTx(d)}</div></div>
    <div class="row"><b>Drive copy</b><div class="tx">${drive}${d && d.drive_free != null ? ' · ' + gbFmt(d.drive_free) + ' free on Drive' : ''}</div></div><div class="row"><b>Link</b><div class="tx" style="color:var(--vs-mute)">Private; changes each time the notebook cell is run.</div></div>
    <div class="row nbrow"><b>My notebook link ${VS.infoBtn('Colab does not tell this app which notebook you use. Paste the notebook\'s link once (it starts with https://colab.research.google.com/). It is saved in settings.json on Drive and only used by the Open Colab button.', 'notebook-link')}</b><div class="tx"><div class="vs-field"><input class="vs-field__ctl" id="st-nb" type="url" placeholder=" " autocomplete="off" spellcheck="false" aria-label="My notebook link" value="${esc(d ? d.notebook || '' : '')}" ${d ? '' : 'disabled'}><label class="vs-field__label" for="st-nb">Colab notebook link</label><i class="vs-field__line"></i></div><small id="st-nb-h">${d && d.notebook ? 'Saved. Open Colab opens this notebook.' : 'Not saved yet. Open Colab then opens Colab\'s home page.'}</small></div><div class="ctl"><button class="vs-btn vs-btn--secondary vs-btn--sm" id="st-nb-save" type="button">Save link</button>${d && d.notebook ? '<button class="vs-btn vs-btn--ghost vs-btn--sm" id="st-nb-clear" type="button">Remove</button>' : ''}</div></div></div>
    <div class="acts"><button class="vs-btn vs-btn--secondary vs-btn--sm" id="st-steps" type="button" data-vs-offline-ok>Copy notebook steps</button><button class="vs-btn vs-btn--secondary vs-btn--sm" id="st-check" type="button" data-vs-offline-ok>Check now</button></div>`;
  $('#st-steps').onclick = () => copyText(Studio.NB_STEPS, 'the notebook steps');
  const nbSave = async url => { const h = $('#st-nb-h'), b = $(url ? '#st-nb-save' : '#st-nb-clear'); VS.busy(b, true); let r; try { r = await act({op: 'set_notebook', url}); } catch (e) { r = {ok: false, error: 'The server did not answer. The link was not saved.'}; } VS.busy(b, false); const f = $('#st-nb')?.closest('.vs-field'); if (!r.ok) { if (h) { h.textContent = r.error; h.classList.add('warn'); } f && f.setAttribute('data-invalid', ''); return; } f && f.removeAttribute('data-invalid'); T.conn = Object.assign({}, T.conn, {notebook: r.notebook}); Studio.nbApply && Studio.nbApply(r.notebook); toast('ok', r.notebook ? 'Notebook link saved' : 'Notebook link removed'); drawConn(); };
  $('#st-nb-save').onclick = () => nbSave(($('#st-nb').value || '').trim()); $('#st-nb').addEventListener('keydown', e => { if (e.key === 'Enter') { e.preventDefault(); nbSave(($('#st-nb').value || '').trim()); } }); const nbc = $('#st-nb-clear'); if (nbc) nbc.onclick = () => nbSave('');
  $('#st-check').onclick = async () => { const b = $('#st-check'); VS.busy(b, true); conn.now(); await new Promise(r => setTimeout(r, 900)); await loadConn(); const x = $('#st-check'); if (x) VS.busy(x, false); };
}
// ---- backup
async function loadBackup() {
  const c = $('#st-bk'); if (!c) return; if (!T.bk) c.innerHTML = '<div class="vs-skel" style="height:60px"></div>';
  try { const r = await act({op: 'backup_estimate', opts: T.bkOn}); if (!r.ok) throw new Error(r.error); T.bk = r; Object.entries(r.cats).forEach(([k, v]) => { if (!(k in T.bkOn)) T.bkOn[k] = v.on; }); T.bkErr = ''; } catch (e) { T.bkErr = e.message === 'not delivered' ? 'The server is not reachable, so the size cannot be counted.' : e.message; }
  drawBackup();
}
function drawBackup() {
  const c = $('#st-bk'); if (!c) return; const d = T.bk, s = T.bkSt, run = s && s.state === 'running';
  if (!d) { c.innerHTML = `<div class="warnbox" role="alert">${xi('warn', 16)}<span>${esc(T.bkErr || 'Could not read the backup sizes.')} <button class="vs-btn vs-btn--secondary vs-btn--sm" id="bk-retry" type="button">Retry</button></span></div>`; $('#bk-retry').onclick = loadBackup; return; }
  const on = k => T.bkOn[k] !== undefined ? T.bkOn[k] : d.cats[k].on, chosen = Object.entries(d.cats).filter(([k, v]) => v.fixed || on(k)), total = chosen.reduce((a, [k, v]) => a + v.bytes, 0), nfiles = chosen.reduce((a, [k, v]) => a + v.files, 0), empty = nfiles === 0;
  c.innerHTML = `${(d.warnings || []).length ? `<div class="warnbox" role="alert" style="align-items:flex-start">${xi('warn', 16)}<span><b>Check before you rely on this backup:</b><ul style="margin:6px 0 0;padding-left:18px">${d.warnings.map(w => `<li>${esc(w)}</li>`).join('')}</ul></span></div>` : ''}<p class="lead" style="margin-top:0">Never included: the settings file, your voice sample clips and the Wikimedia contact. A manifest.json in the zip lists every file with its size and checksum.</p><div class="bk" role="group" aria-label="What goes in the zip">${Object.entries(d.cats).map(([k, v]) => `<label class="vs-check"><input type="checkbox" data-bk="${k}" ${on(k) ? 'checked' : ''} ${v.fixed ? 'disabled aria-describedby="bk-fx"' : ''} data-vs-offline-ok><span class="vs-check__box"><svg viewBox="0 0 14 14"><path d="M2.5 7.5l3 3 6-6.5"/></svg></span><span><b>${esc(v.label)}</b><small>${esc(BK_NOTE[k])}</small></span><span class="sz">${v.files} file${v.files === 1 ? '' : 's'} · ${size(v.bytes)}</span></label>`).join('')}</div><p class="saved" id="bk-fx">Project files are always included: without them the zip would be empty.</p>
    <p class="total">Estimated zip size: <b>${size(total)}</b> ${VS.infoBtn('The zip is a little smaller than this because project files compress. Large downloads through the Colab link are untested: keep large audio and videos out unless you need them.', 'settings-backup')}</p>
    <div id="bk-run">${run ? VS.motion.genHtml({running: true, verb: 'Making the backup', fraction: s.total ? s.done / s.total : 0, seconds: 0}) : ''}</div>
    ${s && s.state === 'done' ? `<div class="card2"><div class="row"><b>Ready</b><div class="tx">${esc(s.name)} · ${size(s.bytes)} <a class="vs-btn vs-btn--secondary vs-btn--sm" id="bk-dl" href="${fileURL(s.file)}" download="${esc(s.name)}" style="margin-left:10px;text-decoration:none">Download</a></div></div></div>` : ''}
    ${s && s.state === 'error' ? `<div class="warnbox" role="alert">${xi('warn', 16)}<span>${esc(s.error)}</span></div>` : ''}
    <div class="acts"><button class="vs-btn vs-btn--primary" id="bk-go" type="button" ${run ? 'aria-busy="true" disabled aria-describedby="bk-why"' : empty ? 'disabled aria-describedby="bk-why" data-vs-tip="Nothing to back up yet"' : ''}>${run ? 'Making…' : 'Make backup zip'}</button></div>${run ? '<p class="saved" id="bk-why">A backup is being made.</p>' : empty ? '<p class="saved" id="bk-why">There are no videos or files to back up yet. Make a video first.</p>' : ''}`;
  $$('[data-bk]').forEach(i => i.onchange = () => { T.bkOn[i.dataset.bk] = i.checked; drawBackup(); }); $('#bk-go').onclick = startBackup;
}
async function startBackup() {
  try { const r = await act({op: 'backup_start', opts: T.bkOn}); if (!r.ok) { T.bkSt = {state: 'error', error: r.error}; drawBackup(); return; } T.bkSt = r.status; drawBackup(); pollBackup(); } catch (e) { T.bkSt = {state: 'error', error: 'The server did not answer. Try again.'}; drawBackup(); }
}
async function pollBackup() {
  if (!T.root || !document.body.contains(T.root)) return;
  try { const r = await act({op: 'backup_status'}); if (r.ok) T.bkSt = r.status; } catch (e) { T.bkSt = {state: 'error', error: 'The server stopped answering while the backup was being made. Check the connection, then make it again.'}; drawBackup(); return; }
  if (T.sec === 'backup') { if (T.bkSt.state === 'running') { const g = $('#bk-run .vs-progress'); if (g) { const f = T.bkSt.total ? T.bkSt.done / T.bkSt.total : 0; g.setAttribute('aria-valuenow', Math.round(f * 100)); g.firstElementChild.style.setProperty('--p', f); } else drawBackup(); } else drawBackup(); }
  if (T.bkSt.state === 'running') setTimeout(pollBackup, 700); else if (T.bkSt.state === 'done') toast('ok', 'Backup is ready', T.bkSt.name);
}
// the Inspector applied app_prefs (JSON or form): the page follows at once, like a click on the switches
document.addEventListener('studio:applied', e => { const d = e.detail; if (d && d.section === 'app_prefs' && d.value) { ['motion', 'density', 'text_size', 'quiet', 'chime', 'leave_warn', 'listen_speed'].forEach(k => { if (k in d.value) Studio.prefs[k] = d.value[k]; }); applyPrefs(); } });
Studio.pages = Studio.pages || {}; Studio.pages.settings = {html, wire};
Studio.settingsState = T;
// R20: the browser warns before closing while a preference has not reached the server, or the Drive copy of the open video is not finished
Studio.unsaved = () => Object.keys(T.pend).length > 0 || !!(Studio.state() && Studio.state().drive && Studio.state().drive !== 'ok');
})();
