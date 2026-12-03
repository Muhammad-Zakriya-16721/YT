// node shoot.js [name-filter] [width]  -> ../ia_v2/<name>.png (shots named as html files minus .html), then compresses via pillow
const { chromium } = require('playwright'); const fs = require('fs'), path = require('path');
const dir = path.join(__dirname, 'html'); const f = process.argv[2] || ''; const w = +(process.argv[3] || 1440); const h = w === 1100 ? 760 : 900;
(async () => {
  const b = await chromium.launch({ executablePath: '/usr/bin/google-chrome', args: ['--no-sandbox'] });
  for (const n of fs.readdirSync(dir).filter(x => x.endsWith('.html') && x.includes(f)).sort()) {
    const p = await (await b.newContext({ viewport: { width: w, height: h } })).newPage();
    const errs = []; p.on('pageerror', e => errs.push(String(e))); p.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
    await p.goto('file://' + path.join(dir, n)); await p.waitForTimeout(2200);
    const ov = await p.evaluate(() => [document.documentElement.scrollHeight > innerHeight + 1, document.documentElement.scrollWidth > innerWidth + 1]);
    const out = path.join(__dirname, n.replace('.html', '') + (w === 1100 ? '_1100' : '') + '.png');
    await p.screenshot({ path: out });
    console.log(n, ov[0] || ov[1] ? 'PAGE-SCROLL!' : 'ok', errs.length ? errs.join(' | ').slice(0, 200) : '');
  }
  await b.close();
})();
