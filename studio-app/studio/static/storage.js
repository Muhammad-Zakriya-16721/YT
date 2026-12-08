// ================================================================ Storage session (v3-19): archive / restore dialogs, idle card, Settings "Storage and memory" card, Files panel, Recently deleted, Home row helpers.
// Runs inside shell.js's scope (act, esc, xi, VS, Studio, conn, toast). Every action is one server call (storage_api.py); nothing here polls while the server is not reachable (R11).
(() => {
const size = n => n == null ? 'unknown' : n >= 1073741824 ? (n / 1073741824).toFixed(2) + ' GB' : n >= 1048576 ? (n / 1048576).toFixed(1) + ' MB' : n >= 1024 ? Math.round(n / 1024) + ' KB' : n + ' B';
const base = () => ((window.gradio_config && window.gradio_config.root) || location.origin).replace(/\/$/, '');
const fileURL = p => p ? base() + '/gradio_api/file=' + p.split('/').map(encodeURIComponent).join('/') : '';
const up = () => !Studio.conn || Studio.conn.state === 'connected';
const mid = (n, max) => n.length <= max ? n : n.slice(0, Math.ceil((max - 1) * .45)) + '…' + n.slice(n.length - Math.floor((max - 1) * .55));
const chipH = (word, tone, icon, tip) => `<span class="vs-chip" data-tone="${tone}"${tip ? ` data-vs-tip="${esc(tip)}"` : ''}>${xi(icon, 12)}<span>${esc(word)}</span></span>`;
const ST = Studio.storage = {};
Object.assign(ICON, {download: ICON.download || '<path d="M12 4v11M7 10.5l5 5 5-5M5 19.5h14"/>', shield: ICON.shield || '<path d="M12 4l7 2.5v5.2c0 4-3 7-7 8.3-4-1.3-7-4.3-7-8.3V6.5z"/><path d="M9 12l2.2 2.2L15.5 10"/>',
  stodisk: '<rect x="4" y="6.5" width="16" height="11" rx="2.5"/><circle cx="16.5" cy="12" r=".9" fill="currentColor"/><path d="M7.5 12h5"/>', stosync: '<path d="M5 12a7 7 0 0 1 12-4.9L19 9M19 4.5V9h-4.5M19 12a7 7 0 0 1-12 4.9L5 15M5 19.5V15h4.5"/>'});

// ------------------------------------------------------------------ chips and row helpers (used by home.js)
ST.chip = p => {
  if (p.storage === 'drive') return chipH('On Drive only', 'info', 'cloud', 'The local copy was removed after Drive was checked. Opening it copies it back.');
  if (p.storage === 'damaged') return chipH('Manifest damaged', 'bad', 'warn', 'The list of this video\'s files cannot be read. Opening it tries a checked restore from Drive.');
  if (p.storage === 'restoring') return chipH('Restoring…', 'warn', 'stosync', 'Copying back from Drive. Open it to see the progress or retry.');
  if (p.pending > 0) return chipH(`Local · ${p.pending} to copy`, 'warn', 'stosync', `${p.pending} file${p.pending === 1 ? ' is' : 's are'} not on Drive yet. They copy in the background.`);
  if (p.pending === 0) return chipH('Local · copied', 'ok', 'cloud', 'Every file was copied to Drive (size checked). Archive compares the content before it frees any disk.');
  return chipH('Local', 'neutral', 'stodisk', 'This run has no Drive folder, so nothing is copied.');
};
ST.menuHtml = p => {
  const dr = p.storage === 'drive' || p.storage === 'restoring' || p.storage === 'damaged', bad = !!(p.broken || p.missing), off = dr || bad;
  return `<hr><button type="button" role="menuitem" data-sto="archive"${bad ? ' aria-disabled="true" data-vs-tip="The project file cannot be read"' : dr ? ' aria-disabled="true" data-vs-tip="Already on Drive only"' : ''}>${xi('cloud', 16)}<span>Archive video</span><small>${bad ? 'Unreadable' : dr ? 'On Drive only' : 'Verify on Drive, free disk'}</small></button>
    <button type="button" role="menuitem" data-sto="duplicate"${bad ? ' aria-disabled="true" data-vs-tip="The project file cannot be read"' : dr ? ' aria-disabled="true" data-vs-tip="Open it first (it is copied back), then duplicate"' : ''}>${xi('copy', 16)}<span>Duplicate as blank script</span><small>${bad ? 'Unreadable' : dr ? 'Open it first' : 'Text, voice, look; no media'}</small></button>
    <button type="button" role="menuitem" data-sto="delete" class="dng">${xi('trash', 16)}<span>Delete</span><small>Kept 30 days</small></button>`;
};

// ------------------------------------------------------------------ dialogs
function dlg(id, label, inner) {
  let m = document.getElementById(id); if (m) m.remove();
  m = document.createElement('div'); m.className = 'vs-modal'; m.id = id; m.hidden = true; m.innerHTML = `<div class="vs-scrim"></div><div class="vs-dialog stdlg" role="dialog" aria-label="${esc(label)}">${inner}</div>`; document.body.appendChild(m); VS.init(m); return m;
}
const note = (m, t, bad) => { const e = m.querySelector('.msg'); if (e) { e.textContent = t || ''; e.hidden = !t; e.dataset.bad = bad ? '1' : ''; } };
// B5 (v3-20): archive runs as a background job on the server; this starts it and polls until it ends (progress text via onTick). Resolves like the old one-request answer:
// {ok, done[], failed[], bytes, asked} (ok = nothing failed; error = the first failure).
Studio.archiveJob = async (ids, onTick) => {
  const r0 = await act({op: 'sto_archive_bg', ids}).catch(() => ({ok: false, error: 'The app did not answer.'})); if (!r0.ok) return r0;
  for (let miss = 0; ;) {
    const r = await act({op: 'sto_archive_poll'}).catch(() => null);
    if (!r || !r.ok) { if (++miss > 60) return {ok: false, error: 'The app stopped answering. The archive may still be running: check Home in a minute.'}; await new Promise(x => setTimeout(x, 1500)); continue; }
    miss = 0; if (onTick) onTick(r); const s = r.status;
    if (s && s.state === 'error') return {ok: false, error: s.error || 'The archive stopped.'};
    if (s && s.state !== 'running') return {ok: !(ids.length === 1 && r.failed.length), error: r.failed.length ? r.failed[0].error : '', done: r.done, failed: r.failed, bytes: r.bytes, asked: r.asked};
    await new Promise(x => setTimeout(x, 700));
  }
};
const tickText = (w, ids) => r => { const s = r.status || {}; const t = w && w.querySelector('span:nth-child(2)'); if (t && s.n) t.textContent = `Copying and checking files on Drive… ${s.i} of ${s.n}` + (ids > 1 ? ` (video ${Math.min(ids, r.done.length + r.failed.length + 1)} of ${ids})` : ''); };
const call = async (a, m) => { try { const r = await act(a); if (r && r.ok === false) { note(m, r.error, 1); } return r; } catch (e) { note(m, 'The app did not answer. Nothing was changed. Try again when the connection chip says Connected.', 1); return {ok: false}; } };

ST.archive = (p) => {
  if (!p) return;
  const m = dlg('sto-arch', 'Archive video', `<h3>Archive "${esc(p.title)}"?</h3>
    <p>The app first copies every file to Drive and reads them back to check each one (size and SHA-256). Only if all of them match is the copy on this runtime removed, to free ${p.bytes ? `<b>${esc(size(p.bytes))}</b>` : 'the disk space'}. The video stays in your list as <b>On Drive only</b>; opening it copies it back.</p>
    <p class="msg" role="alert" hidden></p><div class="vs-working" id="sto-arch-w" hidden role="status"><span class="vs-working__eq" aria-hidden="true"><i></i><i></i><i></i><i></i><i></i></span><span>Copying and checking files on Drive…</span><span class="vs-working__t"></span></div>
    <div class="acts"><button class="vs-btn vs-btn--ghost" type="button" data-vs-close id="sto-arch-x">Cancel</button><button class="vs-btn vs-btn--primary" type="button" id="sto-arch-go">${xi('cloud', 14)}<span>Archive</span></button></div>`);
  VS.open(m, document.activeElement);
  const go = m.querySelector('#sto-arch-go'), w = m.querySelector('#sto-arch-w');
  go.onclick = async () => {
    VS.busy(go, true); go.disabled = true; m.querySelector('#sto-arch-x').disabled = true; note(m, ''); VS.working(w, true); Studio.save && Studio.save('saving');
    const r = await Studio.archiveJob([p.id], tickText(w, 1)); if (!r.ok) note(m, r.error, 1); VS.working(w, false); VS.busy(go, false); go.disabled = false; m.querySelector('#sto-arch-x').disabled = false;
    if (r.ok) { Studio.save && Studio.save('ok'); VS.close(m); toast('ok', 'Archived', `${p.title}: Drive holds an exact copy. ${size(r.bytes)} freed here.`); document.dispatchEvent(new CustomEvent('studio:storage-changed')); }
    else { Studio.save && Studio.save('error', null, 'archive refused'); go.querySelector('span').textContent = 'Try again'; }
  };
};
ST.duplicate = (p) => {
  const m = dlg('sto-dup', 'Duplicate as blank script', `<h3>Duplicate "${esc(p.title)}" as a blank script</h3><p>Copies the script text, voice, caption style and look into a new video with the next episode number. Audio, pictures and renders are <b>not</b> copied.</p>
    <div class="vs-field"><input class="vs-field__ctl" id="sto-dup-t" placeholder=" " value="Copy of ${esc(p.title)}" autocomplete="off" aria-label="Title of the new video"><label class="vs-field__label" for="sto-dup-t">Title of the new video</label><i class="vs-field__line"></i></div>
    <p class="msg" role="alert" hidden></p><div class="acts"><button class="vs-btn vs-btn--ghost" type="button" data-vs-close>Cancel</button><button class="vs-btn vs-btn--primary" type="button" id="sto-dup-go">Create copy</button></div>`);
  VS.open(m, document.activeElement);
  const go = m.querySelector('#sto-dup-go'); go.onclick = async () => { VS.busy(go, true); const r = await call({op: 'sto_duplicate', id: p.id, title: m.querySelector('#sto-dup-t').value}, m); VS.busy(go, false); if (r.ok) { VS.close(m); toast('ok', 'Created ' + r.title); document.dispatchEvent(new CustomEvent('studio:storage-changed')); } };
};
ST.remove = async (ids, titles) => {                                       // soft delete: no dialog, an 8 s undo toast (the files are kept 30 days in Recently deleted)
  if (!ids.length) return;
  const r = await act({op: 'sto_delete', ids}).catch(() => ({ok: false, error: 'The app did not answer. Nothing was deleted.'}));
  if (!r.ok) { toast('bad', 'Not deleted', r.error); return; }
  document.dispatchEvent(new CustomEvent('studio:storage-changed'));
  const oc = (r.items || []).filter(i => i.only_copy).length; Studio.toast({kind: oc ? 'warn' : 'ok', title: ids.length === 1 ? `Deleted "${titles[0]}"` : `Deleted ${ids.length} videos`, text: oc ? `Kept 30 days in Recently deleted. ${oc === 1 ? 'This copy is' : oc + ' of them are'} NOT verified on Drive: the local copy is the only one.` : 'Kept 30 days in Recently deleted. Drive has a verified copy.', timeout: 8000, action: {label: 'Undo', fn: async () => { let bad = 0; for (const id of ids) { const u = await act({op: 'sto_undo_delete', id}).catch(() => ({ok: false})); if (!u.ok) bad++; } toast(bad ? 'bad' : 'ok', bad ? 'Could not restore everything' : 'Restored', bad ? 'Open Recently deleted to try again.' : ''); document.dispatchEvent(new CustomEvent('studio:storage-changed')); }}});
};
ST.menuAction = (what, p) => { if (what === 'archive') ST.archive(p); else if (what === 'duplicate') ST.duplicate(p); else if (what === 'delete') ST.remove([p.id], [p.title]); };

// ---- Recently deleted
ST.trash = async () => {
  const m = dlg('sto-trash', 'Recently deleted', `<h3>Recently deleted ${VS.infoBtn('Deleted videos are kept for 30 days. Restore puts one back. After 30 days you can remove the local copy for good (you type DELETE). The app never deletes anything on Drive: a video whose local copy was removed stays listed here and can still be restored from Drive.', 'recently-deleted')}</h3><div id="sto-trash-b" role="status"><div class="vs-skel" style="height:44px"></div></div><p class="msg" role="alert" hidden></p><div class="acts"><button class="vs-btn vs-btn--ghost" type="button" data-vs-close>Close</button></div>`);
  VS.open(m, document.activeElement);
  const draw = async () => {
    const r = await call({op: 'sto_state'}, m); if (!r.ok) { m.querySelector('#sto-trash-b').innerHTML = '<p class="note">Could not load the list.</p>'; return; }
    const b = m.querySelector('#sto-trash-b'), now = Date.now() / 1000;
    b.innerHTML = r.trash.length ? `<ul class="trl">${r.trash.map(i => { const left = Math.ceil(((i.purge_after || 0) - now) / 86400), can = i.local && left <= 0; return `<li data-id="${esc(i.id)}"><span><b>${esc(i.title)}</b><small>${esc(i.channel)} · ${!i.local ? 'local copy removed, files still on Drive' : left > 0 ? `${left} day${left === 1 ? '' : 's'} left` : 'can be removed for good'}</small></span><button class="vs-btn vs-btn--secondary vs-btn--sm" type="button" data-r="${esc(i.id)}">Restore</button>${i.local ? `<button class="vs-btn vs-btn--ghost vs-btn--sm" type="button" data-p="${esc(i.id)}" data-t="${esc(i.title)}"${can ? '' : ' aria-disabled="true" data-vs-tip="Kept 30 days. Available after the days are over."'}>Delete for good</button>` : ''}</li>`; }).join('')}</ul>` : '<p class="note">Nothing was deleted. Deleted videos wait here for 30 days.</p>';
    b.querySelectorAll('[data-r]').forEach(x => x.onclick = async () => { VS.busy(x, true); const u = await call({op: 'sto_undo_delete', id: x.dataset.r}, m); VS.busy(x, false); if (u.ok) { toast('ok', 'Restored'); document.dispatchEvent(new CustomEvent('studio:storage-changed')); draw(); } });
    b.querySelectorAll('[data-p]').forEach(x => x.onclick = async () => { if (x.getAttribute('aria-disabled') === 'true') return; const li = x.closest('li'), id = x.dataset.p, t = x.dataset.t; VS.busy(x, true);
      const rp = await call({op: 'sto_purge_check', id}, m); VS.busy(x, false); if (!rp.ok) return; purgeFlow(li, id, t, rp); });
    const purgeFlow = (li, id, t, rp) => {
      const only = rp.only_copy, n = rp.files, bad = (rp.unverified || []).length;
      li.className = 'pg'; li.innerHTML = `<div class="pgb"><b>Remove "${esc(t)}" from this runtime for good?</b>
        ${only ? `<div class="oc" role="alert"><b>This is the only copy.</b> ${bad} of ${n} file${n === 1 ? '' : 's'} ${bad === 1 ? 'is' : 'are'} NOT verified on Drive${rp.reason ? ' (' + esc(rp.reason) + ')' : ''}. Deleting now destroys ${bad === 1 ? 'it' : 'them'} for good.${(rp.unverified || []).slice(0, 4).map(f => `<code>${esc(f)}</code>`).join('')}</div>
          <div class="acts"><button class="vs-btn vs-btn--primary vs-btn--sm" type="button" id="sto-ps"${rp.drive_ok ? '' : ' aria-disabled="true" data-vs-tip="Drive is not connected"'}>Sync to Drive first</button><button class="vs-btn vs-btn--secondary vs-btn--sm" type="button" id="sto-pz">Export a zip first</button><a id="sto-pzl" class="vs-btn vs-btn--ghost vs-btn--sm" hidden style="text-decoration:none">Download the zip</a></div>
          <details class="ovr"><summary>Delete anyway</summary><p>Type <b>DELETE</b> and then <b>DELETE ONLY COPY</b>. There is no way back.</p>` : `<p>All ${n} file${n === 1 ? '' : 's'} (checked by size and SHA-256) ${n === 1 ? 'is' : 'are'} on Drive. Only the local copy is removed; Drive is not touched. Type <b>DELETE</b> to confirm.</p>`}
        <div class="vs-field"><input class="vs-field__ctl" id="sto-pc" placeholder=" " autocomplete="off" aria-label="Type DELETE to confirm"><label class="vs-field__label" for="sto-pc">Type DELETE</label><i class="vs-field__line"></i></div>
        ${only ? `<div class="vs-field"><input class="vs-field__ctl" id="sto-po" placeholder=" " autocomplete="off" aria-label="Type DELETE ONLY COPY"><label class="vs-field__label" for="sto-po">Type DELETE ONLY COPY</label><i class="vs-field__line"></i></div></details>` : ''}
        <div class="acts"><button class="vs-btn vs-btn--ghost vs-btn--sm" type="button" id="sto-pc-x">Cancel</button><button class="vs-btn ${only ? 'vs-btn--danger' : 'vs-btn--primary'} vs-btn--sm" type="button" id="sto-pc-go" aria-disabled="true" data-vs-tip="${only ? 'Type both phrases first, or sync / export first' : 'Type DELETE first'}">${only ? 'Delete the only copy' : 'Delete for good'}</button></div></div>`; VS.init(li);
      const inp = li.querySelector('#sto-pc'), po = li.querySelector('#sto-po'), go = li.querySelector('#sto-pc-go');
      const upd = () => { const ok = inp.value.trim() === 'DELETE' && (!only || (po && po.value.trim() === 'DELETE ONLY COPY')); ok ? go.removeAttribute('aria-disabled') : go.setAttribute('aria-disabled', 'true'); };
      inp.addEventListener('input', upd); po && po.addEventListener('input', upd); inp.focus();
      li.querySelector('#sto-pc-x').onclick = draw;
      const ps = li.querySelector('#sto-ps'); ps && (ps.onclick = async () => { if (ps.getAttribute('aria-disabled') === 'true') return; VS.busy(ps, true); const u = await call({op: 'sto_trash_sync', id}, m); VS.busy(ps, false); if (u.ok) { toast('ok', 'Copied to Drive', 'Every file was read back and verified.'); purgeFlow(li, id, t, u); } });
      const pz = li.querySelector('#sto-pz'); pz && (pz.onclick = async () => { VS.busy(pz, true); const u = await call({op: 'sto_trash_export', id}, m); VS.busy(pz, false); if (u.ok) { const a = li.querySelector('#sto-pzl'); a.href = fileURL(u.file); a.download = u.name; a.hidden = false; a.textContent = `Download ${u.name} (${size(u.bytes)})`; } });
      go.onclick = async () => { if (go.getAttribute('aria-disabled') === 'true') return; VS.busy(go, true); const u = await call({op: 'sto_purge', id, confirm: inp.value.trim(), only_copy: po ? po.value.trim() : null}, m); VS.busy(go, false); if (u.ok) { toast('ok', 'Local copy removed', only ? 'The only copy was destroyed as you asked.' : 'The Drive folder was not touched.'); draw(); document.dispatchEvent(new CustomEvent('studio:storage-changed')); } };
    };
  };
  draw();
};

// ---- Restore progress (opening an archived video)
ST.restore = (id, then) => {
  const m = dlg('sto-rest', 'Restoring video', `<h3 id="sto-rest-h">Restoring from Drive</h3><p id="sto-rest-p">Copying the files back and checking each one against the list kept on Drive.</p>
    <div class="vs-progress" role="progressbar" aria-valuemin="0" aria-valuemax="100" aria-valuenow="0" aria-label="Files restored" id="sto-rest-bar"><div class="vs-progress__fill" style="--p:0"></div></div>
    <div class="stl"><span id="sto-rest-n" class="vs-num">starting…</span><span id="sto-rest-f" class="vs-num"></span></div><p class="msg" role="alert" hidden></p>
    <div class="acts"><button class="vs-btn vs-btn--ghost" type="button" id="sto-rest-x">Cancel</button><button class="vs-btn vs-btn--primary" type="button" id="sto-rest-r" hidden>Retry</button></div>`);
  const bar = m.querySelector('#sto-rest-bar'); VS.progress(bar, null); VS.open(m, document.activeElement); let stop = false;
  const title = () => ((window.Studio.homeTitle && Studio.homeTitle(id)) || id.split('/')[1].replace(/_/g, ' '));
  m.querySelector('#sto-rest-h').textContent = `Restoring ${title()}…`;
  let lastFrac = 0;
  const fail = (t, final) => { VS.progress(bar, lastFrac); bar.dataset.tone = 'bad'; m.querySelector('#sto-rest-f').textContent = ''; note(m, t, 1); m.querySelector('#sto-rest-r').hidden = !!final; m.querySelector('#sto-rest-x').textContent = 'Close'; };
  const tick = async () => {
    if (stop) return; if (!up()) { note(m, 'The server is not reachable. The restore keeps running there; this window checks again when you are connected.', 1); setTimeout(tick, 2500); return; }
    const r = await act({op: 'sto_restore_status', id}).catch(() => null); if (stop) return;
    if (!r || !r.ok) { setTimeout(tick, 1500); return; }
    const s = r.status; if (!s) { fail('No restore is running for this video.'); return; }
    note(m, '');
    if (s.state === 'running') { if (s.n) { lastFrac = s.i / s.n; VS.progress(bar, lastFrac); m.querySelector('#sto-rest-n').textContent = `${s.i} of ${s.n} files · ${Math.round(s.seconds)} s`; m.querySelector('#sto-rest-f').textContent = s.file || ''; } setTimeout(tick, 600); }
    else if (s.state === 'done') { VS.progress(bar, 1); bar.dataset.tone = 'ok'; stop = true; m.querySelector('#sto-rest-n').textContent = `${s.n} of ${s.n} files · checked`; setTimeout(() => { VS.close(m); then && then(); }, 350); }
    else if (s.state === 'cancelled') fail('Restore stopped. The files copied so far are kept; Retry continues where it stopped.');
    else { if (s.n) { lastFrac = s.i / s.n; m.querySelector('#sto-rest-n').textContent = `${s.i} of ${s.n} files copied before it stopped`; } fail(s.error || 'The restore failed.', s.fatal); }
  };
  m.querySelector('#sto-rest-x').onclick = async () => { const b = m.querySelector('#sto-rest-x'); if (b.textContent === 'Close') { stop = true; VS.close(m); return; } b.disabled = true; await act({op: 'sto_restore_cancel', id}).catch(() => { }); b.disabled = false; };
  m.querySelector('#sto-rest-r').onclick = async () => { m.querySelector('#sto-rest-r').hidden = true; m.querySelector('#sto-rest-x').textContent = 'Cancel'; note(m, ''); VS.progress(bar, null); stop = false; const r = await act({op: 'sto_restore', id}).catch(() => ({ok: false, error: 'The app did not answer.'})); if (r.ok === false) { fail(r.error); return; } tick(); };
  m.addEventListener('vs:close', () => { stop = true; }); tick();
};

// ------------------------------------------------------------------ idle card (calm, non-modal): Extend 10/20/60, Unload/Archive now, Never for this kind
let idleShown = '', idleDismissed = {};
function idleCard(list) {
  let c = document.getElementById('sto-idle');
  const it = (list || []).find(x => !idleDismissed[x.key]);
  if (!it) { if (c) { c.dataset.out = '1'; setTimeout(() => { c && c.remove(); }, 220); } idleShown = ''; delete document.body.dataset.idle; return; }
  if (c && idleShown === it.key) { const n = c.querySelector('[data-more]'); if (n) n.textContent = list.length > 1 ? `+${list.length - 1} more` : ''; return; }
  idleShown = it.key; if (c) c.remove();
  const v = it.kind === 'video', verb = v ? 'Archive' : 'Unload', what = v ? `"${esc(it.label)}" is loaded but idle` : `${esc(it.label)} is loaded but idle`;
  c = document.createElement('div'); c.id = 'sto-idle'; c.className = 'sto-idle'; c.setAttribute('role', 'dialog'); c.setAttribute('aria-modal', 'false'); c.setAttribute('aria-label', 'Idle ' + (v ? 'video' : 'model'));
  c.innerHTML = `<div class="hd">${xi('clock', 16)}<b>${what}</b><span class="mo" data-more>${list.length > 1 ? `+${list.length - 1} more` : ''}</span><button class="vs-ibtn vs-ibtn--sm" type="button" data-x aria-label="Hide for now" data-vs-tip="Hide for now">${xi('close', 14)}</button></div>
    <p>Not used for ${it.idle_min} min${v ? `. ${verb === 'Archive' ? 'Archiving checks the copy on Drive first, then frees ' + esc(size(it.size)) + '.' : ''}` : `. Unloading frees ${it.size ? Math.round(it.size) + ' MB of ' : ''}GPU memory. ${it.load_s ? 'It takes about ' + Math.round(it.load_s) + ' s to load again (' + it.load_s + ' s last time).' : 'How long it takes to load again was not measured in this run.'}`} ${VS.infoBtn(v ? 'Idle videos can be archived: Drive is checked first, then the local copy is removed. Extend keeps it for longer.' : 'Idle AI models can be unloaded to free GPU memory. They load again on demand.', 'idle-card')}</p>
    <div class="vs-seg" data-vs="seg" role="radiogroup" aria-label="Extend by" id="sto-ext" style="--vs-seg-min:52px"><i class="vs-seg__thumb"></i>${[10, 20, 60].map((n, i) => `<button class="vs-seg__opt" type="button" role="radio" data-value="${n}" aria-checked="${i === 1}">${n} min</button>`).join('')}</div>
    <div class="acts"><button class="vs-btn vs-btn--secondary vs-btn--sm" type="button" data-a="extend">Extend</button><button class="vs-btn vs-btn--primary vs-btn--sm" type="button" data-a="now">${verb} now</button><button class="vs-btn vs-btn--ghost vs-btn--sm" type="button" data-a="never">Never for ${v ? 'videos' : 'this model'}</button></div><p class="msg" role="alert" hidden></p>`;
  document.body.appendChild(c); VS.init(c); document.body.style.setProperty('--idle-h', (c.offsetHeight + 28) + 'px'); document.body.dataset.idle = '1';          // the page keeps room under its last row: the card never covers a row's chip or menu
  c.querySelector('[data-x]').onclick = () => { idleDismissed[it.key] = 1; idleCard(list); };
  c.querySelectorAll('[data-a]').forEach(b => b.onclick = async () => {
    const a = b.dataset.a, mins = +((c.querySelector('#sto-ext .vs-seg__opt[aria-checked=true]') || {dataset: {value: 20}}).dataset.value);
    VS.busy(b, true); const r = await act({op: 'sto_idle', key: it.key, choice: a, minutes: mins}).catch(() => ({ok: false, error: 'The app did not answer.'})); VS.busy(b, false);
    if (!r.ok) { note(c, r.error, 1); return; }
    idleDismissed[it.key] = 1; toast('ok', a === 'extend' ? `Kept for ${mins} more minutes` : a === 'never' ? 'Automatic clean-up set to Manual for this kind' : (v ? 'Archived' : 'Unloaded'), a === 'now' && v ? `Drive holds an exact copy of "${it.label}".` : ''); idleCard(list); document.dispatchEvent(new CustomEvent('studio:storage-changed'));
  });
}
// ------------------------------------------------------------------ state from the frame's poll (P.storage): chip text, leave warning, idle card, automatic actions in the bell
let seenSeq = -1, loadToast = null;
ST.onState = P => {
  const s = P && P.storage; if (!s) return;
  ST.drive = s.drive; ST.restoring = s.restoring || [];
  if (seenSeq < 0) seenSeq = Math.max(0, ...(s.events || []).map(e => e.seq)); else (s.events || []).filter(e => e.seq > seenSeq).forEach(e => { seenSeq = Math.max(seenSeq, e.seq); toast(e.tone === 'bad' ? 'warn' : e.tone, e.text); });
  const busy = !!(P.busy); idleCard(busy ? [] : s.idle);
  const L = s.loading; if (L && !loadToast && !(s.mload && s.mload.state === 'loading')) loadToast = Studio.toast({kind: 'info', title: `Loading ${({voice: 'voice model', checker: 'speech check', aligner: 'caption aligner'})[L.kind] || L.kind}…`, text: L.last_s ? `Took ${L.last_s} s last time.` : 'First load can take a minute.', timeout: 6000}); if (!L) loadToast = null;
};
ST.pending = () => (ST.drive && ST.drive.pending) || 0;
ST.unsafeToLeave = () => ST.pending() > 0 || (ST.restoring && ST.restoring.length > 0);

// ------------------------------------------------------------------ Settings card: Storage and memory
const T = {root: null, d: null, busy: false};
const sw = (id, on, label) => `<label class="vs-switch"><input type="checkbox" role="switch" id="${id}" ${on ? 'checked' : ''} aria-label="${esc(label)}"><span class="vs-switch__track"><i></i></span></label>`;
const seg3 = (id, label, val, opts) => `<div class="vs-seg" data-vs="seg" role="radiogroup" aria-label="${esc(label)}" id="${id}"><i class="vs-seg__thumb"></i>${opts.map(([v, t]) => `<button class="vs-seg__opt" type="button" role="radio" data-value="${v}" aria-checked="${val === v}">${t}</button>`).join('')}</div>`;
const num = (id, val, label, max) => `<span class="stn">${VS.stepper({id, value: val, min: 1, max, step: 1, label})}<span class="stn-u">min</span></span>`;
const POL = [['off', 'Manual'], ['ask', 'Ask'], ['auto', 'Auto']];
ST.settingsHtml = () => `<div id="sto-card"><div class="vs-skel" style="height:90px"></div></div>`;
ST.settingsWire = root => { T.root = root; ST.settingsLoad(); };
ST.settingsLoad = async () => {
  const c = document.getElementById('sto-card'); if (!c) return;
  try { const r = await act({op: 'sto_state'}); if (!r || r.ok === false) throw new Error(r && r.error); T.d = r; } catch (e) { c.innerHTML = `<div class="soon" role="status"><b>${xi('warn', 14)} Storage could not be loaded</b>The app did not answer. Nothing was changed. <button class="vs-btn vs-btn--secondary vs-btn--sm" type="button" id="sto-retry">Try again</button></div>`; const b = c.querySelector('#sto-retry'); b.onclick = ST.settingsLoad; return; }
  ST.settingsPaint();
};
ST.settingsPaint = () => {
  const c = document.getElementById('sto-card'); if (!c || !T.d) return; const d = T.d, p = d.prefs, dr = d.drive;
  const disk = d.disk ? `<div class="vs-progress" role="progressbar" aria-valuemin="0" aria-valuemax="100" aria-valuenow="${Math.round(100 * (d.disk.total - d.disk.free) / d.disk.total)}" aria-label="Disk used on this runtime"><div class="vs-progress__fill" style="--p:${((d.disk.total - d.disk.free) / d.disk.total).toFixed(3)}"></div></div><small class="vs-num">${size(d.disk.free)} free of ${size(d.disk.total)} on this runtime${d.disk.free / d.disk.total < 0.1 ? ' · almost full' : ''}</small>` : '<small>Disk size could not be read on this run.</small>';
  const local = d.videos.filter(v => v.state === 'local'), arch = d.videos.filter(v => v.state !== 'local');
  const dis = !dr.connected, why = dr.reason || '';
  const vrow = v => `<tr><td><b>${esc(v.title)}</b><small>${esc(v.id.split('/')[0])}</small></td><td>${v.state === 'local' ? chipH(v.open ? 'Open' : 'Loaded', v.open ? 'ok' : 'neutral', 'stodisk') : chipH(v.state === 'drive' ? 'On Drive only' : v.state === 'damaged' ? 'Manifest damaged' : 'Restoring', v.state === 'drive' ? 'info' : v.state === 'damaged' ? 'bad' : 'warn', v.state === 'drive' ? 'cloud' : v.state === 'damaged' ? 'warn' : 'stosync')}</td><td class="vs-num">${size(v.size)}</td><td class="vs-num">${v.state === 'local' && !v.open ? v.idle_min + ' min' : v.open ? 'in use' : ''}</td>
    <td>${v.state === 'local' ? `<button class="vs-btn vs-btn--secondary vs-btn--sm" type="button" data-arch="${esc(v.id)}"${v.open || dis || v.broken || d.busy && v.open ? ` aria-disabled="true" data-vs-tip="${esc(v.open ? 'This video is open. Open another one first.' : v.broken ? 'The project file cannot be read.' : why)}"` : ''}>Archive</button>` : ''}</td></tr>`;
  const mrow = m => { if (m.pinned) return `<tr data-pinned="${m.kind}"><td><b>${esc(m.label)}</b><small>${m.loaded ? (m.mb != null ? `${Math.round(m.mb)} MB of GPU memory` : 'GPU memory not measured on this run') : 'Loading at start…'}${m.load_s != null ? ` · loaded in ${m.load_s} s` : ''}</small></td><td>${m.loading ? chipH('Loading…', 'warn', 'stosync') : chipH('Always on', 'ok', 'lock', 'Always loaded: the app needs it for every check.')}</td><td colspan="3"><small class="pin-why">${xi('lock', 12)} Always loaded: the app needs it for every check. It is never unloaded.</small></td></tr>`;
    const cfg = p.models[m.kind]; return `<tr><td><b>${esc(m.label)}</b><small>${m.loaded ? (m.mb != null ? `${Math.round(m.mb)} MB of GPU memory` : 'GPU memory not measured on this run') : 'Not loaded. Loads when needed.'}${m.load_s != null ? ` · loaded in ${m.load_s} s` : ''}</small></td><td>${m.loading ? chipH('Loading…', 'warn', 'stosync') : m.loaded ? chipH('Loaded', 'ok', 'check') : chipH('Not loaded', 'neutral', 'stodisk')}</td>
    <td>${num('sto-mi-' + m.kind, cfg.idle_minutes, m.label + ' idle minutes', 240)}</td><td>${seg3('sto-mp-' + m.kind, m.label + ' policy', cfg.policy, POL)}</td><td><button class="vs-btn vs-btn--secondary vs-btn--sm" type="button" data-unl="${m.kind}"${!m.loaded || d.busy ? ` aria-disabled="true" data-vs-tip="${esc(!m.loaded ? 'Already unloaded' : 'A job is running. Unload after it finishes.')}"` : ''}>Unload now</button></td></tr>`; };
  c.innerHTML = `<div class="stk">
    <section class="card2" aria-label="Drive and disk"><div class="row"><div class="tx"><b>Drive copy ${VS.infoBtn('Work happens on this runtime\'s disk and is copied to Drive in the background. The count below is files not on Drive yet; the list survives a restart.', 'drive-sync')}</b><small>${dr.connected ? (dr.pending ? `${dr.pending} file${dr.pending === 1 ? '' : 's'} not on Drive yet${Object.keys(dr.per_video).length ? ': ' + Object.entries(dr.per_video).slice(0, 3).map(([k, n]) => esc(k.split('/')[1] || k) + ' (' + n + ')').join(', ') : ''}` : 'Every file is on Drive.') + (dr.last_error ? ` Last problem: ${esc(dr.last_error)}` : '') : esc(dr.reason)}</small></div>${dr.connected ? chipH(dr.pending ? 'Copying' : 'In sync', dr.pending ? 'warn' : 'ok', dr.pending ? 'stosync' : 'check') : chipH('No Drive', 'neutral', 'cloud')}</div>
      <div class="row dk"><div class="tx"><b>This runtime's disk</b>${disk}</div></div></section>
    <section class="card2" aria-label="Videos"><div class="row hd2"><div class="tx"><b>Videos ${VS.infoBtn('Loaded = the files are on this runtime. Archive checks every file on Drive (size and SHA-256) and only then frees the disk. Archived videos stay in your list.', 'storage-card')}</b><small>${local.length} loaded, ${arch.length} on Drive only.</small></div>
      <button class="vs-btn vs-btn--secondary vs-btn--sm" type="button" id="sto-all"${!d.finished.length || dis || d.busy ? ` aria-disabled="true" data-vs-tip="${esc(dis ? why : !d.finished.length ? 'No finished video to archive yet' : 'A job is running')}"` : ''}>Archive all finished (${d.finished.length})</button></div>
      ${d.videos.length ? `<table class="stt" aria-label="Videos on this runtime"><thead><tr><th>Video</th><th>State</th><th>Size here</th><th>Idle</th><th></th></tr></thead><tbody>${d.videos.map(vrow).join('')}</tbody></table>` : '<div class="row"><div class="tx"><small>No videos yet.</small></div></div>'}
      <div class="row"><div class="tx"><b>Idle videos</b><small>Not opened or worked on for this long.</small></div><div class="ctl">${num('sto-vi', p.video_idle_minutes, 'Video idle minutes', 1440)}${seg3('sto-vp', 'Idle video policy', p.auto_archive, POL)}</div></div></section>
    <section class="card2" aria-label="AI models"><div class="row hd2"><div class="tx"><b>AI models ${VS.infoBtn('Unloading frees GPU memory. The voice model loads again the next time it is needed, and the app says so while it loads. Nothing unloads while a job runs. Speech check (Whisper) is small and every check needs it, so it always stays loaded.', 'models-memory')}</b><small>${d.gpu_mb != null ? `GPU memory in use: ${Math.round(d.gpu_mb)} MB.` : 'GPU memory is not measured on this run (no GPU here).'}</small></div><button class="vs-btn vs-btn--secondary vs-btn--sm" type="button" id="sto-unl-all"${d.busy ? ' aria-disabled="true" data-vs-tip="A job is running"' : ''}>Free GPU memory</button></div>
      ${d.models.length ? `<table class="stt" aria-label="AI models"><thead><tr><th>Model</th><th>State</th><th>Unload after idle</th><th>When idle</th><th></th></tr></thead><tbody>${d.models.map(mrow).join('')}</tbody></table>` : '<div class="row"><div class="tx"><small>The AI models are not part of this run.</small></div></div>'}
      <div class="row"><div class="tx"><b>Unload models when the work is done</b><small>Frees them as soon as no job runs, instead of waiting for the idle time.</small></div>${sw('sto-uaw', p.unload_after_work, 'Unload models when the work is done')}</div></section>
    <section class="card2" aria-label="Automatic actions and safety"><div class="row"><div class="tx"><b>Safety</b><small>Nothing is removed while a job runs, while a file is not on Drive yet, or while the video is open. Every automatic action is listed here and in the bell.</small></div></div>
      ${d.events.length ? `<ul class="evl">${d.events.slice().reverse().map(e => `<li data-tone="${e.tone}">${esc(e.text)}</li>`).join('')}</ul>` : '<div class="row"><div class="tx"><small>No automatic actions yet.</small></div></div>'}</section>
    <section class="card2" aria-label="Recently deleted"><div class="row"><div class="tx"><b>Recently deleted</b><small>${d.trash.length ? `${d.trash.length} video${d.trash.length === 1 ? '' : 's'} kept for 30 days.` : 'Nothing deleted.'}</small></div><button class="vs-btn vs-btn--secondary vs-btn--sm" type="button" id="sto-trash">Open</button></div></section>
    <section class="card2" aria-label="If both fail"><div class="row"><div class="tx"><b>If both this runtime and Drive fail ${VS.infoBtn('Only a downloaded backup zip survives if Colab and Drive are both lost. The zip contains manifest.json with every file size and SHA-256.', 'backup-last-resort')}</b><small>Only a backup zip you downloaded survives. Download one now, or turn on a gentle reminder.</small></div><div class="ctl"><button class="vs-btn vs-btn--secondary vs-btn--sm" type="button" id="sto-bk">Download backup now</button></div></div>
      <div class="row"><div class="tx"><b>Remind me to download a backup</b><small>A quiet reminder now and then. Off by default.</small></div>${sw('sto-rem', p.backup_reminder, 'Remind me to download a backup')}</div></section></div>`;
  VS.init(c); wireCard(c);
};
function archiveAll() {
  const list = T.d.videos.filter(v => T.d.finished.includes(v.id)), tot = list.reduce((a, v) => a + (v.size || 0), 0);
  const m = dlg('sto-all-d', 'Archive all finished videos', `<h3>Archive ${list.length} finished video${list.length === 1 ? '' : 's'}?</h3><p>Each one is copied to Drive and read back (size and SHA-256) before its local copy is removed. A video whose copy cannot be verified stays on this runtime. Together they free <b>${esc(size(tot))}</b> here.</p>
    <ul class="trl">${list.map(v => `<li><span><b>${esc(v.title)}</b><small>${esc(v.id.split('/')[0])}</small></span><span class="vs-num">${esc(size(v.size))}</span></li>`).join('')}</ul><p class="msg" role="alert" hidden></p>
    <div class="vs-working" id="sto-all-w" hidden role="status"><span class="vs-working__eq" aria-hidden="true"><i></i><i></i><i></i><i></i><i></i></span><span>Copying and checking files on Drive…</span><span class="vs-working__t"></span></div>
    <div class="acts"><button class="vs-btn vs-btn--ghost" type="button" data-vs-close id="sto-all-x">Cancel</button><button class="vs-btn vs-btn--primary" type="button" id="sto-all-go">${xi('cloud', 14)}<span>Archive ${list.length}</span></button></div>`);
  VS.open(m, document.activeElement); const go = m.querySelector('#sto-all-go'), w = m.querySelector('#sto-all-w');
  go.onclick = async () => { go.disabled = true; m.querySelector('#sto-all-x').disabled = true; VS.working(w, true); const r = await Studio.archiveJob(list.map(v => v.id), tickText(w, list.length)); if (!r.ok && !r.done) note(m, r.error, 1); VS.working(w, false); go.disabled = false; m.querySelector('#sto-all-x').disabled = false; if (!r.ok) return; VS.close(m); toast(r.failed.length ? 'warn' : 'ok', `Archived ${r.done.length} of ${r.asked}`, r.failed.length ? r.failed.map(f => f.error).join(' ') : 'Drive holds an exact copy of each.'); ST.settingsLoad(); };
}
function wireCard(c) {
  const dis = b => b.getAttribute('aria-disabled') === 'true';
  const save = async patch => { Studio.save && Studio.save('saving'); const r = await act({op: 'sto_prefs', patch}).catch(() => ({ok: false, error: 'The app did not answer.'})); if (!r.ok) { Studio.save && Studio.save('error', null, r.error); toast('bad', 'Not saved', r.error); ST.settingsLoad(); return false; } Studio.save && Studio.save('ok'); T.d.prefs = r.prefs; return true; };
  const numSave = (id, mk) => { const e = c.querySelector('#' + id); if (!e) return; e.addEventListener('change', async () => { const n = Math.round(+e.value); if (!(n >= 1)) { toast('bad', 'Minutes must be 1 or more'); ST.settingsPaint(); return; } await save(mk(n)); }); };
  numSave('sto-vi', n => ({video_idle_minutes: n}));
  ['voice', 'checker', 'aligner'].forEach(k => { numSave('sto-mi-' + k, n => ({models: {[k]: {idle_minutes: n}}})); const s = c.querySelector('#sto-mp-' + k); s && s.addEventListener('vs:change', ev => save({models: {[k]: {policy: ev.detail.value}}})); });
  const vp = c.querySelector('#sto-vp'); vp && vp.addEventListener('vs:change', ev => save({auto_archive: ev.detail.value}));
  const uaw = c.querySelector('#sto-uaw'); uaw && uaw.addEventListener('change', () => save({unload_after_work: uaw.checked}));
  const rem = c.querySelector('#sto-rem'); rem && rem.addEventListener('change', () => save({backup_reminder: rem.checked}));
  c.querySelectorAll('[data-arch]').forEach(b => b.onclick = () => { if (dis(b)) return; const v = T.d.videos.find(x => x.id === b.dataset.arch); ST.archive({id: v.id, title: v.title, bytes: v.size}); });
  c.querySelectorAll('[data-unl]').forEach(b => b.onclick = async () => { if (dis(b)) return; VS.busy(b, true); const r = await act({op: 'sto_unload', kind: b.dataset.unl}).catch(() => ({ok: false, error: 'The app did not answer.'})); VS.busy(b, false); if (!r.ok) { toast('bad', 'Not unloaded', r.error); return; } toast('ok', 'Unloaded', r.freed_mb ? `Freed ${Math.round(r.freed_mb)} MB of GPU memory.` : 'It loads again when needed.'); ST.settingsLoad(); });
  const ua = c.querySelector('#sto-unl-all'); ua && (ua.onclick = async () => { if (dis(ua)) return; VS.busy(ua, true); const r = await act({op: 'sto_unload_all'}).catch(() => ({ok: false, error: 'The app did not answer.'})); VS.busy(ua, false); if (!r.ok) toast('bad', 'Not unloaded', r.error); else toast('ok', 'GPU memory freed', (r.freed_mb ? `Freed ${Math.round(r.freed_mb)} MB. ` : '') + 'The big models load again when needed; the speech check stays loaded.'); ST.settingsLoad(); });
  const all = c.querySelector('#sto-all'); all && (all.onclick = () => { if (dis(all)) return; archiveAll(); });
  const tr = c.querySelector('#sto-trash'); tr && (tr.onclick = () => ST.trash());
  const bk = c.querySelector('#sto-bk'); bk && (bk.onclick = () => { try { localStorage.setItem('vs-settings-sec', 'backup'); } catch (e) { /* no storage */ } Studio.go('settings'); });
}
document.addEventListener('studio:storage-changed', () => { if (document.getElementById('sto-card')) ST.settingsLoad(); });
document.addEventListener('studio:conn', () => { if (!up()) { const c = document.getElementById('sto-idle'); if (c) c.remove(); idleShown = ''; delete document.body.dataset.idle; } });          // R11: the server cannot act while it is away, so the card is not left up with dead buttons

// ------------------------------------------------------------------ Files panel (Video home)
const MISS = [['audio/', 'Audio is made on the Voice step.'], ['subtitles.srt', 'Subtitles are made after the audio check.'], ['final.mp4', 'The final render is made on the Render step.'], ['draft.mp4', 'No draft render yet.']];
const F = {id: null, d: null, html: '', note: '', opts: {media: false, audio: false, renders: false}};
ST.filesHtml = () => `<div class="grp" id="vh-files"><div class="vs-cap sec">Files ${VS.infoBtn('Every file of this video. The tick says the same file (same size) is on Drive. Download one file, or export the project as a zip (the zip includes manifest.json).', 'files-panel')}</div><div id="vh-files-b">${F.html || '<div class="vs-skel" style="height:60px"></div>'}</div></div>`;
ST.filesMount = async (root, force) => {
  const b = root && root.querySelector('#vh-files-b'); if (!b) return;
  const cur = Studio.state && Studio.state(), vid = cur && cur.current;
  if (!force && F.t && F.vid === vid && Date.now() - F.t < 5000 && F.html) { b.innerHTML = F.html; VS.init(b); wireFiles(b, root); fitNames(b); const nn = b.querySelector('#vh-fn'); if (nn && F.note) nn.innerHTML = F.note; return; }       // a state poll must not hit Drive every second
  F.t = Date.now(); F.vid = vid;
  try { const r = await act({op: 'sto_files'}); if (!r.ok) throw new Error(r.error); F.d = r; F.id = r.id; } catch (e) { b.innerHTML = `<p class="note">The file list could not be loaded. <button class="vs-btn vs-btn--ghost vs-btn--sm" type="button" data-fretry>Try again</button></p>`; const t = b.querySelector('[data-fretry]'); t && (t.onclick = () => ST.filesMount(root)); return; }
  const d = F.d, drv = d.drive, local = d.state === 'local';
  const have = new Set(d.files.map(f => f.path)), miss = local ? MISS.filter(([k]) => ![...have].some(h => h === k || h.startsWith(k))) : [];
  F.html = `<div class="sf-l">${d.files.map(f => `<div class="sf-r"><span class="sf-n vs-num" title="${esc(f.path)}">${esc(f.path)}</span><span class="sf-s vs-num">${size(f.size)}</span>${f.on_drive == null ? `<span class="sf-t" data-vs-tip="No Drive folder is connected to this run">${xi('cloud', 14)}</span>` : f.on_drive ? `<span class="sf-t ${f.verified ? 'ok' : 'size'}" data-vs-tip="${f.verified ? 'Verified on Drive: size and content match' : 'Same size on Drive. Press Verify on Drive to compare the content.'}" aria-label="${f.verified ? 'Verified on Drive' : 'Same size on Drive, content not checked'}">${xi('check', 14)}</span>` : `<span class="sf-t warn" data-vs-tip="Not on Drive yet. It copies in the background." aria-label="Not on Drive yet">${xi('stosync', 14)}</span>`}
      <button class="vs-ibtn vs-ibtn--sm" type="button" data-fcopy="${esc(f.path)}" aria-label="Copy path of ${esc(f.path)}" data-vs-tip="Copy path">${xi('copy', 14)}</button><button class="vs-ibtn vs-ibtn--sm" type="button" data-fdl="${esc(f.path)}" aria-label="Download ${esc(f.path)}"${local ? ' data-vs-tip="Download"' : ' aria-disabled="true" data-vs-tip="On Drive only: open the video to copy it back first"'}>${xi('download', 14)}</button></div>`).join('') || '<p class="note">No files yet.</p>'}
    ${miss.map(([k, why]) => `<div class="sf-r gone"><span class="sf-n vs-num" title="${esc(k)}">${esc(k)}</span><span class="sf-s">${esc(why)}</span></div>`).join('')}</div>
    <div class="sf-x"><div class="sf-o" role="group" aria-label="Extras for the zip">${[['media', 'Pictures and clips'], ['audio', 'Audio'], ['renders', 'Rendered videos']].map(([k, t]) => `<label class="vs-check"><input type="checkbox" data-fo="${k}" ${F.opts[k] ? 'checked' : ''}><span class="vs-check__box"></span><span>${t}</span></label>`).join('')}</div>
      <button class="vs-btn vs-btn--secondary vs-btn--sm" type="button" id="vh-fzip"${local ? '' : ' aria-disabled="true" data-vs-tip="On Drive only: open the video first"'}>${xi('download', 14)}<span>Export video as zip</span></button><button class="vs-btn vs-btn--ghost vs-btn--sm" type="button" id="vh-fver"${drv ? '' : ' aria-disabled="true" data-vs-tip="No Drive folder is connected to this run"'}>${xi('shield', 14)}<span>Verify on Drive</span></button></div><p class="note" id="vh-fn" role="status" aria-live="polite"></p>`;
  b.innerHTML = F.html; VS.init(b); wireFiles(b, root); fitNames(b);
};
function wireFiles(b, root) {
  const n = b.querySelector('#vh-fn'), dis = e => e.getAttribute('aria-disabled') === 'true'; if (n) new MutationObserver(() => { F.note = n.innerHTML; }).observe(n, {childList: true, characterData: true, subtree: true});
  b.querySelectorAll('[data-fo]').forEach(i => i.onchange = () => { F.opts[i.dataset.fo] = i.checked; });
  b.querySelectorAll('[data-fdl]').forEach(x => x.onclick = async () => { if (dis(x)) return; VS.busy(x, true); const r = await act({op: 'sto_download', id: F.id, path: x.dataset.fdl}).catch(() => ({ok: false, error: 'The app did not answer.'})); VS.busy(x, false); if (!r.ok) { n.textContent = r.error; return; } const a = document.createElement('a'); a.href = fileURL(r.file); a.download = r.name; document.body.appendChild(a); a.click(); a.remove(); n.textContent = `Downloading ${r.name} (${size(r.size)})`; });
  b.querySelectorAll('[data-fcopy]').forEach(x => x.onclick = () => copyText(((F.d.folder || '') + '/' + x.dataset.fcopy), 'the path'));
  const z = b.querySelector('#vh-fzip'); z.onclick = async () => { if (dis(z)) return; VS.busy(z, true); n.textContent = 'Making the zip…'; const r = await act({op: 'sto_export', id: F.id, include: Object.keys(F.opts).filter(k => F.opts[k])}).catch(() => ({ok: false, error: 'The app did not answer.'})); VS.busy(z, false); if (!r.ok) { n.textContent = r.error; return; } n.innerHTML = `Zip ready: ${esc(r.name)} · ${size(r.bytes)} · ${r.files} files. <a class="vs-btn vs-btn--secondary vs-btn--sm" href="${fileURL(r.file)}" download="${esc(r.name)}" style="text-decoration:none;margin-left:6px">Download</a>`; };
  const v = b.querySelector('#vh-fver'); v.onclick = async () => { if (dis(v)) return; VS.busy(v, true); n.textContent = 'Reading the files back from Drive…'; const r = await act({op: 'sto_verify', id: F.id}).catch(() => ({ok: false, error: 'The app did not answer.'})); VS.busy(v, false); if (!r.ok) { n.textContent = r.error; return; } const bad = r.files.filter(f => !f.on_drive); n.textContent = bad.length ? `${bad.length} file${bad.length === 1 ? '' : 's'} not on Drive yet or different: ${bad.slice(0, 3).map(f => f.path).join(', ')}.` : `Drive verified: all ${r.files.length} files match (size and content).`; F.d = r; };
}
function fitNames(b) {                                                  // shorten each name in the MIDDLE only as far as the column needs, so the tail (p01.wav) always stays
  b.querySelectorAll('.sf-n').forEach(el => { const full = el.getAttribute('title') || el.textContent; el.textContent = full; if (el.scrollWidth <= el.clientWidth + 1) return;
    let lo = 4, hi = full.length; while (lo < hi - 1) { const mid_ = (lo + hi) >> 1; el.textContent = mid(full, mid_); if (el.scrollWidth <= el.clientWidth + 1) lo = mid_; else hi = mid_; } el.textContent = mid(full, lo); });
}
ST.fitNames = fitNames;
window.addEventListener('resize', () => { const b = document.getElementById('vh-files-b'); if (b) fitNames(b); });
Studio.homeTitle = Studio.homeTitle || null;
})();
