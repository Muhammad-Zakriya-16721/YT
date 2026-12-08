// Voice step (IA v3, build session 5). Drawn into the frame's page layer for step "voice": shell.js asks Studio.voiceStep.html() and calls .wire(layer) after it.
// State lives on the server (voice_api.py); this file draws it and calls server.act. The poll belongs to the connection manager (Studio.conn): it runs only while connected.
// Rules: only transform/opacity animate (kit motions: equaliser + ledger while a clip is made, head-and-glow while it plays); every animation is skipped under reduced motion (VS.reduced());
// a call that does not come back as JSON is "not delivered" (never a parse toast); disabled controls say why (R18); status = glyph + word (R9).
(window.__off = window.__off || {})['voice'] && window.__off['voice'].forEach(f => f());
const __mine = window.__off['voice'] = [];
const on = (t, ev, fn, o) => { t.addEventListener(ev, fn, o); __mine.push(() => t.removeEventListener(ev, fn, o)); };
const Studio = window.Studio = window.Studio || {}, VS = window.VS;
const U = () => Studio.ui;
const esc = s => String(s == null ? '' : s).replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
const reduced = () => VS && VS.reduced();
const fmt = s => { s = Math.max(0, Math.round(s || 0)); return Math.floor(s / 60) + ':' + String(s % 60).padStart(2, '0'); };
const fmt1 = s => { s = Math.max(0, s || 0); return Math.floor(s / 60) + ':' + String(Math.floor(s % 60)).padStart(2, '0'); };
const base = () => ((window.gradio_config && window.gradio_config.root) || location.origin).replace(/\/$/, '');
const fileURL = a => a ? `${base()}/gradio_api/file=${a.path.split('/').map(encodeURIComponent).join('/')}?v=${a.v}` : '';
const PAUSE = /\[\s*pause[^\]]*\]/gi;
const GLYPH = {'no audio': ['neutral', 'unreviewed'], queued: ['neutral', 'minus'], generating: ['info', 'working'], 'to hear': ['clay', 'needs'], heard: ['ok', 'reviewed'], redo: ['warn', 'flagged'], stale: ['warn', 'stale'], failed: ['bad', 'blocked'], damaged: ['bad', 'blocked']};
const WORD = {'no audio': 'no audio', queued: 'queued', generating: 'making', 'to hear': 'to hear', heard: 'heard', redo: 'redo', stale: 'stale', failed: 'failed', damaged: 'damaged'};
const SPEEDS = [0.75, 1, 1.25, 1.5, 2];
const NEEDS = 'Needs the server';
const chip = (st, glyphOnly) => { const [tone, g] = GLYPH[st] || ['neutral', null]; const ic = g === 'working' ? '<span class="vs-working__eq vp-eq" aria-hidden="true"><i></i><i></i><i></i></span>' : g ? VS.icon(g, 13) : ''; const w = WORD[st] || st;
  return glyphOnly ? `<span class="vs-chip vp-chip-g" data-tone="${tone}" data-st="${st}" role="img" aria-label="${w}" title="${w}">${ic}</span>` : `<span class="vs-chip" data-tone="${tone}" data-st="${st}" title="${w}">${ic}<span class="vp-cw">${w}</span></span>`; };
const info = (t, d) => VS.infoBtn(t, d).replace('<button ', '<button data-vs-offline-ok ');          // the docs are embedded in the page: (i) works with the server stopped
const online = () => !(Studio.conn && Studio.conn.state !== 'connected');
const plural = (n, a, b) => `${n} ${n === 1 ? a : (b || a + 's')}`;
const toast = (kind, title, text) => Studio.toast && Studio.toast({kind, title, text: text || ''});

// ------------------------------------------------------------------ state
let S = null, R = null, sel = 0, filter = 'all', loadedOnce = false, polling = false;
let au = null, auT = null, wave = null, playingTake = null, lt = null, combo = false, editing = false, runStart = null, lastRunN = 0, prevStatus = {}, lastSig = '', selShown = -1, seekDrag = false;
const alive = () => !!(R && R.root.isConnected);
const para = i => S && S.paragraphs[i];

async function call(a, o) {
  o = o || {};
  const tries = o.retry ? 3 : 1;
  for (let k = 0; k < tries; k++) {
    try {
      const r = await Promise.race([(window.Studio && Studio.guard ? Studio.guard('voice', x => server.act(x), a) : server.act(a)), new Promise((_, rej) => setTimeout(() => rej(new Error('timeout')), 20000))]);
      if (!r || typeof r !== 'object') throw new Error('not delivered');
      Studio.ok && Studio.ok('voice'); return r;
    } catch (e) {
      Studio.fail && Studio.fail('voice');
      if (k < tries - 1) await new Promise(r => setTimeout(r, 700 * (k + 1)));
    }
  }
  return {ok: false, error: 'The server did not answer. Nothing was changed.', offline: true};
}
const save = async (a, o) => { o = o || {}; Studio.save && Studio.save('saving'); const r = await call(a, o); if (r.ok === false) { Studio.save && Studio.save('error', () => save(a, o), (r.error || '').replace(/^Not saved:\s*/i, '').slice(0, 80)); } else Studio.save && Studio.save('ok'); return r; };

// ------------------------------------------------------------------ page HTML
function ensureIcons() { const I = U() && U().ICON; if (!I) return; if (!I.edit) I.edit = '<path d="M5 19l1-4 9.5-9.5a2 2 0 0 1 3 3L9 18z"/><path d="M14 7l3 3"/>'; if (!I.listen) I.listen = '<path d="M4 12h2M8 8v8M12 5v14M16 8v8M20 12h-2"/>'; }
function html() {
  ensureIcons();
  return `<div class="vp" id="vp" data-loading="1">
  <aside class="vp-rail" aria-label="Paragraphs">
    <div class="vp-railhead"><span class="vs-cap">Paragraphs${info('Every paragraph of the script has one voice clip. The chip says what state it is in: no audio, making, to hear, heard, redo, stale or failed. Filters show only some of them.', 'voice-paragraphs')}</span><span class="vp-n vs-num" id="vp-rn" aria-live="polite"></span></div>
    <div class="vp-filters" id="vp-f" role="group" aria-label="Filter paragraphs"></div>
    <div class="vp-list col" id="vp-list" role="listbox" aria-label="Paragraphs" tabindex="-1"></div>
  </aside>
  <main class="vp-main col" id="vp-main" aria-label="Voice clip">
    <div class="vp-skel" id="vp-skel" aria-hidden="true"><div class="vs-skel" style="width:30%;height:14px"></div><div class="vs-skel" style="width:80%;height:26px"></div><div class="vs-skel" style="width:100%;height:150px"></div></div>
    <div class="vp-body" id="vp-body" hidden>
      <div class="vp-eyeb"><span class="vs-cap" id="vp-eye"></span>
        <div class="vp-tools"><button class="vs-btn vs-btn--ghost vs-btn--sm" id="vp-edit" type="button" data-need-server>${U().xi('edit', 14)}<span>Edit text</span><kbd>E</kbd></button></div></div>
      <div id="vp-banner" class="vp-bslot"></div>
      <div class="vp-text" id="vp-text" tabindex="-1"></div>
      <div class="vp-editor" id="vp-editor" hidden><label class="vs-sr" for="vp-ta">Paragraph text</label><textarea id="vp-ta" rows="3" spellcheck="true"></textarea>
        <div class="vp-editor__row"><span class="vp-hint" id="vp-edit-n">The clip is marked stale when the text changes. Ctrl Enter saves, Esc cancels.</span><span class="vp-editor__btns"><button class="vs-btn vs-btn--ghost vs-btn--sm" id="vp-edit-x" type="button">Cancel</button><button class="vs-btn vs-btn--secondary vs-btn--sm" id="vp-edit-ok" type="button" data-need-server>Save text</button></span></div></div>
      <ul class="vp-hints" id="vp-hints" hidden></ul>
      <section class="vp-player" id="vp-player" aria-label="Playback">
        <div class="vp-pl__row"><button class="vs-ibtn vs-ibtn--solid vp-play" id="vp-play" type="button" aria-label="Play" aria-pressed="false" data-vs-offline-ok><span class="vs-swap" data-state="play">${VS.icon('play', 18)}${VS.icon('pause', 18)}</span></button>
          <div class="vp-wave" id="vp-wave" role="slider" data-vs-offline-ok tabindex="0" aria-label="Position in the clip" aria-valuemin="0" aria-valuemax="100" aria-valuenow="0"><div class="vp-wave__in" id="vp-wavein"></div><span class="vp-wave__empty" id="vp-wave-e"></span></div>
          <span class="vp-time vs-num" id="vp-time" aria-label="Time">0:00 / 0:00</span><button class="vp-speed" id="vp-speed" type="button" data-vs-offline-ok aria-label="Playback speed" data-vs-tip="Playback speed (remembered)">1×</button></div>
        <div class="vp-pl__note" id="vp-pnote" role="status"></div>
      </section>
      <div class="vp-acts" id="vp-acts">
        <button class="vs-btn vs-btn--primary vp-make" id="vp-make" type="button" data-need-server>${VS.icon('play', 14)}<span class="vs-working__eq vp-make__eq" aria-hidden="true"><i></i><i></i><i></i><i></i></span><span id="vp-make-l">Make clip</span><kbd>G</kbd></button>
        <button class="vs-btn vs-btn--secondary" id="vp-all" type="button" data-need-server><span id="vp-all-l">Make all that are left</span></button>
        <button class="vs-btn vs-btn--secondary" id="vp-stale" type="button" data-need-server>${VS.icon('retry', 14)}<span>Remake stale</span></button>
        <button class="vs-btn vs-btn--secondary" id="vp-listen" type="button" data-vs-offline-ok>${U().xi('listen', 14)}<span id="vp-listen-l">Listen through</span><kbd>L</kbd></button>
        <button class="vs-btn vs-btn--ghost" id="vp-stop" type="button" data-need-server><span id="vp-stop-l">Stop queue</span></button>
        ${info('Make clip makes this paragraph (again, if it has one: the old clip stays as a take). Make all that are left and Remake stale queue many clips; Stop queue finishes the clip in progress and stops. Listen through plays the clips in order and stops at a paragraph that needs attention.', 'voice-actions')}
      </div>
      <div class="vp-ltline" id="vp-ltline" role="status" hidden></div>
      <section class="vp-sec" aria-labelledby="vp-hb"><div class="vs-cap" id="vp-hb">Heard back${info('Mark what you thought when you listened. Sounds right counts as heard. Redo this one flags the clip so listen-through stops here. Changing the text clears the mark.', 'voice-heard-back')}</div>
        <div class="vs-seg vp-seg" data-vs="seg" role="radiogroup" aria-label="Heard back" id="vp-heard"><i class="vs-seg__thumb"></i>
          <button class="vs-seg__opt" type="button" role="radio" data-value="ok" aria-checked="false">Sounds right</button><button class="vs-seg__opt" type="button" role="radio" data-value="redo" aria-checked="false">Redo this one</button><button class="vs-seg__opt" type="button" role="radio" data-value="" aria-checked="true">Not heard yet</button></div>
        <p class="vp-keys" id="vp-keys"><kbd>H</kbd> sounds right <kbd>R</kbd> redo <kbd>N</kbd> next that needs attention <kbd>Space</kbd> play. Changing the text clears the mark.</p></section>
      <section class="vp-sec" aria-labelledby="vp-tk"><div class="vs-cap" id="vp-tk">Takes of this paragraph${info('Each time a clip is made again it becomes a new take with a new seed. Up to 3 takes are kept for each paragraph. Use this makes an earlier take the clip that the video uses.', 'voice-takes')}</div>
        <div class="vp-takes" id="vp-takes"></div></section>
    </div>
  </main>
  <aside class="vp-side col" id="vp-side" aria-label="Voice settings and progress">
    <div class="vs-cap">Voice for this video${info('The voice that reads every clip of this video. Changing it marks all clips stale: nothing is thrown away, and you choose when to make them again.', 'voice-select')}</div>
    <div id="vp-vsel" class="vp-vsel"></div>
    <div class="vp-vlinks"><button class="vs-btn vs-btn--ghost vs-btn--sm" id="vp-newvoice" type="button" data-need-server>${U().xi('mic', 14)}<span>New voice…</span></button><button class="vs-btn vs-btn--ghost vs-btn--sm" id="vp-openlib" type="button" data-vs-offline-ok>${U().xi('grid', 14)}<span>Open voice library</span></button></div>
    <p class="vp-note" id="vp-vnote">Changing the voice marks all clips stale; you choose when to remake.</p>
    <div class="vs-cap vp-capgap">Progress${info('Clips ready counts the paragraphs whose clip exists, is finished and is not stale. It is the same number as in the step row and the footer. Hearing a clip back is optional.', 'voice-progress')}</div>
    <div class="vp-prog" id="vp-prog"><div class="vp-prog__row"><span class="vp-ring" id="vp-ring" aria-hidden="true"></span><div><div class="vp-prog__t" id="vp-pt"></div><div class="vp-prog__s" id="vp-ps"></div></div></div>
      <div class="vs-progress" id="vp-bar" role="progressbar" aria-label="Clips ready" aria-valuemin="0" aria-valuemax="100" aria-valuenow="0"><i class="vs-progress__fill" style="--p:0"></i></div></div>
    <div class="vs-cap vp-capgap">Queue${info('The clips being made and the ones that just finished, with how long each took. If the server stops answering the times freeze and say unknown.', 'voice-queue')}</div>
    <div class="vp-queue" id="vp-queue" aria-live="polite"></div>
    <dl class="vp-facts" id="vp-facts"></dl>
    <p class="vp-soft" id="vp-soft" role="status" hidden></p>
    <div class="vp-advrow"><button class="vs-btn vs-btn--secondary vs-btn--sm vp-adv" id="vp-adv" type="button" data-need-server>${U().xi('sliders', 14)}<span>Voice advanced (all options)</span></button>${info('Numbers and years are always spoken in words, because the voice model is run without its own text normaliser. The voice has no speed setting; the speed in the player is only for listening.', 'voice-numbers')}</div>
  </aside>
  <div class="vp-closed" id="vp-closed" hidden><div class="vs-cap">Voice</div><h1>Create the video first</h1><p>The Voice step makes one clip for each paragraph of the script. Create the video on the Script step, then come back.</p><button class="vs-btn vs-btn--secondary" type="button" id="vp-closed-go" data-vs-offline-ok>Go to Script</button></div>
</div>`;
}

// ------------------------------------------------------------------ small drawing helpers
const $ = (s, e) => (e || (R && R.root) || document).querySelector(s), $$ = (s, e) => [...(e || (R && R.root) || document).querySelectorAll(s)];
const label = p => p.text.replace(PAUSE, ' ').replace(/\s+/g, ' ').trim();
const vname = id => { const v = S && S.voices.find(x => x.id === id); return v ? v.name : (id || 'the voice'); };
function anim(el, kf, o) { if (!el || reduced() || !el.animate) return; el.animate(kf, Object.assign({duration: 220, easing: 'cubic-bezier(.2,.7,.2,1)'}, o || {})); }
function setSeg(id, val) { const seg = $('#' + id); if (!seg) return; const opts = $$('.vs-seg__opt', seg); opts.forEach(b => b.setAttribute('aria-checked', String(b.dataset.value === String(val == null ? '' : val)))); const on = opts.find(b => b.dataset.value === String(val == null ? '' : val)); if (on) { seg.dataset.value = on.dataset.value; const th = $('.vs-seg__thumb', seg); if (th && on.offsetWidth) { th.style.width = on.offsetWidth + 'px'; th.style.transform = `translateX(${on.offsetLeft - 3}px)`; } } }
function dropTip(btn) { if (btn.hasAttribute('data-vs-tip')) { try { btn.dispatchEvent(new PointerEvent('pointerout', {bubbles: true, relatedTarget: document.body})); } catch (e) { /* no PointerEvent */ } btn.removeAttribute('data-vs-tip'); } }        // the kit hides a tooltip on pointerout of its element: send it BEFORE the attribute goes, or the tip stays on screen (stuck tooltip)
function need(btn, ok, why) { if (!btn) return; btn.disabled = !ok; if (!ok && why) { if (btn.getAttribute('data-vs-tip') !== why) btn.setAttribute('data-vs-tip', why); btn.setAttribute('aria-describedby', 'vp-why'); } else { dropTip(btn); btn.removeAttribute('aria-describedby'); } }

// ------------------------------------------------------------------ rail
const FILTERS = [['all', 'All'], ['no audio', 'No audio'], ['stale', 'Stale'], ['to hear', 'To hear']];
const inFilter = (p, f) => f === 'all' || (f === 'no audio' ? ['no audio', 'queued', 'generating', 'failed', 'damaged'].includes(p.status) : f === 'stale' ? p.status === 'stale' : p.status === 'to hear');
function drawFilters() {
  const box = $('#vp-f'); if (!box) return;
  const counts = Object.fromEntries(FILTERS.map(([k]) => [k, S.paragraphs.filter(p => inFilter(p, k)).length]));
  const key = FILTERS.map(([k]) => counts[k]).join(',') + '|' + filter;
  if (box.dataset.k === key) return; box.dataset.k = key;
  box.innerHTML = FILTERS.map(([k, l]) => `<button class="vp-fchip" type="button" data-vs-offline-ok aria-pressed="${k === filter}" data-f="${k}"${counts[k] ? '' : ' data-zero'}>${l}<span class="vs-num">${counts[k]}</span></button>`).join('');
  $$('.vp-fchip', box).forEach(b => b.onclick = () => { filter = b.dataset.f; save2({op: 'filter', filter}); box.dataset.k = ''; drawFilters(); applyFilter(); });
}
const save2 = a => call(a).then(() => { });
function applyFilter() { const list = $('#vp-list'); if (!list) return; let shown = 0; S.paragraphs.forEach(p => { const li = $('#vp-i' + p.i); if (!li) return; const vis = inFilter(p, filter) || p.i === sel; li.hidden = !vis; if (vis) shown++; }); const e = $('#vp-empty'); if (e) e.remove(); if (!S.paragraphs.some(p => inFilter(p, filter))) { list.insertAdjacentHTML('beforeend', `<p class="vp-empty" id="vp-empty">No paragraph matches this filter. <button class="vs-btn vs-btn--ghost vs-btn--sm" type="button" id="vp-fall" data-vs-offline-ok>Show all</button></p>`); $('#vp-fall').onclick = () => { filter = 'all'; save2({op: 'filter', filter}); $('#vp-f').dataset.k = ''; drawFilters(); applyFilter(); }; } }
function drawRail() {
  const list = $('#vp-list'), n = S.paragraphs.length;
  if (list.dataset.n !== String(n) || list.dataset.v !== S.video.path) {
    list.dataset.n = String(n); list.dataset.v = S.video.path;
    list.innerHTML = S.paragraphs.map(p => `<div class="vp-item" id="vp-i${p.i}" role="option" tabindex="-1" aria-selected="false" data-i="${p.i}"><span class="vp-item__n vs-num">${p.i + 1}</span><span class="vp-item__t"></span><span class="vp-chipw"></span></div>`).join('');
    $$('.vp-item', list).forEach(li => { li.onclick = () => select(+li.dataset.i, {focus: false}); });
    list.onkeydown = e => { const k = e.key; if (k !== 'ArrowDown' && k !== 'ArrowUp' && k !== 'Home' && k !== 'End') return; e.preventDefault(); let j = k === 'Home' ? 0 : k === 'End' ? n - 1 : sel + (k === 'ArrowDown' ? 1 : -1); const dir = k === 'ArrowUp' ? -1 : 1; while (j >= 0 && j < n && $('#vp-i' + j).hidden) j += dir; if (j < 0 || j >= n) return; select(j, {focus: true}); };
  }
  S.paragraphs.forEach(p => {
    const li = $('#vp-i' + p.i); if (!li) return; const t = label(p).split(' ').slice(0, 16).join(' '), tt = $('.vp-item__t', li);
    if (tt.textContent !== t) { tt.textContent = t; li.title = `${p.i + 1}. ${label(p)}`.slice(0, 300); }
    const w = $('.vp-chipw', li), k = p.status + (p.heard || '');
    if (w.dataset.st !== k) { const was = w.dataset.st; w.dataset.st = k; w.innerHTML = chip(p.status); li.setAttribute('aria-label', `Paragraph ${p.i + 1}: ${WORD[p.status]}. ${li.title}`); if (was != null && was !== '') anim(w, [{opacity: 0, transform: 'translateY(4px)'}, {opacity: 1, transform: 'none'}], {duration: 200}); }
    li.setAttribute('aria-selected', String(p.i === sel)); li.tabIndex = p.i === sel ? 0 : -1;
  });
  $('#vp-rn').textContent = `${S.counts.audio} of ${n}`;
  drawFilters(); applyFilter();
}
function select(i, o) {
  o = o || {}; if (!S || i < 0 || i >= S.paragraphs.length) return;
  if (editing && i !== sel) cancelEdit();
  const first = sel !== i; sel = i; if (first) call({op: 'select', i}).then(() => { });
  S.selected = i; drawRail(); showPara(first); const li = $('#vp-i' + i); if (li) { li.scrollIntoView({block: 'nearest'}); if (o.focus) li.focus({preventScroll: true}); }
  if (first) detailLoad(i);
}
async function detailLoad(i) { const r = await call({op: 'state'}); if (r.state && alive()) { const keep = lt; apply(r.state, true); lt = keep; } }

// ------------------------------------------------------------------ the selected paragraph
function curUrl() { const d = S.detail; return d && d.i === sel ? (d.audio || (d.old && d.old.url)) : null; }
function showPara(changed) {
  const p = para(sel); if (!p) return; const d = S.detail && S.detail.i === sel ? S.detail : null;
  const same = selShown === sel; selShown = sel;
  $('#vp-eye').textContent = `Paragraph ${sel + 1} of ${S.paragraphs.length}` + (p.duration ? ` · ${fmt(p.duration)}` : '');
  if (!editing) { const t = $('#vp-text'); const txt = p.text.replace(/\r/g, ''); if (t.dataset.t !== txt) { t.dataset.t = txt; t.innerHTML = esc(txt).replace(/\[\s*pause[^\]]*\]/gi, m => `<mark>${m}</mark>`); if (changed && same === false) anim(t, [{opacity: 0, transform: 'translateY(6px)'}, {opacity: 1, transform: 'none'}], {duration: 240}); } }
  const hl = $('#vp-hints'); const hints = d ? d.hints : []; const spoken = d && d.spoken;
  hl.hidden = !(hints.length || spoken); hl.innerHTML = (spoken ? `<li>${VS.icon('info', 13)}<span><b>How it will be read</b> ${esc(spoken)}</span></li>` : '') + hints.map(h => `<li>${VS.icon('info', 13)}<span>${esc(h)}</span></li>`).join('');
  loadAudio(); drawWave(); drawPlayerNote(); drawBanner(); drawActs(); drawHeard(); drawTakes();
}
function loadAudio() {
  const d = S.detail && S.detail.i === sel ? S.detail : null; const a = d ? (d.audio || (d.old && d.old.url)) : null; const u = a ? fileURL(a) : '';
  if (playingTake) return;
  if (u && au.dataset.u !== u) { const was = au.paused; au.src = u; au.dataset.u = u; au.playbackRate = speed(); au.load(); setPlaying(false); if (!was && lt && lt.on) au.play().catch(() => { }); }
  else if (!u && au.dataset.u) { au.pause(); au.removeAttribute('src'); au.dataset.u = ''; au.load(); setPlaying(false); }
  R.wavein.dataset.u = u;
}
function drawWave() {
  const d = S.detail && S.detail.i === sel ? S.detail : null, p = para(sel), box = $('#vp-wave'), inn = $('#vp-wavein'), e = $('#vp-wave-e');
  const peaks = d && d.audio ? d.peaks : (d && d.old ? d.old.peaks : null); const have = !!(d && (d.audio || d.old));
  const key = peaks ? 'p' + peaks.length + ':' + peaks.slice(0, 8).join(',') : have ? 'flat' : 'none';
  const nb = Math.max(48, Math.min(260, Math.floor((box.clientWidth || 480) / 6)));                  // as many bars as fit (6 px each), so the wave fills the card at 1920 too
  const fitp = a => { if (!a) return null; if (a.length === nb) return a; return Array.from({length: nb}, (_, i) => { const s0 = Math.floor(i * a.length / nb), s1 = Math.max(s0 + 1, Math.floor((i + 1) * a.length / nb)); let m = 0; for (let k = s0; k < s1 && k < a.length; k++) m = Math.max(m, a[k]); return m; }); };
  if (inn.dataset.k !== key + '|' + nb) { inn.dataset.k = key + '|' + nb; inn.innerHTML = ''; wave = null; if (peaks) wave = VS.motion.wave(inn, fitp(peaks)); else if (have) wave = VS.motion.wave(inn, Array.from({length: nb}, (_, i) => 0.25 + 0.2 * Math.abs(Math.sin(i / 5)))); }
  box.classList.toggle('is-empty', !have); box.classList.toggle('is-old', !!(d && !d.audio && d.old)); box.setAttribute('aria-disabled', String(!have));
  e.textContent = p && p.status === 'generating' ? 'Making this clip…' : p && p.status === 'failed' ? 'No audio: it failed' : 'No audio yet · Make clip';
  const off = !have; $('#vp-play').disabled = off; if (off) { $('#vp-play').setAttribute('data-vs-tip', 'Make this clip first'); $('#vp-play').setAttribute('aria-describedby', 'vp-why'); } else { dropTip($('#vp-play')); $('#vp-play').removeAttribute('aria-describedby'); }
  timeLabel();
}
const speed = () => { const v = +(Studio.prefs && Studio.prefs.listen_speed) || 1; return SPEEDS.includes(v) ? v : 1; };
function timeLabel() { const a = playingTake ? auT : au; const dur = isFinite(a.duration) && a.duration ? a.duration : (S && S.detail && S.detail.audio ? (para(sel).duration || 0) : 0); const t = a.currentTime || 0; $('#vp-time').textContent = `${fmt1(t)} / ${fmt1(dur)}`; const f = dur ? Math.min(1, t / dur) : 0; if (wave && !playingTake) wave.set(f); const w = $('#vp-wave'); w.setAttribute('aria-valuenow', String(Math.round(f * 100))); w.setAttribute('aria-valuetext', `${fmt1(t)} of ${fmt1(dur)}`); }
function setPlaying(on_) { const sw = $('#vp-play .vs-swap'); sw.dataset.state = on_ ? 'pause' : 'play'; $('#vp-play').setAttribute('aria-label', on_ ? 'Pause' : 'Play'); $('#vp-play').setAttribute('aria-pressed', on_ ? 'true' : 'false'); $('#vp-play').dataset.playing = on_ ? '1' : ''; $('#vp-player').dataset.playing = on_ ? '1' : ''; }
function togglePlay() { if (!curUrl() && !playingTake) { toast('info', 'Nothing to play yet', 'Make this clip first.'); return; } const a = playingTake ? auT : au; if (a.paused) { stopTakes(true); au.playbackRate = speed(); au.play().then(() => setPlaying(true)).catch(e => playFail(e)); } else { a.pause(); setPlaying(false); } }
function playFail(e) { if (e && e.name === 'NotAllowedError') { toast('info', 'The browser blocked playback', 'Press Play again.'); return; } const p = $('#vp-pnote'); p.dataset.err = '1'; p.innerHTML = `${VS.icon('blocked', 14)}<span>This clip cannot be played. It may be damaged. Make it again.</span>`; setPlaying(false); if (lt) ltStop('This clip could not be played.'); }
function seek(dt, abs) { const a = playingTake ? auT : au; if (!isFinite(a.duration)) return; a.currentTime = Math.max(0, Math.min(a.duration, abs != null ? abs * a.duration : a.currentTime + dt)); timeLabel(); }

// ------------------------------------------------------------------ status line, banner, buttons
function runningNow() { return S && (S.engine.state === 'running' || S.engine.state === 'pausing'); }
function elapsedOf(i) { const j = S.queue.rows.find(r => r.pi === i && r.state === 'running'); return j ? j.elapsed : 0; }
function drawPlayerNote() {
  const p = para(sel), d = S.detail && S.detail.i === sel ? S.detail : null, n = $('#vp-pnote'); n.dataset.err = '';
  const key = p.status + '|' + (p.duration || '') + '|' + (p.note || '') + (d && d.old ? 'o' : '') + (online() ? '' : 'x') + (S.warm && S.warm.loading ? 'w' : '') + vname(S.video.voice);
  if (p.status === 'generating') {
    if (n.dataset.k !== key) { n.dataset.k = key; const warm = S.warm && S.warm.loading; n.innerHTML = `<span class="vs-working" role="status"><span class="vs-working__eq" aria-hidden="true"><i></i><i></i><i></i><i></i><i></i></span><span id="vp-verb">${online() ? (warm ? 'Loading the voice model' : 'Remaking with ' + esc(vname(S.video.voice))) : 'Status unknown while offline'}</span><span class="vp-clock vs-num" id="vp-clock">0:00</span></span><span class="vp-pl__r">${online() ? (d && d.old ? 'Old take plays until the new one is ready' : (warm ? 'The first clip loads the voice' : '')) : 'No countdown while the server cannot be reached'}</span>`; if (!online()) $('.vs-working', n).classList.add('is-off'); }
    drawClock();
  } else if (n.dataset.k !== key) {
    n.dataset.k = key;
    if (p.status === 'failed') n.innerHTML = `<span class="vp-bad">${VS.icon('blocked', 14)}No audio: it failed.</span>`;
    else if (p.status === 'stale') n.textContent = d && d.old ? (p.stale && p.stale.why === 'voice' ? 'The old take plays: it was made with the old voice.' : p.stale && p.stale.why === 'settings' ? 'The old take plays: it was made from other text or voice settings.' : 'The old take plays: it was made from the older text.') : 'Made from the older text.';
    else if (p.status === 'damaged') n.innerHTML = `<span class="vp-bad">${VS.icon('blocked', 14)}This clip's file is damaged: it cannot be read.</span>`;
    else if (p.has_audio) n.textContent = `Clip ${fmt1(p.duration)} from the current text.` + (p.note ? ' ' + p.note : '');
    else n.textContent = 'No audio yet for this paragraph.';
  }
}
function drawClock() { const c = $('#vp-clock'); if (!c) return; c.textContent = online() ? fmt1(elapsedOf(sel) + (Date.now() - (S._at || Date.now())) / 1000) : 'unknown'; }
function drawBanner() {
  const p = para(sel), slot = $('#vp-banner'), want = p.status === 'stale' ? 'stale' : p.status === 'failed' ? 'failed' : p.status === 'damaged' ? 'damaged' : p.status === 'redo' ? 'redo' : '';
  const ekey = want === 'failed' && p.error ? p.error.raw : '', cur = slot.firstElementChild;
  if (cur && cur.dataset.k === want && (cur.dataset.e || '') === ekey && (cur.dataset.w || '') === (p.stale && p.stale.why || '')) return;
  if (cur) cur.remove();
  if (!want) return;
  const b = document.createElement('div'); b.dataset.k = want; b.dataset.e = ekey; b.dataset.w = p.stale && p.stale.why || ''; b.className = 'vp-banner'; b.setAttribute('role', want === 'failed' ? 'alert' : 'status');
  if (want === 'stale') b.innerHTML = `${VS.icon('stale', 16)}<span class="vp-banner__t">${p.stale && p.stale.why === 'voice' ? 'This clip was made with the old voice.' : p.stale && p.stale.why === 'settings' ? 'The text or the voice settings changed after this clip was made.' : 'The text changed after this clip was made.'} Make it again before you continue.</span><button class="vs-btn vs-btn--secondary vs-btn--sm" type="button" data-need-server data-a="remake">Remake</button>${p.can_undo ? '<button class="vs-btn vs-btn--ghost vs-btn--sm" type="button" data-need-server data-a="undo">Undo edit</button>' : ''}`;
  else if (want === 'damaged') b.innerHTML = `${VS.icon('blocked', 16)}<span class="vp-banner__t"><strong>Damaged clip</strong> The file of this clip cannot be read, so it does not count as made. Make it again.</span><button class="vs-btn vs-btn--secondary vs-btn--sm" type="button" data-need-server data-a="remake">Make again</button>`;
  else if (want === 'redo') b.innerHTML = `${VS.icon('flagged', 16)}<span class="vp-banner__t">You marked this clip: redo. Listen-through stops here until you make it again.</span><button class="vs-btn vs-btn--secondary vs-btn--sm" type="button" data-need-server data-a="remake">Remake</button>`;
  else b.innerHTML = `${VS.icon('blocked', 16)}<div class="vp-banner__t"><strong>Audio failed</strong> ${esc(p.error ? p.error.msg : 'The voice model stopped with an error.')}<details class="vp-det"><summary>Details</summary><code>${esc(p.error ? p.error.raw : '')}</code></details></div><button class="vs-btn vs-btn--secondary vs-btn--sm" type="button" data-need-server data-a="remake">Retry</button>`;
  slot.appendChild(b); anim(b, [{opacity: 0, transform: 'translateY(-6px)'}, {opacity: 1, transform: 'none'}], {duration: 260});
  $$('[data-a=remake]', b).forEach(x => x.onclick = () => makeClip(sel, true)); $$('[data-a=undo]', b).forEach(x => x.onclick = () => undoEdit());
  syncNeeds();
}
function drawActs() {
  const p = para(sel), run = runningNow(), off = !online(), making = p.status === 'generating', eng = S.engine;
  const stale = S.paragraphs.filter(x => x.status === 'stale').length, rest = S.paragraphs.filter(x => !x.has_audio).length;
  const mk = $('#vp-make'); mk.classList.toggle('is-making', making);
  const verb = p.status === 'damaged' ? 'Make again' : p.has_audio || p.status === 'stale' ? 'Remake clip' : 'Make clip'; if (!making) $('#vp-make-l').textContent = verb; else $('#vp-make-l').textContent = 'Making…';
  const whyMake = off ? NEEDS : run && !making ? 'A clip is being made. Wait for it or press Stop queue.' : making ? 'This clip is being made.' : '';
  need(mk, !whyMake, whyMake); mk.setAttribute('aria-busy', String(making));
  const all = $('#vp-all'); $('#vp-all-l').textContent = `Make all that are left (${rest})`; need(all, !off && !run && rest > 0, off ? NEEDS : run ? 'Clips are being made.' : 'Every paragraph already has audio.');
  const st = $('#vp-stale'); need(st, !off && !run && stale > 0, off ? NEEDS : run ? 'Clips are being made.' : 'No clip is stale.'); $('span', st).textContent = stale ? `Remake stale (${stale})` : 'Remake stale';
  const ls = $('#vp-listen'); const nAud = S.paragraphs.filter(x => x.has_audio).length; need(ls, nAud > 0, 'Make at least one clip first.'); $('#vp-listen-l').textContent = lt && lt.on ? 'Stop listening' : 'Listen through';
  const sp = $('#vp-stop'); sp.hidden = false; $('#vp-stop-l').textContent = run && eng.stopping ? 'Stop now' : 'Stop queue'; need(sp, run && !off, off ? NEEDS : 'Nothing is being made.');
  const heard = $('#vp-heard'); $$('.vs-seg__opt', heard).forEach(b => { b.disabled = !p.has_audio && b.dataset.value !== ''; if (b.disabled) { b.setAttribute('data-vs-tip', 'Make the clip first, then mark it.'); } else dropTip(b); b.classList.toggle('is-dis', b.disabled); });
  drawCombo();
  syncNeeds();
}
function drawHeard() { const p = para(sel); setSeg('vp-heard', p.heard || ''); const seg = $('#vp-heard'); seg.dataset.value = p.heard || ''; }
function syncNeeds() { const off = !online(); $$('[data-need-server]').forEach(b => { if (off) { b.disabled = true; b.setAttribute('data-vs-tip', NEEDS); b.setAttribute('aria-describedby', 'vp-why'); } }); }

// ------------------------------------------------------------------ takes
function drawTakes() {
  const d = S.detail && S.detail.i === sel ? S.detail : null, box = $('#vp-takes'); const tl = d ? d.takes : [];
  const key = JSON.stringify(tl.map(t => [t.id, t.current, t.usable])) + (online() ? '' : 'x') + (runningNow() ? 'r' : '') + (playingTake || '');
  if (box.dataset.k === key) return; box.dataset.k = key;
  if (!tl.length) { box.innerHTML = `<p class="vp-note">No takes yet. Each clip you make is kept here (up to 3).</p>`; return; }
  box.innerHTML = tl.slice().reverse().map(t => `<div class="vp-take" data-cur="${t.current ? 1 : ''}" data-id="${t.id}"><span class="vp-take__g" aria-hidden="true">${t.current ? VS.icon('check', 14) : '<i></i>'}</span><span class="vp-take__t">Take ${t.id}${t.current ? ' · current' : ''}</span><span class="vp-take__m vs-num">seed ${t.seed == null ? '–' : t.seed} · ${fmt1(t.duration)}${t.usable ? '' : ' · other text or voice'}</span>
    <span class="vp-take__b"><button class="vs-btn vs-btn--ghost vs-btn--sm" type="button" data-a="play" data-vs-offline-ok aria-label="Play take ${t.id}">${playingTake === t.id ? 'Pause' : 'Play'}</button>${t.current ? '' : `<button class="vs-btn vs-btn--ghost vs-btn--sm" type="button" data-a="use" data-need-server>Use this</button><button class="vs-btn vs-btn--ghost vs-btn--sm" type="button" data-a="del" data-need-server aria-label="Delete take ${t.id}">Delete</button>`}</span></div>`).join('');
  $$('.vp-take', box).forEach(row => { const id = +row.dataset.id, t = tl.find(x => x.id === id);
    $('[data-a=play]', row).onclick = () => playTake(t);
    const u = $('[data-a=use]', row); if (u) { u.onclick = () => useTake(t); if (!t.usable) need(u, false, 'This take was made from earlier text or another voice.'); else if (runningNow()) need(u, false, 'A clip is being made.'); }
    const x = $('[data-a=del]', row); if (x) x.onclick = () => delTake(t); });
  syncNeeds();
}
function playTake(t) { if (!t.url) return; if (playingTake === t.id && !auT.paused) { auT.pause(); playingTake = null; $('#vp-takes').dataset.k = ''; drawTakes(); return; } au.pause(); setPlaying(false); stopTakes(true); playingTake = t.id; auT.src = fileURL(t.url); auT.playbackRate = speed(); auT.play().catch(playFail); $('#vp-takes').dataset.k = ''; drawTakes(); }
function stopTakes(quiet) { if (playingTake != null) { auT.pause(); playingTake = null; if (!quiet) { $('#vp-takes').dataset.k = ''; drawTakes(); } else $('#vp-takes').dataset.k = ''; } }
async function useTake(t) { const r = await save({op: 'use_take', i: sel, take: t.id}); if (r.ok === false) { toast('error', 'Could not use that take', r.error); return; } if (r.toast) toast(r.toast.kind, r.toast.text); stopTakes(true); if (r.state) apply(r.state); }
async function delTake(t) { const r = await save({op: 'delete_take', i: sel, take: t.id}); if (r.ok === false) { toast('error', 'Could not delete the take', r.error); return; } if (r.state) apply(r.state); }

// ------------------------------------------------------------------ actions
async function makeClip(i, redo) {
  if (!online()) return; const p = para(i); if (!p) return;
  if (p.has_audio && !redo && !confirmRemake) { /* Remake clip: the clip becomes an older take */ }
  const mk = $('#vp-make'); mk.classList.add('is-making'); mk.setAttribute('aria-busy', 'true'); $('#vp-make-l').textContent = 'Making…';
  const r = await save({op: 'make', i, redo: !!(redo || p.has_audio)}, {retry: true});
  if (r.ok === false) { mk.classList.remove('is-making'); mk.setAttribute('aria-busy', 'false'); if (/being made right now/.test(r.error || '') && runningNow()) return; inlineErr(r.error); drawActs(); return; }
  runStart = null; if (r.state) apply(r.state); pollSoon();
}
const confirmRemake = true;
function inlineErr(t) { const n = $('#vp-pnote'); n.dataset.err = '1'; n.dataset.k = 'err'; n.innerHTML = `<span class="vp-bad">${VS.icon('blocked', 14)}${esc(t || 'Something went wrong.')}</span>`; }
async function makeAll() { if (!online()) return; const r = await save({op: 'make_all'}, {retry: true}); if (r.ok === false) { toast('error', 'Could not start', r.error); return; } if (r.state) apply(r.state); pollSoon(); }
async function makeStale() { if (!online()) return; const r = await save({op: 'make_stale'}, {retry: true}); if (r.ok === false) { toast('error', 'Could not start', r.error); return; } if (r.state) apply(r.state); pollSoon(); }
async function stopQueue() { const r = await call({op: 'stop'}); if (r.ok === false) { toast('error', 'Could not stop', r.error); return; } if (r.state) apply(r.state); }
async function heardSet(mark) { const p = para(sel); if (!p || !p.has_audio) { toast('info', 'Make the clip first', 'Then you can mark it.'); return; } const cur = p.heard || null; const m = mark === cur ? null : mark; const r = await save({op: 'heard', i: sel, mark: m}); if (r.ok === false) { toast('error', 'Not saved', r.error); return; } if (r.state) apply(r.state); }
async function undoEdit() { const r = await save({op: 'undo', i: sel}); if (r.ok === false) { toast('error', 'Nothing to undo', r.error); return; } if (r.state) apply(r.state); }
function pollSoon() { setTimeout(() => { if (alive()) poll(); }, 350); }
function nextAttention() { const n = S.paragraphs.length; for (let k = 1; k <= n; k++) { const i = (sel + k) % n, p = S.paragraphs[i]; if (['no audio', 'stale', 'failed', 'redo', 'to hear'].includes(p.status)) { select(i, {focus: false}); return; } } toast('ok', 'Nothing needs attention', 'Every clip is made and heard.'); }

// ------------------------------------------------------------------ edit text
function startEdit() { if (!para(sel) || !online()) return; if (editing) return; editing = true; const p = para(sel), ta = $('#vp-ta'); $('#vp-text').hidden = true; $('#vp-editor').hidden = false; ta.value = p.text; fit(ta); ta.focus(); ta.setSelectionRange(ta.value.length, ta.value.length); anim($('#vp-editor'), [{opacity: 0, transform: 'translateY(4px)'}, {opacity: 1, transform: 'none'}], {duration: 200}); $('#vp-edit').setAttribute('aria-pressed', 'true'); }
function cancelEdit() { if (!editing) return; editing = false; $('#vp-editor').hidden = true; $('#vp-text').hidden = false; $('#vp-edit').setAttribute('aria-pressed', 'false'); $('#vp-text').focus({preventScroll: true}); }
const fit = ta => { ta.style.height = 'auto'; ta.style.height = Math.min(ta.scrollHeight + 2, 420) + 'px'; };
async function saveEdit() {
  const ta = $('#vp-ta'), text = ta.value.trim(), p = para(sel); if (!p) return; if (text === p.text.trim()) { cancelEdit(); return; }
  const had = p.has_audio; const r = await save({op: 'edit', i: sel, text}); if (r.ok === false) { const n = $('#vp-edit-n'); n.textContent = r.error || 'Not saved.'; n.dataset.err = '1'; return; }
  cancelEdit(); if (r.state) apply(r.state); if (had) { toast('info', `Paragraph ${sel + 1} changed`, 'Its clip is stale. Press Remake to make it again.'); }
}

// ------------------------------------------------------------------ voice select + side panel
function drawVoice() {
  const box = $('#vp-vsel'), cur = S.video.voice, off = !online(); const key = JSON.stringify(S.voices.map(v => [v.id, v.name, v.ready, v.consent, v.sample_s]));
  if (box.dataset.k !== key) {
    box.dataset.k = key; if (box._list) box._list.remove();                       // the kit moves a select's list into its layer when it opens: remove the old one when the select is rebuilt
    const opts = S.voices.map(v => `<div role="option" data-value="${esc(v.id)}"${v.id === cur ? ' data-selected' : ''} data-label="${esc(v.name)}">${esc(v.name)}<small>${v.sample_s ? fmt(v.sample_s) + ' sample' : 'sample'} · ${v.consent ? 'consent noted' : 'no consent note'} · ${v.ready ? 'words confirmed' : 'needs transcript'}</small></div>`).join('');
    box.innerHTML = `<div class="vs-select" data-vs="select" id="vp-vs" data-placeholder="No voice"><span class="vs-select__label">Voice</span><button class="vs-select__btn" type="button"><span class="vs-select__val"></span><span class="vs-select__chev" data-vs-icon="chevron"></span></button><div class="vs-list">${opts}</div></div>`;
    VS.init(box); const el = $('#vp-vs'); box._list = $('.vs-list', el); box._list.setAttribute('data-vp-list', '1'); el.addEventListener('vs:change', e => changeVoice(e.detail.value));
  }
  const el = $('#vp-vs'); if (el && el.vs && cur && el.vs.get() !== cur) el.vs.set(cur);
  const b = $('.vs-select__btn', el); if (b) { b.disabled = off; if (off) b.setAttribute('data-vs-tip', NEEDS); else dropTip(b); }
}
const revertVoice = () => { const el = $('#vp-vs'); if (el && el.vs) el.vs.set(S.video.voice); };
async function changeVoice(id) {
  if (!id || id === S.video.voice) return; const had = S.paragraphs.filter(p => p.has_audio).length;
  const go_ = async () => { const r = await save({op: 'voice', voice: id}); if (r.ok === false) { toast('error', 'The voice was not changed', r.error); revertVoice(); return; } if (r.toast) toast(r.toast.kind, r.toast.text); if (r.state) apply(r.state); };
  if (!had) { go_(); return; }
  confirmDialog({title: 'Change the voice?', body: `${plural(had, 'clip')} made with ${vname(S.video.voice)} will be marked stale. Nothing is deleted: the old clips stay as takes and keep playing until you make the new ones.`, ok: 'Change voice', onok: go_, oncancel: revertVoice});
}
function confirmDialog(o) {
  const dh = document.body, prev = document.activeElement; const d = document.createElement('div'); d.className = 'vp-confirm'; d.setAttribute('role', 'dialog'); d.setAttribute('aria-modal', 'true'); d.setAttribute('aria-label', o.title);
  d.innerHTML = `<div class="vp-confirm__b"><h3>${esc(o.title)}</h3><p>${esc(o.body)}</p><div class="vp-confirm__f"><button class="vs-btn vs-btn--ghost" type="button" data-x data-vs-offline-ok>Cancel</button><button class="vs-btn vs-btn--primary" type="button" data-ok data-vs-offline-ok>${esc(o.ok)}</button></div></div>`;
  const close = ok => { d.remove(); document.removeEventListener('keydown', key, true); if (prev && prev.focus) prev.focus(); ok ? o.onok() : o.oncancel && o.oncancel(); };
  const key = e => { if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); close(false); } else if (e.key === 'Tab') { const f = $$('button', d); const a = document.activeElement; if (e.shiftKey && a === f[0]) { e.preventDefault(); f[f.length - 1].focus(); } else if (!e.shiftKey && a === f[f.length - 1]) { e.preventDefault(); f[0].focus(); } } };
  document.addEventListener('keydown', key, true); dh.appendChild(d); $('[data-x]', d).onclick = () => close(false); $('[data-ok]', d).onclick = () => close(true); $('[data-x]', d).focus(); anim(d, [{opacity: 0}, {opacity: 1}], {duration: 160});          // Cancel is the default focus (MAIN Q8)
}
function drawSide() {
  const c = S.counts, n = c.n, run = runningNow(), off = !online();
  $('#vp-pt').textContent = `${c.audio} of ${n} clips ready`;
  const rem = n - c.audio, eng = S.engine; let sub = '';
  if (off && run) sub = 'Status unknown while offline'; else if (run) sub = `${plural(S.queue.waiting.length + (eng.current != null ? 1 : 0), 'clip')} left in this run` + (eng.eta_s != null ? `, done about ${new Date(Date.now() + eng.eta_s * 1000).toTimeString().slice(0, 5)}` : ''); else if (rem) sub = `${plural(rem, 'clip')} without current audio`; else sub = c.heard < n ? `${n - c.heard} not heard yet (optional)` : 'Every clip is made and heard back';
  $('#vp-ps').textContent = sub;
  const ring = $('#vp-ring'); ring.innerHTML = `<svg viewBox="0 0 36 36" width="36" height="36"><circle cx="18" cy="18" r="15" fill="none" stroke="var(--vs-line2)" stroke-width="3"/><circle class="vp-ring__f" cx="18" cy="18" r="15" fill="none" stroke="${c.audio === n ? 'var(--vs-ok)' : 'var(--vs-clay)'}" stroke-width="3" stroke-linecap="round" pathLength="100" stroke-dasharray="${(n ? 100 * c.audio / n : 0).toFixed(1)} 100" transform="rotate(-90 18 18)"/></svg>`;
  VS.progress($('#vp-bar'), n ? c.audio / n : 0); $('#vp-bar').setAttribute('aria-valuenow', String(Math.round(n ? 100 * c.audio / n : 0)));
  drawQueue();
  const made = S.paragraphs.reduce((a, p) => a + (p.has_audio ? (p.duration || 0) : 0), 0);
  $('#vp-facts').innerHTML = `<div><dt>This clip</dt><dd class="vs-num">${para(sel).has_audio ? fmt1(para(sel).duration) : 'not made'}</dd></div><div><dt>Made so far</dt><dd class="vs-num">${made ? fmt1(made) : '–'}<small> (${c.audio} of ${n})</small></dd></div><div><dt>Heard back</dt><dd class="vs-num">${c.heard} of ${n}</dd></div>`;
  const st_ = S.settings || {}, soft = [], inR = (v, a, b) => typeof v !== 'number' || (v >= a && v <= b);
  if (!inR(st_.steps, 4, 30)) soft.push(`Quality passes ${st_.steps} is outside the 4 to 30 that VoxCPM recommends.`); if (!inR(st_.cfg, 1.0, 3.0)) soft.push(`Voice similarity ${st_.cfg} is outside the 1.0 to 3.0 that VoxCPM recommends.`);
  const sf = $('#vp-soft'); sf.hidden = !soft.length; if (soft.length) sf.innerHTML = `${VS.icon('info', 13)}<span>${esc(soft.join(' '))} Allowed, but untested with this app.${info('VoxCPM documents 4 to 30 passes and a similarity of 1.0 to 3.0. The settings accept wider values; check the clip by ear.', 'voice-range')}</span>`;
  const vn = $('#vp-vnote'); const warm = S.warm; vn.textContent = warm && warm.known && !warm.loaded && !warm.loading && !run ? 'The first clip loads the voice' + (warm.load_s ? ` (it took ${Math.round(warm.load_s)} s last time)` : '') + '. Changing the voice marks all clips stale; you choose when to remake.' : 'Changing the voice marks all clips stale; you choose when to remake.';
}
function drawQueue() {
  const q = S.queue, box = $('#vp-queue'), off = !online();
  const rows = q.rows.map(r => ({pi: r.pi, st: r.state, t: r.elapsed})), key = JSON.stringify(rows.map(r => [r.pi, r.st])) + q.waiting.join(',') + (off ? 'x' : '');
  if (box.dataset.k !== key) {
    box.dataset.k = key;
    if (!rows.length && !q.waiting.length) { box.innerHTML = `<p class="vp-note">Nothing in the queue.</p>`; }
    else box.innerHTML = rows.map(r => { const word = off && r.st === 'running' ? 'unknown' : ({running: 'making', done: 'done', failed: 'failed', stopped: 'stopped'}[r.st] || r.st); const ic = r.st === 'done' ? VS.icon('check', 13) : r.st === 'failed' ? VS.icon('blocked', 13) : r.st === 'running' ? '<span class="vs-working__eq vp-eq" aria-hidden="true"><i></i><i></i><i></i></span>' : VS.icon('minus', 13);
      return `<div class="vp-qrow" data-st="${r.st}" data-pi="${r.pi}"><span class="vp-qrow__g" aria-hidden="true">${ic}</span><span>Para ${r.pi + 1} · ${word}</span><span class="vp-qrow__t vs-num">${off && r.st === 'running' ? 'unknown' : fmt1(r.t)}</span></div>`; }).join('')
      + (q.waiting.length ? `<div class="vp-qrow" data-st="queued"><span class="vp-qrow__g" aria-hidden="true">${VS.icon('minus', 13)}</span><span>${plural(q.waiting.length, 'more clip')} waiting</span><span class="vp-qrow__t"></span></div>` : '');
  }
  $$('.vp-qrow[data-st=running] .vp-qrow__t', box).forEach(e => { e.textContent = off ? 'unknown' : fmt1(elapsedOf(+e.parentNode.dataset.pi) + (Date.now() - (S._at || Date.now())) / 1000); });
}

// ------------------------------------------------------------------ apply a state
function apply(st, keepLT) {
  if (!alive()) return;
  const first = !S; const prev = S; S = Object.assign({_at: Date.now()}, st); S._at = Date.now();
  $('#vp-closed').hidden = !!st.open;                                                          // no video open (another tab started a new one): an overlay, the page itself stays intact for when a video opens again
  if (!st.open) { const sk = $('#vp-skel'); if (sk) sk.hidden = true; return; }
  if (first || prev && prev.video && prev.video.path !== st.video.path) { sel = st.selected; filter = st.filter || 'all'; selShown = -1; }
  $('#vp-skel').hidden = true; $('#vp-body').hidden = false; R.root.removeAttribute('data-loading');
  if (prev && prev.settings && st.settings && !window.__vpSoftSeen && (prev.settings.steps !== st.settings.steps || prev.settings.lock_seed !== st.settings.lock_seed)) { window.__vpSoftSeen = 1; toast('info', 'Voice setting changed', 'Quality passes and "keep the same seed" do not remake clips. Press Remake clip on a paragraph to hear the difference.'); }
  if (prev && st.paragraphs) st.paragraphs.forEach(p => { const was = prevStatus[p.i]; if (was && was !== p.status) onTransition(p, was); prevStatus[p.i] = p.status; }); else st.paragraphs.forEach(p => { prevStatus[p.i] = p.status; });
  if (sel >= st.paragraphs.length) sel = st.paragraphs.length - 1;
  drawRail(); drawVoice(); showPara(first); drawSide(); drawRun(); loadedOnce = true; 
}
function onTransition(p, was) {
  if (p.status === 'generating') { const li = $('#vp-i' + p.i); if (li) anim(li, [{backgroundColor: 'rgba(208,138,92,.18)'}, {backgroundColor: 'rgba(208,138,92,0)'}], {duration: 600}); }
  if (was === 'generating' && (p.status === 'to hear' || p.status === 'heard')) { const li = $('#vp-i' + p.i); if (li) anim(li, [{backgroundColor: 'rgba(208,138,92,.22)'}, {backgroundColor: 'rgba(208,138,92,0)'}], {duration: 220}); const w = $('.vp-chipw', li || document.body); if (w) anim(w, [{transform: 'scale(.9)'}, {transform: 'none'}], {duration: 300}); }
  if (was === 'generating' && p.status === 'failed') toast('error', `Paragraph ${p.i + 1} failed`, p.error ? p.error.msg : 'The voice model stopped with an error.');
}
let doneTitleT = 0;
function drawRun() {
  const run = runningNow(), e = S.engine; Studio.busyLocal = run;
  if (run) { if (runStart == null) runStart = S.counts.audio; const done = Math.max(0, S.counts.audio - runStart), total = done + (e.current != null ? 1 : 0) + S.queue.waiting.length; lastRunN = total; Studio.title && Studio.title(`Making audio ${done + 1}/${total}`); clearTimeout(doneTitleT); }
  else if (runStart != null) { runStart = null; Studio.title && Studio.title('Audio ready'); doneTitleT = setTimeout(() => Studio.title && Studio.title(''), 6000); if (e.state === 'done' || S.counts.audio === S.counts.n) Studio.chime && Studio.chime(); comboCheck(); }
  R.root.dataset.run = run ? '1' : '';
}

// ------------------------------------------------------------------ listen-through
function drawCombo() { const b = document.getElementById('vp-combo'); if (!b) return; const rest = S.paragraphs.filter(p => !p.has_audio).length, off = !online(), run = runningNow(); b.querySelector('span').textContent = rest ? 'Make rest, then listen through' : 'Listen through'; need(b, !off && !run && (rest > 0 || S.paragraphs.some(p => p.has_audio)), off ? NEEDS : run ? 'Clips are being made.' : 'Make at least one clip first.'); }
function mountCombo() { const fx = document.querySelector('#vs-foot .fx'); if (!fx || document.getElementById('vp-combo')) return; const b = document.createElement('button'); b.type = 'button'; b.id = 'vp-combo'; b.className = 'vs-btn vs-btn--secondary vp-combo'; b.innerHTML = `${VS.icon('play', 14)}<span>Make rest, then listen through</span>`; b.onclick = () => { if (S.paragraphs.some(p => !p.has_audio)) { combo = true; makeAll(); } else listenStart(); }; fx.after(b); }
const HELP_KEYS = [['G', 'Make this clip (Voice)'], ['H', 'Mark sounds right'], ['R', 'Mark redo'], ['N', 'Next paragraph that needs attention'], ['Space', 'Play or pause'], ['Left / Right', 'Back or forward 5 seconds'], ['L', 'Listen through'], ['E', 'Edit the text']];
function mountHelpKeys() { const dl = document.querySelector('#help-dlg .sh-rows'); if (!dl || dl.querySelector('[data-vp-key]')) return; HELP_KEYS.forEach(([k, d]) => { const r = document.createElement('div'); r.dataset.vpKey = '1'; r.innerHTML = `<dt>${esc(k)}</dt><dd>${esc(d)}</dd>`; dl.appendChild(r); }); }
function unmountHelpKeys() { document.querySelectorAll('#help-dlg [data-vp-key]').forEach(e => e.remove()); }
function unmountCombo() { const b = document.getElementById('vp-combo'); if (b) b.remove(); }
function comboCheck() { if (!combo) return; combo = false; if (S.counts.audio === S.counts.n && S.counts.failed === 0) { const i = S.paragraphs.findIndex(p => p.heard !== 'ok'); listenStart(i < 0 ? 0 : i); } else toast('warn', 'Listen-through not started', 'Some clips failed or are missing.'); }
function ltReason(p) { return !p.has_audio ? (p.status === 'stale' ? 'is stale' : p.status === 'failed' ? 'failed' : 'has no audio') : p.heard === 'redo' ? 'is marked redo' : ''; }
function listenStart(from) {
  if (!S) return; const i0 = from != null ? from : (sel); const first = S.paragraphs.findIndex((p, i) => i >= i0 && p.has_audio); if (first < 0) { toast('info', 'Nothing to listen to', 'Make a clip first.'); return; }
  lt = {on: true, n: 0}; stopTakes(true); select(first); setTimeout(() => { au.playbackRate = speed(); au.play().then(() => setPlaying(true)).catch(playFail); }, 60); drawActs(); drawLT();
}
function ltStop(msg) { if (!lt) return; lt.on = false; lt.msg = msg || 'Listening stopped.'; au.pause(); setPlaying(false); drawActs(); drawLT(); }
function ltNext() {
  const n = S.paragraphs.length; const j = sel + 1; if (j >= n) { ltStop('Listened to the end.'); lt.done = true; Studio.chime && Studio.chime(); return; }
  const p = S.paragraphs[j], why = ltReason(p);
  select(j); if (why) { ltStop(`Stopped at paragraph ${j + 1}: it ${why}.`); return; }
  lt.n++; setTimeout(() => { au.playbackRate = speed(); au.play().then(() => setPlaying(true)).catch(playFail); }, 60); drawLT();
}
function drawLT() {
  const l = $('#vp-ltline'); if (!l) return; if (!lt) { l.hidden = true; return; } l.hidden = false;
  if (lt.on) { let tail = 0; for (const p of S.paragraphs.slice(sel + 1)) { if (ltReason(p)) break; tail += p.duration || 0; } const rest = tail + Math.max(0, ((isFinite(au.duration) ? au.duration : para(sel).duration || 0) - au.currentTime)); l.dataset.k = 'on'; l.innerHTML = `${U().xi('listen', 14)}<span>Listening · paragraph ${sel + 1} of ${S.paragraphs.length} · ${fmt(rest / speed())} left at ${speed()}×</span><span class="vp-ltline__k"><kbd>H</kbd> heard <kbd>R</kbd> redo <kbd>L</kbd> stop</span>`; }
  else { l.dataset.k = 'off'; l.innerHTML = `${VS.icon(lt.done ? 'check' : 'info', 14)}<span>${esc(lt.msg || '')}</span><button class="vs-btn vs-btn--ghost vs-btn--sm" type="button" id="vp-ltx" data-vs-offline-ok>Dismiss</button>`; $('#vp-ltx').onclick = () => { lt = null; drawLT(); }; }
}

// ------------------------------------------------------------------ the new voice drawer
const DR = {open: false};
function openDrawer(o) {
  o = o && o.type ? {} : (o || {}); if (!online()) return; const dh = document.body; if (DR.open) return; DR.open = true; DR.o = o; DR.prev = o.prev || document.activeElement; DR.text = DR.text || 'The water came down out of the hills in a thin line, and the city learned to wait for it. Engineers measured every slope by eye and by hand. They set the channel a little lower at each mile, and the water never needed a pump. Read this at your normal speed, and say it as if you were telling it to a friend.';
  const d = document.createElement('div'); d.className = 'vp-drawer'; d.setAttribute('role', 'dialog'); d.setAttribute('aria-modal', 'true'); d.setAttribute('aria-labelledby', 'vp-dr-t'); DR.el = d;
  d.innerHTML = `<div class="vp-scrim" data-x></div><section class="vp-dr"><header class="vp-dr__h"><div><div class="vs-cap">Voices · new</div><h2 id="vp-dr-t">New voice</h2></div><button class="vs-ibtn vs-ibtn--outline" type="button" data-x data-vs-offline-ok aria-label="Close">${VS.icon('close', 16)}</button></header>
  <ol class="vp-steps" aria-label="Steps"><li data-s="1" aria-current="step">1 Record or import</li><li data-s="2">2 Check</li><li data-s="3">3 Name and rights</li></ol>
  <div class="vp-dr__b col"><div class="vs-seg vp-seg" data-vs="seg" role="radiogroup" aria-label="Source" id="vp-src"><i class="vs-seg__thumb"></i><button class="vs-seg__opt" type="button" role="radio" data-vs-offline-ok data-value="rec" aria-checked="true">Record</button><button class="vs-seg__opt" type="button" role="radio" data-vs-offline-ok data-value="imp" aria-checked="false">Import audio</button></div>
    <div id="vp-rec" class="vp-dsec"><div class="vs-cap">1 · Record${info('Read the words below out loud in a quiet room. The words must match what you say, because the voice model uses them to copy the style. Aim for 5 to 30 seconds of clean speech.', 'voice-record')}</div>
      <div class="vp-recbox"><div class="vp-meter" id="vp-meter" aria-hidden="true"></div><div class="vp-recrow"><button class="vs-btn vs-btn--secondary" id="vp-rbtn" type="button" data-vs-offline-ok>${U().xi('mic', 14)}<span>Start recording</span></button><span class="vp-rtime vs-num" id="vp-rtime">0:00</span><span class="vp-rlevel" id="vp-rlevel">Mic level: not started</span></div>
        <div class="vs-progress" aria-hidden="true"><i class="vs-progress__fill" id="vp-rfill" style="--p:0"></i></div><div class="vp-raim"><span>0:00</span><span>aim for 5 to 30 s</span></div>
        <label class="vs-sr" for="vp-words">Words you will read</label><textarea id="vp-words" class="vp-words" rows="6">${esc(DR.text)}</textarea><p class="vp-note">You may read anything you like: edit the words so they match exactly what you say.</p><p class="vp-merr" id="vp-merr" role="alert" hidden></p></div></div>
    <div id="vp-imp" class="vp-dsec" hidden><div class="vs-cap">1 · Import a clip</div><label class="vp-drop" id="vp-drop"><input type="file" id="vp-file" accept="audio/wav,.wav" class="vs-sr"><span>Pick a WAV file, or drop it here</span><small>Works: WAV files, a clean clip of 5 to 30 seconds. Does not work yet: MP3, FLAC, M4A and other formats (convert them to WAV first).</small></label><p class="vp-merr" id="vp-ierr" role="alert" hidden></p>
      <label class="vs-sr" for="vp-iwords">Words in the clip</label><textarea id="vp-iwords" class="vp-words" rows="4" placeholder="Type the exact words spoken in the clip"></textarea></div>
    <div class="vp-dsec"><div class="vs-cap">2 · Checks${info('The same checks the voice library uses: length, clipping, level and background noise. They guide you; a clip with a warning can still be saved.', 'voice-checks')}</div><div class="vp-checks" id="vp-checks"><p class="vp-note">Checked when you stop recording or pick a file.</p></div><audio id="vp-prev" controls hidden></audio></div>
    <div class="vp-dsec"><div class="vs-cap">3 · Name and rights</div><label class="vp-fld"><span>Voice name</span><input id="vp-vname" type="text" autocomplete="off" maxlength="60" placeholder="Narrator v3 (study)"></label>
      <label class="vs-check vp-own"><input type="checkbox" id="vp-own"><span class="vs-check__box"></span><span>This is my own voice, or I have permission to use it</span></label><p class="vp-merr" id="vp-serr" role="alert" hidden></p></div></div>
  <footer class="vp-dr__f"><button class="vs-btn vs-btn--ghost" type="button" data-x data-vs-offline-ok>Cancel</button><span class="vp-fx"></span><button class="vs-btn vs-btn--secondary" id="vp-save" type="button" data-need-server>Save to library</button><button class="vs-btn vs-btn--primary" id="vp-saveuse" type="button" data-need-server>Save and use here</button></footer></section>`;
  dh.appendChild(d); VS.init(d); anim($('.vp-dr', d), [{transform: 'translateX(24px)', opacity: 0}, {transform: 'none', opacity: 1}], {duration: 260}); anim($('.vp-scrim', d), [{opacity: 0}, {opacity: 1}], {duration: 200});
  $$('[data-x]', d).forEach(b => b.onclick = closeDrawer); $('#vp-rbtn', d).onclick = toggleRecord; $('#vp-src', d).addEventListener('vs:change', e => { const rec = e.detail.value === 'rec'; $('#vp-rec', d).hidden = !rec; $('#vp-imp', d).hidden = rec; });
  const file = $('#vp-file', d), drop = $('#vp-drop', d); file.onchange = () => file.files[0] && importFile(file.files[0]); drop.ondragover = e => { e.preventDefault(); drop.classList.add('over'); }; drop.ondragleave = () => drop.classList.remove('over'); drop.ondrop = e => { e.preventDefault(); drop.classList.remove('over'); if (e.dataTransfer.files[0]) importFile(e.dataTransfer.files[0]); };
  $('#vp-words', d).oninput = e => { DR.text = e.target.value; }; $('#vp-save', d).onclick = () => saveVoice(false); $('#vp-saveuse', d).onclick = () => saveVoice(true);
  DR.key = e => { if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); closeDrawer(); } else if (e.key === 'Tab') { const f = $$('button,input,textarea,[tabindex="0"]', d).filter(x => !x.disabled && !x.closest('[hidden]') && x.offsetParent); if (!f.length) return; const a = document.activeElement; if (e.shiftKey && a === f[0]) { e.preventDefault(); f[f.length - 1].focus(); } else if (!e.shiftKey && a === f[f.length - 1]) { e.preventDefault(); f[0].focus(); } } };
  document.addEventListener('keydown', DR.key, true); DR.data = null; DR.path = null; setTimeout(() => $('#vp-rbtn', d).focus(), 60); syncNeeds(); saveState();
  if (o.hideUse) $('#vp-saveuse', d).remove();          // opened from the Voices page: there is no video step to use it in
  if (o.file || o.source === 'imp') { const b = $('#vp-src [data-value=imp]', d); if (b) b.click(); if (o.file) setTimeout(() => importFile(o.file), 80); else setTimeout(() => { const f = $('#vp-file', d); f && f.focus(); }, 80); }
}
function drawerErr(id, t) { const e = $('#' + id, DR.el); if (!e) return; e.hidden = !t; e.textContent = t || ''; }
function closeDrawer() { if (!DR.open) return; stopRec(true); const d = DR.el, prev = DR.prev; DR.open = false; document.removeEventListener('keydown', DR.key, true); const fin = () => { d.remove(); if (prev && prev.focus && prev.isConnected) prev.focus(); }; if (reduced() || !d.animate) fin(); else { $('.vp-dr', d).animate([{transform: 'none', opacity: 1}, {transform: 'translateX(24px)', opacity: 0}], {duration: 180, easing: 'cubic-bezier(.4,0,1,1)'}).onfinish = fin; } }
// recording: PCM from an AudioContext (no MediaRecorder decode step), encoded to a 16-bit WAV in the page
const REC = {on: false};
async function toggleRecord() { if (REC.on) { stopRec(false); return; } await startRec(); }
async function startRec() {
  drawerErr('vp-merr', ''); drawerErr('vp-serr', ''); resetClip(); const btn = $('#vp-rbtn', DR.el);
  if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) { micFail('This browser or page cannot use the microphone here.'); return; }
  let stream; try { stream = await navigator.mediaDevices.getUserMedia({audio: {echoCancellation: false, noiseSuppression: false, autoGainControl: false}}); } catch (e) { micFail(e && e.name === 'NotAllowedError' ? 'The microphone is blocked for this page.' : e && e.name === 'NotFoundError' ? 'No microphone was found.' : 'The microphone could not be opened.'); return; }
  const A = window.AudioContext || window.webkitAudioContext, ctx = new A(), src = ctx.createMediaStreamSource(stream), an = ctx.createAnalyser(); an.fftSize = 512; const proc = ctx.createScriptProcessor(4096, 1, 1), mute = ctx.createGain(); mute.gain.value = 0;
  Object.assign(REC, {on: true, ctx, stream, src, proc, an, chunks: [], t0: performance.now(), peak: 0, sr: ctx.sampleRate}); src.connect(an); src.connect(proc); proc.connect(mute); mute.connect(ctx.destination);
  proc.onaudioprocess = e => { const x = e.inputBuffer.getChannelData(0); REC.chunks.push(new Float32Array(x)); };
  btn.querySelector('span').textContent = 'Stop recording'; btn.classList.add('is-rec'); drawMeter(); REC.timer = setInterval(recTick, 100); document.getElementById('vp-meter').dataset.on = '1';
}
function micFail(msg) { drawerErr('vp-merr', msg + ' Use "Import audio" and pick a WAV file instead.'); $('#vp-imp', DR.el).hidden = false; }          // both panels stay visible: the message above stays readable and the file picker is right below it
function recTick() { const s = (performance.now() - REC.t0) / 1000; $('#vp-rtime', DR.el).textContent = fmt1(s); $('#vp-rfill', DR.el).style.setProperty('--p', Math.min(1, s / 30)); const d = new Uint8Array(REC.an.fftSize); REC.an.getByteTimeDomainData(d); let pk = 0; for (const v of d) pk = Math.max(pk, Math.abs(v - 128) / 128); REC.peak = Math.max(REC.peak * 0.9, pk); const lv = pk > 0.98 ? 'too loud' : pk < 0.04 ? 'very quiet' : 'good'; $('#vp-rlevel', DR.el).textContent = 'Mic level ' + lv; if (s > 60) stopRec(false); }
function drawMeter() { const m = $('#vp-meter', DR.el); if (!m.firstChild) m.innerHTML = '<i></i>'.repeat(40); const bars = [...m.children]; const loop = () => { if (!REC.on) return; const d = new Uint8Array(REC.an.fftSize); REC.an.getByteTimeDomainData(d); let pk = 0; for (const v of d) pk = Math.max(pk, Math.abs(v - 128) / 128); bars.shift && 0; REC.hist = (REC.hist || []).concat(pk).slice(-40); bars.forEach((b, i) => { const v = (REC.hist[i - (40 - REC.hist.length)] || 0); b.style.setProperty('--h', Math.max(8, Math.round(v * 100)) + '%'); }); REC.raf = requestAnimationFrame(loop); }; loop(); }
function wavBlob(chunks, sr) { let n = 0; chunks.forEach(c => n += c.length); const buf = new ArrayBuffer(44 + n * 2), v = new DataView(buf); const W = (o, s) => { for (let i = 0; i < s.length; i++) v.setUint8(o + i, s.charCodeAt(i)); }; W(0, 'RIFF'); v.setUint32(4, 36 + n * 2, true); W(8, 'WAVE'); W(12, 'fmt '); v.setUint32(16, 16, true); v.setUint16(20, 1, true); v.setUint16(22, 1, true); v.setUint32(24, sr, true); v.setUint32(28, sr * 2, true); v.setUint16(32, 2, true); v.setUint16(34, 16, true); W(36, 'data'); v.setUint32(40, n * 2, true); let o = 44; for (const c of chunks) for (let i = 0; i < c.length; i++, o += 2) { const s = Math.max(-1, Math.min(1, c[i])); v.setInt16(o, s < 0 ? s * 0x8000 : s * 0x7fff, true); } return new Blob([buf], {type: 'audio/wav'}); }
function stopRec(discard) {
  if (!REC.on) return; REC.on = false; clearInterval(REC.timer); cancelAnimationFrame(REC.raf); try { REC.proc.disconnect(); REC.src.disconnect(); REC.stream.getTracks().forEach(t => t.stop()); REC.ctx.close(); } catch (e) { /* closing */ }
  if (discard || !DR.open) return; const btn = $('#vp-rbtn', DR.el); btn.querySelector('span').textContent = 'Record again'; btn.classList.remove('is-rec'); $('#vp-meter', DR.el).dataset.on = '';
  const blob = wavBlob(REC.chunks, REC.sr); DR.data = {blob, name: 'recording.wav', source: 'rec'}; checkClip();
}
function resetClip() {
  DR.data = null; DR.path = null; DR.checked = null; const box = $('#vp-checks', DR.el); if (box) box.innerHTML = '<p class="vp-note">Checked when you stop recording or pick a file.</p>';
  const pv = $('#vp-prev', DR.el); if (pv) { pv.pause(); if (pv.src && pv.src.startsWith('blob:')) URL.revokeObjectURL(pv.src); pv.removeAttribute('src'); pv.hidden = true; } saveState();
}
function saveState() { const ok = !!(DR.open && DR.path); ['vp-save', 'vp-saveuse'].forEach(id => { const b = $('#' + id, DR.el); if (!b) return; if (!ok) { b.disabled = true; b.setAttribute('data-vs-tip', 'Record or pick a valid clip first'); b.setAttribute('aria-describedby', 'vp-why'); } else if (online()) { b.disabled = false; dropTip(b); b.removeAttribute('aria-describedby'); } }); }
async function importFile(f) {
  resetClip();
  drawerErr('vp-ierr', ''); if (!/\.wav$/i.test(f.name) && f.type !== 'audio/wav' && f.type !== 'audio/x-wav') { drawerErr('vp-ierr', 'Only WAV files can be checked. Convert the clip to WAV first.'); return; } if (f.size > 60 * 1048576) { drawerErr('vp-ierr', 'That file is larger than 60 MB. Use a shorter clip.'); return; } if (f.size === 0) { drawerErr('vp-ierr', 'That file is empty.'); return; }
  DR.data = {blob: f, name: f.name, source: 'imp'}; checkClip();
}
async function checkClip() {
  const box = $('#vp-checks', DR.el); DR.path = null; saveState(); box.innerHTML = `<div class="vp-chk" data-st="run"><span class="vs-working"><span class="vs-working__eq" aria-hidden="true"><i></i><i></i><i></i><i></i><i></i></span><span>Checking the clip</span></span></div>`; DR.path = null;
  try { const fd = new FormData(); fd.append('files', DR.data.blob, DR.data.name); const r = await fetch(base() + '/gradio_api/upload', {method: 'POST', body: fd}); if (!r.ok) throw new Error(r.status === 413 ? 'The server refused the file as too large.' : `Upload failed (${r.status}).`); DR.path = (await r.json())[0]; } catch (e) { box.innerHTML = `<p class="vp-merr">${esc(e.message || 'The clip could not be sent.')} Try again.</p>`; DR.data = null; DR.path = null; saveState(); return; }
  const r = await call({op: 'check_clip', path: DR.path}); if (r.ok === false) { box.innerHTML = `<p class="vp-merr">${esc(r.error)}</p>`; DR.data = null; DR.path = null; saveState(); return; }
  box.innerHTML = r.rows.map(x => `<div class="vp-chk" data-ok="${x.ok ? 1 : 0}"><span class="vp-chk__g" aria-hidden="true">${x.ok ? VS.icon('check', 13) : VS.icon('flagged', 13)}</span><b>${esc(x.label)}</b><span class="vp-chk__n">${esc(x.note)}</span></div>`).join('');
  const pv = $('#vp-prev', DR.el); pv.hidden = false; pv.src = URL.createObjectURL(DR.data.blob); DR.checked = r; saveState();
}
async function saveVoice(use, replace) {
  drawerErr('vp-serr', ''); const name = $('#vp-vname', DR.el).value.trim(), own = $('#vp-own', DR.el).checked; const words = DR.data && DR.data.source === 'imp' ? $('#vp-iwords', DR.el).value.trim() : $('#vp-words', DR.el).value.trim();
  if (!DR.path) { drawerErr('vp-serr', 'Record or pick a clip first.'); return; } if (!name) { drawerErr('vp-serr', 'Give the voice a name.'); $('#vp-vname', DR.el).focus(); return; } if (!own) { drawerErr('vp-serr', 'Tick the box: this is your own voice, or you have permission to use it.'); return; } if (!words) { drawerErr('vp-serr', 'Type the exact words spoken in the clip.'); return; }
  const old = $('#vp-repl', DR.el); if (old) old.remove();
  const r = await save({op: 'save_voice', path: DR.path, name, text: words, confirmed: true, rights: true, replace: !!replace, consent: 'My own voice, or I have permission to use it.'});
  if (r.ok === false) { drawerErr('vp-serr', r.error); if (r.code === 'exists') { const b = document.createElement('div'); b.id = 'vp-repl'; b.className = 'vp-repl'; b.innerHTML = `<b>Replace this voice?</b><span>${r.used_in ? `${plural(r.used_in, 'video')} use it: ${esc((r.videos || []).map(v => v.title).join(', '))}. Their clips are marked stale when the sample changes.` : 'No video uses it yet.'}</span><div><button class="vs-btn vs-btn--secondary vs-btn--sm" type="button" id="vp-rep-y" data-need-server>Replace it</button><button class="vs-btn vs-btn--ghost vs-btn--sm" type="button" id="vp-rep-n" data-vs-offline-ok>Pick another name</button></div>`; $('#vp-serr', DR.el).after(b); b.scrollIntoView && b.scrollIntoView({block: 'nearest'}); $('#vp-rep-y', b).onclick = () => saveVoice(use, true); $('#vp-rep-n', b).onclick = () => { b.remove(); drawerErr('vp-serr', ''); const n = $('#vp-vname', DR.el); n.focus(); n.select(); }; b.animate && !reduced() && b.animate([{opacity: 0, transform: 'translateY(4px)'}, {opacity: 1, transform: 'none'}], {duration: 160}); } return; }
  const cb = DR.o && DR.o.onSaved; if (alive() && S) { S.voices = r.voices; drawVoice(); } closeDrawer(); toast('ok', r.replaced ? 'Voice replaced' : 'Voice saved', `${name} is in the library.`); document.dispatchEvent(new CustomEvent('studio:voices', {detail: r})); cb && cb(r);
  if (use && alive() && S) changeVoice(r.id);
}

// ------------------------------------------------------------------ polling, offline, keys
async function poll() {
  if (!alive() || polling) return; polling = true;
  try { const r = await call({op: 'poll', sig: S ? S.sig : '', slim: !!S}); if (!alive() || !r || r.ok === false || !r.state) return; const st = r.state;
    if (st.same && S && !S.open) return;
    if (st.same && S) { Object.assign(S, {engine: st.engine, queue: st.queue, warm: st.warm, counts: st.counts, _at: Date.now()}); drawRun(); drawSide(); drawActs(); drawPlayerNote(); return; }
    apply(st); } finally { polling = false; }
}
function offlineDraw() { if (!alive() || !S || !S.open) return; syncNeeds(); drawVoice(); drawSide(); drawActs(); drawPlayerNote(); drawTakes(); drawQueue(); drawCombo(); R.root.dataset.off = online() ? '' : '1'; }
function keys(e) {
  if (!alive() || DR.open || document.querySelector('.vp-confirm')) return; const t = e.target; if (t && (t.closest('input,textarea,select,[contenteditable=true]') || t.isContentEditable)) { if (editing && t.id === 'vp-ta' && (e.key === 'Escape' || (e.key === 'Enter' && (e.ctrlKey || e.metaKey)))) { e.preventDefault(); e.stopPropagation(); e.key === 'Escape' ? cancelEdit() : saveEdit(); } return; }
  if (editing && e.key === 'Escape' && ![...document.querySelectorAll('.vs-layer [role=listbox]:not([hidden])')].some(x => x.getClientRects().length)) { e.preventDefault(); e.stopPropagation(); cancelEdit(); return; }
  if (e.ctrlKey || e.metaKey || e.altKey) return; if ([...document.querySelectorAll('.vs-layer [role=listbox]:not([hidden]), .vs-modal[open]')].some(x => x.getClientRects().length)) return; if (!S || !S.open) return;
  const k = e.key.toLowerCase(), hit = f => { e.preventDefault(); e.stopPropagation(); f(); };
  if (k === 'g') hit(() => { const b = $('#vp-make'); if (!b.disabled) makeClip(sel); else if (b.dataset.vsTip) toast('info', 'Cannot make this clip now', b.dataset.vsTip); });
  else if (k === 'h') hit(() => heardSet('ok')); else if (k === 'r') hit(() => { const p = para(sel); if (p && p.has_audio) heardSet('redo'); });
  else if (k === 'n') hit(nextAttention); else if (k === 'e') hit(startEdit); else if (k === 'l') hit(() => (lt && lt.on ? ltStop('Listening stopped.') : listenStart()));
  else if (k === ' ' && !(t && t.closest('button,a,[role=radio]'))) hit(togglePlay); else if (k === 'arrowleft' && !(t && t.closest('[role=radio]'))) hit(() => seek(-5)); else if (k === 'arrowright' && !(t && t.closest('[role=radio]'))) hit(() => seek(5));
}

// ------------------------------------------------------------------ wire (called by the frame each time the layer is drawn)
function wire(layer) {
  document.querySelectorAll('[data-vp-list],.vp-drawer,.vp-confirm').forEach(e => e.remove());
  R = {root: layer.querySelector('#vp') || layer, wavein: layer.querySelector('#vp-wavein')}; S = null; selShown = -1; prevStatus = {}; runStart = null; editing = false; lt = null; combo = false; playingTake = null;
  if (!au) { au = new Audio(); auT = new Audio(); au.preload = 'metadata'; auT.preload = 'metadata'; }
  au.pause(); auT.pause(); au.removeAttribute('src'); au.dataset.u = '';
  au.onplay = () => setPlaying(true); au.onpause = () => { if (!au.ended) setPlaying(false); }; au.ontimeupdate = () => { timeLabel(); if (lt && lt.on && !(au.currentTime % 1 > 0.1)) drawLT(); }; au.onerror = () => { if (au.dataset.u) playFail(); }; au.onloadedmetadata = () => { au.playbackRate = speed(); timeLabel(); }; au.onended = () => { setPlaying(false); if (wave) setTimeout(() => wave.set(0), 300); if (lt && lt.on) ltNext(); };
  auT.onended = () => { playingTake = null; $('#vp-takes') && ($('#vp-takes').dataset.k = '', drawTakes()); }; auT.onerror = () => { playingTake = null; };
  $('#vp-play').onclick = togglePlay; $('#vp-speed').textContent = speed() + '×'; $('#vp-speed').onclick = () => { const i = SPEEDS.indexOf(speed()), v = SPEEDS[(i + 1) % SPEEDS.length]; Studio.setPref && Studio.setPref('listen_speed', v); Studio.prefs.listen_speed = v; au.playbackRate = v; auT.playbackRate = v; $('#vp-speed').textContent = v + '×'; };
  const wv = $('#vp-wave'); const wpos = e => { const r = wv.getBoundingClientRect(); return Math.max(0, Math.min(1, (e.clientX - r.left) / r.width)); }; wv.onpointerdown = e => { if (wv.classList.contains('is-empty')) return; seekDrag = true; wv.setPointerCapture(e.pointerId); seek(0, wpos(e)); }; wv.onpointermove = e => { if (seekDrag) seek(0, wpos(e)); }; wv.onpointerup = () => { seekDrag = false; };
  wv.onkeydown = e => { if (e.key === 'ArrowLeft') { e.preventDefault(); seek(-5); } else if (e.key === 'ArrowRight') { e.preventDefault(); seek(5); } else if (e.key === 'Home') { e.preventDefault(); seek(0, 0); } else if (e.key === 'End') { e.preventDefault(); seek(0, 0.999); } };
  $('#vp-make').onclick = () => makeClip(sel); $('#vp-all').onclick = makeAll; $('#vp-stale').onclick = makeStale; $('#vp-stop').onclick = stopQueue; $('#vp-listen').onclick = () => (lt && lt.on ? ltStop('Listening stopped.') : listenStart());
  $('#vp-heard').addEventListener('click', e => { const b = e.target.closest('.vs-seg__opt'); if (!b || b.disabled) return; e.stopPropagation(); const v = b.dataset.value; if (v) heardSet(v); else { const p = para(sel); if (p && p.heard) heardSet(p.heard); } }, true);
  $('#vp-edit').onclick = startEdit; $('#vp-edit-x').onclick = cancelEdit; $('#vp-edit-ok').onclick = saveEdit; $('#vp-ta').oninput = e => { fit(e.target); $('#vp-edit-n').dataset.err = ''; $('#vp-edit-n').textContent = 'The clip is marked stale when the text changes. Ctrl Enter saves, Esc cancels.'; };
  $('#vp-closed-go').onclick = () => Studio.go('video', 'script'); $('#vp-newvoice').onclick = openDrawer; $('#vp-openlib').onclick = () => Studio.go('voices'); $('#vp-adv').onclick = () => Studio.openInspector && Studio.openInspector('voice', {}, {});
  const why = document.createElement('span'); why.id = 'vp-why'; why.className = 'vs-sr'; why.textContent = 'This control is unavailable right now. Its tooltip says why.'; R.root.appendChild(why);
  mountCombo(); mountHelpKeys(); const lv = () => { if (!alive() || (Studio.view && Studio.view().step !== 'voice')) { unmountCombo(); unmountHelpKeys(); document.querySelectorAll('[data-vp-list],.vp-drawer,.vp-confirm').forEach(e => e.remove()); if (DR.open) { DR.open = false; document.removeEventListener('keydown', DR.key, true); } Studio.title && Studio.title(''); document.removeEventListener('studio:view', lv); au.pause(); auT.pause(); stopRec(true); Studio.busyLocal = false; } }; document.addEventListener('studio:view', lv);
  if (window.ResizeObserver) { const ro = new ResizeObserver(() => { if (alive() && S && S.open) drawWave(); }); ro.observe($('#vp-wave')); }
  VS.init(R.root); load();
}
async function load() { const r = await call({op: 'state'}); if (!alive()) return; if (r.ok === false || !r.state) { const sk = $('#vp-skel'); sk.hidden = false; sk.innerHTML = `<p class="vp-note">${esc(r.error || 'The voice step could not be loaded.')} <button class="vs-btn vs-btn--secondary vs-btn--sm" type="button" id="vp-retry" data-vs-offline-ok>Try again</button></p>`; $('#vp-retry').onclick = () => { sk.innerHTML = ''; load(); }; return; } apply(r.state); }
on(window, 'keydown', keys, true);
if (Studio.conn) { Studio.conn.every('voice', poll, 1500, 1500); Studio.conn.on(() => { if (alive()) offlineDraw(); }); }
on(document, 'studio:prefs', () => { if (!alive()) return; $('#vp-speed').textContent = speed() + '×'; if (au) au.playbackRate = speed(); });
setInterval(() => { if (alive() && S && S.open && $('#vp-queue')) { drawClock(); drawQueue(); if (lt && lt.on) drawLT(); } }, 1000);
Studio.voiceStep = {openDrawer, html, wire, _state: () => S, _lt: () => lt, _select: select};
Studio.addCommands && Studio.addCommands('voice', () => { const out = []; if (!alive() || !S || !S.open) return out; const off = !online(); out.push({label: 'Make this clip', hint: 'Voice · G', ok: !off && !runningNow(), why: off ? NEEDS : 'Clips are being made', run: () => makeClip(sel)}, {label: 'Make all clips that are left', hint: 'Voice', ok: !off && !runningNow() && S.paragraphs.some(p => !p.has_audio), why: off ? NEEDS : 'Nothing left or clips are being made', run: makeAll}, {label: 'Listen through', hint: 'Voice · L', ok: S.paragraphs.some(p => p.has_audio), why: 'Make a clip first', run: () => listenStart()}, {label: 'New voice…', hint: 'Voice', ok: !off, why: NEEDS, run: openDrawer}); return out; });
