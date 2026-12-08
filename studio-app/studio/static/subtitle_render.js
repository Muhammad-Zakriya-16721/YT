// Caption renderer of the Subtitles page (v3-13). Draws ONE cue of a flat SubtitleStyle onto a canvas context the way libass draws the final video (studio/ass.py): this is the LIVE
// preview (no round trip); the page shows a real libass frame from the server as soon as the picture is still. Rules copied from ass.py + libass:
//  - the ASS font size is a CELL height: winAscent + winDescent = size, so the em in pixels is size * upm / (winAscent + winDescent) (numbers come from the font files: subtitle_api.fonts_json);
//  - line height = size; bottom/top/middle anchors with margin_v; text centred; sizes are pixels at 1080 on the short side (scale = min(W,H) / 1080);
//  - outline = stroke of width 2 x outline (round joins) under the fill; shadow = the outline+fill shape moved (shadow, shadow) in black at 65 % (BackColour alpha 0x5A);
//  - box = one rectangle per line, padding = box.padding, colour = box.color at box.opacity;
//  - highlight "word": a word takes the highlight colour when it starts and keeps it until the cue ends; "karaoke": the colour fills the word (and the space after it) left to right over its slot;
//  - fade: \fad(ms, ms) at the cue start and end, times of the cue and of its words shifted by style.shift.
// Pure functions: no DOM state besides FontFace registration.
(function () {
  if (window.SubRender) return;
  const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
  const loaded = {};
  const fam = f => 'vsub-' + String(f).replace(/[^A-Za-z0-9]+/g, '_');
  const key = (bold, italic) => italic ? (bold ? 'bi' : 'i') : (bold ? 'b' : 'r');
  // fonts: {family: {r|b|i|bi: {path, upm, wa, wd}}}; fileURL turns a path into a URL the browser can load
  function ensureFonts(fonts, fileURL) {
    const jobs = [];
    Object.keys(fonts).forEach(f => Object.keys(fonts[f]).forEach(k => {
      const id = f + '|' + k; if (loaded[id]) return;
      const face = new FontFace(fam(f), `url("${fileURL(fonts[f][k].path)}")`, {weight: k.includes('b') ? '700' : '400', style: k.includes('i') ? 'italic' : 'normal'});
      loaded[id] = face.load().then(ff => { document.fonts.add(ff); return true; }).catch(() => false);
      jobs.push(loaded[id]);
    }));
    return Promise.all(jobs);
  }
  // The file libass would use for this style: the exact variant, else the same family with the nearest weight (the missing italic or bold is synthesised, in the browser too).
  function pick(fonts, st) {
    const f = fonts[st.font]; const known = !!f;
    const order = [key(st.bold, st.italic), key(st.bold, false), 'r', 'b'];
    const m = known ? (order.map(k => f[k]).find(Boolean) || Object.values(f)[0]) : {upm: 2048, wa: 1901, wd: 483};      // DejaVu Sans numbers: what libass falls back to
    return {css: known ? '"' + fam(st.font) + '"' : 'sans-serif', upm: m.upm, wa: m.wa, wd: m.wd, known};
  }
  const rgba = (hex, a) => { const h = String(hex || '#000000').replace('#', ''); return `rgba(${parseInt(h.slice(0, 2), 16)},${parseInt(h.slice(2, 4), 16)},${parseInt(h.slice(4, 6), 16)},${a})`; };

  // Where the caption block sits for `lines` text lines, in logical pixels of a W x H frame.
  function layout(st, W, H, n, size) {
    const sc = Math.min(W, H) / 1080, mv = st.margin_v * sc, hh = n * size;
    const top = st.position === 'bottom' ? H - mv - hh : st.position === 'top' ? mv : (H - hh) / 2;
    return {top, hh, sc};
  }

  // paint(ctx, W, H, o): ctx is already scaled so 1 unit = 1 logical pixel of the W x H frame; o.k = device pixels per logical pixel (for the canvas shadow offset).
  // o: {st, cue [start, end, lines, w0, n], words, t, fonts, alpha}. Returns {rect: [x0, y0, x1, y1], size, widths} (the block in logical pixels) or null when no cue is on.
  function paint(ctx, W, H, o) {
    const st = o.st, cue = o.cue; if (!cue) return null;
    const sc = Math.min(W, H) / 1080, size = st.size * sc, fi = pick(o.fonts, st), emPx = size * fi.upm / (fi.wa + fi.wd);
    const lines = cue[2].map(l => st.uppercase ? l.toUpperCase() : l), n = lines.length;
    const a0 = cue[0] + st.shift, a1 = cue[1] + st.shift, t = o.t;
    let alpha = o.alpha == null ? 1 : o.alpha;
    if (t != null && st.fade_ms) { const f = st.fade_ms / 1000; alpha *= clamp(Math.min((t - a0) / f, (a1 - t) / f), 0, 1); }
    const {top} = layout(st, W, H, n, size), asc = size * fi.wa / (fi.wa + fi.wd);
    ctx.save();
    ctx.font = `${st.italic ? 'italic ' : ''}${st.bold ? 700 : 400} ${emPx}px ${fi.css}, sans-serif`;
    ctx.textBaseline = 'alphabetic'; ctx.textAlign = 'left'; ctx.lineJoin = 'round'; ctx.miterLimit = 2; ctx.fontKerning = 'normal';
    const hl = st.highlight_mode !== 'none', kar = st.highlight_mode === 'karaoke', k = o.k || 1;
    const ow = st.box.enabled ? st.box.padding * sc : st.outline_width * sc, sh = st.shadow * sc;
    const widths = lines.map(l => ctx.measureText(l).width);
    let wi = cue[3], x0min = W, x1max = 0;
    lines.forEach((line, li) => {
      const w = widths[li], x = (W - w) / 2, lt = top + li * size, by = lt + asc;
      x0min = Math.min(x0min, x - ow); x1max = Math.max(x1max, x + w + ow);
      ctx.globalAlpha = alpha;
      // shadow + outline (or box): one opaque shape, the canvas shadow API gives the soft-less shadow at 65 %
      ctx.save();
      ctx.shadowColor = sh > 0 ? 'rgba(0,0,0,.647)' : 'transparent'; ctx.shadowOffsetX = sh * k; ctx.shadowOffsetY = sh * k; ctx.shadowBlur = 0;
      if (st.box.enabled) { ctx.fillStyle = rgba(st.box.color, st.box.opacity); ctx.fillRect(x - ow, lt - ow, w + 2 * ow, size + 2 * ow); }
      else if (ow > 0) { ctx.strokeStyle = st.outline_color; ctx.lineWidth = 2 * ow; ctx.strokeText(line, x, by); ctx.fillStyle = st.outline_color; ctx.fillText(line, x, by); }
      else if (sh > 0) { ctx.fillStyle = st.text_color; ctx.fillText(line, x, by); }
      ctx.restore();
      ctx.globalAlpha = alpha;
      ctx.fillStyle = st.text_color; ctx.fillText(line, x, by);                                             // words not yet spoken (SecondaryColour)
      if (hl && t != null) {                                                                                  // highlight pass: one clip per line, from the left edge to the fill edge
        const toks = line.split(' '); let edge = x - 1, pre = 0, full = true, curTok = 0;
        for (let j = 0; j < toks.length; j++, wi++) {
          const wd = o.words[wi]; if (!wd) { full = false; wi += toks.length - j; break; }
          const seg = ctx.measureText(toks[j] + (j < toks.length - 1 ? ' ' : '')).width, ws = wd[1] + st.shift;
          const nx = o.words[wi + 1] && wi + 1 < cue[3] + cue[4] ? o.words[wi + 1][1] + st.shift : a1, slot = Math.max(0.01, nx - ws);
          const f = t < ws ? 0 : kar ? clamp((t - ws) / slot, 0, 1) : 1;
          if (f <= 0) { full = false; wi += toks.length - j; break; }
          edge = x + pre + seg * f; pre += seg; curTok = j;
          if (f < 1) { full = false; wi += toks.length - j; break; }
        }
        if (edge > x) {
          ctx.save(); ctx.beginPath(); ctx.rect(x - 2, lt - size, (full ? w + 4 : edge - x + 2), size * 3); ctx.clip();
          ctx.fillStyle = st.highlight_color; ctx.fillText(line, x, by); ctx.restore();
        }
      } else wi += line.split(' ').length;
    });
    ctx.restore();
    return {rect: [x0min, top, x1max, top + n * size], size, widths};
  }

  window.SubRender = {ensureFonts, pick, paint, layout, fam, key};
})();
