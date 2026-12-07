const sa = a => (window.Studio && Studio.guard ? Studio.guard('media', x => server.act(x), a) : server.act(a)), sg = a => (window.Studio && Studio.guard ? Studio.guard('media', x => server.get_state(x), Object.assign({op: 'get_state'}, a || {})) : server.get_state(a));
// Beat cards (FINAL LOOK, mockup ms_S6). `element` and `server` come from gr.HTML(js_on_load=..., server_functions=[get_state, act]).
// All state lives on the server: this page only draws what get_state returns and sends one `act` per action (the reply holds just what changed).
const root = element.querySelector('#mc-root');
const $ = (s, r = root) => r.querySelector(s), $$ = (s, r = root) => [...r.querySelectorAll(s)];
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
const base = () => ((window.gradio_config && window.gradio_config.root) || location.origin).replace(/\/$/, '');
const fileURL = p => p ? base() + '/gradio_api/file=' + p.split('/').map(encodeURIComponent).join('/') : '';
const fmt = s => `${Math.floor(s / 60)}:${String(Math.round(s % 60)).padStart(2, '0')}`;
let S = null, only = false, sig = null, busy = 0;
const say = m => { const l = $('#mc-live'); l.textContent = ''; setTimeout(() => l.textContent = m, 30); };

function banner(m) {
  const el = $('#mc-msg');
  if (!m || !m.text) { el.innerHTML = ''; return; }
  el.innerHTML = `<div class="banner ${esc(m.level)}" role="${m.level === 'error' ? 'alert' : 'status'}"><b>${esc(m.text)}</b>${m.action ? `<small>${esc(m.action)}</small>` : ''}${m.details ? `<details><summary>Details</summary><pre>${esc(m.details)}</pre></details>` : ''}</div>`;
  say(m.text);
}
async function copyText(text, what) {
  try { await navigator.clipboard.writeText(text); banner({level: 'ok', text: `Copied ${what} (${text.length.toLocaleString()} characters)`}); }
  catch (e) {
    const el = $('#mc-msg'); el.innerHTML = `<div class="banner warn"><b>Could not copy automatically: the text is selected, press Ctrl+C.</b></div><textarea class="f" id="mc-fallback" readonly rows="4" style="width:100%"></textarea>`;
    const t = $('#mc-fallback'); t.value = text; t.focus(); t.select();
  }
}

// ---------------------------------------------------------------- drawing
const sel = (name, opts, cur) => `<select data-f="${name}">${Object.entries(opts).map(([k, v]) => `<option value="${esc(k)}"${k === cur ? ' selected' : ''}>${esc(v)}</option>`).join('')}</select>`;
const field = (label, inner) => `<label class="f">${esc(label)}${inner}</label>`;
function preview(c) {
  const m = c.media;
  if (m) {
    const badge = m.kind === 'image' ? `${m.w}×${m.h}` : `${m.kind === 'gif' ? 'GIF' : 'clip'} ${m.duration ? m.duration.toFixed(1) + ' s' : ''}`;
    const inner = m.kind === 'image' ? (c.poster ? `<img src="${fileURL(c.poster)}" alt="Preview of the picture for beat ${c.beat}" loading="lazy">` : 'making preview…')
      : (c.preview ? `<video controls preload="none" ${c.poster ? `poster="${fileURL(c.poster)}"` : ''} src="${fileURL(c.preview)}" aria-label="Preview clip for beat ${c.beat}"></video>` : (c.poster ? `<img src="${fileURL(c.poster)}" alt="">` : 'making preview…'));
    return `<div class="hatch">${inner}<span class="badge num">${esc(badge)}</span></div>`;
  }
  if (c.card || c.diagram) return `<div class="hatch">${c.frame ? `<img src="${fileURL(c.frame)}" alt="Drawn ${c.card ? 'title card' : 'diagram'} for beat ${c.beat}" loading="lazy">` : 'drawing…'}<span class="badge">${c.card ? 'title card' : 'diagram'}</span></div>`;
  return '';
}
function drop(c) {
  const has = c.media || c.card || c.diagram;
  return `<div class="drop${has ? ' small' : ''}" role="button" tabindex="0" data-act="pick" aria-label="Add or replace the picture, GIF or video of beat ${c.beat}">${has ? '↑ Drop or choose a new file to replace' : '↑ Drop or choose<small>image, video, GIF</small>'}</div>`;
}
function side(c) {
  const m = c.media, out = [];
  if (m && m.kind !== 'image') out.push(`<label class="f" style="flex-direction:row;align-items:center;gap:8px"><span class="lbl">In</span><input class="t num" data-f="in_s" value="${(+c.in_s).toFixed(1)}" inputmode="decimal" aria-label="Start the clip at (seconds)"><span class="lbl">s</span></label>`);
  if (c.detail) out.push(`<div class="note ${c.state === 'blocked' ? 'bad' : c.state === 'check' ? 'warn' : ''}">${esc(c.detail)}</div>`);
  if (m) out.push(`<div><div class="lbl">On-screen label</div>${m.label ? `<span class="chip clay">${esc(m.label)}</span>` : m.no_label ? '<span class="chip">none (you ticked it)</span>' : (m.ai_class === 'photoreal' ? '<span class="chip bad">label required</span>' : '<span class="chip">none</span>')}</div>`);
  if (['legend', 'disputed', 'speculation'].includes(c.claim)) out.push(`<div><div class="lbl">Claim tag</div><span class="chip warn">${esc(c.claim)}</span><div class="note">The narration must say it is ${esc(c.claim === 'legend' ? 'a legend' : c.claim)}.</div></div>`);
  return out.join('');
}
function adjust(c) {
  const m = c.media, o = S.options;
  return `<details data-k="adjust"><summary>Adjust</summary><div class="grid2">
    ${m ? field('Fit or fill', sel('fit', o.fit, c.fit)) + (m.kind !== 'image' ? field('If the clip is shorter than the beat', sel('mode', o.mode, c.mode)) : '') : ''}
    ${field('On-screen tag for this claim', sel('claim', o.claim, c.claim))}
    ${m ? field('Where it comes from', sel('origin', o.origin, m.origin)) + field('Is it AI-made?', sel('ai_class', o.ai_class, m.ai_class)) + field('On-screen label (corner tag)', `<input data-f="label" value="${esc(m.label)}" maxlength="60">`)
      + `<label class="switch" style="align-self:end"><input type="checkbox" data-f="no_label"${m.no_label ? ' checked' : ''}><span class="tr"></span>Show it without a label</label>` + field('Tool or model note (optional)', `<input data-f="tool_note" value="${esc(m.tool_note)}">`) + field('Licence note (needed for “Other source”)', `<input data-f="licence_note" value="${esc(m.licence_note)}">`) : ''}
    </div><div class="btns"><button class="btn sm" data-act="save">Save settings</button></div></details>`;
}
function alt(c) {
  const ct = c.card || {title: '', text: ''}, mode = c.card ? 'card' : c.diagram ? 'diagram' : 'card';
  return `<details data-k="alt"><summary>Use a title card or a diagram instead</summary>
    <div class="seg" role="radiogroup" aria-label="Kind of visual" style="margin-top:10px"><button role="radio" aria-checked="${mode === 'card'}" data-act="altmode" data-m="card">Title card</button><button role="radio" aria-checked="${mode === 'diagram'}" data-act="altmode" data-m="diagram">Diagram</button></div>
    <div class="grid2" data-pane="card"${mode === 'card' ? '' : ' hidden'}>${field('Card title', `<input data-f="c_title" maxlength="60" value="${esc(ct.title)}">`)}${field('Card text (a date, a place)', `<input data-f="c_text" maxlength="120" value="${esc(ct.text)}">`)}<div style="align-self:end"><button class="btn sm" data-act="usecard">Use this title card</button></div></div>
    <div data-pane="diagram"${mode === 'diagram' ? '' : ' hidden'}>${field('Diagram JSON (paste what an AI wrote)', `<textarea data-f="d_json" rows="5">${esc(c.diagram)}</textarea>`)}<div class="btns"><button class="btn sm" data-act="usediagram">Use this diagram</button></div></div></details>`;
}
function cardHTML(c, keep) {
  const open = k => keep && keep[k] ? ' open' : '';
  const html = `<div class="row"><div>
      <h2>Beat ${c.beat} <span class="t num">~${fmt(c.start_s)} · ${c.est_s.toFixed(1)} s</span><span class="chip ${c.chip.cls}"><span class="i" aria-hidden="true">${c.chip.icon}</span>${esc(c.chip.word)}</span></h2>
      <p class="quote">“${esc(c.text)}”</p>
      <div class="promptbox" aria-label="Generation prompt for beat ${c.beat}">${esc(c.prompt)}</div>
      <div class="btns"><button class="btn sm" data-act="copy">❐ Copy prompt</button>${c.stale ? '<button class="btn sm" data-act="confirm">Still fits</button>' : ''}${c.kind !== 'none' ? '<button class="btn sm bad" data-act="remove">Remove this visual</button>' : ''}</div>
    </div><div>${preview(c)}${drop(c)}</div><div class="side">${side(c)}</div></div>${adjust(c)}${alt(c)}<input type="file" hidden accept="image/*,video/*">`;
  return keep ? html.replace('data-k="adjust"', `data-k="adjust"${open('adjust')}`).replace('data-k="alt"', `data-k="alt"${open('alt')}`) : html;
}
function article(c) {
  const el = document.createElement('article');
  el.className = 'card'; el.dataset.beat = c.beat; el.setAttribute('role', 'group'); el.setAttribute('aria-label', `Beat ${c.beat} of ${S.counts.total}, ${c.chip.word}`);
  el.innerHTML = cardHTML(c); return el;
}
function strip() {
  const k = S.counts, pct = k.total ? Math.round(100 * k.media / k.total) : 0;
  $('#mc-strip').textContent = `${k.media} of ${k.total} beats have your media` + (k.some !== k.media ? `  ·  ${k.some} of ${k.total} have some visual` : '') + (k.blocked ? `  ·  ${k.blocked} blocked` : '');
  $('#mc-bar').style.width = pct + '%';
  const p = $('#mc-prog'); p.setAttribute('aria-valuenow', k.media); p.setAttribute('aria-valuemax', k.total);
}
function visible() { return S.cards.filter(c => !only || c.state === 'needs media'); }
function drawAll() {
  const box = $('#mc-cards');
  if (!S.open) { box.innerHTML = '<p class="note">Open or create a video first (top of the page).</p>'; $('#mc-strip').textContent = ''; return; }
  $('#mc-title').textContent = S.title || 'Beat media';
  strip(); box.innerHTML = '';
  const v = visible();
  if (!v.length) box.innerHTML = `<p class="note">${only ? 'Every beat has a visual.' : 'No beats to show.'}</p>`;
  v.forEach(c => box.appendChild(article(c)));
  $('#mc-tool').innerHTML = Object.entries(S.tools).map(([k, l]) => `<button role="radio" aria-checked="${k === S.prefs.tool}" data-tool="${k}">${esc(l)}</button>`).join('');
  $('#mc-look').value = S.prefs.look;
}
function replaceCard(c) {
  S.cards = S.cards.map(x => x.beat === c.beat ? c : x);
  const old = $(`.card[data-beat="${c.beat}"]`);
  if (!old) return;
  const keep = {adjust: !!$('details[data-k=adjust][open]', old), alt: !!$('details[data-k=alt][open]', old)};
  if (only && c.state !== 'needs media') { /* keeps showing it until the filter is toggled: the card the user just filled must not vanish under the cursor */ }
  old.setAttribute('aria-label', `Beat ${c.beat} of ${S.counts.total}, ${c.chip.word}`);
  old.innerHTML = cardHTML(c, keep);
}
function apply(r) {
  if (r.counts) { S.counts = r.counts; strip(); }
  if (r.sig) sig = r.sig;
  if (r.beat) replaceCard(r.beat);
  if (r.msg !== undefined) banner(r.msg);
}
async function call(a, el) {
  busy++; if (el) el.classList.add('busy');
  try { return await sa(a); } finally { busy--; if (el) el.classList.remove('busy'); }
}

// ---------------------------------------------------------------- upload
async function upload(card, file) {
  const beat = +card.dataset.beat, z = $('.drop', card), mb = S.limits.mb;
  if (file.size > mb * 1024 * 1024) { banner({level: 'error', text: `${file.name} is ${(file.size / 1048576).toFixed(0)} MB, the limit is ${mb} MB.`}); return; }
  z.classList.add('busy'); z.textContent = `Uploading ${file.name} (${(file.size / 1048576).toFixed(1)} MB)…`; say('Uploading');
  try {
    const fd = new FormData(); fd.append('files', file);
    const r = await fetch(base() + '/gradio_api/upload', {method: 'POST', body: fd});
    if (!r.ok) throw new Error(r.status === 413 ? 'the server refused the file as too large' : `upload failed (${r.status})`);
    const path = (await r.json())[0];
    z.textContent = 'Checking the file…';
    apply(await sa({op: 'drop', beat, path, name: file.name}));
  } catch (e) { banner({level: 'error', text: `Could not upload ${file.name}: ${e.message}`}); const c = S.cards.find(x => x.beat === beat); if (c) replaceCard(c); }
}

// ---------------------------------------------------------------- events
function build() {
  root.innerHTML = `<div class="studio">
    <div class="head"><div><div class="eyebrow">Visuals</div><h1 id="mc-title">Beat media</h1></div>
      <div class="tools"><button class="btn" id="mc-paste"><span aria-hidden="true">{}</span> Paste JSON</button><button class="btn" id="mc-ai">❐ Copy AI instructions</button></div></div>
    <div class="bar"><span class="num" id="mc-strip" aria-live="polite"></span><div class="prog" id="mc-prog" role="progressbar" aria-label="Beats with your media" aria-valuemin="0" aria-valuenow="0"><i id="mc-bar" style="width:0"></i></div><span class="grow"></span>
      <label class="switch"><input type="checkbox" id="mc-empty"><span class="tr"></span>Only empty</label><button class="btn" id="mc-copyall">Copy all prompts</button></div>
    <div class="bar"><span class="lbl" style="color:var(--faint)">Make the pictures with</span><div class="seg" id="mc-tool" role="radiogroup" aria-label="Tool"></div>
      <label class="f" style="flex:1;min-width:260px"><span class="sr">Look: the style of every picture</span><input id="mc-look" placeholder="Look (optional), e.g. painterly film still" maxlength="600"></label>
      <label class="switch"><input type="checkbox" id="mc-gaps"><span class="tr"></span>Draft: allow gaps</label><button class="btn pri" id="vs-compile-main">Compile <span class="num" style="opacity:.7">Ctrl+Enter</span></button></div>
    <div id="mc-msg" role="status"></div><div id="mc-compile"></div><div class="cards" id="mc-cards"></div><div id="mc-live" class="sr" aria-live="polite" role="status"></div></div>`;
  $('#mc-empty').onchange = e => { only = e.target.checked; drawAll(); };
  $('#mc-paste').onclick = () => { if (window.studioPaste) window.studioPaste(); };
  $('#mc-ai').onclick = async () => { const r = await call({op: 'ai_instructions'}); if (r.text) copyText(r.text, 'the AI instructions'); else banner(r.msg); };
  $('#mc-copyall').onclick = async () => { const r = await call({op: 'prompts'}); if (r.text) copyText(r.text, 'all prompts'); else banner(r.msg); };
  $('#mc-tool').onclick = async e => { const b = e.target.closest('[data-tool]'); if (!b) return; const r = await call({op: 'prefs', tool: b.dataset.tool, look: $('#mc-look').value}); S = {...S, ...r}; drawAll(); banner(r.msg); };
  $('#mc-look').onchange = async () => { const r = await call({op: 'prefs', tool: S.prefs.tool, look: $('#mc-look').value}); S = {...S, ...r}; drawAll(); banner(r.msg); };
  $('#vs-compile-main').onclick = async () => {
    const r = await call({op: 'compile', gaps: $('#mc-gaps').checked}); banner(r.msg);
    const box = $('#mc-compile');
    box.innerHTML = (r.problems && r.problems.length ? `<table class="grid"><thead><tr>${r.headers.map(h => `<th>${esc(h)}</th>`).join('')}</tr></thead><tbody>${r.problems.map(p => `<tr>${p.map(x => `<td>${esc(x)}</td>`).join('')}</tr>`).join('')}</tbody></table>` : '')
      + (r.credits ? `<div class="note" style="margin-top:8px"><b>Credit lines</b><br>${esc(r.credits).replace(/\n/g, '<br>')}</div>` : '');
  };
  const cards = $('#mc-cards');
  cards.addEventListener('click', async e => {
    const b = e.target.closest('[data-act]'), card = e.target.closest('.card'); if (!b || !card) return;
    const beat = +card.dataset.beat, f = n => $(`[data-f=${n}]`, card), val = n => f(n) ? f(n).value : '';
    switch (b.dataset.act) {
      case 'pick': $('input[type=file]', card).click(); break;
      case 'copy': copyText(S.cards.find(c => c.beat === beat).prompt, `the prompt for beat ${beat}`); break;
      case 'remove': apply(await call({op: 'remove', beat}, b)); break;
      case 'confirm': apply(await call({op: 'confirm', beat}, b)); break;
      case 'save': {
        const c = S.cards.find(x => x.beat === beat);     // read every field first: the first reply redraws the card and would reset the others
        const adj = {op: 'adjust', beat, fit: val('fit') || 'auto', in_s: +(f('in_s') ? val('in_s') : c.in_s) || 0, mode: val('mode') || '', claim: val('claim') || ''};
        const meta = c.media ? {op: 'meta', beat, origin: val('origin'), ai_class: val('ai_class'), label: val('label'), tool_note: val('tool_note'), licence_note: val('licence_note'), no_label: f('no_label').checked} : null;
        const r = await call(adj, b);
        if (meta && !(r.msg && r.msg.level === 'error')) apply(await call(meta, b)); else apply(r);
        break; }
      case 'altmode': $$('.seg button', card).forEach(x => x.setAttribute('aria-checked', x === b)); $$('[data-pane]', card).forEach(p => p.hidden = p.dataset.pane !== b.dataset.m); break;
      case 'usecard': apply(await call({op: 'card', beat, title: val('c_title'), text: val('c_text')}, b)); break;
      case 'usediagram': apply(await call({op: 'diagram', beat, text: val('d_json')}, b)); break;
    }
  });
  cards.addEventListener('keydown', e => { if ((e.key === 'Enter' || e.key === ' ') && e.target.dataset && e.target.dataset.act === 'pick') { e.preventDefault(); $('input[type=file]', e.target.closest('.card')).click(); } });
  cards.addEventListener('change', async e => {
    const card = e.target.closest('.card'); if (!card) return;
    if (e.target.type === 'file' && e.target.files[0]) { const f = e.target.files[0]; e.target.value = ''; upload(card, f); return; }
    if (e.target.dataset.f === 'in_s') {      // the In field of the clip beats saves at once; everything else waits for "Save settings"
      const c = S.cards.find(x => x.beat === +card.dataset.beat);
      apply(await call({op: 'adjust', beat: c.beat, fit: c.fit, in_s: +e.target.value || 0, mode: c.mode, claim: c.claim}));
    }
  });
  ['dragenter', 'dragover'].forEach(t => cards.addEventListener(t, e => { const z = e.target.closest('.drop'); if (z) { e.preventDefault(); z.classList.add('over'); } }));
  cards.addEventListener('dragleave', e => { const z = e.target.closest('.drop'); if (z) z.classList.remove('over'); });
  cards.addEventListener('drop', e => { const z = e.target.closest('.drop'); if (!z) return; e.preventDefault(); z.classList.remove('over'); const f = e.dataTransfer.files[0]; if (f) upload(z.closest('.card'), f); });
}
function snapshot() {      // unsaved edits and open sections survive a redraw caused by a background change
  const out = {};
  $$('.card[data-beat]').forEach(card => {
    const dirty = {};
    $$('[data-f]', card).forEach(el => {
      if (el.type === 'checkbox') { if (el.checked !== el.defaultChecked) dirty[el.dataset.f] = el.checked; }
      else if (el.tagName === 'SELECT') { const d = [...el.options].find(o => o.defaultSelected); if (d && el.value !== d.value) dirty[el.dataset.f] = el.value; }
      else if (el.value !== el.defaultValue) dirty[el.dataset.f] = el.value;
    });
    out[card.dataset.beat] = {dirty, adjust: !!$('details[data-k=adjust][open]', card), alt: !!$('details[data-k=alt][open]', card)};
  });
  return out;
}
function restore(snap) {
  Object.entries(snap).forEach(([beat, s]) => {
    const card = $(`.card[data-beat="${beat}"]`); if (!card) return;
    ['adjust', 'alt'].forEach(k => { if (s[k]) { const d = $(`details[data-k=${k}]`, card); if (d) d.open = true; } });
    Object.entries(s.dirty).forEach(([n, v]) => { const el = $(`[data-f=${n}]`, card); if (!el) return; if (el.type === 'checkbox') el.checked = v; else el.value = v; });
  });
}
async function load() {
  const snap = snapshot();
  S = await sg(null); sig = S.sig || null; drawAll(); restore(snap);
  if (S.error) banner(S.error);
}
build(); load();
// the page follows the server: a video opened or created elsewhere, a plan changed in the archive tools, a preview finished in the background
const mcPoll = async () => {
  if (document.hidden || root.offsetParent === null || busy) return;
  const a = document.activeElement;
  if (a && a.closest && a.closest('.card') && /INPUT|TEXTAREA|SELECT/.test(a.tagName)) return;      // never redraw under a field the user is typing in
  try { const r = await sa({op: 'poll'}); if (r.sig !== undefined && r.sig !== sig) await load(); else if (r.msg && S && !S.open) await load(); } catch (e) { /* the server restarted: try again next tick */ }
};
// polling belongs to the connection manager (runs only while connected, stops when the server is stopped)
if (window.Studio && Studio.conn) Studio.conn.every('media', mcPoll, 1500); else setInterval(mcPoll, 1500);
