// IA v3 app frame (session 1): row 1 (brand, switcher, + menu, pages, Ctrl K, connection chip, bell, gear, Paste JSON, help), row 2 (8 steps), hint bar, footer, connection manager, palette. The Gradio controls it replaces stay as hidden plumbing:
// tabs are switched by clicking Gradio's own (hidden) tab buttons, sections are reloaded through the hidden #btn-reload, Gradio's status textbox is shown as a toast.
// Gradio re-runs this script when it re-mounts the component (e.g. after a lost connection): undo the previous run's global listeners and timers first.
(window.__off = window.__off || {})['shell'] && window.__off['shell'].forEach(f => f());
const __mine = window.__off['shell'] = [];
const on = (t, ev, fn, o) => { t.addEventListener(ev, fn, o); __mine.push(() => t.removeEventListener(ev, fn, o)); };
let __alive = true; __mine.push(() => { __alive = false; });
const VS = window.VS;
const $ = (s, e = root) => e.querySelector(s), $d = id => document.getElementById(id);
const esc = s => String(s == null ? '' : s).replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
const Studio = window.Studio = window.Studio || {};
// ONE string table for words that must not drift between pages (UX-03). Unbuilt features say T.later; nothing says 'session' or names a build step.
Studio.T = Studio.T || {later: 'Coming later'};
const toast = (tone, title, body) => Studio.toast({kind: tone === 'bad' ? 'error' : tone, title, text: body || ''});
let S = null;                                   // last full state (video list, sections) merged with the last poll
// ================================================================ Studio.conn: THE connection manager (one heartbeat, one poller registry; nothing else may poll)
// states: connected | reconnecting (after 2 fails: banner, backoff 2/4/8/15 s) | stopped (after ~90 s or 8 fails: dialog, ZERO timers) | offline (the browser has no network)
const TM = Object.assign({hb: 5000, backoff: [2000, 4000, 8000, 15000], stopMs: 90000, stopFails: 8, probeMs: 4000, callMs: 20000}, window.__vsTiming || {});
const conn = Studio.conn = (() => {
  const c = window.__vsConn = window.__vsConn || {state: 'connected', fails: 0, firstFail: 0, checks: 0, lastOk: Date.now(), t: 0, busy: false, wasDown: false, cf: 0};
  (c.pollers || new Map()).forEach(p => clearTimeout(p.t)); clearTimeout(c.t); c.t = 0;
  c.pollers = new Map(); c.subs = []; c.tm = TM; c.nextIn = 0;
  c.on = fn => { c.subs.push(fn); };
  const emit = (ev) => c.subs.forEach(f => { try { f(ev, c); } catch (e) { /* a view that is gone */ } });
  c.set = st => { if (c.state === st) return; c.state = st; document.body.dataset.conn = st; if (st !== 'connected') c.pollers.forEach(p => { clearTimeout(p.t); p.t = 0; }); else c.pollers.forEach(p => sched(p, 0)); emit('state'); };
  async function probe() {
    const ac = new AbortController(), t = setTimeout(() => ac.abort(), TM.probeMs);
    try { const r = await fetch('/healthz', {cache: 'no-store', signal: ac.signal}); const d = r.ok ? await r.json() : null; return !!(d && d.ok === true); }   // an HTML error page from a dead tunnel is not JSON: not delivered
    catch (e) { return false; } finally { clearTimeout(t); }
  }
  function later(ms) { clearTimeout(c.t); c.nextIn = ms; c.t = setTimeout(() => { c.t = 0; c.check(); }, ms); }
  c.check = async () => {
    if (c.busy) return; c.busy = true; clearTimeout(c.t); c.t = 0;
    try {
      let ok = await probe(); c.checks++;
      if (ok && c.cf >= 3 && c.callProbe) { try { await c.callProbe(); c.cf = 0; } catch (e) { ok = false; } }          // /healthz answers but the app's own calls keep failing: only a working call ends 'reconnecting'
      ok ? good() : bad();
    } finally { c.busy = false; }
  };
  function good() {
    c.fails = 0; c.firstFail = 0; c.lastOk = Date.now();          // cf (failed calls in a row) is reset only by a call that works (callOk), never by a good /healthz
    const was = c.state;
    if (was !== 'connected') { c.set('connected'); toast('ok', 'Back online.'); emit('online'); }
    later(TM.hb);
  }
  function bad() {
    const now = Date.now(); c.fails++; if (!c.firstFail) c.firstFail = now;
    if (navigator.onLine === false) { c.set('offline'); return; }                     // no timer: the browser's 'online' event restarts it
    if (c.fails >= TM.stopFails || now - c.firstFail >= TM.stopMs) { c.set('stopped'); clearTimeout(c.t); c.t = 0; emit('stopped'); return; }   // polling stops: zero timers
    if (c.fails >= 2) c.set('reconnecting');
    later(TM.backoff[Math.min(Math.max(c.fails - 1, 0), TM.backoff.length - 1)]); emit('tick');
  }
  c.callFail = () => { c.cf++; if (c.cf >= 3 && c.state === 'connected') { if (!c.firstFail) c.firstFail = Date.now(); c.set('reconnecting'); later(TM.backoff[0]); emit('tick'); } };
  c.callOk = () => { c.cf = 0; };
  c.now = () => { if (c.state === 'stopped') { c.fails = 0; c.firstFail = 0; c.set('reconnecting'); } clearTimeout(c.t); c.t = 0; c.check(); };
  let softAt = 0;
  c.soft = () => { const n = Date.now(); if (c.state === 'connected' && !c.busy && n - softAt > 1000) { softAt = n; c.check(); } };      // a page call failed: ask /healthz right away
  function sched(p, first) { clearTimeout(p.t); if (c.state !== 'connected') return; p.t = setTimeout(async () => { p.t = 0; if (!document.hidden && c.state === 'connected') { try { await p.fn(); } catch (e) { /* the call helper reports */ } } sched(p); }, first == null ? p.ms : first); }
  c.every = (name, fn, ms, first) => { const old = c.pollers.get(name); if (old) clearTimeout(old.t); const p = {fn, ms, t: 0}; c.pollers.set(name, p); sched(p, first == null ? ms : first); return p; };
  c.stop = name => { const p = c.pollers.get(name); if (p) { clearTimeout(p.t); c.pollers.delete(name); } };
  c.timers = () => (c.t ? 1 : 0) + [...c.pollers.values()].filter(p => p.t).length;
  window.addEventListener('offline', () => { clearTimeout(c.t); c.t = 0; c.set('offline'); });
  window.addEventListener('online', () => { if (c.state === 'offline') c.now(); });
  if (navigator.onLine === false) c.state = 'offline';
  document.body.dataset.conn = c.state; later(TM.hb);
  return c;
})();
__mine.push(() => { conn.subs = []; conn.pollers.forEach(p => clearTimeout(p.t)); conn.pollers.clear(); clearTimeout(conn.t); conn.t = 0; });
const every = (fn, ms) => conn.every('shell-' + (every.n = (every.n || 0) + 1), fn, ms);
conn.callProbe = async () => { const r = await Promise.race([server.act({op: 'poll'}), new Promise((_, rej) => setTimeout(() => rej(new Error('timeout')), TM.callMs))]); if (!r || typeof r !== 'object') throw new Error('not delivered'); };
// a call to the server: never a toast storm. Anything that is not a JSON object (undefined, a 502 HTML page) counts as "not delivered".
const act = async a => {
  let r; const to = new Promise((_, rej) => setTimeout(() => rej(new Error('timeout')), TM.callMs)); Studio.inflight++;
  try { r = await Promise.race([String(a && a.op).startsWith('insp_') ? Studio.guard('insp', x => server.act(x), a) : server.act(a), to]); } catch (e) { r = undefined; } finally { Studio.inflight--; }
  if (!r || typeof r !== 'object') { conn.callFail(); conn.soft(); authCheck(); throw new Error('not delivered'); }
  conn.callOk(); return r;
};
// health is fine but the session is gone (401): go back to the login page instead of showing a dead app
let authAt = 0;
async function authCheck() {
  const n = Date.now(); if (n - authAt < 3000) return; authAt = n;
  try { const r = await fetch('/config', {credentials: 'same-origin', cache: 'no-store', headers: {Accept: 'application/json'}}); if (r.status === 401) location.href = '/login?next=' + encodeURIComponent(location.pathname + location.search); } catch (e) { /* the manager handles an unreachable server */ }
}
const ICON = {
  home: '<path d="M4 11l8-6.5 8 6.5"/><path d="M6 10v9h12v-9"/>', mic: '<rect x="9" y="4" width="6" height="10" rx="3"/><path d="M6 11.5a6 6 0 0 0 12 0M12 17.5V20"/>',
  palette: '<path d="M12 4a8 8 0 1 0 0 16c1.2 0 1.7-.8 1.4-1.7-.3-.9.2-1.8 1.2-1.8H16a4 4 0 0 0 4-4C20 6.6 16.4 4 12 4z"/><circle cx="8.5" cy="11" r=".9" fill="currentColor"/><circle cx="12" cy="8" r=".9" fill="currentColor"/><circle cx="15.5" cy="10.5" r=".9" fill="currentColor"/>',
  grid: '<rect x="4" y="4" width="7" height="7" rx="1.5"/><rect x="13" y="4" width="7" height="7" rx="1.5"/><rect x="4" y="13" width="7" height="7" rx="1.5"/><rect x="13" y="13" width="7" height="7" rx="1.5"/>',
  sliders: '<path d="M5 8h9M18 8h1M5 16h1M10 16h9"/><circle cx="16" cy="8" r="2"/><circle cx="8" cy="16" r="2"/>', search: '<circle cx="11" cy="11" r="6"/><path d="M15.5 15.5L20 20"/>',
  braces: '<path d="M9 4.5c-2 0-2.5 1-2.5 2.5v2c0 1.2-.7 2-2 3 1.3 1 2 1.8 2 3v2c0 1.5.5 2.5 2.5 2.5M15 4.5c2 0 2.5 1 2.5 2.5v2c0 1.2.7 2 2 3-1.3 1-2 1.8-2 3v2c0 1.5-.5 2.5-2.5 2.5"/>',
  back: '<path d="M19 12H5M11 6l-6 6 6 6"/>', next: '<path d="M5 12h14M13 6l6 6-6 6"/>', lock: '<rect x="5.5" y="10.5" width="13" height="9" rx="2"/><path d="M8.5 10.5V8a3.5 3.5 0 0 1 7 0v2.5"/>',
  video: '<rect x="3.5" y="6.5" width="12" height="11" rx="2"/><path d="M15.5 10.5l5-3v9l-5-3"/>', phone: '<rect x="8" y="3.5" width="8" height="17" rx="2"/><path d="M11 17.5h2"/>',
  plug: '<path d="M9 4v5M15 4v5M7 9h10v3a5 5 0 0 1-10 0zM12 17v3"/>', cloud: '<path d="M7 18a4 4 0 0 1-.5-8A5.5 5.5 0 0 1 17 8.5 4.5 4.5 0 0 1 17.5 18z"/>',
  wifi: '<path d="M4 9.5a12 12 0 0 1 16 0M7 13a7.5 7.5 0 0 1 10 0M10 16.5a3 3 0 0 1 4 0"/><circle cx="12" cy="19" r=".7" fill="currentColor"/>', warn: '<path d="M12 4.5l8.5 14.5h-17z"/><path d="M12 10v3.6"/><circle cx="12" cy="16.2" r=".4" fill="currentColor"/>',
  chev: '<path d="M6 9l6 6 6-6"/>', plus: '<path d="M12 5v14M5 12h14"/>', info: '<circle cx="12" cy="12" r="8.5"/><path d="M12 11v5.2"/><circle cx="12" cy="7.8" r=".6" fill="currentColor"/>',
  dot: '<circle cx="12" cy="12" r="8.5"/>', dash: '<circle cx="12" cy="12" r="8.5" stroke-dasharray="2.2 3.4"/><path d="M9 12h6"/>', done: '<circle cx="12" cy="12" r="8.5" fill="currentColor" fill-opacity=".16"/><path d="M8.2 12.4l2.6 2.6 5-5.4"/>',
  prog: '<circle cx="12" cy="12" r="8.5" opacity=".3"/><path class="ring" d="M12 3.5a8.5 8.5 0 0 1 8.5 8.5"/>'
};
const xi = (n, s) => `<svg class="vs-i" viewBox="0 0 24 24" aria-hidden="true" style="width:${s || 16}px;height:${s || 16}px">${ICON[n] || ''}</svg>`;
const G = {done: 'done', progress: 'prog', attn: 'warn', todo: 'dot', locked: 'lock', notbuilt: 'dash'};         // step state -> glyph (shape carries the meaning, R9)
const GC = {done: 'done', progress: 'prog', attn: 'attn', todo: 'todo', locked: 'lock', notbuilt: 'notbuilt'};
const GW = {done: 'done', progress: 'in progress', attn: 'needs attention', todo: 'not started', locked: 'locked', notbuilt: 'not built yet'};
const sg = st => `<svg class="g g-${GC[st] || 'todo'}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${ICON[G[st] || 'dot']}</svg>`;
const STEPKEYS = ['script', 'voice', 'look', 'scenes', 'subtitles', 'review', 'render', 'package'];
const LAB = {script: 'Script', voice: 'Voice', look: 'Look', scenes: 'Scenes', subtitles: 'Subtitles', review: 'Review', render: 'Render', package: 'Package'};
const TAB_OF = {script: 'Script', voice: 'Script', scenes: 'Visuals', render: 'Preview'};       // step -> the (hidden) Gradio tab that holds its page
const PAGES = [['home', 'Home', 'home'], ['voices', 'Voices', 'mic'], ['styles', 'Styles', 'palette'], ['library', 'Library', 'grid'], ['settings', 'Settings', 'sliders']];
const PAGE_NOTE = {library: 'Your media library will be here.', settings: 'App settings, backup and export will be here.'};
document.querySelectorAll('#vs-shell,#vs-foot').forEach(e => e.remove());
const shell = document.createElement('div'); shell.id = 'vs-shell'; shell.className = 'vsh';
shell.innerHTML = `<header class="b1" id="topbar" role="banner"><div class="in">
  <button class="brand" type="button" id="brand" aria-label="Voice Studio: Home"><i class="mark"></i><span class="bn">Voice Studio</span></button>
  <button class="sw" id="sw-btn" type="button" data-vs-popover="sw-pop" aria-haspopup="dialog" aria-expanded="false" aria-controls="sw-pop"><span class="tt"><small>Video</small><b id="sw-t">No video</b></span>${xi('chev', 16)}</button>
  <button class="vs-ibtn vs-ibtn--outline" id="plus-btn" type="button" data-vs-popover="plus-pop" aria-haspopup="menu" aria-expanded="false" aria-controls="plus-pop" aria-label="New video or short (N)" data-vs-tip="New video or short">${xi('plus', 16)}</button>
  <nav class="gt" id="gt" aria-label="Main"><div role="tablist" aria-label="Pages" style="display:flex">${PAGES.map(([k, l, i]) => `<button type="button" role="tab" data-page="${k}" id="gt-${k}" aria-selected="false" tabindex="-1">${xi(i, 16)}<span>${l}</span></button>`).join('')}</div><i class="ind" id="gt-ind"></i></nav>
  <div class="fx"></div>
  <button class="kcmd" id="kcmd" type="button" aria-haspopup="dialog" aria-expanded="false" aria-controls="st-pal" aria-label="Quick actions (Ctrl K)">${xi('search', 14)}<span>Quick actions</span><kbd>Ctrl K</kbd></button>
  <button class="saved" id="chip" type="button" data-vs-popover="cp" aria-haspopup="dialog" aria-expanded="false" aria-controls="cp" aria-label="Save and connection details" data-s="connected"><i></i><span id="chip-t">Connected</span><svg class="vs-i" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 9l6 6 6-6"/></svg></button>
  <button class="vs-ibtn vs-ibtn--outline st-bell" id="st-bell" type="button" data-vs-popover="st-hist" aria-expanded="false" aria-haspopup="dialog" aria-controls="st-hist" aria-label="Notifications" data-vs-tip="Notifications"><span data-vs-icon="bell" data-size="16"></span><i class="st-dot" id="st-dot" hidden></i></button>
  <button class="vs-ibtn vs-ibtn--outline" id="btn-settings" type="button" data-vs-popover="st-set" aria-expanded="false" aria-haspopup="dialog" aria-controls="st-set" aria-label="Quick settings" data-vs-tip="Quick settings"><span data-vs-icon="gear" data-size="16"></span></button>
  <button class="vs-btn vs-btn--secondary vs-btn--sm pj" id="btn-paste" type="button" aria-label="Paste JSON">${xi('braces', 16)}<span>Paste JSON</span></button>
  <button class="vs-ibtn vs-ibtn--outline" id="btn-help" type="button" aria-label="Help and shortcuts (?)" data-vs-tip="Help and shortcuts (?)"><span data-vs-icon="info" data-size="16"></span></button>
</div></header>
<div class="b2" id="row2" hidden><div class="pl" id="pl" style="--p:0"><i></i></div><div class="in">
  <div class="vt"><button class="back" id="back-home" type="button" aria-label="Back to Home">${xi('back', 14)}<span>Home</span></button><h2 id="vt-t" tabindex="0" role="link" title="Open video overview">New video</h2><span class="draft" id="vt-draft" hidden>draft</span></div>
  <nav class="steps" id="steps" role="tablist" aria-label="Steps of this video">${STEPKEYS.map(k => `<button type="button" class="s" role="tab" data-step="${k}" id="s-${k}" aria-selected="false" data-state="locked"></button>`).join('')}<i class="ind" id="st-ind"></i></nav>
  <div class="fx"></div><button type="button" id="step-i" data-vs-info="Each step uses the result of the one before. Locked steps open when the step before is done." data-doc="steps" aria-label="About this step"></button><div class="stat" id="stat" role="status"><b>0</b><span class="lg"> of 8 done</span><span class="sm">/8</span></div>
  <button class="vs-btn vs-btn--secondary vs-btn--sm adv" id="adv" type="button" disabled data-vs-tip="Open a video step to see its advanced settings" aria-describedby="adv-why" aria-label="Advanced settings for this step (Alt+.)">${xi('sliders', 14)}<span>Advanced</span><kbd>Alt .</kbd></button><span class="sr-only" id="adv-why">Open a video step to see its advanced settings</span>
</div></div>
<div class="b2 b2--back" id="backrow" hidden><div class="in"><button class="back" id="back-from" type="button"></button></div></div>
<div class="recon" id="recon" role="status" hidden><div class="in"><span id="recon-i"></span><span id="recon-t"></span><div class="fx"></div><button class="vs-btn vs-btn--secondary vs-btn--sm" id="recon-now" type="button">Try now</button></div></div>
<div class="hintbar" id="hintbar" hidden><div class="in" style="gap:10px">${xi('info', 14)}<span><b>What is next</b> &nbsp;<span id="hint-t"></span></span><div class="fx"></div><button class="mini" id="why-btn" type="button" data-vs-popover="why-pop" aria-haspopup="dialog" aria-expanded="false" aria-controls="why-pop">Why this order?</button><button class="vs-ibtn" id="hint-x" type="button" aria-label="Hide hints for this video"><span data-vs-icon="close" data-size="14"></span></button></div></div>
<div class="vs-pop vs-pop--panel" id="why-pop" role="dialog" aria-label="Why this order" data-align="end" hidden><p style="margin:0;max-width:320px">Each step uses the result of the one before: the voice sets the timing, the timing sets the scenes, the scenes set what the captions sit on. You can always go back to a finished step. Review is built in a later session and never blocks you.</p></div>
<div class="vs-pop vs-pop--panel swp" id="sw-pop" role="dialog" aria-label="Switch video" data-max-h="560" hidden><div class="sw-search vs-search" data-vs="search">${xi('search', 14)}<input id="sw-q" placeholder="Find a video" aria-label="Find a video" autocomplete="off" role="combobox" aria-expanded="true" aria-controls="sw-list" aria-autocomplete="list" data-autofocus><button type="button" data-vs-info="Switching keeps the same step when it is unlocked in the other video. The number shows what needs attention." data-doc="switcher" aria-label="About the switcher"></button></div><ul class="swl" id="sw-list" role="listbox" aria-label="Videos"></ul></div>
<div class="vs-pop vs-pop--panel menu3" id="plus-pop" role="menu" aria-label="New" data-align="start" hidden><div class="mh">New <button type="button" data-vs-info="A new video or short is always blank. The video you have open stays as it is." data-doc="plus-menu" aria-label="About the new menu"></button></div>
  <button class="mi" role="menuitem" id="mi-video" type="button">${xi('video', 16)}<span><b>New video</b><small>Blank script, 16:9</small></span><kbd>N</kbd></button>
  <button class="mi" role="menuitem" id="mi-short" type="button">${xi('phone', 16)}<span><b>New short</b><small>Blank script, 9:16</small></span><kbd>Shift N</kbd></button>
  <button class="mi" role="menuitem" id="mi-import" type="button">${xi('braces', 16)}<span><b>Import project JSON</b><small id="mi-import-s">Applies to the open video</small></span></button></div>
<div class="vs-pop vs-pop--panel cp" id="cp" role="dialog" aria-label="Save and connection details" data-align="end" hidden><div class="sh-info__t">Connection <button type="button" data-vs-info="Last save and last contact come from the server. If it stops answering, a banner appears and the page stops asking until you press Try now." data-doc="connection" aria-label="About the connection"></button></div><dl id="cp-rows"></dl><div class="sh-info__f"><button class="vs-btn vs-btn--secondary vs-btn--sm" id="cp-retry" type="button"><span data-vs-icon="retry" data-size="14"></span>Retry now</button></div></div>
<div class="vs-modal" id="stopped" data-static hidden><div class="vs-scrim"></div><div class="vs-dialog stopd" aria-labelledby="stopped-t"><h2 id="stopped-t">${xi('plug', 20)}The server has stopped</h2><p style="margin:0;color:var(--vs-mute)">Colab probably timed out or was closed. Your work is saved on Drive. You can read everything here, but nothing can run until the server is back.</p>
  <p style="margin:0" id="st-new"><b>A restarted notebook always has a NEW link. Open the notebook, run it, open the new link.</b> Your video is safe on Drive: press Continue on Home.</p>
  <ol><li>Open your Colab notebook.</li><li>Run the notebook (Runtime &gt; Run all); the 3rd cell prints the new link and password.</li><li>Open the new link in a new tab. This page cannot reconnect to a restarted notebook by itself.</li></ol>
  <div class="act"><a class="vs-btn vs-btn--primary" id="st-colab" href="https://colab.research.google.com/" target="_blank" rel="noopener">${xi('cloud', 16)}<span id="st-colab-l">Open Colab</span></a><button class="vs-btn vs-btn--secondary" id="st-copy" type="button"><span data-vs-icon="copy" data-size="14"></span><span id="st-copy-l">Copy steps</span></button><button class="vs-btn vs-btn--ghost" id="st-again" type="button" data-vs-tip="Only helps after a short network break. After a restart this link is gone: use the new link.">Try this link again</button></div>
  <p class="meta" id="st-nbnote" style="margin:0"></p><div class="meta"><span id="st-m1">last contact -</span><span id="st-m2">checked 0 times</span><span>stopped polling</span></div></div></div>
<div class="vs-modal" id="help-dlg" hidden><div class="vs-scrim"></div><div class="vs-dialog" aria-labelledby="help-t" style="width:min(560px,94vw)"><h2 id="help-t">Help and shortcuts</h2>
  <dl class="sh-rows"><div><dt>Ctrl K</dt><dd>Quick actions</dd></div><div><dt>N / Shift N</dt><dd>New video / new short</dd></div><div><dt>Alt Right / Alt Left</dt><dd>Next / previous step</dd></div><div><dt>Alt .</dt><dd>Advanced settings of this step (the Inspector)</dd></div><div><dt>Esc</dt><dd>Close the top overlay</dd></div><div><dt>?</dt><dd>This list</dd></div></dl>
  <div class="vs-dialog__foot"><button class="vs-btn vs-btn--secondary" id="help-fr" type="button">Show the first-run guide</button><span class="sh-spacer"></span><button class="vs-btn vs-btn--ghost" data-vs-close type="button">Close</button></div></div></div>
<div class="vs-layer-page" id="vs-layer" hidden></div>
`;
const foot = document.createElement('footer'); foot.id = 'vs-foot'; foot.className = 'ft'; foot.hidden = true;
foot.innerHTML = `<div class="in"><div class="st"><span id="ft-g"></span><button type="button" id="ft-i" data-vs-info="Done and Missing come from the same check as the step row. Missing items are links to where they are fixed. Next opens when this step is done." data-doc="footer" aria-label="About Done, Missing and Next"></button><div class="tt"><div class="row1" id="ft-1"></div><small class="miss" id="ft-2"></small></div></div><div class="fx"></div>
  <span class="why" id="ft-why" hidden>${xi('lock', 15)}<span id="ft-why-t"></span></span>
  <button class="vs-btn vs-btn--secondary" id="ft-back" type="button" data-vs-offline-ok>${xi('back', 14)}<span>Back</span></button>
  <button class="vs-btn vs-btn--primary next" id="ft-next" type="button" data-vs-offline-ok><span id="ft-next-l">Next</span>${xi('next', 14)}<kbd>Alt →</kbd></button></div>`;
document.body.prepend(shell); document.body.appendChild(foot);          // the frame comes first in the DOM so the Tab order follows the screen
__mine.push(() => { shell.remove(); foot.remove(); });
const root = shell;
// the old status/Info/Paste/Notifications/Settings popovers (markup unchanged from the previous header, kept for every page that uses them)
root.insertAdjacentHTML('beforeend', `
<div class="vs-pop vs-pop--panel st-hist" id="st-hist" role="dialog" aria-label="Notifications" data-align="end" data-max-h="560" hidden><div class="sh-info__h"><div class="sh-info__t">Notifications</div><button class="vs-btn vs-btn--ghost vs-btn--sm" id="st-hist-clear" type="button">Clear</button></div><ol class="st-list" id="st-list" aria-label="Last 30 notifications"></ol>
  <label class="vs-switch st-quietrow"><input type="checkbox" role="switch" id="st-quiet-h"><span class="vs-switch__track"><i></i></span>Quiet mode: only errors pop up</label></div>
<div class="vs-pop vs-pop--panel st-set" id="st-set" role="dialog" aria-label="Settings" data-align="end" data-max-h="620" hidden><div class="sh-info__h"><div class="sh-info__t">Settings</div></div>
  <div class="st-row"><span class="vs-cap">Motion</span><div class="vs-seg" data-vs="seg" role="radiogroup" aria-label="Motion" id="st-motion"><i class="vs-seg__thumb"></i><button class="vs-seg__opt" role="radio" data-value="system" aria-checked="true" type="button">System</button><button class="vs-seg__opt" role="radio" data-value="reduce" aria-checked="false" type="button">Reduce</button><button class="vs-seg__opt" role="radio" data-value="full" aria-checked="false" type="button">Full</button></div></div>
  <div class="st-row"><span class="vs-cap">Editor text size</span><div class="vs-seg" data-vs="seg" role="radiogroup" aria-label="Editor text size" id="st-size"><i class="vs-seg__thumb"></i><button class="vs-seg__opt" role="radio" data-value="S" aria-checked="false" type="button">S</button><button class="vs-seg__opt" role="radio" data-value="M" aria-checked="true" type="button">M</button><button class="vs-seg__opt" role="radio" data-value="L" aria-checked="false" type="button">L</button></div></div>
  <div class="st-row"><span class="vs-cap">Density</span><div class="vs-seg" data-vs="seg" role="radiogroup" aria-label="Density" id="st-density"><i class="vs-seg__thumb"></i><button class="vs-seg__opt" role="radio" data-value="comfortable" aria-checked="true" type="button">Comfortable</button><button class="vs-seg__opt" role="radio" data-value="compact" aria-checked="false" type="button">Compact</button></div></div>
  <div class="st-row"><span class="vs-cap">Listen-through speed</span><div class="vs-seg" data-vs="seg" role="radiogroup" aria-label="Listen-through speed" id="st-speed"><i class="vs-seg__thumb"></i>${[0.75, 1, 1.25, 1.5, 2].map(v => `<button class="vs-seg__opt" role="radio" data-value="${v}" aria-checked="${v === 1}" type="button">${v}×</button>`).join('')}</div></div>
  <label class="vs-switch st-quietrow"><input type="checkbox" role="switch" id="st-quiet"><span class="vs-switch__track"><i></i></span>Quiet mode: only errors pop up</label>
  <label class="vs-switch st-quietrow"><input type="checkbox" role="switch" id="st-chime"><span class="vs-switch__track"><i></i></span>Soft chime when audio finishes</label></div>
<div class="vs-modal" id="st-pal" data-vs-indicator="kcmd" hidden><div class="vs-scrim"></div><div class="vs-dialog st-pal" aria-label="Quick actions"><div class="vs-search st-pal__q" data-vs="search">${xi('search', 14)}<input id="st-pal-in" placeholder="Type a command or a paragraph number" aria-label="Type a command or a paragraph number" autocomplete="off" data-autofocus role="combobox" aria-expanded="true" aria-controls="st-pal-list" aria-autocomplete="list"></div><ul class="st-pal__list" id="st-pal-list" role="listbox" aria-label="Quick actions"></ul><div class="st-pal__f">↑↓ choose · Enter run · Esc close <button type="button" data-vs-info="Type a few letters to jump to a step, run an action or switch video. Unavailable actions only show when you type their name, with the reason." data-doc="palette" aria-label="About quick actions"></button></div></div></div>
<div class="vs-modal" id="sh-dlg" hidden><div class="vs-scrim"></div><div class="vs-dialog sh-dlg" aria-labelledby="sh-dlg-t" aria-describedby="sh-dlg-d"><h2 id="sh-dlg-t">Paste JSON</h2><p id="sh-dlg-d">One section <code>{"section":…,"name":…,"data":{…}}</code> or a list of them. Nothing is applied unless every part is valid.</p>
  <div class="vs-field" style="margin-top:14px"><textarea class="vs-field__ctl sh-json" id="sh-json" placeholder=" " data-autofocus spellcheck="false"></textarea><label class="vs-field__label" for="sh-json">JSON</label><i class="vs-field__line"></i></div><div class="vs-help" id="sh-json-h" hidden></div>
  <div class="vs-dialog__foot sh-dlg__foot"><div class="vs-select sh-ai" data-vs="select" id="sh-ai-sel" data-placeholder="AI instructions for…"><span class="vs-select__label">AI instructions for</span><button class="vs-select__btn" type="button"><span class="vs-select__val"></span><span class="vs-select__chev" data-vs-icon="chevron"></span></button><div class="vs-list" id="sh-ai-list"></div></div>
  <button class="vs-btn vs-btn--secondary" id="sh-ai-go" type="button"><span data-vs-icon="copy" data-size="14"></span>Copy AI instructions</button><span class="sh-spacer"></span><button class="vs-btn vs-btn--ghost" data-vs-close type="button">Cancel</button><button class="vs-btn vs-btn--primary" id="sh-json-go" type="button">Apply</button></div></div></div>`);
VS.init(root);

// ---------------------------------------------------------------- copy helper, paste dialog
async function copyText(t, what) { try { await navigator.clipboard.writeText(t); toast('ok', `Copied ${what}.`); } catch (e) { const x = document.createElement('textarea'); x.value = t; x.style.cssText = 'position:fixed;left:0;top:0;opacity:.01'; document.body.appendChild(x); x.select(); let ok = false; try { ok = document.execCommand('copy'); } catch (e2) { } x.remove(); toast(ok ? 'ok' : 'bad', ok ? `Copied ${what}.` : 'Copy was blocked by the browser. Select the text and copy it by hand.'); } }
let aiSec = 'all';
function drawAi() { const old = $d('sh-ai-sel'); if (!old || old.dataset.built) return; const opts = ['all'].concat(S.sections).map(x => `<div role="option" data-value="${esc(x)}"${x === 'all' ? ' data-selected' : ''} data-label="${x === 'all' ? 'All sections' : esc(x)}">${x === 'all' ? 'All sections' : esc(x)}</div>`).join(''); const par = old.parentNode; const h = document.createElement('div'); h.innerHTML = `<div class="vs-select sh-ai" data-vs="select" id="sh-ai-sel" data-built="1"><span class="vs-select__label">AI instructions for</span><button class="vs-select__btn" type="button"><span class="vs-select__val"></span><span class="vs-select__chev" data-vs-icon="chevron"></span></button><div class="vs-list">${opts}</div></div>`; const n = h.firstChild; par.replaceChild(n, old); VS.init(par); n.addEventListener('vs:change', () => { aiSec = n.dataset.value || 'all'; }); }
window.studioPaste = () => { if (S && S.sections) drawAi(); $d('sh-json-h').hidden = true; $d('sh-json').parentNode.removeAttribute('data-invalid'); VS.open('sh-dlg', $('#btn-paste')); };
$('#btn-paste').onclick = () => window.studioPaste();
$d('sh-json-go').onclick = async () => { const b = $d('sh-json-go'); VS.busy(b, true); const h = $d('sh-json-h'); try { const r = await act({op: 'paste', text: $d('sh-json').value}); if (r.ok) { VS.close($d('sh-dlg')); toast('ok', (r.lines || ['Applied.']).join(' · ').slice(0, 240)); const rb = document.querySelector('#btn-reload'); if (rb) rb.click(); document.dispatchEvent(new CustomEvent('studio:changed')); } else { h.textContent = r.error || 'Could not apply.'; h.hidden = false; $d('sh-json').parentNode.setAttribute('data-invalid', ''); } } finally { VS.busy(b, false); } };
$d('sh-ai-go').onclick = async () => { const r = await act({op: 'ai', section: aiSec}); if (r.ok) copyText(r.text, 'AI instructions'); else toast('bad', r.error); };
// ================================================================ Studio: shared notifications, prefs, commands, connection, title, save state (used by every page)
Studio.prefs = Object.assign(Studio.prefs || {}, {motion: 'system', text_size: 'M', density: 'comfortable', quiet: false, listen_speed: 1, chime: false, leave_warn: true, show_archived: true}, Studio.prefs || {});
const hist = [], liveT = new Map(); let unread = 0;
const TONE = {error: 'bad', ok: 'ok', info: 'info', warn: 'warn'}, TIMEOUT = {error: 0, ok: 4000, info: 6000, warn: 8000};
function anyOverlay() { return !!document.querySelector('.vs-modal:not([hidden]), .vs-pop[data-open]'); }
Studio.toast = function (o) {
  const kind = o.kind || 'info', title = o.title || o.text || '', body = o.title ? (o.text || '') : '', now = new Date();
  hist.unshift({t: now, kind, title, body, para: o.para == null ? null : o.para}); if (hist.length > 30) hist.pop(); unread++; drawHist();
  if (Studio.prefs.quiet && kind !== 'error') return null;
  const key = o.key || [kind, title, body].join('|'), old = liveT.get(key);
  if (old && old.isConnected && !old._gone) { old._n = (old._n || 1) + 1; const t = old.querySelector('.vs-toast__t'); if (t) t.textContent = `${title} ×${old._n}`; return old; }
  const tmo = o.timeout != null ? o.timeout : TIMEOUT[kind], n = VS.toast({tone: TONE[kind] || 'info', title, body, timeout: tmo});
  if (tmo > 0) setTimeout(() => { if (n.isConnected && !n._gone && !n.matches(':hover') && !n.contains(document.activeElement)) n.dismiss(); }, tmo + 1500);          // watchdog: a toast never outlives its timeout (stale 'Created EP..' toasts)
  if (o.action) { const b = document.createElement('button'); b.type = 'button'; b.className = 'vs-btn vs-btn--secondary vs-btn--sm st-act'; b.textContent = o.action.label; b.onclick = () => { o.action.fn(); n.dismiss(); }; n.querySelector('div').appendChild(b); }
  liveT.set(key, n);
  const alive = () => [...liveT.values()].filter(x => x.isConnected && !x._gone);
  while (alive().length > 2) alive()[0].dismiss();                                  // UX-01: at most 2 at once (older ones go; they stay in the bell list)
  clearBtn(); return n;
};
function liveToasts() { return [...liveT.values()].filter(x => x.isConnected && !x._gone); }
function clearBtn() { setTimeout(() => { let b = $d('st-clear'); if (!b) { b = document.createElement('button'); b.id = 'st-clear'; b.type = 'button'; b.className = 'vs-btn vs-btn--ghost vs-btn--sm st-clear'; b.textContent = 'Clear all'; b.onclick = () => liveToasts().forEach(n => n.dismiss()); document.body.appendChild(b); }
  const l = liveToasts(); b.hidden = l.length < 2; const box = document.querySelector('.vs-toasts'); if (box && l.length >= 2) b.style.bottom = (innerHeight - box.getBoundingClientRect().top + 8) + 'px'; }, 60); }
every(clearBtn, 700);
on(document, 'keydown', e => { if (e.key === 'Escape' && !e.defaultPrevented && !anyOverlay()) { const l = liveToasts(); if (l.length) { l[l.length - 1].dismiss(); } } });
const GL = {error: 'blocked', ok: 'reviewed', info: 'info', warn: 'flagged'};
function drawHist() {
  const dot = $d('st-dot'); if (dot) dot.hidden = unread === 0; const l = $d('st-list'); if (!l) return;
  l.innerHTML = hist.length ? hist.map((h, i) => `<li class="st-item" data-tone="${TONE[h.kind] || 'info'}"><span class="st-item__i">${VS.icon(GL[h.kind] || 'info', 15)}</span><div class="st-item__b"><div class="st-item__t">${esc(h.title)}</div>${h.body ? `<div class="st-item__s">${esc(h.body)}</div>` : ''}<div class="st-item__m"><span class="vs-num">${String(h.t.getHours()).padStart(2, '0')}:${String(h.t.getMinutes()).padStart(2, '0')}</span>${h.para != null ? `<button class="st-jump" type="button" data-p="${h.para}">Paragraph ${h.para + 1}</button>` : ''}</div></div></li>`).join('') : '<li class="sh-info__n">Nothing yet. Finished and failed actions are listed here.</li>';
  $$$('.st-jump', l).forEach(b => b.onclick = () => { document.dispatchEvent(new CustomEvent('studio:jump', {detail: {para: +b.dataset.p}})); const t = $('#st-bell'); t && t.click(); });
}
function $$$(s, e) { return [...(e || document).querySelectorAll(s)]; }
$('#st-bell').addEventListener('click', () => { unread = 0; drawHist(); });
$d('st-hist-clear').onclick = () => { hist.length = 0; drawHist(); };
// ---- preferences: applied at once, saved on the server (small JSON), cached in localStorage only as a convenience
function applyPrefs() {
  const p = Studio.prefs, r = document.documentElement; VS.setMotion(p.motion); r.dataset.textSize = p.text_size; r.dataset.density = p.density;
  const set = (id, v) => { const g = $d(id); if (!g) return; $$$('[role=radio]', g).forEach(b => b.setAttribute('aria-checked', String(b.dataset.value) === String(v))); const i = $$$('[role=radio]', g).findIndex(b => String(b.dataset.value) === String(v)); g.style.setProperty('--i', i < 0 ? 0 : i); };
  set('st-motion', p.motion); set('st-size', p.text_size); set('st-density', p.density); set('st-speed', p.listen_speed); $d('st-quiet').checked = !!p.quiet; $d('st-quiet-h').checked = !!p.quiet; $d('st-chime').checked = !!p.chime;
  try { localStorage.setItem('vs-prefs', JSON.stringify(p)); } catch (e) { /* private window: ignore */ }
  document.dispatchEvent(new CustomEvent('studio:prefs', {detail: p}));
}
Studio.setPref = async function (k, v) { Studio.prefs[k] = v; applyPrefs(); try { const r = await act({op: 'prefs_set', key: k, value: v}); if (r.ok === false) toast('bad', r.error || 'The setting was not saved.'); } catch (e) { toast('bad', 'The setting was not saved: the app did not answer.'); } };
try { const c = JSON.parse(localStorage.getItem('vs-prefs') || 'null'); if (c) Object.assign(Studio.prefs, c); } catch (e) { /* no cache */ }
applyPrefs();
act({op: 'prefs_get'}).then(r => { if (r && r.prefs) { Object.assign(Studio.prefs, r.prefs); applyPrefs(); } }).catch(() => { });
[['st-motion', 'motion'], ['st-size', 'text_size'], ['st-density', 'density'], ['st-speed', 'listen_speed']].forEach(([id, k]) => $d(id).addEventListener('vs:change', e => { const v = e.detail.value; Studio.setPref(k, k === 'listen_speed' ? +v : v); }));
$d('st-quiet').addEventListener('change', e => Studio.setPref('quiet', e.target.checked)); $d('st-quiet-h').addEventListener('change', e => Studio.setPref('quiet', e.target.checked)); $d('st-chime').addEventListener('change', e => { Studio.setPref('chime', e.target.checked); if (e.target.checked) Studio.chime(true); });
Studio.chime = function (force) { if (!Studio.prefs.chime && !force) return; try { const A = window.AudioContext || window.webkitAudioContext, c = new A(), t = c.currentTime; [660, 880].forEach((f, i) => { const o = c.createOscillator(), g = c.createGain(); o.frequency.value = f; o.type = 'sine'; g.gain.setValueAtTime(0.0001, t + i * 0.16); g.gain.exponentialRampToValueAtTime(0.08, t + i * 0.16 + 0.02); g.gain.exponentialRampToValueAtTime(0.0001, t + i * 0.16 + 0.35); o.connect(g); g.connect(c.destination); o.start(t + i * 0.16); o.stop(t + i * 0.16 + 0.4); }); setTimeout(() => c.close(), 900); } catch (e) { /* no WebAudio */ } };
// ---- tab title, save state, leave-page warning
Studio.title = t => { document.title = t ? `${t} · Voice Studio` : 'Voice Studio'; };
let saveSt = 'saved', saveRetry = null;
Studio.save = (st, retry, why, word) => { saveSt = st; saveRetry = retry || null; const e = $d('chip-t'); if (!e) return; const ch = $d('chip'); if (ch) ch.dataset.sv = st === 'error' ? 'error' : st === 'saving' ? 'saving' : 'saved'; if (st === 'saving') e.textContent = 'Saving…'; else if (st === 'error') { e.innerHTML = `<span class="sh-retry" role="button" tabindex="0">${esc(word || 'Not saved')}${why ? `<em class="why">: ${esc(why)}</em>` : ''}<em class="rt"> · Retry</em></span>`; e.firstChild.onclick = () => saveRetry && saveRetry(); e.title = e.textContent; } else { const d = new Date(); e.textContent = `Saved ${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`; } };
Studio.busyLocal = false;
Studio.fail = () => { conn.callFail(); conn.soft(); };            // pages report a failed call: the manager counts it (3 in a row = reconnecting) and asks /healthz at once; no banner of their own
Studio.ok = () => { conn.callOk(); };
// B2 (v3-20): a page remembers the video its last full state showed and sends it (`_vid`) with every call; the server refuses a write for another video ("This tab shows another video. Reload.").
// B9 (v3-20): test hook. Studio.idle() = no page call in flight (through Studio.guard or the shell's act) and no busy/working marker on screen. Suites wait for it instead of sleeping.
// `?test=1` (v3-22): marks the page and exposes the read-only test handles on window.__vsTest, so a Playwright run inside Colab (or anywhere) can wait for Studio.idle() instead of sleeping. Changes no behaviour.
try { if (new URLSearchParams(location.search).get('test') === '1') { document.documentElement.dataset.test = '1'; window.__vsTest = {idle: () => Studio.idle(), view: () => Studio.view(), state: () => Studio.state(), conn: () => conn.state}; } } catch (e) { /* no URL API: not a test run */ }
Studio.inflight = 0; Studio.idle = () => Studio.inflight === 0 && document.readyState === 'complete' && !document.querySelector('[aria-busy="true"], .vs-working:not([hidden])');
const VG = {}; Studio.guard = async (tag, fn, a) => { a = Object.assign({}, a); if (VG[tag]) a._vid = VG[tag]; Studio.inflight++; let r; try { r = await fn(a); } finally { Studio.inflight--; } if (r && typeof r === 'object' && r.vid && (!VG[tag] || ((a.op === 'state' || a.op === 'get_state' || a.op === 'insp_get') && !r.same))) VG[tag] = r.vid; return r; };
setTimeout(() => { const t = $d('chip-t'), c = $d('chip'); if (t && c) { const f = () => c.setAttribute('aria-label', 'Save and connection details: ' + t.textContent.trim()); f(); new MutationObserver(f).observe(t, {childList: true, characterData: true, subtree: true}); } }, 0);
on(window, 'beforeunload', e => { if (Studio.prefs.leave_warn !== false && (Studio.busyLocal || (P && P.busy) || (Studio.unsaved && Studio.unsaved()) || (Studio.storage && Studio.storage.unsafeToLeave && Studio.storage.unsafeToLeave()) || (Studio.unsavedHooks || []).some(f => { try { return f(); } catch (e) { return false; } }))) { e.preventDefault(); e.returnValue = ''; } });
// ================================================================ the frame: state, navigation, rows, footer
let P = null, Q = null, view = {page: 'home', step: null}, blankStart = false, switching = false, pendingShort = false, lastSig = '', lastVid = '__none__';
const stepOf = k => P && P.steps ? P.steps.steps.find(s => s.key === k) : null;
const unlocked = k => { const s = stepOf(k); return !!(s && s.unlocked); };
const store = {get: k => { try { return localStorage.getItem(k); } catch (e) { return null; } }, set: (k, v) => { try { localStorage.setItem(k, v); } catch (e) { /* private window */ } }};
function moveInd(indId, host, btn, instant) {
  const ind = $d(indId); if (!ind) return; if (!btn || !btn.offsetWidth) { ind.style.opacity = 0; return; }
  ind.style.opacity = 1; if (instant || VS.reduced()) ind.setAttribute('data-instant', ''); else ind.removeAttribute('data-instant');
  ind.style.width = btn.offsetWidth + 'px'; ind.style.transform = `translateX(${btn.offsetLeft}px)`;
}
const gradioTab = n => [...document.querySelectorAll('#main-tabs button[role=tab]')].find(b => b.textContent.trim() === n);
function showTab(name) { const g = gradioTab(name); if (g) { if (g.getAttribute('aria-selected') !== 'true') g.click(); } else setTimeout(() => gradioTab(name) && showTab(name), 300); }
function go(page, step, o) {
  o = o || {}; let preview = false;
  if (page === 'video') {
    step = step || (P && P.steps ? P.steps.current : 'script');
    if (step === 'home' && !(P && P.open)) step = 'script';                                    // Video home needs an open video
    else if (step !== 'home' && P && P.open && !o.force && !unlocked(step)) preview = true;               // a locked step opens its read-only Preview (session 3), never an edit page
    if (P && !P.open && step !== 'script' && !o.force) step = 'script';
  }
  const was = view; view = {page, step: page === 'video' ? step : null}; if (preview) view.preview = true;
  if (page !== 'video' && page !== 'home') { if (was.page === 'video' && was.step && !was.preview) view.from = {step: was.step}; else if (was.page !== 'video' && was.page !== 'home' && was.from) view.from = was.from; }          // V10: a global page opened from a step keeps a way back to that step
  if (o.sub && page === 'video' && step === 'scenes' && !preview) view.sub = o.sub;           // v3-09: Scenes sub page (Prompt builder)
  if (firstDone) { try { sessionStorage.setItem('vs-route', JSON.stringify({page, step: view.step, sub: view.sub || null, vid: (P && P.current) || null})); } catch (e) { /* private window */ } }          // F5 returns to this page
  document.body.dataset.page = page; document.body.dataset.step = view.step || ''; document.body.dataset.spMode = step === 'voice' ? 'voice' : 'script';
  document.body.classList.toggle('studio-home', page === 'home');
  const layer = layerFor();
  if (layer) { $d('vs-layer').innerHTML = layer; $d('vs-layer').hidden = false; document.body.classList.add('vs-layer-on'); wireLayer(); }
  else { $d('vs-layer').hidden = true; $d('vs-layer').innerHTML = ''; document.body.classList.remove('vs-layer-on'); if (page === 'video' && TAB_OF[step]) showTab(TAB_OF[step]); }
  draw();
  { const t = layer ? $d('vs-layer') : document.querySelector('.gradio-container'); if (t && !VS.reduced()) { t.classList.remove('vs-enter'); void t.offsetWidth; t.classList.add('vs-enter'); } }
  document.dispatchEvent(new CustomEvent('studio:view', {detail: view}));
  if (!o.noFocus && was.page !== page) { const m = document.querySelector('.gradio-container'); if (m) m.scrollTop = 0; }
  return true;
}
const goVideo = step => go('video', step);
function layerFor() {
  if (view.page === 'video' && (view.step === 'home' || view.preview) && Studio.pageHtml) return Studio.pageHtml(view, P);
  if (view.page === 'video' && ((view.step === 'render' && (view.preview || !Studio.renderStep)) || (view.step === 'look' && (view.preview || !Studio.lookStep)))) {
    const k = view.step, n = STEPKEYS.indexOf(k) + 1, sk = stepOf(k), nb = s => (stepOf(s) || {}).state === 'notbuilt', nx = STEPKEYS.slice(n).find(s => !nb(s)) || STEPKEYS[n];          // Next skips not-built steps
    return `<div class="ph"><div class="vs-cap">Step ${n} of 8</div><h1>${LAB[k]}</h1><p>${k === 'render' && sk && sk.footer ? esc(sk.footer.text) : Studio.T.later + '. It never blocks the next step.'}</p><button class="vs-btn vs-btn--secondary" type="button" data-vs-offline-ok data-go-step="${nx}" ${unlocked(nx) ? '' : 'disabled aria-describedby="ph-why"'}>Continue to ${LAB[nx]}</button>${unlocked(nx) ? '' : `<p id="ph-why" class="sh-info__n">${esc((stepOf(nx) || {}).reason || '')}</p>`}</div>`;
  }
  if (view.page === 'video' && view.step === 'script' && Studio.scriptStep) return Studio.scriptStep.html();                     // session 4: the Script step is its own page file (script_step.js)
  if (view.sub === 'prompts' && Studio.promptsPage) return Studio.promptsPage.html();                                                              // session 9: Scenes - Prompt builder (prompts_page.js)
  if (view.page === 'video' && view.step === 'scenes' && !view.preview && Studio.scenesStep) return Studio.scenesStep.html();                       // session 8.1: the Scenes step is its own page file (scenes_page.js)
  if (view.page === 'video' && view.step === 'render' && !view.preview && Studio.renderStep) return Studio.renderStep.html();                           // v3-16: the Render step is its own page file (render_page.js)
  if (view.page === 'video' && view.step === 'package' && !view.preview && Studio.packageStep) return Studio.packageStep.html();                           // v3-17: the Package step is its own page file (package_page.js)
  if (view.page === 'video' && view.step === 'review' && !view.preview && Studio.reviewStep) return Studio.reviewStep.html();                           // v3-15: the Review step is its own page file (review_page.js)
  if (view.page === 'video' && view.step === 'subtitles' && !view.preview && Studio.subtitlesStep) return Studio.subtitlesStep.html();                   // v3-13: the Subtitles step is its own page file (subtitle_page.js)
  if (view.page === 'video' && view.step === 'look' && !view.preview && Studio.lookStep) return Studio.lookStep.html();                              // session 7: the Look step is its own page file (look_page.js)
  if (view.page === 'video' && view.step === 'voice' && !view.preview && Studio.voiceStep) return Studio.voiceStep.html();                       // session 5: the Voice step is its own page file (voice_page.js)
  if (Studio.pages && Studio.pages[view.page]) return Studio.pages[view.page].html();
  if (PAGE_NOTE[view.page]) return `<div class="ph"><div class="vs-cap">Coming later</div><h1>${LAB_PAGE(view.page)}</h1><p>${PAGE_NOTE[view.page]}</p></div>`;
  if (view.page === 'home' && showFirstRun()) return firstRunHtml();
  if (view.page === 'home' && Studio.pageHtml) return Studio.pageHtml(view, P);
  return '';
}
const LAB_PAGE = k => (PAGES.find(p => p[0] === k) || [0, k])[1];
function wireLayer() { if (view.page === 'video' && view.step === 'package' && !view.preview && Studio.packageStep) { Studio.packageStep.wire($d('vs-layer')); return; } if (view.page === 'video' && view.step === 'render' && !view.preview && Studio.renderStep) { Studio.renderStep.wire($d('vs-layer')); return; } if (view.page === 'video' && view.step === 'review' && !view.preview && Studio.reviewStep) { Studio.reviewStep.wire($d('vs-layer')); return; } if (view.page === 'video' && view.step === 'subtitles' && !view.preview && Studio.subtitlesStep) { Studio.subtitlesStep.wire($d('vs-layer')); return; } if (view.sub === 'prompts' && Studio.promptsPage) { Studio.promptsPage.wire($d('vs-layer')); return; } if (view.page === 'video' && view.step === 'scenes' && !view.preview && Studio.scenesStep) { Studio.scenesStep.wire($d('vs-layer')); return; } if (view.page === 'video' && view.step === 'look' && !view.preview && Studio.lookStep) { Studio.lookStep.wire($d('vs-layer')); return; } if (view.page === 'video' && view.step === 'voice' && !view.preview && Studio.voiceStep) { Studio.voiceStep.wire($d('vs-layer')); return; } if (view.page === 'video' && view.step === 'script' && Studio.scriptStep) { Studio.scriptStep.wire($d('vs-layer')); return; } if (Studio.pages && Studio.pages[view.page]) { Studio.pages[view.page].wire($d('vs-layer')); return; } if (Studio.pageWire && $d('vs-layer').querySelector('#hp-root')) Studio.pageWire($d('vs-layer'), view); $d('vs-layer').querySelectorAll('[data-go-step]').forEach(b => b.onclick = () => goVideo(b.dataset.goStep)); const l = $d('vs-layer'); const nv = l.querySelector('#fr-new'); if (nv) nv.onclick = () => newVideo(); const dmo = l.querySelector('#fr-demo'); if (dmo) dmo.onclick = () => { if (Studio.createDemo) Studio.createDemo(dmo); }; const dm = l.querySelector('#fr-x'); if (dm) dm.onclick = () => { store.set('vs-firstrun-off', '1'); go('home'); }; }
// ---- first run (spec palette_firstrun): shown on Home while there are no videos
const showFirstRun = () => Q !== null && Q.length === 0 && store.get('vs-firstrun-off') !== '1';
let ready = {voices: null};
document.addEventListener('studio:voicecount', e => { ready.voices = e.detail.n; });
function firstRunHtml() {
  const rows = [['Script', 'Paste the text; each paragraph gets a voice clip'], ['Voice', 'Make and hear the clips'], ['Look', 'Pick the picture style'], ['Scenes', 'Add a picture, clip or card to every beat'], ['Subtitles', 'Choose a style and check the words'], ['Review', 'AI checks, then you check'], ['Render', 'Draft, then final'], ['Package', 'Title, description, credits']];
  const v = ready.voices;
  const items = [['ok', 'Server connected', conn.state === 'connected' ? 'The studio server is answering' : 'Not reachable right now'], [v === null ? 'off' : v > 0 ? 'ok' : 'warn', v > 0 ? `${v} voice${v === 1 ? '' : 's'} saved` : 'No voice yet', v > 0 ? 'Ready for the Voice step' : 'Add one in Voices (a clean clip of 10 to 30 s)'], ['off', 'Picture search', 'On hold: your own pictures, clips and cards come first']];
  const gl = {ok: xi('done', 16), warn: xi('warn', 16), off: xi('dot', 16)};
  return `<div class="pg fr"><div class="main1"><div class="vs-cap">Welcome</div><h1>Make your first video</h1><p class="lead">Eight steps, one after another. The app tells you what is next at every step, and you can go back any time.</p>
    <ol>${rows.map((r, i) => `<li><span class="n">${i + 1}</span><span><b>${r[0]}</b><small>${r[1]}</small></span></li>`).join('')}</ol>
    <div class="go"><button class="vs-btn vs-btn--primary" id="fr-new" type="button">${xi('plus', 14)}<span>New video</span></button>
      <button class="vs-btn vs-btn--secondary" id="fr-demo" type="button">Try the demo script</button>
      <button class="vs-btn vs-btn--ghost" id="fr-x" type="button" data-vs-offline-ok style="margin-left:auto">Dismiss this guide</button></div>
    <p class="fnote">The demo is a short public-domain text (Vitruvius, 1914 translation). It creates a normal video you can delete.</p></div>
    <aside class="frs"><div class="vs-cap">Before you start</div><div class="rd">${items.map(([t, a, b]) => `<div class="${t}">${gl[t]}<span><b>${a}</b><small>${b}</small></span></div>`).join('')}</div></aside></div>`;
}
// ---- row 1
function drawRow1() {
  const pg = view.page === 'video' ? null : view.page, btns = [...root.querySelectorAll('#gt [role=tab]')];
  btns.forEach(b => { const on = b.dataset.page === pg; b.setAttribute('aria-selected', on); b.tabIndex = on || (!pg && b.dataset.page === 'home') ? 0 : -1; });
  const sel = btns.find(b => b.getAttribute('aria-selected') === 'true'); moveInd('gt-ind', 'gt', sel);
  const t = P && P.open ? P.title : 'No video'; $d('sw-t').textContent = t; $d('sw-btn').toggleAttribute('data-cur', !!(P && P.open));
  $d('mi-import').disabled = !(P && P.open); $d('mi-import').setAttribute('aria-describedby', 'mi-import-s'); $d('mi-import-s').textContent = P && P.open ? 'Applies to the open video' : 'Open or create a video first: pasted JSON is applied to the open video';
  $d('btn-paste').disabled = !(P && P.open) || conn.state !== 'connected'; $d('btn-paste').setAttribute('data-vs-tip', P && P.open ? 'Paste JSON' : 'Open or create a video first');
  const chip = $d('chip'), st = conn.state; chip.dataset.s = st;
  if (st === 'connected') { if (saveSt === 'saved' || saveSt === 'ok') { const dp = Studio.storage && Studio.storage.pending ? Studio.storage.pending() : 0; $d('chip-t').textContent = (P && P.saved ? P.saved : 'Connected'); let pd = $d('chip-pd'); if (!pd) { pd = document.createElement('b'); pd.id = 'chip-pd'; pd.className = 'pd'; pd.hidden = true; $d('chip-t').after(pd); } pd.hidden = !dp; if (dp) { pd.textContent = dp; pd.setAttribute('aria-label', `${dp} file${dp === 1 ? '' : 's'} not on Drive yet`); pd.setAttribute('data-vs-tip', `${dp} file${dp === 1 ? ' is' : 's are'} not on Drive yet. They copy in the background.`); $d('chip').setAttribute('aria-label', `Save and connection details. ${dp} files not on Drive yet`); } else $d('chip').setAttribute('aria-label', 'Save and connection details'); } } else if (saveSt !== 'error') $d('chip-t').textContent = {reconnecting: 'Reconnecting', stopped: 'Server stopped', offline: 'No internet'}[st];
}
function drawCp() {
  const d = P || {}, fmt = t => t ? new Date(t).toTimeString().slice(0, 8) : '-', rows = [['Connection', {connected: 'Connected', reconnecting: 'Reconnecting', stopped: 'Stopped', offline: 'No internet'}[conn.state]], ['Last save', (d.saved || '-').replace('Saved ', '')], ['Last contact', fmt(conn.lastOk)], ['Drive copy', (() => { const sd = d.storage && d.storage.drive; if (sd) return sd.pending ? `${sd.pending} file${sd.pending === 1 ? '' : 's'} not on Drive yet` + (sd.error ? ' (' + sd.error + ')' : '') : 'All files copied'; return d.drive ? d.drive : 'No Drive on this run'; })()], ['GPU', 'not reported by this build']];
  $d('cp-rows').innerHTML = rows.map(([k, v]) => `<div><dt>${k}</dt><dd class="vs-num">${esc(v)}</dd></div>`).join('');
}
$d('cp-retry').onclick = () => { conn.now(); };
$d('chip').addEventListener('click', drawCp);
// ---- reconnect banner, stopped dialog, offline
const NB_STEPS = '1. Open your Colab notebook.\n2. Run the notebook (Runtime > Run all); the 3rd cell prints the new link and password.\n3. Open the new link in a new tab. A restarted notebook always has a new link, so this page cannot reconnect by itself.';
Studio.NB_STEPS = NB_STEPS;
// "Open Colab" goes to the notebook link the person pasted in Settings > Connection (kept on Drive; cached in this browser so the dialog works while the server is down). No official way to learn the
// notebook link from inside Colab exists, so without a saved link it opens Colab's home page and the dialog says why.
const NB_KEY = 'vs-notebook-link', COLAB_HOME = 'https://colab.research.google.com/';
function nbApply(url) {
  url = typeof url === 'string' ? url : ''; Studio.notebook = url;
  try { if (url) localStorage.setItem(NB_KEY, url); else localStorage.removeItem(NB_KEY); } catch (e) { /* private window: the dialog falls back to Colab's home page */ }
  const a = $d('st-colab'), n = $d('st-nbnote'); if (a) a.href = url || COLAB_HOME;
  if (n) n.textContent = url ? 'Open Colab opens your saved notebook.' : 'Open Colab opens Colab\'s home page: this app cannot know which notebook you use. Paste its link in Settings > Connection once and the button opens it.';
}
Studio.nbApply = nbApply;
Studio.notebookSync = async () => { try { const r = await act({op: 'set_connection'}); if (r && r.ok) nbApply(r.notebook || ''); } catch (e) { /* offline: the cached link stays */ } };
{ let c = ''; try { c = localStorage.getItem(NB_KEY) || ''; } catch (e) { /* none */ } nbApply(c); }
conn.on(ev => { if (ev === 'online') Studio.notebookSync(); }); setTimeout(() => { if (__alive) Studio.notebookSync(); }, 1500);
function drawRecon() {
  const st = conn.state, b = $d('recon'); const on = st === 'reconnecting' || st === 'offline'; b.hidden = !on;
  if (on) {
    $d('recon-i').innerHTML = st === 'offline' ? xi('wifi', 16) : '<span class="vs-working__eq" aria-hidden="true"><i></i><i></i><i></i></span>';
    $d('recon-t').innerHTML = st === 'offline' ? '<b>No internet.</b> This browser is offline; the server may be fine. It reconnects when the network returns.' : `<b>Reconnecting…</b> The server did not answer ${conn.fails} times. Trying again in ${Math.round((conn.nextIn || 2000) / 1000)} s. Your text is safe in this window.`;
    $d('recon-now').hidden = st === 'offline';
  }
  const m = $d('stopped'); if (st === 'stopped' && m.hidden) { $d('st-m1').textContent = 'last contact ' + new Date(conn.lastOk).toTimeString().slice(0, 5); $d('st-m2').textContent = `checked ${conn.checks} times`; VS.open('stopped', document.activeElement); } else if (st !== 'stopped' && !m.hidden) VS.close(m);
  applyOffline(st !== 'connected');
}
$d('recon-now').onclick = () => conn.now();
$d('st-again').onclick = () => { const b = $d('st-again'); VS.busy(b, true); conn.now(); setTimeout(() => VS.busy(b, false), 1500); };
$d('st-copy').onclick = async () => { await copyText(NB_STEPS, 'the steps'); $d('st-copy-l').textContent = 'Steps copied'; setTimeout(() => { $d('st-copy-l').textContent = 'Copy steps'; }, 2500); };
// R11: when the server is not reachable, server-bound controls are really disabled (not just styled); text boxes stay editable (drafts are kept)
let offObs = null;
const OFFSEL = 'button:not([data-vs-offline-ok]), [role=slider]:not([data-vs-offline-ok]), input[type=checkbox]:not([data-vs-offline-ok]), input[type=radio], input[type=range], input[type=file]';
function offlineApply(scope) {
  scope.querySelectorAll(OFFSEL).forEach(el => { if (el.closest('#stopped,.vs-layer,.vs-toasts') || (el.closest('#vs-shell') && !el.closest('#vs-layer'))) return; /* the frame stays usable; page layers (Library, Settings, placeholders) live INSIDE #vs-shell and must be disabled too */ if (!el.disabled) { el.disabled = true; el.dataset.vsOff = '1'; if (!el.getAttribute('data-vs-tip')) { el.dataset.vsOffTip = '1'; el.setAttribute('data-vs-tip', 'The server is not reachable'); } } });
}
function applyOffline(off) {
  document.body.classList.toggle('vs-offline', off);
  ['ft-next', 'ft-back'].forEach(i => { const b = $d(i); if (b && i === 'ft-next') b.dataset.off = off ? '1' : ''; });
  const scopes = [document.querySelector('.gradio-container'), $d('vs-layer'), foot].filter(Boolean);
  if (off) { scopes.forEach(offlineApply); if (!offObs) { offObs = new MutationObserver(() => { if (document.body.classList.contains('vs-offline')) scopes.forEach(offlineApply); }); scopes.forEach(s => offObs.observe(s, {childList: true, subtree: true})); } }
  else { if (offObs) { offObs.disconnect(); offObs = null; } document.querySelectorAll('[data-vs-off]').forEach(el => { el.disabled = false; delete el.dataset.vsOff; if (el.dataset.vsOffTip) { el.removeAttribute('data-vs-tip'); delete el.dataset.vsOffTip; } }); }
  drawRow1(); drawFoot();
}
conn.on(ev => { if (ev === 'online') { refresh(true); } drawRecon(); drawRow1(); drawHint(); if (ev === 'state') { document.dispatchEvent(new CustomEvent('studio:conn', {detail: conn.state})); } });
// ---- row 2
const STEP_INFO = {script: 'Paste the text. A blank line starts a new paragraph; each paragraph gets one voice clip. Press Start process to create the video.', voice: 'Make a voice clip for every paragraph, then listen to them. Hearing every clip is optional; the next step opens when none is missing.', look: 'Choose the picture style of the video once: it goes into every picture prompt. Scenes opens when a look is chosen and saved.', scenes: 'Give every beat a picture, clip or card. Your own media comes first; archive search is on hold.', subtitles: 'Choose the caption style and check the words. Opens when every beat has a visual.', review: 'The checks that need no AI run first. Then you approve every beat, close the flags and watch the whole video once. Next opens when that is done.', render: 'Render a draft to check the video, then a final. Package opens when a rendered video exists.', package: 'Title, description, chapters and credits for YouTube. Tick the five reminders, download the zip, then press Mark done.'};
const prevStates = {};
function drawRow2() {
  const on = view.page === 'video'; $d('row2').hidden = !on; if (!on || !P) return;
  const d = P.steps, open = P.open; $d('step-i').setAttribute('data-vs-info', view.step === 'home' ? 'The overview of this video: the next best action, the 8 steps and what needs attention.' : STEP_INFO[view.step] || ''); $d('step-i').setAttribute('data-doc', view.step === 'home' ? 'video-home' : 'step-' + view.step); $d('vt-t').textContent = open ? P.title : 'New video'; $d('vt-draft').hidden = open;
  d.steps.forEach(s => {
    const b = $d('s-' + s.key), sel = view.step === s.key, lock = !s.unlocked;
    const label = `${LAB[s.key]}${s.count ? ', ' + s.count : ''}, ${GW[s.state]}${lock ? ', opens a preview' : ''}`;
    const html = `${sg(s.state)}<span>${LAB[s.key]}</span>${s.count ? `<em class="mono">${esc(s.count)}</em>` : ''}`;
    if (b.dataset.k !== html) { b.innerHTML = html; b.dataset.k = html; if (s.state === 'done' && prevStates[s.key] && prevStates[s.key] !== 'done') { const g = b.querySelector('svg.g'); g && g.classList.add('is-new'); } }
    prevStates[s.key] = s.state;
    b.dataset.state = s.state; b.setAttribute('aria-selected', sel); b.setAttribute('aria-label', label); b.tabIndex = sel ? 0 : -1;
    b.removeAttribute('aria-disabled');          // a locked tab is not disabled: it opens the read-only Preview (its label says so)
    if (lock) { b.setAttribute('data-vs-tip', (s.reason || 'Locked') + '. Opens a preview.'); } else { if (s.state === 'notbuilt') b.setAttribute('data-vs-tip', s.key === 'render' ? s.footer.text : Studio.T.later + '. It never blocks you.'); else b.removeAttribute('data-vs-tip'); }
  });
  $d('pl').style.setProperty('--p', d.done_n / d.total); $d('stat').innerHTML = `<b>${d.done_n}</b><span class="lg"> of ${d.total} done</span><span class="sm">/${d.total}</span>`; $d('stat').setAttribute('aria-label', `${d.done_n} of ${d.total} steps done`); if (d.steps.some(x => x.state === 'notbuilt')) $d('stat').setAttribute('data-vs-tip', capTip(d)); else $d('stat').removeAttribute('data-vs-tip');
  moveInd('st-ind', 'steps', $d('s-' + view.step));
}
// ---- hint bar (belongs to the video being shown; absent on offline pages)
const hintKey = () => 'vs-hint-off:' + ((P && P.current) || 'new');
function drawHint() {
  const on = view.page === 'video' && view.step !== 'home' && !view.preview && P && P.steps && conn.state === 'connected' && store.get(hintKey()) !== '1'; $d('hintbar').hidden = !on;
  if (on) $d('hint-t').textContent = P.steps.hints[view.step] || '';
}
$d('hint-x').onclick = () => { store.set(hintKey(), '1'); drawHint(); fitTop(); };
// ---- footer: Done / Missing / Next from the SAME derived state as row 2
// v3-25: the counter note is read from the steps themselves (names + the real maximum), never typed in
function capTip(d) { const nb = d.steps.filter(x => x.state === 'notbuilt').map(x => x.label), mx = d.steps.filter(x => x.state !== 'notbuilt').length; return `${nb.join(' and ')} ${nb.length > 1 ? 'are' : 'is'} not built yet, so this counter tops out at ${mx} for now.`; }
Studio.capTip = capTip;
function drawFoot() {
  const on = view.page === 'video' && view.step !== 'home' && P && P.steps; foot.hidden = !on; fitTop(); if (!on) return;
  const s = stepOf(view.step); if (!s) return; const f = s.footer; let nx = f.next || s.next;
  const gl = {ok: sg('done'), warn: sg('attn'), info: VS.icon('info', 16)}[f.tone]; $d('ft-g').innerHTML = gl;
  $d('ft-1').innerHTML = `<b class="tone-${f.tone}">${esc(f.lead)}</b> ${esc(f.text)}`;
  const miss = f.missing.map(m => `<button type="button" data-go-step="${m.step}">${esc(m.text)}</button>`).join('; ');
  const opt = (f.optional || []).map(o => esc(o.text)).join('; ');                           // optional notes (v3-05: 'n not heard yet'): never in Missing, never blocking
  const nx2 = s.next.enabled ? `Continue to ${esc(s.next.label)}${s.next.skips && s.next.skips.length ? '. ' + esc(s.next.skips.join(' and ')) + (s.next.skips.length > 1 ? ' are' : ' is') + ' not available yet' : ''}` : esc(s.next.reason || '');
  // clean sentences per state: "Missing a; b." / "Note ..." , then "Optional ... ." , then "Next ... ." (no stray punctuation, nothing doubled)
  $d('ft-2').innerHTML = [miss ? `<b>Missing</b> ${miss}.` : f.note ? `<b>Note</b> ${esc(f.note)}` : '', opt ? `<b>Optional</b> ${opt}.` : '', !miss && !f.note && nx2 ? `<b>Next</b> ${nx2}${/[.!?]$/.test(nx2) ? '' : '.'}` : ''].filter(Boolean).join(' ');
  if (view.step === 'look' && !s.next.enabled && !view.sub) $d('ft-2').innerHTML = '';          // v3-24 L4: on Look ONE reason line (the one beside Next); the Missing line said the same thing again
  $d('ft-2').querySelectorAll('[data-go-step]').forEach(b => b.onclick = () => go('video', b.dataset.goStep));
  const sf = view.sub && Studio.subFoot ? Studio.subFoot(view) : null;           // v3-09: a sub page (Prompt builder) writes its own footer lines and a Back button
  if (sf) { $d('ft-g').innerHTML = {ok: sg('done'), warn: sg('attn'), info: VS.icon('info', 16)}[sf.tone] || sg('done'); $d('ft-1').innerHTML = `<b class="tone-${sf.tone || 'ok'}">${esc(sf.lead)}</b> ${esc(sf.text)}`; $d('ft-2').innerHTML = sf.line2 || ''; nx = {key: sf.target, label: sf.label, enabled: true}; }
  const blank = !P.open && view.step === 'script', next = $d('ft-next'), back = $d('ft-back'), off = conn.state !== 'connected';
  let label = sf ? sf.label : nx.key ? `Next: ${nx.label}` : 'Last step', en = nx.enabled, why = nx.enabled ? '' : (nx.reason || '');
  if (blank) { label = 'Start process'; en = !off; why = off ? 'The server is not reachable' : ''; }
  else if (en && off && view.step === 'script') { /* navigation is local: still allowed */ }
  next.removeAttribute('aria-busy');                                           // v3-21 ownership rule: the shared footer button is never left busy by a page; a page that needs a busy label re-sets it in its own pageDraw hook
  $d('ft-next-l').textContent = label; next.disabled = !en; next.dataset.target = blank ? '__create' : (nx.key || '');
  if (!en) { next.setAttribute('data-vs-tip', why); next.setAttribute('aria-describedby', 'ft-why-t'); } else { next.removeAttribute('data-vs-tip'); next.removeAttribute('aria-describedby'); }
  const i = STEPKEYS.indexOf(view.step), prev = i > 0 ? STEPKEYS[i - 1] : null, bk = prev && unlocked(prev);
  back.hidden = !!sf; back.disabled = !bk; back.dataset.target = bk ? prev : ''; back.setAttribute('data-vs-tip', bk ? `Back to ${LAB[prev]}` : 'This is the first step'); if (!bk) back.setAttribute('aria-describedby', 'ft-why-t'); else back.removeAttribute('aria-describedby');
  $d('ft-why').hidden = en && bk; $d('ft-why-t').textContent = !en ? why : !bk ? 'This is the first step' : '';
  next.querySelector('kbd').hidden = !en;
}
$d('ft-next').onclick = () => { const t = $d('ft-next').dataset.target; if (t === '__create') { if (Studio.startProcess) Studio.startProcess(); else toast('info', 'Paste the script on this page first.'); } else if (t) go('video', t); };
$d('ft-back').onclick = () => { const t = $d('ft-back').dataset.target; if (t) go('video', t); };
// ---- layout: the Gradio content region sits between the rows and the footer
function fitTop() { const h = shell.getBoundingClientRect().height; document.documentElement.style.setProperty('--vs-top', Math.round(h) + 'px'); document.documentElement.style.setProperty('--vs-bot', (!foot.hidden ? foot.getBoundingClientRect().height : 0) + 'px'); }
new ResizeObserver(fitTop).observe(shell); __mine.push(() => { });
function drawBack() { const r = $d('backrow'); if (!r) return; const f = view.from, on = !!(f && view.page !== 'video' && view.page !== 'home' && P && P.open); r.hidden = !on; if (!on) return; const lab = f.step === 'home' ? 'Video overview' : (LAB[f.step] || 'the video'); const html = `${xi('back', 14)}<span>Back to ${esc(lab)} · ${esc(P.title || '')}</span>`; const b = $d('back-from'); if (b.dataset.k !== html) { b.dataset.k = html; b.innerHTML = html; } }
function draw() { drawRow1(); drawRow2(); drawBack(); drawHint(); drawFoot(); drawRecon(); fitTop(); Studio.updateAdv && Studio.updateAdv(); Studio.pageDraw && Studio.pageDraw(); (Studio.drawHooks || []).forEach(f => { try { f(); } catch (e) { /* a page that is gone */ } }); requestAnimationFrame(() => { drawRow1(); drawRow2(); }); }
on(window, 'resize', () => { moveInd('gt-ind', 'gt', root.querySelector('#gt [aria-selected=true]'), true); moveInd('st-ind', 'steps', $d('s-' + view.step), true); fitTop(); });
// ---- global tabs and step tabs (roving focus; locked tabs stay readable by keyboard)
$d('brand').onclick = () => go('home');
$d('back-from').onclick = () => { const f = view.from; if (f) go('video', f.step); };
root.querySelector('#gt').addEventListener('click', e => { const b = e.target.closest('[role=tab]'); if (b) go(b.dataset.page); });
function rove(list, e, activate) { const bs = [...list.querySelectorAll('[role=tab]')], i = bs.indexOf(document.activeElement); if (i < 0) return; const k = {ArrowRight: i + 1, ArrowLeft: i - 1, Home: 0, End: bs.length - 1}[e.key]; if (k == null) return; e.preventDefault(); const n = bs[(k + bs.length) % bs.length]; n.focus(); if (activate) activate(n); }
root.querySelector('#gt').addEventListener('keydown', e => rove(root.querySelector('#gt'), e, b => go(b.dataset.page)));
$d('steps').addEventListener('click', e => { const b = e.target.closest('[role=tab]'); if (!b) return; go('video', b.dataset.step); });
$d('steps').addEventListener('keydown', e => { rove($d('steps'), e, null); if ((e.key === 'Enter' || e.key === ' ') && document.activeElement.matches && document.activeElement.matches('#steps [role=tab]')) { e.preventDefault(); const b = document.activeElement; go('video', b.dataset.step); } });
$d('back-home').onclick = () => go('home');
const titleGo = () => { if (P && P.open) go('video', 'home'); };
$d('vt-t').onclick = titleGo; $d('vt-t').onkeydown = e => { if (e.key === 'Enter') titleGo(); };
// ---- switcher + new menu
async function loadProjects() { try { const r = await act({op: 'projects'}); if (r.ok) { Q = r.projects; drawSw(); if (view.page === 'home') { const want = showFirstRun(); const has = !!$d('vs-layer').querySelector('.pg.fr'); if (want !== has) go('home', null, {noFocus: true}); } } } catch (e) { /* the banner says it */ } }
let swSel = 0, swItems = [];
function drawSw() {
  const list = $d('sw-list'); if (!list) return;
  if (Q === null) { list.innerHTML = '<li aria-hidden="true" style="display:block"><div class="skel-rows"><div class="vs-skel" style="height:34px"></div><div class="vs-skel" style="height:34px;width:85%"></div><div class="vs-skel" style="height:34px;width:92%"></div></div></li>'; return; }
  const q = ($d('sw-q').value || '').toLowerCase().trim();
  swItems = Q.filter(p => !q || (p.title + ' ' + p.channel).toLowerCase().includes(q));
  swSel = Math.min(swSel, Math.max(0, swItems.length - 1));
  if (!swItems.length) { list.innerHTML = `<li class="swn" style="display:block;cursor:default">${Q.length ? 'Nothing found. Try a title.' : 'No videos yet. Use the + button to start one.'}</li>`; return; }
  list.innerHTML = swItems.map((p, i) => `<li role="option" id="swo${i}" data-i="${i}" aria-selected="${i === swSel}"${p.current ? ' data-cur' : ''}><span class="gl">${sg(p.issues ? 'attn' : p.state)}</span><span class="tx"><b>${esc(p.title)}</b><small>${p.current ? 'Current · ' : ''}${esc(p.label)}${p.issues ? ` · ${p.issues} need attention` : ''}${p.approx ? '' : ''}</small></span>${p.running ? '<span class="eq vs-working__eq" aria-label="A job is running"><i></i><i></i><i></i></span>' : ''}<span class="sub"><button type="button" data-step-go="home">Video overview</button><button type="button" data-step-go="${p.step}">${LAB[p.step]}</button></span></li>`).join('');
}
$d('sw-btn').addEventListener('click', () => { swSel = 0; $d('sw-q').value = ''; drawSw(); loadProjects(); setTimeout(() => $d('sw-q').focus(), 0); });
$d('sw-q').addEventListener('input', () => { swSel = 0; drawSw(); });
$d('sw-q').addEventListener('keydown', e => { if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { e.preventDefault(); swSel = (swSel + (e.key === 'ArrowDown' ? 1 : -1) + swItems.length) % Math.max(1, swItems.length); drawSw(); const o = $d('swo' + swSel); o && o.scrollIntoView({block: 'nearest'}); $d('sw-q').setAttribute('aria-activedescendant', 'swo' + swSel); } else if (e.key === 'Enter' && swItems[swSel]) { e.preventDefault(); switchTo(swItems[swSel].id); } });
$d('sw-list').addEventListener('click', e => { const li = e.target.closest('li[data-i]'); if (!li) return; const sub = e.target.closest('[data-step-go]'); switchTo(swItems[+li.dataset.i].id, sub ? sub.dataset.stepGo : null); });
function closePops() { const o = document.querySelector('.vs-pop[data-open]'); if (o) { const t = document.querySelector(`[data-vs-popover="${o.id}"]`); t && t.click(); } }
async function switchTo(id, want) {
  closePops();
  if (P && P.current === id) { go('video', want && (want === 'home' || unlocked(want)) ? want : (view.page === 'video' && unlocked(view.step) ? view.step : 'home')); return; }
  switching = true;
  try {
    const keep = view.page === 'video' ? view.step : null; let r = await act({op: 'open', id});
    if (r.ok === false && r.loading) { if (!(await Studio.waitModel(r.loading))) return; r = await act({op: 'open', id}); }          // the voice model was unloaded: it loads in the background (never inside a lock), then the open is instant
    if (r.ok === false && r.restore && Studio.storage) { switching = false; Studio.storage.restore(id, () => switchTo(id, want)); return; }          // archived: copy it back first (progress dialog), then open
    if (r.ok === false) { toast('bad', r.error || 'Could not open the video.'); return; }
    applyState(r.state); reloadPages();
    const target = want && (want === 'home' || unlocked(want)) ? want : (keep && unlocked(keep) ? keep : 'home');           // same step type if unlocked, else Video home (spec switcher_plus)
    go('video', target); document.dispatchEvent(new CustomEvent('studio:opened')); toast('ok', `Opened ${P.title}.`);
  } catch (e) { toast('bad', 'The server did not answer. The video was not opened.'); } finally { switching = false; }
}
Studio.openVideo = (id, step) => switchTo(id, step);
// A call that needs the voice model answers {ok:false, loading:{text,last_s,...}} at once while the server loads it. This shows ONE persistent notice with the real seconds, polls model_status
// (a cheap read; the page stays connected) and resolves true when the model is ready, false (with the reason shown) when the load failed.
Studio.waitModel = async function (ld) {
  const t0 = Date.now(), label = l => (l && l.text) || 'Loading the voice model', n = Studio.toast({kind: 'info', title: label(ld), text: 'You can keep reading; it opens when the model is ready.', timeout: 0, key: 'model-load'});
  const tt = n && n.querySelector('.vs-toast__t'); let cur = ld;
  try {
    for (;;) {
      await new Promise(r => setTimeout(r, 1000)); if (!__alive) return false;
      const r = await act({op: 'model_status'}); cur = r.load || cur;
      if (tt) tt.textContent = `${label(cur)} (${Math.round((Date.now() - t0) / 1000)} s so far)`;
      if (cur && cur.state === 'done') return true;
      if (!cur || cur.state === 'error') { toast('bad', 'The voice model did not load', (cur && cur.error) || 'Try again.'); return false; }
    }
  } catch (e) { toast('bad', 'The server did not answer while the voice model loaded.', 'It may still be loading. Try again in a minute.'); return false; }
  finally { if (n && n.dismiss) n.dismiss(); }
};
function reloadPages() { const b = document.querySelector('#btn-reload'); if (b) b.click(); visTick(); }
async function newVideo(kind) {
  closePops();
  try { const r = await act({op: 'new'}); if (r.ok === false) { toast('bad', r.error || 'Could not start a new video.'); return; }
    pendingShort = kind === 'short'; Studio.pendingKind = kind || 'video'; Studio.fresh = true; blankStart = true; applyState(r.state); reloadPages(); go('video', 'script'); document.dispatchEvent(new CustomEvent('studio:opened'));
    if (kind === 'short') toast('info', 'New short: the format is set to 9:16 when the video is created.');
  } catch (e) { toast('bad', 'The server did not answer. Nothing was started.'); }
}
Studio.newVideo = newVideo; Studio.refreshFoot = () => { try { drawFoot(); } catch (e) { /* frame not ready */ } }; Studio.refresh = refresh; Studio.reloadPages = reloadPages; Studio.go = (p, st, o) => go(p, st, o); Studio.view = () => Object.assign({}, view); Studio.state = () => P;
$d('mi-video').onclick = () => newVideo(); $d('mi-short').onclick = () => newVideo('short'); $d('mi-import').onclick = () => { closePops(); window.studioPaste(); };
// ---- poll: ONE cheap answer drives rows, footer, switcher and every job (render, search, voice). No gr.Timer anywhere.
function toast2(title, nx) { Studio.toast({kind: 'ok', title, text: `Next: ${nx.label}`, action: {label: `Continue to ${nx.label}`, fn: () => go('video', nx.key)}}); }
function applyState(st) {
  const prev = P; P = st; S = Object.assign(S || {}, st);
  if (prev && prev.current === P.current && P.open && view.page === 'video') { const a = prev.steps.steps.find(x => x.key === view.step), c = stepOf(view.step); if (a && c && !a.done && c.done && c.next && c.next.enabled) { const nb = $d('ft-next'); if (nb && nb.animate && !matchMedia('(prefers-reduced-motion: reduce)').matches) nb.animate([{transform: 'scale(1)'}, {transform: 'scale(1.06)'}, {transform: 'scale(1)'}], {duration: 360, easing: 'ease-out'}); } }          // UX-12: the footer already says Next; one pulse instead of a toast with a third 'continue' button
  if (prev && !prev.open && P.open && blankStart && !switching && view.page === 'video' && view.step === 'script') { blankStart = false; if (pendingShort) { pendingShort = false; act({op: 'format', aspect: '9:16'}).catch(() => { }); } go('video', 'voice'); }
  if (P.open) { blankStart = false; }
  if (prev && prev.current !== P.current) { if (P.current !== lastVid) { lastVid = P.current; Studio.title(P.title); } visTick(); loadProjects(); }
  const ch = !prev || prev.sig !== P.sig; lastSig = P.sig;
  jobTicks(prev); drawRnp(); if (Studio.storage && Studio.storage.onState) Studio.storage.onState(P);
  if (ch) { draw(); if (swOpen()) loadProjects(); }
}
const swOpen = () => { const p = $d('sw-pop'); return p && !p.hidden; };
let lastRender = '', lastSearch = '';
function clickHidden(id) { const b = document.getElementById(id); if (b) b.click(); }
function visTick() { clickHidden('btn-vis-tick'); }
function jobTicks() {
  const r = P.render, rk = `${r.state}|${r.progress}|${r.out || ''}|${r.error || ''}`; if (rk !== lastRender) { const first = lastRender === ''; lastRender = rk; if (!first || r.state !== 'idle') clickHidden('btn-render-tick'); }
  const s = P.search, sk = `${P.current}|${s.state}|${s.done}`; if (sk !== lastSearch) { lastSearch = sk; visTick(); } else if (s.state === 'running') visTick();
}
// animated render progress panel (R4): the "generating" motion design (equaliser + verb + elapsed time + a fill that is scaleX of the measured fraction with a soft sheen)
let rnStart = 0;
function drawRnp() {
  const box = document.getElementById('rn-prog'); if (!box || !P) return; const r = P.render, run = r.state === 'running';
  if (!run && r.state === 'idle') { box.innerHTML = ''; box.className = ''; return; }
  if (run && !rnStart) rnStart = Date.now(); if (!run) rnStart = 0;
  const verb = run ? `Rendering the ${r.kind || ''} video` : r.state === 'done' ? 'Render finished' : r.state === 'cancelled' ? 'Render cancelled' : 'Render failed';
  box.className = 'rnp'; box.innerHTML = Studio.motion.genHtml({verb, running: run, fraction: r.progress, seconds: run ? Math.floor((Date.now() - rnStart) / 1000) : (r.seconds || 0), state: r.state, error: r.error});
}
Studio.motion = VS.motion;                    // moved to the kit (vs/ui.js, kit 0.4); the shell keeps the old names
async function refresh(full) {
  try { const r = await act({op: full ? 'state' : 'poll'}); if (r && r.state) { if (full) S = Object.assign(S || {}, r.state); applyState(r.state); if (!firstDone) { firstDone = true; start(); } } } catch (e) { /* the manager shows it */ }
}
let firstDone = false;
function start() {
  let r = null; try { r = JSON.parse(sessionStorage.getItem('vs-route') || 'null'); } catch (e) { r = null; }          // F5 / reconnect: back to the page and step you were on (same video only)
  const sameVid = !!r && (r.vid || null) === (P.current || null);
  if (r && r.page !== 'video' && PAGES.some(p => p[0] === r.page)) go(r.page);
  else if (r && r.page === 'video' && sameVid && (r.step === 'home' ? P.open : STEPKEYS.includes(r.step) && (P.open || r.step === 'script'))) go('video', r.step, {noFocus: true, sub: r.sub});
  else if (P.open) go('video', P.steps.current, {force: true}); else go('home');
  act({op: 'voices'}).then(r => { ready.voices = r.n; }).catch(() => { }); loadProjects();
}
// ---- the Gradio status textbox (other tabs still write there): each new message becomes a toast
let lastStatus = '';
every(() => { const i = document.querySelector('#status-strip input, #status-strip textarea'); if (!i) return; const v = (i.value || '').trim(); if (v && v !== lastStatus) { lastStatus = v; toast(/^error/i.test(v) ? 'bad' : 'info', v.replace(/^ERROR:\s*/, '').slice(0, 280)); } if (!v) lastStatus = ''; }, 1000);
conn.every('poll', refresh, 1500, 0);
// Gradio binds its hidden buttons and runs demo.load a moment after the page appears: three early visuals ticks (the old 1 s timer did this) make sure the first state is shown
let warmN = 0; conn.every('vis-warm', () => { visTick(); if (++warmN >= 3) conn.stop('vis-warm'); }, 1500, 1800);
// ---- quick actions (Ctrl K): default list = valid actions only; an unavailable action appears (disabled, with its reason) only when searched by name
const cmdSources = {};
Studio.addCommands = (id, fn) => { cmdSources[id] = fn; };
const cmd = (g, label, run, o) => Object.assign({g, label, run, ok: true}, o || {});
function allCommands() {
  const c = [], open = !!(P && P.open), off = conn.state !== 'connected';
  c.push(cmd('Do', 'New video', () => newVideo(), {hint: 'Blank, 16:9', kbd: 'N'}), cmd('Do', 'New short', () => newVideo('short'), {hint: 'Blank, 9:16', kbd: 'Shift N'}));
  c.push(cmd('Do', 'Paste JSON', () => window.studioPaste(), {hint: 'Dialog', ok: open && !off, why: off ? 'The server is not reachable' : 'Open or create a video first'}));
  c.push(cmd('Do', Studio.prefs.quiet ? 'Turn quiet mode off' : 'Turn quiet mode on', () => Studio.setPref('quiet', !Studio.prefs.quiet), {hint: 'Notifications'}));
  if (P && P.steps) STEPKEYS.forEach(k => { const s = stepOf(k), here = view.page === 'video' && view.step === k; c.push(cmd('Jump to', 'Go to ' + LAB[k], () => go('video', k), {hint: 'Step', ok: !!s && s.unlocked && !here && (open || k === 'script'), why: !s ? '' : here ? 'You are already here' : !s.unlocked ? s.reason : 'Open or create a video first'})); });
  PAGES.forEach(([k, l]) => c.push(cmd('Open', 'Open ' + l, () => go(k), {hint: 'Page', ok: !(view.page === k)})));
  c.push(cmd('Open', 'Session info', () => $d('chip').click(), {hint: 'Popover'}), cmd('Open', 'Notifications', () => $d('st-bell').click(), {hint: 'Popover'}), cmd('Open', 'Quick settings', () => $d('btn-settings').click(), {hint: 'Popover'}), cmd('Open', 'Help and shortcuts', () => VS.open('help-dlg', null), {hint: 'Dialog', kbd: '?'}));
  (Q || []).filter(p => !p.current).forEach(p => c.push(cmd('Switch', 'Switch to ' + p.title, () => switchTo(p.id), {hint: p.label})));
  Object.values(cmdSources).forEach(f => { try { f().forEach(x => c.push(Object.assign({g: 'Do', ok: true}, x))); } catch (e) { /* a page without state yet */ } });
  return c;
}
let palItems = [], palSel = 0;
function drawPal() {
  const q = ($d('st-pal-in').value || '').trim().toLowerCase(), list = $d('st-pal-list'); let items = allCommands();
  if (/^\d+$/.test(q)) items.unshift(cmd('Jump to', 'Go to paragraph ' + q, () => document.dispatchEvent(new CustomEvent('studio:jump', {detail: {para: +q - 1, tab: true}})), {hint: 'Paragraph', ok: !!(P && P.open), why: 'Open or create a video first'}));
  const toks = q.split(/\s+/).filter(Boolean), recent = (store.get('vs-recent') || '').split('|');
  items = items.filter(c => toks.every(t => c.label.toLowerCase().includes(t)) && (toks.length || c.ok));
  if (!toks.length) items.sort((a, b) => (recent.indexOf(b.label) + 1 || 0) - (recent.indexOf(a.label) + 1 || 0));
  palItems = items.slice(0, 16); palSel = Math.min(palSel, Math.max(0, palItems.length - 1));
  let g = '';
  list.innerHTML = palItems.length ? palItems.map((c, i) => { const h = c.g !== g ? `<li class="st-pg vs-cap" role="presentation">${c.g}</li>` : ''; g = c.g; return `${h}<li role="option" id="st-po${i}" class="st-po" aria-selected="${i === palSel}"${c.ok ? '' : ' aria-disabled="true"'}><span>${esc(c.label)}${c.ok ? '' : ` <small>· ${esc(c.why || 'Not available now')}</small>`}</span><small>${esc(c.hint || '')}${c.kbd ? ` <kbd>${esc(c.kbd)}</kbd>` : ''}</small></li>`; }).join('') : '<li class="sh-info__n" style="padding:10px 12px">Nothing found. Try a step name.</li>';
  $d('st-pal-in').setAttribute('aria-activedescendant', palItems.length ? 'st-po' + palSel : '');
}
function runPal(i) { const c = palItems[i]; if (!c) return; if (!c.ok) { toast('info', c.label, c.why || 'Not available now'); return; } store.set('vs-recent', [c.label].concat((store.get('vs-recent') || '').split('|').filter(x => x && x !== c.label)).slice(0, 8).join('|')); VS.close($d('st-pal')); setTimeout(() => c.run(), 60); }
Studio.openPalette = () => { $d('st-pal-in').value = ''; palSel = 0; drawPal(); VS.open('st-pal', document.activeElement); };
$d('kcmd').onclick = () => Studio.openPalette();
$d('st-pal-in').addEventListener('input', () => { palSel = 0; drawPal(); });
$d('st-pal-in').addEventListener('keydown', e => { if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { e.preventDefault(); palSel = (palSel + (e.key === 'ArrowDown' ? 1 : -1) + palItems.length) % Math.max(1, palItems.length); drawPal(); const o = $d('st-po' + palSel); o && o.scrollIntoView({block: 'nearest'}); } else if (e.key === 'Enter') { e.preventDefault(); runPal(palSel); } });
$d('st-pal-list').addEventListener('click', e => { const li = e.target.closest('.st-po'); if (li) runPal(+li.id.replace('st-po', '')); });
// ---- keyboard: Ctrl K, N / Shift N, ?, Alt Right / Alt Left (single keys never fire while typing or while an overlay is open)
const typing = t => t && t.matches && t.matches('input,textarea,select,[contenteditable],[role=combobox]');
on(document, 'keydown', e => {
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') { e.preventDefault(); if ($d('st-pal').hidden) Studio.openPalette(); return; }
  if (anyOverlay()) return;
  if (e.altKey && e.key === 'ArrowLeft' && view.from && view.page !== 'video' && view.page !== 'home' && !typing(e.target)) { e.preventDefault(); go('video', view.from.step); return; }
  if (e.altKey && (e.key === 'ArrowRight' || e.key === 'ArrowLeft') && view.page === 'video' && view.step !== 'home') { const b = $d(e.key === 'ArrowRight' ? 'ft-next' : 'ft-back'); if (b && !b.disabled && b.dataset.target && b.dataset.target !== '__create') { e.preventDefault(); b.click(); } return; }
  if (typing(e.target) || e.ctrlKey || e.metaKey || e.altKey) return;
  if (e.key === '?') { e.preventDefault(); VS.open('help-dlg', null); } else if (e.key.toLowerCase() === 'n' && !(view.page === 'video' && view.step === 'voice') && !e.target.closest('button,a,[role=tab],[role=option]')) {           // on the Voice page N / Shift N belong to the page (next paragraph needing attention); user decision 2026-12-03
    e.preventDefault(); newVideo(e.shiftKey ? 'short' : undefined); }
});
$d('help-fr').onclick = () => { VS.close($d('help-dlg')); store.set('vs-firstrun-off', ''); go('home'); };
// ---- kit extensions (empty state, skeleton, help-select) live in vs/ui.js since kit 0.4
Studio.empty = VS.empty; Studio.skeleton = VS.skeleton; Studio.helpSelect = VS.helpSelect;
document.addEventListener('click', e => { const t = e.target.closest('.ihelp'); if (t) VS.init(document.body); }, true);
// R18: a disabled control says why. Archive search is switched off in this version; Gradio draws those buttons, so the reason is attached here.
const WHY = {'vs-search': 'Archive search is switched off in this version', 'vs-search-cancel': 'Archive search is switched off in this version', 'vs-search-again': 'Archive search is switched off in this version', 'vs-manual-search': 'Archive search is switched off in this version'};
let whyQ = false;
function applyWhy() { whyQ = false; Object.keys(WHY).forEach(id => { const b = document.getElementById(id); if (b && b.disabled && b.getAttribute('data-vs-tip') !== WHY[id]) { b.setAttribute('data-vs-tip', WHY[id]); b.setAttribute('aria-label', (b.textContent || '').trim() + ': ' + WHY[id]); } }); }
const whyObs = new MutationObserver(() => { if (!whyQ) { whyQ = true; requestAnimationFrame(applyWhy); } }); whyObs.observe(document.body, {childList: true, subtree: true}); __mine.push(() => whyObs.disconnect());
// ---- boot
Studio.ui = {xi, sg, ICON, LAB, STEPKEYS, GW, STEP_INFO, esc, store, act};      // for page scripts that are separate files (home.js)
document.body.dataset.page = 'home'; draw(); if (window.__vsSplash) window.__vsSplash.hide();
