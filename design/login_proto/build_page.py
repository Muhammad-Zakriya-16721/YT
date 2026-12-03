"""Generates login.html (single self-contained file: inline CSS/JS/SVG, no external requests)."""
import math, random
random.seed(7)
def arches(n, w, pier, y_base, y_spring, y_top, x_off=0):
    r = (w - pier) / 2; d = []
    for i in range(n):
        x0 = x_off + i * w + pier / 2
        d.append(f"M{x0:.1f},{y_base} V{y_spring} A{r:.1f},{r:.1f} 0 0 1 {x0 + 2*r:.1f},{y_spring} V{y_base}")
    return " ".join(d)
t1 = arches(8, 150, 30, 400, 340, 300)
t2 = arches(16, 75, 18, 300, 268, 230)
gear = []
N, Ro, Ri = 14, 62, 50
for k in range(N):
    a = 2 * math.pi * k / N; s = 2 * math.pi / N
    for f, rr in ((0.0, Ri), (0.18, Ro), (0.52, Ro), (0.70, Ri)):
        ang = a + f * s; gear.append(f"{80+rr*math.cos(ang):.1f},{80+rr*math.sin(ang):.1f}")
gear_d = "M" + " L".join(gear) + " Z"
motes = "".join(f'<i style="--x:{random.randint(4,96)}%;--y:{random.randint(8,92)}%;--s:{random.choice([2,2,3,4])}px;--t:{random.randint(14,26)}s;--d:-{random.randint(0,20)}s"></i>' for _ in range(16))
bars = "".join(f'<i style="--i:{k}"></i>' for k in range(26))
html = f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="color-scheme" content="dark"><meta name="robots" content="noindex"><title>Voice Studio</title>
<style>
:root{{--bg:#171614;--raise:#1e1c19;--sunk:#12110f;--line:rgba(255,244,228,.08);--line2:rgba(255,244,228,.16);--text:#ebe6dd;--mute:#aea89b;--faint:#948e82;--clay:#d08a5c;--clay2:#e6b48f;--bad:#d4695a;
--serif:"Iowan Old Style","Charter","Source Serif 4",Georgia,"DejaVu Serif",serif;--ui:"Inter","SF Pro Text","Segoe UI",system-ui,sans-serif;--out:cubic-bezier(.2,.8,.2,1)}}
*{{box-sizing:border-box}}html,body{{height:100%;margin:0}}
body{{background:var(--bg);color:var(--text);font:15px/1.5 var(--ui);display:grid;place-items:center;overflow:hidden;position:relative;min-height:100vh}}
.grain{{position:fixed;inset:0;opacity:.05;pointer-events:none;background-image:url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='160' height='160'><filter id='n'><feTurbulence type='fractalNoise' baseFrequency='.9' numOctaves='2' stitchTiles='stitch'/></filter><rect width='160' height='160' filter='url(%23n)'/></svg>")}}
/* props */
.scene{{position:fixed;inset:0;pointer-events:none}}
.sun{{position:absolute;left:50%;bottom:max(14vh,90px);width:min(34vw,300px);aspect-ratio:1;margin-left:calc(min(34vw,300px)/-2);left:20%;border-radius:50%;background:rgba(208,138,92,.06);border:1px solid rgba(208,138,92,.3);animation:rise 3.2s var(--out) both,breathe 9s ease-in-out 3.2s infinite}}
.arch{{position:absolute;left:0;right:0;bottom:0;width:100%;height:min(36vh,300px)}}
.arch path{{fill:none;stroke:var(--clay);stroke-width:1.4;stroke-linecap:round;stroke-linejoin:round;opacity:.5;vector-effect:non-scaling-stroke;stroke-dasharray:1;stroke-dashoffset:0}}
.arch .t2{{opacity:.32}}.arch .ln{{opacity:.42}}
.arch path{{animation:draw 2.6s var(--out) both}}.arch .t2{{animation-delay:.5s}}.arch .ln{{animation-delay:1.1s}}
.gear{{position:absolute;right:7vw;top:9vh;width:clamp(70px,11vw,150px);opacity:.28;animation:fade 1.6s .6s both}}
.gear svg{{display:block;animation:spin 70s linear infinite}}.gear path,.gear circle{{fill:none;stroke:var(--clay2);stroke-width:1.2;vector-effect:non-scaling-stroke}}
.gear.g2{{right:auto;left:6vw;top:16vh;bottom:auto;width:clamp(44px,6vw,80px);opacity:.18}}.gear.g2 svg{{animation-direction:reverse;animation-duration:50s}}
.motes i{{position:absolute;left:var(--x);top:var(--y);width:var(--s);height:var(--s);border-radius:50%;background:var(--clay2);opacity:0;animation:mote var(--t) ease-in-out var(--d) infinite}}
/* card */
.card{{position:relative;width:min(400px,calc(100vw - 32px));padding:34px 32px 28px;background:rgba(30,28,25,.86);border:1px solid var(--line2);border-radius:14px;box-shadow:0 24px 60px rgba(0,0,0,.45);animation:card .9s .15s var(--out) both;backdrop-filter:blur(6px)}}
.card>*{{animation:up .7s var(--out) both}}.card>:nth-child(1){{animation-delay:.45s}}.card>:nth-child(2){{animation-delay:.55s}}.card>:nth-child(3){{animation-delay:.65s}}.card>:nth-child(4){{animation-delay:.75s}}.card>:nth-child(5){{animation-delay:.85s}}.card>:nth-child(6){{animation-delay:.95s}}
.wave{{display:flex;align-items:center;gap:3px;height:34px;margin-bottom:18px}}
.wave i{{width:3px;height:100%;border-radius:2px;background:var(--clay);transform:scaleY(var(--a,.2));transform-origin:center;animation:wave 1.9s ease-in-out calc(var(--i)*-.11s) infinite;opacity:.9}}
body:has(input:focus) .wave i{{animation-duration:.9s}}body.busy .wave i{{animation-duration:.55s}}
.eyebrow{{font:600 11px/1 var(--ui);letter-spacing:.16em;text-transform:uppercase;color:var(--clay2);margin:0 0 10px}}
h1{{font:500 34px/1.1 var(--serif);margin:0 0 6px;letter-spacing:-.01em}}.sub{{margin:0 0 24px;color:var(--mute);font-size:14px}}
.f{{position:relative;margin-bottom:16px}}.f input{{width:100%;background:var(--sunk);color:var(--text);border:1px solid var(--line2);border-radius:8px;padding:22px 12px 8px;font:16px var(--ui);outline:none;transition:border-color .2s,background .2s}}
.f label{{position:absolute;left:13px;top:15px;font-size:15px;color:var(--faint);pointer-events:none;transform-origin:left top;transition:transform .2s var(--out),color .2s}}
.f input:focus+label,.f input:not(:placeholder-shown)+label{{transform:translateY(-9px) scale(.74);color:var(--clay2)}}
.f input:focus{{border-color:var(--clay)}}.f .bar{{position:absolute;left:8px;right:8px;bottom:0;height:2px;background:var(--clay);transform:scaleX(0);transform-origin:left;transition:transform .35s var(--out);border-radius:2px}}.f input:focus~.bar{{transform:scaleX(1)}}
button{{width:100%;margin-top:6px;background:var(--clay);color:#1b140e;border:0;border-radius:8px;padding:13px;font:600 15px var(--ui);cursor:pointer;position:relative;overflow:hidden;transition:background .15s,transform .12s var(--out),box-shadow .2s}}
button:hover{{background:var(--clay2);box-shadow:0 6px 18px rgba(208,138,92,.25);transform:translateY(-1px)}}button:active{{transform:translateY(1px) scale(.992)}}button:disabled{{opacity:.6;cursor:default;transform:none;box-shadow:none}}
button:focus-visible,input:focus-visible{{outline:2px solid var(--clay2);outline-offset:2px}}
.msg{{min-height:20px;margin:12px 0 0;font-size:13.5px;color:var(--bad)}}.msg:empty{{min-height:0;margin:0}}
.foot{{margin:16px 0 0;font-size:12px;color:var(--faint)}}
.card.shake{{animation:shake .45s}}
body.open .card{{opacity:0;transform:translateY(-14px) scale(.98);transition:opacity .5s,transform .5s var(--out)}}body.open .sun{{transform:translateY(-12vh);transition:transform .9s var(--out)}}
@keyframes draw{{from{{stroke-dashoffset:1}}}}@keyframes rise{{from{{transform:translateY(34%);opacity:0}}}}@keyframes breathe{{50%{{transform:translateY(-6px)}}}}
@keyframes fade{{from{{opacity:0}}}}@keyframes spin{{to{{transform:rotate(360deg)}}}}
@keyframes mote{{0%{{opacity:0;transform:translate(0,0)}}20%{{opacity:.55}}80%{{opacity:.35}}100%{{opacity:0;transform:translate(28px,-90px)}}}}
@keyframes card{{from{{opacity:0;transform:translateY(18px) scale(.985)}}}}@keyframes up{{from{{opacity:0;transform:translateY(10px)}}}}
@keyframes wave{{0%,100%{{--a:.18;transform:scaleY(.18)}}50%{{transform:scaleY(1)}}}}
@keyframes shake{{20%{{transform:translateX(-7px)}}40%{{transform:translateX(6px)}}60%{{transform:translateX(-4px)}}80%{{transform:translateX(2px)}}}}
@media (prefers-reduced-motion:reduce){{*,*::before,*::after{{animation:none!important;transition-duration:.01ms!important}}.wave i{{transform:scaleY(calc(.25 + (var(--i)*37 % 70)/100))}}}}
@media (max-height:560px){{.arch,.gear{{display:none}}body{{overflow:auto}}}}
</style></head><body>
<div class="scene" aria-hidden="true">
 <div class="sun"></div>
 <svg class="arch" viewBox="0 0 1200 420" preserveAspectRatio="xMidYMax slice"><path pathLength="1" d="{t1}"/><path class="t2" pathLength="1" d="{t2}"/><path class="ln" pathLength="1" d="M0,400 H1200 M0,300 H1200 M0,230 H1200 M0,218 H1200"/></svg>
 <div class="gear"><svg viewBox="0 0 160 160"><path d="{gear_d}"/><circle cx="80" cy="80" r="18"/></svg></div>
 <div class="gear g2"><svg viewBox="0 0 160 160"><path d="{gear_d}"/><circle cx="80" cy="80" r="18"/></svg></div>
 <div class="motes">{motes}</div>
</div>
<div class="grain" aria-hidden="true"></div>
<main class="card" id="card">
 <div class="wave" aria-hidden="true">{bars}</div>
 <p class="eyebrow">Private workshop</p>
 <h1>Voice Studio</h1>
 <p class="sub">Sign in to open your videos.</p>
 <form id="f" autocomplete="on" novalidate>
  <div class="f"><input id="u" name="username" autocomplete="username" placeholder=" " required><label for="u">Username</label><span class="bar"></span></div>
  <div class="f"><input id="p" name="password" type="password" autocomplete="current-password" placeholder=" " required><label for="p">Password</label><span class="bar"></span></div>
  <button id="go" type="submit">Open the studio</button>
  <p class="msg" id="msg" role="alert" aria-live="assertive"></p>
 </form>
 <p class="foot">The link and password are private. This page works only with JavaScript on.</p>
</main>
<script>
(function(){{
const f=document.getElementById('f'),m=document.getElementById('msg'),go=document.getElementById('go'),card=document.getElementById('card'),u=document.getElementById('u'),p=document.getElementById('p');
const next=new URLSearchParams(location.search).get('next')||'/';let lockT=0;
const say=t=>{{m.textContent=t||''}};
const shake=()=>{{card.classList.remove('shake');void card.offsetWidth;card.classList.add('shake')}};
function lock(s){{clearInterval(lockT);go.disabled=true;const end=Date.now()+s*1000;const tick=()=>{{const r=Math.ceil((end-Date.now())/1000);if(r<=0){{clearInterval(lockT);go.disabled=false;say('');return}}say('Too many wrong tries. You can try again in '+r+' s.')}};tick();lockT=setInterval(tick,500)}}
f.addEventListener('submit',async e=>{{e.preventDefault();if(go.disabled)return;if(!u.value||!p.value){{say('Enter the username and the password.');shake();return}}
 say('');go.disabled=true;document.body.classList.add('busy');go.textContent='Opening…';
 try{{const r=await fetch('/login?next='+encodeURIComponent(next),{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify({{user:u.value,password:p.value}}),credentials:'same-origin'}});
  const d=await r.json().catch(()=>({{}}));
  if(r.ok&&d.ok){{p.value='';document.body.classList.remove('busy');document.body.classList.add('open');setTimeout(()=>location.replace(d.next||'/'),matchMedia('(prefers-reduced-motion:reduce)').matches?0:650);return}}
  p.value='';p.focus();shake();
  if(r.status===429){{lock(d.retry_in||30)}}else{{say(r.status===401?'That username or password is not right.':'The server refused the request ('+r.status+').');go.disabled=false}}
 }}catch(x){{say('Cannot reach the server. If Colab was closed, start the notebook again.');shake();go.disabled=false}}
 document.body.classList.remove('busy');if(!document.body.classList.contains('open'))go.textContent='Open the studio'}});
u.focus();
}})();
</script></body></html>'''
open("login.html", "w").write(html)
print(len(html))
