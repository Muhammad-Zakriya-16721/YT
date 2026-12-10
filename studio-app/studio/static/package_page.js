// Package step (IA v3.1, build session 17, minimal scope). Drawn into the frame's page layer for step "package": shell.js asks Studio.packageStep.html() and calls .wire(layer).
// State lives on the server (package_api.py: sections.json "package" + package_state.json). This file draws it, saves what the user types (debounced, validated on the server) and offers Download zip,
// Copy text and Mark done. Every server call goes through Studio.guard('package', ...) (B2).
(window.__off = window.__off || {})['package'] && window.__off['package'].forEach(f => f());
const __mine = window.__off['package'] = [];
const on = (t, ev, fn, o) => { t.addEventListener(ev, fn, o); __mine.push(() => t.removeEventListener(ev, fn, o)); };
const Studio = window.Studio = window.Studio || {}, VS = window.VS, EK = window.EditorKit;
const esc = EK.esc;
const info = (t, d) => VS.infoBtn(t, d).replace('<button ', '<button data-vs-offline-ok ');
const online = () => !(Studio.conn && Studio.conn.state !== 'connected');
const ic = (n, s) => VS.icon(n, s || 16);
const NEEDS = 'Needs the server';
const plural = (n, a, b) => `${n} ${n === 1 ? a : (b || a + 's')}`;
let R = null, S = null, busy = 0, timers = {}, loadErr = '', zipInfo = null;
const alive = () => !!(R && R.root.isConnected);
const $ = s => R.root.querySelector(s);

async function call(a) {
  try {
    const r = await Promise.race([(Studio.guard ? Studio.guard('package', x => server.act(x), a) : server.act(a)), new Promise((_, rej) => setTimeout(() => rej(new Error('timeout')), 60000))]);
    if (!r || typeof r !== 'object') throw new Error('not delivered');
    Studio.ok && Studio.ok('package'); return r;
  } catch (e) { Studio.fail && Studio.fail('package'); return {ok: false, error: 'The server did not answer. Nothing was changed.', offline: true}; }
}
const save = async a => { Studio.save && Studio.save('saving'); busy++; const r = await call(a); busy--; if (r.ok === false) Studio.save && Studio.save('error', () => save(a), (r.error || '').replace(/^Not saved:\s*/i, '').slice(0, 80)); else Studio.save && Studio.save('saved'); return r; };
const toast = (kind, title, text, key) => Studio.toast && Studio.toast({kind, title, text: text || '', key});
const frameRefresh = () => { try { Studio.refresh && Studio.refresh(true); } catch (e) { /* the frame polls too */ } };

function html() {
  return `<div class="pk" id="pk" data-loading="1"><div class="pk-col col" id="pk-col">
  <div class="pk-in">
  <div class="pk-closed" id="pk-closed" hidden><h1 class="pk-h1">Package</h1><p>There is no video yet. Create one on the Script step.</p><button class="vs-btn vs-btn--secondary" id="pk-closed-go" type="button" data-vs-offline-ok>Go to Script</button></div>
  <div id="pk-body" hidden>
    <header class="pk-hd"><div><span class="vs-cap">Step 8 of 8 ${info('Title, description, chapters and credits for YouTube, five reminders you tick yourself, and one zip with everything. Done when all five are ticked, a title is saved, every credit has a licence, a final video exists and you press Mark done.', 'step-package')}</span><h1 class="pk-h1" id="pk-h1" tabindex="-1">Package</h1><p class="pk-sub">Text is suggested from the script; every field is yours to edit.</p></div>
      <button class="vs-btn vs-btn--secondary" id="pk-fill" type="button">${ic('retry', 14)}<span>Fill from script</span></button></header>
    <div class="pk-banner" id="pk-banner" role="status" hidden></div>
    <section class="pk-card" aria-labelledby="pk-t-l"><div class="pk-row"><label class="pk-l" id="pk-t-l" for="pk-title">Title</label><span class="pk-cnt vs-num" id="pk-tc" aria-live="polite"></span><button class="vs-btn vs-btn--ghost vs-btn--sm" type="button" data-copy="title" data-vs-offline-ok>${ic('copy', 14)}<span>Copy</span></button></div>
      <input class="pk-in-t" id="pk-title" type="text" maxlength="200" autocomplete="off" spellcheck="true"><p class="pk-hint" id="pk-th">Keep the main phrase in the first 60 characters.</p><p class="pk-err" id="pk-te" role="alert" hidden></p></section>
    <section class="pk-card" aria-labelledby="pk-d-l"><div class="pk-row"><label class="pk-l" id="pk-d-l" for="pk-desc">Description</label><span class="pk-cnt vs-num" id="pk-dc" aria-live="polite"></span><button class="vs-btn vs-btn--ghost vs-btn--sm" type="button" data-copy="desc" data-vs-offline-ok>${ic('copy', 14)}<span>Copy full text</span></button></div>
      <textarea class="pk-ta" id="pk-desc" rows="6" spellcheck="true"></textarea><p class="pk-hint">Chapters, sources and the credits block are added below automatically. YouTube shows only the first lines before "more".</p>
      <details class="pk-det" id="pk-prev"><summary>Description as YouTube gets it <span class="pk-sumn" id="pk-prevn"></span></summary><pre class="pk-pre" id="pk-prevt" tabindex="0"></pre></details><p class="pk-err" id="pk-de" role="alert" hidden></p></section>
    <section class="pk-card" aria-labelledby="pk-c-l"><div class="pk-row"><label class="pk-l" id="pk-c-l" for="pk-chap">Chapters ${info('One chapter per paragraph. The first is at 0:00, YouTube needs at least 3, each at least 10 seconds long. Delete the lines to publish without chapters.', 'step-package')}</label><span class="pk-cnt vs-num" id="pk-cc" aria-live="polite"></span><button class="vs-btn vs-btn--ghost vs-btn--sm" type="button" data-copy="chap" data-vs-offline-ok>${ic('copy', 14)}<span>Copy</span></button></div>
      <textarea class="pk-ta pk-mono" id="pk-chap" rows="6" spellcheck="false" placeholder="0:00 Introduction"></textarea><ul class="pk-pl" id="pk-probs"></ul><p class="pk-err" id="pk-ce" role="alert" hidden></p></section>
    <section class="pk-card" aria-labelledby="pk-g-l"><div class="pk-row"><label class="pk-l" id="pk-g-l" for="pk-tags">Tags (optional)</label></div><input class="pk-in-t" id="pk-tags" type="text" autocomplete="off" placeholder="rome, aqueducts, engineering"></section>
    <section class="pk-card" aria-labelledby="pk-cr-l"><div class="pk-row"><span class="pk-l" id="pk-cr-l">Credits and licences ${info('Every picture, clip and Library file used in the video, grouped by source and licence. These lines are added to the description automatically. A file without a licence blocks Done: give it one in the Library.', 'step-package')}</span><span class="pk-cnt vs-num" id="pk-crn"></span></div><ul class="pk-credits" id="pk-credits"></ul></section>
    <section class="pk-card" aria-labelledby="pk-ck-l"><div class="pk-row"><span class="pk-l" id="pk-ck-l">Before you upload</span><span class="pk-cnt vs-num" id="pk-ckn"></span></div><p class="pk-hint">Five reminders. The app only reminds: you decide and tick.</p><ul class="pk-ck" id="pk-ck"></ul></section>
    <section class="pk-card" aria-labelledby="pk-f-l"><div class="pk-row"><span class="pk-l" id="pk-f-l">Files</span></div><ul class="pk-files" id="pk-files"></ul>
      <div class="pk-acts"><button class="vs-btn vs-btn--primary" id="pk-zip" type="button">${ic('check', 14)}<span id="pk-zipl">Download zip</span></button><button class="vs-btn vs-btn--secondary" id="pk-copyall" type="button" data-copy="all" data-vs-offline-ok>${ic('copy', 14)}<span>Copy text</span></button></div><p class="pk-hint" id="pk-zn" role="status" aria-live="polite"></p></section>
    <details class="pk-card pk-ai" id="pk-ai"><summary>Use a chat AI for the text ${info('Copy the instructions, paste them into a chat AI together with your script, then paste its JSON answer here.', 'step-package')}</summary>
      <div class="pk-acts"><button class="vs-btn vs-btn--secondary vs-btn--sm" id="pk-instr" type="button">Copy instructions</button></div><textarea class="pk-ta pk-mono" id="pk-paste" rows="4" placeholder="Paste the AI answer (JSON) here" spellcheck="false"></textarea>
      <div class="pk-acts"><button class="vs-btn vs-btn--secondary vs-btn--sm" id="pk-apply" type="button">Apply answer</button></div><p class="pk-err" id="pk-pe" role="alert" hidden></p></details>
    <footer class="pk-done" id="pk-donebar"><div class="pk-dtx"><b id="pk-dh"></b><ul class="pk-why" id="pk-why"></ul></div><button class="vs-btn vs-btn--primary" id="pk-done" type="button"><span id="pk-donel">Mark done</span></button></footer>
  </div></div></div></div>`;
}

const fmtN = n => n.toLocaleString();
function setErr(id, msg) { const e = $(id); if (!e) return; e.textContent = msg || ''; e.hidden = !msg; }

function paint(keepFields) {
  if (!alive() || !S) return;
  const body = $('#pk-body'), closed = $('#pk-closed'); R.root.removeAttribute('data-loading');
  if (!S.open) { body.hidden = true; closed.hidden = false; return; }
  closed.hidden = true; body.hidden = false;
  const ae = document.activeElement;
  const setv = (id, v) => { const e = $(id); if (e && e !== ae && !keepFields.has(id)) e.value = v; };
  setv('#pk-title', S.title); setv('#pk-desc', S.description); setv('#pk-chap', S.chapters); setv('#pk-tags', S.tags);
  $('#pk-tc').textContent = `${$('#pk-title').value.length} / 100`; $('#pk-tc').dataset.over = $('#pk-title').value.length > 100 ? '1' : '';
  $('#pk-dc').textContent = `${fmtN(S.desc_len)} / 5,000 with credits`; $('#pk-dc').dataset.over = S.desc_len > 5000 ? '1' : '';
  $('#pk-prevt').textContent = S.desc_final || ''; $('#pk-prevn').textContent = S.desc_final ? `${fmtN(S.desc_len)} characters` : '';
  const nch = S.chapters ? S.chapters.split('\n').filter(x => x.trim()).length : 0;
  $('#pk-cc').textContent = nch ? `${plural(nch, 'chapter')}, first at ${S.chapters.split('\n')[0].split(' ')[0]}` : 'No chapters';
  $('#pk-probs').innerHTML = S.problems.filter(p => !/^title is empty/.test(p)).map(p => `<li>${ic('warn', 14)}<span>${esc(p)}</span></li>`).join('') || (nch ? '' : `<li class="pk-note"><span>${S.can_have_chapters ? 'Press Fill from script to build chapters from the paragraphs, or leave them out.' : 'Chapters need the voice clips first: timings come from the audio.'}</span></li>`);
  const cr = S.credits;
  $('#pk-crn').textContent = S.credit_total ? plural(S.credit_total, 'file') : '';
  $('#pk-credits').innerHTML = cr.length ? cr.map(g => `<li class="pk-cr${g.missing ? ' is-bad' : ''}"><span class="pk-cr__g" aria-hidden="true">${ic(g.missing ? 'blocked' : 'reviewed', 16)}</span><span class="pk-cr__t"><b>${esc(g.source)}</b> · ${plural(g.n, 'file')} · ${g.missing ? '<em>no licence</em>' : esc(g.licence)}</span>${g.missing ? '<span class="pk-cr__w">Blocks Done: give it a licence in the Library</span>' : ''}</li>`).join('')
    : `<li class="pk-note"><span>No credits needed: no pictures from a source or the Library are used yet.</span></li>`;
  $('#pk-ckn').textContent = `${S.checklist.filter(c => c.on).length} / ${S.checklist.length}`;
  const ckl = $('#pk-ck'), inputs = ckl.querySelectorAll('input[data-ck]');
  if (inputs.length === S.checklist.length) inputs.forEach((x, k) => { x.checked = !!S.checklist[k].on; });          // same five rows: update in place (a redraw would drop the focus ring and a click in flight)
  else ckl.innerHTML = S.checklist.map((c, i) => `<li><label class="pk-ckl"><input type="checkbox" data-ck="${i}"${c.on ? ' checked' : ''}><span class="pk-box" aria-hidden="true">${ic('check', 14)}</span><span>${esc(c.text)}</span></label></li>`).join('');
  const v = S.video;
  $('#pk-files').innerHTML = [
    `<li class="pk-file"><b>${v ? esc(v.name) : 'Video'}</b><span class="pk-chip" data-k="${v ? v.kind : 'none'}">${v ? (v.kind === 'final' ? 'final' : 'DRAFT') : 'not rendered yet'}</span></li>`,
    `<li class="pk-file"><b>subtitles.srt</b><span class="pk-chip" data-k="${S.srt ? 'final' : 'none'}">${S.srt ? 'included' : 'not made yet'}</span></li>`,
    `<li class="pk-file"><b>description, title, chapters, tags, rights sheet</b><span class="pk-chip" data-k="final">included</span></li>`].join('');
  const banner = $('#pk-banner'); const msg = S.reset_note; banner.hidden = !msg; banner.textContent = msg;
  const on_ = S.done, why = S.blockers;
  $('#pk-dh').textContent = on_ ? 'Package is done' : (why.length ? 'To finish this step' : 'Everything is ready');
  $('#pk-why').innerHTML = on_ ? '' : why.map(w => `<li>${esc(w)}</li>`).join('');
  const d = $('#pk-done'); $('#pk-donel').textContent = on_ ? 'Marked done. Undo' : 'Mark done'; d.dataset.state = on_ ? 'done' : '';
  const off = !online(); d.disabled = false; d.setAttribute('aria-disabled', (!on_ && (why.length || off)) ? 'true' : 'false');
  if (!on_ && why.length) d.setAttribute('data-vs-tip', why[0]); else if (off) d.setAttribute('data-vs-tip', NEEDS); else d.removeAttribute('data-vs-tip');
  $('#pk-zipl').textContent = v && v.kind === 'draft' ? 'Download draft zip' : 'Download zip';
  R.root.querySelectorAll('button:not([data-vs-offline-ok])').forEach(b => { if (b.id !== 'pk-done') { b.setAttribute('aria-disabled', off ? 'true' : 'false'); } });
}

let pendingSave = null;
function fieldsDirty() { return new Set(['#pk-title', '#pk-desc', '#pk-chap', '#pk-tags'].filter(id => $(id) && $(id)._dirty)); }
async function flush() {
  const a = {op: 'pk_save'}; const f = {title: '#pk-title', description: '#pk-desc', chapters: '#pk-chap', tags: '#pk-tags'}; let any = false;
  for (const k in f) { const e = $(f[k]); if (e._dirty) { a[k] = e.value; any = true; } }
  if (!any) return; ['#pk-title', '#pk-desc', '#pk-chap', '#pk-tags'].forEach(id => $(id)._dirty = false);
  const r = await save(a); if (!alive()) return;
  const msg = r.ok === false ? r.error : '';
  const tgt = r.ok === false ? (/chapter/i.test(msg) ? '#pk-ce' : /title/i.test(msg) ? '#pk-te' : '#pk-de') : null;
  ['#pk-te', '#pk-de', '#pk-ce'].forEach(id => setErr(id, id === tgt ? msg : ''));
  if (r.ok !== false) { S = r; paint(fieldsDirty()); frameRefresh(); } else if (r.offline) { ['#pk-title', '#pk-desc', '#pk-chap', '#pk-tags'].forEach(id => { if (a[{'#pk-title': 'title', '#pk-desc': 'description', '#pk-chap': 'chapters', '#pk-tags': 'tags'}[id]] != null) $(id)._dirty = true; }); }
}
function queueSave(id) { $(id)._dirty = true; $('#pk-tc').textContent = `${$('#pk-title').value.length} / 100`; clearTimeout(timers.s); timers.s = setTimeout(flush, 700); }

function allText() {
  if (!S) return ''; return `${$('#pk-title').value}\n\n${S.desc_final || ''}\n`;
}
const copyOf = k => k === 'title' ? [$('#pk-title').value, 'the title'] : k === 'desc' ? [S.desc_final || $('#pk-desc').value, 'the description'] : k === 'chap' ? [$('#pk-chap').value, 'the chapters'] : [allText(), 'the title and description'];
function flash(b) { b.dataset.copied = '1'; const sp = b.querySelector('span'), t = sp.textContent; sp.textContent = 'Copied'; setTimeout(() => { if (b.isConnected) { delete b.dataset.copied; sp.textContent = t; } }, 1400); }

async function load() {
  const r = await call({op: 'pk_state'}); if (!alive()) return;
  if (r.ok === false) { loadErr = r.error || 'The server did not answer.'; R.root.removeAttribute('data-loading'); $('#pk-closed').hidden = false; $('#pk-closed').querySelector('p').textContent = loadErr; return; }
  S = r; paint(fieldsDirty());
}

function wire(layer) {
  R = {root: layer.querySelector('#pk')}; if (!R.root) return; S = null;
  R.root.addEventListener('input', e => { const t = e.target; if (t.id === 'pk-title' || t.id === 'pk-desc' || t.id === 'pk-chap' || t.id === 'pk-tags') queueSave('#' + t.id); });
  R.root.addEventListener('focusout', e => { if (e.target.id && e.target.id.startsWith('pk-') && e.target._dirty) { clearTimeout(timers.s); flush(); } });
  R.root.addEventListener('change', async e => {
    const t = e.target; if (t.dataset.ck == null) return; if (!online()) { t.checked = !t.checked; toast('error', 'Not saved', NEEDS); return; }
    const r = await save({op: 'pk_check', i: +t.dataset.ck, on: t.checked}); if (!alive()) return; if (r.ok === false) { t.checked = !t.checked; toast('error', 'Not saved', r.error || ''); return; } S = r; paint(fieldsDirty()); frameRefresh();
  });
  R.root.addEventListener('click', async e => {
    const b = e.target.closest('button'); if (!b || b.getAttribute('aria-disabled') === 'true') return;
    if (b.dataset.copy) { await flush(); const [t, w] = copyOf(b.dataset.copy); if (!t.trim()) { toast('error', 'Nothing to copy', 'This field is empty.'); return; } await EK.clip(t, w, 'pk-copy'); flash(b); return; }
    if (b.id === 'pk-closed-go') { Studio.go('video', 'script'); return; }
    if (b.id === 'pk-fill') { await flush(); VS.busy(b, true); const r = await save({op: 'pk_fill'}); VS.busy(b, false); if (!alive()) return; if (r.ok === false) { toast('error', 'Not filled', r.error || ''); return; } S = r; ['#pk-title', '#pk-desc', '#pk-chap', '#pk-tags'].forEach(id => $(id)._dirty = false); ['#pk-te', '#pk-de', '#pk-ce'].forEach(id => setErr(id, '')); paint(new Set()); frameRefresh(); toast('ok', 'Filled from the script', r.chapters_n ? `${plural(r.chapters_n, 'chapter')} built from the paragraphs.` : 'No chapters: the video is too short for three, or the clips are not made yet.', 'pk-fill'); return; }
    if (b.id === 'pk-zip') { await flush(); VS.busy(b, true); $('#pk-zn').textContent = 'Making the zip…'; const r = await call({op: 'pk_zip'}); VS.busy(b, false); if (!alive()) return;
      if (r.ok === false) { $('#pk-zn').textContent = r.error || 'The zip could not be made.'; toast('error', 'No zip', r.error || ''); return; }
      const a = document.createElement('a'); a.href = EK.fileURL(r.file); a.download = r.name; document.body.appendChild(a); a.click(); a.remove();
      $('#pk-zn').textContent = `${r.name} · ${(r.bytes / 1048576).toFixed(1)} MB · ${plural(r.files.length, 'file')}${r.draft ? ' · contains a DRAFT video, not the final' : ''}${r.no_video ? ' · no video file yet' : ''}`; return; }
    if (b.id === 'pk-done') { const on_ = !S.done; VS.busy(b, true); const r = await save({op: 'pk_done', on: on_}); VS.busy(b, false); if (!alive()) return; if (r.ok === false) { toast('error', on_ ? 'Not done yet' : 'Not changed', r.error || ''); return; } S = r; paint(fieldsDirty()); frameRefresh(); toast('ok', on_ ? 'Package marked done' : 'Package reopened', '', 'pk-done'); return; }
    if (b.id === 'pk-instr') { const r = await call({op: 'pk_instructions'}); if (r.ok === false) { toast('error', 'Not copied', r.error || ''); return; } await EK.clip(r.text, 'the instructions', 'pk-copy'); return; }
    if (b.id === 'pk-apply') { const t = $('#pk-paste').value.trim(); if (!t) { setErr('#pk-pe', 'Paste the AI answer first.'); return; } VS.busy(b, true); const r = await save({op: 'pk_paste', text: t}); VS.busy(b, false); if (!alive()) return; if (r.ok === false) { setErr('#pk-pe', r.error || ''); return; } setErr('#pk-pe', ''); S = r; $('#pk-paste').value = ''; paint(new Set()); frameRefresh(); toast('ok', 'Answer applied', '', 'pk-apply'); }
  });
  R.root.addEventListener('keydown', e => { if (e.altKey && e.key === 'ArrowRight' && !EK.typingIn(e.target)) { const d = $('#pk-done'); if (d && d.getAttribute('aria-disabled') !== 'true' && !S.done) { e.preventDefault(); d.click(); } } });
  VS.init(R.root); load();
}
async function poll() { if (!alive() || document.hidden || !S || !S.open || !online() || busy || fieldsDirty().size || (document.activeElement && document.activeElement.matches && document.activeElement.matches('input,textarea'))) return; const r = await call({op: 'pk_state'}); if (alive() && r.ok !== false) { S = r; paint(fieldsDirty()); } }
if (Studio.conn) { Studio.conn.every('package', poll, 5000, 5000); Studio.conn.on(() => { if (alive() && S) paint(fieldsDirty()); }); }
on(window, 'beforeunload', () => { if (alive() && fieldsDirty().size) flush(); });
Studio.packageStep = {html, wire, _state: () => S};
