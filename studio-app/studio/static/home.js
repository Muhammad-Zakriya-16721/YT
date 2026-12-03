// Home screen (ms_S1): Continue card, New video card, project list. Shown while no video is open or after "Voice Studio" (brand) is clicked.
// State lives on the server (home_api); this file only draws and calls server.state / server.open_project.
const root = element.querySelector('#home-root') || element;
const $ = (s, e = root) => e.querySelector(s), esc = s => String(s == null ? '' : s).replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
const TAB = {Script: 'Script', Voice: 'Script', Visuals: 'Visuals', Render: 'Preview', Package: 'Package'};
let S = null, view = null, filter = '', busy = false, auto = false;
const live = document.createElement('div'); live.className = 'sr'; live.setAttribute('aria-live', 'polite'); root.appendChild(live);
function gotoTab(name) { const b = [...document.querySelectorAll('button[role=tab]')].find(x => x.textContent.trim() === name); if (b) b.click(); }
function setView(v) { if (v === 'tabs') auto = false; view = v; document.body.classList.toggle('studio-home', v === 'home'); root.hidden = v !== 'home'; if (v === 'home') draw(); }
function dots(p) { return `<span class="dots" aria-hidden="true">${p.flags.map(f => `<i class="${f ? 'on' : ''}"></i>`).join('')}</span>`; }
function chip(p) { const done = p.flags.filter(Boolean).length; return p.broken ? '<span class="chip bad">✖ unreadable</span>' : done === 5 ? '<span class="chip ok">✓ complete</span>' : `<span class="chip clay">Next: ${esc(p.next)}</span>`; }
function draw() {
  if (!S) return;
  const list = S.projects.filter(p => !filter || (p.title + ' ' + p.channel).toLowerCase().includes(filter));
  const last = S.projects[0];
  const cont = last ? `<div class="card cont"><div class="eyebrow">Continue</div><h2 class="serif">${esc(last.title)}</h2>
      <p class="note">${last.next ? 'Next step: ' + esc(last.next) + '.' : 'Every stage is done.'} ${last.paras} paragraphs.</p>
      <div class="prog" role="progressbar" aria-valuemin="0" aria-valuemax="5" aria-valuenow="${last.flags.filter(Boolean).length}" aria-label="Stages done"><i style="width:${last.flags.filter(Boolean).length * 20}%"></i></div>
      <div class="btns" style="justify-content:space-between;margin-top:10px"><span class="num">${last.flags.filter(Boolean).length} of 5 stages done</span><button class="btn pri sm" data-open="${esc(last.id)}" data-tab="${esc(TAB[last.next] || 'Script')}">Open ${esc(last.next || 'video')} →</button></div></div>` : '';
  root.querySelector('#home-main').innerHTML = `<div class="head"><div><div class="eyebrow">Welcome back</div><h1 class="serif">Your videos</h1></div>
      <div class="btns"><input id="home-search" type="search" placeholder="Search videos" aria-label="Search videos" value="${esc(filter)}"><button class="btn pri" data-new>+ New video</button></div></div>
    <div class="homegrid">${cont}<div class="card newc"><div class="eyebrow">Start</div><h2 class="serif">New video</h2><p class="note">Pick channel, title and narrator, paste a script, then make the voice.</p><div class="btns"><button class="btn pri sm" data-new>+ New video</button></div></div></div>
    <div class="eyebrow" style="margin:22px 0 6px">All videos</div>
    ${list.length ? `<table class="grid" aria-label="All videos"><thead><tr><th>Title</th><th>Stages</th><th>Status</th><th style="text-align:right">Edited</th></tr></thead><tbody>${list.map(p => `<tr class="prow" tabindex="0" role="link" data-open="${esc(p.id)}" aria-label="Open ${esc(p.title)}"><td><div class="serif ptitle">${esc(p.title)}</div><div class="note">${esc(p.channel)} · ${p.paras} paragraphs</div></td><td>${dots(p)}</td><td>${chip(p)}</td><td class="num" style="text-align:right">${esc(p.edited)}</td></tr>`).join('')}</tbody></table>
      <p class="note" style="margin-top:10px">Stages: ${S.stages.join(', ')}.</p>` : `<p class="note">${S.projects.length ? 'No video matches the search.' : 'No videos yet. Press “New video” to start.'}</p>`}`;
  const s = $('#home-search'); if (s) s.addEventListener('input', () => { filter = s.value.toLowerCase(); const pos = s.selectionStart; draw(); const n = $('#home-search'); n.focus(); n.setSelectionRange(pos, pos); });
}
async function load() { try { S = await server.state(null); } catch (e) { return; } if (view === null) { auto = !S.open; setView(S.open ? 'tabs' : 'home'); } else if (view === 'home' && auto && S.open) setView('tabs'); else if (view === 'home') draw(); }
async function open(id, tab) {
  if (busy) return; busy = true; live.textContent = 'Opening…';
  try { const r = await server.open_project(id); if (!r.ok) { live.textContent = r.error; return; }
    const b = document.querySelector('#btn-reload'); if (b) b.click();
    setView('tabs'); setTimeout(() => gotoTab(tab || 'Script'), 60); live.textContent = 'Opened'; } finally { busy = false; }
}
root.addEventListener('click', e => {
  const o = e.target.closest('[data-open]'); if (o) { open(o.dataset.open, o.dataset.tab); return; }
  if (e.target.closest('[data-new]')) { setView('tabs'); setTimeout(() => gotoTab('Script'), 60); }
});
root.addEventListener('keydown', e => { const r = e.target.closest && e.target.closest('.prow'); if (r && (e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); open(r.dataset.open, 'Script'); } });
document.addEventListener('click', e => { if (e.target.closest('#topbar .brand')) { load().then(() => setView('home')); } });
document.addEventListener('click', e => { const b = e.target.closest('#topbar button'); if (b && b.textContent.trim() === 'Open' && view === 'home') setTimeout(() => setView('tabs'), 300); });
root.innerHTML = '<div id="home-main"></div>'; root.appendChild(live);
load(); setInterval(() => { if (!document.hidden && view === 'home') load(); }, 1500);
