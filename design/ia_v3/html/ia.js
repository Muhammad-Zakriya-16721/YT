/* mock behaviour: sliding indicators (transform only), progress line, optional auto-open select */
(function () {
  function place(ind, el, instant) {
    var r = el.getBoundingClientRect(), p = ind.parentNode.getBoundingClientRect();
    var pad = +(ind.dataset.pad || 0);
    ind.style.transform = 'translateX(' + (r.left - p.left + pad) + 'px) scaleX(' + ((r.width - pad * 2) / 100) + ')';
  }
  function bind(sel, cur, fromSel) {
    var ind = document.querySelector(sel); if (!ind) return;
    var to = ind.parentNode.querySelector(cur), from = fromSel && ind.parentNode.querySelector(fromSel);
    if (!to) { ind.style.display = 'none'; return; }
    ind.style.transition = 'none'; place(ind, from || to); void ind.offsetWidth;
    ind.style.transition = '';
    requestAnimationFrame(function () { setTimeout(function () { place(ind, to); }, 120); });
    ind.parentNode.querySelectorAll('a,button').forEach(function (a) {
      a.addEventListener('mouseenter', function () { /* hover preview is colour only */ });
    });
  }
  window.addEventListener('load', function () {
    var g = document.body.dataset;
    bind('.gt .ind', '[aria-current]', g.gfrom && '[data-k="' + g.gfrom + '"]');
    bind('.steps .ind', '[aria-selected="true"]', g.sfrom && '[data-k="' + g.sfrom + '"]');
    bind('.ptabs .ind', '[aria-selected="true"]', 'a:first-child');
    var pl = document.querySelector('.pl'); if (pl) setTimeout(function () { pl.classList.add('go'); }, 30);
    var ao = document.querySelector('[data-autoopen] .vs-select__btn');
    if (ao) setTimeout(function () { ao.click(); }, 500);
    document.querySelectorAll('[data-vs-prog]').forEach(function (n) { setTimeout(function () { n.style.setProperty('--p', n.dataset.vsProg); }, 200); });
  });
})();
