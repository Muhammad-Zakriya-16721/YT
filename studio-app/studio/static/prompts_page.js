// Scenes - Prompt builder (IA v3, build session 9). A sub page of the Scenes step: the frame shows it when the view is {step:'scenes', sub:'prompts'} (shell.js asks Studio.promptsPage.html() and calls .wire(layer)).
// State and every decision live on the server (prompts_api.py). R13: the hidden instructions are never in this DOM: the preview carries their LINE COUNT, the clipboard text (brief, copy all, export) comes from the server and goes straight to the clipboard.
(window.__off = window.__off || {})['prompts'] && window.__off['prompts'].forEach(f => f());
const __mine = window.__off['prompts'] = [];
const on = (t, ev, fn, o) => { t.addEventListener(ev, fn, o); __mine.push(() => t.removeEventListener(ev, fn, o)); };
const Studio = window.Studio = window.Studio || {}, VS = window.VS;
const U = () => Studio.ui;
const esc = s => String(s == null ? '' : s).replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
const info = (t, d) => VS.infoBtn(t, d).replace('<button ', '<button data-vs-offline-ok ');
const online = () => !(Studio.conn && Studio.conn.state !== 'connected');
const NEEDS = 'Needs the server', SEARCH_HOLD = 'Search comes later';
const plural = (n, a, b) => `${n} ${n === 1 ? a : (b || a + 's')}`;
const toast = (kind, title, text, o) => Studio.toast && Studio.toast(Object.assign({kind, title, text: text || ''}, o || {}));
const TOOLNAME = {image: 'Image AI', video: 'Video AI'};
let S = null, R = null, cur = 0, ptool = 'image', opt = {variant: 'image', scope: 'missing', size: 10, list: ''}, plan = null, planErr = '', copiedParts = new Set(), askPart = 0, chk = null, chkKey = '', decisions = {}, applied = null, pvCache = {}, busyN = 0, polling = false, planT = 0, pvSeq = 0;
const $ = (s, r) => (r || R.root).querySelector(s), $$ = (s, r) => [...(r || R.root).querySelectorAll(s)];
const alive = () => !!(R && R.root.isConnected);
const onPage = () => !!(Studio.view && Studio.view().sub === 'prompts');

async function call(a) {
  try {
    const r = await Promise.race([(window.Studio && Studio.guard ? Studio.guard('prompts', x => server.act(x), a) : server.act(a)), new Promise((_, rej) => setTimeout(() => rej(new Error('timeout')), 30000))]);
    if (!r || typeof r !== 'object') throw new Error('not delivered');
    Studio.ok && Studio.ok('prompts'); return r;
  } catch (e) { Studio.fail && Studio.fail('prompts'); return {ok: false, error: 'The server did not answer. Nothing was changed.', offline: true}; }
}
const why = t => String(t || '').replace(/^Not saved:\s*/i, '').split('. ')[0].slice(0, 80);
const save = async a => { busyN++; Studio.save && Studio.save('saving'); const r = await call(a); busyN--; if (r.ok === false) Studio.save && Studio.save('error', () => save(a), why(r.error)); else Studio.save && Studio.save('saved'); return r; };

function ensureIcons() {
  const I = U() && U().ICON; if (!I) return;
  const add = {copy: '<rect x="8.5" y="8.5" width="10" height="11" rx="2"/><path d="M15.5 8.5V6.5a2 2 0 0 0-2-2h-7a2 2 0 0 0-2 2v8a2 2 0 0 0 2 2h2"/>', arrow: '<path d="M5 12h14M13 6l6 6-6 6"/>', spark: '<path d="M12 4.5l1.8 5.2 5.2 1.8-5.2 1.8L12 18.5l-1.8-5.2L5 11.5l5.2-1.8z"/>',
    stale: '<path d="M19 12a7 7 0 1 1-2.2-5.1M19 5v4h-4"/>', undo: '<path d="M9 7L5 11l4 4M5 11h8a5 5 0 0 1 0 10h-2"/>', paste: '<rect x="6" y="5.5" width="12" height="14" rx="2"/><path d="M9.5 5.5v-1h5v1M9 11h6M9 14.5h4"/>',
    download: '<path d="M12 4.5v10M7.5 10.5L12 15l4.5-4.5M5 19h14"/>', ready: '<circle cx="12" cy="12" r="8.5"/><path d="M8.5 12.2l2.4 2.4 4.6-4.9"/>', need: '<circle cx="12" cy="12" r="8.5" stroke-dasharray="2.6 3"/>', note: '<path d="M12 4.5l8 14H4z"/><path d="M12 10v4M12 16.4v.1"/>', block: '<circle cx="12" cy="12" r="8.5"/><path d="M9 9l6 6M15 9l-6 6"/>', edit: '<path d="M5 19l1-4L16.5 4.5l3 3L9 18z"/>', skip: '<path d="M6 12h12M14 8l4 4-4 4"/>'};
  Object.keys(add).forEach(k => { if (!I[k]) I[k] = add[k]; });
}
const dis = (id, label, whyT, ic, cls) => `<button class="vs-btn ${cls || 'vs-btn--secondary'} vs-btn--sm" id="${id}" type="button" disabled data-vs-tip="${esc(whyT)}" aria-describedby="pb-why">${ic ? U().xi(ic, 14) : ''}<span>${label}</span></button>`;
const seg = (id, label, opts, val, o) => `<div class="vs-seg pb-seg" data-vs="seg" role="radiogroup" aria-label="${esc(label)}" id="${id}"><i class="vs-seg__thumb"></i>${opts.map(([v, l]) => `<button class="vs-seg__opt" type="button" role="radio" data-value="${esc(v)}" aria-checked="${String(v) === String(val)}"${o && o.dis && o.dis[v] ? ` disabled data-vs-tip="${esc(o.dis[v])}"` : ''}>${esc(l)}</button>`).join('')}</div>`;
const sel = (id, label, opts, val) => `<div class="vs-select pb-sel" data-vs="select" id="${id}" data-placeholder="Choose" aria-labelledby="${id}-l"><span class="vs-sr" id="${id}-l">${esc(label)}</span><span class="vs-select__label">${esc(label)}</span><button class="vs-select__btn" type="button"><span class="vs-select__val"></span><span class="vs-select__chev" data-vs-icon="chevron"></span></button><div class="vs-list">${opts.map(([v, l]) => `<div role="option" data-value="${esc(v)}"${String(v) === String(val) ? ' data-selected' : ''} data-label="${esc(l)}">${esc(l)}</div>`).join('')}</div></div>`;
const hex = c => /^#[0-9a-fA-F]{3,8}$/.test(c) ? c : '#888';

// ------------------------------------------------------------------ layout
function html() {
  ensureIcons();
  return `<div class="pb" id="pb" data-loading="1">
  <main class="pb-main col" id="pb-main" aria-label="Prompt builder"><div class="pb-in">
    <div class="vs-cap pb-eyeb">Scenes · Prompt builder</div>
    <h1 class="pb-h1" id="pb-h1" tabindex="-1">Prompts for your picture and video AI</h1>
    <p class="pb-lede">The look comes from the Look step. This page only controls how each tool's prompt is built. Hidden instructions are added for you and copied with every prompt.</p>
    <p class="pb-why vs-sr" id="pb-why">This control is unavailable right now. Its tooltip says why.</p>
    <div id="pb-look"><div class="vs-skel" style="height:86px"></div></div>
    <section class="pb-sec" aria-labelledby="pb-tplh"><h2 class="vs-cap" id="pb-tplh">Per-tool templates${info('One row per AI tool. The template is what the prompt is made of; the hidden instructions are added by the app and copied with every prompt, but never shown on this page. Change them in the Inspector (the button on the right). Search is on hold.', 'prompts-templates')}</h2><div id="pb-tpl"></div></section>
    <section class="pb-sec" aria-labelledby="pb-cph"><h2 class="vs-cap" id="pb-cph">Copy and paste${info('Copy all numbered copies one text for every beat that still needs media. The task brief is a text for a chat AI (ChatGPT, Claude and others) that asks it to write all prompts for you and answer in JSON. Pasting its answer is checked first and nothing is stored until you apply it.', 'prompts-builder')}</h2>
      <div class="pb-tool"><span class="pb-lab" id="pb-toolh">Copy for</span>${'<span id="pb-toolw"></span>'}</div><div class="pb-btns" id="pb-btns"></div><p class="pb-note" id="pb-copynote">Pasted JSON is checked: one entry per beat, no beat missing, length limit, tool named. Errors point at the beat.</p></section>
    <section class="pb-sec pb-guide" aria-labelledby="pb-gh"><h2 class="vs-cap" id="pb-gh">Ask a chat AI to write them${info('Three steps. 1: copy the brief (long videos come in parts, because chat AIs cut long answers). 2: paste its JSON answer here and test it. 3: apply the prompts that passed. Each paste adds to what you already applied; nothing is replaced unless you choose Replace.', 'prompts-paste')}</h2>
      <ol class="pb-steps" id="pb-steps"><li id="pb-s1"></li><li id="pb-s2"></li><li id="pb-s3"></li></ol></section>
  </div></main>
  <aside class="pb-side col" id="pb-side" aria-label="Preview of what is copied"></aside></div>`;
}

// ------------------------------------------------------------------ look card + templates
function lookHtml() {
  const l = S.look;
  if (!l) return `<div class="pb-look is-none"><span class="pb-sw is-empty" aria-hidden="true"></span><div class="pb-look__t"><span class="vs-cap">Look for this video</span><b>No look chosen yet</b><span class="pb-faint">Every prompt includes the look, so choose one first.</span></div><button class="vs-btn vs-btn--primary vs-btn--sm pb-lookbtn" type="button" data-a="go-look" data-vs-offline-ok>Choose in Look step${U().xi('arrow', 14)}</button></div>`;
  return `<div class="pb-look"><span class="pb-sw" role="img" aria-label="Palette: ${esc(l.palette.length)} colours">${l.palette.slice(0, 6).map(c => `<i style="background:${hex(c)}"></i>`).join('') || '<i></i>'}</span><div class="pb-look__t"><span class="vs-cap">Look for this video</span><b>${esc(l.name)}</b><span class="pb-faint" title="${esc(l.description)}">${esc([l.medium, l.description].filter(Boolean).join(' · '))}</span></div><button class="vs-btn vs-btn--secondary vs-btn--sm pb-lookbtn" type="button" data-a="go-look" data-vs-offline-ok>Change in Look step${U().xi('arrow', 14)}</button></div>`;
}
function tplHtml() {
  const rows = S.templates.map(t => `<tr><th scope="row">${esc(t.label)}</th><td>${esc(t.shape)}</td><td><span class="pb-hid" data-vs-tip="Added when you copy. Read it in the Inspector, Advanced.">hidden</span> <span class="pb-cell">${plural(t.hidden_lines, 'line')} · ${t.from === 'look' ? 'this look\'s own' : 'default'}</span></td><td>${esc(t.output)}</td></tr>`).join('');
  return `<div class="pb-tbl" role="region" aria-label="Templates per tool" tabindex="-1"><table class="pb-table"><thead><tr><th scope="col">Tool</th><th scope="col">Template</th><th scope="col">Hidden preamble</th><th scope="col">Output</th></tr></thead><tbody>${rows}
    <tr class="is-off" aria-disabled="true" data-vs-tip="${SEARCH_HOLD}: search is on hold, nothing here runs"><th scope="row">Search</th><td>keywords from the beat, licence filter</td><td><span class="pb-hid">hidden</span> <span class="pb-cell">comes later</span></td><td>candidates</td></tr></tbody></table></div>`;
}
const noPrompt = (tool) => (S ? S.beats.filter(b => b.need && !b.own.includes(tool) && !b.copied.includes(tool)).length : 0);

// ------------------------------------------------------------------ copy buttons
function btnsHtml() {
  const n = S.need, ch = !!S.look, tl = S.tool;
  const all = ch && n ? `<button class="vs-btn vs-btn--primary" id="pb-all" type="button" data-a="copy-all" data-need-server>${U().xi('copy', 15)}<span>Copy all ${n} missing prompts, numbered</span><kbd>C</kbd></button>` : dis('pb-all', n ? `Copy all ${n} missing prompts, numbered` : 'Copy all missing prompts, numbered', !ch ? 'Choose a look in the Look step first: it is part of every prompt' : 'Every beat already has media or a card', 'copy', 'vs-btn--secondary').replace('vs-btn--sm', '');
  const br = ch && plan && plan.parts.length ? `<button class="vs-btn vs-btn--secondary" id="pb-brief" type="button" data-a="brief" data-need-server>${U().xi('spark', 15)}<span>Copy the AI task brief for a chat AI</span><kbd>T</kbd></button>` : dis('pb-brief', 'Copy the AI task brief for a chat AI', !ch ? 'Choose a look in the Look step first: the brief is built from it' : (planErr || 'There are no beats to write prompts for'), 'spark').replace('vs-btn--sm', '');
  return `${all}${br}<button class="vs-btn vs-btn--secondary" id="pb-pastebtn" type="button" data-a="open-paste">${U().xi('paste', 15)}<span>Paste prompts from another AI</span><kbd>P</kbd></button>`;
}
function toolHtml() { return seg('pb-tooltabs', 'Tool for Copy all', [['image', 'Image AI'], ['video', 'Video AI']], S.tool, {}); }

// ------------------------------------------------------------------ the three steps
const stepG = (st, word) => `<span class="pb-g pb-g--${st}" role="img" aria-label="${word}">${U().xi(st === 'done' ? 'ready' : st === 'now' ? 'spark' : 'need', 16)}</span>`;
const partLabel = (k) => { const p = plan.parts[k]; return `Part ${k + 1} of ${plan.parts.length} · beats ${p[0]}${p.length > 1 ? '–' + p[p.length - 1] : ''}`; };
function s1Html() {
  const done = copiedParts.size > 0, parts = plan && plan.parts || [];
  const chips = planErr ? `<p class="pb-err" role="status">${esc(planErr)}</p>` : `<div class="pb-parts" role="group" aria-label="Parts of the brief">${parts.map((p, k) => `<button class="pb-part${copiedParts.has(k) ? ' is-done' : ''}" type="button" data-part="${k}" data-need-server aria-label="Copy ${esc(partLabel(k))}${copiedParts.has(k) ? ' (copied)' : ''}">${copiedParts.has(k) ? U().xi('ready', 13) : U().xi('copy', 13)}<span>${esc(partLabel(k))}</span></button>`).join('')}</div>`;
  return `<div class="pb-sh">${stepG(done ? 'done' : 'now', done ? 'Done' : 'Next')}<b>1 · Copy the brief</b><span class="pb-faint">${plan && !planErr ? plural(plan.parts.reduce((a, p) => a + p.length, 0), 'beat') + ' · ' + plural(parts.length, 'part') : ''}</span></div>
  <div class="pb-opts"><label class="pb-ol"><span class="pb-lab">Tool</span>${seg('pb-var', 'Which AI the prompts are for', [['image', 'Image'], ['video', 'Video'], ['both', 'Both']], opt.variant)}</label>
   <label class="pb-ol"><span class="pb-lab">Beats</span>${seg('pb-scope', 'Which beats', [['missing', 'Missing'], ['all', 'All'], ['list', 'A list']], opt.scope)}</label>
   <label class="pb-ol"><span class="pb-lab">Per part</span>${seg('pb-size', 'Beats per part', [['5', '5'], ['10', '10'], ['15', '15'], ['0', 'All']], String(opt.size))}</label>
   ${opt.scope === 'list' ? `<label class="pb-ol pb-ol--list"><span class="pb-lab">Beat numbers</span><input class="pb-in2" id="pb-list" type="text" value="${esc(opt.list)}" placeholder="3, 5-8, 12" maxlength="80" aria-label="Beat numbers, like 3, 5-8, 12" autocomplete="off"></label>` : ''}</div>${chips}`;
}
function s2Html() {
  const parts = plan && plan.parts || [], ready = !!chk && !chk.fatal;
  const opts = [...parts.map((p, k) => [String(k), partLabel(k)]), ['-1', 'Any beats: do not check completeness']];
  return `<div class="pb-sh">${stepG(ready ? 'done' : copiedParts.size ? 'now' : 'wait', ready ? 'Done' : copiedParts.size ? 'Next' : 'Waiting')}<b>2 · Paste the answer and test it</b></div>
  <div class="pb-ans">${sel('pb-ask', 'This answer is for', opts, String(askPart))}</div>
  <textarea class="pb-ta" id="pb-ta" rows="6" spellcheck="false" aria-label="Answer of the chat AI, JSON" aria-describedby="pb-tae" placeholder='Paste the JSON the chat AI gave you, for example {"prompts":[{"beat":3,"tool":"image","prompt":"…"}]}. Text around it is ignored.' data-need-server></textarea>
  <p class="pb-err" id="pb-tae" role="alert" hidden></p>
  <div class="pb-row"><button class="vs-btn vs-btn--secondary vs-btn--sm" id="pb-clip" type="button" data-a="clip" data-need-server>${U().xi('paste', 14)}<span>Paste from clipboard</span></button><button class="vs-btn vs-btn--secondary vs-btn--sm" id="pb-test" type="button" data-a="test" data-need-server>${U().xi('ready', 14)}<span>Test paste</span><kbd>Ctrl Enter</kbd></button><span class="pb-faint" id="pb-cnt" aria-live="polite"></span></div>`;
}
const CHIP = {new: ['New', 'ready'], replace: ['Replaces yours', 'note'], skip: ['Skipped', 'skip'], error: ['Error', 'block']};
function s3Html() {
  if (applied) return `<div class="pb-sh">${stepG('done', 'Done')}<b>3 · Apply</b></div><div class="pb-done" role="status"><b>Applied ${plural(applied.applied, 'prompt')}.</b> ${applied.kept ? plural(applied.kept, 'beat') + ' kept your own prompt. ' : ''}${applied.skipped ? plural(applied.skipped, 'beat') + ' skipped. ' : ''}${applied.errors ? plural(applied.errors, 'entry', 'entries') + ' with errors left out. ' : ''}${applied.undo && applied.undo.length ? '<button class="vs-btn vs-btn--ghost vs-btn--sm" id="pb-undo" type="button" data-a="undo" data-need-server>' + U().xi('undo', 14) + '<span>Undo</span></button>' : ''}<span class="pb-faint">Paste the next part's answer to add more.</span></div>`;
  if (!chk) return `<div class="pb-sh">${stepG('wait', 'Waiting')}<b>3 · Apply</b></div><p class="pb-faint pb-p3">After the test you see one row per beat here: new, replaces your own prompt, skipped or error. Nothing is stored before you apply.</p>`;
  if (chk.fatal) return `<div class="pb-sh">${stepG('wait', 'Waiting')}<b>3 · Apply</b></div><p class="pb-err" role="alert">${esc(chk.fatal)}</p>`;
  const c = chk.counts, nok = c.new + c.replace;
  const rows = chk.rows.slice().sort((a, b) => (a.beat || 999) - (b.beat || 999) || (a.tool || '').localeCompare(b.tool || '')).map(r => {
    const [w, ic] = CHIP[r.status], key = `${r.beat}:${r.tool}`;
    const dec = r.status === 'replace' ? seg('pb-d-' + r.beat + '-' + r.tool, `Beat ${r.beat} ${r.tool}: keep or replace`, [['keep', 'Keep'], ['replace', 'Replace']], decisions[key] || 'keep') : '';
    const notes = [...r.errors, ...r.warns].map(x => `<span class="pb-n${r.errors.includes(x) ? ' is-err' : ''}">${esc(x)}</span>`).join('') || (r.status === 'skip' ? `<span class="pb-n">${esc(r.reason || 'skipped by the AI')}</span>` : '');
    return `<tr class="pb-r pb-r--${r.status}" data-key="${esc(key)}"><td class="pb-c1">${r.beat == null ? '?' : r.beat}</td><td>${esc(r.tool || '?')}</td><td><span class="pb-chip pb-chip--${r.status}">${U().xi(ic, 12)}<span>${w}</span></span></td><td class="pb-pt" title="${esc(r.prompt)}">${esc(r.prompt.slice(0, 110))}${r.prompt.length > 110 ? '…' : ''}</td><td class="pb-c1">${r.chars || ''}</td><td><div class="pb-nt">${dec}${notes}</div></td></tr>`;
  }).join('');
  const sum = [c.new && `${c.new} new`, c.replace && `${c.replace} would replace your own`, c.skip && `${c.skip} skipped`, c.error && `${c.error} with errors`].filter(Boolean).join(' · ');
  const act = c.error ? `<button class="vs-btn vs-btn--secondary vs-btn--sm pb-apply" id="pb-apv" type="button" data-a="apply-valid" data-need-server ${nok ? '' : 'disabled data-vs-tip="No entry is valid yet"'}>Apply the ${nok} valid ${nok === 1 ? 'one' : 'ones'}</button><span class="pb-faint">Nothing is applied while an entry has an error, unless you choose this.</span>` : `<button class="vs-btn vs-btn--secondary vs-btn--sm pb-apply" id="pb-apa" type="button" data-a="apply" data-need-server ${nok ? '' : 'disabled data-vs-tip="Nothing new to apply"'}>${U().xi('ready', 14)}<span>Apply ${plural(nok, 'prompt')}</span><kbd>Ctrl Enter</kbd></button>`;
  return `<div class="pb-sh">${stepG(c.error ? 'now' : 'now', 'Next')}<b>3 · Apply</b><span class="pb-faint" aria-live="polite">${esc(sum)}</span></div>${chk.look_warn ? `<p class="pb-warn" role="status">${U().xi('note', 14)}<span>${esc(chk.look_warn)}</span></p>` : ''}
  <div class="pb-tbl pb-res" role="region" aria-label="Result of the test, one row per entry"><table class="pb-table pb-table--res"><colgroup><col class="c-b"><col class="c-t"><col class="c-r"><col><col class="c-n"><col></colgroup><thead><tr><th scope="col">Beat</th><th scope="col">Tool</th><th scope="col">Result</th><th scope="col">Prompt</th><th scope="col">Chars</th><th scope="col">Notes</th></tr></thead><tbody>${rows}</tbody></table></div>
  <div class="pb-row">${act}</div>`;
}
function drawSteps(which) {
  const m = {s1: s1Html, s2: s2Html, s3: s3Html};
  (which || ['s1', 's2', 's3']).forEach(k => { const el = $('#pb-' + k); if (!el) return; if (k === 's1' && el.dataset.h === m[k]()) return; if (k === 's1') el.dataset.h = m[k](); if (k === 's2' && $('#pb-ta')) { const ta = $('#pb-ta'), st = [ta.value, ta.selectionStart]; el.innerHTML = m[k](); const n = $('#pb-ta'); n.value = st[0]; try { n.setSelectionRange(st[1], st[1]); } catch (e) { /* none */ } } else el.innerHTML = m[k](); VS.init(el); });
  wireSteps(); applyOnline(); countTa();
}
function countTa() { const ta = $('#pb-ta'), c = $('#pb-cnt'); if (ta && c) c.textContent = ta.value ? plural(ta.value.length, 'character') : ''; }

// ------------------------------------------------------------------ preview (right column)
function sideHtml() {
  const opts = S.beats.map(b => [String(b.beat), `Beat ${b.beat} · ${b.text}`]);
  return `<div class="pb-side__in"><div class="pb-sh0"><span class="vs-cap">What is copied for beat <span id="pb-pn">${cur}</span> (preview)${info('Exactly what the Copy prompt button of the Scenes page puts on the clipboard for this beat, without the hidden instructions. The hatched block stands for them: it shows only how many lines are added, never the words.', 'prompts-preview')}</span></div>
  <div class="pb-pickrow"><div class="pb-pick" id="pb-pickw">${sel('pb-beatsel', 'Beat', opts, String(cur))}</div><button class="vs-ibtn" id="pb-prev" type="button" aria-label="Previous beat (K)" data-vs-tip="Previous beat (K)">${U().xi('arrow', 16)}</button><button class="vs-ibtn" id="pb-next" type="button" aria-label="Next beat (J)" data-vs-tip="Next beat (J)">${U().xi('arrow', 16)}</button></div>
  ${seg('pb-pvtool', 'Tool', [['image', 'Image AI'], ['video', 'Video AI']], ptool, {})}
  <div class="pb-pv" id="pb-pv" role="region" aria-label="Preview, visible part" aria-live="polite"><div class="vs-skel" style="height:90px"></div></div><p class="pb-cc" id="pb-cc"></p>
  <p class="pb-note">The hidden instructions are never shown here. The copy button includes them; to read or edit them open the Inspector.</p>
  <div class="pb-side__btns"><button class="vs-btn vs-btn--secondary vs-btn--sm" id="pb-insp" type="button" data-vs-offline-ok>${U().xi('sliders', 14)}<span>Edit templates and preambles (inspector)</span></button>
  <button class="vs-btn vs-btn--ghost vs-btn--sm" id="pb-exp" type="button" data-a="export" data-need-server data-vs-tip="One Markdown text with every beat's prompt (the built ones include their hidden instructions)">${U().xi('download', 14)}<span>Export all prompts (with hidden instructions)</span></button></div></div>`;
}
async function drawPreview() {
  const box = $('#pb-pv'); if (!box) return; const my = ++pvSeq, key = `${cur}|${ptool}|${S.sig}`;
  let r = pvCache[key];
  if (!r) { r = await call({op: 'preview', beat: cur, tool: ptool}); if (!alive() || my !== pvSeq) return; if (r.ok !== false) { pvCache = {}; pvCache[key] = r; } }
  if (r.ok === false) { box.innerHTML = `<p class="pb-err">${esc(r.error)}</p>`; return; }
  let h = '';
  if (r.override) h = `<div class="pb-seg2"><span class="pb-tg">[your own prompt${r.override_stale ? ' · script changed since' : ''}]</span> ${esc(r.override)}</div><p class="pb-faint">Nothing hidden is added to your own prompt.</p>`;
  else if (!r.chosen) h = `<p class="pb-faint">No look chosen yet. <button class="pb-link" type="button" data-a="go-look" data-vs-offline-ok>Choose one in the Look step</button>: it is part of every prompt.</p>`;
  else {
    h = r.hidden_lines ? `<div class="pb-hatch" role="img" aria-label="Hidden instructions, ${r.hidden_lines} lines, copied with the prompt">hidden instructions, ${plural(r.hidden_lines, 'line')}, copied with the prompt</div>` : '';
    h += r.segments.map(s => `<div class="pb-seg2"><span class="pb-tg">[${esc(s.kind === 'look' ? 'look: ' + (r.look || '') : s.kind === 'beat' ? 'beat' : s.kind)}]</span> ${esc(s.text)}</div>`).join('');
  }
  box.innerHTML = h; const cc = $('#pb-cc'); if (cc) cc.textContent = r.chars ? `${r.chars.toLocaleString()} characters when copied.` : '';
  box.dataset.beat = cur; box.dataset.tool = ptool;
}

// ------------------------------------------------------------------ data + drawing
function drawAll() {
  R.root.removeAttribute('data-loading'); R.root.dataset.fresh = '1'; setTimeout(() => { if (R && R.root) delete R.root.dataset.fresh; }, 700);
  drawTop(); drawSteps(); const sd = $('#pb-side'); sd.innerHTML = sideHtml(); VS.init(sd); wireSide(); drawPreview(); applyOnline(); Studio.refreshFoot && Studio.refreshFoot();
}
const setHtml = (el, h) => { if (!el || el.dataset.h === h) return false; el.dataset.h = h; el.innerHTML = h; return true; };          // no redraw (no flicker, no lost focus) when nothing changed
function drawTop() {
  setHtml($('#pb-look'), lookHtml()); setHtml($('#pb-tpl'), tplHtml()); setHtml($('#pb-btns'), btnsHtml());
  const tw0 = $('#pb-toolw'); if (setHtml(tw0, toolHtml())) { VS.init(tw0); tw0.querySelector('#pb-tooltabs').addEventListener('vs:change', async e => { if (e.detail.value === S.tool) return; S.tool = e.detail.value; await call({op: 'prefs', tool: S.tool}); if (!alive()) return; drawTop(); Studio.refreshFoot && Studio.refreshFoot(); }); }
  applyOnline();
}
async function refresh(force) {
  const r = await call({op: 'state', sig: force ? '' : S && S.sig, force: !!force}); if (!alive()) return;
  if (r.same) return;
  if (r.ok === false || !r.beats) { if (!S) { $('#pb-look').innerHTML = `<p class="pb-err" role="alert">${esc(r.error || 'The page could not be loaded.')}</p>`; } return; }
  const first = !S; S = r; pvCache = {};
  if (first) { cur = (S.prefs.beat && S.beats.some(b => b.beat === S.prefs.beat)) ? S.prefs.beat : (S.beats[0] || {}).beat || 0; ptool = S.tool; Object.assign(opt, {variant: S.prefs.variant, scope: S.prefs.scope, size: S.prefs.size, list: S.prefs.list}); await doPlan(); if (!alive()) return; drawAll(); return; }
  if (!S.beats.some(b => b.beat === cur)) cur = (S.beats[0] || {}).beat || 0;
  drawTop(); drawSteps(['s1']); const sd = $('#pb-side'); const open = document.activeElement && sd.contains(document.activeElement); if (!open) { sd.innerHTML = sideHtml(); VS.init(sd); wireSide(); } drawPreview(); applyOnline(); Studio.refreshFoot && Studio.refreshFoot();
}
async function doPlan() {
  const r = await call({op: 'plan', variant: opt.variant, scope: opt.scope, size: opt.size, list: opt.list}); if (!alive()) return;
  if (r.ok === false) { plan = null; planErr = r.error || ''; } else { plan = {parts: r.parts, tools: r.tools}; planErr = ''; }
  copiedParts = new Set([...copiedParts].filter(k => plan && k < plan.parts.length)); if (askPart >= (plan ? plan.parts.length : 0)) askPart = 0;
}
async function poll() { if (!alive() || polling || document.hidden || !S || busyN || !online()) return; polling = true; try { await refresh(false); } finally { polling = false; } }
function applyOnline() { if (!alive()) return; $$('[data-need-server]').forEach(x => { if (!online()) { if (x.getAttribute('data-vs-tip') !== NEEDS) x.dataset.wasTip = x.getAttribute('data-vs-tip') || ''; x.disabled = true; x.setAttribute('data-vs-tip', NEEDS); x.setAttribute('aria-describedby', 'pb-why'); } else if (x.getAttribute('data-vs-tip') === NEEDS) { x.disabled = false; x.setAttribute('data-vs-tip', x.dataset.wasTip || ''); if (!x.dataset.wasTip) x.removeAttribute('data-vs-tip'); x.removeAttribute('aria-describedby'); } }); const ta = $('#pb-ta'); if (ta) ta.disabled = !online(); }

// ------------------------------------------------------------------ actions
function flash(btn, label) { if (!btn) return; const sp = btn.querySelector('span'), was = sp.textContent; btn.classList.add('is-done'); sp.textContent = label; setTimeout(() => { if (btn.isConnected) { btn.classList.remove('is-done'); sp.textContent = was; } }, 1500); }
const clip = p => (Studio.clipCopy ? Studio.clipCopy(p) : p.then(async r => { try { await navigator.clipboard.writeText(r.text); return r; } catch (e) { return {ok: false, error: 'The browser did not allow copying.'}; } }));
async function copyAll() {
  if (!online()) { toast('warn', 'Not connected', NEEDS); return; } if (!S.look) { toast('info', 'Choose a look first', 'The look is part of every prompt.', {action: {label: 'Open the Look step', fn: () => Studio.go('video', 'look')}, key: 'pb-nolook'}); return; }
  const bt = $('#pb-all'); if (!bt || bt.disabled) return; bt.setAttribute('aria-busy', 'true'); const r = await clip(call({op: 'copy_missing', tool: S.tool})); bt.removeAttribute('aria-busy'); if (!alive()) return;
  if (!r || r.ok === false) { toast('error', 'Not copied', (r && r.error) || 'The prompts could not be copied.', {key: 'pb-copied'}); return; }
  flash(bt, 'Copied'); toast('ok', `Copied ${plural(r.n, 'prompt')}`, `${TOOLNAME[S.tool]}, numbered, in beat order.${r.overrides ? ' ' + plural(r.overrides, 'beat') + ' use your own prompt.' : ''}`, {key: 'pb-copied'}); refresh(true);
}
async function copyBrief(k) {
  if (!online()) { toast('warn', 'Not connected', NEEDS); return; } if (!S.look) { toast('info', 'Choose a look first', 'The brief is built from the look.', {action: {label: 'Open the Look step', fn: () => Studio.go('video', 'look')}, key: 'pb-nolook'}); return; }
  if (k == null) { const nx = plan && plan.parts.findIndex((_, i) => !copiedParts.has(i)); k = nx >= 0 ? nx : 0; }
  if (!plan || !plan.parts.length) { toast('info', 'No beats to write', planErr || 'There are no beats to write prompts for.'); return; }
  const bt = $('#pb-brief'); if (bt) bt.setAttribute('aria-busy', 'true'); const r = await clip(call({op: 'brief', variant: opt.variant, scope: opt.scope, size: opt.size, list: opt.list, part: k + 1})); if (bt) bt.removeAttribute('aria-busy'); if (!alive()) return;
  if (!r || r.ok === false) { toast('error', 'Not copied', (r && r.error) || 'The brief could not be copied.', {key: 'pb-copied'}); return; }
  copiedParts.add(k); askPart = Math.min(k, plan.parts.length - 1); flash(bt, 'Copied'); drawSteps(['s1', 's2']);
  toast('ok', r.parts > 1 ? `Brief copied: part ${r.part} of ${r.parts}` : 'Brief copied', `${plural(r.n, 'prompt')} asked for (${plural(r.beats.length, 'beat')}). Paste it into your chat AI, then paste its answer in step 2.`, {key: 'pb-copied'});
}
function openPaste() { const ta = $('#pb-ta'); if (!ta) return; const s = $('#pb-s2'); if (s) { s.scrollIntoView({block: 'nearest', behavior: VS.reduced() ? 'auto' : 'smooth'}); s.classList.remove('is-pulse'); void s.offsetWidth; s.classList.add('is-pulse'); } ta.focus({preventScroll: true}); }
async function pasteClip() {
  const ta = $('#pb-ta'); if (!ta) return;
  try { const t = await navigator.clipboard.readText(); if (!alive()) return; if (!t || !t.trim()) { toast('info', 'The clipboard is empty', 'Copy the answer of the chat AI first.', {key: 'pb-clip'}); return; } ta.value = t; countTa(); testPaste(); return; }
  catch (e) { /* the page may not read the clipboard (Colab iframe, permission) */ }
  ta.focus(); toast('info', 'The browser did not allow reading the clipboard', 'Click in the box and press Ctrl V (or Cmd V).', {key: 'pb-clip'});
}
async function testPaste() {
  const ta = $('#pb-ta'); if (!ta) return; const text = ta.value, er = $('#pb-tae');
  if (!text.trim()) { er.textContent = 'Paste the answer of the chat AI first.'; er.hidden = false; ta.setAttribute('aria-invalid', 'true'); ta.focus(); return; } er.hidden = true; ta.removeAttribute('aria-invalid');
  const bt = $('#pb-test'); if (bt) bt.setAttribute('aria-busy', 'true'); const r = await call(Object.assign({op: 'check', text}, expectArgs())); if (bt) bt.removeAttribute('aria-busy'); if (!alive()) return;
  if (r.ok === false) { chk = {fatal: r.error}; } else { chk = r; chkKey = text; applied = null; decisions = {}; }
  drawSteps(['s2', 's3']); const t3 = $('#pb-s3'); if (t3) { t3.classList.remove('is-pulse'); void t3.offsetWidth; t3.classList.add('is-pulse'); if (!chk.fatal) { const b = $('#pb-apa') || $('#pb-apv'); if (b && !b.disabled) b.focus({preventScroll: false}); } }
  if (chk.fatal) toast('warn', 'Not valid', chk.fatal, {key: 'pb-chk'}); else toast(chk.counts.error ? 'warn' : 'ok', chk.counts.error ? `${plural(chk.counts.error, 'entry', 'entries')} with errors` : 'The paste is valid', 'Nothing is stored yet. Check the table, then apply.', {key: 'pb-chk'});
}
function expectArgs() { if (!plan || askPart < 0 || !plan.parts[askPart]) return {}; return {expect: plan.parts[askPart], tools: plan.tools}; }
async function applyNow(mode) {
  if (!chk || chk.fatal) { toast('info', 'Test the paste first', 'Step 2: Test paste.'); return; } const ta = $('#pb-ta'); const text = ta ? ta.value : chkKey; if (text !== chkKey) { toast('info', 'The text changed', 'Test the paste again before applying.'); return; }
  if (!online()) { toast('warn', 'Not connected', NEEDS); return; }
  if (chk.counts.error && mode !== 'valid') { toast('warn', 'Entries have errors', 'Fix the answer, or choose Apply the valid ones.'); return; }
  const bt = $('#pb-apa') || $('#pb-apv'); if (bt) bt.setAttribute('aria-busy', 'true');
  const r = await save(Object.assign({op: 'apply', text, mode: mode === 'valid' ? 'valid' : 'all', decisions}, expectArgs())); if (bt) bt.removeAttribute('aria-busy'); if (!alive()) return;
  if (r.ok === false) { toast('error', 'Nothing applied', r.error, {key: 'pb-chk'}); return; }
  applied = r; chk = null; chkKey = ''; decisions = {}; if (ta) { ta.value = ''; } drawSteps(['s2', 's3']); const u = r.undo;
  toast('ok', `Applied ${plural(r.applied, 'prompt')}`, `Beats ${r.beats.slice(0, 8).join(', ')}${r.beats.length > 8 ? ' and more' : ''}. Copy prompt in Scenes now copies exactly these.`, {timeout: 9000, key: 'pb-chk', action: u && u.length ? {label: 'Undo', fn: () => undoApply(u)} : undefined});
  await refresh(true);
}
async function undoApply(u) {
  const r = await save({op: 'undo', undo: u || (applied && applied.undo) || []}); if (!alive()) return; if (r.ok === false) { toast('error', 'Could not undo', r.error); return; }
  applied = null; drawSteps(['s3']); toast('ok', 'Undone', `${plural(r.restored, 'prompt')} restored.${r.left ? ' ' + plural(r.left, 'beat') + ' changed since and stayed as they are.' : ''}`, {key: 'pb-chk'}); await refresh(true);
}
async function exportAll() {
  if (!online()) { toast('warn', 'Not connected', NEEDS); return; } const bt = $('#pb-exp'); if (bt) bt.setAttribute('aria-busy', 'true'); const r = await call({op: 'export'}); if (bt) bt.removeAttribute('aria-busy'); if (!alive()) return;
  if (r.ok === false) { toast('error', 'Not exported', r.error); return; }
  try { const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([r.text], {type: 'text/markdown'})); a.download = r.name; document.body.appendChild(a); a.click(); setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 1000); toast('ok', 'Prompts exported', `${r.name}: ${plural(r.own, 'own prompt')}, ${plural(r.built, 'built prompt')}.`, {key: 'pb-exp'}); }
  catch (e) { toast('error', 'The browser did not start the download', 'Try again.'); }
}
function setBeat(n, noSave) { if (!S || !S.beats.some(b => b.beat === n)) return; cur = n; const sd = $('#pb-side'), pn = $('#pb-pn'); if (pn) pn.textContent = n; const sl = $('#pb-beatsel'); if (sl) { sl.querySelectorAll('[role=option]').forEach(o => { if (o.dataset.value === String(n)) o.setAttribute('data-selected', ''); else o.removeAttribute('data-selected'); }); const v = sl.querySelector('.vs-select__val'); const o = sl.querySelector(`[data-value="${n}"]`); if (v && o) v.textContent = o.dataset.label; } drawPreview(); if (!noSave) call({op: 'prefs', beat: n}); }
function stepBeat(d) { const i = S.beats.findIndex(b => b.beat === cur); const j = Math.max(0, Math.min(S.beats.length - 1, i + d)); if (S.beats[j]) setBeat(S.beats[j].beat); }

// ------------------------------------------------------------------ wiring
function wireSide() {
  const sl = $('#pb-beatsel'); if (sl) sl.addEventListener('vs:change', e => { const n = +e.detail.value; if (n !== cur) setBeat(n); });
  const tw = $('#pb-pvtool'); if (tw) tw.addEventListener('vs:change', e => { ptool = e.detail.value; drawPreview(); });
  $('#pb-prev').onclick = () => stepBeat(-1); $('#pb-next').onclick = () => stepBeat(1); $('#pb-next').firstElementChild.style.transform = ''; $('#pb-prev').firstElementChild.style.transform = 'rotate(180deg)';
  $('#pb-insp').onclick = () => Studio.openInspector && Studio.openInspector('look', {}, {opener: $('#pb-insp')});
}
function wireSteps() {
  const v = $('#pb-var'), sc = $('#pb-scope'), sz = $('#pb-size'), ls = $('#pb-list'), ak = $('#pb-ask');
  const changed = () => { clearTimeout(planT); planT = setTimeout(async () => { await doPlan(); if (!alive()) return; drawSteps(['s1', 's2']); setHtml($('#pb-btns'), btnsHtml()); applyOnline(); }, 220); };
  if (v) v.addEventListener('vs:change', e => { opt.variant = e.detail.value; copiedParts.clear(); changed(); });
  if (sc) sc.addEventListener('vs:change', e => { opt.scope = e.detail.value; copiedParts.clear(); doPlan().then(() => { if (alive()) { drawSteps(['s1', 's2']); setHtml($('#pb-btns'), btnsHtml()); applyOnline(); const l = $('#pb-list'); if (l && opt.scope === 'list') l.focus(); } }); });
  if (sz) sz.addEventListener('vs:change', e => { opt.size = +e.detail.value; copiedParts.clear(); changed(); });
  if (ls) ls.addEventListener('input', () => { opt.list = ls.value; copiedParts.clear(); changed(); });
  if (ak) ak.addEventListener('vs:change', e => { askPart = +e.detail.value; if (chk) { chk = null; drawSteps(['s3']); } });
  const ta = $('#pb-ta'); if (ta && !ta.dataset.w) { ta.dataset.w = '1'; ta.addEventListener('input', countTa); }
  $$('#pb-s3 select,#pb-s3 .vs-seg').forEach(el => { if (el.id && el.id.startsWith('pb-d-')) el.addEventListener('vs:change', e => { const m = el.id.match(/^pb-d-(\d+)-(image|video)$/); if (m) decisions[`${m[1]}:${m[2]}`] = e.detail.value; }); });
}
function wire(layer) {
  document.querySelectorAll('[data-pb-key]').forEach(e => e.remove());
  R = {root: layer.querySelector('#pb') || layer}; S = null; plan = null; planErr = ''; chk = null; applied = null; copiedParts = new Set(); decisions = {}; pvCache = {}; busyN = 0;
  R.root.addEventListener('click', e => {
    const pt = e.target.closest('[data-part]'); if (pt) { copyBrief(+pt.dataset.part); return; }
    const a = e.target.closest('[data-a]'); if (!a || a.disabled) return; const k = a.dataset.a;
    if (k === 'go-look') Studio.go('video', 'look'); else if (k === 'copy-all') copyAll(); else if (k === 'brief') copyBrief(null); else if (k === 'open-paste') openPaste(); else if (k === 'clip') pasteClip(); else if (k === 'test') testPaste();
    else if (k === 'apply') applyNow('all'); else if (k === 'apply-valid') applyNow('valid'); else if (k === 'undo') undoApply(); else if (k === 'export') exportAll();
  });
  mountHelpKeys();
  const lv = () => { if (!alive() || !onPage()) { unmountHelpKeys(); document.removeEventListener('studio:view', lv); } };
  document.addEventListener('studio:view', lv); __mine.push(() => document.removeEventListener('studio:view', lv));
  VS.init(R.root); refresh(true);
}
const HELP_KEYS = [['C', 'Copy all missing prompts, numbered (Prompt builder)'], ['T', 'Copy the AI task brief (Prompt builder)'], ['P', 'Paste the answer of a chat AI (Prompt builder)'], ['J / K', 'Next / previous beat in the preview (Prompt builder)'], ['Ctrl Enter', 'Apply a tested paste (Prompt builder)'], ['Alt →', 'Back to Scenes']];
function mountHelpKeys() { const dl = document.querySelector('#help-dlg .sh-rows'); if (!dl || dl.querySelector('[data-pb-key]')) return; HELP_KEYS.forEach(([k, d]) => { const r = document.createElement('div'); r.dataset.pbKey = '1'; r.innerHTML = `<dt>${esc(k)}</dt><dd>${esc(d)}</dd>`; dl.appendChild(r); }); }
function unmountHelpKeys() { document.querySelectorAll('[data-pb-key]').forEach(e => e.remove()); }
const typing = t => !!(t && t.closest && (t.closest('input,textarea,select,[contenteditable=true]') || t.isContentEditable));
function keys(e) {
  if (!alive() || !onPage() || !S) return; const t = e.target;
  if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') { if (chk && !chk.fatal) { e.preventDefault(); e.stopPropagation(); applyNow('all'); } else if (t && t.id === 'pb-ta') { e.preventDefault(); e.stopPropagation(); testPaste(); } return; }
  if (typing(t) || e.ctrlKey || e.metaKey || e.altKey) return; if ([...document.querySelectorAll('.vs-layer [role=listbox]:not([hidden]), .vs-modal[open]')].some(x => x.getClientRects().length)) return;
  const k = e.key.toLowerCase(), go = f => { e.preventDefault(); e.stopPropagation(); f(); };
  if (k === 'c') go(copyAll); else if (k === 't') go(() => copyBrief(null)); else if (k === 'p') go(openPaste); else if (k === 'j') go(() => stepBeat(1)); else if (k === 'k') go(() => stepBeat(-1));
}
on(window, 'keydown', keys, true);
if (Studio.conn) { Studio.conn.every('prompts', poll, 3000, 3000); Studio.conn.on(() => { if (alive() && S) applyOnline(); }); }
const footState = v => {
  if (v.sub !== 'prompts') return null; const n = S ? noPrompt(S.tool) : 0;
  const need = S ? S.beats.filter(b => b.need).length : 0;                                                                // UX-07: the lead says what the page is about (prompts), never a blanket 'Done'
  const lead = S ? `${need - n} of ${need}` : 'Loading', text = S ? 'beats have a prompt' + (S.look ? ' · Look: ' + S.look.name : ' · no look chosen yet') : '';
  return {tone: S && !S.look ? 'warn' : n ? 'info' : 'ok', lead, text, line2: S ? (n ? `<b>Optional</b> ${esc(plural(n, 'beat'))} still without a prompt copied. Copy them when you are ready.` : '<b>Note</b> every beat that needs media has a prompt copied or its own.') : '', label: 'Back to Scenes', target: 'scenes'};
};
Studio.subFoot = footState;
Studio.promptsPage = {html, wire, _state: () => S, _cur: () => cur, _chk: () => chk};
Studio.addCommands && Studio.addCommands('prompts', () => { const out = [], st = Studio.state && Studio.state(), ok = !!(st && st.open && st.steps && (st.steps.steps.find(s => s.key === 'scenes') || {}).unlocked);
  out.push({label: 'Open the Prompt builder', hint: 'Scenes · B', ok, why: 'Open a video whose Scenes step is unlocked', run: () => Studio.go('video', 'scenes', {sub: 'prompts'})});
  if (alive() && S && onPage()) { const off = !online(); out.push({label: 'Copy all missing prompts, numbered', hint: 'Prompt builder · C', ok: !off && !!S.look && S.need > 0, why: off ? NEEDS : !S.look ? 'Choose a look first' : 'Every beat has media', run: copyAll}, {label: 'Copy the AI task brief', hint: 'Prompt builder · T', ok: !off && !!S.look, why: off ? NEEDS : 'Choose a look first', run: () => copyBrief(null)}, {label: 'Paste prompts from another AI', hint: 'Prompt builder · P', ok: true, run: openPaste}, {label: 'Back to Scenes', hint: 'Prompt builder · Alt →', ok: true, run: () => Studio.go('video', 'scenes')}); }
  return out; });
