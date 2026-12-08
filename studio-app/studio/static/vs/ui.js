/* VS UI kit behaviour. One IIFE, one global (window.VS). Vanilla, no deps.
   Auto-wires [data-vs="select|tabs|seg|stepper"], [data-vs-icon], [data-vs-tip], [data-vs-open|close|popover].
   Overlays render into one body-level .vs-layer (position:fixed) so they escape overflow:hidden parents. */
(function () {
  'use strict';
  if (window.VS) return;

  var doc = document, mq = window.matchMedia('(prefers-reduced-motion: reduce)');
  var uid = 0;
  function id(p) { return 'vs-' + p + '-' + (++uid); }
  function $(s, r) { return (r || doc).querySelector(s); }
  function $$(s, r) { return Array.prototype.slice.call((r || doc).querySelectorAll(s)); }
  var forcedMotion = null;
  var motionMode = 'system';
  // Gradio rewrites every selector inside an @media block, so the kit's `@media (prefers-reduced-motion)` token rule never matches in the app. In System mode the attribute is therefore set from the media query here.
  function applyMotion() { doc.documentElement.setAttribute('data-vs-motion', motionMode === 'system' && mq.matches ? 'reduce' : motionMode); }
  function reduced() { return forcedMotion == null ? mq.matches : forcedMotion; }
  function tok(n) { return getComputedStyle(doc.documentElement).getPropertyValue(n).trim(); }
  function ms(s) { s = String(s).trim(); return /ms$/.test(s) ? parseFloat(s) : parseFloat(s) * 1000 || 0; }
  function dur(el) { // longest computed transition (ms), so close timers follow CSS, incl. reduced motion
    var cs = getComputedStyle(el), a = cs.transitionDuration.split(','), d = cs.transitionDelay.split(','), m = 0;
    for (var i = 0; i < a.length; i++) m = Math.max(m, ms(a[i]) + ms(d[i % d.length]));
    return m;
  }
  function el(tag, cls, html) { var e = doc.createElement(tag); if (cls) e.className = cls; if (html != null) e.innerHTML = html; return e; }
  function emit(node, name, detail) { node.dispatchEvent(new CustomEvent(name, { bubbles: true, detail: detail })); }

  /* ---------- icons (24px grid, stroke) ---------- */
  var ICONS = {
    play: '<path d="M8 5.5v13l11-6.5z" fill="currentColor"/>',
    pause: '<rect x="6.5" y="5" width="3.8" height="14" rx="1" fill="currentColor"/><rect x="13.7" y="5" width="3.8" height="14" rx="1" fill="currentColor"/>',
    stop: '<rect x="6" y="6" width="12" height="12" rx="2" fill="currentColor"/>',
    copy: '<rect x="8.5" y="8.5" width="11" height="11" rx="2"/><path d="M15.5 8.5V6.5a2 2 0 0 0-2-2h-7a2 2 0 0 0-2 2v7a2 2 0 0 0 2 2h2"/>',
    check: '<path d="M5 12.5l4.5 4.5L19 7.5"/>',
    chevron: '<path d="M6 9l6 6 6-6"/>',
    plus: '<path d="M12 5v14M5 12h14"/>',
    minus: '<path d="M5 12h14"/>',
    close: '<path d="M6 6l12 12M18 6L6 18"/>',
    info: '<circle cx="12" cy="12" r="8.5"/><path d="M12 11v5.2"/><circle cx="12" cy="7.8" r=".6" fill="currentColor"/>',
    retry: '<path d="M19 12a7 7 0 1 1-2.1-5"/><path d="M19 4.5v4h-4"/>',
    /* status glyphs: shape carries meaning, not only colour (WCAG 1.4.1) */
    unreviewed: '<circle cx="12" cy="12" r="7.5"/>',
    reviewed: '<circle cx="12" cy="12" r="8"/><path d="M8.3 12.3l2.6 2.6 4.8-5"/>',
    flagged: '<path d="M12 4.5l8.5 14.5h-17z"/><path d="M12 10v4"/><circle cx="12" cy="16.4" r=".5" fill="currentColor"/>',
    needs: '<rect x="4.5" y="4.5" width="15" height="15" rx="2"/><path d="M9.8 9.6a2.3 2.3 0 1 1 3.3 2c-.7.4-1.1.8-1.1 1.6"/><circle cx="12" cy="16.3" r=".5" fill="currentColor"/>',
    blocked: '<path d="M8.6 4h6.8L20 8.6v6.8L15.4 20H8.6L4 15.4V8.6z"/><path d="M8.5 12h7"/>',
    stale: '<circle cx="12" cy="12" r="8"/><path d="M12 8v4.2l2.8 1.6"/>',
    bell: '<path d="M6.5 16.5V11a5.5 5.5 0 0 1 11 0v5.5l1.5 2h-14z"/><path d="M10 20.5a2 2 0 0 0 4 0"/>',
    gear: '<circle cx="12" cy="12" r="3"/><path d="M12 3.5v2.3M12 18.2v2.3M3.5 12h2.3M18.2 12h2.3M6 6l1.6 1.6M16.4 16.4L18 18M18 6l-1.6 1.6M7.6 16.4L6 18"/>'
  };
  function icon(name, size) {
    return '<svg class="vs-i" viewBox="0 0 24 24" aria-hidden="true" focusable="false"' + (size ? ' style="width:' + size + 'px;height:' + size + 'px"' : '') + '>' + (ICONS[name] || '') + '</svg>';
  }

  /* ---------- layer + overlay helpers ---------- */
  var layer;
  function getLayer() { if (!layer) { layer = el('div', 'vs-layer'); layer.setAttribute('data-vs-layer', ''); doc.body.appendChild(layer); } return layer; }
  function showEl(e) { e.hidden = false; void e.offsetWidth; e.setAttribute('data-open', ''); }
  function hideEl(e, done) {
    e.removeAttribute('data-open');
    clearTimeout(e._ht);
    e._ht = setTimeout(function () { if (!e.hasAttribute('data-open')) { e.hidden = true; if (done) done(); } }, dur(e.classList.contains('vs-modal') ? $('.vs-dialog', e) : e) + 30);
  }
  function place(anchor, pop, o) {
    o = o || {};
    var r = anchor.getBoundingClientRect(), gap = o.gap == null ? 6 : o.gap, vw = innerWidth, vh = innerHeight, maxH = o.maxH || 320;
    pop.style.maxHeight = ''; if (o.match) pop.style.minWidth = r.width + 'px';
    var ph = Math.min(pop.offsetHeight, maxH), pw = pop.offsetWidth;
    var below = vh - r.bottom - gap - 8, above = r.top - gap - 8;
    var side = o.prefer === 'top' ? (above >= ph || above >= below ? 'top' : 'bottom') : (below >= ph || below >= above ? 'bottom' : 'top');
    var avail = side === 'bottom' ? below : above, h = Math.min(ph, avail);
    if (o.scroll !== false) pop.style.maxHeight = Math.min(maxH, avail) + 'px';
    var left = o.center ? r.left + r.width / 2 - pw / 2 : (o.align === 'end' ? r.right - pw : r.left);
    left = Math.max(8, Math.min(left, vw - pw - 8));
    pop.style.left = left + 'px';
    pop.style.top = (side === 'bottom' ? r.bottom + gap : r.top - gap - h) + 'px';
    pop.dataset.side = side;
    pop.style.transformOrigin = (r.left + r.width / 2 - left) + 'px ' + (side === 'bottom' ? 'top' : 'bottom');
    return side;
  }

  /* ---------- FLIP list helpers (WAAPI, transform+opacity only) ---------- */
  function flip(container, mutate) {
    var kids = Array.prototype.slice.call(container.children), first = new Map();
    kids.forEach(function (k) { first.set(k, k.getBoundingClientRect()); k.getAnimations().forEach(function (a) { a.cancel(); }); });
    mutate();
    if (reduced()) return;
    var d = ms(tok('--vs-d-3')), ease = tok('--vs-ease-out');
    Array.prototype.slice.call(container.children).forEach(function (k) {
      var f = first.get(k), l = k.getBoundingClientRect();
      if (!f) { k.animate([{ opacity: 0, transform: 'translateY(-6px)' }, { opacity: 1, transform: 'none' }], { duration: d, easing: ease }); return; }
      var dx = f.left - l.left, dy = f.top - l.top;
      if (dx || dy) k.animate([{ transform: 'translate(' + dx + 'px,' + dy + 'px)' }, { transform: 'none' }], { duration: d, easing: ease });
    });
  }
  function remove(node, after) {
    var c = node.parentNode;
    if (!c) return;
    var done = false;
    function go() { if (done) return; done = true; flip(c, function () { node.remove(); }); if (after) after(); }      // go also runs on cancel: a flip() of a sibling cancels this exit animation and the node used to stay on screen for good (stale toasts)
    if (reduced()) { node.remove(); if (after) after(); return; }
    node.style.pointerEvents = 'none';
    var anim = node.animate([{ opacity: 1, transform: 'none' }, { opacity: 0, transform: 'translateX(-8px)' }], { duration: ms(tok('--vs-d-exit')) + 40, easing: tok('--vs-ease-in'), fill: 'forwards' });
    anim.onfinish = go; anim.oncancel = go;
  }

  /* ---------- Select (APG select-only combobox) ---------- */
  var openSelect = null;
  function initSelect(root) {
    var btn = $('.vs-select__btn', root), list = $('.vs-list', root);
    if (!btn || !list) return;
    root._vs = 1;
    var valEl = $('.vs-select__val', root);
    if (!$('.vs-list__in', list)) { // wrap options so the highlight can be positioned inside the scroller
      var inn = el('div', 'vs-list__in'); while (list.firstChild) inn.appendChild(list.firstChild); list.appendChild(inn);
    }
    var inner = $('.vs-list__in', list), hl = el('div', 'vs-list__hl'); inner.insertBefore(hl, inner.firstChild);
    var opts = $$('[role="option"]', inner), active = -1, cur = -1, buf = '', bt;
    list.id = list.id || id('lb'); list.classList.add('vs-pop');
    list.setAttribute('role', 'listbox'); list.hidden = true;
    btn.setAttribute('role', 'combobox'); btn.setAttribute('aria-haspopup', 'listbox'); btn.setAttribute('aria-expanded', 'false'); btn.setAttribute('aria-controls', list.id);
    var lab = $('.vs-select__label', root);
    if (lab) { lab.id = lab.id || id('sl'); btn.setAttribute('aria-labelledby', lab.id + ' ' + (valEl.id = valEl.id || id('sv'))); list.setAttribute('aria-labelledby', lab.id); }
    opts.forEach(function (o) {
      o.id = o.id || id('o'); o.classList.add('vs-opt'); o.setAttribute('aria-selected', 'false');
      if (!$('.vs-i', o)) o.insertAdjacentHTML('beforeend', icon('check'));
      if (o.hasAttribute('data-selected')) cur = opts.indexOf(o);
    });
    function text(o) { if (o.hasAttribute('data-label')) return o.getAttribute('data-label'); var c = o.cloneNode(true); $$('small,svg', c).forEach(function (x) { x.parentNode.removeChild(x); }); return c.textContent.trim(); }
    function enabled(i) { return opts[i] && opts[i].getAttribute('aria-disabled') !== 'true'; }
    function render() {
      opts.forEach(function (o, i) { if (i === cur) o.setAttribute('data-selected', ''); else o.removeAttribute('data-selected'); });
      if (cur >= 0) { valEl.textContent = text(opts[cur]); valEl.removeAttribute('data-empty'); root.setAttribute('data-value', opts[cur].getAttribute('data-value') || ''); }
      else { valEl.textContent = root.getAttribute('data-placeholder') || 'Choose'; valEl.setAttribute('data-empty', ''); }
      var h = $('input[type=hidden]', root); if (h) h.value = root.getAttribute('data-value') || '';
    }
    function setActive(i, instant) {
      if (i < 0 || i >= opts.length) return;
      active = i;
      opts.forEach(function (o, k) { o.classList.toggle('is-active', k === i); o.setAttribute('aria-selected', k === i ? 'true' : 'false'); });
      var o = opts[i]; btn.setAttribute('aria-activedescendant', o.id);
      var top = o.offsetTop, bottom = top + o.offsetHeight;
      if (top < list.scrollTop) list.scrollTop = top - 5; else if (bottom > list.scrollTop + list.clientHeight - 5) list.scrollTop = bottom - list.clientHeight + 5;
      if (instant || reduced()) hl.setAttribute('data-instant', ''); else hl.removeAttribute('data-instant');
      hl.style.height = o.offsetHeight + 'px'; hl.style.setProperty('--y', top + 'px'); hl.setAttribute('data-on', '');
    }
    function move(from, dir) { var i = from; do { i += dir; } while (i >= 0 && i < opts.length && !enabled(i)); return i >= 0 && i < opts.length ? i : from; }
    function open(startAt) {
      if (btn.disabled || openSelect === api) return;
      if (openSelect) openSelect.close();
      openSelect = api;
      getLayer().appendChild(list);
      list.hidden = false; list.style.minWidth = ''; place(btn, list, { match: true });
      btn.setAttribute('aria-expanded', 'true');
      setActive(startAt != null ? startAt : (cur >= 0 ? cur : move(-1, 1)), true);
      showEl(list);
      addEventListener('resize', reflow); addEventListener('scroll', reflow, true);
      doc.addEventListener('pointerdown', outside, true);
    }
    function reflow() { if (openSelect === api) place(btn, list, { match: true }); }
    function outside(e) { if (!list.contains(e.target) && !root.contains(e.target)) close(); }
    function close(refocus) {
      if (openSelect !== api) return;
      openSelect = null;
      btn.setAttribute('aria-expanded', 'false'); btn.removeAttribute('aria-activedescendant');
      removeEventListener('resize', reflow); removeEventListener('scroll', reflow, true); doc.removeEventListener('pointerdown', outside, true);
      hideEl(list, function () { hl.removeAttribute('data-on'); });
      if (refocus) btn.focus();
    }
    function commit(i, refocus) {
      if (!enabled(i)) return;
      var changed = i !== cur; cur = i; render(); close(refocus);
      if (changed) emit(root, 'vs:change', { value: opts[i].getAttribute('data-value'), label: text(opts[i]) });
    }
    function typeahead(ch) {
      clearTimeout(bt); bt = setTimeout(function () { buf = ''; }, 600); buf += ch.toLowerCase();
      var base = openSelect === api ? active : cur, cyc = buf.length > 1 && buf.split('').every(function (c) { return c === buf[0]; });
      var q = cyc ? buf[0] : buf, from = (cyc || buf.length === 1) ? base + 1 : Math.max(base, 0), n = opts.length;
      for (var k = 0; k < n; k++) { var i = (from + k + n) % n; if (enabled(i) && text(opts[i]).toLowerCase().indexOf(q) === 0) return i; }
      return -1;
    }
    btn.addEventListener('click', function () { if (openSelect === api) close(); else open(); });
    inner.addEventListener('pointermove', function (e) { var o = e.target.closest('[role=option]'); if (o && enabled(opts.indexOf(o)) && opts.indexOf(o) !== active) setActive(opts.indexOf(o)); });
    list.addEventListener('pointerdown', function (e) { e.preventDefault(); }); // keep focus on the trigger
    inner.addEventListener('click', function (e) { var o = e.target.closest('[role=option]'); if (o) commit(opts.indexOf(o), true); });
    btn.addEventListener('keydown', function (e) {
      var k = e.key, isOpen = openSelect === api;
      if (e.ctrlKey || e.metaKey) return;
      if (!isOpen) {
        if (k === 'ArrowDown' || k === 'Enter' || k === ' ') { e.preventDefault(); open(); }
        else if (k === 'ArrowUp') { e.preventDefault(); open(move(-1, 1)); }
        else if (k === 'Home') { e.preventDefault(); open(move(-1, 1)); }
        else if (k === 'End') { e.preventDefault(); open(move(opts.length, -1)); }
        else if (k.length === 1 && !e.altKey) { var i = typeahead(k); open(i >= 0 ? i : null); }
        return;
      }
      if (k === 'ArrowDown') { e.preventDefault(); if (e.altKey) return; setActive(move(active, 1)); }
      else if (k === 'ArrowUp') { e.preventDefault(); if (e.altKey) commit(active, true); else setActive(move(active, -1)); }
      else if (k === 'Home') { e.preventDefault(); setActive(move(-1, 1)); }
      else if (k === 'End') { e.preventDefault(); setActive(move(opts.length, -1)); }
      else if (k === 'PageDown') { e.preventDefault(); setActive(Math.min(opts.length - 1, active + 10)); }
      else if (k === 'PageUp') { e.preventDefault(); setActive(Math.max(0, active - 10)); }
      else if (k === 'Enter' || k === ' ') { e.preventDefault(); commit(active, true); }
      else if (k === 'Tab') { commit(active, false); }
      else if (k === 'Escape') { e.preventDefault(); e.stopPropagation(); close(true); }
      else if (k.length === 1 && !e.altKey) { var j = typeahead(k); if (j >= 0) setActive(j); }
    });
    var api = { close: close, open: open, set: function (v) { var i = opts.findIndex(function (o) { return o.getAttribute('data-value') === String(v); }); if (i >= 0) { cur = i; render(); } }, get: function () { return root.getAttribute('data-value'); } };
    root.vs = api; render();
  }

  /* ---------- Panels (cross-fade between tab panels) ---------- */
  function swapPanel(panels, next) {
    panels.forEach(function (p) {
      clearTimeout(p._pt);
      if (p === next) {
        if (!p.hidden && p.getAttribute('data-state') !== 'out') return;
        p.hidden = false; p.removeAttribute('data-state'); void p.offsetWidth; p.setAttribute('data-state', 'in');
        p._pt = setTimeout(function () { p.removeAttribute('data-state'); }, 400);
      } else if (!p.hidden) {
        p.setAttribute('data-state', 'out');
        p._pt = setTimeout(function () { p.hidden = true; p.removeAttribute('data-state'); }, dur(p) + 20);
      }
    });
  }

  /* ---------- Tabs (APG, automatic activation) ---------- */
  function initTabs(root) {
    var list = $('[role=tablist]', root); if (!list) return; root._vs = 1;
    var tabs = $$('[role=tab]', list), ind = $('.vs-tabs__ind', list);
    var panels = tabs.map(function (t) { return doc.getElementById(t.getAttribute('aria-controls')); }).filter(Boolean);
    tabs.forEach(function (t) { t.id = t.id || id('tab'); var p = doc.getElementById(t.getAttribute('aria-controls')); if (p) { p.setAttribute('aria-labelledby', t.id); if (p.tabIndex < 0 && !p.hasAttribute('tabindex')) p.tabIndex = 0; } });
    function moveInd(t, instant) {
      if (!ind) return;
      if (instant || reduced()) ind.setAttribute('data-instant', ''); else ind.removeAttribute('data-instant');
      ind.style.setProperty('--x', t.offsetLeft + 'px'); ind.style.setProperty('--w', t.offsetWidth / 100);
    }
    function select(t, focus, instant) {
      tabs.forEach(function (x) { var on = x === t; x.setAttribute('aria-selected', on); x.tabIndex = on ? 0 : -1; });
      moveInd(t, instant);
      var p = doc.getElementById(t.getAttribute('aria-controls')); if (p) swapPanel(panels, p);
      if (focus) t.focus();
      emit(root, 'vs:change', { value: t.getAttribute('data-value') || t.id });
    }
    list.addEventListener('click', function (e) { var t = e.target.closest('[role=tab]'); if (t) select(t); });
    list.addEventListener('keydown', function (e) {
      var i = tabs.indexOf(doc.activeElement), n = tabs.length, v = list.getAttribute('aria-orientation') === 'vertical';
      var nxt = { ArrowRight: 1, ArrowLeft: -1 }[v ? '' : e.key] || { ArrowDown: 1, ArrowUp: -1 }[v ? e.key : ''];
      if (nxt) { e.preventDefault(); select(tabs[(i + nxt + n) % n], true); }
      else if (e.key === 'Home') { e.preventDefault(); select(tabs[0], true); }
      else if (e.key === 'End') { e.preventDefault(); select(tabs[n - 1], true); }
    });
    var cur = tabs.filter(function (t) { return t.getAttribute('aria-selected') === 'true'; })[0] || tabs[0];
    panels.forEach(function (p) { p.hidden = p !== doc.getElementById(cur.getAttribute('aria-controls')); });
    select(cur, false, true);
    if (window.ResizeObserver) new ResizeObserver(function () { var c = tabs.filter(function (t) { return t.getAttribute('aria-selected') === 'true'; })[0]; if (c) moveInd(c, true); }).observe(list);
    if (doc.fonts && doc.fonts.ready) doc.fonts.ready.then(function () { moveInd(cur, true); });
  }

  /* ---------- Segmented (radiogroup, arrows move + select) ---------- */
  function initSeg(root) {
    var opts = $$('[role=radio]', root), thumb = $('.vs-seg__thumb', root); root._vs = 1;
    root.style.setProperty('--n', opts.length);
    function set(o, focus, instant) {
      var i = opts.indexOf(o);
      opts.forEach(function (x) { x.setAttribute('aria-checked', x === o); x.tabIndex = x === o ? 0 : -1; });
      if (thumb) { if (instant || reduced()) thumb.setAttribute('data-instant', ''); else thumb.removeAttribute('data-instant'); root.style.setProperty('--i', i); }
      if (focus) o.focus();
    }
    root.addEventListener('click', function (e) { var o = e.target.closest('[role=radio]'); if (o && !o.disabled && o.getAttribute('aria-checked') !== 'true') { set(o); emit(root, 'vs:change', { value: o.getAttribute('data-value') }); } });
    root.addEventListener('keydown', function (e) {
      var d = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[e.key]; if (!d) return;
      e.preventDefault(); var i = opts.indexOf(doc.activeElement), n = opts.length, k = i;
      do { k = (k + d + n) % n; } while (opts[k].disabled && k !== i);
      set(opts[k], true); emit(root, 'vs:change', { value: opts[k].getAttribute('data-value') });
    });
    set(opts.filter(function (o) { return o.getAttribute('aria-checked') === 'true'; })[0] || opts[0], false, true);
  }

  /* ---------- Number stepper (native number input underneath, hold to repeat) ---------- */
  function initStepper(root) {
    var inp = $('input', root), bs = $$('[data-dir]', root), t, iv; root._vs = 1;
    function step(dir) {
      var before = inp.value; try { dir > 0 ? inp.stepUp() : inp.stepDown(); } catch (e) { return; }
      if (inp.value !== before) { inp.classList.remove('vs-bump'); void inp.offsetWidth; if (!reduced()) inp.classList.add('vs-bump'); inp.dispatchEvent(new Event('input', { bubbles: true })); inp.dispatchEvent(new Event('change', { bubbles: true })); }
      sync();
    }
    function sync() { var v = parseFloat(inp.value), mn = inp.min === '' ? -Infinity : +inp.min, mx = inp.max === '' ? Infinity : +inp.max; bs.forEach(function (b) { b.disabled = inp.disabled || (b.dataset.dir > 0 ? v >= mx : v <= mn); }); }
    function stop() { clearTimeout(t); clearInterval(iv); }
    bs.forEach(function (b) {
      b.addEventListener('pointerdown', function (e) { if (e.button || b.disabled) return; step(+b.dataset.dir); t = setTimeout(function () { iv = setInterval(function () { step(+b.dataset.dir); }, 70); }, 420); });
      b.addEventListener('click', function (e) { if (e.detail === 0) step(+b.dataset.dir); }); // keyboard activation only; pointer handled above
    });
    ['pointerup', 'pointerleave', 'pointercancel', 'blur'].forEach(function (n) { bs.forEach(function (b) { b.addEventListener(n, stop); }); });
    inp.addEventListener('input', sync); inp.addEventListener('focus', sync); sync();
  }

  /* ---------- Tooltip ---------- */
  var tip, tipFor, tipT, tipLast = 0;
  function tipEl() { if (!tip) { tip = el('div', 'vs-tip'); tip.id = id('tip'); tip.setAttribute('role', 'tooltip'); tip.hidden = true; getLayer().appendChild(tip); } return tip; }
  function showTip(t, delay) {
    clearTimeout(tipT);
    tipT = setTimeout(function () {
      var e = tipEl(); tipFor = t; e.textContent = t.getAttribute('data-vs-tip'); e.hidden = false; e.removeAttribute('data-open');
      place(t, e, { center: true, prefer: 'top', gap: 8, scroll: false }); t.setAttribute('aria-describedby', e.id); void e.offsetWidth; e.setAttribute('data-open', '');
    }, delay);
  }
  function hideTip() {
    clearTimeout(tipT); if (!tip || !tipFor) return;
    var t = tipFor; tipFor = null; t.removeAttribute('aria-describedby'); tipLast = Date.now(); tip.removeAttribute('data-open');
    clearTimeout(tip._ht); tip._ht = setTimeout(function () { if (!tip.hasAttribute('data-open')) tip.hidden = true; }, dur(tip) + 20);
  }

  /* ---------- Toast ---------- */
  var toasts;
  function toastBox() {
    if (!toasts) { toasts = el('div', 'vs-toasts'); toasts.setAttribute('role', 'region'); toasts.setAttribute('aria-label', 'Notifications'); toasts.setAttribute('aria-live', 'polite'); getLayer().appendChild(toasts); }
    return toasts;
  }
  function toast(o) {
    o = o || {}; var tone = o.tone || 'info', t = o.timeout == null ? 5000 : o.timeout;
    var gl = { ok: 'reviewed', warn: 'flagged', bad: 'blocked', info: 'info', clay: 'info' }[tone] || 'info';
    var n = el('div', 'vs-toast'); n.setAttribute('data-tone', tone); n.setAttribute('role', tone === 'bad' ? 'alert' : 'status');
    n.innerHTML = icon(gl) + '<div><div class="vs-toast__t"></div><div class="vs-toast__b"></div></div><button class="vs-ibtn vs-ibtn--sm" aria-label="Dismiss">' + icon('close', 14) + '</button>' + (t ? '<i class="vs-toast__bar" style="--t:' + t + 'ms"></i>' : '');
    $('.vs-toast__t', n).textContent = o.title || ''; $('.vs-toast__b', n).textContent = o.body || ''; if (!o.body) $('.vs-toast__b', n).remove();
    var left = t, started = 0, tm;
    function arm() { if (!t) return; started = Date.now(); tm = setTimeout(dismiss, left); }
    function pause() { clearTimeout(tm); if (started) { left -= Date.now() - started; started = 0; } }
    function dismiss() { clearTimeout(tm); if (n._gone) return; n._gone = 1; remove(n); }
    n.addEventListener('pointerenter', pause); n.addEventListener('pointerleave', arm); n.addEventListener('focusin', pause); n.addEventListener('focusout', arm);
    $('button', n).addEventListener('click', dismiss);
    var box = toastBox(); flip(box, function () { box.appendChild(n); }); arm();
    n.dismiss = dismiss; return n;
  }

  /* ---------- "Copied" feedback (v3-21): after any successful clipboard write, the button that was pressed shows a check and "Copied" for 1.6 s (no motion; the toast stays) ---------- */
  function flashCopied(b) {
    if (!b || !b.classList || !(b.classList.contains('vs-btn') || b.classList.contains('vs-ibtn')) || b._copied) return;
    b._copied = 1; b.style.minWidth = b.offsetWidth + 'px'; b.classList.add('is-copied');            // CSS draws the check + "Copied" over the button; its children are never touched (pages hold references to them)
    setTimeout(function () { b.classList.remove('is-copied'); b.style.minWidth = ''; b._copied = 0; }, 1600);
  }
  try {
    if (navigator.clipboard && navigator.clipboard.writeText && !navigator.clipboard._vs) {
      var w0 = navigator.clipboard.writeText.bind(navigator.clipboard), act0 = null;
      navigator.clipboard.writeText = function (t) { var b = doc.activeElement; return w0(t).then(function (r) { flashCopied(b); return r; }); };
      navigator.clipboard._vs = 1;
    }
  } catch (e) { /* a read-only clipboard object: the toast still tells the person */ }
  /* ---------- Search field (v3-21): .vs-search = icon + input + clear button (+ optional kbd hint); the clear button appears with text ---------- */
  function initSearch(n) {
    n._vs = 1; var inp = $('input', n); if (!inp) return; var x = $('.vs-search__x', n);
    if (!x) { x = doc.createElement('button'); x.type = 'button'; x.className = 'vs-search__x'; x.setAttribute('aria-label', 'Clear search'); x.innerHTML = icon('close', 14); inp.insertAdjacentElement('afterend', x); }
    var sync = function () { n.classList.toggle('has-text', !!inp.value); }; sync();
    inp.addEventListener('input', sync);
    x.addEventListener('click', function () { inp.value = ''; sync(); inp.dispatchEvent(new Event('input', { bubbles: true })); inp.focus(); });
    inp._vsSync = sync;
  }
  /* ---------- Dialog (modal, focus trap) + non-modal popover ---------- */
  var FOCUSABLE = 'a[href],button:not([disabled]),input:not([disabled]):not([type=hidden]),select:not([disabled]),textarea:not([disabled]),[tabindex]:not([tabindex="-1"])';
  function focusables(root) { return $$(FOCUSABLE, root).filter(function (e) { return !e.hidden && e.offsetParent !== null && e.getAttribute('aria-hidden') !== 'true'; }); }
  var modals = [];
  function openModal(m, opener) {
    m = typeof m === 'string' ? doc.getElementById(m) : m; if (!m || modals.indexOf(m) >= 0) return;
    var d = $('.vs-dialog', m); getLayer().appendChild(m);
    d.setAttribute('role', 'dialog'); d.setAttribute('aria-modal', 'true'); d.tabIndex = -1;
    m._opener = opener || doc.activeElement; modals.push(m); showEl(m);
    var ind = m.getAttribute('data-vs-indicator'); ind = ind && doc.getElementById(ind); if (ind) { ind.setAttribute('aria-expanded', 'true'); m._ind = ind; }
    if (opener && opener.hasAttribute && opener.hasAttribute('aria-expanded')) { opener.setAttribute('aria-expanded', 'true'); m._ind = m._ind || opener; }
    var f = $('[data-autofocus]', m) || focusables(d)[0] || d; f.focus();
  }
  function closeModal(m) {
    m = typeof m === 'string' ? doc.getElementById(m) : m; var i = modals.indexOf(m); if (i < 0) return;
    modals.splice(i, 1); hideEl(m); if (m._ind) { m._ind.setAttribute('aria-expanded', 'false'); m._ind = null; }
    var o = m._opener; if (o && doc.contains(o)) o.focus();
  }
  doc.addEventListener('keydown', function (e) {
    var m = modals[modals.length - 1];
    if (e.key === 'Escape') {
      if (tipFor) hideTip();
      if (m && !m.hasAttribute('data-static')) { e.preventDefault(); closeModal(m); return; }
      if (openPop && !m) { e.preventDefault(); closePop(true); return; }
    }
    if (e.key === 'Tab' && m) {
      var f = focusables($('.vs-dialog', m)); if (!f.length) { e.preventDefault(); return; }
      var a = doc.activeElement, first = f[0], last = f[f.length - 1], inside = $('.vs-dialog', m).contains(a);
      if (!inside) { e.preventDefault(); first.focus(); }
      else if (e.shiftKey && (a === first || a === $('.vs-dialog', m))) { e.preventDefault(); last.focus(); }
      else if (!e.shiftKey && a === last) { e.preventDefault(); first.focus(); }
    }
  });
  var openPop = null;
  function togglePop(trigger) {
    var p = doc.getElementById(trigger.getAttribute('data-vs-popover'));
    if (openPop && openPop.p === p) { closePop(true); return; }
    if (openPop) closePop();
    p.classList.add('vs-pop'); getLayer().appendChild(p); p.hidden = false; place(trigger, p, { gap: 8, align: p.getAttribute('data-align') || 'start', maxH: +p.getAttribute('data-max-h') || 0 });
    trigger.setAttribute('aria-expanded', 'true'); openPop = { p: p, t: trigger };
    showEl(p); var f = focusables(p)[0]; if (f) f.focus();
    function out(e) { if (!p.contains(e.target) && !trigger.contains(e.target)) closePop(); }
    function re() { place(trigger, p, { gap: 8, align: p.getAttribute('data-align') || 'start', maxH: +p.getAttribute('data-max-h') || 0 }); }
    openPop.off = function () { doc.removeEventListener('pointerdown', out, true); removeEventListener('resize', re); removeEventListener('scroll', re, true); };
    doc.addEventListener('pointerdown', out, true); addEventListener('resize', re); addEventListener('scroll', re, true);
  }
  function closePop(refocus) {
    if (!openPop) return; var o = openPop; openPop = null; o.off(); o.t.setAttribute('aria-expanded', 'false'); hideEl(o.p); if (refocus) o.t.focus();
  }

  /* ---------- Progress, busy, working ---------- */
  function progress(node, p) { // p in 0..1, or null = indeterminate
    if (p == null) { node.setAttribute('data-indeterminate', ''); node.removeAttribute('aria-valuenow'); return; }
    node.removeAttribute('data-indeterminate'); p = Math.max(0, Math.min(1, p));
    node.setAttribute('aria-valuenow', Math.round(p * 100)); $('.vs-progress__fill', node).style.setProperty('--p', p);
  }
  function busy(b, on) { if (on) { b.setAttribute('aria-busy', 'true'); b.setAttribute('aria-disabled', 'true'); } else { b.removeAttribute('aria-busy'); b.removeAttribute('aria-disabled'); } }
  function working(node, on) {
    clearInterval(node._wi); node.hidden = !on; var t = $('.vs-working__t', node); if (!on || !t) return;
    var s = Date.now(); function tick() { var n = Math.floor((Date.now() - s) / 1000); t.textContent = Math.floor(n / 60) + ':' + ('0' + n % 60).slice(-2); } tick(); node._wi = setInterval(tick, 1000);
  }

  /* ---------- init + delegated events ---------- */
  /* ---------- info (i) button: 1-3 plain lines + a "Read docs" button. <button data-vs-info="text" data-doc="id">. VS.docs[id] = url is the ONLY thing the docs session fills in;
     until then Read docs is rendered disabled with its reason ---------- */
  var DOCS = {}, DOCS_WHY = 'No documentation page exists for this yet', infoPop;
  function fillInfo(t) {
    if (!infoPop) { infoPop = el('div', 'vs-pop vs-pop--panel vs-info', '<p class="vs-info__t" id="vs-info-t"></p><div class="vs-info__f"></div>'); infoPop.id = 'vs-info-pop'; infoPop.setAttribute('role', 'dialog'); infoPop.setAttribute('aria-labelledby', 'vs-info-t'); infoPop.setAttribute('data-align', 'start'); infoPop.hidden = true; getLayer().appendChild(infoPop); }
    $('.vs-info__t', infoPop).textContent = t.getAttribute('data-vs-info') || '';
    var id = t.getAttribute('data-doc'), url = id && DOCS[id], f = $('.vs-info__f', infoPop), link = typeof url === 'string' && /^https?:/.test(url);
    /* DOCS[id] = 1 (or any truthy value): the docs reader / Inspector Docs tab opens through VS.onDoc(id). A string starting with http is a plain link. */
    f.innerHTML = url ? (link ? '<a class="vs-btn vs-btn--secondary vs-btn--sm" target="_blank" rel="noopener"></a>' : '<button class="vs-btn vs-btn--secondary vs-btn--sm" type="button" data-doc-go></button>') : '<button class="vs-btn vs-btn--secondary vs-btn--sm" type="button" disabled aria-describedby="vs-info-why"></button><span class="vs-info__why" id="vs-info-why"></span>';
    var b = f.firstChild; b.textContent = 'Read docs'; if (link) b.href = url; else if (!url) $('.vs-info__why', f).textContent = DOCS_WHY; else b.addEventListener('click', function () { closeInfo(false); if (VS.onDoc) VS.onDoc(id); });
  }
  var infoOpen = null;                      // the info popover is independent of the single kit popover, so an (i) inside a menu or dialog does not close that menu
  function closeInfo(refocus) { if (!infoOpen) return; var o = infoOpen; infoOpen = null; o.off(); o.t.setAttribute('aria-expanded', 'false'); hideEl(infoPop); if (refocus) o.t.focus(); }
  function toggleInfo(t) {
    if (infoOpen && infoOpen.t === t) { closeInfo(true); return; } closeInfo(); hideTip(); fillInfo(t); getLayer().appendChild(infoPop); infoPop.hidden = false; place(t, infoPop, { gap: 8, align: 'start', maxH: 0 });
    t.setAttribute('aria-expanded', 'true'); showEl(infoPop);
    function out(e) { if (!infoPop.contains(e.target) && !t.contains(e.target)) closeInfo(); }
    function key(e) { if (e.key === 'Escape') { e.preventDefault(); e.stopImmediatePropagation(); closeInfo(true); } }
    doc.addEventListener('pointerdown', out, true); doc.addEventListener('keydown', key, true);
    infoOpen = { t: t, off: function () { doc.removeEventListener('pointerdown', out, true); doc.removeEventListener('keydown', key, true); } };
  }
  function infoBtn(text, docId, label) { return '<button type="button" class="vs-info-btn" data-vs-info="' + String(text).replace(/&/g, '&amp;').replace(/"/g, '&quot;') + '"' + (docId ? ' data-doc="' + docId + '"' : '') + (label ? ' aria-label="' + String(label).replace(/"/g, '&quot;') + '"' : '') + '></button>'; }
  function init(root) {
    root = root || doc;
    $$('[data-vs-info]', root).forEach(function (n) { if (n._info) return; n._info = 1; n.classList.add('vs-info-btn'); n.setAttribute('aria-haspopup', 'dialog'); n.setAttribute('aria-expanded', 'false'); n.setAttribute('aria-controls', 'vs-info-pop'); if (!n.getAttribute('aria-label')) n.setAttribute('aria-label', 'What is this?'); if (!n.firstChild) n.innerHTML = icon('info', 14); });
    $$('[data-vs-icon]', root).forEach(function (n) { if (!n.firstChild || n._vsi !== n.getAttribute('data-vs-icon')) { n.innerHTML = icon(n.getAttribute('data-vs-icon'), n.getAttribute('data-size')); n._vsi = n.getAttribute('data-vs-icon'); } });
    $$('[data-vs="select"]', root).forEach(function (n) { if (!n._vs) initSelect(n); });
    $$('[data-vs="tabs"]', root).forEach(function (n) { if (!n._vs) initTabs(n); });
    $$('[data-vs="seg"]', root).forEach(function (n) { if (!n._vs) initSeg(n); });
    $$('[data-vs="stepper"]', root).forEach(function (n) { if (!n._vs) initStepper(n); });
    $$('.vs-search', root).forEach(function (n) { if (!n._vs) initSearch(n); });
  }
  doc.addEventListener('click', function (e) {
    var b = e.target.closest('[aria-busy="true"],[aria-disabled="true"].vs-btn'); if (b) { e.preventDefault(); e.stopImmediatePropagation(); return; }
    var o = e.target.closest('[data-vs-open]'); if (o) { openModal(o.getAttribute('data-vs-open'), o); return; }
    var c = e.target.closest('[data-vs-close]'); if (c) { var m = c.closest('.vs-modal'); if (m) closeModal(m); return; }
    var ib = e.target.closest('[data-vs-info]'); if (ib) { e.preventDefault(); e.stopImmediatePropagation(); toggleInfo(ib); return; }
    var p = e.target.closest('[data-vs-popover]'); if (p) { togglePop(p); return; }
    if (e.target.classList && e.target.classList.contains('vs-scrim')) { var mm = e.target.closest('.vs-modal'); if (mm && !mm.hasAttribute('data-static')) closeModal(mm); }
  }, true);
  doc.addEventListener('pointermove', function (e) { var b = e.target.closest && e.target.closest('.vs-btn--primary'); if (b) { var r = b.getBoundingClientRect(); b.style.setProperty('--mx', (e.clientX - r.left) + 'px'); b.style.setProperty('--my', (e.clientY - r.top) + 'px'); } }, { passive: true });
  doc.addEventListener('pointerover', function (e) { var t = e.target.closest && e.target.closest('[data-vs-tip]'); if (t && t !== tipFor && e.pointerType !== 'touch') showTip(t, Date.now() - tipLast < 400 ? 0 : 450); });
  doc.addEventListener('pointerout', function (e) { var t = e.target.closest && e.target.closest('[data-vs-tip]'); if (t && !t.contains(e.relatedTarget)) hideTip(); });
  doc.addEventListener('focusin', function (e) { var t = e.target.closest && e.target.closest('[data-vs-tip]'); if (t && t.matches(':focus-visible')) showTip(t, 0); });
  doc.addEventListener('focusout', hideTip);
  doc.addEventListener('pointerdown', hideTip, true);


  /* ---------- kit 0.4: the three motion designs, empty state, skeleton, help-select (moved from the app shell; transform/opacity only) ---------- */
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) { return {'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]; }); }
  var motion = {
  // design 1: generating (clip, search, render): equaliser + verb + elapsed + sheened fill; on success the equaliser becomes a check that draws in
  genHtml(o) { const pct = Math.round((o.fraction || 0) * 100), t = Math.floor(o.seconds / 60) + ':' + String(Math.floor(o.seconds % 60)).padStart(2, '0');
    const lead = o.running ? '<span class="vs-working__eq" aria-hidden="true"><i></i><i></i><i></i><i></i><i></i></span>' : o.state === 'done' ? `<svg class="vs-i vs-gen__ok" viewBox="0 0 24 24" aria-hidden="true" style="width:16px;height:16px;color:var(--vs-ok)"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg>` : icon('blocked', 16);
    return `<div class="vs-gen" role="status"${o.running ? ' data-running' : ''}><div class="vs-gen__row">${lead}<span>${esc(o.verb)}</span><span class="vs-gen__t">${t}${o.running ? ' · ' + pct + '%' : ''}</span></div>
      <div class="vs-progress" role="progressbar" aria-label="${esc(o.verb)}" aria-valuemin="0" aria-valuemax="100" aria-valuenow="${pct}"><i class="vs-progress__fill" style="--p:${o.fraction || 0}"></i></div>${o.error ? `<p class="sh-info__n">${esc(o.error)}</p>` : ''}</div>`; },
  // design 2: playing (head and glow): bars left of the head are clay, right dim, bars within 2 of the head lift by 8 %
  wave(el, peaks) { el.classList.add('vs-wave'); el.setAttribute('role', 'img'); el.setAttribute('aria-label', 'Audio waveform'); el.innerHTML = peaks.map(h => `<i style="--h:${Math.max(8, Math.round(h * 100))}%"></i>`).join('');
    const bars = [...el.children]; return {set(f) { const k = Math.floor(f * bars.length); bars.forEach((b, i) => { b.toggleAttribute('data-played', i < k); b.toggleAttribute('data-near', Math.abs(i - k) <= 2 && f > 0 && f < 1); }); }}; },
  // design 3: filling ticks ("n of N have media"): one tick per item, a done tick fills from the bottom, the current one pulses, the numeral counts up (480 ms)
  ticks(el, n, done) { const first = !el.firstChild; if (first) { el.className = 'vs-ticks'; el.innerHTML = `<div class="vs-ticks__row" role="img"></div><span class="vs-ticks__n vs-num"></span>`; el.querySelector('.vs-ticks__row').innerHTML = '<i></i>'.repeat(n); }
    const row = el.querySelector('.vs-ticks__row'), ticks = [...row.children]; row.setAttribute('aria-label', `${done} of ${n} done`); ticks.forEach((t, i) => { t.toggleAttribute('data-done', i < done); t.toggleAttribute('data-cur', i === done && done < n); });
    const num = el.querySelector('.vs-ticks__n'), from = +num.dataset.v || 0; num.dataset.v = done; if (reduced() || from === done) { num.textContent = done; return; }
    const t0 = performance.now(); (function step(t) { const k = Math.min(1, (t - t0) / 480); num.textContent = Math.round(from + (done - from) * k); if (k < 1) requestAnimationFrame(step); })(t0); }
};
  var empty = (el, text, action) => { el.innerHTML = `<div class="empty"><p>${esc(text)}</p>${action ? `<button class="vs-btn vs-btn--secondary" type="button">${esc(action.label)}</button>` : ''}</div>`; if (action) el.querySelector('button').onclick = action.fn; };
  var skeleton = (el, n) => { el.innerHTML = `<div class="skel-rows" aria-hidden="true">${Array.from({length: n || 3}, (_, i) => `<div class="vs-skel" style="height:30px;width:${92 - i * 7}%"></div>`).join('')}</div>`; };
  var stepperHTML = (o) => `<div class="vs-stepper${o.cls ? ' ' + o.cls : ''}" data-vs="stepper"><button class="vs-stepper__b" type="button" data-dir="-1" aria-label="Less: ${esc(o.label || 'value')}"><span data-vs-icon="minus" data-size="14"></span></button><input type="number" id="${o.id}" value="${o.value}"${o.min != null ? ` min="${o.min}"` : ''}${o.max != null ? ` max="${o.max}"` : ''}${o.step != null ? ` step="${o.step}"` : ''} aria-label="${esc(o.label || 'value')}"${o.attrs ? ' ' + o.attrs : ''}><button class="vs-stepper__b" type="button" data-dir="1" aria-label="More: ${esc(o.label || 'value')}"><span data-vs-icon="plus" data-size="14"></span></button></div>`;
  var helpSelect = (o) => `<div class="vs-select-wrap"><div class="vs-select" data-vs="select" id="${o.id}" data-placeholder="${esc(o.placeholder || 'Choose')}"><span class="vs-select__label">${esc(o.label)}</span><button class="vs-select__btn" type="button"><span class="vs-select__val"></span><span class="vs-select__chev" data-vs-icon="chevron"></span></button><div class="vs-list">${o.options.map(x => `<div role="option" data-value="${esc(x.v)}"${x.v === o.value ? ' data-selected' : ''} data-label="${esc(x.label)}">${esc(x.label)}</div>`).join('')}</div></div><button class="ihelp" type="button" id="${o.id}-i" data-vs-popover="${o.id}-p" aria-haspopup="dialog" aria-expanded="false" aria-label="What is ${esc(o.label)}?">${icon('info', 14)}</button></div><div class="vs-pop vs-pop--panel" id="${o.id}-p" role="dialog" data-align="start" hidden><p style="margin:0;max-width:300px">${esc(o.help)}</p></div>`;

  if (mq.addEventListener) mq.addEventListener('change', applyMotion);
  function boot() { applyMotion(); getLayer(); init(doc); if (window.MutationObserver) { var q; new MutationObserver(function () { cancelAnimationFrame(q); q = requestAnimationFrame(function () { init(doc); }); }).observe(doc.body, { childList: true, subtree: true }); } }
  if (doc.readyState === 'loading') doc.addEventListener('DOMContentLoaded', boot); else boot();

  window.VS = {
    init: init, icon: icon, toast: toast, flip: flip, remove: remove, progress: progress, busy: busy, working: working,
    open: openModal, close: closeModal, reduced: reduced, version: '0.4.0', docs: DOCS, motion: motion, empty: empty, skeleton: skeleton, helpSelect: helpSelect, stepper: stepperHTML, infoBtn: infoBtn,
    setMotion: function (m) { motionMode = m || 'system'; forcedMotion = m === 'reduce' ? true : m === 'full' ? false : null; applyMotion(); }
  };
})();
