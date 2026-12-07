// Shared helpers of the full-screen editors (Card v3-10, Diagram v3-11). Loaded in front of each page script (card_ui.py / diagram_ui.py); idempotent: window.EditorKit is made once.
// Only pure helpers live here (no page state): escaping, file URLs, clipboard, downloads, JSON fence stripping, key guard, linear undo/redo history.
(function () {
  if (window.EditorKit) return;
  const esc = s => String(s == null ? '' : s).replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
  const base = () => ((window.gradio_config && window.gradio_config.root) || location.origin).replace(/\/$/, '');
  const fileURL = p => p ? base() + '/gradio_api/file=' + p.split('/').map(encodeURIComponent).join('/') : '';
  const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
  const hhmm = t => new Date((t || Date.now() / 1000) * 1000).toTimeString().slice(0, 5);
  const stripFence = t => { t = String(t).trim(); const m = t.match(/^```(?:json)?\s*([\s\S]*?)\s*```$/i); return m ? m[1] : t; };
  const typingIn = t => !!(t && t.matches && t.matches('input:not([type=range]):not([type=checkbox]),textarea,[contenteditable],[role=combobox]'));
  const download = (blob, name) => { const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = name; document.body.appendChild(a); a.click(); setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 500); };
  const toast = (kind, title, text, o) => window.Studio && window.Studio.toast && window.Studio.toast(Object.assign({kind, title, text: text || ''}, o || {}));
  async function clip(t, what, key) {
    try { await navigator.clipboard.writeText(t); toast('ok', 'Copied ' + what, '', {key}); } catch (e) {
      const x = document.createElement('textarea'); x.value = t; x.style.cssText = 'position:fixed;left:0;top:0;opacity:.01'; document.body.appendChild(x); x.select(); let ok = false;
      try { ok = document.execCommand('copy'); } catch (e2) { } x.remove(); toast(ok ? 'ok' : 'error', ok ? 'Copied ' + what : 'Copy was blocked by the browser', ok ? '' : 'Select the text and copy it by hand.', {key});
    }
  }
  // Linear history of JSON snapshots: push(json) after a change; undo()/redo() return the snapshot to show or null. `limit` steps are kept.
  function history(limit, first) {
    const h = {undo: [], redo: [], cur: first};
    h.push = j => { if (j === h.cur) return false; h.undo.push(h.cur); if (h.undo.length > limit) h.undo.shift(); h.cur = j; h.redo = []; return true; };
    h.undoStep = () => { if (!h.undo.length) return null; h.redo.push(h.cur); h.cur = h.undo.pop(); return h.cur; };
    h.redoStep = () => { if (!h.redo.length) return null; h.undo.push(h.cur); h.cur = h.redo.pop(); return h.cur; };
    return h;
  }
  window.EditorKit = {esc, base, fileURL, clamp, hhmm, stripFence, typingIn, download, clip, toast, history};
})();
