// Section Inspector (build session 2): ONE panel for every configurable section. Pages supply only a section id (+ ctx); everything else comes from studio/schemas/<section>.json
// (window.VS_SCHEMAS, embedded at launch so Form, live JSON check and Docs work offline). Appended to shell.js (shares act, esc, $d, toast, conn, Studio, VS, view, store).
// Tabs: Form, JSON, Docs, Ask AI, History. Modes: drawer 480/560, docked 720 (>= 1700 px, pushes the page), full-screen (Form + one more tab). Motion: transform/opacity only.
// icons the inspector needs (24 px grid, stroke); the frame's ICON table is extended, nothing is replaced
Object.assign(ICON, {
  close: '<path d="M6 6l12 12M18 6L6 18"/>', copy: '<rect x="8.5" y="8.5" width="11" height="11" rx="2"/><path d="M15.5 8.5V6.5a2 2 0 0 0-2-2h-7a2 2 0 0 0-2 2v7a2 2 0 0 0 2 2h2"/>', check: '<path d="M5 12.5l4.5 4.5L19 7.5"/>',
  chevron: '<path d="M6 9l6 6 6-6"/>', minus: '<path d="M5 12h14"/>', retry: '<path d="M19 12a7 7 0 1 1-2.1-5"/><path d="M19 4.5v4h-4"/>',
  flagged: '<path d="M12 4.5l8.5 14.5h-17z"/><path d="M12 10v4"/><circle cx="12" cy="16.4" r=".5" fill="currentColor"/>',
  expand: '<path d="M14 4.5h5.5V10M10 19.5H4.5V14M19.5 4.5l-6 6M4.5 19.5l6-6"/>', collapse: '<path d="M19.5 10H14V4.5M4.5 14H10v5.5M14 10l5.5-5.5M10 14l-5.5 5.5"/>',
  book: '<path d="M5 5.5A1.5 1.5 0 0 1 6.5 4H19v13H6.5A1.5 1.5 0 0 0 5 18.5z"/><path d="M5 18.5A1.5 1.5 0 0 0 6.5 20H19v-3"/>',
  spark: '<path d="M12 4l1.8 5.2L19 11l-5.2 1.8L12 18l-1.8-5.2L5 11l5.2-1.8z"/><path d="M18.5 4.5v3M17 6h3"/>', clock: '<circle cx="12" cy="12" r="8"/><path d="M12 8v4.2l2.8 1.6"/>',
  diff: '<path d="M8 4.5v15M8 4.5L5 7.5M8 4.5l3 3M16 19.5v-15M16 19.5l-3-3M16 19.5l3-3"/>', undo: '<path d="M9 7L5 11l4 4"/><path d="M5 11h9a5 5 0 0 1 0 10h-3"/>', redo: '<path d="M15 7l4 4-4 4"/><path d="M19 11h-9a5 5 0 0 0 0 10h3"/>',
  star: '<path d="M12 4.5l2.2 4.6 5 .7-3.6 3.5.9 5-4.5-2.4-4.5 2.4.9-5-3.6-3.5 5-.7z"/>', trash: '<path d="M5 7h14M10 7V5h4v2M7 7l1 12h8l1-12M10 11v5M14 11v5"/>', edit: '<path d="M5 19l1-4L16.5 4.5a2 2 0 0 1 3 3L9 18z"/>'
});
const SCHEMAS = window.VS_SCHEMAS || {}, DOCS = window.VS_DOCS || {};
const NEEDS_VIDEO_WHY = 'Open or create a video first';
// ---------------------------------------------------------------- JSON + schema helpers (same subset as studio/schematools.py)
function jparse(text) {                      // JSON.parse with line numbers: {ok, value, locs: {path: line}} or {ok: false, err: {msg, line, col}}
  let i = 0, line = 1, col = 1; const locs = {};
  const fail = m => { throw {msg: m, line, col}; };
  const adv = () => { if (text[i] === '\n') { line++; col = 1; } else col++; i++; };
  const ws = () => { while (i < text.length && /\s/.test(text[i])) adv(); };
  const lit = (w, v) => { for (const ch of w) { if (text[i] !== ch) fail(`unexpected character${text[i] ? ` "${text[i]}"` : ' (the text ends here)'}`); adv(); } return v; };
  function val(path) {
    ws(); const c = text[i];
    if (c === '{') {
      adv(); const o = {}; ws(); if (text[i] === '}') { adv(); return o; }
      for (;;) {
        ws(); if (text[i] !== '"') fail('expected a field name in "quotes"'); const kl = line, k = str(); ws();
        if (text[i] !== ':') fail('expected ":" after the field name'); adv(); const p = path ? path + '.' + k : k; locs[p] = kl; o[k] = val(p); ws();
        if (text[i] === ',') { adv(); continue; } if (text[i] === '}') { adv(); return o; } fail('expected "," or "}"');
      }
    }
    if (c === '[') {
      adv(); const a = []; ws(); if (text[i] === ']') { adv(); return a; }
      for (;;) { locs[path + '[' + a.length + ']'] = line; a.push(val(path + '[' + a.length + ']')); ws(); if (text[i] === ',') { adv(); continue; } if (text[i] === ']') { adv(); return a; } fail('expected "," or "]"'); }
    }
    if (c === '"') return str();
    if (c === 't') return lit('true', true); if (c === 'f') return lit('false', false); if (c === 'n') return lit('null', null);
    const m = /^-?\d+(\.\d+)?([eE][+-]?\d+)?/.exec(text.slice(i)); if (!m) fail(text[i] ? `unexpected character "${text[i]}"` : 'the text ends too early'); for (let k = 0; k < m[0].length; k++) adv(); return parseFloat(m[0]);
  }
  function str() {
    const s = i; adv(); while (i < text.length && text[i] !== '"') { if (text[i] === '\\') adv(); if (text[i] === '\n') fail('a text value cannot continue on the next line'); adv(); } if (i >= text.length) fail('a "quoted" text is not closed');
    adv(); try { return JSON.parse(text.slice(s, i)); } catch (e) { fail('bad escape inside a text value'); }
  }
  try { const v = val(''); ws(); if (i < text.length) fail('unexpected text after the JSON value'); return {ok: true, value: v, locs}; } catch (e) { return {ok: false, err: e.msg ? e : {msg: String(e), line, col}}; }
}
const jclone = v => v === undefined ? undefined : JSON.parse(JSON.stringify(v));
const fmtN = x => String(x);
const kindOf = v => v === null ? 'null' : Array.isArray(v) ? 'a list' : typeof v === 'boolean' ? 'true or false' : typeof v === 'number' ? 'a number' : typeof v === 'string' ? 'text' : 'an object';
function typeOk(t, v) { return t === 'null' ? v === null : t === 'boolean' ? typeof v === 'boolean' : t === 'integer' ? typeof v === 'number' && Number.isInteger(v) : t === 'number' ? typeof v === 'number' && isFinite(v) : t === 'string' ? typeof v === 'string' : t === 'array' ? Array.isArray(v) : t === 'object' ? v && typeof v === 'object' && !Array.isArray(v) : true; }
const TWORD = {integer: 'a whole number', number: 'a number', string: 'text', boolean: 'true or false', array: 'a list', object: 'an object'};
function vcheck(sc, value, path0) {          // -> [{path, msg, fix?}]
  const errs = [], add = (p, msg, fix) => errs.push(fix === undefined ? {path: p, msg} : {path: p, msg, fix: {value: fix}});
  (function walk(s, v, p) {
    const label = p || 'value';
    if (v === null && s['x-nullable']) return;
    if (s.type && !typeOk(s.type, v)) { add(p, `${label} must be ${TWORD[s.type] || s.type}, got ${kindOf(v)}${typeof v === 'string' ? ` "${v}"` : ''}`, 'default' in s ? s.default : undefined); return; }
    if (s.enum && !s.enum.some(x => x === v)) add(p, `${label} must be one of ${s.enum.map(x => JSON.stringify(x)).join(', ')}, got ${JSON.stringify(v)}`, 'default' in s ? s.default : s.enum[0]);
    if (typeof v === 'number') { if (s.minimum != null && v < s.minimum) add(p, `${label} must be at least ${fmtN(s.minimum)}, got ${fmtN(v)}`, s.minimum); else if (s.maximum != null && v > s.maximum) add(p, `${label} must be at most ${fmtN(s.maximum)}, got ${fmtN(v)}`, s.maximum); }
    if (typeof v === 'string') {
      if (s.minLength != null && v.length < s.minLength) add(p, `${label} needs at least ${s.minLength} characters`);
      if (s.maxLength != null && v.length > s.maxLength) add(p, `${label} is longer than ${s.maxLength} characters`, v.slice(0, s.maxLength));
      if (s.pattern && !new RegExp(s.pattern).test(v)) add(p, `${label} does not match the allowed pattern ${s.pattern}`);
    }
    if (Array.isArray(v)) {
      if (s.minItems != null && v.length < s.minItems) add(p, `${label} needs at least ${s.minItems} items`);
      if (s.maxItems != null && v.length > s.maxItems) add(p, `${label} has more than ${s.maxItems} items`, v.slice(0, s.maxItems));
      if (s.items) v.forEach((x, k) => walk(s.items, x, `${p}[${k}]`));
    }
    if (v && typeof v === 'object' && !Array.isArray(v)) {
      const props = s.properties || {}, ap = s.additionalProperties === undefined ? true : s.additionalProperties;
      (s.required || []).forEach(k => { if (!(k in v)) add(p ? p + '.' + k : k, `${k} is required`); });
      Object.keys(v).forEach(k => { const kp = p ? p + '.' + k : k; if (k in props) walk(props[k], v[k], kp); else if (ap && typeof ap === 'object') walk(ap, v[k], kp); else if (ap === false) add(kp, `unknown field '${k}'. It is not part of this section`, '__remove__'); });
    }
  })(sc, value, path0 || '');
  return errs;
}
function vdefaults(sc) { const o = {}; Object.entries(sc.properties || {}).forEach(([k, p]) => { if ('default' in p) o[k] = jclone(p.default); else if (p.type === 'object' && p.properties) o[k] = vdefaults(p); }); return o; }
function vmerge(sc, v) { const o = vdefaults(sc); Object.entries(v || {}).forEach(([k, x]) => { const p = (sc.properties || {})[k]; o[k] = x && typeof x === 'object' && !Array.isArray(x) && p && p.properties ? vmerge(p, x) : jclone(x); }); return o; }
function vdiff(a, b, path) {
  path = path || ''; if (a && b && typeof a === 'object' && typeof b === 'object' && !Array.isArray(a) && !Array.isArray(b)) return [...new Set([...Object.keys(a), ...Object.keys(b)])].sort().flatMap(k => vdiff(a[k], b[k], path ? path + '.' + k : k));
  return JSON.stringify(a) === JSON.stringify(b) ? [] : [{path, saved: a, now: b}];
}
const getAt = (o, p) => p.split('.').reduce((a, k) => a == null ? a : a[k], o);
function setAt(o, p, v) { const ks = p.split('.'); let a = o; ks.slice(0, -1).forEach(k => { if (a[k] == null || typeof a[k] !== 'object') a[k] = {}; a = a[k]; }); if (v === undefined) delete a[ks[ks.length - 1]]; else a[ks[ks.length - 1]] = v; }
function fieldRows(sc, path) { const out = []; Object.entries(sc.properties || {}).forEach(([k, p]) => { const full = (path || '') + k; out.push([full, p]); if (p.type === 'object' && p.properties) out.push(...fieldRows(p, full + '.')); }); return out; }
const rangeText = p => { const a = []; if (p.minimum != null && p.maximum != null) a.push(`${p.minimum} to ${p.maximum}`); else if (p.minimum != null) a.push(`at least ${p.minimum}`); else if (p.maximum != null) a.push(`at most ${p.maximum}`); if (p.maxLength) a.push(`max ${p.maxLength} characters`); if (p.maxItems) a.push(`max ${p.maxItems} items`); if (p.enum) a.push(p.enum.join(' | ')); return a.join(', '); };
const typeText = p => p.enum ? 'choice' : p.type === 'array' ? 'list' : p.type === 'object' ? (p.properties ? 'group' : 'map') : p.type === 'integer' ? 'whole number' : p.type || '';
function docsAsText(name) { const sc = SCHEMAS[name]; return [`# Section: ${name} (${sc.title})`, sc['x-intro'] || '', '', 'FIELDS (path | type | limits | default | meaning | example)'].concat(fieldRows(sc).map(([k, p]) => `- ${k} | ${typeText(p)} | ${rangeText(p) || '-'} | default ${'default' in p ? JSON.stringify(p.default) : '(none)'} | ${p.description || ''}${p['x-example'] ? ' | example: ' + p['x-example'] : ''}`)).join('\n'); }
const ID = {};                              // inspector state
const MODES = ['drawer', 'dock', 'full'];
const $i = s => ID.el && ID.el.querySelector(s);
const sectionTitle = n => (SCHEMAS[n] || {}).title || n;
const sectionDocId = n => (SCHEMAS[n] || {})['x-doc'] || n;
// register docs ids: every markdown doc + every field of every section (the (i) 'Read docs' buttons become enabled)
Object.keys(DOCS).forEach(k => { VS.docs[k] = 1; });
Object.entries(SCHEMAS).forEach(([n, sc]) => { VS.docs[sectionDocId(n)] = 1; fieldRows(sc).forEach(([k]) => { VS.docs[n + ':' + k] = 1; }); });
// ---------------------------------------------------------------- build the shell of the inspector once
function buildShell() {
  document.querySelectorAll('#insp,#insp-scrim').forEach(e => e.remove());
  const sc = document.createElement('div'); sc.id = 'insp-scrim'; sc.className = 'insp-scrim'; sc.hidden = true; document.body.appendChild(sc);
  const el = document.createElement('aside'); el.id = 'insp'; el.className = 'insp'; el.hidden = true; el.setAttribute('role', 'dialog'); el.setAttribute('aria-modal', 'false'); el.setAttribute('aria-labelledby', 'insp-title'); el.tabIndex = -1;
  el.innerHTML = `<header class="ih"><div class="ih-t"><small id="insp-owner" class="vs-cap"></small><h2 id="insp-title"></h2></div>
  <div class="ih-c"><div class="ih-pre" id="ih-pre"></div></div>
  <div class="ih-b"><button class="vs-ibtn" id="insp-exp" type="button" aria-label="Expand to full screen" data-vs-tip="Expand to full screen">${xi('expand', 16)}</button><button class="vs-ibtn" id="insp-x" type="button" aria-label="Close (Esc)" data-vs-tip="Close (Esc)">${xi('close', 16)}</button></div></header>
  <div class="itabs" role="tablist" aria-label="Inspector tabs" id="itabs">${[['form', 'Form', 'sliders'], ['json', 'JSON', 'braces'], ['docs', 'Docs', 'book'], ['ai', 'Ask AI', 'spark'], ['hist', 'History', 'clock']].map(([k, l, ic], n) => `<button type="button" class="itab" role="tab" data-tab="${k}" id="itab-${k}" aria-controls="ip-${k}" aria-selected="false" tabindex="-1" data-vs-tip="${l} (${n + 1})">${xi(ic, 15)}<span>${l}</span><i class="itab-badge" id="itb-${k}" hidden></i></button>`).join('')}<i class="itab-ind" id="itab-ind"></i></div>
  <div class="istrip" id="istrip"><div class="vs-seg" data-vs="seg" role="radiogroup" aria-label="Applies to" id="isc"><i class="vs-seg__thumb"></i><button class="vs-seg__opt" role="radio" data-value="video" aria-checked="true">This video</button><button class="vs-seg__opt" role="radio" data-value="default" aria-checked="false">Default</button></div>
   <button type="button" class="ihelp" data-vs-info="This video: the value is saved in the open video only. Default: the value new videos start from, and videos without their own value use." data-doc="insp-scope" aria-label="About the scope"></button>
   <span class="isep"></span><span class="iok" id="ivalid" role="status"></span><span class="isep"></span><span class="ichg" id="ichg"></span><span class="ichip" id="iover" hidden>Overrides the channel default</span></div>
  <div class="ioff" id="ioff" role="status" hidden>${xi('wifi', 14)}<span>The server is not reachable. You can keep editing here; Apply, presets and Copy instructions wait until it is back.</span></div>
  <div class="ibody" id="ibody"><section class="ip" id="ip-form" role="tabpanel" aria-labelledby="itab-form" hidden></section><section class="ip" id="ip-json" role="tabpanel" aria-labelledby="itab-json" hidden></section><section class="ip" id="ip-docs" role="tabpanel" aria-labelledby="itab-docs" hidden></section><section class="ip" id="ip-ai" role="tabpanel" aria-labelledby="itab-ai" hidden></section><section class="ip" id="ip-hist" role="tabpanel" aria-labelledby="itab-hist" hidden></section></div>
  <footer class="if"><div class="if-l"><button class="vs-btn vs-btn--ghost" id="if-reset" type="button" data-vs-tip="Reset all fields to the saved values (Alt R)">${xi('retry', 14)}<span>Reset</span></button><button class="vs-btn vs-btn--ghost" id="if-diff" type="button" data-vs-tip="Show what changed">${xi('diff', 14)}<span>Diff</span></button><button class="vs-btn vs-btn--ghost" id="if-undo" type="button" data-vs-tip="Undo (Ctrl Z)">${xi('undo', 14)}<span>Undo</span></button><button class="vs-btn vs-btn--ghost" id="if-redo" type="button" data-vs-tip="Redo (Ctrl Shift Z)">${xi('redo', 14)}<span>Redo</span></button></div>
  <div class="if-r"><button class="vs-btn vs-btn--secondary" id="if-preset" type="button" data-vs-tip="Save these values as a named preset (Ctrl S)">${xi('star', 14)}<span>Save as preset</span></button><button class="vs-btn vs-btn--primary" id="if-apply" type="button" aria-describedby="if-why"><span>Apply</span></button><span class="vs-sr" id="if-why"></span></div></footer>`;
  document.body.appendChild(el); ID.el = el; ID.scrim = sc; VS.init(el);
  const dlg = document.createElement('div'); dlg.className = 'vs-modal'; dlg.id = 'insp-dlg'; dlg.hidden = true; dlg.setAttribute('data-static', ''); dlg.innerHTML = '<div class="vs-scrim"></div><div class="vs-dialog insp-dlg"></div>'; document.body.appendChild(dlg); ID.dlg = dlg;
  const rd = document.createElement('div'); rd.className = 'vs-modal'; rd.id = 'doc-reader'; rd.hidden = true; rd.innerHTML = '<div class="vs-scrim"></div><div class="vs-dialog doc-reader" aria-label="Documentation"><div class="dr-h"><h2 id="dr-t"></h2><button class="vs-ibtn" type="button" data-vs-close aria-label="Close">' + xi('close', 16) + '</button></div><div class="dr-b" id="dr-b"></div><div class="dr-f" id="dr-f"></div></div>'; document.body.appendChild(rd);
  el.querySelector('#insp-x').onclick = () => requestClose(); el.querySelector('#insp-exp').onclick = () => setMode(ID.mode === 'full' ? ID.base : 'full'); sc.onclick = () => requestClose();
  $i('#itabs').addEventListener('click', e => { const t = e.target.closest('.itab'); if (t) setTab(t.dataset.tab, true); });
  $i('#itabs').addEventListener('keydown', e => { const tabs = ['form', 'json', 'docs', 'ai', 'hist']; if (/^[1-5]$/.test(e.key)) { e.preventDefault(); setTab(tabs[+e.key - 1], true); } else if (e.key === 'ArrowRight' || e.key === 'ArrowLeft') { e.preventDefault(); setTab(tabs[(tabs.indexOf(ID.tab) + (e.key === 'ArrowRight' ? 1 : tabs.length - 1)) % tabs.length], true); } });
  $i('#isc').addEventListener('vs:change', e => { setScope(e.detail.value); });
  $i('#if-reset').onclick = () => resetAll(); $i('#if-diff').onclick = () => { setTab('hist', true); setTimeout(() => { const d = $i('#h-diff'); d && d.scrollIntoView({block: 'start'}); }, 30); };
  $i('#if-undo').onclick = () => undo(); $i('#if-redo').onclick = () => redo(); $i('#if-apply').onclick = () => apply(); $i('#if-preset').onclick = () => presetDialog();
  window.addEventListener('resize', () => { if (ID.open) { setMode(ID.mode === 'full' ? 'full' : baseMode(), true); } });
}
const baseMode = () => innerWidth >= 1700 ? 'dock' : 'drawer';
// ---------------------------------------------------------------- open / close
const keyOf = (section, ctx) => section + (ctx && ctx.beat ? '-' + ctx.beat : '') + (ctx && ctx.id && /^style_/.test(section) ? '__' + ctx.id : '');
async function openInspector(section, ctx, opts) {
  opts = opts || {}; if (!SCHEMAS[section]) return;
  if (!ID.el || !document.body.contains(ID.el)) buildShell();
  if (ID.open) { if (ID.section === section && JSON.stringify(ID.ctx) === JSON.stringify(ctx || {})) { if (opts.tab) setTab(opts.tab, true); return; } if (!(await confirmClose())) return; }
  ID.opener = opts.opener || document.activeElement; ID.section = section; ID.ctx = ctx || {}; ID.sc = SCHEMAS[section]; ID.scope = 'video'; ID.tab = opts.tab || 'form'; ID.open = true; ID.loading = true; ID.data = null;
  ID.undo = []; ID.redo = []; ID.text = ''; ID.jerr = null; ID.state = 'loading'; ID.ai = ID.ai || {}; ID.answer = null; ID.hq = '';
  $i('#insp-owner').textContent = `${(ID.sc['x-owner'] || '').toUpperCase()}`; $i('#insp-title').textContent = ID.sc.title; ID.el.setAttribute('aria-label', ID.sc.title);
  $i('#isc').hidden = !(ID.sc['x-scopes'] || []).includes('default'); $i('#isc').nextElementSibling.hidden = $i('#isc').hidden; [$i('#isc'), $i('#isc').nextElementSibling].forEach(x => x.style.removeProperty('display'));
  if (ID.sc['x-owner'] === 'Styles') [$i('#isc'), $i('#isc').nextElementSibling].forEach(x => x.style.setProperty('display', 'none', 'important'));          // a saved style has one scope: the style itself
  const first = $i('#isc [data-value=video]'); first && first.click();
  if (ID.ctx.defaults) { const dflt = $i('#isc [data-value=default]'); dflt && dflt.click(); [$i('#isc'), $i('#isc').nextElementSibling].forEach(x => x.style.setProperty('display', 'none', 'important')); $i('#insp-title').textContent = 'Voice defaults'; }          // Voices page: the channel default only (no video needed)
  ID.el.hidden = false; ID.scrim.hidden = false; document.body.classList.add('insp-open');
  setMode(ID.mode === 'full' ? 'full' : baseMode(), true); void ID.el.offsetWidth; ID.el.setAttribute('data-open', ''); ID.scrim.setAttribute('data-open', '');
  setTab(ID.tab, false, true); paintAll();
  loadData();
  setTimeout(() => { ID.el.focus(); }, 40);
}
async function loadData(retry) {
  const key = keyOf(ID.section, ID.ctx); ID.state = 'loading'; paintAll();
  try {
    const r = await act({op: 'insp_get', section: ID.section, ctx: ID.ctx}); Studio.ok && Studio.ok();
    if (!r.ok) { if (ID.cache && ID.cache[key] && conn.state !== 'connected') { ID.data = ID.cache[key]; } else { ID.state = 'error'; ID.err = r.error || 'Could not load this section.'; paintAll(); return; } } else { ID.cache = ID.cache || {}; ID.cache[key] = r; ID.data = r; }
  } catch (e) {
    Studio.fail && Studio.fail();
    if (ID.cache && ID.cache[key]) ID.data = ID.cache[key]; else { ID.state = 'error'; ID.err = 'The app did not answer. The settings need the server to load the saved value.'; paintAll(); return; }
  }
  const d = ID.data; ID.ctx = Object.assign({}, ID.ctx, d.extra && d.extra.beat ? {beat: d.extra.beat} : {}); ID.draft = jclone(d.value); ID.state = 'ready'; ID.undo = []; ID.redo = []; ID.stamp = 0; syncText(); paintAll(true);
}
function dirtyNow() { return ID.state === 'ready' && vdiff(baseline('video'), ID.draft).length > 0; }
const baseline = scope => { const d = ID.data; if (scope === 'default') return d.channel_default || d.schema_default; return d.value; };
function confirmClose() {
  return new Promise(res => {
    if (!dirtyNow()) { res(true); return; }
    const n = vdiff(baseline('video'), ID.draft).length;
    dialog(`<h3>Close with unsaved changes?</h3><p>${n} setting${n === 1 ? ' was' : 's were'} changed and not applied.</p><div class="vs-dialog__foot"><button class="vs-btn vs-btn--primary" data-r="apply" data-autofocus type="button">Apply and close</button><button class="vs-btn vs-btn--secondary" data-r="discard" type="button">Discard</button><button class="vs-btn vs-btn--ghost" data-r="keep" type="button">Keep editing</button></div>`, async r => {
      if (r === 'apply') { const ok = await apply(true); res(!!ok); } else if (r === 'discard') res(true); else res(false);
    });
  });
}
function dialog(html, cb, label) {
  const m = ID.dlg, d = m.querySelector('.vs-dialog'); d.innerHTML = html; d.setAttribute('aria-label', label || 'Inspector question'); VS.open(m, document.activeElement); VS.init(m);
  d.querySelectorAll('[data-r]').forEach(b => { b.onclick = () => { VS.close(m); cb(b.dataset.r, d); }; });
  const esc2 = e => { if (e.key === 'Escape') { e.stopPropagation(); e.preventDefault(); document.removeEventListener('keydown', esc2, true); VS.close(m); cb('keep', d); } }; document.addEventListener('keydown', esc2, true);
  m._off = () => document.removeEventListener('keydown', esc2, true); d.querySelectorAll('[data-r]').forEach(b => { const o = b.onclick; b.onclick = () => { m._off(); o(); }; });
}
async function requestClose() { if (!ID.open) return; if (!(await confirmClose())) return; closeNow(); }
function closeNow() {
  ID.open = false; ID.el.removeAttribute('data-open'); ID.scrim.removeAttribute('data-open'); document.body.classList.remove('insp-open'); document.body.removeAttribute('data-insp');
  document.documentElement.style.removeProperty('--insp-w'); const dur = VS.reduced() ? 80 : 240;
  setTimeout(() => { if (!ID.open) { ID.el.hidden = true; ID.scrim.hidden = true; } }, dur);
  const o = ID.opener; if (o && document.contains(o) && !o.disabled) o.focus();
  window.dispatchEvent(new Event('resize'));
}
function setMode(m, quiet) {
  ID.base = baseMode(); if (m !== 'full') m = ID.base; ID.mode = m; const w = m === 'full' ? innerWidth : m === 'dock' ? 720 : innerWidth >= 1300 ? 560 : 480;
  document.body.setAttribute('data-insp', m); document.documentElement.style.setProperty('--insp-w', w + 'px'); ID.el.setAttribute('data-mode', m); ID.el.dataset.w = w < 520 ? 'narrow' : 'wide'; ID.el.setAttribute('aria-modal', m === 'dock' ? 'false' : 'true'); ID.scrim.dataset.mode = m;
  const b = $i('#insp-exp'); b.innerHTML = xi(m === 'full' ? 'collapse' : 'expand', 16); b.setAttribute('aria-label', m === 'full' ? 'Leave full screen' : 'Expand to full screen'); b.setAttribute('data-vs-tip', b.getAttribute('aria-label'));
  if (m === 'full' && ID.tab === 'form') setTab('json', false, true); else setTab(ID.tab, false, true);
  if (!quiet) paintTabs();
}
// ---------------------------------------------------------------- tabs
function setTab(t, focus, quiet) {
  ID.tab = t; const full = ID.mode === 'full';
  ['form', 'json', 'docs', 'ai', 'hist'].forEach(k => { const p = $i('#ip-' + k); p.hidden = !(k === t || (full && k === 'form')); p.dataset.col = full ? (k === 'form' ? 'left' : 'right') : 'one'; const tb = $i('#itab-' + k); tb.setAttribute('aria-selected', k === t); tb.tabIndex = k === t ? 0 : -1; });
  if (full && t === 'form') { $i('#ip-json').hidden = false; ID.tab = t = 'json'; $i('#itab-json').setAttribute('aria-selected', 'true'); $i('#itab-form').setAttribute('aria-selected', 'false'); }
  paintTabs(); if (!quiet) paintPanel(t); if (focus) { const f = $i('#itab-' + t); f && f.focus(); }
}
function paintTabs() { const s = $i('.itab[aria-selected=true]'), ind = $i('#itab-ind'); if (!s || !ind) return; ind.style.setProperty('--x', s.offsetLeft + 'px'); ind.style.setProperty('--w', s.offsetWidth / 100); }
function paintPanel(t) { if (ID.state !== 'ready') return; ({form: paintForm, json: paintJson, docs: paintDocs, ai: paintAi, hist: paintHist})[t](); if (ID.mode === 'full') paintForm(); }
// ---------------------------------------------------------------- paint everything / state
function paintAll(full) {
  if (!ID.open) return; const st = ID.state, body = $i('#ibody');
  $i('#ih-pre').innerHTML = ''; if (st === 'ready') paintHeader();
  if (st !== 'ready') ['form', 'json', 'docs', 'ai', 'hist'].forEach(k => { const p = $i('#ip-' + k); p._for = null; p._built = null; });          // a panel that shows a skeleton / error is rebuilt from scratch when the data arrives
  if (st === 'loading') { ['form', 'json', 'docs', 'ai', 'hist'].forEach(k => { const p = $i('#ip-' + k); if (!p.hidden) Studio.skeleton(p, 6); }); }
  else if (st === 'error') { ['form', 'json', 'docs', 'ai', 'hist'].forEach(k => { const p = $i('#ip-' + k); if (!p.hidden) { Studio.empty(p, ID.err, {label: 'Try again', fn: () => loadData(true)}); } }); }
  else { ID.fieldCache = null; paintPanel(ID.tab); if (ID.mode === 'full' && ID.tab !== 'form') paintForm(); }
  paintStrip(); paintFooter(); paintTabs(); void body;
}
function paintHeader() {
  const d = ID.data, pre = $i('#ih-pre'), has = (ID.sc['x-presets'] !== false);
  let h = '';
  if (ID.section === 'beat' && d.extra && d.extra.beats) h += `<div class="ihs"><div class="vs-select" data-vs="select" id="ih-beat" data-placeholder="Beat"><span class="vs-select__label">Beat</span><button class="vs-select__btn" type="button"><span class="vs-select__val"></span><span class="vs-select__chev" data-vs-icon="chevron"></span></button><div class="vs-list">${d.extra.beats.map(b => `<div role="option" data-value="${b.id}"${b.id === d.extra.beat ? ' data-selected' : ''} data-label="Beat ${b.id}">Beat ${b.id} · ${esc(b.text)}</div>`).join('')}</div></div></div>`;
  if (has) { const cur = d.applied_preset ? 'Preset: ' + d.applied_preset : 'No preset'; h += `<div class="ihs"><div class="vs-select" data-vs="select" id="ih-preset" data-placeholder="Preset"><span class="vs-select__label">Preset</span><button class="vs-select__btn" type="button"><span class="vs-select__val"></span><span class="vs-select__chev" data-vs-icon="chevron"></span></button><div class="vs-list"><div role="option" data-value="" data-label="${esc(cur)}"${d.applied_preset ? '' : ' data-selected'}>No preset (this video)</div>${d.presets.map(p => `<div role="option" data-value="${esc(p.name)}" data-label="Preset: ${esc(p.name)}"${p.name === d.applied_preset ? ' data-selected' : ''}>${esc(p.name)}</div>`).join('')}</div></div></div>`; }
  pre.innerHTML = h; VS.init(pre);
  const pb = $i('#ih-preset'); if (pb) { pb.vs && pb.vs.set(d.applied_preset || ''); pb.addEventListener('vs:change', e => { if (e.detail.value) loadPreset(e.detail.value); else toast('info', 'Pick a preset to load it', 'Loading a preset fills the form. Apply stores it.'); setTimeout(() => pb.vs && pb.vs.set(ID.data.applied_preset || ''), 0); }); }
  const bb = $i('#ih-beat'); if (bb) bb.addEventListener('vs:change', async e => { const nv = +e.detail.value; if (nv === ID.ctx.beat) return; if (!(await confirmClose())) { bb.vs.set(ID.ctx.beat); return; } ID.ctx = {beat: nv}; ID.data = null; loadData(); });
}
function paintStrip() {
  if (ID.state !== 'ready') { $i('#ivalid').textContent = ''; $i('#ichg').textContent = ''; return; }
  const errs = allErrors(), n = vdiff(baseline(ID.scope), ID.draft).length, v = $i('#ivalid');
  v.innerHTML = errs.length ? `${xi('flagged', 14)}<span>${errs.length} error${errs.length === 1 ? '' : 's'}</span>` : `${xi('check', 14)}<span>Valid</span>`; v.toggleAttribute('data-bad', errs.length > 0);
  $i('#ichg').innerHTML = `<b>${n} change${n === 1 ? '' : 's'}</b> vs saved`; $i('#iover').hidden = !(ID.scope === 'video' && ID.data.overrides_default);
  const b = $i('#itb-json'); b.hidden = !errs.length; b.textContent = errs.length; const f = $i('#itb-form'); f && (f.hidden = true);
  const seg = $i('#isc'); if (seg && seg.dataset.cur !== ID.scope) { seg.dataset.cur = ID.scope; }
}
function allErrors() { return ID.jerr ? ID.jerr.concat(ID.jtxt || []) : vcheck(ID.sc, ID.draft); }
function whyNoApply() {
  if (ID.state !== 'ready') return 'The section has not loaded yet';
  if (conn.state !== 'connected') return 'The server is not reachable';
  const e = allErrors(); if (e.length) return `${e.length} error${e.length === 1 ? '' : 's'} to fix first`;
  if (!vdiff(baseline(ID.scope), ID.draft).length) return 'No changes to apply';
  return '';
}
function paintFooter() {
  const offb = $i('#ioff'); if (offb) offb.hidden = conn.state === 'connected';
  const ready = ID.state === 'ready', why = whyNoApply(), ap = $i('#if-apply'); ap.disabled = !!why; ap.setAttribute('data-vs-tip', why || 'Apply (Ctrl Enter)'); $i('#if-why').textContent = why;
  const off = conn.state !== 'connected', tip = (id, dis, why, ok) => { const b = $i(id); b.disabled = dis; b.setAttribute('data-vs-tip', dis ? why : ok); };
  tip('#if-undo', !ready || !ID.undo.length, ready ? 'Nothing to undo' : 'Not loaded yet', 'Undo (Ctrl Z)'); tip('#if-redo', !ready || !ID.redo.length, ready ? 'Nothing to redo' : 'Not loaded yet', 'Redo (Ctrl Shift Z)');
  tip('#if-reset', !ready || !vdiff(baseline(ID.scope), ID.draft).length, ready ? 'No changes to reset' : 'Not loaded yet', 'Reset all fields to the saved values (Alt R)'); tip('#if-diff', !ready, 'Not loaded yet', 'Show what changed');
  const sp = $i('#if-preset'); sp.disabled = !ready || off || ID.sc['x-presets'] === false || !!allErrors().length; sp.setAttribute('data-vs-tip', ID.sc['x-presets'] === false ? 'This section has no presets' : off ? 'The server is not reachable' : allErrors().length ? 'Fix the errors first' : 'Save these values as a named preset (Ctrl S)'); sp.hidden = ID.sc['x-presets'] === false;
}
// ---------------------------------------------------------------- draft changes (undo/redo, two-way sync)
function pushUndo(label, coalesceKey) {
  const now = Date.now(); if (coalesceKey && ID.lastKey === coalesceKey && now - ID.lastT < 700) { ID.lastT = now; return; }
  ID.undo.push({v: jclone(ID.draft), label}); if (ID.undo.length > 100) ID.undo.shift(); ID.redo = []; ID.lastKey = coalesceKey || null; ID.lastT = now;
}
function change(path, value, o) {
  o = o || {}; if (JSON.stringify(getAt(ID.draft, path)) === JSON.stringify(value)) return; pushUndo('Changed ' + path, o.coalesce ? path : null); setAt(ID.draft, path, value); if (Object.values(ID.sc.properties).some(p => p['x-when'] && path in p['x-when'])) pruneWhen(); ID.jerr = null; ID.jtxt = null; afterDraft(o.keep);
}
function pruneWhen() {                       // a field that is hidden by x-when (e.g. queries when show = card) is dropped, so the record never carries values the real model refuses
  Object.entries(ID.sc.properties).forEach(([k, p]) => { if (p['x-when'] && !Object.entries(p['x-when']).every(([w, vals]) => vals.includes(ID.draft[w]))) { if (p.type === 'array') ID.draft[k] = []; else if ('default' in p) ID.draft[k] = jclone(p.default); else delete ID.draft[k]; } });
  paintForm();
}
function afterDraft(keepForm) { syncText(); refreshMarks(); if (!keepForm) { /* the control the user is on keeps focus: only its marks change */ } paintStrip(); paintFooter(); if (ID.tab === 'json' || ID.mode === 'full') paintJsonText(); if (ID.tab === 'hist') paintHist(); }
function replaceDraft(v, label) { pushUndo(label); ID.draft = vmerge(ID.sc, v); ID.jerr = null; ID.jtxt = null; syncText(); paintForm(); paintStrip(); paintFooter(); if (ID.tab === 'json' || ID.mode === 'full') paintJsonText(); if (ID.tab === 'hist') paintHist(); }
function undo() { if (!ID.undo.length) return; const u = ID.undo.pop(); ID.redo.push({v: jclone(ID.draft), label: u.label}); ID.draft = u.v; ID.lastKey = null; ID.jerr = null; ID.jtxt = null; syncText(); paintForm(); paintStrip(); paintFooter(); paintJsonText(); if (ID.tab === 'hist') paintHist(); }
function redo() { if (!ID.redo.length) return; const u = ID.redo.pop(); ID.undo.push({v: jclone(ID.draft), label: u.label}); ID.draft = u.v; ID.lastKey = null; ID.jerr = null; ID.jtxt = null; syncText(); paintForm(); paintStrip(); paintFooter(); paintJsonText(); if (ID.tab === 'hist') paintHist(); }
function resetAll() { if (ID.state !== 'ready') return; replaceDraft(baseline(ID.scope), 'Reset all'); toast('info', 'Reset to the saved values', 'Undo brings your edits back.'); }
function setScope(s) { if (ID.state !== 'ready' || ID.scope === s) { ID.scope = s; return; } ID.scope = s; paintStrip(); paintFooter(); if (ID.tab === 'hist') paintHist(); paintForm(); }
function syncText() { ID.text = JSON.stringify(ID.draft, null, 2); }
// ---------------------------------------------------------------- FORM
const docLine = (p) => {                       // description + range + default + example; a part that has no value is left out (never "undefined" or an empty "Default .")
  const bits = [p.description || ''], u = p['x-unit'] ? ' ' + p['x-unit'] : '', has = v => v !== undefined && v !== null;
  if (has(p.minimum) && has(p.maximum)) bits.push(`Range ${p.minimum} to ${p.maximum}${u}.`); else if (has(p.minimum)) bits.push(`At least ${p.minimum}${u}.`); else if (has(p.maximum)) bits.push(`At most ${p.maximum}${u}.`);
  if (has(p.default) && p.default !== '' && typeof p.default !== 'object') bits.push(`Default ${p.default}.`);
  if (p['x-example']) bits.push(`Example: ${p['x-example']}.`);
  return bits.filter(Boolean).join(' ');
};
function stepFor(p) { if (p.type === 'integer') return 1; if (p['x-step']) return p['x-step']; const r = (p.maximum - p.minimum) || 10; return r <= 1 ? 0.01 : r <= 12 ? 0.1 : 0.5; }
function widget(path, p, v) {
  const idp = 'f-' + path.replace(/[^a-z0-9]/gi, '_'), ro = p['x-readonly'];
  if (ro) return `<span class="fro vs-num" id="${idp}">${esc(v == null ? '' : typeof v === 'object' ? JSON.stringify(v) : v)}</span>`;
  if (p['x-nullable'] && (p.type === 'number' || p.type === 'integer')) {
    const on = v !== null && v !== undefined;
    return `<div class="fnull"><label class="vs-switch"><input type="checkbox" data-null="${path}" ${on ? 'checked' : ''}><span class="vs-switch__track"><i></i></span><span>${on ? 'On' : 'Off (left as generated)'}</span></label>${on ? numberW(path, p, v, idp) : ''}</div>`;
  }
  if (p.type === 'boolean') return `<label class="vs-switch"><input type="checkbox" id="${idp}" data-path="${path}" ${v ? 'checked' : ''}><span class="vs-switch__track"><i></i></span><span class="fsw-t">${v ? 'On' : 'Off'}</span></label>`;
  if (p.enum && p.enum.length <= 5) return `<div class="vs-seg" data-vs="seg" role="radiogroup" aria-label="${esc(p['x-label'])}" data-path="${path}" style="--vs-seg-min:${p.enum.some(x => String(x).length > 7) ? 84 : 58}px"><i class="vs-seg__thumb"></i>${p.enum.map(x => `<button class="vs-seg__opt" type="button" role="radio" data-value="${esc(x)}" aria-checked="${x === v}">${esc(x)}</button>`).join('')}</div>`;
  if (p.enum) return `<div class="vs-select" data-vs="select" data-path="${path}" id="${idp}" data-placeholder="Choose"><span class="vs-select__label vs-sr">${esc(p['x-label'])}</span><button class="vs-select__btn" type="button"><span class="vs-select__val"></span><span class="vs-select__chev" data-vs-icon="chevron"></span></button><div class="vs-list">${p.enum.map(x => `<div role="option" data-value="${esc(x)}" data-label="${esc(x)}"${x === v ? ' data-selected' : ''}>${esc(x)}</div>`).join('')}</div></div>`;
  if (p.type === 'integer' || p.type === 'number') return numberW(path, p, v, idp);
  if (p.type === 'array') return chipsW(path, p, v || []);
  if (p.type === 'object' && !p.properties) return p['x-widget'] === 'map' ? mapW(path, p, v || {}) : `<span class="fro">${Object.keys(v || {}).length} entries. Edit them in the JSON tab.</span>`;
  if (p['x-widget'] === 'colour') return `<div class="fcol"><i class="sw" style="background:${/^#[0-9a-f]{6}$/i.test(v) ? v : 'transparent'}" aria-hidden="true"></i><input class="fin vs-num" id="${idp}" data-path="${path}" value="${esc(v)}" spellcheck="false" maxlength="7" aria-label="${esc(p['x-label'])}"></div>`;
  if (p['x-widget'] === 'text') return `<textarea class="fin fta" id="${idp}" data-path="${path}" rows="2" maxlength="${p.maxLength || 2000}" aria-label="${esc(p['x-label'])}">${esc(v)}</textarea>`;
  return `<input class="fin" id="${idp}" data-path="${path}" value="${esc(v)}" ${p.maxLength ? `maxlength="${p.maxLength}"` : ''} spellcheck="false" aria-label="${esc(p['x-label'])}">`;
}
function numberW(path, p, v, idp) {
  const st = stepFor(p), has = p.minimum != null && p.maximum != null, sl = has && p['x-widget'] === 'slider', pct = has ? ((v - p.minimum) / (p.maximum - p.minimum)) * 100 : 0;
  return `<div class="fnum">${sl ? `<div class="fsl"><input type="range" class="sl" data-path="${path}" min="${p.minimum}" max="${p.maximum}" step="${st}" value="${v}" style="--pct:${Math.max(0, Math.min(100, pct))}%" aria-label="${esc(p['x-label'])}"><div class="fsl-r vs-num"><span>${p.minimum}</span><span>${p.maximum}</span></div></div>` : ''}<div class="vs-stepper" data-vs="stepper"><button type="button" class="vs-stepper__b" data-dir="-1" aria-label="Decrease"><span data-vs-icon="minus" data-size="14"></span></button><input type="number" id="${idp}" data-path="${path}" value="${v}" ${p.minimum != null ? `min="${p.minimum}"` : ''} ${p.maximum != null ? `max="${p.maximum}"` : ''} step="${st}" aria-label="${esc(p['x-label'])}"><button type="button" class="vs-stepper__b" data-dir="1" aria-label="Increase"><span data-vs-icon="plus" data-size="14"></span></button></div>${p['x-unit'] || sl ? `<span class="fun${sl ? ' fun-fix' : ''}">${esc(p['x-unit'] || '')}</span>` : ''}</div>`;
}
function chipsW(path, p, arr) { return `<div class="fchips" data-path="${path}">${arr.map((x, k) => `<span class="fchip">${esc(x)}<button type="button" data-rm="${k}" aria-label="Remove ${esc(x)}">${xi('close', 12)}</button></span>`).join('')}<input class="fchip-in" placeholder="Add and press Enter" aria-label="Add to ${esc(p['x-label'])}" ${p.items && p.items.maxLength ? `maxlength="${p.items.maxLength}"` : ''}></div>`; }
function mapW(path, p, obj) { const ent = Object.entries(obj); return `<div class="fmap" data-path="${path}">${ent.map(([a, b], k) => `<div class="fmap-r"><input class="fin" value="${esc(a)}" data-mk="${k}" aria-label="Written as" placeholder="written"><span aria-hidden="true">${xi('next', 14)}</span><input class="fin" value="${esc(b)}" data-mv="${k}" aria-label="Spoken as" placeholder="spoken"><button type="button" class="vs-ibtn vs-ibtn--sm" data-mrm="${k}" aria-label="Remove ${esc(a)}">${xi('close', 14)}</button></div>`).join('')}<button class="vs-btn vs-btn--ghost vs-btn--sm" type="button" data-madd>${xi('plus', 14)}<span>Add word</span></button></div>`; }
function rowHtml(path, p, v, nested) {
  const lab = p['x-label'] || path;
  if (p.type === 'object' && p.properties) {
    const kids = Object.entries(p.properties).map(([k, q]) => rowHtml(path + '.' + k, q, (v || {})[k], true)).join('');
    return `<details class="fgrp" data-gpath="${path}" ${ID.open_groups && ID.open_groups[path] ? 'open' : ''}><summary>${xi('chevron', 14)}<span>${esc(lab)}</span><span class="fkey vs-num">${esc(path)}</span></summary><div class="fgrp-b">${kids}</div></details>`;
  }
  return `<div class="fr" data-path="${path}"${p['x-when'] ? ` data-when='${esc(JSON.stringify(p['x-when']))}'` : ''}><div class="fr-h"><label class="fr-l" for="f-${path.replace(/[^a-z0-9]/gi, '_')}">${esc(lab)}</label><button type="button" class="ihelp" data-vs-info="${esc(p['x-help'] || p.description || lab)}" data-doc="${esc(ID.section + ':' + path)}" aria-label="About ${esc(lab)}"></button><button type="button" class="fr-reset" data-reset="${path}" aria-label="Reset ${esc(lab)} to the saved value" hidden>${xi('retry', 12)}<span>Reset</span></button><span class="fkey vs-num">${esc(path)}</span></div><div class="fr-w">${widget(path, p, v)}</div><p class="fr-d">${esc(docLine(p, path))}</p><p class="fr-e" role="alert" hidden></p></div>${nested ? '' : ''}`;
}
function paintForm() {
  if (ID.state !== 'ready') return; const el = $i('#ip-form'), props = Object.entries(ID.sc.properties), groups = [];
  props.forEach(([k, p]) => { const g = p['x-group'] || ''; let o = groups.find(x => x.g === g); if (!o) groups.push(o = {g, rows: []}); o.rows.push([k, p]); });
  const jerr = ID.jerr && ID.jerr.length ? `<div class="fbanner" role="status">${xi('flagged', 14)}<span>The JSON has errors, so the form shows the last valid values.</span><button type="button" class="vs-btn vs-btn--secondary vs-btn--sm" data-gojson>Open JSON</button></div>` : '';
  el.innerHTML = jerr + groups.map(g => `<div class="fg">${groups.length > 1 && g.g ? `<div class="fg-h vs-cap">${esc(g.g)}</div>` : ''}${g.rows.map(([k, p]) => rowHtml(k, p, ID.draft[k])).join('')}</div>`).join('');
  VS.init(el); wireForm(el); refreshMarks();
}
function wireForm(el) {
  if (el._w) { return; } el._w = 1;
  el.addEventListener('input', e => {
    const t = e.target, path = t.dataset && t.dataset.path; if (!path) { if (t.classList.contains('fchip-in')) return; mapInput(t); return; }
    const p = fieldAt(path); if (!p) return;
    if (t.type === 'range') { const v = +t.value; t.style.setProperty('--pct', ((v - p.minimum) / (p.maximum - p.minimum) * 100) + '%'); const num = el.querySelector(`input[type=number][data-path="${path}"]`); if (num) num.value = v; change(path, p.type === 'integer' ? Math.round(v) : v, {coalesce: true}); return; }
    if (t.type === 'number') { if (t.value === '' || isNaN(+t.value)) return; const v = +t.value, sl = el.querySelector(`input[type=range][data-path="${path}"]`); if (sl) { sl.value = v; sl.style.setProperty('--pct', Math.max(0, Math.min(100, (v - p.minimum) / (p.maximum - p.minimum) * 100)) + '%'); } change(path, v, {coalesce: true}); return; }
    if (t.type === 'checkbox') { change(path, t.checked); const l = t.parentNode.querySelector('.fsw-t'); if (l) l.textContent = t.checked ? 'On' : 'Off'; return; }
    change(path, t.value, {coalesce: true}); const sw = t.parentNode.querySelector('.sw'); if (sw) sw.style.background = /^#[0-9a-f]{6}$/i.test(t.value) ? t.value : 'transparent';
  });
  el.addEventListener('change', e => { const t = e.target; if (t.dataset && t.dataset.null) { const p = fieldAt(t.dataset.null); change(t.dataset.null, t.checked ? (p.default != null ? p.default : (p.minimum || 0)) : null); paintForm(); } });
  el.addEventListener('vs:change', e => { const r = e.target.closest('[data-path]'); if (!r) return; const p = fieldAt(r.dataset.path); let v = e.detail.value; if (p.enum) v = p.enum.find(x => String(x) === String(v)); change(r.dataset.path, v); });
  el.addEventListener('click', e => {
    const rs = e.target.closest('[data-reset]'); if (rs) { const path = rs.dataset.reset; replaceAt(path, getAt(baseline(ID.scope), path)); return; }
    if (e.target.closest('[data-gojson]')) { setTab('json', true); return; }
    const rm = e.target.closest('[data-rm]'); if (rm) { const path = rm.closest('[data-path]').dataset.path, a = (getAt(ID.draft, path) || []).slice(); a.splice(+rm.dataset.rm, 1); change(path, a); paintForm(); return; }
    const ma = e.target.closest('[data-madd]'); if (ma) { const w = ma.closest('.fmap'); const row = document.createElement('div'); row.className = 'fmap-r'; row.innerHTML = `<input class="fin" data-mk="new" aria-label="Written as" placeholder="written"><span aria-hidden="true">${xi('next', 14)}</span><input class="fin" data-mv="new" aria-label="Spoken as" placeholder="spoken"><button type="button" class="vs-ibtn vs-ibtn--sm" data-mrm="new" aria-label="Remove this row">${xi('close', 14)}</button>`; w.insertBefore(row, ma); row.querySelector('input').focus(); return; }
    const mr = e.target.closest('[data-mrm]'); if (mr) { const row = mr.closest('.fmap-r'), w = row.closest('.fmap'); row.remove(); mapCommit(w); return; }
  });
  el.addEventListener('keydown', e => { const t = e.target; if (t.classList && t.classList.contains('fchip-in') && e.key === 'Enter') { e.preventDefault(); const v = t.value.trim(); if (!v) return; const path = t.closest('[data-path]').dataset.path, a = (getAt(ID.draft, path) || []).concat(v); change(path, a); paintForm(); const n = el.querySelector(`[data-path="${path}"] .fchip-in`); n && n.focus(); } });
  el.addEventListener('toggle', e => { if (e.target.classList && e.target.classList.contains('fgrp')) { ID.open_groups = ID.open_groups || {}; ID.open_groups[e.target.dataset.gpath] = e.target.open; } }, true);
}
const mapInput = t => { if (t.dataset.mk != null || t.dataset.mv != null) mapCommit(t.closest('.fmap')); };
function mapCommit(w) { const path = w.dataset.path, o = {}; w.querySelectorAll('.fmap-r').forEach(r => { const a = r.querySelector('[data-mk]').value.trim(), b = r.querySelector('[data-mv]').value; if (a) o[a] = b; }); change(path, o, {coalesce: true}); }
const fieldAt = path => path.split('.').reduce((s, k) => s && (s.properties ? s.properties[k] : null), ID.sc);
function replaceAt(path, v) { pushUndo('Reset ' + path); setAt(ID.draft, path, jclone(v)); ID.jerr = null; ID.jtxt = null; syncText(); paintForm(); paintStrip(); paintFooter(); paintJsonText(); }
function refreshMarks() {
  const el = $i('#ip-form'); if (!el || ID.state !== 'ready') return; const base = baseline(ID.scope), errs = vcheck(ID.sc, ID.draft);
  el.querySelectorAll('.fr').forEach(r => {
    const path = r.dataset.path, ch = JSON.stringify(getAt(base, path)) !== JSON.stringify(getAt(ID.draft, path)); r.toggleAttribute('data-changed', ch); const rs = r.querySelector('.fr-reset'); if (rs) rs.hidden = !ch;
    const er = errs.find(x => x.path === path), eEl = r.querySelector('.fr-e'); eEl.hidden = !er; if (er) { eEl.textContent = er.msg; r.dataset.invalid = '1'; } else r.removeAttribute('data-invalid');
    if (r.dataset.when) { const w = JSON.parse(r.dataset.when), ok = Object.entries(w).every(([k, vals]) => vals.includes(ID.draft[k])); r.hidden = !ok; }
  });
}
// ---------------------------------------------------------------- JSON tab
const HL = s => esc(s).replace(/(&quot;(?:[^&\\]|\\.|&(?!quot;))*?&quot;)(\s*:)?/g, (m, a, b) => b ? `<span class="jk">${a}</span>${b}` : `<span class="js">${a}</span>`).replace(/\b(true|false|null)\b/g, '<span class="jb">$1</span>').replace(/(^|[^\w"#])(-?\d+(?:\.\d+)?)(?![\w"])/g, '$1<span class="jn">$2</span>');
function paintJson() {
  const el = $i('#ip-json'); if (el._built !== ID.section + keyOf(ID.section, ID.ctx)) {
    el._built = ID.section + keyOf(ID.section, ID.ctx);
    el.innerHTML = `<div class="jcap vs-cap">JSON · live validation <button type="button" class="ihelp" data-vs-info="Edit the JSON directly. The form follows as soon as the JSON is valid. A text with errors never changes the form. Unknown fields are kept in the text and flagged." data-doc="insp-json" aria-label="About the JSON tab"></button></div>
    <div class="je" id="je"><div class="je-g" id="je-g" aria-hidden="true"></div><pre class="je-p" id="je-p" aria-hidden="true"></pre><textarea class="je-t" id="je-t" spellcheck="false" autocomplete="off" autocapitalize="off" aria-label="${esc(ID.sc.title)} as JSON" aria-describedby="je-err"></textarea></div>
    <div class="jerr" id="je-err" role="status" aria-live="polite"></div>
    <div class="jact"><button class="vs-btn vs-btn--secondary vs-btn--sm" id="j-copy" type="button">${xi('copy', 14)}<span>Copy JSON</span></button><button class="vs-btn vs-btn--secondary vs-btn--sm" id="j-paste" type="button">${xi('braces', 14)}<span>Paste JSON</span></button><button class="vs-btn vs-btn--secondary vs-btn--sm" id="j-fmt" type="button">Format</button><span class="jnote">Form and JSON stay in sync. Unknown keys are kept and flagged.</span></div>
    <div class="jpaste" id="j-pastebox" hidden><label class="vs-cap" for="j-pta">Paste the JSON here (your browser blocked reading the clipboard)</label><textarea id="j-pta" class="je-t jpta" rows="5"></textarea><div class="jact"><button class="vs-btn vs-btn--secondary vs-btn--sm" id="j-pgo" type="button">Use this JSON</button><button class="vs-btn vs-btn--ghost vs-btn--sm" id="j-pcancel" type="button">Cancel</button></div></div>`;
    VS.init(el); const t = $i('#je-t');
    t.addEventListener('input', () => jsonEdited(t.value)); t.addEventListener('scroll', () => syncScroll()); new ResizeObserver(() => syncScroll()).observe(t);
    t.addEventListener('keydown', e => { if (e.key === 'Tab' && !e.shiftKey && !e.ctrlKey) { /* keep focus order: Tab leaves the editor (no tab characters) */ } });
    $i('#j-copy').onclick = () => copyText(ID.jraw != null ? ID.jraw : ID.text, 'the JSON'); $i('#j-fmt').onclick = () => { const r = jparse(t.value); if (r.ok) { t.value = JSON.stringify(r.value, null, 2); jsonEdited(t.value); } else toast('info', 'Cannot format yet', 'Fix the error first: line ' + r.err.line + '. ' + r.err.msg); };
    $i('#j-paste').onclick = async () => { try { const s = await navigator.clipboard.readText(); pasteJson(s); } catch (e) { $i('#j-pastebox').hidden = false; $i('#j-pta').focus(); } };
    $i('#j-pgo').onclick = () => { pasteJson($i('#j-pta').value); }; $i('#j-pcancel').onclick = () => { $i('#j-pastebox').hidden = true; };
    $i('#je-err').addEventListener('click', e => { const b = e.target.closest('[data-fix]'); if (b) applyFix(+b.dataset.fix); });
  }
  paintJsonText();
}
function pasteJson(s) {
  const r = jparse(s || ''); if (!r.ok) { toast('bad', 'Pasted text not used', `Line ${r.err.line}: ${r.err.msg}`); return; }
  let v = r.value; if (v && v.data && v.section && Object.keys(v).every(k => ['section', 'name', 'data'].includes(k))) v = v.data;
  const errs = vcheck(ID.sc, v); if (errs.length) { toast('bad', 'Pasted JSON not used', `${errs[0].path || 'value'}: ${errs[0].msg}` + (errs.length > 1 ? ` (+${errs.length - 1} more)` : '')); return; }
  $i('#j-pastebox').hidden = true; replaceDraft(v, 'Pasted JSON'); toast('ok', 'JSON pasted', 'Check the diff, then Apply.');
}
function paintJsonText() {
  const t = $i('#je-t'); if (!t || ID.state !== 'ready') return; if (ID.jraw == null || !ID.jerr) { ID.jraw = null; } const val = ID.jraw != null ? ID.jraw : ID.text; if (t.value !== val) t.value = val; renderJson(); showJsonErrors();
}
function jsonEdited(text) {
  ID.jraw = text; const r = jparse(text); ID.jlocs = r.ok ? r.locs : {};
  if (!r.ok) { ID.jerr = [{path: '', msg: r.err.msg, line: r.err.line, syntax: true}]; ID.jtxt = null; }
  else { const errs = vcheck(ID.sc, r.value); if (errs.length) { ID.jerr = errs.map(e => Object.assign({}, e, {line: lineOf(r.locs, e.path)})); ID.jval = r.value; } else { ID.jerr = null; ID.jval = null; ID.jraw = null; if (JSON.stringify(r.value) !== JSON.stringify(ID.draft)) { pushUndo('Edited JSON', 'json'); ID.draft = vmerge(ID.sc, r.value); syncText(); ID.fieldCache = null; paintForm(); } } }
  renderJson(); showJsonErrors(); paintStrip(); paintFooter();
}
function lineOf(locs, path) { if (!path) return 1; let p = path; while (p && !(p in locs)) p = p.includes('.') ? p.slice(0, p.lastIndexOf('.')) : ''; return p ? locs[p] : 1; }
function renderJson() {
  const t = $i('#je-t'), pre = $i('#je-p'), g = $i('#je-g'); if (!t) return; const lines = t.value.split('\n'), bad = new Set((ID.jerr || []).map(e => e.line));
  pre.innerHTML = lines.map((l, i) => `<span class="jl${bad.has(i + 1) ? ' jl-bad' : ''}">${HL(l) || ' '}</span>`).join('\n'); g.innerHTML = lines.map((_, i) => `<span class="${bad.has(i + 1) ? 'jl-bad' : ''}">${i + 1}</span>`).join(''); syncScroll();
}
function syncScroll() { const t = $i('#je-t'); if (!t) return; $i('#je-p').style.transform = `translate(${-t.scrollLeft}px,${-t.scrollTop}px)`; $i('#je-g').style.transform = `translateY(${-t.scrollTop}px)`; }
function showJsonErrors() {
  const box = $i('#je-err'); if (!box) return; const e = ID.jerr;
  if (!e || !e.length) { box.innerHTML = `<span class="jok">${xi('check', 14)}<span>Valid. Nothing to fix.</span></span>`; return; }
  ID.fixes = e;
  box.innerHTML = e.slice(0, 8).map((x, i) => `<div class="jerr-r">${xi('flagged', 14)}<span>Line ${x.line} · ${esc(x.path ? x.path + ': ' : '')}${esc(x.msg)}</span>${x.fix && !x.syntax ? `<button type="button" class="vs-btn vs-btn--secondary vs-btn--sm" data-fix="${i}">${x.fix.value === '__remove__' ? 'Remove it' : 'Fix to ' + esc(JSON.stringify(x.fix.value))}</button>` : ''}</div>`).join('') + (e.length > 8 ? `<div class="jerr-r"><span>… and ${e.length - 8} more</span></div>` : '');
}
function applyFix(i) {
  const e = ID.fixes[i]; if (!e || !e.fix || ID.jval === undefined) return; const v = jclone(ID.jval); if (e.fix.value === '__remove__') { const ks = e.path.split('.'), last = ks.pop(), par = ks.length ? getAt(v, ks.join('.')) : v; if (par) delete par[last]; } else setAt(v, e.path, e.fix.value);
  const text = JSON.stringify(v, null, 2); $i('#je-t').value = text; jsonEdited(text);
}
// ---------------------------------------------------------------- DOCS tab
function paintDocs() {
  const el = $i('#ip-docs'), rows = fieldRows(ID.sc), q = (ID.dq || '').toLowerCase();
  if (el._for !== ID.section) { el._for = ID.section; el.innerHTML = `<div class="dsearch"><div class="vs-field"><input class="vs-field__ctl" id="dq" placeholder=" " autocomplete="off" aria-label="Search fields"><label class="vs-field__label" for="dq">Search fields (/)</label><i class="vs-field__line"></i></div><button class="vs-btn vs-btn--ghost vs-btn--sm" id="d-copy" type="button">${xi('copy', 14)}<span>Copy docs as text</span></button><button type="button" class="ihelp" data-vs-info="The same schema file feeds the form, the JSON check, this table and the AI instructions, so they cannot disagree." data-doc="insp-docs" aria-label="About the docs tab"></button></div><p class="dintro" id="d-intro"></p><div class="dgrid" role="table" aria-label="Fields"><div class="dtr dth" role="row"><span role="columnheader">Field</span><span role="columnheader">Type</span><span role="columnheader">Range</span><span role="columnheader">Default</span><span role="columnheader">What it does</span><span role="columnheader">Example</span></div><div id="d-body"></div></div><div id="d-rec"></div><p class="dnote">Generated from the same schema as the form, the JSON checks and the AI instructions, so they cannot disagree.</p>`;
    VS.init(el); $i('#dq').addEventListener('input', e => { ID.dq = e.target.value; paintDocs(); }); $i('#d-copy').onclick = () => copyText(docsAsText(ID.section), 'the field docs'); }
  $i('#d-intro').textContent = ID.sc['x-intro'] || '';
  $i('#d-body').innerHTML = rows.filter(([k, p]) => !q || (k + ' ' + (p['x-label'] || '') + ' ' + (p.description || '')).toLowerCase().includes(q)).map(([k, p]) => `<div class="dtr" role="row" data-doc-row="${esc(k)}"><span class="vs-num dk dc-f" role="cell">${esc(k)}</span><span class="dc-t" role="cell">${esc(typeText(p))}</span><span class="vs-num dc-r" role="cell">${esc(p.minimum != null || p.maximum != null ? `${p.minimum} – ${p.maximum}` : p.enum ? p.enum.join(', ') : p.maxLength ? '≤ ' + p.maxLength : '')}</span><span class="vs-num dc-d" role="cell">${esc('default' in p ? (typeof p.default === 'object' ? JSON.stringify(p.default) : String(p.default)) : '')}</span><span class="dc-w" role="cell">${esc(p.description || '')}</span><span class="dc-x" role="cell">${esc(p['x-example'] || '')}</span></div>`).join('') || '<p class="dnote">No field matches.</p>';
  const rec = ID.sc['x-recipes'] || []; $i('#d-rec').innerHTML = rec.length ? `<div class="vs-cap">Recipes</div>` + rec.map((r, i) => `<div class="drec"><b>${esc(r.name)}</b><span class="vs-num">${esc(Object.entries(r.value).map(([k, v]) => k + ' ' + JSON.stringify(v)).join(' · '))}</span><button class="vs-btn vs-btn--ghost vs-btn--sm" type="button" data-rec="${i}">Apply as preset</button></div>`).join('') : '';
  $i('#d-rec').onclick = e => { const b = e.target.closest('[data-rec]'); if (b) { const r = rec[+b.dataset.rec]; replaceDraft(Object.assign(jclone(ID.draft), jclone(r.value)), 'Recipe ' + r.name); toast('ok', `Recipe "${r.name}" loaded`, 'It fills the form. Apply stores it.'); } };
  if (ID.docRow) { const r = $i(`.dtr[data-doc-row="${CSS.escape(ID.docRow)}"]`); ID.docRow = null; if (r) { r.scrollIntoView({block: 'center'}); r.classList.remove('flash'); void r.offsetWidth; r.classList.add('flash'); } }
}
// ---------------------------------------------------------------- ASK AI tab
const AIKEYS = [['schema', 'Schema + field docs', 'every field, range and example'], ['task', 'Task wording', null]];
function paintAi() {
  const el = $i('#ip-ai'), d = ID.data, A = ID.ai, k = ID.section;
  A[k] = A[k] || {parts: ['schema', 'task', 'preamble:strict_json'], task: ''}; const s = A[k];
  const task = s.task || ID.sc['x-task'];
  if (el._for !== keyOf(ID.section, ID.ctx)) {
    el._for = keyOf(ID.section, ID.ctx);
    el.innerHTML = `<div class="vs-cap">Copy AI instructions <button type="button" class="ihelp" data-vs-info="Everything another AI needs to fill this section correctly: field docs, allowed values, examples and the task wording. Hidden preambles are added in front when you copy." data-doc="insp-ask" aria-label="About Ask AI"></button></div><p class="aiintro">Pick what to include, copy it into any AI chat, then paste its answer below. Nothing is sent from here.</p>
    <div class="aicards" id="ai-cards"></div><div class="aitask"><label class="vs-cap" for="ai-task">Task wording (use {video} and {beat})</label><textarea class="fin fta" id="ai-task" rows="2"></textarea></div>
    <div class="jact"><button class="vs-btn vs-btn--secondary" id="ai-copy" type="button">${xi('copy', 14)}<span>Copy instructions</span></button><button class="vs-btn vs-btn--secondary" id="ai-blank" type="button">${xi('braces', 14)}<span>Copy blank JSON template</span></button><span class="vs-num aitok" id="ai-tok"></span></div>
    <div class="vs-cap">Preview of what is copied</div><pre class="aiprev" id="ai-prev" aria-label="Preview of the copied text, without the hidden preamble"></pre>
    <details class="aipre" id="ai-pre"><summary>${xi('chevron', 14)}<span>Preamble variants (advanced)</span><button type="button" class="ihelp" data-vs-info="Short fixed instructions the app adds in front of what you copy. They are kept out of every normal screen and shown only here. Editing them arrives with the prompt builder." data-doc="insp-preambles" aria-label="About preamble variants"></button></summary><div id="ai-pre-b"></div></details>
    <div class="vs-cap">Paste an AI answer: changes it would make</div><textarea class="fin fta" id="ai-ans" rows="4" placeholder="Paste the AI answer (JSON)" aria-label="AI answer"></textarea><div id="ai-res"></div>`;
    VS.init(el);
    $i('#ai-task').addEventListener('input', e => { s.task = e.target.value; try { store.set('vs-ai-task-' + k, s.task); } catch (x) { /* none */ } schedPrev(); });
    $i('#ai-cards').addEventListener('change', e => { const c = e.target.closest('input[data-part]'); if (!c) return; const p = c.dataset.part; s.parts = c.checked ? s.parts.concat(p) : s.parts.filter(x => x !== p); schedPrev(); });
    $i('#ai-copy').onclick = () => copyAi(false); $i('#ai-blank').onclick = () => copyAi(true);
    $i('#ai-ans').addEventListener('input', () => answerChanged());
    $i('#ai-pre').addEventListener('toggle', () => { if ($i('#ai-pre').open) fillPreambles(); else $i('#ai-pre-b').innerHTML = ''; });
  }
  if (!s.task) { try { s.task = store.get('vs-ai-task-' + k) || ''; } catch (e) { /* none */ } }
  $i('#ai-task').value = s.task || ID.sc['x-task'] || ''; void task;
  $i('#ai-cards').innerHTML = [['schema', 'Schema + field docs', 'every field, range and example'], ['task', 'Task wording', 'what the AI should do, with your values for {video} and {beat}']].concat(d.preambles.map(p => ['preamble:' + p.id, 'Hidden preamble: ' + p.name, 'not shown in the app. ' + p.use])).map(([p, t, sub]) => `<label class="aicard${s.parts.includes(p) ? ' on' : ''}"><input type="checkbox" class="vs-sr" data-part="${p}" ${s.parts.includes(p) ? 'checked' : ''}><span class="vs-check__box" aria-hidden="true">${xi('check', 12)}</span><span><b>${esc(t)}</b><small>${esc(sub)}</small></span></label>`).join('');
  schedPrev();
}
let prevT = 0; function schedPrev() { clearTimeout(prevT); prevT = setTimeout(fetchAi, 120); }
async function fetchAi(copy, blank) {
  const s = ID.ai[ID.section]; const task = ($i('#ai-task') || {}).value || ''; const off = conn.state !== 'connected';
  const cp = $i('#ai-copy'), bl = $i('#ai-blank'); if (cp) { cp.disabled = off; cp.setAttribute('data-vs-tip', off ? 'The server is not reachable. It adds the hidden preamble.' : ''); }
  if (off) { const pv = $i('#ai-prev'); if (pv && !pv.textContent) pv.textContent = 'The server is not reachable. The preview needs it to count the hidden preamble.'; if (bl) bl.disabled = false; if (!copy) return null; return null; }
  try {
    const r = await act({op: 'insp_ai', section: ID.section, ctx: ID.ctx, parts: s.parts, task: task === ID.sc['x-task'] ? '' : task}); if (!r.ok) throw new Error(r.error);
    const pv = $i('#ai-prev'); if (pv) { pv.textContent = r.preview; $i('#ai-tok').textContent = `about ${r.tokens.toLocaleString()} tokens (estimate)`; } ID.lastAi = r; return r;
  } catch (e) { const pv = $i('#ai-prev'); if (pv) pv.textContent = 'Could not build the instructions: ' + e.message; return null; }
}
async function copyAi(blank) { if (blank) { const r = ID.lastAi || await fetchAi(); copyText(r ? r.blank : JSON.stringify({section: ID.section, name: '', data: vdefaults(ID.sc)}, null, 2), 'the blank JSON template'); return; } const r = await fetchAi(); if (r) copyText(r.text, 'the AI instructions'); }
function fillPreambles() { const b = $i('#ai-pre-b'); b.innerHTML = ID.data.preambles.map(p => `<div class="aipv"><div class="aipv-h"><b>${esc(p.name)}</b><span class="fkey vs-num">preamble:${esc(p.id)}</span></div><pre class="aipv-t">${esc(p.text)}</pre><small>${esc(p.use)}</small></div>`).join('') + '<p class="dnote">Default wording, not tested with real image or video tools yet.</p>'; }
function answerChanged() {
  const t = $i('#ai-ans').value.trim(), res = $i('#ai-res'); if (!t) { res.innerHTML = ''; ID.answer = null; return; }
  const r = jparse(t); if (!r.ok) { res.innerHTML = `<div class="jerr-r">${xi('flagged', 14)}<span>Line ${r.err.line}: ${esc(r.err.msg)}</span></div>`; ID.answer = null; return; }
  let v = r.value, nm = ''; if (v && typeof v === 'object' && 'data' in v && Object.keys(v).every(k => ['section', 'name', 'data'].includes(k))) { if (v.section && v.section !== ID.section) { res.innerHTML = `<div class="jerr-r">${xi('flagged', 14)}<span>This section is ${esc(ID.section)}; the answer is for '${esc(v.section)}'.</span></div>`; ID.answer = null; return; } nm = v.name || ''; v = v.data; }
  const errs = vcheck(ID.sc, v); if (errs.length) { res.innerHTML = errs.slice(0, 6).map(e => `<div class="jerr-r">${xi('flagged', 14)}<span>${esc(e.path ? e.path + ': ' : '')}${esc(e.msg)}</span></div>`).join(''); ID.answer = null; return; }
  const merged = vmerge(ID.sc, Object.assign({}, ID.draft, v)), df = vdiff(ID.draft, merged); ID.answer = {merged, name: nm};
  res.innerHTML = (df.length ? `<table class="dtable dd"><thead><tr><th>Setting</th><th>Now</th><th>AI answer</th></tr></thead><tbody>${df.map(x => `<tr><td class="vs-num dk">${esc(x.path)}</td><td class="vs-num">${esc(JSON.stringify(x.saved))}</td><td class="vs-num dn">${esc(JSON.stringify(x.now))}</td></tr>`).join('')}</tbody></table>` : '<p class="dnote">The answer changes nothing.</p>') + `<div class="jact"><button class="vs-btn vs-btn--secondary vs-btn--sm" id="ai-ap" type="button" ${df.length ? '' : 'disabled'}>Apply ${df.length} change${df.length === 1 ? '' : 's'}</button><button class="vs-btn vs-btn--ghost vs-btn--sm" id="ai-dc" type="button">Discard</button></div>`;
  $i('#ai-ap').onclick = () => { replaceDraft(ID.answer.merged, 'AI answer'); $i('#ai-ans').value = ''; res.innerHTML = ''; toast('ok', 'AI answer loaded into the form', 'Check it, then press Apply.'); }; $i('#ai-dc').onclick = () => { $i('#ai-ans').value = ''; res.innerHTML = ''; };
}
// ---------------------------------------------------------------- HISTORY tab (diff, versions, presets)
function paintHist() {
  const el = $i('#ip-hist'), d = ID.data, base = baseline(ID.scope), df = vdiff(base, ID.draft), showAll = ID.showAll;
  const rows = showAll ? fieldRows(ID.sc).filter(([, p]) => !(p.type === 'object' && p.properties)).map(([k]) => ({path: k, saved: getAt(base, k), now: getAt(ID.draft, k)})) : df;
  const hist = d.history.slice().reverse(), fmt = x => esc(typeof x === 'object' ? JSON.stringify(x) : String(x));
  el.innerHTML = `<div class="vs-cap" id="h-diff">Changes vs saved · ${df.length} <button type="button" class="ihelp" data-vs-info="Saved = what this ${ID.scope === 'default' ? 'channel default' : 'video'} has now. Now = what the form shows. Nothing is stored until you press Apply." data-doc="insp-history" aria-label="About the diff"></button></div>
   ${rows.length ? `<table class="dtable dd"><thead><tr><th>Setting</th><th>Saved</th><th>Now</th></tr></thead><tbody>${rows.map(x => `<tr><td class="vs-num dk">${esc(x.path)}</td><td class="vs-num">${fmt(x.saved)}</td><td class="vs-num${JSON.stringify(x.saved) !== JSON.stringify(x.now) ? ' dn' : ''}">${fmt(x.now)}</td></tr>`).join('')}</tbody></table>` : '<p class="dnote">No changes.</p>'}
   <p class="dnote">${showAll ? '' : `${fieldRows(ID.sc).filter(([, p]) => !(p.type === 'object' && p.properties)).length - df.length} unchanged settings hidden. `}<button type="button" class="hlink" id="h-all">${showAll ? 'Show changes only' : 'Show all'}</button></p>
   <div class="vs-cap">Versions <button type="button" class="ihelp" data-vs-info="The last 20 applied versions of this section for this video. Restore puts a version in the form; Apply makes it the saved value." data-doc="insp-history" aria-label="About versions"></button></div>
   <ul class="hlist"><li class="hrow"><span class="hi">${xi('edit', 14)}</span><span class="hn">Now ${df.length ? '(unsaved)' : '(saved)'}</span><span class="ht vs-num">${new Date().toTimeString().slice(0, 5)}</span></li>${hist.map((h, i) => `<li class="hrow"><span class="hi">${xi('clock', 14)}</span><span class="hn">${esc(h.label)}</span><span class="ht vs-num">${esc(h.t.slice(11, 16))} ${esc(h.t.slice(5, 10))}</span><button class="vs-btn vs-btn--ghost vs-btn--sm" data-restore="${hist.length - 1 - i}" type="button">Restore</button></li>`).join('')}</ul>
   <p class="dnote">History keeps the last 20 versions of this section for this video.</p>
   ${ID.sc['x-presets'] === false ? '' : `<div class="vs-cap">Presets (shared between videos) <button type="button" class="ihelp" data-vs-info="A preset is a named set of these values. It is shared by all your videos. Loading one fills the form; it is one undo step." data-doc="insp-presets" aria-label="About presets"></button></div>
   <ul class="hlist hp">${d.presets.map(p => `<li class="hrow hprow" data-pn="${esc(p.name)}"><span class="hi">${xi('star', 14)}</span><span class="hn"><b>${esc(p.name)}</b><small>${p.used ? 'used in ' + p.used + ' video' + (p.used === 1 ? '' : 's') : 'unused'}</small></span><button class="vs-btn vs-btn--ghost vs-btn--sm" data-pl="load" type="button">Load</button><button class="vs-btn vs-btn--ghost vs-btn--sm" data-pl="rename" type="button">Rename</button><button class="vs-btn vs-btn--ghost vs-btn--sm" data-pl="dup" type="button">Duplicate</button><button class="vs-btn vs-btn--ghost vs-btn--sm" data-pl="export" type="button">Export</button><button class="vs-ibtn vs-ibtn--sm" data-pl="del" type="button" aria-label="Delete preset ${esc(p.name)}">${xi('trash', 14)}</button></li>`).join('') || '<li class="dnote">No presets yet. Save the current values with Save as preset.</li>'}</ul>
   <div class="jact"><button class="vs-btn vs-btn--secondary vs-btn--sm" id="h-import" type="button">Import file</button><input type="file" id="h-file" accept="application/json,.json" hidden><span class="ichip" ${d.can_default && d.channel_default ? '' : 'hidden'}>A channel default exists</span>${d.can_default && d.channel_default ? '<button class="vs-btn vs-btn--ghost vs-btn--sm" id="h-clrdef" type="button">Remove the channel default</button>' : ''}</div>`}`;
  VS.init(el); const off = conn.state !== 'connected'; el.querySelectorAll('[data-pl],#h-import,#h-clrdef').forEach(b => { if (off) { b.disabled = true; b.setAttribute('data-vs-tip', 'The server is not reachable'); } });
  el.onclick = histClick;
  const f = $i('#h-file'); if (f) f.onchange = async () => { const file = f.files[0]; if (!file) return; const text = await file.text(); presetCall({action: 'import', text}, 'Preset imported'); f.value = ''; };
}
async function histClick(e) {
  if (e.target.closest('#h-all')) { ID.showAll = !ID.showAll; paintHist(); return; }
  const rs = e.target.closest('[data-restore]'); if (rs) { const h = ID.data.history[+rs.dataset.restore]; replaceDraft(h.value, 'Restore ' + h.label); toast('ok', 'Version restored into the form', 'Press Apply to make it the saved value.'); return; }
  if (e.target.closest('#h-import')) { $i('#h-file').click(); return; }
  if (e.target.closest('#h-clrdef')) { const r = await act({op: 'insp_default_clear', section: ID.section}); if (r.ok) { ID.data.channel_default = null; ID.data.overrides_default = false; paintHist(); paintStrip(); toast('ok', 'Channel default removed', 'New videos start from the built-in values again.'); } return; }
  const b = e.target.closest('[data-pl]'); if (!b) return; const row = b.closest('.hprow'), name = row.dataset.pn, pr = ID.data.presets.find(p => p.name === name); if (!pr) return;
  const a = b.dataset.pl;
  if (a === 'load') loadPreset(name);
  else if (a === 'export') { const blob = new Blob([JSON.stringify({section: ID.section, name, data: pr.value}, null, 2)], {type: 'application/json'}), u = URL.createObjectURL(blob), l = document.createElement('a'); l.href = u; l.download = `${ID.section}-${name.replace(/[^a-z0-9]+/gi, '_')}.json`; document.body.appendChild(l); l.click(); l.remove(); setTimeout(() => URL.revokeObjectURL(u), 500); toast('ok', 'Preset exported', 'A JSON file was saved by your browser.'); }
  else if (a === 'rename' || a === 'dup') {
    const nm = row.querySelector('.hn'); nm.innerHTML = `<input class="fin" value="${esc(name + (a === 'dup' ? ' copy' : ''))}" aria-label="New name" maxlength="60"><span class="dnote">Enter to save, Esc to cancel</span>`; const inp = nm.querySelector('input'); inp.focus(); inp.select();
    inp.onkeydown = async ev => { if (ev.key === 'Enter') { ev.preventDefault(); ev.stopPropagation(); await presetCall({action: a === 'dup' ? 'duplicate' : 'rename', name, new_name: inp.value}, a === 'dup' ? 'Preset duplicated' : 'Preset renamed'); } else if (ev.key === 'Escape') { ev.preventDefault(); ev.stopPropagation(); paintHist(); } };
  } else if (a === 'del') {
    const r = await presetCall({action: 'delete', name}, null); if (r && r.removed) { const rem = r.removed; const t = VS.toast({tone: 'info', title: `Preset "${rem.name}" deleted`, body: 'You can bring it back.', timeout: 8000}); const bt = document.createElement('button'); bt.className = 'vs-btn vs-btn--secondary vs-btn--sm'; bt.textContent = 'Undo'; bt.onclick = async () => { t.dismiss(); await presetCall({action: 'save', name: rem.name, value: rem.value}, 'Preset restored'); }; t.querySelector('div').appendChild(bt); }
  }
}
async function presetCall(a, okMsg) {
  try { const r = await act(Object.assign({op: 'insp_preset', section: ID.section}, a)); if (!r.ok) { toast('bad', 'Preset not changed', r.error); return null; } ID.data.presets = r.presets; if (okMsg) toast('ok', okMsg); paintHeader(); if (ID.tab === 'hist') paintHist(); return r; } catch (e) { toast('bad', 'Preset not changed', 'The app did not answer.'); Studio.fail && Studio.fail(); return null; }
}
function loadPreset(name) { const p = ID.data.presets.find(x => x.name === name); if (!p) return; replaceDraft(p.value, 'Preset ' + name); ID.presetName = name; toast('ok', `Preset "${name}" loaded`, 'It fills the form. Apply stores it.'); }
function presetDialog() {
  if (ID.state !== 'ready') return; const bad = allErrors().length; if (bad) { toast('info', 'Fix the errors first', 'A preset must be valid.'); return; }
  dialog(`<h3>Save as preset</h3><p>The preset is shared by all your videos.</p><div class="vs-field"><input class="vs-field__ctl" id="pn-in" placeholder=" " maxlength="60" autocomplete="off" data-autofocus value="${esc(ID.presetName || '')}"><label class="vs-field__label" for="pn-in">Preset name</label><i class="vs-field__line"></i></div><p class="fr-e" id="pn-e" role="alert" hidden></p><div class="vs-dialog__foot"><button class="vs-btn vs-btn--primary" data-r="save" type="button">Save preset</button><button class="vs-btn vs-btn--ghost" data-r="cancel" type="button">Cancel</button></div>`, null, 'Save as preset');
  const m = ID.dlg, d = m.querySelector('.vs-dialog'), save = async () => { const n = d.querySelector('#pn-in').value.trim(); if (!n) { const e = d.querySelector('#pn-e'); e.textContent = 'Give the preset a name.'; e.hidden = false; return; } VS.close(m); m._off && m._off(); const r = await presetCall({action: 'save', name: n, value: ID.draft}, `Preset "${n}" saved`); if (r) ID.presetName = n; };
  d.querySelectorAll('[data-r]').forEach(b => { b.onclick = () => { if (b.dataset.r === 'save') save(); else { VS.close(m); m._off && m._off(); } }; }); d.querySelector('#pn-in').onkeydown = e => { if (e.key === 'Enter') { e.preventDefault(); save(); } };
}
// ---------------------------------------------------------------- APPLY
async function apply(quiet) {
  const why = whyNoApply(); if (why) { toast('info', 'Cannot apply yet', why); return false; }
  const b = $i('#if-apply'); VS.busy(b, true); Studio.save && Studio.save('saving');
  try {
    const r = await act({op: 'insp_apply', section: ID.section, ctx: ID.ctx, scope: ID.scope, value: ID.draft, label: ID.presetName && !vdiff((ID.data.presets.find(p => p.name === ID.presetName) || {}).value || null, ID.draft).length ? 'Preset ' + ID.presetName : 'Applied', preset: ID.presetName && ID.scope === 'video' && !vdiff((ID.data.presets.find(p => p.name === ID.presetName) || {}).value || null, ID.draft).length ? ID.presetName : ''});
    Studio.ok && Studio.ok(); VS.busy(b, false);
    if (!r.ok) { Studio.save && Studio.save('error', () => apply()); toast('bad', 'Not applied', r.error); return false; }
    ID.cache = ID.cache || {}; ID.cache[keyOf(ID.section, ID.ctx)] = r; ID.data = r; ID.draft = jclone(r.scope === 'default' ? ID.draft : r.value); ID.undo = []; ID.redo = []; ID.jerr = null; ID.jraw = null; syncText(); Studio.save && Studio.save('ok');
    paintHeader(); ID.fieldCache = null; paintPanel(ID.tab); if (ID.mode === 'full') paintForm(); paintStrip(); paintFooter();
    toast('ok', `${ID.sc.title} applied`, ID.scope === 'default' ? 'New videos start from these values.' : (ID.sc['x-owner'] === 'Settings' || ID.sc['x-owner'] === 'Library' || ID.sc['x-owner'] === 'Styles') ? 'Saved for the whole studio.' : 'Saved in this video.'); document.dispatchEvent(new CustomEvent('studio:applied', {detail: {section: ID.section, value: r.value}})); if (/^style_/.test(ID.section)) document.dispatchEvent(new CustomEvent('studio:style-changed', {detail: {section: ID.section, id: ID.ctx.id}}));
    if (ID.scope === 'video') { try { refresh && refresh(true); const rb = document.getElementById('btn-reload'); rb && rb.click(); } catch (e) { /* page refresh is best effort */ } }
    setTimeout(() => { if (ID.open && (document.activeElement === document.body || !document.activeElement)) ID.el.focus(); }, 80);          // Apply disables its button: keep focus inside so Esc still closes the panel
    return true;
  } catch (e) { VS.busy(b, false); Studio.fail && Studio.fail(); Studio.save && Studio.save('error', () => apply()); toast('bad', 'Not applied', 'The app did not answer. Your edits are kept here.'); return false; }
}
// ---------------------------------------------------------------- keyboard
on(document, 'keydown', e => {
  if (!ID.open || e.defaultPrevented) return; const inInsp = ID.el.contains(e.target), modalOpen = !!document.querySelector('.vs-modal:not([hidden])'), mod = e.ctrlKey || e.metaKey;
  if (e.key === 'Escape' && !modalOpen && !document.querySelector('.vs-pop[data-open]') && inInsp) { e.preventDefault(); requestClose(); return; }
  if (modalOpen) return;
  if (e.altKey && e.key.toLowerCase() === 'r' && inInsp) { e.preventDefault(); resetAll(); return; }
  if (e.key === '/' && inInsp && !(e.target.matches && e.target.matches('input,textarea'))) { e.preventDefault(); setTab('docs', false); setTimeout(() => { const q = $i('#dq'); q && q.focus(); }, 30); return; }
  if (e.key === 'Tab' && inInsp) {                                                                                         // focus trap (drawer/full are modal-like; docked keeps the page reachable)
    if (ID.mode === 'dock') return; const f = [...ID.el.querySelectorAll('a[href],button:not([disabled]),input:not([disabled]):not([type=hidden]),textarea:not([disabled]),[tabindex]:not([tabindex="-1"])')].filter(x => x.offsetParent !== null && !x.closest('[hidden]')); if (!f.length) return;
    const a = document.activeElement, first = f[0], last = f[f.length - 1]; if (e.shiftKey && a === first) { e.preventDefault(); last.focus(); } else if (!e.shiftKey && a === last) { e.preventDefault(); first.focus(); }
  }
});
on(document, 'focusin', e => { if (!ID.open || ID.mode === 'dock' || !ID.el || ID.el.contains(e.target) || e.target.closest('.vs-layer,.vs-modal')) return; ID.el.focus(); });     // keeps focus inside a modal-like inspector
// Ctrl Enter / Ctrl S / Ctrl Z are taken in the CAPTURE phase on window: the page (Gradio) and the browser also use them and may stop them before a document listener runs
on(window, 'keydown', e => {
  if (!ID.open || !(e.ctrlKey || e.metaKey) || document.querySelector('.vs-modal:not([hidden])')) return; const k = e.key.toLowerCase(), inInsp = ID.el.contains(e.target);
  if (k === 'enter') { e.preventDefault(); e.stopPropagation(); apply(); }
  else if (k === 's') { e.preventDefault(); e.stopPropagation(); if (!$i('#if-preset').disabled) presetDialog(); }
  else if (k === 'z' && inInsp && !(e.target.matches && e.target.matches('textarea'))) { e.preventDefault(); e.stopPropagation(); e.shiftKey ? redo() : undo(); }
}, true);
// ---------------------------------------------------------------- docs reader (the (i) "Read docs" target) + openers
function md(src) {
  const out = []; let list = false; const inl = s => esc(s).replace(/`([^`]+)`/g, '<code>$1</code>').replace(/\*\*([^*]+)\*\*/g, '<b>$1</b>'); src.split('\n').forEach(l => {
    if (/^\s*-\s+/.test(l)) { if (!list) { out.push('<ul>'); list = true; } out.push('<li>' + inl(l.replace(/^\s*-\s+/, '')) + '</li>'); return; } if (list) { out.push('</ul>'); list = false; }
    if (/^##\s/.test(l)) out.push('<h3>' + inl(l.slice(3)) + '</h3>'); else if (/^#\s/.test(l)) out.push('<h2>' + inl(l.slice(2)) + '</h2>'); else if (l.trim()) out.push('<p>' + inl(l) + '</p>');
  }); if (list) out.push('</ul>'); return out.join('');
}
function openDoc(id) {
  if (!ID.el || !document.body.contains(ID.el)) buildShell();
  if (id.includes(':') && SCHEMAS[id.split(':')[0]]) { const [sec, path] = [id.split(':')[0], id.split(':').slice(1).join(':')]; ID.docRow = path; if (ID.open && ID.section === sec) { setTab('docs', true); paintDocs(); } else Studio.openInspector(sec, sec === 'beat' ? {} : {}, {tab: 'docs'}).then(() => setTimeout(() => { ID.docRow = path; paintDocs(); }, 250)); return; }
  const secOf = Object.keys(SCHEMAS).find(n => sectionDocId(n) === id), d = DOCS[id];
  if (!d && !secOf) { toast('info', 'No docs for this yet', id); return; }
  const m = $d('doc-reader'), text = d || { title: ID_title(secOf), body: SCHEMAS[secOf]['x-intro'] || '' };
  $d('dr-t').textContent = text.title || id; $d('dr-b').innerHTML = md(text.body || ''); const f = $d('dr-f'); f.innerHTML = ''; const sec = secOf || text.section;
  if (sec && SCHEMAS[sec]) { const b = document.createElement('button'); b.className = 'vs-btn vs-btn--secondary'; b.type = 'button'; b.textContent = `Open ${SCHEMAS[sec].title}`; b.onclick = () => { VS.close(m); Studio.openInspector(sec, {}, {tab: 'docs'}); }; f.appendChild(b); }
  VS.open(m, document.activeElement);
}
const ID_title = n => sectionTitle(n) + ' settings';
VS.onDoc = openDoc;
const SECTION_OF_STEP = {script: 'script', voice: 'voice', look: 'look', scenes: 'beat', subtitles: 'subtitle_style', render: 'render'};          // UX-04: look added (a Look inspector exists)
const NO_SECTION_WHY = {review: 'The Review step has no advanced settings yet', package: 'Coming later'};
function sectionAvail(section) { if (section === 'script' || section === 'app_prefs' || section === 'library' || /^style_/.test(section)) return conn.state !== 'connected' ? {ok: false, why: 'The server is not reachable'} : {ok: true}; const open = !!(window.Studio.state && Studio.state() && Studio.state().open); if (!open) return {ok: false, why: NEEDS_VIDEO_WHY}; if (conn.state !== 'connected') return {ok: false, why: 'The server is not reachable'}; return {ok: true}; }
function updateAdv() {
  const b = $d('adv'); if (!b) return; const pg = view.page !== 'video' && Studio.pages && Studio.pages[view.page] && Studio.pages[view.page].section ? Studio.pages[view.page].section() : null;          // a page with its own section (Styles: the selected style)
  const st = view.page === 'video' ? view.step : null, sec = pg ? pg.section : SECTION_OF_STEP[st], why = pg ? (sectionAvail(sec).ok ? '' : sectionAvail(sec).why) : view.page === 'styles' ? 'Choose a style first' : view.page !== 'video' ? 'Open a video step to see its advanced settings' : sec ? (sectionAvail(sec).ok ? '' : sectionAvail(sec).why) : NO_SECTION_WHY[st] || '';
  b.disabled = !!why; b.setAttribute('data-vs-tip', why || `Advanced settings: ${sectionTitle(sec)} (Alt .)`); const w = $d('adv-why'); if (w) w.textContent = why; b.dataset.section = sec || '';
}
Studio.openInspector = (section, ctx, opts) => openInspector(section, ctx, opts); Studio.updateAdv = updateAdv; Studio.inspector = ID;
Studio.sectionDocs = docsAsText; Studio.schemas = SCHEMAS;
function openFromAdv() { const b = $d('adv'); if (!b || b.disabled || !b.dataset.section) return; openInspector(b.dataset.section, /^style_/.test(b.dataset.section) ? (Studio.pages.styles.section() || {}).ctx || {} : b.dataset.section === 'beat' && window.Studio.scenesStep && Studio.scenesStep._cur && Studio.scenesStep._cur() ? {beat: Studio.scenesStep._cur()} : {}, {opener: b}); }
if ($d('adv')) { $d('adv').onclick = openFromAdv; }
on(document, 'keydown', e => { if (e.altKey && e.key === '.' && !e.ctrlKey && !e.metaKey) { e.preventDefault(); if (ID.open) { const t = $i('.itab[aria-selected=true]'); t && t.focus(); } else openFromAdv(); } });
Studio.addCommands('inspector', () => Object.keys(SCHEMAS).filter(n => !/^style_/.test(n)).map(n => { const a = sectionAvail(n); return {g: 'Open', label: `Open ${sectionTitle(n)} settings`, hint: 'Inspector', ok: a.ok, why: a.why, run: () => openInspector(n, {}, {opener: document.activeElement})}; }));
conn.on(() => { updateAdv(); if (ID.open) { paintFooter(); if (ID.tab === 'hist') paintHist(); if (ID.tab === 'ai') schedPrev(); } });
updateAdv();
