// ================================================================ Library page (IA v3 session 18; spec/library.md, mockup V3_22). Runs inside shell.js's scope (act, esc, xi, VS, Studio, conn, toast, $d).
// All data lives on the server (library.py: <shared>/library/). This file draws it and sends one `act` per action. Cards and Diagrams have no library yet: their chips say why.
(() => {
const KINDS = [['image', 'Pictures'], ['video', 'Clips'], ['gif', 'GIFs']], LATER = [['card', 'Cards', 'Cards arrive with the Card editor session'], ['diagram', 'Diagrams', 'Diagrams arrive with the Diagram editor session']];
const LIC_GLYPH = {'CC0': 'done', 'Public domain': 'done', 'CC BY': 'done', 'Own': 'done', 'AI-made': 'info', 'Other': 'warn'};
const PAGE_N = 50, base = () => ((window.gradio_config && window.gradio_config.root) || location.origin).replace(/\/$/, '');
const fileURL = p => p ? base() + '/gradio_api/file=' + p.split('/').map(encodeURIComponent).join('/') : '';
const mb = n => n >= 1048576 ? (n / 1048576).toFixed(1) + ' MB' : Math.max(1, Math.round(n / 1024)) + ' KB';
const L = {kind: 'image', q: '', licence: '', used: '', sort: 'newest', shown: PAGE_N, sel: null, data: null, state: 'loading', err: '', root: null, shared: ''};
const $ = (s, r) => (r || L.root).querySelector(s), $$ = (s, r) => [...(r || L.root).querySelectorAll(s)];
const sel = (id, label, opts, val) => `<div class="vs-select" data-vs="select" id="${id}" data-placeholder="${esc(label)}"><span class="vs-select__label">${esc(label)}</span><button class="vs-select__btn" type="button"><span class="vs-select__val"></span><span class="vs-select__chev" data-vs-icon="chevron"></span></button><div class="vs-list">${opts.map(([v, t]) => `<div role="option" data-value="${esc(v)}" data-label="${esc(t)}"${v === val ? ' data-selected' : ''}>${esc(t)}</div>`).join('')}</div></div>`;
const licChip = it => it.licence === 'Other' ? `<span class="chp warn lic">${xi('warn', 12)}<span>Other · unverified licence</span></span>` : `<span class="chp ok lic">${xi(LIC_GLYPH[it.licence], 12)}<span>${esc(it.licence)}</span></span>`;

function html() {
  return `<div class="lbs" id="lbs"><section class="lbm" aria-label="Library"><div class="lbh"><div><div class="vs-cap">Global · Library ${VS.infoBtn('Pictures, clips and GIFs you can reuse in any video. Every file keeps its source, licence and credit.', 'library-page')}</div><h1>Library</h1></div><div class="fx"></div>
    <div class="vs-field sq"><input class="vs-field__ctl" id="lb-q" placeholder=" " type="search" autocomplete="off" aria-label="Search the library" data-vs-tip="Press / to search"><label class="vs-field__label" for="lb-q">Search the library</label><i class="vs-field__line"></i></div>
    <button class="vs-btn vs-btn--primary" id="lb-add" type="button">${xi('plus', 14)}<span>Add files</span></button></div>
    <div class="lbf" id="lb-f"></div><div class="col" id="lb-col" tabindex="-1"></div><div class="ft2" id="lb-ft"></div></section>
    <aside class="lbd col" id="lb-d" aria-label="Details"></aside></div>`;
}
function wire(layer) {
  L.root = layer; L.sel = L.sel || null;
  $('#lb-add').onclick = () => addDialog();
  $('#lb-q').value = L.q; $('#lb-q').oninput = e => { L.q = e.target.value; L.shown = PAGE_N; clearTimeout(L.qt); L.qt = setTimeout(load, 180); };
  layer.onkeydown = onKey;
  const drop = e => { if (e.dataTransfer && [...e.dataTransfer.types].includes('Files')) { e.preventDefault(); } };
  layer.ondragover = drop; layer.ondrop = e => { if (e.dataTransfer && e.dataTransfer.files[0]) { e.preventDefault(); addDialog(e.dataTransfer.files[0]); } };
  paintFilters(); paintList(); paintDetail(); load();
}
async function load() {
  L.state = L.data ? 'ready' : 'loading'; paintList();
  try {
    const r = await act({op: 'lib_list', kind: L.kind, q: L.q, licence: L.licence, used: L.used, sort: L.sort});
    if (!r.ok) { L.state = 'error'; L.err = r.error || 'The library could not be read.'; } else { L.data = r; L.state = 'ready'; if (L.sel && !r.rows.find(x => x.id === L.sel)) L.sel = null; if (!L.sel && r.rows[0]) L.sel = r.rows[0].id; }
  } catch (e) { if (!L.data) { L.state = 'error'; L.err = 'The app did not answer. The library needs the server.'; } else L.state = 'ready'; }
  paintFilters(); paintList(); paintDetail();
}
function paintFilters() {
  const f = $('#lb-f'); if (!f) return; const c = (L.data && L.data.counts) || {};
  f.innerHTML = KINDS.map(([k, t]) => `<button class="kc" type="button" data-kind="${k}" aria-pressed="${L.kind === k}">${t} <b>${c[k] == null ? '–' : c[k]}</b></button>`).join('') + LATER.map(([k, t, why]) => `<button class="kc" type="button" disabled data-vs-tip="${esc(why)}" aria-label="${t}: ${esc(why)}">${t} <b>0</b></button>`).join('')
    + `<span class="fx"></span>` + sel('lb-lic', 'Licence', [['', 'Licence: all'], ...((L.data && L.data.licences) || []).map(x => [x, x])], L.licence) + sel('lb-used', 'Used in', [['', 'Used in: any'], ['yes', 'Used in a video'], ['no', 'Not used yet']], L.used) + sel('lb-sort', 'Sort', [['newest', 'Sort: newest'], ['name', 'Sort: name'], ['used', 'Sort: most used']], L.sort);
  $$('.kc[data-kind]').forEach(b => b.onclick = () => { L.kind = b.dataset.kind; L.shown = PAGE_N; L.sel = null; load(); });
  [['lb-lic', 'licence'], ['lb-used', 'used'], ['lb-sort', 'sort']].forEach(([id, k]) => { const e = $('#' + id); e.addEventListener('vs:change', ev => { L[k] = ev.detail.value; L.shown = PAGE_N; load(); }); });
}
function row(it) {
  const sub = [it.source, it.licence === 'Other' ? null : it.licence, it.kind_label === 'Pictures' ? null : it.kind_label].filter(Boolean).join(' · ');
  return `<li class="lbr" tabindex="${L.sel === it.id ? 0 : -1}" data-id="${it.id}" aria-current="${L.sel === it.id}"><img class="th" alt="" loading="lazy" src="${fileURL(L.shared + it.poster)}" onerror="this.style.visibility='hidden'">
    <div><div class="nm">${esc(it.name)}</div><div class="sub">${esc(sub)}</div></div>${licChip(it)}<span class="chp use" data-vs-tip="${esc(it.used_text || 'Not used in any video')}">Used in ${it.used_n}</span>
    <button class="vs-btn vs-btn--ghost vs-btn--sm" type="button" data-use="${it.id}" ${canUse() ? '' : `disabled data-vs-tip="${esc(whyNoUse())}"`}>Use in…</button></li>`;
}
const canUse = () => !!(Studio.state() && Studio.state().open), whyNoUse = () => 'Open a video first: the file is copied into that video';
function paintList() {
  const col = $('#lb-col'), ft = $('#lb-ft'); if (!col) return;
  { const add = $('#lb-add'); if (add && add.dataset.dmg && L.state !== 'error') { add.disabled = false; delete add.dataset.dmg; add.removeAttribute('data-vs-tip'); add.removeAttribute('aria-describedby'); } }
  if (L.state === 'loading') { VS.skeleton(col, 5); ft.textContent = ''; return; }
  if (L.state === 'error') { const dmg = /damaged/.test(L.err), add = $('#lb-add'); if (add && dmg) { add.disabled = true; add.dataset.dmg = '1'; add.setAttribute('data-vs-tip', 'The library index is damaged: repair it first'); add.setAttribute('aria-describedby', 'lb-dmg'); } $$('#lb-f .kc[data-kind], #lb-f .vs-select__btn').forEach(b2 => { b2.disabled = dmg; if (dmg) b2.setAttribute('data-vs-tip', 'The library index is damaged'); }); col.innerHTML = `<div class="err">${xi('warn', 16)}<span>${esc(L.err)}</span><button class="vs-btn vs-btn--secondary vs-btn--sm" id="lb-retry" type="button">Retry</button></div>${/damaged/.test(L.err) ? '<p class="why" id="lb-dmg">Adding and filtering are off until the index is repaired.</p>' : ''}`; $('#lb-retry').onclick = load; ft.textContent = ''; return; }
  const d = L.data, rows = d.rows.slice(0, L.shown), kindName = (KINDS.find(k => k[0] === L.kind) || [0, ''])[1];
  if (!d.rows.length) {
    const none = d.counts[L.kind] === 0 && !L.q && !L.licence && !L.used;
    col.innerHTML = none ? `<div class="empty"><h2>No ${kindName.toLowerCase()} yet</h2><p>The Library keeps files you want to reuse, with their source, licence and credit, so the next video does not start from nothing. Add a file and say where it comes from.</p><button class="vs-btn vs-btn--secondary" id="lb-add2" type="button">Add files</button></div>`
      : `<div class="empty"><h2>Nothing matches</h2><p>Change the search or the filters.</p><button class="vs-btn vs-btn--secondary" id="lb-clr" type="button">Clear filters</button></div>`;
    const a = $('#lb-add2'); if (a) a.onclick = () => addDialog(); const c = $('#lb-clr'); if (c) c.onclick = () => { L.q = ''; L.licence = ''; L.used = ''; $('#lb-q').value = ''; load(); };
    ft.textContent = '';
  } else {
    L.shared = d.shared_prefix || '';
    col.innerHTML = `<ul class="lbl" role="list" aria-label="${kindName}">${rows.map(row).join('')}</ul>`;
    ft.innerHTML = `<span>Showing ${rows.length} of ${d.rows.length} ${kindName.toLowerCase()}</span>${d.rows.length > rows.length ? '<button class="vs-btn vs-btn--secondary vs-btn--sm" id="lb-more" type="button">Show more</button>' : ''}`;
    const m = $('#lb-more'); if (m) m.onclick = () => { L.shown += PAGE_N; paintList(); };
    $$('.lbr').forEach(li => { li.onclick = e => { if (e.target.closest('[data-use]')) return; pick(li.dataset.id); }; li.ondblclick = () => { const b = $('#lbd-use'); b && !b.disabled && b.click(); }; });
    $$('[data-use]').forEach(b => b.onclick = e => { e.stopPropagation(); pick(b.dataset.use); useDialog(b.dataset.use); });
  }
}
function pick(id) { L.sel = id; $$('.lbr').forEach(li => { const on = li.dataset.id === id; li.setAttribute('aria-current', on); li.tabIndex = on ? 0 : -1; }); paintDetail(); }
const item = id => L.data && L.data.rows.find(x => x.id === id);
function paintDetail() {
  const d = $('#lb-d'); if (!d) return; const it = L.sel && item(L.sel);
  if (!it) { d.innerHTML = `<div class="vs-cap">Details</div><p class="note">${L.state === 'ready' ? 'Choose a file to see its source, licence and where it is used.' : ''}</p>${settingsBtn()}`; wireSettings(); return; }
  const credit = it.credit_required ? esc(it.credit) : 'none required', can = canUse();
  d.innerHTML = `<div class="vs-cap">${esc(it.name)}</div><div class="ph"><img alt="Preview of ${esc(it.name)}" src="${fileURL(L.shared + it.poster)}" onerror="this.style.visibility='hidden'"></div>
    <dl class="kv"><dt>Source</dt><dd>${esc(it.source)}</dd><dt>Licence</dt><dd>${licChip(it)} ${VS.infoBtn('CC0 and Public domain need no credit. CC BY needs author, title and link. Other is a licence you wrote yourself and is shown as unverified until you check it.', 'library-licence')}</dd>
      <dt>Credit</dt><dd>${credit}</dd><dt>Used in</dt><dd>${it.used_n ? esc(it.used_text) : 'No video yet'}</dd><dt>Size</dt><dd class="mono">${it.w && it.h ? it.w + ' x ' + it.h + ' · ' : ''}${it.duration ? Math.round(it.duration) + ' s · ' : ''}${mb(it.size)}</dd></dl>
    <div class="btns"><button class="vs-btn vs-btn--secondary fx" id="lbd-use" type="button" ${can ? '' : `disabled aria-describedby="lbd-why" data-vs-tip="${esc(whyNoUse())}"`}>Use in a beat…</button>
      <button class="vs-btn vs-btn--secondary" type="button" disabled data-vs-tip="The GIF studio arrives in a later session" aria-label="GIF: the GIF studio arrives in a later session">GIF</button></div>${can ? '' : `<p class="why" id="lbd-why">${whyNoUse()}</p>`}
    <div class="btns"><button class="vs-btn vs-btn--ghost vs-btn--sm" id="lbd-edit" type="button">Edit licence</button><button class="vs-btn vs-btn--ghost vs-btn--sm" id="lbd-del" type="button">Delete…</button></div>
    ${settingsBtn()}<p class="note">Deleting asks for confirmation and warns when the file is used in a video. Licence and credit travel with the file into every Package.</p>`;
  $('#lbd-use').onclick = () => useDialog(it.id); $('#lbd-edit').onclick = () => addDialog(null, it); $('#lbd-del').onclick = () => delDialog(it); wireSettings();
}
const settingsBtn = () => `<div class="btns"><button class="vs-btn vs-btn--secondary vs-btn--sm" id="lbd-set" type="button">${xi('sliders', 13)}<span>Library settings (inspector)</span></button></div>`;
function wireSettings() { const b = $('#lbd-set'); if (b) b.onclick = () => Studio.openInspector('library', {}, {opener: b}); }
// ---- keyboard: Up/Down move, Enter opens the detail, U use in a beat, / search
function onKey(e) {
  if (e.defaultPrevented || e.ctrlKey || e.metaKey || e.altKey) return; const t = e.target, typing = t.matches && t.matches('input,textarea,[contenteditable]');
  if (typing || document.querySelector('.vs-modal:not([hidden])')) return;
  const rows = $$('.lbr'); if (!rows.length) return; const i = rows.findIndex(r => r.dataset.id === L.sel);
  if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { e.preventDefault(); const n = rows[Math.max(0, Math.min(rows.length - 1, i + (e.key === 'ArrowDown' ? 1 : -1)))]; pick(n.dataset.id); n.focus(); n.scrollIntoView({block: 'nearest'}); }
  else if (e.key === 'Enter' && t.closest('.lbr')) { e.preventDefault(); const b = $('#lbd-use') || $('#lbd-set'); b.focus(); }
  else if (e.key.toLowerCase() === 'u' && L.sel && canUse()) { e.preventDefault(); useDialog(L.sel); }
}
document.addEventListener('keydown', e => { if (e.key !== '/' || e.defaultPrevented || e.ctrlKey || e.metaKey || e.altKey || !L.root || !document.body.contains(L.root) || Studio.view().page !== 'library') return; const t = e.target; if (t.matches && t.matches('input,textarea,[contenteditable]')) return; if (document.querySelector('.vs-modal:not([hidden]), #insp[data-open]')) return; e.preventDefault(); const q = document.getElementById('lb-q'); if (q) q.focus(); });      // / focuses the search from anywhere on the page
// ---- dialogs
function modal(inner, label) {
  let m = document.getElementById('lb-modal'); if (m) m.remove();
  m = document.createElement('div'); m.className = 'vs-modal'; m.id = 'lb-modal'; m.hidden = true; m.innerHTML = `<div class="vs-scrim"></div><div class="vs-dialog lbdlg" role="dialog" aria-label="${esc(label)}">${inner}</div>`; document.body.appendChild(m); VS.init(m); return m;
}
const openM = (m, opener) => VS.open(m, opener || document.activeElement), closeM = m => VS.close(m);
function useDialog(id) {
  const it = item(id); if (!it) return; const op = document.activeElement;
  const m = modal(`<h3>Use in a beat</h3><p>${esc(it.name)} is copied into the open video and set on the beat you choose.</p><div class="bl" id="ub-l" role="radiogroup" aria-label="Beats"><div class="vs-skel" style="height:30px"></div></div><div class="msg" id="ub-e" role="alert" hidden></div>
    <div class="vs-dialog__foot"><button class="vs-btn vs-btn--ghost" type="button" data-x>Cancel</button><button class="vs-btn vs-btn--primary" id="ub-go" type="button" disabled aria-describedby="ub-why">Use in this beat</button></div><p class="why" id="ub-why">Choose a beat first.</p>`, 'Use in a beat');
  openM(m, op); m.querySelector('[data-x]').onclick = () => closeM(m);
  act({op: 'lib_beats'}).then(r => {
    const l = m.querySelector('#ub-l'); if (!r.ok || !r.beats.length) { l.innerHTML = `<p>${r.ok ? 'The open video has no beats yet. Write the script first.' : esc(r.error)}</p>`; return; }
    l.innerHTML = r.beats.map(b => `<label class="vs-radio"><input type="radio" name="ub" value="${b.id}"><span class="vs-radio__dot"></span><span><b>Beat ${b.id}</b>${esc(b.text)}</span></label>`).join('');
    l.onchange = () => { m.querySelector('#ub-go').disabled = false; m.querySelector('#ub-why').hidden = true; };
  }).catch(() => { m.querySelector('#ub-l').innerHTML = '<p>The app did not answer.</p>'; });
  m.querySelector('#ub-go').onclick = async () => {
    const b = m.querySelector('#ub-go'), v = m.querySelector('input[name=ub]:checked'); if (!v) return; VS.busy(b, true);
    try { const r = await act({op: 'lib_use', id, beat: +v.value}); VS.busy(b, false); if (!r.ok) { const e = m.querySelector('#ub-e'); e.hidden = false; e.textContent = r.error; return; } closeM(m); toast('ok', `Added to beat ${v.value}`, it.name); load(); }
    catch (e) { VS.busy(b, false); const x = m.querySelector('#ub-e'); x.hidden = false; x.textContent = 'The app did not answer. Try again.'; }
  };
}
function delDialog(it) {
  const used = it.used_n > 0, op = document.activeElement;
  const m = modal(`<h3>Delete ${esc(it.name)}?</h3><p>${used ? `This file is used in ${esc(it.used_text)}. Deleting it from the Library does not remove it from those videos: they keep their own copy. The Library entry, its licence and credit are gone.` : 'The file and its licence record are removed from the Library. This cannot be undone.'}</p><div class="msg" id="dl-e" role="alert" hidden></div>
    <div class="vs-dialog__foot"><button class="vs-btn vs-btn--ghost" type="button" data-x data-autofocus>Keep it</button><button class="vs-btn vs-btn--secondary" id="dl-go" type="button">${used ? 'Delete anyway' : 'Delete'}</button></div>`, 'Delete file');
  openM(m, op); m.querySelector('[data-x]').onclick = () => closeM(m);
  m.querySelector('#dl-go').onclick = async () => { const b = m.querySelector('#dl-go'); VS.busy(b, true); Studio.save && Studio.save('saving'); try { const r = await act({op: 'lib_delete', id: it.id, confirm: true}); VS.busy(b, false); if (!r.ok) { const e = m.querySelector('#dl-e'); e.hidden = false; e.textContent = r.error; Studio.save && Studio.save('error', null, r.error); return; } Studio.save && Studio.save('ok'); closeM(m); L.sel = null; Studio.toast({kind: 'ok', title: 'Deleted from the Library', text: it.name, action: {label: 'Undo', fn: async () => { try { const u = await act({op: 'lib_undo', id: it.id}); if (!u.ok) { toast('bad', 'Could not undo', u.error); return; } L.sel = it.id; toast('ok', 'Restored', it.name); load(); } catch (e) { toast('bad', 'Could not undo', 'The app did not answer.'); } }}}); load(); } catch (e) { VS.busy(b, false); const x = m.querySelector('#dl-e'); x.hidden = false; x.textContent = 'The app did not answer. Try again.'; } };
}
// Add files / Edit licence: one form. file given -> upload then check duplicates; edit -> fields of an existing item.
const dropHtml = msg => `<div class="drop" id="ad-drop"><p style="margin:0">${esc(msg || 'Drop a picture, GIF or clip here (up to 500 MB)')}</p><button class="vs-btn vs-btn--secondary" id="ad-pick" type="button">Choose a file</button><input type="file" id="ad-file" hidden accept="image/png,image/jpeg,image/webp,image/gif,video/*"></div>`;
function addDialog(file, edit) {
  const op = document.activeElement, st = (L.data && L.data.settings) || {allowed_licences: [], default_licence: ''}, lics = (L.data && L.data.licences || []).filter(x => st.allowed_licences.includes(x));
  const F = {licence: edit ? edit.licence : st.default_licence || '', source: edit ? edit.source : '', author: edit ? edit.author : '', title: edit ? edit.title : '', source_url: edit ? edit.source_url : '', licence_note: edit ? edit.licence_note : '', ai_tool: edit ? edit.ai_tool : '', name: edit ? edit.name : ''};
  let up = null, dup = null, file0 = file || null;
  const fld = (k, label, ph) => `<div class="vs-field"><input class="vs-field__ctl" data-f="${k}" placeholder=" " value="${esc(F[k])}" autocomplete="off"><label class="vs-field__label">${label}</label><i class="vs-field__line"></i></div>`;
  const m = modal(`<h3>${edit ? 'Edit licence' : 'Add files'} ${VS.infoBtn('Source and licence are required. CC BY needs author, title and link. Other needs a licence note and stays marked unverified. CC BY-SA is never accepted.', 'library-licence')}</h3>
    <div id="ad-top">${edit ? '' : dropHtml()}</div><p class="why fwhy" id="ad-w-top" hidden></p>
    <div class="fld" id="ad-form" ${edit ? '' : 'hidden'}>${fld('name', 'Name')}${sel('ad-lic', 'Licence', [['', 'Choose a licence'], ...lics.map(x => [x, x])], F.licence)}<p class="why fwhy" id="ad-w-lic" hidden></p>${fld('source', 'Source (where it comes from)')}<p class="why fwhy" id="ad-w-source" hidden></p><div id="ad-cc" hidden>${fld('author', 'Author')}${fld('title', 'Title')}${fld('source_url', 'Source link (https://…)')}<p class="why fwhy" id="ad-w-cc" hidden></p></div>
      <div id="ad-ot" hidden>${fld('licence_note', 'Licence note (why you may use it)')}<p class="why fwhy" id="ad-w-ot" hidden></p></div><div id="ad-ai" hidden>${sel('ad-tool', 'Made with', [['', 'Choose the tool'], ['ai_chatgpt', 'ChatGPT'], ['ai_flow', 'Flow']], F.ai_tool)}<p class="why fwhy" id="ad-w-ai" hidden></p></div></div>
    <div class="msg" id="ad-e" role="alert" hidden></div>
    <div class="vs-dialog__foot"><button class="vs-btn vs-btn--ghost" type="button" data-x>Cancel</button><button class="vs-btn vs-btn--primary" id="ad-go" type="button" disabled>${edit ? 'Save' : 'Add to Library'}</button></div>`, edit ? 'Edit licence' : 'Add files');
  openM(m, op); const q = s => m.querySelector(s); q('[data-x]').onclick = () => closeM(m);
  const problem = () => {                                                  // -> [text, field it belongs to] ('' when the form is complete)
    if (!edit && !(up && up.path)) return [up && up.busy ? 'Uploading the file…' : 'Choose a file first.', 'top'];
    if (!F.licence) return ['Choose a licence. A file with an unknown licence cannot be added.', 'lic']; if (!F.source.trim()) return ['Say where the file comes from (Source).', 'source'];
    if (F.licence === 'CC BY') { const miss = [['author', 'author'], ['title', 'title'], ['source_url', 'source link']].filter(([k]) => !F[k].trim()).map(x => x[1]); if (miss.length) return ['CC BY needs ' + miss.join(', ') + '.', 'cc']; if (!/^https?:\/\//i.test(F.source_url.trim())) return ['The source link must start with http:// or https://.', 'cc']; }
    if (F.licence === 'Other' && !F.licence_note.trim()) return ['Other needs a licence note: say why you may use this file.', 'ot'];
    if (F.licence === 'AI-made' && !F.ai_tool) return ['Say which tool made it.', 'ai']; return ['', ''];
  };
  const sync = () => { q('#ad-cc').hidden = F.licence !== 'CC BY'; q('#ad-ot').hidden = F.licence !== 'Other'; q('#ad-ai').hidden = F.licence !== 'AI-made'; const [p, where] = problem(), b = q('#ad-go'); b.disabled = !!p;
    m.querySelectorAll('.fwhy').forEach(w => { const on = !!p && w.id === 'ad-w-' + where; w.hidden = !on; w.textContent = on ? p : ''; });          // the reason sits under the field it is about; the button points at it
    if (p) b.setAttribute('aria-describedby', 'ad-w-' + where); else b.removeAttribute('aria-describedby'); };
  m.querySelectorAll('[data-f]').forEach(i => i.oninput = () => { F[i.dataset.f] = i.value; sync(); });
  q('#ad-lic').addEventListener('vs:change', e => { F.licence = e.detail.value; sync(); }); q('#ad-tool').addEventListener('vs:change', e => { F.ai_tool = e.detail.value; sync(); });
  const showErr = (t, retry) => { const e = q('#ad-e'); e.hidden = !t; e.innerHTML = t ? `${esc(t)} ${retry && !edit ? '<button class="vs-btn vs-btn--ghost vs-btn--sm" id="ad-retry" type="button">Try again</button>' : ''}` : ''; const r = q('#ad-retry'); if (r) r.onclick = () => { showErr(''); if (file0) start(file0); }; };
  const wireDrop = () => { const pickf = q('#ad-file'); q('#ad-pick').onclick = () => pickf.click(); pickf.onchange = () => { if (pickf.files[0]) start(pickf.files[0]); };
    const dz = q('#ad-drop'); dz.ondragover = e => { e.preventDefault(); dz.classList.add('over'); }; dz.ondragleave = () => dz.classList.remove('over'); dz.ondrop = e => { e.preventDefault(); e.stopPropagation(); dz.classList.remove('over'); if (e.dataTransfer.files[0]) start(e.dataTransfer.files[0]); }; };
  async function start(f) {
    file0 = f; showErr(''); const top = q('#ad-top');
    if (f.size === 0 || f.size > 500 * 1048576) { up = null; top.innerHTML = dropHtml('Choose a different file'); wireDrop(); showErr(f.size === 0 ? `${f.name} is empty (0 bytes). Choose another file.` : `${f.name} is ${mb(f.size)}; the limit is 500 MB. Choose another file.`); sync(); return; }
    up = {busy: true};
    top.innerHTML = `<div class="upl" role="status"><span id="up-n">Uploading ${esc(f.name)} (${mb(f.size)})</span><div class="vs-progress" role="progressbar" aria-label="Upload" aria-valuemin="0" aria-valuemax="100" aria-valuenow="0"><i class="vs-progress__fill" style="--p:0"></i></div><span id="up-p">0%</span></div>`; sync();
    try {
      const path = await new Promise((res, rej) => { const x = new XMLHttpRequest(), fd = new FormData(); fd.append('files', f); x.open('POST', base() + '/gradio_api/upload'); x.upload.onprogress = e => { if (e.lengthComputable) { const p = e.loaded / e.total, bar = top.querySelector('.vs-progress'); if (bar) { bar.setAttribute('aria-valuenow', Math.round(p * 100)); bar.firstElementChild.style.setProperty('--p', p); } const t = top.querySelector('#up-p'); if (t) t.textContent = Math.round(p * 100) + '%'; } };
        x.onload = () => x.status < 300 ? res(JSON.parse(x.responseText)[0]) : rej(Object.assign(new Error(x.status === 413 ? 'the server refused the file as too large' : 'upload failed (' + x.status + ')'), {retry: x.status >= 500})); x.onerror = () => rej(Object.assign(new Error('the connection dropped'), {retry: true})); x.send(fd); });
      let r; try { r = await act({op: 'lib_check', path}); } catch (e2) { throw Object.assign(new Error('the app did not answer'), {retry: true}); } if (!r.ok) throw new Error(r.error || 'the file was refused');
      up = {path, name: f.name}; dup = r.duplicate;
      top.innerHTML = `<div class="upl"><span>${xi('done', 14)} ${esc(f.name)} · ${mb(f.size)}</span></div>${dup ? `<div class="dup" role="status">${xi('warn', 14)}<span>The same file is already in the Library as <b>${esc(dup.name)}</b> (${esc(dup.licence)}). Adding it again makes a second copy.</span><button class="vs-btn vs-btn--secondary vs-btn--sm" id="ad-useex" type="button">Use existing</button></div>` : ''}`;
      if (!F.name) { F.name = f.name.replace(/\.[^.]+$/, ''); const n = q('[data-f=name]'); if (n) n.value = F.name; }
      q('#ad-form').hidden = false; const ue = q('#ad-useex'); if (ue) ue.onclick = () => { closeM(m); L.sel = dup.id; L.kind = dup.kind; L.licence = ''; L.used = ''; L.q = ''; $('#lb-q').value = ''; load(); toast('ok', 'Showing the existing file', dup.name); };
    } catch (e) { up = null; q('#ad-top').innerHTML = dropHtml('Choose a different file'); wireDrop(); showErr(`Could not add ${f.name}: ${(e && e.message) || 'the file was refused'}`.replace(/\.*$/, '.'), !!(e && e.retry)); }
    sync();
  }
  if (!edit) { wireDrop();
    if (file0) start(file0); }
  q('#ad-go').onclick = async () => {
    const b = q('#ad-go'); VS.busy(b, true); showErr(''); Studio.save && Studio.save('saving');
    try { const fields = {licence: F.licence, source: F.source, author: F.author, title: F.title, source_url: F.source_url, licence_note: F.licence_note, ai_tool: F.ai_tool, name: F.name};
      const r = edit ? await act({op: 'lib_update', id: edit.id, fields}) : await act({op: 'lib_add', path: up.path, name: up.name, fields}); VS.busy(b, false);
      if (!r.ok) { showErr(r.error); Studio.save && Studio.save('error', null, r.error); return; } Studio.save && Studio.save('ok'); closeM(m); toast('ok', edit ? 'Licence saved' : 'Added to the Library', r.item.name); if (!edit) { L.kind = r.item.kind; L.sel = r.item.id; } load(); }
    catch (e) { VS.busy(b, false); showErr('The app did not answer.'); Studio.save && Studio.save('error', null, 'the server is not reachable'); }
  };
  sync();
}
Studio.pages = Studio.pages || {}; Studio.pages.library = {html, wire, refresh: () => { if (L.root && document.body.contains(L.root) && Studio.view().page === 'library') load(); }};
Studio.libraryState = L;
document.addEventListener('studio:conn', () => { if (conn.state === 'connected') Studio.pages.library.refresh(); });
Studio.addCommands && Studio.addCommands('library', () => [{g: 'Open', label: 'Add files to the Library', hint: 'Library', ok: conn.state === 'connected', why: 'The server is not reachable', run: () => { Studio.go('library'); setTimeout(() => $('#lb-add') && $('#lb-add').click(), 120); }}]);
})();
