// Voices page (IA v3, build session 6; spec/voices.md, mockup V3_13a). Global tab: the voice library. Drawn into the frame's page layer through Studio.pages.voices; state lives on the server (voices_api.py).
// The New-voice drawer is the Voice step's (voice_page.js, Studio.voiceStep.openDrawer): reused, not copied. Rules: only transform/opacity animate; reduced motion skips every animation; no fake waveform (bars only while
// a sample plays); a call that does not come back as JSON is "not delivered"; disabled controls say why (R18); every write shows the honest Saving / Saved / Not saved chip (R20).
(window.__off = window.__off || {})['voices'] && window.__off['voices'].forEach(f => f());
const __mine = window.__off['voices'] = [];
const on = (t, ev, fn, o) => { t.addEventListener(ev, fn, o); __mine.push(() => t.removeEventListener(ev, fn, o)); };
const Studio = window.Studio = window.Studio || {}, VS = window.VS;
const U = () => Studio.ui;
const esc = s => String(s == null ? '' : s).replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
const fmt = s => { s = Math.max(0, Math.round(s || 0)); return Math.floor(s / 60) + ':' + String(s % 60).padStart(2, '0'); };
const plural = (n, a, b) => `${n} ${n === 1 ? a : (b || a + 's')}`;
const base = () => ((window.gradio_config && window.gradio_config.root) || location.origin).replace(/\/$/, '');
const fileURL = a => a ? `${base()}/gradio_api/file=${a.path.split('/').map(encodeURIComponent).join('/')}?v=${a.v}` : '';
const online = () => !(Studio.conn && Studio.conn.state !== 'connected');
const toast = (kind, title, text, action) => Studio.toast && Studio.toast({kind, title, text: text || '', action});
const reduced = () => VS && VS.reduced();
const anim = (el, kf, o) => { if (!el || !el.animate || reduced()) return null; return el.animate(kf, Object.assign({easing: 'cubic-bezier(.2,.8,.2,1)'}, o)); };
const NEEDS = 'Needs the server';
const info = (t, d) => VS.infoBtn(t, d).replace('<button ', '<button data-vs-offline-ok ');
const I = (n, s) => { const ic = U() && U().ICON; if (ic && !ic[n] && EXTRA[n]) ic[n] = EXTRA[n]; return ic && ic[n] ? U().xi(n, s || 14) : VS.icon(n, s || 14); };
const EXTRA = {trash: '<path d="M4 7h16M10 11v6M14 11v6M6 7l1 12a2 2 0 0 0 2 2h6a2 2 0 0 0 2-2l1-12M9 7V4h6v3"/>', edit: '<path d="M5 19l1-4 9.5-9.5a2 2 0 0 1 3 3L9 18z"/><path d="M14 7l3 3"/>', swap: '<path d="M7 7h12M15 3l4 4-4 4M17 17H5M9 13l-4 4 4 4"/>', note: '<path d="M6 4h9l3 3v13H6z"/><path d="M9 11h6M9 15h4"/>', stars: '<path d="M12 4l2.4 5 5.6.7-4.1 3.8 1.1 5.5L12 16.4 7 19l1.1-5.5L4 9.7 9.6 9z"/>'};

// ------------------------------------------------------------------ state
const autoChk = new Set();
let D = null, sel = null, det = null, detFor = null, R = null, au = null, playing = null, vJob = null, loadFail = '', q = '', lastSig = '', detBusy = false, words = null, prevSel = null;
const alive = () => !!(R && R.root.isConnected);
const $ = (s, r) => (r || (R && R.root) || document).querySelector(s), $$ = (s, r) => [...(r || (R && R.root) || document).querySelectorAll(s)];
const find = id => D && D.voices.find(v => v.id === id);
const LS = 'vs-voices-sel';
const store = {get: k => { try { return localStorage.getItem(k); } catch (e) { return null; } }, set: (k, v) => { try { localStorage.setItem(k, v); } catch (e) { /* private window */ } }};

async function call(a, o) {
  o = o || {}; const mut = o.write !== false && !['state', 'detail', 'job'].includes(a.op);
  if (mut && Studio.save) Studio.save('saving');
  try {
    const r = await Promise.race([server.act(a), new Promise((_, rej) => setTimeout(() => rej(new Error('timeout')), o.ms || 20000))]);
    if (!r || typeof r !== 'object') throw new Error('not delivered');
    Studio.ok && Studio.ok('voices'); if (mut && Studio.save) { r.ok === false ? Studio.save('error', () => call(a, o), (r.error || '').replace(/^Not saved:\s*/i, '').slice(0, 80)) : Studio.save('ok'); } return r;
  } catch (e) {
    Studio.fail && Studio.fail('voices'); if (mut && Studio.save) Studio.save('error', () => call(a, o), 'the server did not answer');
    return {ok: false, error: 'The server did not answer. Nothing was changed.', offline: true};
  }
}

// ------------------------------------------------------------------ page HTML
function html() {
  return `<div class="vsp" id="vsp"><section class="vsp-main" aria-label="Voice library"><header class="vsp-h"><div class="vsp-ht"><div class="vs-cap">Global · Voices ${info('Every voice here is shared by all videos. A voice is one clean sample of a person who agreed, plus the exact words they said in it. Narration copies the sample: that is why the words must be confirmed.', 'voices-page')}</div><h1>Voice library</h1>
    <p class="vsp-lead">Every video can use these voices. Add one with New voice, or drop a WAV file below.</p></div>
    <div class="vsp-hb"><button class="vs-btn vs-btn--ghost" id="vsp-trash" type="button" data-vs-offline-ok hidden>${I('trash')}<span>Recently deleted</span><b class="vsp-n" id="vsp-trash-n"></b></button><button class="vs-btn vs-btn--primary" id="vsp-new" type="button">${I('plus')}<span>New voice</span></button></div></header>
    <div class="vsp-bar" id="vsp-bar" hidden><label class="vs-search vsp-q" data-vs="search">${I('search')}<input id="vsp-q" type="search" placeholder="Search voices" autocomplete="off" aria-label="Search voices" data-vs-tip="Press / to search"><kbd aria-hidden="true">/</kbd></label><span class="vsp-health" id="vsp-health"></span></div>
    <div class="vsp-colw"><div class="vsp-col col" id="vsp-col" tabindex="-1"><div id="vsp-body" aria-live="polite"></div>
    <label class="vsp-drop" id="vsp-drop"><input type="file" id="vsp-file" accept="audio/wav,.wav" class="vs-sr"><b>Drop a WAV file here to import a voice</b><small>WAV only · a clean clip of 5 to 30 seconds of one person speaking · you type the exact words next</small></label></div></div></section>
    <aside class="vsp-d col" id="vsp-d" aria-label="Voice details"></aside></div>`;
}

const chip = (tone, ic, t, tip) => `<span class="vs-chip vsp-chip" data-tone="${tone}"${tip ? ` data-vs-tip="${esc(tip)}"` : ''}>${ic ? VS.icon(ic, 12) : ''}${esc(t)}</span>`;
function sub(v) { const p = []; p.push(v.default ? 'Default' : 'Not the default'); p.push(v.sample_s ? `Sample ${fmt(v.sample_s)}` : 'Sample'); p.push(v.used_in ? `used in ${plural(v.used_in, 'video')}` : 'not used yet'); return p.join(' · '); }
function rowHtml(v, k) {
  const pl = playing === v.id;
  return `<li class="vsp-row${v.id === sel ? ' is-sel' : ''}" role="option" aria-selected="${v.id === sel}" data-id="${esc(v.id)}" tabindex="${v.id === sel ? 0 : -1}" id="vsp-r${k}">
    <button class="vsp-play${pl ? ' is-on' : ''}" type="button" data-play="${esc(v.id)}" data-vs-offline-ok aria-label="${pl ? 'Pause' : 'Play'} the original sample of ${esc(v.name)}" aria-pressed="${pl}"><span class="vsp-ic vsp-ic--p">${VS.icon('play', 16)}</span><span class="vsp-ic vsp-ic--s">${VS.icon('pause', 16)}</span><span class="vsp-eq" aria-hidden="true"><i></i><i></i><i></i><i></i></span></button>
    <div class="vsp-nm"><b>${esc(v.name)}</b><small>${esc(sub(v))}</small></div>
    <div class="vsp-chips">${v.words ? '' : chip('warn', 'flagged', 'Words not confirmed', 'Narration drifts without the exact words. Open the voice and confirm them.')}${v.rights ? chip('neutral', 'check', 'Rights confirmed') : chip('warn', 'flagged', 'No rights note')}</div>
    ${v.default ? `<span class="vsp-def">${VS.icon('check', 13)}Default</span>` : `<button class="vs-btn vs-btn--ghost vs-btn--sm vsp-use" type="button" data-use="${esc(v.id)}" data-need-server>Use for new videos</button>`}
    <button class="vs-ibtn vs-ibtn--sm vsp-mn" type="button" data-menu="${esc(v.id)}" data-vs-popover="vsp-menu" aria-haspopup="menu" aria-expanded="false" aria-label="Actions for ${esc(v.name)}" data-vs-tip="Rename, notes, duplicate, delete" data-vs-offline-ok>${I('more', 16)}</button></li>`;
}
function chooserHtml(inline) {
  return `<div class="vsp-choose${inline ? ' is-inline' : ''}">${inline ? `<h2>No voices yet</h2><p>Add the voice that will narrate your videos. Use your own voice, or a person who agreed.</p>` : ''}<div class="vsp-cards"><button class="vsp-card" type="button" data-choose="rec" data-need-server>${I('mic', 22)}<b>Record</b><small>Read the words on screen into your microphone. The browser asks for permission.</small></button><button class="vsp-card" type="button" data-choose="imp" data-need-server>${I('plus', 22)}<b>Import a WAV file</b><small>A clean clip of 5 to 30 s. Other formats: convert to WAV first.</small></button></div></div>`;
}
let lastN = -1;
function paintList() {
  const body = $('#vsp-body'); if (!body) return;
  if (D && D.voices.length !== lastN) { lastN = D.voices.length; document.dispatchEvent(new CustomEvent('studio:voicecount', {detail: {n: lastN}})); }          // Home sidebar and the readiness list show the same count
  if (loadFail && !D) { body.innerHTML = `<div class="vsp-state"><b>The voices could not be loaded</b><span>${esc(loadFail)}</span><button class="vs-btn vs-btn--secondary vs-btn--sm" id="vsp-retry" type="button" data-vs-offline-ok>Try again</button></div>`; $('#vsp-retry').onclick = () => { loadFail = ''; load(); }; return; }
  if (!D) { body.innerHTML = `<ul class="vsp-list" aria-hidden="true">${[0, 1, 2].map(() => '<li class="vsp-row vsp-sk"><span></span><div><i></i><i></i></div></li>').join('')}</ul>`; return; }
  const all = D.voices, f = q.trim().toLowerCase(), vs = f ? all.filter(v => (v.name + ' ' + v.id).toLowerCase().includes(f)) : all;
  $('#vsp-bar').hidden = all.length <= 6; const tn = D.trash.length, tb = $('#vsp-trash'); tb.hidden = !tn; $('#vsp-trash-n').textContent = tn || '';
  if (!all.length) { body.innerHTML = chooserHtml(true) + (D.broken.length ? brokenHtml() : ''); $('#vsp-drop').hidden = true; return; }
  $('#vsp-drop').hidden = false;
  body.innerHTML = `<ul class="vsp-list" id="vsp-list" role="listbox" aria-label="Voices">${vs.map(rowHtml).join('') || `<li class="vsp-none">No voice matches "${esc(q)}".</li>`}</ul>` + (D.broken.length ? brokenHtml() : '');
  VS.init(body); paintHealth();
}
const brokenHtml = () => `<p class="vsp-broken">${VS.icon('flagged', 13)}<span>${D.broken.length === 1 ? 'One voice file is damaged' : D.broken.length + ' voice files are damaged'} (${esc(D.broken.join(', '))}) and is not listed. The files are untouched on disk.</span></p>`;
function paintHealth() {
  const h = $('#vsp-health'); if (!h) return; const bad = D.voices.filter(v => v.issues.length || !v.words || !v.rights), unchecked = D.voices.filter(v => !v.checked).length;
  h.innerHTML = bad.length ? `${chip('warn', 'flagged', plural(bad.length, 'voice') + ' need attention')}` : unchecked ? `<span class="vsp-hn">${plural(unchecked, 'voice')} not checked yet</span>` : chip('ok', 'check', 'All voices look healthy');
}

// ------------------------------------------------------------------ detail panel
function paintDetail() {
  const d = $('#vsp-d'); if (!d) return; document.querySelectorAll('[data-vsp-list]').forEach(e => e.remove());          // the kit moves an open select's list into its layer: drop the old one when the panel is rebuilt
  const v = sel && find(sel); if (!v) { d.innerHTML = D && D.voices.length ? '<p class="vsp-note">Select a voice to hear its sample and test a sentence.</p>' : '<p class="vsp-note">The details of a voice appear here once you have added one.</p>'; return; }
  const dd = det && detFor === sel ? det : null, off = !online(), eng = D.engine;
  const keepNotes = $('#vsp-notes') ? $('#vsp-notes').value : null, keepSent = $('#vsp-sent') ? $('#vsp-sent').value : null, ae = document.activeElement;
  const why = off ? NEEDS : !eng.ok ? eng.why : !v.words ? 'Confirm the words of this voice first.' : '';
  d.innerHTML = `<div class="vs-cap">${esc(v.name)} ${v.default ? '· default' : ''}</div><h2 class="vsp-dh">${esc(v.name)}</h2>
  <div class="vsp-player" id="vsp-pl"><button class="vsp-play vsp-play--l${playing === v.id ? ' is-on' : ''}" type="button" data-play="${esc(v.id)}" data-vs-offline-ok aria-label="${playing === v.id ? 'Pause' : 'Play'} the original sample"><span class="vsp-ic vsp-ic--p">${VS.icon('play', 18)}</span><span class="vsp-ic vsp-ic--s">${VS.icon('pause', 18)}</span></button>
    <div class="vsp-pm"><b>Original sample</b><div class="vs-progress" id="vsp-pbar" role="progressbar" aria-label="Sample position" aria-valuemin="0" aria-valuemax="100" aria-valuenow="0"><i class="vs-progress__fill" id="vsp-pfill" style="--p:0"></i></div><span class="vsp-pt vs-num" id="vsp-pt">0:00 / ${fmt(v.sample_s)}</span></div><span class="vsp-eq vsp-eq--l" id="vsp-peq" aria-hidden="true"${playing === v.id ? '' : ' hidden'}><i></i><i></i><i></i><i></i><i></i><i></i></span></div>
  <dl class="vsp-facts"><dt>Samples ${info('Today a voice is ONE clip and the exact words said in it. Several clips per voice may come later.', 'voices-samples')}</dt><dd>${v.sample_s ? `1 clip, ${fmt(v.sample_s)}` : '1 clip'} · ${v.words ? chip('ok', 'check', 'Words confirmed') : chip('warn', 'flagged', 'Words not confirmed')}</dd>
  <dt>Rights</dt><dd>${dd ? `${chip('neutral', 'check', 'Confirmed ' + esc(dd.consent_at || ''))} <span class="vsp-rn">${esc(dd.consent_note)}</span>` : '…'}</dd>
  <dt>Used in</dt><dd>${v.used_in ? `<button class="vsp-lnk" type="button" id="vsp-used" data-vs-offline-ok>${plural(v.used_in, 'video')}</button>` : 'No video yet'}</dd></dl>
  <div class="vsp-sec"><div class="vs-cap">Words in the sample ${info('The exact words the person says in the sample. The voice model continues from the sample, so a wrong word makes the narration drift. Whisper can only guess; you confirm.', 'voices-words')}</div><div id="vsp-words"></div></div>
  <div class="vsp-sec"><div class="vs-cap">Test sentence ${info('Makes this sentence with the voice, so you can compare it to the original sample. It needs the voice engine (GPU on Colab).', 'voices-test')}</div>
    <label class="vs-sr" for="vsp-sent">Test sentence</label><textarea class="vsp-ta" id="vsp-sent" rows="3" maxlength="400">${esc(keepSent != null ? keepSent : D.sentence)}</textarea>
    <div class="vsp-acts"><button class="vs-btn vs-btn--secondary" id="vsp-test" type="button" data-need-server${why ? ` disabled data-vs-tip="${esc(why)}" aria-describedby="vsp-why"` : ''}>${I('play')}<span>Make test sentence</span></button></div><div class="vsp-acts vsp-acts--cmp"><span class="vsp-cmpl">Or hear another voice say it:</span><div class="vs-select vsp-cmp" data-vs="select" id="vsp-cmpsel" data-placeholder="Pick a voice"><span class="vs-select__label">Compare with</span><button class="vs-select__btn" type="button" data-need-server${why || D.voices.length < 2 ? ' disabled' : ''}${D.voices.length < 2 ? ' data-vs-tip="Add a second voice to compare"' : why ? ` data-vs-tip="${esc(why)}"` : ''}><span class="vs-select__val">Pick a voice</span><span class="vs-select__chev" data-vs-icon="chevron"></span></button><div class="vs-list" data-vsp-list="1">${D.voices.filter(x => x.id !== v.id && x.words).map(x => `<div role="option" data-value="${esc(x.id)}" data-label="${esc(x.name)}">${esc(x.name)}</div>`).join('')}</div></div></div>
    <p class="vsp-why" id="vsp-why" ${why ? '' : 'hidden'}>${esc(why)}</p><div id="vsp-out"></div></div>
  <div class="vsp-sec"><div class="vs-cap">Sample checks ${info('The same checks the New voice drawer runs: length (5 to 30 s is VoxCPM\'s practical range), clipping, level and background noise. The result is saved per sample, so re-checking is instant.', 'voices-checks')}</div><div id="vsp-checks"></div></div>
  <div class="vsp-sec"><div class="vs-cap">Notes</div><label class="vs-sr" for="vsp-notes">Notes about this voice</label><textarea class="vsp-ta" id="vsp-notes" rows="3" maxlength="2000" placeholder="Add a note: mic, room, what it is good for">${esc(keepNotes != null ? keepNotes : (dd ? dd.notes : ''))}</textarea><span class="vsp-ns" id="vsp-ns" role="status"></span></div>
  <div class="vsp-acts"><button class="vs-btn vs-btn--secondary vs-btn--sm" id="vsp-defs" type="button" data-need-server>${I('sliders')}<span>Voice defaults (all options)</span></button>${info('Steps, voice similarity and the other settings new videos start from. Opens the settings panel on the channel default.', 'voices-defaults')}</div>`;
  VS.init(d); paintWords(); paintChecks(); paintOut(); const cs = $('#vsp-cmpsel'); if (cs) cs.addEventListener('vs:change', e => compareWith(e.detail.value));
  if (ae && ae.id && $('#' + ae.id, d) && d.contains($('#' + ae.id))) { try { $('#' + ae.id, d).focus(); } catch (e) { /* gone */ } }
}
function paintWords() {
  const w = $('#vsp-words'); if (!w) return; const v = find(sel), dd = det && detFor === sel ? det : null; if (!dd) { w.innerHTML = '<span class="vsp-note">Loading…</span>'; return; }
  if (words && words.id === sel) {
    w.innerHTML = `<label class="vs-sr" for="vsp-wt">Words in the sample</label><textarea class="vsp-ta" id="vsp-wt" rows="4" maxlength="4000" placeholder="Type exactly what is said in the sample">${esc(words.text)}</textarea>${words.guess ? `<p class="vsp-guess">${VS.icon('info', 13)}<span>This is Whisper's guess, not confirmed. Listen to the sample and fix every word.</span></p>` : ''}<p class="vsp-merr" id="vsp-werr" role="alert" hidden></p>
    <div class="vsp-acts"><button class="vs-btn vs-btn--primary vs-btn--sm" id="vsp-wok" type="button" data-need-server>Confirm words</button><button class="vs-btn vs-btn--secondary vs-btn--sm" id="vsp-wguess" type="button" data-need-server${D.engine.ok ? '' : ` disabled data-vs-tip="${esc(D.engine.why)}"`}>Suggest with Whisper</button><button class="vs-btn vs-btn--ghost vs-btn--sm" id="vsp-wx" type="button" data-vs-offline-ok>Cancel</button></div>`; $('#vsp-wt').focus(); return;
  }
  w.innerHTML = `<p class="vsp-words${dd.words ? '' : ' is-empty'}">${dd.words ? esc(dd.words) : 'No words yet.'}</p>${v.words ? '' : `<p class="vsp-merr">${VS.icon('flagged', 13)} Words not confirmed: narration drifts between paragraphs without them.</p>`}<button class="vs-btn ${v.words ? 'vs-btn--ghost' : 'vs-btn--primary'} vs-btn--sm" id="vsp-wedit" type="button" data-need-server>${I('edit')}<span>${v.words ? 'Edit words' : 'Confirm words'}</span></button>`;
}
function paintChecks() {
  const c = $('#vsp-checks'); if (!c) return; const dd = det && detFor === sel ? det : null; if (!dd) { c.innerHTML = ''; return; }
  const ck = dd.check, len = ck && ck.rows ? ck.rows.find(r => r.id === 'length') : null;
  c.innerHTML = ck ? `<div class="vsp-cks">${ck.rows.map(r => `<span class="vs-chip vsp-chip" data-tone="${r.ok ? 'ok' : 'warn'}" data-vs-tip="${esc(r.note)}">${VS.icon(r.ok ? 'check' : 'flagged', 12)}${esc(r.label)}</span>`).join('')}</div><p class="vsp-note">Checked ${esc((ck.at || '').replace('T', ' ').slice(0, 16))}. ${len && !len.ok ? 'VoxCPM works best with 5 to 30 s of clean speech.' : ''}</p><button class="vs-btn vs-btn--ghost vs-btn--sm" id="vsp-chk" type="button" data-need-server>${I('retry')}<span>Check again</span></button>`
    : `<p class="vsp-note">${chkBusy === sel ? 'Checking the sample…' : 'Not checked yet.'}</p><button class="vs-btn vs-btn--ghost vs-btn--sm" id="vsp-chk" type="button" data-need-server>Check this sample</button>`;
}
function paintOut() {
  const o = $('#vsp-out'); if (!o) return; const j = vJob; if (!j || (j.sel && j.sel !== sel)) { o.innerHTML = ''; return; }
  if (j.status === 'running') { o.innerHTML = `<div class="vsp-run" aria-busy="true"><span class="vs-working__eq vp-eq" aria-hidden="true"><i></i><i></i><i></i></span><span>${esc(j.stage || 'Making')}</span><button class="vs-btn vs-btn--ghost vs-btn--sm" id="vsp-jstop" type="button" data-need-server>Stop</button></div>`; return; }
  if (j.status === 'error') { o.innerHTML = `<p class="vsp-merr" role="alert">${esc(j.error)}</p><button class="vs-btn vs-btn--secondary vs-btn--sm" id="vsp-jretry" type="button" data-need-server>Try again</button>`; return; }
  if (j.status === 'stopped') { o.innerHTML = '<p class="vsp-note">Stopped.</p>'; return; }
  if (j.status === 'done') o.innerHTML = j.files.map((f, k) => `<div class="vsp-res"><b>${esc(j.kind === 'compare' ? (k ? 'B' : 'A') + ' · ' : '')}${esc(f.name)}</b><audio controls preload="metadata" src="${fileURL(f.url)}" data-k="${k}"></audio></div>`).join('') + (j.kind === 'compare' ? `<button class="vs-btn vs-btn--secondary vs-btn--sm" id="vsp-ab" type="button" data-vs-offline-ok>${I('play')}<span>Play A, then B</span></button>` : '');
}

// ------------------------------------------------------------------ playback (the ORIGINAL sample: instant, no GPU, works offline)
function setAu() { if (au) return; au = new Audio(); au.preload = 'none'; au.onended = () => stopPlay(); au.onpause = () => { if (!au.ended && playing) markPlay(null); }; au.onplay = () => markPlay(playing); au.onerror = () => { if (au.dataset.u) { const id = playing; stopPlay(); toast('error', 'The sample could not be played', online() ? `${(find(id) || {name: 'This voice'}).name}: the file is missing or damaged. Check it, or record the voice again.` : 'The server is not reachable and this sample was not loaded before. Play it again when the connection is back.'); } }; au.ontimeupdate = tick; }
function markPlay(id) { $$('.vsp-play').forEach(b => { const on = b.dataset.play === id; b.classList.toggle('is-on', on); b.setAttribute('aria-pressed', String(on)); if (b.classList.contains('vsp-play--l')) b.setAttribute('aria-label', (on ? 'Pause' : 'Play') + ' the original sample'); }); const e = $('#vsp-peq'); if (e) e.hidden = !(id && id === sel); }
function tick() { if (!alive() || !au || !playing || playing !== sel) return; const f = $('#vsp-pfill'), t = $('#vsp-pt'), v = find(sel); if (!f) return; const d = isFinite(au.duration) ? au.duration : (v && v.sample_s) || 0; f.style.setProperty('--p', d ? Math.min(1, au.currentTime / d) : 0); $('#vsp-pbar').setAttribute('aria-valuenow', String(Math.round(d ? 100 * au.currentTime / d : 0))); t.textContent = fmt(au.currentTime) + ' / ' + fmt(d); }
function stopPlay() { if (au) { au.pause(); } const was = playing; playing = null; markPlay(null); const f = $('#vsp-pfill'); if (f) f.style.setProperty('--p', 0); const v = find(sel), t = $('#vsp-pt'); if (t) t.textContent = '0:00 / ' + fmt(v && v.sample_s); }
function togglePlay(id) {
  const u = D && D.samples_url && D.samples_url[id]; if (!u) { toast('error', 'No sample to play', 'The sample file of this voice was not found.'); return; }
  setAu(); stopJobAudio(); if (playing === id) { if (au.paused) au.play().catch(() => { }); else au.pause(); if (!au.paused) return; stopPlay(); return; }
  if (au) au.pause(); playing = id; if (sel !== id) select(id, {quiet: true}); au.dataset.u = '1'; au.src = fileURL(u); au.currentTime = 0; markPlay(id); au.play().catch(() => { });
}
function stopJobAudio() { $$('#vsp-out audio').forEach(a => a.pause()); }

// ------------------------------------------------------------------ data
async function load(full) {
  const r = await call({op: 'state', sig: full ? '' : lastSig}, {write: false}); if (!alive()) return;
  if (r.ok === false || !r.state) { if (!D) { loadFail = r.error || 'The app did not answer.'; paintList(); } return; }
  if (r.state.same) { if (D) { const ch = D.engine.ok !== r.state.engine.ok; D.engine = r.state.engine; if (ch) paintDetail(); } return; }
  const first = !D; D = r.state; lastSig = D.sig; loadFail = '';
  if (!sel || !find(sel)) { const saved = store.get(LS); sel = find(saved) ? saved : D.voices.length ? D.voices[0].id : null; }
  paintList(); paintDetail(); if (sel) loadDetail(); if (first) anim($('#vsp-body'), [{opacity: 0, transform: 'translateY(6px)'}, {opacity: 1, transform: 'none'}], {duration: 220});
}
async function loadDetail() {
  const id = sel; if (!id) return; const r = await call({op: 'detail', id}, {write: false}); if (!alive() || id !== sel) return;
  if (r.ok === false) { det = null; detFor = null; return; } det = r.detail; detFor = id; paintWords(); paintChecks(); if (!det.check && online() && !autoChk.has(id)) { autoChk.add(id); check(false); }          // V9: a sample that was never checked is checked when it is selected (once)
   const rn = $('.vsp-facts dd:nth-of-type(2)'); if (rn) paintDetailKeep();
}
function paintDetailKeep() { const d = $('#vsp-d'); if (!d) return; const ns = $('#vsp-notes'); if (ns && det && !ns.dataset.touched) ns.value = det.notes || ''; const f = $('.vsp-facts'); if (f && det) { const dds = f.querySelectorAll('dd'); dds[1].innerHTML = `${chip('neutral', 'check', 'Confirmed ' + esc(det.consent_at || ''))} <span class="vsp-rn">${esc(det.consent_note)}</span>`; } }
function select(id, o) { o = o || {}; if (sel === id && !o.force) return; if (words && words.id !== id) words = null; if (playing && playing !== id) { /* keep playing the other voice */ } sel = id; store.set(LS, id); det = null; detFor = null; $$('.vsp-row').forEach(r => { const on = r.dataset.id === id; r.classList.toggle('is-sel', on); r.setAttribute('aria-selected', String(on)); r.tabIndex = on ? 0 : -1; }); paintDetail(); loadDetail(); const row = $(`.vsp-row[data-id="${CSS.escape(id)}"]`); if (row && !o.quiet) row.scrollIntoView({block: 'nearest'}); }

// ------------------------------------------------------------------ dialogs (own, no native dialogs)
function dialog(o) {
  const prev = document.activeElement, d = document.createElement('div'); d.className = 'vp-confirm vsp-dlg'; d.setAttribute('role', 'dialog'); d.setAttribute('aria-modal', 'true'); d.setAttribute('aria-label', o.title);
  d.innerHTML = `<div class="vp-confirm__b"><h3>${esc(o.title)}</h3>${o.body ? `<p>${o.body}</p>` : ''}${o.input != null ? `<label class="vs-sr" for="vsp-di">${esc(o.title)}</label><input class="vsp-in" id="vsp-di" type="text" maxlength="60" value="${esc(o.input)}" autocomplete="off">` : ''}${o.choices ? `<div class="vsp-ch" role="radiogroup" aria-label="Choose">${o.choices.map((c, i) => `<label class="vs-check"><input type="radio" name="vsp-c" value="${esc(c.id)}"${i === 0 ? ' checked' : ''}><span class="vs-check__box"></span><span>${esc(c.name)}</span></label>`).join('')}</div>` : ''}<p class="vp-merr" id="vsp-de" role="alert" hidden></p>
    <div class="vp-confirm__f"><button class="vs-btn vs-btn--ghost" type="button" data-x data-vs-offline-ok>Cancel</button><button class="vs-btn ${o.danger ? 'vs-btn--secondary vsp-danger' : 'vs-btn--primary'}" type="button" data-ok data-need-server>${esc(o.ok)}</button></div></div>`;
  const close = () => { d.remove(); document.removeEventListener('keydown', key, true); if (prev && prev.focus && prev.isConnected) prev.focus(); };
  const err = t => { const e = $('#vsp-de', d); e.hidden = !t; e.textContent = t || ''; };
  const submit = async () => { const val = o.input != null ? $('#vsp-di', d).value : o.choices ? ($('input:checked', d) || {}).value : null; const b = $('[data-ok]', d); b.disabled = true; b.setAttribute('aria-busy', 'true'); const r = await o.onok(val); b.disabled = false; b.removeAttribute('aria-busy'); if (r && r.error) { err(r.error); return; } close(); };
  const key = e => { if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); close(); } else if (e.key === 'Enter' && e.target.tagName === 'INPUT' && e.target.type === 'text') { e.preventDefault(); submit(); } else if (e.key === 'Tab') { const f = $$('button,input', d).filter(x => !x.disabled); const a = document.activeElement; if (e.shiftKey && a === f[0]) { e.preventDefault(); f[f.length - 1].focus(); } else if (!e.shiftKey && a === f[f.length - 1]) { e.preventDefault(); f[0].focus(); } } };
  document.addEventListener('keydown', key, true); document.body.appendChild(d); VS.init(d); $('[data-x]', d).onclick = close; $('[data-ok]', d).onclick = submit; d.addEventListener('click', e => { if (e.target === d) close(); });
  anim(d, [{opacity: 0}, {opacity: 1}], {duration: 150}); anim($('.vp-confirm__b', d), [{transform: 'translateY(8px) scale(.98)'}, {transform: 'none'}], {duration: 200}); setTimeout(() => { const i = $('#vsp-di', d); if (i) { i.focus(); i.select(); } else ($('input:checked', d) || $('[data-x]', d)).focus(); }, 30);
  return {close, err};
}
function chooser() {
  if (!online()) return; const prev = document.activeElement;
  const d = document.createElement('div'); d.className = 'vp-confirm vsp-dlg'; d.setAttribute('role', 'dialog'); d.setAttribute('aria-modal', 'true'); d.setAttribute('aria-label', 'New voice');
  d.innerHTML = `<div class="vp-confirm__b vsp-chb"><h3>New voice</h3><p>How do you want to add it?</p>${chooserHtml(false)}<div class="vp-confirm__f"><button class="vs-btn vs-btn--ghost" type="button" data-x data-vs-offline-ok>Cancel</button></div></div>`;
  const close = () => { d.remove(); document.removeEventListener('keydown', key, true); };
  const key = e => { if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); close(); if (prev && prev.focus) prev.focus(); } else if (e.key === 'Tab') { const f = $$('button', d); const a = document.activeElement; if (e.shiftKey && a === f[0]) { e.preventDefault(); f[f.length - 1].focus(); } else if (!e.shiftKey && a === f[f.length - 1]) { e.preventDefault(); f[0].focus(); } } };
  document.addEventListener('keydown', key, true); document.body.appendChild(d); $('[data-x]', d).onclick = () => { close(); prev && prev.focus && prev.focus(); }; d.addEventListener('click', e => { if (e.target === d) { close(); prev && prev.focus && prev.focus(); } });
  $$('[data-choose]', d).forEach(b => b.onclick = () => { close(); openNew(b.dataset.choose, null, prev); }); anim(d, [{opacity: 0}, {opacity: 1}], {duration: 150}); anim($('.vp-confirm__b', d), [{transform: 'translateY(8px) scale(.98)'}, {transform: 'none'}], {duration: 200}); setTimeout(() => $('[data-choose]', d).focus(), 30);
}
function openNew(source, file, prev) {
  const dr = Studio.voiceStep && Studio.voiceStep.openDrawer; if (!dr) { toast('error', 'The new-voice panel is not ready', 'Reload the page and try again.'); return; }
  dr({source, file, hideUse: true, prev, onSaved: r => { if (r && r.id) { sel = r.id; store.set(LS, r.id); } load(true); } });
}

// ------------------------------------------------------------------ actions
async function setDefault(id) {
  if (!online()) return; const r = await call({op: 'default', id}); if (r.ok === false) { toast('error', 'Not changed', r.error); return; } D = r.state; lastSig = D.sig; paintList(); paintDetail(); loadDetail(); toast('ok', 'Default voice set', `${(find(id) || {}).name} is used for new videos. Existing videos keep their voice.`);
}
function renameDlg(id) { const v = find(id); const dl = dialog({title: 'Rename voice', body: 'Only the display name changes. The voice keeps its id and folder, so no video can lose it.', input: v.name, ok: 'Rename', onok: async val => { val = (val || '').trim(); if (!val) return {error: 'A voice needs a name.'}; const r = await call({op: 'rename', id, name: val}); if (r.ok === false) return {error: r.error}; D = r.state; lastSig = D.sig; paintList(); paintDetail(); loadDetail(); } }); }
async function dup(id) { const r = await call({op: 'duplicate', id}); if (r.ok === false) { toast('error', 'Not copied', r.error); return; } D = r.state; lastSig = D.sig; sel = r.id; store.set(LS, r.id); det = null; detFor = null; paintList(); paintDetail(); loadDetail(); toast('ok', 'Voice copied', r.toast.text.replace(/^Copied as /, '')); }
async function doDelete(id, newDefault) {
  const v = find(id), r = await call({op: 'delete', id, new_default: newDefault}); if (r.ok === false) { if (r.code === 'need_default') { dialog({title: 'Which voice is the default now?', body: `${esc(v.name)} is the voice for new videos. Pick the voice that takes over.`, choices: r.choices, ok: 'Delete and switch', danger: true, onok: async nd => { await doDelete(id, nd); } }); return; } toast('error', 'Not deleted', r.error); return; }
  D = r.state; lastSig = D.sig; if (sel === id) { sel = D.voices[0] ? D.voices[0].id : null; det = null; detFor = null; } if (playing === id) stopPlay(); paintList(); paintDetail(); loadDetail();
  toast('ok', `${v.name} deleted`, `Moved to the Recently deleted folder on Drive (voices/_trash).${r.used_in ? ` ${plural(r.used_in, 'video')} used it and cannot make new clips with it until you restore it.` : ''}`, {label: 'Undo', fn: () => undoDelete(r.folder)});
}
async function deleteDlg(id) {
  if (!(det && detFor === id)) { const r = await call({op: 'detail', id}, {write: false}); if (r.ok !== false) { det = r.detail; detFor = id; } }
  const v = find(id), d = det && detFor === id ? det : null;
  dialog({title: `Delete ${v.name}?`, body: `${v.used_in ? `<b>${plural(v.used_in, 'video')} ${v.used_in === 1 ? 'uses' : 'use'} this voice${d && d.videos.length ? ': ' + esc(d.videos.slice(0, 3).map(x => x.title).join(', ')) + (d.videos.length > 3 ? '…' : '') : ''}.</b> They keep their clips but cannot make new ones with it. ` : ''}The voice folder is moved to the Recently deleted folder on Drive (<code>voices/_trash</code>), not erased. You can undo it.`, ok: 'Delete', danger: true, onok: async () => { await doDelete(id); } });
}
async function undoDelete(folder) { const r = await call({op: 'undo', folder}); if (r.ok === false) { toast('error', 'Not restored', r.error); return; } D = r.state; lastSig = D.sig; sel = r.id; paintList(); paintDetail(); loadDetail(); toast('ok', 'Voice restored', r.toast.text); }
function trashDlg() {
  const items = D.trash; if (!items.length) return;
  const dl = dialog({title: 'Recently deleted', body: `These voices are in the Recently deleted folder on Drive (<code>voices/_trash</code>). Restore puts one back. The app never erases them; empty that folder on Drive yourself if you want the space.`, choices: items.map(i => ({id: i.folder, name: `${i.name}${i.deleted_at ? ' · deleted ' + i.deleted_at.replace('T', ' ').slice(0, 16) : ''}`})), ok: 'Restore', onok: async f => { const r = await call({op: 'undo', folder: f}); if (r.ok === false) return {error: r.error}; D = r.state; lastSig = D.sig; sel = r.id; paintList(); paintDetail(); loadDetail(); toast('ok', 'Voice restored', r.toast.text); } });
}
let chkBusy = null;
async function check(force) { const id = sel; chkBusy = id; paintChecks(); const b = $('#vsp-chk'); if (b) { b.disabled = true; b.setAttribute('aria-busy', 'true'); } const r = await call({op: 'check', id, force}, {write: false, ms: 60000}); if (chkBusy === id) chkBusy = null; if (id !== sel) return; if (r.ok === false) { toast('error', 'Not checked', r.error); } else if (det) { det.check = r.check; const row = find(id); if (row) { row.checked = true; row.issues = r.check.issues.slice(0, 3); } paintHealth(); } paintChecks(); }
async function confirmWords() { const t = $('#vsp-wt').value; if (!t.trim()) { const e = $('#vsp-werr'); e.hidden = false; e.textContent = 'Type the exact words spoken in the sample first.'; return; } const b = $('#vsp-wok'); b.disabled = true; const r = await call({op: 'confirm_words', id: sel, text: t}); if (r.ok === false) { b.disabled = false; const e = $('#vsp-werr'); e.hidden = false; e.textContent = r.error; return; } D = r.state; lastSig = D.sig; words = null; paintList(); paintDetail(); loadDetail(); toast('ok', 'Words confirmed', 'The voice can narrate videos now.'); }
async function guessWords() { const b = $('#vsp-wguess'); b.disabled = true; b.setAttribute('aria-busy', 'true'); const r = await call({op: 'suggest_words', id: sel}, {write: false, ms: 90000}); if (!alive()) return; if (r.ok === false) { words.err = r.error; paintWords(); const e = $('#vsp-werr'); if (e) { e.hidden = false; e.textContent = r.error; } return; } words = {id: sel, text: r.guess, guess: true}; paintWords(); }
async function runTest(kind, other) {
  const id = sel, text = $('#vsp-sent').value.trim(); if (!text) { vJob = {status: 'error', error: 'Type a sentence first.', sel: id, kind}; paintOut(); return; }
  if (playing) stopPlay(); vJob = {status: 'running', stage: 'Starting', sel: id, kind, other}; paintOut();
  const r = await call(kind === 'compare' ? {op: 'compare', a: id, b: other, text} : {op: 'test', id, text}, {write: false}); if (r.ok === false) { vJob = {status: 'error', error: r.error, sel: id, kind, other}; paintOut(); return; }
  vJob.job = r.job; pollJob();
}
async function pollJob(stop) { const j = vJob; if (!j || !j.job) return; const r = await call({op: 'job', job: j.job, stop: !!stop}, {write: false}); if (!alive() || vJob !== j) return; if (r.ok === false) { vJob = Object.assign({}, j, {status: 'error', error: r.error}); paintOut(); return; } Object.assign(j, r.j, {sel: j.sel}); paintOut(); if (j.status === 'running') setTimeout(() => pollJob(), 700); else if (j.status === 'done') { const o = $('#vsp-out'); anim(o, [{opacity: 0, transform: 'translateY(4px)'}, {opacity: 1, transform: 'none'}], {duration: 200}); } }
function compareWith(other) { if (other) runTest('compare', other); }
function playAB() { const as = $$('#vsp-out audio'); if (as.length < 2) return; if (playing) stopPlay(); as.forEach(a => { a.pause(); a.currentTime = 0; }); as[0].onended = () => as[1].play().catch(() => { }); as[0].play().catch(() => { }); }
let nsT = null;
function notesInput(e) { const ta = e.target; ta.dataset.touched = '1'; const ns = $('#vsp-ns'); ns.textContent = 'Not saved yet'; ns.dataset.k = 'dirty'; clearTimeout(nsT); nsT = setTimeout(() => saveNotes(ta.value), 700); }
async function saveNotes(v) { const id = sel; const ns = $('#vsp-ns'); if (ns) { ns.textContent = 'Saving…'; ns.dataset.k = 'run'; } const r = await call({op: 'notes', id, notes: v}); if (!alive()) return; const n = $('#vsp-ns'); if (!n) return; if (r.ok === false) { n.textContent = 'Not saved: ' + r.error; n.dataset.k = 'bad'; return; } n.textContent = 'Saved'; n.dataset.k = 'ok'; if (det && detFor === id) det.notes = v; }

// ------------------------------------------------------------------ menu, keys, drop
function menuEl() {
  let m = document.getElementById('vsp-menu');
  if (!m) { m = document.createElement('div'); m.id = 'vsp-menu'; m.className = 'vs-pop vsp-menu'; m.setAttribute('role', 'menu'); m.setAttribute('aria-label', 'Voice actions'); m.setAttribute('data-align', 'end'); m.hidden = true; document.body.appendChild(m);
    m.addEventListener('click', e => { const b = e.target.closest('button'); if (!b || b.disabled) return; const id = m.dataset.id, t = m._t; if (t) t.click(); setTimeout(() => { if (b.dataset.act === 'rename') renameDlg(id); else if (b.dataset.act === 'notes') { select(id); setTimeout(() => { const n = $('#vsp-notes'); n && n.focus(); }, 60); } else if (b.dataset.act === 'dup') dup(id); else if (b.dataset.act === 'del') deleteDlg(id); else if (b.dataset.act === 'def') setDefault(id); else if (b.dataset.act === 'copy') { try { navigator.clipboard.writeText(id).then(() => toast('ok', 'Voice id copied', id)); } catch (x) { toast('info', 'Voice id', id); } } }, 30); }); }
  return m;
}
function prepMenu(b) { const m = menuEl(); if (m.hasAttribute('data-open')) return; const v = find(b.dataset.menu); if (!v) return; m.dataset.id = v.id; m._t = b;
  m.innerHTML = `<button type="button" role="menuitem" data-act="rename" data-need-server>${I('edit', 16)}<span>Rename</span></button><button type="button" role="menuitem" data-act="notes" data-vs-offline-ok>${I('note', 16)}<span>Notes</span></button><button type="button" role="menuitem" data-act="dup" data-need-server>${VS.icon('copy', 16)}<span>Duplicate</span></button>${v.default ? '' : `<button type="button" role="menuitem" data-act="def" data-need-server>${VS.icon('check', 16)}<span>Use for new videos</span></button>`}<button type="button" role="menuitem" data-act="copy" data-vs-offline-ok>${VS.icon('copy', 16)}<span>Copy voice id</span></button><hr><button type="button" role="menuitem" data-act="del" data-need-server class="vsp-mdel">${I('trash', 16)}<span>Delete…</span><kbd>Del</kbd></button>`; if (!online()) $$('[data-need-server]', m).forEach(x => { x.disabled = true; x.setAttribute('data-vs-tip', NEEDS); }); }
const HELP_KEYS = [['Up / Down', 'Voices: select'], ['Space', 'Voices: play or pause the sample'], ['Enter', 'Voices: open the details'], ['N', 'Voices: new voice'], ['D', 'Voices: use for new videos'], ['Delete', 'Voices: delete (with undo)'], ['/', 'Voices: search']];
function mountHelp() { const dl = document.querySelector('#help-dlg .sh-rows'); if (!dl || dl.querySelector('[data-vsp-key]')) return; HELP_KEYS.forEach(([k, d]) => { const r = document.createElement('div'); r.dataset.vspKey = '1'; r.innerHTML = `<dt>${esc(k)}</dt><dd>${esc(d)}</dd>`; dl.appendChild(r); }); }
function unmountHelp() { document.querySelectorAll('#help-dlg [data-vsp-key]').forEach(e => e.remove()); }
function keys(e) {
  if (!alive() || !(Studio.view && Studio.view().page === 'voices') || document.querySelector('.vp-drawer,.vp-confirm,.vs-modal[open]')) return; const t = e.target;
  if (t && t.closest && t.closest('input,textarea,select,[contenteditable=true]')) { if (e.key === 'Escape' && t.id === 'vsp-q') { t.value = ''; q = ''; paintList(); } return; }
  if (e.ctrlKey || e.metaKey || e.altKey || !D) return; const k = e.key, hit = f => { e.preventDefault(); e.stopPropagation(); f(); };
  const list = D.voices.filter(v => !q.trim() || (v.name + ' ' + v.id).toLowerCase().includes(q.trim().toLowerCase())), i = list.findIndex(v => v.id === sel);
  if (k === 'ArrowDown' && !(t && t.closest('[role=menuitem],[role=option][data-value]'))) hit(() => { const n = list[Math.min(list.length - 1, i + 1)]; n && (select(n.id), focusRow(n.id)); });
  else if (k === 'ArrowUp' && !(t && t.closest('[role=menuitem]'))) hit(() => { const n = list[Math.max(0, i - 1)]; n && (select(n.id), focusRow(n.id)); });
  else if ((k === ' ' || k === 'Spacebar') && sel && !(t && t.closest('button,a,[role=option][data-value]'))) hit(() => togglePlay(sel));
  else if (k === ' ' && sel && t && t.closest('.vsp-row') && !t.closest('button')) hit(() => togglePlay(sel));
  else if (k === 'Enter' && t && t.closest('.vsp-row') && !t.closest('button')) hit(() => { const x = $('#vsp-sent') || $('#vsp-d'); x && x.focus(); });
  else if (k.toLowerCase() === 'n') hit(() => online() && chooser()); else if (k === '/') hit(() => { const x = $('#vsp-q'); if (x && !$('#vsp-bar').hidden) x.focus(); });
  else if (k.toLowerCase() === 'd' && sel && online()) hit(() => { const v = find(sel); if (v && !v.default) setDefault(sel); });
  else if ((k === 'Delete') && sel && online()) hit(() => deleteDlg(sel));
}
function focusRow(id) { const r = $(`.vsp-row[data-id="${CSS.escape(id)}"]`); if (r) r.focus({preventScroll: false}); }
function dropped(files) { const f = files && files[0]; if (!f) return; if (!online()) { toast('info', NEEDS, 'Reconnect to import a voice.'); return; } if (!/\.wav$/i.test(f.name) && f.type !== 'audio/wav' && f.type !== 'audio/x-wav') { toast('error', 'Only WAV files can be imported', `${f.name} is not a WAV file. Convert it to WAV first.`); return; } openNew('imp', f); }

// ------------------------------------------------------------------ wire
function wire(layer) {
  document.querySelectorAll('.vsp-dlg').forEach(e => e.remove());
  if (layer._vspOff) layer._vspOff.forEach(f => f()); const offs = layer._vspOff = []; const lon = (t, fn) => { layer.addEventListener(t, fn); offs.push(() => layer.removeEventListener(t, fn)); };          // the layer element is reused: never stack listeners
  R = {root: layer}; D = null; det = null; detFor = null; words = null; lastSig = ''; vJob = null; loadFail = ''; q = ''; prevSel = null; if (au) { au.pause(); } playing = null;
  paintList(); paintDetail(); VS.init(layer);
  $('#vsp-new').onclick = () => chooser(); $('#vsp-trash').onclick = () => trashDlg();
  $('#vsp-q').oninput = e => { q = e.target.value; paintList(); };
  const file = $('#vsp-file'); file.onchange = () => { dropped(file.files); file.value = ''; };
  const drop = $('#vsp-drop'); drop.ondragover = e => { e.preventDefault(); drop.classList.add('over'); }; drop.ondragleave = () => drop.classList.remove('over'); drop.ondrop = e => { e.preventDefault(); e.stopPropagation(); drop.classList.remove('over'); dropped(e.dataTransfer.files); };
  let dd = 0; layer.ondragenter = e => { if ([...(e.dataTransfer.types || [])].includes('Files')) { dd++; layer.classList.add('is-drag'); } }; layer.ondragleave = () => { dd = Math.max(0, dd - 1); if (!dd) layer.classList.remove('is-drag'); };
  layer.ondragover = e => { if ([...(e.dataTransfer.types || [])].includes('Files')) e.preventDefault(); }; layer.ondrop = e => { dd = 0; layer.classList.remove('is-drag'); if (e.dataTransfer.files[0]) { e.preventDefault(); dropped(e.dataTransfer.files); } };
  lon('pointerdown', e => { const b = e.target.closest('[data-menu]'); if (b) prepMenu(b); }); lon('focusin', e => { const b = e.target.closest && e.target.closest('[data-menu]'); if (b) prepMenu(b); });
  lon('click', e => {
    const t = e.target; let b;
    if ((b = t.closest('[data-play]'))) { e.stopPropagation(); togglePlay(b.dataset.play); return; }
    if ((b = t.closest('[data-use]'))) { e.stopPropagation(); setDefault(b.dataset.use); return; }
    if (t.closest('[data-menu]')) { prepMenu(t.closest('[data-menu]')); return; }
    if ((b = t.closest('[data-choose]'))) { openNew(b.dataset.choose); return; }
    if ((b = t.closest('.vsp-row'))) { select(b.dataset.id); return; }
    if (t.closest('#vsp-used')) { const dd = t.closest('dd'); let u = $('.vsp-vids', dd); if (u) { u.remove(); return; } if (!det || !det.videos.length) return; u = document.createElement('ul'); u.className = 'vsp-vids'; u.innerHTML = det.videos.map(v => `<li>${esc(v.title)}</li>`).join(''); dd.appendChild(u); anim(u, [{opacity: 0, transform: 'translateY(-4px)'}, {opacity: 1, transform: 'none'}], {duration: 160}); return; }
    if (t.closest('#vsp-chk')) { check(!!(det && det.check)); return; } if (t.closest('#vsp-wedit')) { words = {id: sel, text: det ? det.words : ''}; paintWords(); return; } if (t.closest('#vsp-wx')) { words = null; paintWords(); return; }
    if (t.closest('#vsp-wok')) { confirmWords(); return; } if (t.closest('#vsp-wguess')) { guessWords(); return; } if (t.closest('#vsp-test') || t.closest('#vsp-jretry')) { runTest('test'); return; }
    if (t.closest('#vsp-jstop')) { pollJob(true); return; } if (t.closest('#vsp-ab')) { playAB(); return; }
    if (t.closest('#vsp-defs')) { Studio.openInspector && Studio.openInspector('voice', {defaults: true}, {opener: t.closest('#vsp-defs')}); return; }
  });
  lon('input', e => { if (e.target.id === 'vsp-notes') notesInput(e); });
  lon('focusout', e => { if (e.target.id === 'vsp-notes' && e.target.dataset.touched) { clearTimeout(nsT); saveNotes(e.target.value); e.target.dataset.touched = ''; } });
  mountHelp(); const lv = () => { if (!alive() || (Studio.view && Studio.view().page !== 'voices')) { unmountHelp(); if (au) au.pause(); playing = null; document.querySelectorAll('.vsp-dlg,[data-vsp-list]').forEach(e => e.remove()); document.removeEventListener('studio:view', lv); } }; document.addEventListener('studio:view', lv);
  load(true);
}
on(window, 'keydown', keys, true);
on(document, 'studio:voices', () => { if (alive()) load(true); });
if (Studio.conn) { Studio.conn.every('voices', () => { if (alive() && D) load(); }, 4000, 4000); Studio.conn.on(() => { if (!alive()) return; if (D) { paintDetail(); $$('[data-need-server]').forEach(() => { }); } if (online()) load(true); }); }
Studio.pages = Studio.pages || {}; Studio.pages.voices = {html, wire, _state: () => D, _au: () => au};
Studio.addCommands && Studio.addCommands('voices', () => { const out = []; if (!alive() || !D || Studio.view().page !== 'voices') return out; const off = !online(); out.push({label: 'New voice…', hint: 'Voices · N', ok: !off, why: NEEDS, run: () => chooser()}); if (sel) { const v = find(sel); out.push({label: 'Use selected voice for new videos', hint: 'Voices · D', ok: !off && !!v && !v.default, why: off ? NEEDS : 'It is already the default', run: () => setDefault(sel)}); } return out; });
