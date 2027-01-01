"""Build the local, private V1 cue viewer. No video data is embedded."""
import csv,html,json
from pathlib import Path
rows=list(csv.DictReader(open('timeline.csv')))
edit=list(csv.DictReader(open('../film/edit.csv')))
cursor=shot=0
for r in rows:
 a,b,c,d=[int(r[k]) for k in ('start_frame','end_exclusive_frame','first_shot','last_shot')]
 assert a==cursor==int(edit[c]['frame_in']) and c==shot
 assert b==int(edit[d]['frame_out_exclusive']) and b>a
 assert all(r.values()) and r['priority'] in ('1','2')
 cursor,shot=b,d+1
assert (cursor,shot)==(18581,154)
page="""<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width, initial-scale=1">
<title>Inana’s Descent · Review V1</title>
<style>
*{box-sizing:border-box}body{margin:0 auto;background:#111719;color:#f7ebd6;font:16px/1.5 system-ui;max-width:1460px;padding:3vw}h1,h2{font:normal 2.4rem Georgia;margin:0 0 .45em}h2{font-size:1.6rem;margin-top:.8em}main{display:grid;grid-template-columns:minmax(0,2fr) minmax(300px,1fr);gap:3vw}video{display:block;width:100%;aspect-ratio:16/9;background:black}nav{max-height:84vh;overflow:auto}button{font:inherit;color:inherit;cursor:pointer;background:#1d282a;border:1px solid #465453;padding:.6em .9em;text-align:left}nav button{display:grid;grid-template-columns:4em auto;width:100%;border-width:0 0 1px}button:hover,button[aria-current=true]{background:#3d503e}span,strong,b{color:#eabd77}span{font-variant-numeric:tabular-nums}p{margin:.65em 0}header{display:flex;align-items:center;gap:1.2em;flex-wrap:wrap;margin-bottom:1em}#cue{margin-top:.8em}small{color:#c1cac8}button:focus-visible{outline:3px solid #ffcd77;outline-offset:-3px}@media(max-width:820px){main{display:block}nav{margin-top:1.5em;max-height:45vh}h1{font-size:1.9rem}}
</style>
<header><h1>Inana’s Descent</h1><small>V1 picture and mix · V2 proposals · 24 fps</small></header>
<main><section><video id="film" controls preload="metadata" src="../film/Inana-v1.mp4"></video>
<div id="cue"><button id="play">Play selected scene</button> <label><input type="checkbox" id="hold" checked> Pause at next cut group</label></div>
<article aria-live="polite"></article></section><nav aria-label="Scenes"></nav></main>
<script>
const rows=RECORDS,vid=document.querySelector('video'),nav=document.querySelector('nav'),detail=document.querySelector('article');
const stamp=f=>[Math.floor(f/1440),Math.floor(f/24)%60].map(n=>String(n).padStart(2,'0')).join(':' );
let current=0,armed=false;
function choose(i,jump){
 current=i;let r=rows[i];
 if(jump){vid.pause();vid.currentTime=r.start_frame/24;armed=true}
 Array.from(nav.children).forEach((b,n)=>b.setAttribute('aria-current',n===i?'true':'false'));
 detail.innerHTML='<h2>'+r.sequence+'</h2><small>Priority '+r.priority+' · Shots '+r.first_shot+'–'+r.last_shot+' · '+stamp(r.start_frame)+'–'+stamp(r.end_exclusive_frame)+'</small>'+[['Picture','picture'],['Sound','sound'],['Check','pass_test']].map(([title,k])=>'<p><strong>'+title+'</strong> &nbsp;'+r[k]+'</p>').join('');
}
rows.forEach((r,i)=>{let b=document.createElement('button');b.innerHTML='<span>'+stamp(r.start_frame)+'</span>'+r.sequence;b.onclick=()=>choose(i,true);nav.append(b)});
choose(0,false);
document.querySelector('#play').onclick=()=>{choose(current,true);vid.play()};
vid.ontimeupdate=()=>{if(armed && document.querySelector('#hold').checked && vid.currentTime>=rows[current].end_exclusive_frame/24){vid.pause();armed=false}};
vid.onerror=()=>{detail.textContent='Keep this file in v2-plan beside the private film directory to play V1.'};
</script></html>"""
data=json.dumps([{k:html.escape(v) for k,v in r.items()} for r in rows],ensure_ascii=False)
Path('review.html').write_text(page.replace('RECORDS',data))
