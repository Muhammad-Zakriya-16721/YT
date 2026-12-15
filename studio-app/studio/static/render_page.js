// Render step (IA v3.1, build session 16, minimal scope). Drawn into the frame's page layer for step "render": shell.js asks Studio.renderStep.html() and calls .wire(layer).
// State lives on the server (render_api.py wraps Session.render / cancel_render / check_ready; the finished files on disk are the truth). Progress comes from the shell's connection poll
// (Studio.state().render), so a running render is shown the same after F5 or in a second tab. Every server call goes through Studio.guard('render', ...) (B2).
(window.__off = window.__off || {})['render'] && window.__off['render'].forEach(f => f());
const __mine = window.__off['render'] = [];
const on = (t, ev, fn, o) => { t.addEventListener(ev, fn, o); __mine.push(() => t.removeEventListener(ev, fn, o)); };
const Studio = window.Studio = window.Studio || {}, VS = window.VS, EK = window.EditorKit;
const esc = EK.esc;
const info = (t, d) => VS.infoBtn(t, d).replace('<button ', '<button data-vs-offline-ok ');
const online = () => !(Studio.conn && Studio.conn.state !== 'connected');
const NEEDS = 'Needs the server';
const ic = (n, s) => VS.icon(n, s || 16);
const fmt = t => { if (t == null || !isFinite(t)) return '–'; t = Math.max(0, Math.round(t)); return `${Math.floor(t / 60)}:${String(t % 60).padStart(2, '0')}`; };
const $ = s => R && R.root.querySelector(s);
let R = null, S = null, kind = 'draft', sel = null, confirming = false, busy = false, sig = '', last = '', baseTitle = '', lastRn = null, loadErr = '';
const alive = () => !!(R && R.root.isConnected);
const rn = () => { const p = Studio.state && Studio.state(); return (p && p.render) || {state: 'idle', progress: 0}; };
const running = () => rn().state === 'running';

async function call(a) {
  try {
    const r = await Promise.race([Studio.guard ? Studio.guard('render', x => server.act(x), a) : server.act(a), new Promise((_, rej) => setTimeout(() => rej(new Error('timeout')), 30000))]);
    if (!r || typeof r !== 'object') throw new Error('not delivered');
    Studio.ok && Studio.ok('render'); return r;
  } catch (e) { Studio.fail && Studio.fail('render'); return {ok: false, error: 'The server did not answer. Nothing was changed.', offline: true}; }
}
const toast = (kind, title, text) => Studio.toast && Studio.toast({kind, title, text: text || '', key: 'render'});

function html() {
  return `<div class="rn" id="rn" data-loading="1"><div class="rn-in col">
  <header class="rn-h"><div><div class="vs-cap">Step 7 of 8</div><h1>Render${info('A draft is quick and free to repeat: use it to check the video. A final is the full-quality file. Pictures that did not change are reused, so a second render is faster.', 'step-render')}</h1></div><div class="rn-chip" id="rn-chip" hidden></div></header>
  <div class="rn-body" id="rn-body" hidden>
    <section class="rn-sec" aria-label="Quality">
      <div class="vs-cap">Quality</div>
      <div class="rn-cards" id="rn-cards" role="radiogroup" aria-label="Quality"></div>
    </section>
    <section class="rn-sec" aria-label="Format"><div class="vs-cap">Format</div><div class="rn-fmt" id="rn-fmt" role="radiogroup" aria-label="Format"></div></section>
    <section class="rn-sec" aria-label="Film look"><div class="vs-cap">Film look${info('A light finish over the whole video, under the captions. Soft adds a gentle dark edge and fine moving grain; Film adds more of both, a little contrast and a little less colour. Grain makes the file somewhat larger.', 'render-look')}</div><div class="rn-fmt" id="rn-look" role="radiogroup" aria-label="Film look"></div>
      <div class="vs-cap rn-cap2">Scene change${info('Cut goes straight to the next picture. Dip fades through black for half a second, at each new paragraph (like a chapter break) or at each new scene. The narration timing never changes.', 'render-transition')}</div><div class="rn-fmt" id="rn-trans" role="radiogroup" aria-label="Scene change"></div></section>
    <section class="rn-sec" id="rn-snd" aria-label="Sound"></section>
    <section class="rn-sec" id="rn-chk" aria-label="Before you render"></section>
    <section class="rn-prog" id="rn-run" hidden aria-live="off"></section>
    <div class="rn-act" id="rn-act"></div>
    <section class="rn-sec" id="rn-res" aria-label="Rendered videos"></section>
  </div>
  <div class="rn-closed" id="rn-closed" hidden><h2>No video open</h2><p>Open or create a video to render it.</p><button class="vs-btn vs-btn--secondary" id="rn-closed-go" type="button" data-vs-offline-ok>Go to Script</button></div>
  <div class="rn-err" id="rn-err" hidden role="alert"></div>
  </div></div>`;
}

async function load(force) {
  const r = await call({op: 'state', sig: force ? '' : sig});
  if (!alive()) return;
  if (r.ok === false) { loadErr = r.error || 'Could not read the render state.'; draw(); return; }
  loadErr = ''; if (r.same) return;
  sig = r.sig; S = r; if (S.open && !sel) sel = S.outputs.length ? S.outputs[0].name : null; if (S.open && sel && !S.outputs.some(o => o.name === sel)) sel = S.outputs.length ? S.outputs[0].name : null;
  R.root.removeAttribute('data-loading'); draw();
}

function draw() {
  const open = !!(S && S.open);
  $('#rn-body').hidden = !open; $('#rn-closed').hidden = open;
  const er = $('#rn-err'); er.hidden = !loadErr; er.textContent = loadErr;
  if (!open) return;
  drawCards(); drawFmt(); drawLook(); drawSound(); drawChecks(); drawProg(); drawAct(); drawRes();
}
const checksOf = k => (S.checks[k] || []);
const blocksOf = k => checksOf(k).filter(c => c.level === 'block');

function drawCards() {
  const el = $('#rn-cards'), run = running(), cards = [['draft', 'Draft', S.draft_note, 'Fast, for checking'], ['final', 'Final', S.final_note, 'Full quality']];
  const h = cards.map(([k, t, note, tag]) => `<button type="button" class="rn-card" role="radio" aria-checked="${kind === k}" data-k="${k}" ${run ? 'disabled' : ''}><span class="rn-card__t"><b>${t}</b><span class="rn-tag">${tag}</span></span><span class="rn-card__n">${esc(note)}</span></button>`).join('');
  if (el.dataset.h !== h) { el.dataset.h = h; el.innerHTML = h; el.querySelectorAll('.rn-card').forEach(b => b.onclick = () => { kind = b.dataset.k; draw(); }); }
}
function drawFmt() {
  const el = $('#rn-fmt'), run = running(), a = S.aspect;
  const h = [['16:9', '16:9 landscape'], ['9:16', '9:16 vertical (Shorts)']].map(([v, l]) => `<button type="button" class="rn-fb" role="radio" aria-checked="${a === v}" data-v="${v}" ${run ? 'disabled' : ''}>${l}</button>`).join('');
  if (el.dataset.h !== h) { el.dataset.h = h; el.innerHTML = h; el.querySelectorAll('.rn-fb').forEach(b => b.onclick = async () => { if (b.dataset.v === S.aspect) return; const r = await call({op: 'format', aspect: b.dataset.v}); if (r.ok === false) toast('error', 'Format not changed', r.error); await load(true); }); }
}
function drawLook() {
  const grp = (id, key, opts, said) => {
    const el = $('#' + id), run = running(), v = S[key];
    const h = opts.map(([k, l]) => `<button type="button" class="rn-fb" role="radio" aria-checked="${v === k}" data-v="${k}" ${run || !online() ? 'disabled' : ''}>${l}</button>`).join('');
    if (el.dataset.h === h) return; el.dataset.h = h; el.innerHTML = h;
    el.querySelectorAll('.rn-fb').forEach(b => b.onclick = async () => { if (b.dataset.v === S[key]) return; const r = await call({op: 'film_look', [key]: b.dataset.v}); if (!alive()) return;
      if (r.ok === false) toast('error', 'Not saved', r.error); else { S.film_look = r.film_look; S.transition = r.transition; toast('ok', said); } drawLook(); load(true); });
  };
  grp('rn-look', 'film_look', [['none', 'None'], ['soft', 'Soft'], ['film', 'Film']], 'Film look saved');
  grp('rn-trans', 'transition', [['cut', 'Cut'], ['dip_paragraph', 'Dip at each paragraph'], ['dip_scene', 'Dip at each scene']], 'Scene change saved');
}
const MOODS = [['solemn', 'Solemn'], ['tense', 'Tense'], ['wonder', 'Wonder'], ['warm', 'Warm']];
let preview = null, previewBusy = false;
function drawSound() {             // music bed, ducking and sound effects (studio/soundtrack.py). A music FILE needs a licence, so it is chosen in the Inspector; here it is only switched.
  const el = $('#rn-snd'), s = S.sound, run = running(), off = !online(), d = run || off ? 'disabled' : '';
  const rad = (grp, v, l, cur, why) => `<button type="button" class="rn-fb" role="radio" aria-checked="${cur === v}" data-g="${grp}" data-v="${v}" ${d || (why ? `disabled data-vs-tip="${esc(why)}"` : '')}>${l}</button>`;
  const sw = (id, on, l, sub) => `<label class="rn-sw"><span class="vs-switch"><input type="checkbox" id="${id}" ${on ? 'checked' : ''} ${d}><span class="vs-switch__track"><i></i></span></span><span>${l} <small>${sub}</small></span></label>`;
  const fileWhy = s.file ? '' : 'Choose a music file and its licence in the Inspector, Render section, Soundtrack';
  const mus = s.music !== 'none';
  const h = `<div class="vs-cap">Sound${info('Optional music under the narration and small sound effects. Generated music is made by the app itself, so it has no copyright claims. Your own file needs a licence that allows YouTube use.', 'render-sound')}</div>
    <div class="rn-fmt" role="radiogroup" aria-label="Music">${rad('music', 'none', 'No music', s.music)}${rad('music', 'generated', 'Generated music', s.music)}${rad('music', 'file', s.file ? 'My file: ' + esc(s.file.split('/').pop()) : 'My file', s.music, fileWhy)}</div>
    ${s.music === 'generated' ? `<div class="rn-fmt rn-moods" role="radiogroup" aria-label="Mood">${MOODS.map(([v, l]) => rad('mood', v, l, s.mood)).join('')}</div>` : ''}
    ${mus ? `<div class="rn-snd-row"><label class="rn-lvl"><span>Music level (dB)</span>${VS.stepper({id: 'rn-mdb', value: s.music_db, min: -40, max: -6, step: 1, label: 'Music level in dB'})}</label>
      <button class="vs-btn vs-btn--secondary vs-btn--sm" id="rn-listen" type="button" ${d || (previewBusy ? 'disabled' : '')}>${ic('play', 14)}<span>${previewBusy ? 'Making preview' : 'Listen to 20 s'}</span></button></div>
      ${sw('rn-duck', s.duck, 'Lower the music while the narrator speaks', s.duck ? 'On' : 'Off: same level all the time')}` : ''}
    ${sw('rn-sfxc', s.sfx_cuts, 'Soft whoosh when the picture changes to a new scene', s.sfx_cuts ? 'On' : 'Off')}
    ${sw('rn-sfxk', s.sfx_cards, 'Low hit when a text card appears', s.sfx_cards ? 'On' : 'Off')}
    ${preview ? `<audio class="rn-aud" id="rn-aud" controls src="${esc(EK.fileURL(preview.path) + '?v=' + preview.mtime)}" aria-label="Sound preview"></audio><p class="rn-sub">${preview.voice ? 'The first 20 seconds of your narration with this music.' : 'Music only: there is no narration yet.'}</p>` : ''}`;
  if (el.dataset.h === h) return; el.dataset.h = h; el.innerHTML = h; VS.init && VS.init(el);
  el.querySelectorAll('.rn-fb').forEach(b => b.onclick = () => { const g = b.dataset.g; if (S.sound[g] === b.dataset.v) return; saveSound({[g]: b.dataset.v}); });
  const lv = el.querySelector('#rn-mdb'); if (lv) lv.addEventListener('change', () => { const v = Number(lv.value); if (isFinite(v) && v !== S.sound.music_db) saveSound({music_db: v}); });
  [['rn-duck', 'duck'], ['rn-sfxc', 'sfx_cuts'], ['rn-sfxk', 'sfx_cards']].forEach(([id, k]) => { const c = el.querySelector('#' + id); if (c) c.onchange = () => saveSound({[k]: c.checked}); });
  const ls = el.querySelector('#rn-listen'); if (ls) ls.onclick = listen;
}
async function saveSound(upd) {
  const r = await call({op: 'sound', ...upd}); if (!alive()) return;
  if (r.ok === false) { toast('error', 'Sound not saved', r.error); } else { S.sound = r.sound; preview = null; toast('ok', 'Sound saved'); }
  drawSound(); load(true);
}
async function listen() {
  previewBusy = true; drawSound();
  const r = await call({op: 'sound_preview'}); previewBusy = false; if (!alive()) return;
  if (r.ok === false) toast('error', 'No preview', r.error); else preview = r;
  drawSound(); const a = $('#rn-aud'); if (a && r.ok !== false) a.play().catch(() => {});
}
function drawChecks() {
  const el = $('#rn-chk'), cs = checksOf(kind), bl = cs.filter(c => c.level === 'block'), wn = cs.filter(c => c.level !== 'block');
  const li = (c, k) => `<li data-k="${k}"><span class="rn-g">${ic(k === 'bad' ? 'blocked' : 'info', 16)}</span><span>${esc(c.text)}</span></li>`;
  el.innerHTML = !cs.length ? `<div class="rn-ok">${ic('check', 16)}<span>Ready to render. Nothing blocks a ${kind}.</span></div>`
    : `<div class="vs-cap">Before you render</div><ul class="rn-list">${bl.map(c => li(c, 'bad')).join('')}${wn.map(c => li(c, 'warn')).join('')}</ul>${bl.length ? `<p class="rn-note">A ${kind} cannot start until the lines marked as blocking are fixed. Your work is saved.</p>` : ''}`;
}
function drawProg() {
  const el = $('#rn-run'), r = rn(), st = r.state, show = ['running', 'failed', 'cancelled'].includes(st) || (st === 'done' && justDone);
  el.hidden = !show; if (!show) { el.innerHTML = ''; el.dataset.k = ''; return; }
  el.dataset.k = st; const pct = Math.round((r.progress || 0) * 100), K = r.kind === 'final' ? 'Final' : 'Draft';
  if (st === 'running') {
    const el_ = r.elapsed, eta = el_ != null && el_ >= 6 && r.progress >= 0.12 ? el_ * (1 - r.progress) / r.progress : null;
    const line = `${el_ != null ? 'Elapsed ' + fmt(el_) : ''}${eta != null ? ` · about ${fmt(eta)} left (measured on this render so far)` : ' · working out the time left'}`;
    el.innerHTML = `<div class="rn-prog__h"><b>${K} render running</b><span class="rn-pct" id="rn-pct">${pct}%</span></div><div class="rn-bar" role="progressbar" aria-valuemin="0" aria-valuemax="100" aria-valuenow="${pct}" aria-label="${K} render progress"><i id="rn-fill" style="transform:scaleX(${r.progress || 0})"></i></div><p class="rn-sub" id="rn-sub">${esc(line)}</p>`;
  } else if (st === 'done') {
    el.innerHTML = `<div class="rn-prog__h"><b>${K} finished</b><span class="rn-pct">${r.seconds != null ? 'took ' + fmt(r.seconds) : ''}</span></div><p class="rn-sub">The video is below. Unchanged pictures are reused next time.</p>`;
  } else if (st === 'cancelled') {
    el.innerHTML = `<div class="rn-prog__h"><b>${K} render cancelled</b></div><p class="rn-sub">Nothing half-written was kept as a video. Pictures that were already finished are reused the next time you render.</p>`;
  } else {
    el.innerHTML = `<div class="rn-prog__h"><b>${K} render failed</b></div><p class="rn-err2">${esc(r.error || 'The render stopped.')}</p><p class="rn-sub">Pictures that were already finished are kept and reused when you try again.</p>`;
  }
}
function patchProg() {   // the cheap path while running: only the bar, the % and the time line change (transform only)
  const r = rn(); const f = $('#rn-fill'); if (!f || r.state !== 'running') return false;
  f.style.transform = `scaleX(${r.progress || 0})`; $('#rn-pct').textContent = Math.round((r.progress || 0) * 100) + '%';
  const el_ = r.elapsed, eta = el_ != null && el_ >= 6 && r.progress >= 0.12 ? el_ * (1 - r.progress) / r.progress : null;
  $('#rn-sub').textContent = `${el_ != null ? 'Elapsed ' + fmt(el_) : ''}${eta != null ? ` · about ${fmt(eta)} left (measured on this render so far)` : ' · working out the time left'}`;
  const bar = $('#rn-run .rn-bar'); if (bar) bar.setAttribute('aria-valuenow', Math.round((r.progress || 0) * 100)); title(r); return true;
}
function drawAct() {
  const el = $('#rn-act'), run = running(), off = !online(), bl = blocksOf(kind), why = off ? NEEDS : bl.length ? 'Fix the blocking lines above first' : '';
  let h;
  if (run) h = confirming
    ? `<span class="rn-conf" role="alertdialog" aria-label="Stop the render"><span>Stop this render? Finished pictures are kept.</span><button class="vs-btn vs-btn--secondary" id="rn-keep" type="button">Keep rendering</button><button class="vs-btn vs-btn--secondary rn-stop" id="rn-stop" type="button" data-need-server>Stop render</button></span>`
    : `<button class="vs-btn vs-btn--secondary" id="rn-cancel" type="button" data-need-server>Cancel render</button>`;
  else {
    const failed = rn().state === 'failed' && rn().kind === kind, K = kind === 'final' ? 'final' : 'draft';
    h = `<button class="vs-btn vs-btn--primary" id="rn-go" type="button" ${why ? 'disabled' : ''} ${why ? `data-vs-tip="${esc(why)}"` : ''}>${failed ? ic('retry', 14) : ic('play', 14)}<span>${failed ? `Retry ${K}` : `Render ${K}`}</span><kbd>Enter</kbd></button>`;
  }
  if (el.dataset.h === h) return; el.dataset.h = h; el.innerHTML = h;
  const g = $('#rn-go'); if (g) g.onclick = go;
  const c = $('#rn-cancel'); if (c) c.onclick = () => { confirming = true; drawAct(); const k = $('#rn-keep'); k && k.focus(); };
  const k = $('#rn-keep'); if (k) k.onclick = () => { confirming = false; drawAct(); };
  const s = $('#rn-stop'); if (s) s.onclick = stop;
}
let justDone = false;
async function go() {
  if (busy || running() || !online() || blocksOf(kind).length) return; busy = true; justDone = false;
  const g = $('#rn-go'); if (g) g.setAttribute('aria-busy', 'true');
  const r = await call({op: 'start', kind}); busy = false;
  if (r.ok === false) { toast('error', 'Render not started', r.error || ''); await load(true); draw(); return; }
  Studio.refresh && Studio.refresh(true); await load(true); draw();
}
async function stop() {
  confirming = false; const r = await call({op: 'cancel'}); if (r.ok === false) toast('error', 'Not cancelled', r.error || ''); Studio.refresh && Studio.refresh(true); drawAct();
}
const fileURL = o => EK.fileURL(o.path) + '?v=' + o.mtime;
function drawRes() {
  const el = $('#rn-res'), outs = S.outputs;
  if (!outs.length) { el.innerHTML = `<div class="vs-cap">Result</div><div class="rn-empty"><b>No rendered video yet</b><span>Render a draft to watch the video. Package opens as soon as one exists.</span></div>`; el.dataset.h = ''; return; }
  const o = outs.find(x => x.name === sel) || outs[0];
  const h = `<div class="vs-cap">Result${info('Every rendered file of this video. The newest is shown. A file is only replaced when a render finishes, never half-written.', 'step-render')}</div>
  <div class="rn-res"><div class="rn-vid"><video id="rn-video" controls preload="metadata" playsinline src="${esc(fileURL(o))}" aria-label="${esc(o.kind)} video"></video></div>
  <div class="rn-side"><dl class="rn-facts"><div><dt>Version</dt><dd>${o.kind === 'final' ? 'Final' : 'Draft'}, ${esc(o.aspect)}</dd></div><div><dt>Length</dt><dd>${o.length != null ? fmt(o.length) : 'could not be read'}</dd></div><div><dt>Size</dt><dd>${esc(o.size)}</dd></div><div><dt>Rendered</dt><dd>${esc(o.at)}</dd></div></dl>
  <a class="vs-btn vs-btn--secondary rn-dl" id="rn-dl" href="${esc(fileURL(o))}" download="${esc(o.name)}" data-need-server>${ic('copy', 14)}<span>Download ${esc(o.name)}</span></a>
  ${outs.length > 1 ? `<div class="rn-others" role="radiogroup" aria-label="Rendered files">${outs.map(x => `<button type="button" class="rn-oth" role="radio" aria-checked="${x.name === o.name}" data-n="${esc(x.name)}">${x.kind === 'final' ? 'Final' : 'Draft'} ${esc(x.aspect)}</button>`).join('')}</div>` : ''}
  <p class="rn-note">Package opens now. Render a final when the draft looks right.</p></div></div>`;
  if (el.dataset.h === h) return; const v = $('#rn-video'), keep = v && !v.paused; el.dataset.h = h; el.innerHTML = h;
  el.querySelectorAll('.rn-oth').forEach(b => b.onclick = () => { sel = b.dataset.n; el.dataset.h = ''; drawRes(); });
}
function title(r) {
  if (!baseTitle) baseTitle = document.title.replace(/^\d+% · /, '');
  if (r && r.state === 'running') document.title = `${Math.round((r.progress || 0) * 100)}% · ${baseTitle}`; else if (baseTitle) document.title = baseTitle;
}
async function tick() {
  if (!alive()) return; const r = rn(), was = lastRn; lastRn = {state: r.state, kind: r.kind};
  if (r.state === 'running') { if (!patchProg()) { drawProg(); drawAct(); drawCards(); drawFmt(); } if (!was || was.state !== 'running') { drawCards(); drawFmt(); drawAct(); } return; }
  title(r);
  if (was && was.state === 'running') { justDone = r.state === 'done'; confirming = false; await load(true); if (r.state === 'done') { const n = S && S.outputs.length ? S.outputs[0].name : null; if (n) sel = n; } draw(); Studio.refresh && Studio.refresh(true); if (r.state === 'done') toast('ok', `${r.kind === 'final' ? 'Final' : 'Draft'} finished`, 'The video is on the Render page.'); return; }
  if (S && S.open) { if (!document.hidden && online()) await load(false); drawAct(); }
}
function keys(e) {
  if (!alive() || (Studio.view && Studio.view().step !== 'render') || !S || !S.open) return;
  if (e.key === 'Escape' && confirming) { e.preventDefault(); e.stopPropagation(); confirming = false; drawAct(); return; }
  const t = e.target, typing = EK.typingIn(t) || (t && t.closest && t.closest('video, [role=dialog], .vs-modal, button, a'));
  if (e.key === 'Enter' && !typing && !e.ctrlKey && !e.metaKey && !e.altKey && !document.querySelector('.vs-modal:not([hidden])')) { e.preventDefault(); e.stopPropagation(); go(); }
}
function wire(layer) {
  R = {root: layer.querySelector('#rn') || layer}; S = null; sig = ''; confirming = false; loadErr = ''; lastRn = null; justDone = false;
  const unscroll = () => { if (layer.scrollTop) layer.scrollTop = 0; }; layer.addEventListener('scroll', unscroll);
  $('#rn-closed-go').onclick = () => Studio.go('video', 'script');
  VS.init(R.root); load(true);
  const lv = () => { if (!alive() || (Studio.view && Studio.view().step !== 'render')) { title(null); document.removeEventListener('studio:view', lv); } };
  document.addEventListener('studio:view', lv); __mine.push(() => document.removeEventListener('studio:view', lv));
}
on(window, 'keydown', keys, true);
on(window, 'beforeunload', e => { if (alive() && running()) { e.preventDefault(); e.returnValue = ''; } });
if (Studio.conn) { Studio.conn.every('render', tick, 1200, 1200); Studio.conn.on(() => { if (alive() && S && S.open) { drawAct(); } }); }
Studio.renderStep = {html, wire, _state: () => S, _kind: () => kind, _sel: () => sel};
