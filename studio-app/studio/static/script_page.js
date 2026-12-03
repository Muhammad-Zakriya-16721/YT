// Script page: the first page built only from the VS kit (window.VS, static/vs/ui.js). One gr.HTML; state lives on the server (script_api); this file draws it and calls server.act.
// Rules: transform/opacity animate; every animation is skipped under prefers-reduced-motion (VS.reduced()); errors appear in the page; nothing depends on server push (1 s poll).
const root = element.querySelector('#sp-root') || element;
const VS = window.VS;
const $ = (s, e = root) => e.querySelector(s), $d = id => document.getElementById(id), $$ = (s, e = root) => [...e.querySelectorAll(s)];
const esc = s => String(s == null ? '' : s).replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
const base = () => ((window.gradio_config && window.gradio_config.root) || location.origin).replace(/\/$/, '');
const fmt = s => { s = Math.max(0, Math.round(s)); return Math.floor(s / 60) + ':' + String(s % 60).padStart(2, '0'); };
const rough = s => s < 90 ? '~' + (Math.round(s * 10) / 10) + ' s' : s < 3600 ? '~' + fmt(s) : '~' + Math.round(s / 60) + ' min';
const reduced = () => VS && VS.reduced();
const PAUSE = /\[\s*pause[^\]]*\]/gi;
const GLYPH = {'no audio': ['neutral', 'unreviewed'], queued: ['neutral', 'minus'], generating: ['info', 'working'], 'to hear': ['clay', 'needs'], heard: ['ok', 'reviewed'], redo: ['warn', 'flagged'], stale: ['warn', 'stale'], failed: ['bad', 'blocked']};
const WORD = {'no audio': 'no audio', queued: 'queued', generating: 'making', 'to hear': 'to hear', heard: 'heard', redo: 'redo', stale: 'stale', failed: 'failed'};
let createBuilt = false, S = null, sel = 0, built = null, dirty = false, saveT = 0, saving = 0, runMax = 0, prevStatus = {}, playing = false, createState = {channel: null, text: '', busy: false};
const audio = new Audio(); audio.preload = 'auto';

function chip(st, glyphOnly) { const [tone, g] = GLYPH[st] || ['neutral', null]; const ic = g === 'working' ? '<span class="vs-working__eq sp-eq" aria-hidden="true"><i></i><i></i><i></i></span>' : g ? VS.icon(g, 13) : ''; const w = WORD[st] || st; return glyphOnly ? `<span class="vs-chip sp-chip-g" data-tone="${tone}" data-st="${st}" role="img" aria-label="${w}" title="${w}">${ic}</span>` : `<span class="vs-chip" data-tone="${tone}" data-st="${st}">${ic}${w}</span>`; }
function anim(el, kf, o) { if (!el || reduced() || !el.animate) return null; return el.animate(kf, Object.assign({duration: 300, easing: 'cubic-bezier(.2,.8,.2,1)', fill: 'backwards'}, o || {})); }
const liveToasts = [], seen = {};
function toast(kind, text, title) {
  const key = kind + '|' + (title || '') + '|' + text, now = Date.now(); if (seen[key] && now - seen[key] < 4000) return; seen[key] = now;
  const n = VS.toast({tone: kind === 'error' ? 'bad' : kind, title: title || text, body: title ? text : '', timeout: kind === 'error' ? 8000 : 5000});
  liveToasts.push(n); while (liveToasts.length > 3) { const o = liveToasts.shift(); try { o.dismiss(); } catch (e) { } }
}
async function call(a, btn, quiet) {
  if (btn) VS.busy(btn, true);
  try { const r = await server.act(a); if (r && r.toast) toast(r.toast.kind, r.toast.text); if (r && r.ok === false && r.error && !quiet) toast('error', r.error); if (r && r.state) apply(r.state); if (r && r.ok && a.op === 'create') { const b = document.querySelector('#btn-reload'); if (b) b.click(); } return r || {}; }
  catch (e) { toast('error', 'The app did not answer. ' + e); return {ok: false}; }
  finally { if (btn) VS.busy(btn, false); }
}
// ---------------------------------------------------------------- text area with [pause] highlighting and auto-grow (one component, two uses)
function hlArea(wrap, o) {
  wrap.classList.add('sp-hl');
  wrap.innerHTML = `<div class="sp-hl__mirror" aria-hidden="true"></div><textarea class="sp-hl__ta" spellcheck="true" ${o.label ? `aria-label="${esc(o.label)}"` : ''} placeholder="${esc(o.placeholder || '')}"></textarea>`;
  const ta = $('textarea', wrap), mi = $('.sp-hl__mirror', wrap);
  const draw = () => { mi.innerHTML = esc(ta.value).replace(PAUSE, m => `<mark>${m}</mark>`) + (ta.value.endsWith('\n') ? ' ' : ''); };
  ta.addEventListener('input', draw);
  return {ta, draw, set(v) { ta.value = v; draw(); }};
}
// ---------------------------------------------------------------- create view (no video open)
function selectHTML(id, label, opts, val, ph) {
  return `<div class="vs-select" data-vs="select" id="${id}" data-placeholder="${esc(ph || 'Choose')}"><span class="vs-select__label">${esc(label)}</span>
    <button class="vs-select__btn" type="button"><span class="vs-select__val"></span><span class="vs-select__chev" data-vs-icon="chevron"></span></button>
    <div class="vs-list">${opts.map(o => `<div role="option" data-value="${esc(o.v)}"${o.v === val ? ' data-selected' : ''}${o.label ? ` data-label="${esc(o.label)}"` : ''}>${o.html}</div>`).join('')}</div></div>`;
}
function buildCreate() {
  const chans = S.channels.map(c => ({v: c.name, html: esc(c.name) + `<small>next number ${c.next}</small>`, label: c.name}));
  chans.push({v: '__new', html: '+ New channel…', label: 'New channel'});
  const voices = [{v: '', html: 'No voice (set later)', label: 'No voice yet'}].concat(S.voices.map(v => ({v: v.id, label: v.id, html: esc(v.id) + `<small>${v.consent ? 'consent noted' : 'no consent note'} · ${v.ready ? 'words confirmed' : 'needs transcript'}</small>`})));
  const first = S.channels.length ? S.channels[0].name : '__new';
  $('#sp-create').innerHTML = `<div class="sp-cr">
    <div class="sp-cr__side"><div class="vs-cap">New video</div><h1 class="sp-h1">Start with the script</h1><p class="sp-note">Paste it as plain text. A blank line starts a new paragraph, and <code>[pause 1.5]</code> adds silence.</p>
      <div class="sp-fields">
        ${selectHTML('sp-ch', 'Channel', chans, first, 'Choose a channel')}
        <div class="vs-field" id="sp-chnew" hidden><input class="vs-field__ctl" id="sp-chnew-in" placeholder=" " autocomplete="off" aria-describedby="sp-chnew-h"><label class="vs-field__label" for="sp-chnew-in">New channel name</label><i class="vs-field__line"></i></div><div class="vs-help" id="sp-chnew-h" hidden></div>
        <div class="sp-num"><span class="vs-cap">Number</span><div class="vs-stepper" data-vs="stepper"><button class="vs-stepper__b" data-dir="-1" aria-label="Previous number"><span data-vs-icon="minus" data-size="14"></span></button><input type="number" id="sp-no" value="${(S.channels[0] || {next: 1}).next}" min="1" max="999" aria-label="Episode number"><button class="vs-stepper__b" data-dir="1" aria-label="Next number"><span data-vs-icon="plus" data-size="14"></span></button></div><div class="vs-help" id="sp-no-h" hidden></div></div>
        <div class="vs-field" id="sp-ti-wrap"><input class="vs-field__ctl" id="sp-ti" placeholder=" " autocomplete="off" aria-describedby="sp-ti-h"><label class="vs-field__label" for="sp-ti">Video title</label><i class="vs-field__line"></i></div><div class="vs-help" id="sp-ti-h" hidden></div>
        ${selectHTML('sp-vo', 'Voice', voices, '', 'Choose a voice')}
      </div></div>
    <div class="sp-cr__main"><div class="vs-cap">Script</div><div class="sp-scriptbox"><div id="sp-script"></div></div><div class="vs-help" id="sp-tx-h" hidden></div>
      <div class="sp-counts" aria-live="polite"><span id="sp-c1" class="vs-num">0 paragraphs</span><span class="dot"></span><span id="sp-c2" class="vs-num">0 words</span><span class="dot"></span><span id="sp-c3">audio length: rough guess</span></div>
      <div class="sp-cr__go"><button class="vs-btn vs-btn--primary" id="sp-create-go" type="button"><span>Create video</span></button></div></div></div>`;
  VS.init($('#sp-create'));
  const area = hlArea($('#sp-script'), {label: 'Script', placeholder: 'Paste the narration here.\n\nA blank line starts the next paragraph.'});
  const ta = area.ta; ta.value = createState.text; area.draw();
  const fit = () => { ta.style.height = 'auto'; ta.style.height = Math.max(ta.scrollHeight, 260) + 'px'; }; ta.addEventListener('input', fit); fit();
  let ct = 0;
  const counts = () => { clearTimeout(ct); const w = ta.value.trim() ? ta.value.trim().split(/\s+/).length : 0; $('#sp-c2').textContent = w + (w === 1 ? ' word' : ' words'); ct = setTimeout(async () => { const r = await server.act({op: 'count', text: ta.value}); if (r.ok) { $('#sp-c1').textContent = r.paragraphs + (r.paragraphs === 1 ? ' paragraph' : ' paragraphs'); $('#sp-c2').textContent = r.words + (r.words === 1 ? ' word' : ' words'); $('#sp-c3').textContent = r.paragraphs ? `audio about ${fmt(r.est_s)} (rough guess)` : 'audio length: rough guess'; } }, 300); };
  ta.addEventListener('input', () => { createState.text = ta.value; counts(); clearErr('text'); }); counts();
  const showNew = () => { const v = $('#sp-ch').dataset.value, f = $('#sp-chnew'); const on = v === '__new'; if (f.hidden !== !on) { f.hidden = !on; if (on) { anim(f, [{opacity: 0, transform: 'translateY(-4px)'}, {opacity: 1, transform: 'none'}], {duration: 200}); setTimeout(() => $('#sp-chnew-in').focus(), 30); } } const c = S.channels.find(x => x.name === v); if (c) $('#sp-no').value = c.next; };
  $('#sp-ch').addEventListener('vs:change', () => { showNew(); clearErr('channel'); }); showNew();
  const errs = {channel: ['#sp-chnew-h', '#sp-chnew'], number: ['#sp-no-h', null], title: ['#sp-ti-h', '#sp-ti-wrap'], text: ['#sp-tx-h', null]};
  function clearErr(k) { const e = errs[k]; if (!e) return; const h = $(e[0]); if (!h.hidden) { h.hidden = true; const f = e[1] && $(e[1]); if (f) { f.removeAttribute('data-invalid'); const i = $('input', f); if (i) i.removeAttribute('aria-invalid'); } } }
  ['#sp-chnew-in', '#sp-ti', '#sp-no'].forEach(s => $(s).addEventListener('input', () => { clearErr('channel'); clearErr('title'); clearErr('number'); }));
  $('#sp-create-go').onclick = async () => {
    const btn = $('#sp-create-go'); const v = $('#sp-ch').dataset.value; const channel = v === '__new' ? $('#sp-chnew-in').value : v;
    const r = await call({op: 'create', channel, number: Number($('#sp-no').value), title: $('#sp-ti').value, voice: $('#sp-vo').dataset.value || '', text: ta.value}, btn);
    if (r.ok === false && r.errors) {
      let firstBad = null;
      Object.entries(r.errors).forEach(([k, m]) => { const e = errs[k]; if (!e) return; const h = $(e[0]); h.textContent = m; h.hidden = false; h.setAttribute('data-err', ''); anim(h, [{opacity: 0, transform: 'translateY(-3px)'}, {opacity: 1, transform: 'none'}], {duration: 200});
        let f = e[1] && $(e[1]); if (k === 'channel' && v !== '__new') f = $('#sp-ch'); if (f) { f.setAttribute('data-invalid', ''); const i = $('input', f); if (i) i.setAttribute('aria-invalid', 'true'); } if (!firstBad) firstBad = k; });
      const t = {channel: v === '__new' ? '#sp-chnew-in' : '#sp-ch button', number: '#sp-no', title: '#sp-ti', text: '#sp-script textarea'}[firstBad]; if (t) $(t).focus();
    }
  };
}
// ---------------------------------------------------------------- open view
function buildOpen() {
  $('#sp-open').innerHTML = `<div class="sp-os">
    <aside class="sp-rail" aria-label="Paragraphs"><div class="sp-sticky"><div class="sp-rail__head"><span class="vs-cap">Paragraphs</span><span class="sp-rail__vid vs-num" id="sp-vid"></span></div>
      <div class="sp-railsel" id="sp-railsel"></div>
      <ul class="vs-rail sp-rail__list" id="sp-list" role="listbox" aria-label="Paragraphs"><i class="sp-hl-bar" aria-hidden="true"></i></ul>
      <div class="sp-rail__foot"><div class="vs-progress" id="sp-rp" role="progressbar" aria-label="Paragraphs with audio" aria-valuemin="0" aria-valuemax="100" aria-valuenow="0"><i class="vs-progress__fill" style="--p:0"></i></div><div class="sp-rail__sum vs-num" id="sp-sum" aria-live="polite"></div></div></div></aside>
    <main class="sp-main"><header class="sp-head"><div><div class="vs-cap" id="sp-eyebrow"></div><h1 class="sp-h1" id="sp-title"></h1></div>
      <div class="sp-tools"><button class="vs-btn vs-btn--secondary vs-btn--sm" id="sp-paste" type="button"><span data-vs-icon="plus" data-size="14" style="display:none"></span>{} Paste JSON</button><button class="vs-btn vs-btn--secondary vs-btn--sm" id="sp-ai" type="button"><span data-vs-icon="copy" data-size="14"></span>Copy AI instructions</button><button class="vs-ibtn vs-ibtn--outline" id="sp-help" data-vs-popover="sp-keys" aria-expanded="false" aria-haspopup="dialog" aria-controls="sp-keys" aria-label="Keyboard shortcuts" data-vs-tip="Keyboard shortcuts">?</button></div></header>
      <div id="sp-bslot"></div>
      <section class="sp-ed" id="sp-ed" aria-label="Paragraph text"><button class="sp-nb sp-nb--prev" id="sp-prev" type="button" aria-label="Previous paragraph"></button><div class="sp-cur" id="sp-cur"></div><button class="sp-nb sp-nb--next" id="sp-next" type="button" aria-label="Next paragraph"></button></section>
      <div class="sp-foot"><div class="sp-meta vs-num" id="sp-meta" aria-live="off"></div><div class="sp-foot__btns"><span class="sp-saved" id="sp-saved" aria-live="polite"></span><button class="vs-btn vs-btn--secondary" id="sp-undo" type="button">Undo</button><button class="vs-btn vs-btn--primary sp-make" id="sp-make" type="button"><span data-vs-icon="play" data-size="14"></span><span class="vs-spinner sp-spin" aria-hidden="true"></span><span id="sp-make-l">Make audio</span></button></div></div></main>
    <aside class="sp-panel" aria-label="Audio, heard back and estimates"><div class="sp-sticky">
      <section class="sp-p1"><div class="vs-cap" id="sp-acap"></div><div class="sp-audio" id="sp-audio"></div><div class="sp-run" id="sp-run"></div></section>
      <section class="sp-p2"><div class="vs-cap sp-sec">Heard back</div><p class="sp-note">Automatic checks can miss a robotic word. Only your ear marks this.</p>
      <div class="sp-heard" id="sp-heard" role="radiogroup" aria-label="Heard back"></div><p class="sp-note" id="sp-heard-n">Changing the text clears this mark.</p></section>
      <section class="sp-p3"><div class="vs-cap sp-sec">Estimates</div><dl class="sp-est" id="sp-est"></dl><p class="sp-note" id="sp-estnote">Rough guide, not a promise. The time to generate appears after the app has measured this GPU on a real paragraph.</p></section></div></aside></div>
    <div class="vs-pop vs-pop--panel" id="sp-keys" role="dialog" aria-label="Keyboard shortcuts" hidden><div class="vs-cap" style="margin-bottom:8px">Keyboard</div><dl class="sp-keys">
      <dt>↑ ↓</dt><dd>previous / next paragraph (rail focused)</dd><dt>H</dt><dd>mark “Sounds right”</dd><dt>R</dt><dd>mark “Redo this one”</dd><dt>Space</dt><dd>play / pause the audio (audio card focused)</dd><dt>← →</dt><dd>scrub ±2 s (waveform focused)</dd><dt>Ctrl+Enter</dt><dd>make audio for this paragraph</dd><dt>Undo button</dt><dd>restore the text before your last saved change</dd><dt>Esc</dt><dd>close a menu, dialog or this list</dd></dl><p class="sp-note" style="margin:8px 0 0">Single keys work when focus is not in a text box.</p></div>
    <div class="vs-modal" id="sp-dlg" hidden><div class="vs-scrim"></div><div class="vs-dialog" aria-labelledby="sp-dlg-t" aria-describedby="sp-dlg-d"><h2 id="sp-dlg-t">Paste script JSON</h2><p id="sp-dlg-d">The paragraph count must stay the same. Changed paragraphs lose their audio.</p>
      <div class="vs-field" style="margin-top:14px"><textarea class="vs-field__ctl sp-json" id="sp-json" placeholder=" " data-autofocus spellcheck="false"></textarea><label class="vs-field__label" for="sp-json">JSON</label><i class="vs-field__line"></i></div><div class="vs-help" id="sp-json-h" hidden></div>
      <div class="vs-dialog__foot"><button class="vs-btn vs-btn--ghost" data-vs-close type="button">Cancel</button><button class="vs-btn vs-btn--primary" id="sp-json-go" type="button"><span>Apply</span></button></div></div></div>`;
  VS.init($('#sp-open'));
  built = S.video.channel + '/' + S.video.number + '/' + S.video.title + '/' + S.paragraphs.length;
  const area = hlArea($('#sp-cur'), {label: 'Paragraph text'}); window.__area = area;
  const ta = area.ta;
  const fit = () => { ta.style.height = 'auto'; ta.style.height = ta.scrollHeight + 'px'; };
  ta.addEventListener('input', () => { fit(); dirty = true; $('#sp-saved').textContent = 'Editing…'; clearTimeout(saveT); saveT = setTimeout(save, 700); });
  area.fit = fit;
  ta.addEventListener('blur', () => { if (dirty) { clearTimeout(saveT); save(); } });
  S.paragraphs.forEach(p => { const li = document.createElement('li'); li.className = 'vs-rail__item sp-item'; li.id = 'sp-i' + p.i; li.setAttribute('role', 'option'); li.dataset.i = p.i; li.tabIndex = -1;
    li.innerHTML = `<span class="vs-rail__n vs-num">${p.i + 1}</span><span class="vs-rail__t"></span><span class="sp-chipw"></span>`; $('#sp-list').appendChild(li); });
  $('#sp-list').addEventListener('click', e => { const li = e.target.closest('.sp-item'); if (li) choose(+li.dataset.i, true); });
  $('#sp-list').addEventListener('keydown', e => { const k = {ArrowDown: 1, ArrowUp: -1, Home: -1e9, End: 1e9}[e.key]; if (k) { e.preventDefault(); choose(Math.min(S.paragraphs.length - 1, Math.max(0, sel + (Math.abs(k) > 1e8 ? k : k))), true); } });
  $('#sp-railsel').addEventListener('vs:change', e => { const v = +$('#sp-rs').dataset.value; if (!isNaN(v)) choose(v, false); });
  $('#sp-prev').onclick = () => choose(sel - 1, false); $('#sp-next').onclick = () => choose(sel + 1, false);
  $('#sp-undo').onclick = async () => { clearTimeout(saveT); dirty = false; const r = await call({op: 'undo', i: sel}, $('#sp-undo')); if (r.ok) { area.set(r.text); fit(); } };
  $('#sp-make').onclick = () => { clearTimeout(saveT); (async () => { if (dirty) await save(); call({op: 'make', i: sel, redo: false}, $('#sp-make')); })(); };
  $('#sp-ai').onclick = async () => { const r = await server.act({op: 'ai'}); if (r.ok) copyText(r.text, 'AI instructions'); };
  $('#sp-paste').onclick = async () => { const r = await server.act({op: 'script_json'}); if (r.ok) $d('sp-json').value = r.text; $d('sp-json-h').hidden = true; $d('sp-json').parentNode.removeAttribute('data-invalid'); VS.open('sp-dlg', $('#sp-paste')); };
  $d('sp-json-go').onclick = async () => { const go = $d('sp-json-go'); const r = await call({op: 'paste', text: $d('sp-json').value}, go, true); const h = $d('sp-json-h'); if (r.ok) { VS.close($d('sp-dlg')); load(true); } else { h.textContent = r.error || 'Could not apply.'; h.hidden = false; $d('sp-json').parentNode.setAttribute('data-invalid', ''); } };
  buildAudio();
}
async function copyText(t, what) { try { await navigator.clipboard.writeText(t); toast('ok', `Copied ${what}.`); } catch (e) { const x = document.createElement('textarea'); x.value = t; x.style.cssText = 'position:fixed;left:0;top:0;opacity:.01'; document.body.appendChild(x); x.select(); let ok = false; try { ok = document.execCommand('copy'); } catch (e2) { } x.remove(); toast(ok ? 'ok' : 'error', ok ? `Copied ${what}.` : 'Copy was blocked by the browser. Select the text and copy it by hand.'); } }
async function save() {
  clearTimeout(saveT); if (!dirty || !S) return; const ta = $('#sp-cur textarea'), text = ta.value, i = sel; dirty = false; saving++;
  $('#sp-saved').textContent = 'Saving…';
  const r = await call({op: 'edit', i, text});
  saving--; if (r.ok === false) { dirty = true; $('#sp-saved').textContent = 'Not saved'; } else { $('#sp-saved').textContent = saving ? 'Saving…' : 'Saved'; setTimeout(() => { if (!dirty && $('#sp-saved')) $('#sp-saved').textContent = ''; }, 1600); }
}
function onKey(e) {
  const t = e.target, typing = t.matches && t.matches('input,textarea,select,[contenteditable]');
  if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') { e.preventDefault(); $('#sp-make') && $('#sp-make').click(); return; }
  if (typing || e.ctrlKey || e.metaKey || e.altKey) return;
  const k = e.key.toLowerCase();
  if (k === 'h' || k === 'r') { e.preventDefault(); heardSet(k === 'h' ? 'ok' : 'redo'); }
}
async function heardSet(mark) {
  const p = S.paragraphs[sel]; if (!p || !p.audio) { toast('info', 'Make the audio first, then mark it.'); return; }
  const next = p.heard === mark ? null : mark, prev = p.heard, was = p.status, i = sel;
  p.heard = next; if (p.status === 'to hear' || p.status === 'heard' || p.status === 'redo') p.status = next === 'ok' ? 'heard' : next === 'redo' ? 'redo' : 'to hear';
  S.counts.heard = S.paragraphs.filter(x => x.heard === 'ok').length; syncRail(); renderPanel();            // shown at once; the server answer confirms or reverts
  const r = await call({op: 'heard', i, mark: next}); if (r.ok === false) { p.heard = prev; p.status = was; syncRail(); if (sel === i) renderPanel(); }
}
// ---------------------------------------------------------------- audio card: play/pause morph, waveform from stored peaks, scrub
function buildAudio() {
  $('#sp-audio').innerHTML = `<div class="sp-card" id="sp-card"><div class="sp-card__row"><button class="vs-ibtn vs-ibtn--solid" id="sp-play" aria-label="Play" aria-pressed="false" type="button"><span class="vs-swap"><span data-vs-icon="play" data-size="18"></span><span data-vs-icon="pause" data-size="18"></span></span></button>
    <div class="sp-wave" id="sp-wave" role="slider" tabindex="0" aria-label="Audio position" aria-valuemin="0" aria-valuemax="0" aria-valuenow="0" aria-valuetext="0:00"><svg class="sp-wave__b" viewBox="0 0 96 32" preserveAspectRatio="none" aria-hidden="true"></svg><svg class="sp-wave__f" viewBox="0 0 96 32" preserveAspectRatio="none" aria-hidden="true"></svg><i class="sp-wave__empty">no audio yet</i></div>
    <span class="vs-num sp-time" id="sp-time">0:00</span></div><div class="sp-card__note" id="sp-anote"></div></div>`;
  VS.init($('#sp-audio'));
  const play = $('#sp-play');
  play.onclick = () => { if (!audio.src) return; if (audio.paused) audio.play().catch(() => toast('error', 'The browser could not play this audio.')); else audio.pause(); };
  audio.onplay = () => setPlaying(true); audio.onpause = () => setPlaying(false); audio.onended = () => { setPlaying(false); prog(0); };
  const w = $('#sp-wave'); let drag = false;
  const seek = e => { const r = w.getBoundingClientRect(); const f = Math.min(1, Math.max(0, (e.clientX - r.left) / r.width)); if (audio.duration) { audio.currentTime = f * audio.duration; prog(f); } };
  w.addEventListener('pointerdown', e => { if (!audio.duration) return; drag = true; w.setPointerCapture(e.pointerId); seek(e); }); w.addEventListener('pointermove', e => { if (drag) seek(e); }); w.addEventListener('pointerup', () => drag = false);
  w.addEventListener('keydown', e => { if (!audio.duration) return; const d = {ArrowRight: 2, ArrowLeft: -2}[e.key]; if (d) { e.preventDefault(); audio.currentTime = Math.min(audio.duration, Math.max(0, audio.currentTime + d)); prog(audio.currentTime / audio.duration); } if (e.key === ' ') { e.preventDefault(); play.click(); } });
}
let raf = 0;
function tickPlay() { if (!playing) return; if (audio.duration) prog(audio.currentTime / audio.duration); raf = requestAnimationFrame(tickPlay); }
function setPlaying(on) { playing = on; cancelAnimationFrame(raf); if (on) raf = requestAnimationFrame(tickPlay); const b = $('#sp-play'); if (b) { b.setAttribute('aria-pressed', on ? 'true' : 'false'); b.setAttribute('aria-label', on ? 'Pause' : 'Play'); } }
function prog(f) { const w = $('#sp-wave'); if (!w) return; $('.sp-wave__f', w).style.clipPath = `inset(0 ${(1 - f) * 100}% 0 0)`; const d = audio.duration || 0; $('#sp-time').textContent = fmt(f * d) + ' / ' + fmt(d); w.setAttribute('aria-valuenow', Math.round(f * d)); w.setAttribute('aria-valuetext', fmt(f * d)); }
function drawWave(p) {
  const w = $('#sp-wave'), peaks = p.peaks; const empty = !p.audio || !peaks;
  w.classList.toggle('is-empty', empty); w.setAttribute('aria-valuemax', Math.round(p.duration || 0));
  const bars = empty ? '' : peaks.map((v, k) => { const h = Math.max(1.2, v * 28); return `<rect x="${k + .2}" y="${(32 - h) / 2}" width=".6" height="${h}" rx=".3" style="--i:${k}"/>`; }).join('');
  $$('svg', w).forEach(s => { s.innerHTML = bars; });
  if (!empty && !reduced()) $$('svg', w).forEach(s => { anim(s, [{opacity: 0, transform: 'scaleY(.2)'}, {opacity: 1, transform: 'none'}], {duration: 420}); });
  $('#sp-time').textContent = p.duration ? '0:00 / ' + fmt(p.duration) : '–:––';
}
// ---------------------------------------------------------------- choose a paragraph, cross-fade the editor
let lastRendered = -1;
let fade = null;
function choose(i, fromRail) {
  if (!S || i < 0 || i >= S.paragraphs.length || (i === sel && lastRendered === i)) return;
  clearTimeout(saveT); if (dirty) save();
  const ed = $('#sp-ed'), old = sel; sel = i;
  const prevSel = old; server.act({op: 'select', i}).then(r => { if (r && r.ok === false) { toast('error', r.error || 'Could not switch paragraph.'); } }).catch(() => { });
  if (fade) { fade.cancel(); fade = null; }                           // rapid arrow keys: finish the swap at once instead of queueing animations
  audio.pause(); moveBar(); markCurrent(); if (fromRail) { const li = $('#sp-i' + i); li && li.focus({preventScroll: true}); }
  if (reduced() || !ed.animate || lastRendered < 0) { showPara(true); return; }
  showPara(true);
  fade = ed.animate([{opacity: .0, transform: `translateY(${i > prevSel ? 5 : -5}px)`}, {opacity: 1, transform: 'none'}], {duration: 150, easing: 'cubic-bezier(.2,.8,.2,1)'});
  fade.onfinish = () => { fade = null; }; fade.oncancel = () => { fade = null; };
}
function markCurrent() { $$('.sp-item').forEach(li => { const on = +li.dataset.i === sel; li.setAttribute('aria-current', on ? 'true' : 'false'); li.setAttribute('aria-selected', on ? 'true' : 'false'); li.tabIndex = on ? 0 : -1; }); const rs = $('#sp-rs'); if (rs) { const o = $(`[data-value="${sel}"]`, rs.querySelector('.vs-list') || rs); } }
function moveBar() { const li = $('#sp-i' + sel), bar = $('.sp-hl-bar'); if (!li || !bar) return; bar.style.transform = `translateY(${li.offsetTop}px)`; bar.style.height = li.offsetHeight + 'px'; }
function showPara(immediate) {
  const p = S.paragraphs[sel]; if (!p) return; lastRendered = sel; const area = window.__area;
  const n = S.paragraphs.length;
  $('#sp-eyebrow').textContent = `Script · paragraph ${sel + 1} of ${n}`; $('#sp-title').textContent = S.video.title;
  if (!dirty) { area.set(p.text); area.fit(); }
  const pv = S.paragraphs[sel - 1], nx = S.paragraphs[sel + 1];
  $('#sp-prev').hidden = !pv; $('#sp-next').hidden = !nx; if (pv) $('#sp-prev').textContent = pv.text; if (nx) $('#sp-next').textContent = nx.text;
  const url = p.audio ? `${base()}/gradio_api/file=${encodeURI(p.audio.path)}?v=${p.audio.v}` : '';
  if (url && audio.dataset.u !== url) { audio.src = url; audio.dataset.u = url; } else if (!url && audio.dataset.u) { audio.removeAttribute('src'); audio.dataset.u = ''; audio.load(); }
  setPlaying(false); drawWave(p); renderPanel(); renderBanner(); syncFoot();
}
// ---------------------------------------------------------------- panel, banner, footer, rail (patched in place on every state)
function tween(el, to, f) { const from = +el.dataset.v || 0; el.dataset.v = to; if (reduced() || from === to) { el.textContent = f(to); return; } const t0 = performance.now(); const step = t => { const k = Math.min(1, (t - t0) / 380), e = 1 - Math.pow(1 - k, 3); el.textContent = f(from + (to - from) * e); if (k < 1) requestAnimationFrame(step); }; requestAnimationFrame(step); }
function renderPanel() {
  const p = S.paragraphs[sel]; $('#sp-acap').textContent = `Audio · paragraph ${sel + 1}`;
  const note = $('#sp-anote');
  if (p.status === 'generating') note.innerHTML = `<span class="vs-working" role="status"><span class="vs-working__eq" aria-hidden="true"><i></i><i></i><i></i><i></i><i></i></span><span>Making audio</span><span class="vs-working__t">0:00</span></span>`;
  else if (p.status === 'failed') note.innerHTML = `<span class="sp-bad">${VS.icon('blocked', 14)}No audio: it failed.</span>`;
  else if (p.status === 'stale') note.textContent = p.stale && p.stale.dur ? `Old audio was ${fmt(p.stale.dur)}, made from the older text.` : 'Made from the older text.';
  else if (p.audio) note.textContent = `Audio ${fmt(p.duration)} from the current text.`; else note.textContent = 'No audio yet for this paragraph.';
  if (p.status === 'generating') { const wk = $('.vs-working', note); VS.working(wk, true); }
  const h = $('#sp-heard'), opts = [['ok', 'Sounds right', 'H'], ['redo', 'Redo this one', 'R'], [null, 'Not heard yet', '']];
  h.innerHTML = opts.map(([v, l, k]) => { const on = !!p.audio && (p.heard || null) === v; return `<button class="sp-opt" role="radio" aria-checked="${on}" data-v="${v || ''}" type="button"${p.audio || v === null ? '' : ' aria-disabled="true"'}><span class="sp-opt__box" aria-hidden="true">${VS.icon('check', 13)}</span><span>${l}</span>${k ? `<kbd>${k}</kbd>` : ''}</button>`; }).join('');
  $$('.sp-opt', h).forEach(b => b.onclick = () => { if (b.getAttribute('aria-disabled') === 'true') { toast('info', 'Make the audio first, then mark it.'); return; } { const cur = S.paragraphs[sel].heard; if (b.dataset.v) heardSet(b.dataset.v); else if (cur) heardSet(cur); } });
  $('#sp-heard-n').textContent = p.audio ? 'Changing the text clears this mark.' : 'Heard back unlocks once this paragraph has audio.';
  const E = S.estimates, rem = E.remaining_n;
  $('#sp-est').innerHTML = `<div class="sp-est__g"><dt class="vs-cap">Audio length (est.)</dt></div><div><dt>This paragraph</dt><dd class="vs-num" id="e1"></dd></div><div><dt>Whole script</dt><dd class="vs-num" id="e2"></dd></div><div><dt>${rem ? `Still without audio (${rem} paragraph${rem === 1 ? '' : 's'})` : 'Paragraphs without audio'}</dt><dd class="vs-num" id="e3"></dd></div>`
    + (E.gen_eta_s != null && rem ? `<div class="sp-est__g"><dt class="vs-cap">Time to generate (est.)</dt></div><div><dt>The ${rem} remaining, at this GPU’s measured speed</dt><dd class="vs-num" id="e4"></dd></div>` : '');
  tween($('#e1'), p.duration || p.est_s, v => (p.duration ? fmt(v) + ' (made)' : rough(v))); tween($('#e2'), E.script_s, v => rough(v)); tween($('#e3'), rem ? E.remaining_audio_s : 0, v => (rem ? rough(v) : 'none'));
  if ($('#e4')) tween($('#e4'), E.gen_eta_s, v => rough(v));
  renderRun();
}
function renderRun() {
  const e = S.engine, box = $('#sp-run'), running = e.state === 'running' || e.state === 'pausing', n = S.counts.n, p = S.paragraphs[sel];
  const prevHTML = box.dataset.k; const key = running ? 'run' : 'idle';
  if (key === 'run') {
    if (prevHTML !== 'run') { box.innerHTML = `<div class="sp-runhead"><div class="vs-working" role="status"><span class="vs-working__eq" aria-hidden="true"><i></i><i></i><i></i><i></i><i></i></span><span id="sp-runl">Making audio</span><span class="vs-working__t">0:00</span></div></div><div class="vs-progress" id="sp-rg" role="progressbar" aria-label="Audio progress" aria-valuemin="0" aria-valuemax="100" aria-valuenow="0"><i class="vs-progress__fill" style="--p:0"></i></div><div class="sp-rungo"><button class="vs-btn vs-btn--secondary" id="sp-pause" type="button">Pause</button><button class="vs-btn vs-btn--danger" id="sp-stop" type="button">Stop</button></div>`; VS.working($('.vs-working', box), true); runMax = 0;
      $('#sp-pause').onclick = () => call({op: 'pause'}, $('#sp-pause')); $('#sp-stop').onclick = () => call({op: 'stop'}, $('#sp-stop')); anim(box, [{opacity: 0, transform: 'translateY(6px)'}, {opacity: 1, transform: 'none'}], {duration: 300}); }
    runMax = Math.max(runMax, e.overall); VS.progress($('#sp-rg'), runMax);
    $('#sp-runl').textContent = (e.state === 'pausing' ? 'Pausing after this step' : e.current != null ? `Paragraph ${e.current + 1} of ${n}` : 'Making audio') + (S.estimates.gen_eta_s != null && e.eta_s ? ` · about ${fmt(e.eta_s)} left` : '');
  } else {
    if (prevHTML !== key) {
      box.innerHTML = `<button class="vs-btn vs-btn--secondary sp-wide" id="sp-all" type="button"><span>Make audio for the rest</span></button>`;
      $('#sp-all').onclick = () => call({op: 'make_all'}, $('#sp-all')); if (prevHTML) anim(box, [{opacity: 0}, {opacity: 1}], {duration: 200}); }
    const all = $('#sp-all'); if (all) { const rest = S.estimates.remaining_n; all.disabled = !rest; $('span:last-child', all).textContent = rest ? `Make audio for the rest (${rest})` : 'Every paragraph has audio'; }
    if (!running) { runMax = 0; }
  }
  box.dataset.k = key;
  const mk = $('#sp-make'), making = !!p && p.status === 'generating'; mk.classList.toggle('is-making', making); mk.disabled = running && !making; mk.setAttribute('aria-disabled', running ? 'true' : 'false'); mk.title = running ? 'Audio is being made. Wait or press Pause.' : ''; const ml = $('#sp-make-l'); if (making) ml.textContent = 'Making…';
}
function renderBanner() {
  const p = S.paragraphs[sel], slot = $('#sp-bslot'), want = p.status === 'stale' ? 'stale' : p.status === 'failed' ? 'failed' : '';
  const cur = slot.firstElementChild; const ekey = want === 'failed' && p.error ? p.error.raw : ''; if (cur && cur.dataset.k === want && (cur.dataset.e || '') === ekey) return;
  const ed = $('#sp-ed'); const mutate = () => {
    if (cur) cur.remove();
    if (want) { const b = document.createElement('div'); b.dataset.k = want; b.dataset.e = want === 'failed' && p.error ? p.error.raw : ''; b.className = 'sp-banner'; b.setAttribute('role', want === 'failed' ? 'alert' : 'status');
      b.innerHTML = want === 'stale' ? `${VS.icon('stale', 16)}<span>Audio is stale: the text changed after this audio was made. Regenerate before rendering.</span><button class="vs-btn vs-btn--secondary vs-btn--sm" type="button">Regenerate</button>`
        : `${VS.icon('blocked', 16)}<div class="sp-banner__t"><strong>Audio failed</strong> ${esc(p.error ? p.error.msg : 'The voice model stopped with an error.')}<details class="sp-det"><summary>Details</summary><code>${esc(p.error ? p.error.raw : '')}</code></details></div><button class="vs-btn vs-btn--secondary vs-btn--sm" type="button">Retry</button>`;
      slot.appendChild(b); $('button', b).onclick = e => call({op: 'make', i: sel, redo: true}, e.currentTarget); anim(b, [{opacity: 0, transform: 'translateY(-8px)'}, {opacity: 1, transform: 'none'}], {duration: 300}); }
  };
  if (cur && !want && !reduced()) { cur.animate([{opacity: 1}, {opacity: 0}], {duration: 130, easing: 'cubic-bezier(.4,0,1,1)', fill: 'forwards'}).onfinish = () => VS.flip($('.sp-os'), mutate); } else VS.flip($('.sp-os'), mutate);
}
function syncFoot() {
  const p = S.paragraphs[sel]; $('#sp-meta').innerHTML = `${p.words} words<span class="dot"></span>${p.chars} chars<span class="dot"></span>est. ${rough(p.est_s).replace('~', '')}${p.audio ? `<span class="dot"></span>audio ${fmt(p.duration)}` : p.status === 'stale' && p.stale && p.stale.dur ? `<span class="dot"></span>audio ${fmt(p.stale.dur)} (old text)` : ''}`;
  $('#sp-undo').disabled = !p.can_undo; const mk = $('#sp-make-l'); if (mk && p.status !== 'generating') mk.textContent = p.audio ? 'Make audio again' : 'Make audio';
}
function syncRail() {
  const n = S.counts.n;
  $('#sp-vid').textContent = `${S.video.channel} · EP${String(S.video.number).padStart(2, '0')}`;
  S.paragraphs.forEach(p => { const li = $('#sp-i' + p.i); if (!li) return; $('.vs-rail__t', li).textContent = p.text.replace(PAUSE, '').trim().split(/\s+/).slice(0, 16).join(' '); li.title = `${p.i + 1}. ${p.text.replace(PAUSE, '').trim()}`; li.setAttribute('aria-label', `Paragraph ${p.i + 1}: ${WORD[p.status]}. ${li.title}`);
    const w = $('.sp-chipw', li); if (w.dataset.st !== p.status) { w.dataset.st = p.status; w.innerHTML = chip(p.status, true); if (prevStatus[p.i] != null) anim(w, [{opacity: 0, transform: 'translateY(4px)'}, {opacity: 1, transform: 'none'}], {duration: 200}); } });
  VS.progress($('#sp-rp'), S.counts.audio / n); $('#sp-sum').textContent = `${S.counts.audio} of ${n} have audio · ${S.counts.heard} heard`;
  const rs = $('#sp-railsel'); const key = n + '|' + S.paragraphs.map(p => p.status).join(',') + '|' + sel;
  if (rs.dataset.k !== key) { rs.dataset.k = key; rs.innerHTML = selectHTML('sp-rs', 'Paragraph', S.paragraphs.map(p => ({v: String(p.i), label: `${p.i + 1}. ${p.text.replace(PAUSE, '').split(/\s+/).slice(0, 6).join(' ')}`, html: `${p.i + 1}. ${esc(p.text.replace(PAUSE, '').split(/\s+/).slice(0, 6).join(' '))}<small>${WORD[p.status]}</small>`})), String(sel)); VS.init(rs); }
  moveBar();
}
// ---------------------------------------------------------------- apply a state
function apply(st) {
  const first = !S; const prevOpen = S && S.open; S = st;
  if (!st.open) { if (!createBuilt) { built = null; lastRendered = -1; $('#sp-open').hidden = true; $('#sp-create').hidden = false; buildCreate(); createBuilt = true; } finishSkel(); return; }
  createBuilt = false;
  const key = st.video.channel + '/' + st.video.number + '/' + st.video.title + '/' + st.paragraphs.length;
  if (built !== key) { sel = Math.min(st.selected, st.paragraphs.length - 1); lastRendered = -1; $('#sp-create').hidden = true; $('#sp-open').hidden = false; buildOpen(); syncRail(); markCurrent(); showPara(); anim($('#sp-open'), [{opacity: 0, transform: 'translateY(8px)'}, {opacity: 1, transform: 'none'}], {duration: 300}); finishSkel(); prevStatus = Object.fromEntries(st.paragraphs.map(p => [p.i, p.status])); moveBar(); return; }
  // same video: patch in place
  syncRail(); transitions(st);
  const p = S.paragraphs[sel]; if (lastRendered !== sel) showPara(); else { if (!dirty) { const a = window.__area; if (a.ta.value !== p.text && document.activeElement !== a.ta) { a.set(p.text); a.fit(); } } syncFoot(); renderPanel(); renderBanner(); const url = p.audio ? `${base()}/gradio_api/file=${encodeURI(p.audio.path)}?v=${p.audio.v}` : ''; if (url !== (audio.dataset.u || '')) { if (url) { audio.src = url; audio.dataset.u = url; } else { audio.removeAttribute('src'); audio.dataset.u = ''; audio.load(); } drawWave(p); } else if (p.peaks && !$('#sp-wave').querySelector('rect')) drawWave(p); }
  prevStatus = Object.fromEntries(st.paragraphs.map(p => [p.i, p.status]));
}
let doneBuf = [];
function transitions(st) {   // one toast when a run ends (or per failure); never one toast per paragraph of a long run
  const running = st.engine.state === 'running' || st.engine.state === 'pausing';
  st.paragraphs.forEach(p => { const was = prevStatus[p.i]; if (was && was !== p.status && p.status === 'to hear' && ['generating', 'queued', 'no audio', 'stale', 'failed'].includes(was)) doneBuf.push(p);
    if (was && was !== 'failed' && p.status === 'failed') toast('error', p.error ? p.error.msg : 'The voice model stopped with an error.', `Paragraph ${p.i + 1} failed`); });
  if (!running && doneBuf.length) { const d = doneBuf; doneBuf = []; toast('ok', d.length === 1 ? `Paragraph ${d[0].i + 1}: ${fmt(d[0].duration)} of audio is ready to hear.` : `${d.length} paragraphs now have audio. Listen and mark each one.`, 'Audio ready'); }
}
function finishSkel() { const s = $('#sp-skel'); if (s && !s.hidden) { s.hidden = true; } }
async function load(force) { try { const r = await server.act({op: 'state'}); if (r && r.state) { if (force && S) S.sig = null; apply(r.state); } } catch (e) { if (!S) { $('#sp-skel').innerHTML = `<p class="sp-note">The app did not answer yet. Retrying…</p>`; } } }
// ---------------------------------------------------------------- start
root.innerHTML = `<div class="sp" id="sp"><div class="sp-skel" id="sp-skel" aria-hidden="true"><div class="vs-skel" style="width:30%;height:22px"></div><div class="vs-skel" style="width:90%"></div><div class="vs-skel" style="width:75%"></div><div class="vs-skel" style="width:82%"></div></div><div id="sp-create" hidden></div><div id="sp-open" hidden></div></div>`;
window.addEventListener('resize', () => moveBar());
root.addEventListener('keydown', onKey);          // once: the page root never changes, only its contents are rebuilt
let pollWait = 1000, pollBusy = false;
async function pollLoop() {                       // one request in flight; slower when the server is slow or away, back to 1 s when it answers quickly
  if (!pollBusy && !document.hidden && root.offsetParent !== null) {
    pollBusy = true; const t0 = performance.now();
    try { const r = await server.act({op: 'poll'}); if (r && r.state && (!S || r.state.sig !== S.sig)) apply(r.state); const took = performance.now() - t0; pollWait = took > 800 ? Math.min(8000, pollWait * 2) : 1000; }
    catch (e) { pollWait = Math.min(8000, pollWait * 2); }
    finally { pollBusy = false; }
  }
  setTimeout(pollLoop, pollWait);
}
setTimeout(pollLoop, 1000);
load();
