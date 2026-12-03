// Run: node design/ui_kit/test_kit.js   (needs global playwright + /usr/bin/google-chrome)
const { chromium } = require('playwright');
const path = require('path'), fs = require('fs');
const URL = 'file://' + path.join(__dirname, 'demo.html');
const OUT = process.env.SHOTS || path.join(__dirname, 'shots');
fs.mkdirSync(OUT, { recursive: true });
let pass = 0, fail = 0;
function ok(c, m) { if (c) { pass++; console.log('  ok   ' + m); } else { fail++; console.log('  FAIL ' + m); } }
const sleep = (ms) => new Promise(r => setTimeout(r, ms));

// sample opacity+transform of el every frame for `n` ms
const SAMPLE = `(sel, n) => new Promise(res => { const e=document.querySelector(sel), out=[], t0=performance.now();
  (function f(){ const cs=getComputedStyle(e); out.push(cs.opacity+'|'+cs.transform); if(performance.now()-t0<n) requestAnimationFrame(f); else res(out); })(); })`;

(async () => {
  const browser = await chromium.launch({ executablePath: '/usr/bin/google-chrome', args: ['--no-sandbox'] });
  const errors = [];
  async function page(reduce) {
    const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 }, reducedMotion: reduce ? 'reduce' : 'no-preference' });
    const p = await ctx.newPage();
    p.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
    p.on('pageerror', e => errors.push(String(e)));
    await p.goto(URL); await p.waitForFunction(() => window.VS); await sleep(200);
    return p;
  }
  const p = await page(false);

  console.log('select keyboard');
  const btn = '#sel1 .vs-select__btn', lb = () => p.evaluate(() => document.querySelector('.vs-layer .vs-pop[role=listbox][data-open]') ? 1 : 0);
  await p.focus(btn); await p.keyboard.press('ArrowDown'); await sleep(300);
  ok(await p.getAttribute(btn, 'aria-expanded') === 'true', 'ArrowDown opens');
  ok(await lb(), 'listbox visible (data-open)');
  const act = () => p.evaluate(() => document.getElementById(document.querySelector('#sel1 .vs-select__btn').getAttribute('aria-activedescendant')).textContent.trim().split('\n')[0]);
  ok((await act()).startsWith('Narrator'), 'starts on current value');
  await p.keyboard.press('ArrowDown'); ok((await act()).startsWith('Archive'), 'Down -> next');
  await p.keyboard.press('ArrowDown'); await p.keyboard.press('ArrowDown'); ok((await act()).startsWith('Aqueduct'), 'Down skips disabled option');
  await p.keyboard.press('Home'); ok((await act()).startsWith('Narrator'), 'Home');
  await p.keyboard.press('End'); ok((await act()).startsWith('Aqueduct'), 'End');
  await p.keyboard.press('Enter'); await sleep(300);
  ok(await p.getAttribute('#sel1', 'data-value') === 'aqueduct', 'Enter commits value');
  ok(await p.getAttribute(btn, 'aria-expanded') === 'false' && await p.evaluate(() => document.activeElement.classList.contains('vs-select__btn')), 'closes, focus on trigger');
  await p.keyboard.press('ArrowDown'); await sleep(250); await p.keyboard.press('ArrowUp'); await p.keyboard.press('Escape'); await sleep(300);
  ok(await p.getAttribute('#sel1', 'data-value') === 'aqueduct' && await p.getAttribute(btn, 'aria-expanded') === 'false', 'Esc closes, keeps value');
  await p.keyboard.press('n'); await sleep(250); ok(await p.getAttribute(btn, 'aria-expanded') === 'true' && (await act()).startsWith('Narrator'), 'type-ahead opens on "n" -> Narrator (wraps from Aqueduct)');
  await p.keyboard.press('n'); ok((await act()).startsWith('Night'), 'same letter again cycles to Night'); await sleep(700); await p.keyboard.type('ar'); ok((await act()).startsWith('Archive'), 'multi-char type-ahead "ar" -> Archive');
  await p.mouse.click(700, 20); await sleep(300); ok(await p.getAttribute(btn, 'aria-expanded') === 'false', 'outside click closes');
  // mouse
  await p.click(btn); await sleep(300); await p.hover('#sel1-nothing, .vs-layer [role=option]:nth-child(3)').catch(() => {});
  await p.click('.vs-layer [role=option][data-value=archive]'); await sleep(300);
  ok(await p.getAttribute('#sel1', 'data-value') === 'archive', 'mouse click selects');

  console.log('select placement');
  await p.evaluate(() => { const b = document.querySelector('#sel4 .vs-select__btn'); window.scrollBy(0, b.getBoundingClientRect().top - (innerHeight - 70)); });
  await sleep(100); await p.click('#sel4 .vs-select__btn'); await sleep(300);
  const side = await p.evaluate(() => document.querySelector('#longlist').dataset.side);
  ok(side === 'top', 'near viewport bottom -> opens above (side=' + side + ')');
  const geo = await p.evaluate(() => { const l = document.querySelector('#longlist'), b = document.querySelector('#sel4 .vs-select__btn').getBoundingClientRect(), r = l.getBoundingClientRect(); return { bottomOk: r.bottom <= b.top, topOk: r.top >= 0, scrolls: l.scrollHeight > l.clientHeight }; });
  ok(geo.bottomOk && geo.topOk, 'listbox sits above trigger inside viewport'); ok(geo.scrolls, 'long list scrolls');
  for (let i = 0; i < 12; i++) await p.keyboard.press('ArrowDown');
  const vis = await p.evaluate(() => { const l = document.querySelector('#longlist'), a = l.querySelector('.is-active').getBoundingClientRect(), r = l.getBoundingClientRect(); return a.top >= r.top - 1 && a.bottom <= r.bottom + 1; });
  ok(vis, 'active option scrolled into view'); await p.keyboard.press('Escape'); await sleep(250);
  await p.evaluate(() => window.scrollTo(0, 0));
  await p.evaluate(() => document.querySelector('#sel3').scrollIntoView({ block: 'center' })); await sleep(100);
  await p.click('#sel3 .vs-select__btn'); await sleep(300);
  const esc = await p.evaluate(() => { const l = document.querySelector('.vs-layer .vs-pop[role=listbox][data-open]'), c = document.querySelector('.d-clip').getBoundingClientRect(), r = l.getBoundingClientRect(); return { inLayer: !!l.closest('.vs-layer'), overflowsClip: r.bottom > c.bottom + 4 || r.right > c.right + 4, clipped: getComputedStyle(document.querySelector('.d-clip')).overflow }; });
  ok(esc.inLayer && esc.clipped === 'hidden' && esc.overflowsClip, 'list escapes overflow:hidden container'); await p.keyboard.press('Escape'); await sleep(250);

  console.log('select transitions');
  await p.evaluate(() => document.querySelector('#sel2').scrollIntoView({ block: 'center' })); await sleep(100);
  await p.focus('#sel2 .vs-select__btn');
  const lbSel = '.vs-layer #sel2-x, .vs-layer .vs-pop[role=listbox]';
  const lbId = await p.evaluate(() => document.querySelector('#sel2 .vs-select__btn').getAttribute('aria-controls'));
  const td = await p.evaluate(id => getComputedStyle(document.getElementById(id)).transitionDuration, lbId);
  ok(parseFloat(td) > 0, 'listbox computed transition-duration > 0 (' + td + ')');
  const sp = p.evaluate(`(${SAMPLE})(${JSON.stringify('#' + lbId)}, 350)`); await p.keyboard.press('Enter'); const frames = await sp;
  const uniq = new Set(frames).size; ok(uniq > 3, 'open animation frames differ (' + uniq + ' distinct of ' + frames.length + ')');
  ok(frames[frames.length - 1].startsWith('1|') , 'ends fully opaque'); await p.keyboard.press('Escape'); await sleep(250);

  console.log('tabs / segmented / switch');
  await p.evaluate(() => document.querySelector('#tabs1').scrollIntoView({ block: 'center' }));
  await p.focus('#tabs1 [aria-selected=true]'); const t0 = await p.evaluate(() => getComputedStyle(document.querySelector('.vs-tabs__ind')).transform);
  await p.keyboard.press('ArrowRight'); await sleep(60);
  const mid = await p.evaluate(() => getComputedStyle(document.querySelector('.vs-tabs__ind')).transform); await sleep(450);
  const t1 = await p.evaluate(() => getComputedStyle(document.querySelector('.vs-tabs__ind')).transform);
  ok(await p.getAttribute('#tabs1 [aria-controls=p-voice]', 'aria-selected') === 'true', 'ArrowRight selects next tab');
  ok(t0 !== t1 && mid !== t1, 'underline slides (transform changes mid-flight)');
  ok(await p.evaluate(() => !document.getElementById('p-voice').hidden && document.getElementById('p-script').hidden), 'panel swapped (old hidden after fade)');
  ok(await p.evaluate(() => document.activeElement.getAttribute('aria-controls') === 'p-voice'), 'focus follows (roving)');
  await p.keyboard.press('End'); ok(await p.getAttribute('#tabs1 [aria-controls=p-package]', 'aria-selected') === 'true', 'End -> last');
  await p.keyboard.press('ArrowRight'); ok(await p.getAttribute('#tabs1 [aria-controls=p-script]', 'aria-selected') === 'true', 'wraps last -> first');
  await p.keyboard.press('Home'); await p.keyboard.press('Tab');
  ok(await p.evaluate(() => document.activeElement.id === 'p-script'), 'Tab goes to the panel');
  await p.focus('[aria-label="Render quality"] [aria-checked=true]'); await p.keyboard.press('ArrowRight');
  ok(await p.getAttribute('[aria-label="Render quality"] [data-value=final]', 'aria-checked') === 'true', 'segmented: arrow selects');
  const sw = 'label.vs-switch input'; await p.focus(sw); const c0 = await p.isChecked(sw); await p.keyboard.press('Space');
  ok(await p.isChecked(sw) !== c0, 'switch toggles with Space'); ok(await p.getAttribute(sw, 'role') === 'switch', 'role=switch');
  ok(await p.evaluate(() => getComputedStyle(document.querySelector('.vs-switch__track i')).transitionDuration) !== '0s', 'switch knob has transition');

  console.log('dialog');
  await p.evaluate(() => document.querySelector('#dlgbtn').scrollIntoView({ block: 'center' }));
  await p.focus('#dlgbtn'); await p.keyboard.press('Enter'); await sleep(450);
  ok(await p.evaluate(() => document.activeElement.id === 'f6'), 'focus moves to [data-autofocus]');
  ok(await p.evaluate(() => { const d = document.querySelector('#dlg1 .vs-dialog'); return d.getAttribute('role') === 'dialog' && d.getAttribute('aria-modal') === 'true'; }), 'role=dialog aria-modal');
  let trapped = true; for (let i = 0; i < 7; i++) { await p.keyboard.press('Tab'); trapped = trapped && await p.evaluate(() => document.querySelector('#dlg1 .vs-dialog').contains(document.activeElement)); }
  ok(trapped, 'Tab x7 stays inside'); let back = true; for (let i = 0; i < 4; i++) { await p.keyboard.press('Shift+Tab'); back = back && await p.evaluate(() => document.querySelector('#dlg1 .vs-dialog').contains(document.activeElement)); }
  ok(back, 'Shift+Tab stays inside');
  await p.screenshot({ path: OUT + '/dialog.png' });
  await p.keyboard.press('Escape'); await sleep(450);
  ok(await p.evaluate(() => document.getElementById('dlg1').hidden), 'Esc closes'); ok(await p.evaluate(() => document.activeElement.id === 'dlgbtn'), 'focus returns to opener');
  await p.click('#dlgbtn2'); await sleep(400); await p.mouse.click(30, 30); await sleep(400);
  ok(await p.evaluate(() => document.getElementById('dlg2').hidden), 'scrim click closes');
  await p.focus('#popbtn'); await p.keyboard.press('Enter'); await sleep(350);
  ok(await p.getAttribute('#popbtn', 'aria-expanded') === 'true' && await p.evaluate(() => document.getElementById('pop1').contains(document.activeElement)), 'popover opens, focus inside');
  await p.keyboard.press('Escape'); await sleep(300); ok(await p.getAttribute('#popbtn', 'aria-expanded') === 'false' && await p.evaluate(() => document.activeElement.id === 'popbtn'), 'popover Esc closes, focus back');

  console.log('tooltip / toast / busy / flip / stepper');
  await p.focus('#tt'); await p.keyboard.press('Tab'); await p.keyboard.press('Shift+Tab'); await sleep(200);
  ok(await p.evaluate(() => { const t = document.querySelector('.vs-tip'); return t && t.hasAttribute('data-open') && t.textContent.length > 3 && document.getElementById('tt').getAttribute('aria-describedby') === t.id; }), 'tooltip on keyboard focus + aria-describedby');
  await p.keyboard.press('Escape'); await sleep(200); ok(await p.evaluate(() => !document.querySelector('.vs-tip').hasAttribute('data-open')), 'Esc hides tooltip');
  await p.evaluate(() => VS.toast({ tone: 'bad', title: 'T', body: 'b', timeout: 700 })); await sleep(100);
  ok(await p.evaluate(() => !!document.querySelector('.vs-toasts[aria-live=polite] .vs-toast[role=alert]')), 'toast in aria-live region, error = role=alert');
  await sleep(1300); ok(await p.evaluate(() => document.querySelectorAll('.vs-toast').length === 0), 'toast auto-dismisses and is removed');
  await p.evaluate(() => { window.__c = 0; document.querySelector('#lb').addEventListener('click', () => window.__c++); });
  await p.evaluate(() => document.querySelector('#lb').scrollIntoView({ block: 'center' }));
  const w0 = await p.evaluate(() => document.querySelector('#lb').getBoundingClientRect().width); await p.click('#lb'); await sleep(150);
  const w1 = await p.evaluate(() => document.querySelector('#lb').getBoundingClientRect().width);
  ok(w0 === w1 && await p.getAttribute('#lb', 'aria-busy') === 'true', 'loading button keeps width (' + w0 + ' -> ' + w1 + ')');
  await p.click('#lb', { force: true }); ok(await p.evaluate(() => window.__c) === 1, 'busy button ignores clicks'); await sleep(2000);
  await p.evaluate(() => document.querySelector('#r-up').scrollIntoView({ block: 'center' }));
  const order0 = await p.evaluate(() => [...document.querySelectorAll('#rail1 .vs-rail__t')].map(x => x.textContent).join('|'));
  const anim = p.evaluate(() => new Promise(r => { document.querySelector('#r-up').click(); requestAnimationFrame(() => requestAnimationFrame(() => r(document.querySelector('#rail1').getAnimations({ subtree: true }).length))); }));
  const n = await anim; const order1 = await p.evaluate(() => [...document.querySelectorAll('#rail1 .vs-rail__t')].map(x => x.textContent).join('|'));
  ok(order0 !== order1 && n >= 2, 'FLIP reorder: DOM moved and ' + n + ' WAAPI animations running');
  await p.click('#r-del'); await sleep(500); ok(await p.evaluate(() => document.querySelectorAll('#rail1 li').length) === 5, 'remove item animates then removes');
  await p.evaluate(() => document.querySelector('[data-vs=stepper]').scrollIntoView({ block: 'center' }));
  await p.click('[data-vs=stepper] [data-dir="1"]'); ok(await p.inputValue('[data-vs=stepper] input') === '3.5', 'stepper +0.5');
  ok(await p.evaluate(() => document.querySelectorAll('[data-vs=stepper]')[1].querySelector('[data-dir="-1"]').disabled), 'stepper at min disables minus');

  console.log('screenshots');
  await p.evaluate(() => { VS.toast({tone:'ok',title:'Audio ready',body:'Paragraph 4 is 0:15 long.',timeout:0}); VS.toast({tone:'warn',title:'Audio is stale',body:'Text changed after this audio was made.',timeout:0}); VS.toast({tone:'bad',title:'Could not reach Drive',body:'Retry in a moment.',timeout:0}); }); await sleep(500); await p.screenshot({ path: OUT + '/toasts.png' });
  await p.evaluate(() => document.querySelectorAll('.vs-toast button').forEach(b => b.click())); await sleep(500);
  const shots = [['tokens', '#tokens'], ['buttons', '#buttons'], ['select', '#select'], ['nav', '#toggles'], ['fields', '#fields'], ['loading', '#loading'], ['chips', '#chips'], ['rail', '#rail']];
  await p.evaluate(() => window.scrollTo(0, 0));
  for (const [n2, sel] of shots) {
    await p.evaluate(s => { const e = document.querySelector(s); window.scrollTo(0, e.getBoundingClientRect().top + scrollY - 20); }, sel); await sleep(150);
    if (n2 === 'select') { await p.click('#sel1 .vs-select__btn'); await sleep(350); }
    await p.screenshot({ path: OUT + '/' + n2 + '.png' });
    if (n2 === 'select') { await p.keyboard.press('Escape'); await sleep(250); }
  }
  for (const f of fs.readdirSync(OUT)) { const s = fs.statSync(path.join(OUT, f)).size; ok(s <= 300 * 1024, f + ' ' + Math.round(s / 1024) + ' KB <= 300 KB'); }
  await p.context().close();

  console.log('reduced motion');
  const r = await page(true);
  ok(await r.evaluate(() => matchMedia('(prefers-reduced-motion: reduce)').matches), 'emulation active');
  await r.evaluate(() => document.querySelector('#sel2').scrollIntoView({ block: 'center' })); await r.focus('#sel2 .vs-select__btn');
  const rid = await r.evaluate(() => document.querySelector('#sel2 .vs-select__btn').getAttribute('aria-controls'));
  const rs = r.evaluate(`(${SAMPLE})(${JSON.stringify('#' + rid)}, 250)`); await r.keyboard.press('Enter'); const rf = await rs;
  ok(rf.every(f => /\|(none|matrix\(1, 0, 0, 1, 0, 0\))$/.test(f)), 'popover never moves/scales (transform stays none in ' + rf.length + ' frames)');
  ok(rf[rf.length - 1].startsWith('1|'), 'popover still appears (fade)'); await r.keyboard.press('Escape');
  const ind0 = await r.evaluate(() => { const e = document.querySelector('#tabs1'); e.scrollIntoView({ block: 'center' }); return getComputedStyle(e.querySelector('.vs-tabs__ind')).transform; });
  await r.focus('#tabs1 [aria-selected=true]'); await r.keyboard.press('ArrowRight');
  const ind1 = await r.evaluate(() => new Promise(res => requestAnimationFrame(() => requestAnimationFrame(() => res(getComputedStyle(document.querySelector('.vs-tabs__ind')).transform)))));
  await sleep(150); const ind2 = await r.evaluate(() => getComputedStyle(document.querySelector('.vs-tabs__ind')).transform);
  ok(ind1 === ind2 && ind0 !== ind2, 'tab underline jumps instantly (no in-flight transform)');
  await r.evaluate(() => document.querySelector('#r-up').scrollIntoView({ block: 'center' }));
  ok(await r.evaluate(() => new Promise(res => { document.querySelector('#r-up').click(); requestAnimationFrame(() => res(document.querySelector('#rail1').getAnimations({ subtree: true }).length)); })) === 0, 'FLIP skipped');
  ok(await r.evaluate(() => getComputedStyle(document.querySelector('.vs-spinner')).animationName.includes('pulse')), 'spinner replaced by opacity pulse');
  ok(await r.evaluate(() => getComputedStyle(document.querySelector('.vs-skel'), '::after').animationName === 'none'), 'skeleton shimmer off');
  await r.evaluate(() => document.querySelector('#dlgbtn').scrollIntoView({ block: 'center' })); await r.click('#dlgbtn');
  const ds = await r.evaluate(`(${SAMPLE})(${JSON.stringify('#dlg1 .vs-dialog')}, 250)`); ok(ds.every(f => /\|(none|matrix\(1, 0, 0, 1, 0, 0\))$/.test(f)), 'dialog does not move under reduced motion');
  await r.keyboard.press('Escape');

  ok(errors.length === 0, 'no console errors / page errors' + (errors.length ? ': ' + errors.join(' || ') : ''));
  await browser.close();
  console.log(`\n${pass} passed, ${fail} failed`);
  process.exit(fail ? 1 : 0);
})().catch(e => { console.error(e); process.exit(2); });
