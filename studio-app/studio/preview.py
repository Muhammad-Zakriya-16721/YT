"""A self-contained page that plays the episode and highlights each word as it is spoken.
Purpose: let a human verify subtitle timing by ear, and find a consistent early/late bias (the nudge slider shows it;
put the number into settings['sub_shift'] to correct all subtitles). Words are rendered with textContent only.
"""
import json

_PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Sync preview</title><style>
:root{color-scheme:dark}body{margin:0;background:#171614;color:#ebe6dd;font:15px/1.6 system-ui,sans-serif}
main{max-width:760px;margin:0 auto;padding:24px 20px 120px}
#text{font:20px/1.9 Georgia,serif;color:#948e82}#text span{cursor:pointer;padding:1px 2px;border-radius:4px;transition:color .12s,background .12s}
#text span.done{color:#cfc9be}#text span.now{color:#1b130d;background:#d08a5c}
.bar{position:fixed;left:0;right:0;bottom:0;background:#12110f;border-top:1px solid rgba(255,244,228,.14);padding:12px 20px}
.bar div{max-width:760px;margin:0 auto;display:flex;gap:18px;align-items:center;flex-wrap:wrap}
audio{flex:1;min-width:260px}label{color:#aea89b;font-size:13px}output{font-family:ui-monospace,monospace;color:#ebe6dd}
h1{font:500 22px Georgia,serif;margin:0 0 6px}p.s{color:#aea89b;margin:0 0 22px}
</style></head><body><main><h1>Sync preview</h1><p class="s">Press play. If the highlight is consistently early or late, move the slider until it feels right, then use that value (seconds) as <code>sub_shift</code>. Positive = subtitles appear earlier; the default is 0 (the range you liked is 0 to 0.3).</p>
<div id="text"></div></main>
<div class="bar"><div><audio id="a" controls src="__AUDIO__"></audio>
<label>Speed <select id="sp"><option>0.5</option><option>0.75</option><option selected>1</option></select></label>
<label>Highlight shift <input id="sh" type="range" min="0" max="0.3" step="0.01" value="0"> <output id="sv">0.00 s</output></label></div></div>
<script>
const WORDS=__WORDS__;const box=document.getElementById('text'),a=document.getElementById('a'),sh=document.getElementById('sh'),sv=document.getElementById('sv');
const spans=WORDS.map((w,i)=>{const s=document.createElement('span');s.textContent=w[0];s.onclick=()=>{a.currentTime=Math.max(0,w[1]-shift());a.play().catch(()=>{})};box.appendChild(s);box.appendChild(document.createTextNode(' '));return s});
const shift=()=>parseFloat(sh.value);let cur=-1;
function update(t){t+=shift();let lo=0,hi=WORDS.length-1,idx=-1;while(lo<=hi){const m=(lo+hi)>>1;if(WORDS[m][1]<=t){idx=m;lo=m+1}else hi=m-1}
 if(idx>=0&&t>WORDS[idx][2]+0.4)idx=-1;if(idx===cur)return;cur=idx;spans.forEach((s,i)=>{s.className=i<idx?'done':i===idx?'now':''});if(idx>=0&&a.paused===false)spans[idx].scrollIntoView({block:'center',behavior:'smooth'})}
window.__update=update;sh.oninput=()=>{sv.textContent=shift().toFixed(2)+' s';update(a.currentTime)};document.getElementById('sp').onchange=e=>a.playbackRate=parseFloat(e.target.value);
(function f(){if(!window.__manual)update(a.currentTime);requestAnimationFrame(f)})();
</script></body></html>"""


def build_preview(words, audio_src="episode.wav"):
    """words: list of [text, start_seconds, end_seconds] on the combined timeline."""
    data = json.dumps([[str(t), float(s), float(e)] for t, s, e in words], ensure_ascii=False)
    data = data.replace("</", "<\\/").replace("<!--", "<\\!--")           # cannot close the script tag from inside the data
    return _PAGE.replace("__WORDS__", data).replace("__AUDIO__", json.dumps(audio_src)[1:-1])
