// Words-first document prototype. `element`, `server` are provided by gr.HTML(js_on_load, server_functions).
performance.mark('wf-js-start');
const root = element.querySelector('#wf-root');
const st = document.createElement('style'); st.textContent = CSS; document.head.appendChild(st);
const ICON = {ok:'✓', needs_pick:'?', stale:'↻', flagged:'⚑', reviewed:'◉'};
const LABEL = {ok:'ok', needs_pick:'needs pick', stale:'stale', flagged:'flagged', reviewed:'reviewed'};
const $ = (s, r = root) => r.querySelector(s), $$ = (s, r = root) => [...r.querySelectorAll(s)];
const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
let S = null, sel = null, review = false, cur = 0; // sel = beat index
const base = () => ((window.gradio_config && window.gradio_config.root) || location.origin).replace(/\/$/, '') + '/gradio_api/file=';
const url = f => base() + S.assets_dir.split('/').map(encodeURIComponent).join('/') + '/' + encodeURIComponent(f);
const say = m => { $('#live').textContent = ''; setTimeout(() => $('#live').textContent = m, 30); };
const fmt = s => `${Math.floor(s / 60)}:${String(Math.round(s % 60)).padStart(2, '0')}`;

function src(b) { // [html for thumb inner, class, caption, source badge]
  if (b.kind === 'picture') {
    const c = b.cands[b.pick];
    if (!c) return ['<span>no picture yet</span>', 'empty', `${b.cands.length} candidates found`, 'none'];
    return [`<img src="${url(c.f)}" alt="" loading="lazy" decoding="async" width="300" height="190">`, '', c.title, `${c.source} · ${c.licence}`];
  }
  if (b.kind === 'diagram') return [`<img src="${url('d_' + b.diagram + '.png')}" alt="" loading="lazy" decoding="async" width="400" height="225">`, 'dia', 'Drawn diagram: ' + b.diagram, 'Drawn · own'];
  return [`<div class="card"><b>${esc(b.card.title)}</b><span>${esc(b.card.sub)}</span></div>`, 'cardk', 'Title card', 'Card · own'];
}
const chip = b => `<span class="chip st-${b.status}"><span class="i" aria-hidden="true">${ICON[b.status]}</span>${LABEL[b.status]}</span>`;
function vis(b) {
  const [inner, cls, cap, badge] = src(b);
  return `<div class="thumb ${cls}">${inner}</div><div class="meta"><div class="chips">${chip(b)}${badge !== 'none' ? `<span class="chip">${esc(badge)}</span>` : ''}<span class="chip num">${b.dur.toFixed(1)} s</span></div><div class="cap">${esc(cap)}</div></div>`;
}
const aria = (b, i) => `Beat ${i + 1} of ${S.beats.length}, ${b.kind}, ${LABEL[b.status]}. ${S.paras[b.para].split(' ').slice(b.start, b.start + 6).join(' ')}`;

function build() {
  const ph = new Set(S.placeholder);
  let html = '';
  S.paras.forEach((p, pi) => {
    const ws = p.split(' '), bs = S.beats.map((b, i) => [b, i]).filter(([b]) => b.para === pi);
    bs.forEach(([b, i], k) => {
      const end = k + 1 < bs.length ? bs[k + 1][0].start : ws.length;
      const text = ws.slice(b.start, end).map((w, j) => j === 0 ? `<span class="bw">${esc(w)}</span>` : esc(w)).join(' ');
      html += `<div class="beat ${k === 0 ? 'pstart' : ''}" role="group" aria-roledescription="beat" data-i="${i}" tabindex="-1"><div class="bn" aria-hidden="true">${i + 1}</div><div class="vis">${vis(b)}</div><p class="seg ${ph.has(pi) ? 'ph' : ''}">${k === 0 && ph.has(pi) ? '<span class="phtag">placeholder</span>' : ''}${text}</p></div>`;
    });
  });
  const done = S.reviewed;
  root.innerHTML = `<div class="top"><h1>Roman Aqueducts Demo</h1>
  <ol class="steps" aria-label="Video steps (information only)"><li class="done"><span class="dot"></span>Script</li><li class="done"><span class="dot"></span>Voice</li><li class="cur" aria-current="step"><span class="dot"></span>Visuals <small id="s-vis"></small></li><li><span class="dot"></span>Review <small id="s-rev"></small></li><li><span class="dot"></span>Render <small>locked</small></li></ol>
  <button class="lnk" id="reset">reset demo data</button><button class="btn pri" id="rv" aria-pressed="false">Review all<kbd>R</kbd></button></div>
  <div class="main"><div class="docwrap" id="docwrap"><div class="doc" id="doc"><div class="rbar"><b>Review</b><div class="prog" role="progressbar" aria-label="Reviewed beats" aria-valuemin="0" aria-valuemax="${S.total}"><i></i></div><span class="num" id="rtxt"></span><span class="keys"><kbd>J</kbd>/<kbd>K</kbd> step <kbd>A</kbd> approve <kbd>F</kbd> flag <kbd>U</kbd> undo <kbd>Esc</kbd> exit</span></div><div role="list" hidden></div>${html}</div></div>
  <aside class="panel" id="panel" aria-label="Beat details"></aside></div><div id="live" class="sr" aria-live="polite" role="status"></div>`;
  $$('.beat').forEach(el => { el.setAttribute('aria-label', aria(S.beats[+el.dataset.i], +el.dataset.i)); });
  $('#reset').onclick = async () => { S = await server.act({op: 'reset'}); sel = null; review = false; cur = 0; build(); };
  $('#rv').onclick = () => setReview(!review);
  $('#doc').onclick = e => { const el = e.target.closest('.beat'); if (el) go(+el.dataset.i, true); };
  $('#doc').onkeydown = e => { if ((e.key === 'Enter' || e.key === ' ') && e.target.classList.contains('beat')) { e.preventDefault(); go(+e.target.dataset.i, true); } };
  $('#panel').onclick = onPanel; $('#panel').onchange = e => { if (e.target.id === 'note') act({op: 'note', id: S.beats[sel].id, note: e.target.value}); };
  counters(); panel(); setReview(review, true); rove();
}
function rove() { $$('.beat').forEach((el, i) => { el.tabIndex = i === cur ? 0 : -1; el.classList.toggle('sel', i === sel); if (i === sel) el.setAttribute('aria-current', 'true'); else el.removeAttribute('aria-current'); }); }
function counters() {
  const ready = S.beats.filter(b => b.status === 'ok' || b.status === 'reviewed').length;
  $('#s-vis').textContent = `${ready}/${S.total} ready`; $('#s-rev').textContent = `${S.reviewed}/${S.total}`;
  $('#rtxt').textContent = `${S.reviewed} of ${S.total} reviewed`;
  const p = $('.prog'); p.setAttribute('aria-valuenow', S.reviewed); p.setAttribute('aria-valuetext', `${S.reviewed} of ${S.total} reviewed`); $('.prog i').style.width = (100 * S.reviewed / S.total) + '%';
}
function setReview(on, quiet) {
  review = on; $('#doc').classList.toggle('review', on); root.classList.toggle('review', on); $('#rv').setAttribute('aria-pressed', on);
  $('#rv').firstChild.textContent = on ? 'Exit review' : 'Review all';
  if (!quiet) { server.act({op: 'ui', ui: {review: on}}); if (on && sel === null) go(0, false); say(on ? `Review mode on. ${S.reviewed} of ${S.total} reviewed.` : 'Review mode off.'); }
}
function go(i, fromClick) {
  i = Math.max(0, Math.min(S.beats.length - 1, i)); sel = cur = i; rove(); panel();
  const el = $$('.beat')[i]; if (!fromClick) { el.focus({preventScroll: true}); } el.scrollIntoView({block: 'center', behavior: matchMedia('(prefers-reduced-motion:reduce)').matches ? 'auto' : 'smooth'});
  server.act({op: 'ui', ui: {sel: i}});
  const b = S.beats[i]; say(`${aria(b, i)}. ${S.reviewed} of ${S.total} reviewed.`);
}
function panel() {
  const P = $('#panel');
  if (sel === null) { P.innerHTML = '<div class="empty-p">Select a beat in the document to see its narration, candidates and flags.<br><br>Press <b>R</b> to review every beat in order.</div>'; return; }
  const b = S.beats[sel], [inner, cls] = src(b), ws = S.paras[b.para].split(' ');
  const text = ws.map((w, j) => j === b.start ? `<span class="bw">${esc(w)}</span>` : esc(w)).join(' ');
  const cands = b.kind === 'picture' || b.cands.length ? `<h3>Candidates <span class="num">(press 1-${b.cands.length})</span></h3><ul class="grid">${b.cands.map((c, k) => `<li><button class="cand" data-cand="${k}" aria-pressed="${k === b.pick && b.kind === 'picture'}" aria-label="Candidate ${k + 1}: ${esc(c.title)}, ${c.source} ${c.licence}"><span class="n">${k + 1}</span><img src="${url(c.f)}" alt="" loading="lazy" decoding="async" width="300" height="225"><span class="lic">${c.source} · ${c.licence}</span></button></li>`).join('')}</ul>` : '';
  P.innerHTML = `<div class="ttl"><h2>Beat ${b.id} <span class="num" style="font-size:12px;color:var(--faint)">of ${S.total}</span></h2>${chip(b)}</div>
  <div class="narr">${S.placeholder.includes(b.para) ? '<span class="phtag">placeholder</span>' : ''}${text}</div>
  <div class="big ${cls}">${inner}</div><div class="cap" style="margin-top:6px">${esc(src(b)[2])}${src(b)[3] === 'none' ? '' : ' · ' + esc(src(b)[3])} · <span class="num">${b.dur.toFixed(1)} s</span></div>
  <h3>Show as</h3><div class="seg2" role="radiogroup" aria-label="Show type">${['picture', 'diagram', 'card'].map(k => `<button role="radio" aria-checked="${b.kind === k}" data-kind="${k}">${k}</button>`).join('')}</div>
  ${cands}
  <h3>Flags</h3>${b.flags.length ? `<ul class="flags">${b.flags.map(f => `<li><span class="by">${f.by}</span><span>${esc(f.text)}</span></li>`).join('')}</ul>` : '<div class="none">No flags.</div>'}
  <h3>Note</h3><textarea id="note" aria-label="Note for this beat" placeholder="Optional note">${esc(b.note)}</textarea>
  <div class="row"><button class="btn" data-op="search" id="srch">Search again</button><button class="btn pri" data-op="approve">Approve<kbd>A</kbd></button><button class="btn" data-op="flag">Flag<kbd>F</kbd></button><button class="btn" data-op="undo">Undo (${S.undo})<kbd>U</kbd></button></div>`;
}
function onPanel(e) {
  const t = e.target.closest('button'); if (!t || sel === null) return; const id = S.beats[sel].id;
  if (t.dataset.cand !== undefined) act({op: 'pick', id, cand: +t.dataset.cand});
  else if (t.dataset.kind) act({op: 'kind', id, kind: t.dataset.kind});
  else if (t.dataset.op === 'undo') act({op: 'undo'});
  else if (t.dataset.op) act({op: t.dataset.op, id});
}
async function act(a) {
  if (a.op === 'search') $('#srch').classList.add('spin');
  const r = await server.act(a);
  if (r.beat) { S.beats[r.beat.id - 1] = r.beat; const i = r.beat.id - 1, el = $$('.beat')[i]; $('.vis', el).innerHTML = vis(r.beat); el.setAttribute('aria-label', aria(r.beat, i)); }
  S.reviewed = r.reviewed; S.total = r.total; S.undo = r.undo; counters(); if (sel !== null) { const f = document.activeElement, id = f && f.dataset && (f.dataset.cand ?? f.dataset.op ?? f.dataset.kind); panel(); const k = id !== undefined && $(`#panel [data-cand="${id}"],#panel [data-op="${id}"],#panel [data-kind="${id}"]`); if (k) k.focus(); }
  if (a.op === 'undo' && r.beat) go(r.beat.id - 1, false);
  if (r.msg) say(`${r.msg}. ${S.reviewed} of ${S.total} reviewed.`);
  if (review && (a.op === 'approve')) go(Math.min(sel + 1, S.beats.length - 1), false); // auto-advance after approve
}
if (!window.__wfKeys) { // one document-level handler, survives re-runs of js_on_load
  window.__wfKeys = true;
  document.addEventListener('keydown', e => {
    if (!S || e.ctrlKey || e.metaKey || e.altKey || /^(TEXTAREA|INPUT|SELECT)$/.test(e.target.tagName)) return;
    const k = e.key, onBeat = e.target.classList && e.target.classList.contains('beat'), n = S.beats.length;
    const next = k === 'j' || (k === 'ArrowDown' && (review || onBeat)), prev = k === 'k' || (k === 'ArrowUp' && (review || onBeat));
    if (next || prev) { e.preventDefault(); go((sel ?? (next ? -1 : n)) + (next ? 1 : -1), false); }
    else if (k === 'Home' && onBeat) { e.preventDefault(); go(0); } else if (k === 'End' && onBeat) { e.preventDefault(); go(n - 1); }
    else if (k === 'r') setReview(!review);
    else if (k === 'Escape') { if (review) setReview(false); else if (sel !== null) { sel = null; rove(); panel(); server.act({op: 'ui', ui: {sel: null}}); } }
    else if (sel !== null && 'afu'.includes(k)) { e.preventDefault(); act(k === 'u' ? {op: 'undo'} : {op: k === 'a' ? 'approve' : 'flag', id: S.beats[sel].id}); }
    else if (sel !== null && /^[1-9]$/.test(k) && S.beats[sel].cands[+k - 1]) act({op: 'pick', id: S.beats[sel].id, cand: +k - 1});
  });
}
(async () => {
  S = await server.get_state(null);
  sel = S.ui.sel; review = S.ui.review; cur = sel ?? 0;
  build(); performance.mark('wf-first-render'); window.__wfReady = performance.now();
})();
