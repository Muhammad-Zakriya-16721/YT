(function () {
  if (window.__vsSplash) return;
  var el = document.createElement('div'); el.id = 'vs-splash'; el.setAttribute('role', 'status'); el.setAttribute('aria-live', 'polite');
  el.innerHTML = '<i class="sp-arc" aria-hidden="true"></i><b>Starting Voice Studio</b><span class="sp-t" id="vs-splash-t">0 s</span>';
  var t0 = Date.now(), iv = 0;
  function put() { (document.body || document.documentElement).appendChild(el); }
  if (document.body) put(); else { var mo = new MutationObserver(function () { if (document.body) { mo.disconnect(); put(); } }); mo.observe(document.documentElement, {childList: true}); }
  iv = setInterval(function () { var s = Math.round((Date.now() - t0) / 1000), t = document.getElementById('vs-splash-t'); if (t) t.textContent = s + ' s' + (s >= 20 ? ' (the first start can take a while)' : ''); }, 1000);
  function hide() { clearInterval(iv); if (!el.parentNode) return; el.setAttribute('data-out', ''); setTimeout(function () { if (el.parentNode) el.parentNode.removeChild(el); }, 260); }
  window.__vsSplash = {hide: hide, el: el};
  setTimeout(hide, 120000);                                    // never trap the person behind it
})();
