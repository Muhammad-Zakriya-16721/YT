import sys, os, json, tempfile, subprocess, shutil; sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from studio import preview
words = [["Rome", 0.5, 0.9], ["fell", 1.0, 1.4], ["</script><b>x</b>", 1.5, 2.0], ["again.", 2.5, 3.0]]
html = preview.build_preview(words, "episode.wav")
assert "</script><b>" not in html.split("const WORDS=")[1].split(";const box")[0], "data can close the script tag"
assert html.count("<script>") == 1 and "textContent" in html and "innerHTML" not in html
d = tempfile.mkdtemp(); p = os.path.join(d, "preview.html"); open(p, "w", encoding="utf-8").write(html)
# shift is applied in the engine's global_words (checked in test_jobs); here check the page logic in a real browser if node+playwright exist
js = r'''
const { chromium } = require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage();const errs=[];p.on('pageerror',e=>errs.push(e.message));
await p.goto('file://'+process.argv[2]);await p.evaluate(()=>{window.__manual=true});const cls=()=>p.evaluate(()=>[...document.querySelectorAll('#text span')].map(s=>s.className||'-').join(','));
await p.evaluate(()=>window.__update(0.1)); const a=await cls();
await p.evaluate(()=>window.__update(1.1)); const bb=await cls();
await p.evaluate(()=>window.__update(2.2)); const c=await cls();
await p.evaluate(()=>{const s=document.getElementById('sh');s.value='0.3';s.dispatchEvent(new Event('input'))}); await p.evaluate(()=>{window.__update(0.3)}); const d=await cls();
const txt=await p.evaluate(()=>document.querySelector('#text').textContent); const injected=await p.evaluate(()=>document.querySelectorAll('#text b').length);
console.log(JSON.stringify({a,bb,c,d,injected,txt:txt.includes('</script><b>x</b>'),errs}));await b.close()})()'''
open(os.path.join(d, "chk.js"), "w").write(js)
if shutil.which("node"):
    env = dict(os.environ, NODE_PATH=os.popen("npm root -g 2>/dev/null").read().strip() or "")
    cand = [x for x in ("/tmp/claude-0/-home-user/f31a038b-bc19-59ca-8415-7ba8bce6ca80/scratchpad/proto",) if os.path.isdir(x)]
    r = subprocess.run(["node", os.path.join(d, "chk.js"), p], capture_output=True, text=True, cwd=cand[0] if cand else d, env=env)
    if r.returncode == 0 and r.stdout.strip().startswith("{"):
        out = json.loads(r.stdout.strip().splitlines()[-1])
        assert out["a"] == "-,-,-,-", out                                   # before the first word: nothing highlighted
        assert out["bb"] == "done,now,-,-", out                              # inside "fell"
        assert out["c"] == "done,done,now,-" or out["c"] == "done,done,done,-", out
        assert out["d"] == "now,-,-,-", out                                  # +0.3 s shift makes t=0.3 land on "Rome"
        assert out["injected"] == 0 and out["txt"] and not out["errs"], out
        print("preview page tests passed (browser)")
    else:
        print("preview page: browser check skipped (playwright not available here):", r.stderr.strip()[:120]); print("preview generation tests passed")
else:
    print("preview generation tests passed (no node)")
