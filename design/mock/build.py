# Builds ms_S1..S8.html (static mockups). Run: python3 build.py
import os
D=os.path.dirname(os.path.abspath(__file__))
CSS="""
:root{--bg:#171614;--rail:#141311;--raise:#1e1c19;--sunk:#12110f;--pop:#242220;--line:rgba(255,244,228,.08);--line2:rgba(255,244,228,.14);--text:#ebe6dd;--mute:#aea89b;--faint:#948e82;--clay:#d08a5c;--clay2:#e6b48f;--clay-soft:rgba(208,138,92,.14);--ok:#93b57a;--warn:#d6a24a;--bad:#d4695a;--ui:"Inter","SF Pro Text","Segoe UI",system-ui,sans-serif;--serif:"Iowan Old Style","Charter","Source Serif 4",Georgia,"DejaVu Serif",serif;--mono:"JetBrains Mono","SF Mono",ui-monospace,"DejaVu Sans Mono",monospace}
*{box-sizing:border-box;margin:0;padding:0}html,body{width:1440px;height:900px}
body{background:var(--bg);color:var(--text);font:13px/1.45 var(--ui);overflow:hidden;position:relative}
.num{font-family:var(--mono);font-variant-numeric:tabular-nums}
.app{display:grid;grid-template-rows:46px 1fr;height:900px}
.top{display:grid;grid-template-columns:300px 1fr 340px;align-items:center;border-bottom:1px solid var(--line)}
.brand{padding:0 20px;font-weight:600;white-space:nowrap}.brand span{color:var(--faint);font-weight:400}
.tabs{display:flex;gap:26px;justify-content:center;height:100%}
.tab{color:var(--mute);height:100%;display:flex;align-items:center;position:relative;gap:6px}.tab.on{color:var(--text)}.tab.on:after{content:"";position:absolute;left:0;right:0;bottom:-1px;height:2px;background:var(--clay);border-radius:2px}
.tab .tag{font-size:10px;padding:0 6px}
.topr{display:flex;justify-content:flex-end;gap:10px;padding:0 20px;align-items:center}
.btn{border:1px solid var(--line2);border-radius:8px;padding:7px 13px;white-space:nowrap;display:inline-flex;gap:6px;align-items:center;color:var(--text)}
.btn.pri{background:var(--clay);border-color:var(--clay);color:#1c120b;font-weight:600}.btn.sm{padding:4px 10px;font-size:12px}.btn.dim{color:var(--mute)}.btn.danger{border-color:rgba(212,105,90,.5);color:#e48f81}.btn.dis{opacity:.4}
.btn.ic{width:30px;height:30px;padding:0;justify-content:center;border-radius:50%;font:600 13px var(--serif);font-style:italic}
.cap{font-size:11px;letter-spacing:.09em;text-transform:uppercase;color:var(--faint)}.sub{color:var(--mute)}.faint{color:var(--faint)}
h1.t{font:500 26px/1.25 var(--serif);letter-spacing:-.01em}h2.t{font:500 19px/1.3 var(--serif)}
.tag{font-size:11px;color:var(--faint);border:1px solid var(--line);border-radius:99px;padding:1px 9px;white-space:nowrap;display:inline-block}
.tag.ok{color:var(--ok);border-color:rgba(147,181,122,.35)}.tag.wn{color:var(--warn);border-color:rgba(214,162,74,.35)}.tag.bd{color:#e48f81;border-color:rgba(212,105,90,.4)}.tag.cl{color:var(--clay2);border-color:rgba(208,138,92,.45);background:var(--clay-soft)}
.card{background:var(--raise);border:1px solid var(--line);border-radius:12px;padding:16px}
.card.sel{border-color:rgba(208,138,92,.5)}
.row{display:flex;align-items:center;justify-content:space-between;gap:10px}.g8{gap:8px}.g12{gap:12px}.fl{display:flex}.col{display:flex;flex-direction:column}.wrap{flex-wrap:wrap}
.ph{background:repeating-linear-gradient(135deg,#2a2825 0 10px,#262421 10px 20px);border:1px solid var(--line);border-radius:8px;display:grid;place-items:center;color:var(--faint);font:11px var(--mono)}
.inp{background:var(--sunk);border:1px solid var(--line2);border-radius:8px;padding:8px 11px;color:var(--text);min-height:34px}
.inp.area{min-height:80px}
.seg2{display:inline-flex;background:var(--sunk);border:1px solid var(--line);border-radius:8px;padding:2px}.seg2 b{font-weight:400;padding:4px 11px;border-radius:6px;color:var(--mute)}.seg2 b.on{background:#2c2924;color:var(--text)}
.cb{width:18px;height:18px;border-radius:6px;border:1.5px solid var(--faint);flex:none;display:grid;place-items:center}.cb.on{background:var(--clay);border-color:var(--clay);color:#1b130d;font-size:12px;font-weight:700}
.rad{width:18px;height:18px;border-radius:50%;border:1.5px solid var(--faint);flex:none;display:grid;place-items:center}.rad.on{border-color:var(--clay)}.rad.on:after{content:"";width:8px;height:8px;border-radius:50%;background:var(--clay)}
.sw{width:32px;height:19px;border-radius:99px;background:var(--line2);position:relative;flex:none}.sw:after{content:"";position:absolute;top:2.5px;left:2.5px;width:14px;height:14px;border-radius:99px;background:var(--mute)}.sw.on{background:var(--clay)}.sw.on:after{left:15.5px;background:#1b130d}
.dot{width:8px;height:8px;border-radius:50%;background:var(--faint);display:inline-block;flex:none}.dot.ok{background:var(--ok)}.dot.wn{background:var(--warn)}.dot.bd{background:var(--bad)}.dot.cl{background:var(--clay)}
.bar{height:6px;border-radius:9px;background:var(--line2);overflow:hidden}.bar i{display:block;height:100%;background:linear-gradient(90deg,var(--clay),var(--clay2))}
.tbl .r,.tbl .h{display:grid;align-items:center;gap:14px}.tbl .r{padding:9px 0;border-top:1px solid var(--line)}.tbl .h{color:var(--faint);font-size:11px;letter-spacing:.08em;text-transform:uppercase;padding:6px 0}
.body{display:grid;min-height:0}
.rail{background:var(--rail);border-right:1px solid var(--line);padding:18px 0;min-height:0;overflow:hidden}
.rail .cap{padding:0 20px;margin-bottom:8px}
.ri{padding:8px 20px;display:flex;align-items:center;gap:10px;color:var(--mute)}.ri.on{background:var(--clay-soft);color:var(--text);box-shadow:inset 2px 0 var(--clay)}
.main{padding:26px 34px;min-height:0;overflow:hidden}
.pk{border:1px dashed rgba(208,138,92,.5);color:var(--clay2);background:var(--clay-soft);border-radius:8px;padding:6px 11px;font-size:12px;display:inline-flex;gap:6px}
.stamp{position:absolute;left:14px;bottom:8px;font:10px var(--mono);color:var(--faint);opacity:.8;z-index:5}
.tools{display:flex;gap:8px;align-items:center}
"""
TABS=["Script","Voice","Visuals","Words","Media","Preview","Package"]
def shell(inner,tab=None,proj="Aqueducts of Rome",extra="",home=False):
    t=""
    if not home:
        for x in TABS:
            tg=' <span class="tag cl">transcript</span>' if x=="Words" else ""
            t+=f'<div class="tab{" on" if x==tab else ""}">{x}{tg}</div>'
    brand=f'Voice Studio <span>/ {proj}</span>' if not home else 'Voice Studio'
    return f'''<!doctype html><html><head><meta charset="utf-8"><title>mock</title><style>{CSS}</style></head><body>
<div class="app"><div class="top"><div class="brand">{brand}</div><div class="tabs">{t}</div>
<div class="topr"><span class="faint" style="font-size:12px">Saved just now</span><span class="btn ic" title="Info">i</span><span class="btn sm dim">Settings</span></div></div>{inner}</div>
<div class="stamp">MOCK - invented demo content (placeholder text), not real data</div>{extra}</body></html>'''
def tools(copy=True,paste=True,label="Copy AI instructions"):
    s=""
    if paste: s+='<span class="btn sm">&#123;&#125; Paste JSON</span>'
    if copy: s+=f'<span class="btn sm">&#10064; {label}</span>'
    return f'<div class="tools">{s}</div>'
def ph(w,h,t="image"): return f'<div class="ph" style="width:{w}px;height:{h}px">{t}</div>'
def save(n,h): open(f"{D}/ms_{n}.html","w").write(h)

# ---------- S1
projs=[("Aqueducts of Rome","Voice done, visuals: picks 9/14","Draft ready","cl",[1,1,1,0,0],"Today 14:20"),
("How the Pantheon dome stays up","Script v2 written","Script","",[1,0,0,0,0],"Yesterday"),
("Roman roads: the 400,000 km myth","Rendered final","Published","ok",[1,1,1,1,1],"28 Nov"),
("Byzantine fire: what we know","Plan pasted, search failed (rate limit)","Needs attention","wn",[1,1,1,0,0],"25 Nov"),
("Short: Concrete that heals (placeholder)","Package: disclosure unchecked","Package","cl",[1,1,1,1,0],"22 Nov")]
rows=""
for n,s,st,c,p,d in projs:
    pr="".join(f'<span class="dot {"ok" if x else ""}" style="width:22px;height:5px;border-radius:3px"></span>' for x in p)
    rows+=f'<div class="r" style="grid-template-columns:70px 1fr 150px 130px 90px"><div class="ph" style="width:60px;height:36px">16:9</div><div><div style="font:500 15px var(--serif)">{n}</div><div class="faint" style="font-size:12px">{s}</div></div><div class="fl g8" style="gap:3px">{pr}</div><div><span class="tag {c}">{st}</span></div><div class="faint num" style="text-align:right">{d}</div></div>'
inner=f'''<div class="body" style="grid-template-columns:240px 1fr"><div class="rail"><div class="cap">Library</div><div class="ri on">Videos <span class="num faint" style="margin-left:auto">5</span></div><div class="ri">Voices <span class="num faint" style="margin-left:auto">1</span></div><div class="ri">Channel look</div><div class="ri">Sources and licences</div><div class="cap" style="margin-top:22px">Help</div><div class="ri">How a video is made</div><div class="ri">Paste JSON anywhere</div></div>
<div class="main" style="padding:34px 56px"><div class="row" style="align-items:flex-end"><div><div class="cap">Welcome back</div><h1 class="t" style="margin-top:4px">Your videos</h1></div><div class="tools"><div class="inp sub" style="width:240px">Search videos</div><span class="btn pri">+ New video</span></div></div>
<div class="fl g12" style="margin:26px 0 22px"><div class="card sel" style="flex:1.4;padding:20px"><div class="cap">Continue</div><h2 class="t" style="margin:6px 0 4px">Aqueducts of Rome</h2><div class="sub">Next step: finish picks for 5 beats, then Compile.</div><div class="bar" style="margin:14px 0 6px"><i style="width:58%"></i></div><div class="row"><span class="faint num">3 of 5 stages done</span><span class="btn pri sm">Open Visuals &rarr;</span></div></div>
<div class="card" style="flex:1;padding:20px;border-style:dashed;border-color:var(--line2)"><div class="cap">Start</div><h2 class="t" style="margin:6px 0 4px">New video</h2><div class="sub">Pick title, aspect and narrator, paste a script, hear it back.</div><div class="fl g8" style="margin-top:16px"><span class="btn sm pri">+ New video</span><span class="btn sm">&#123;&#125; Import project JSON</span></div></div></div>
<div class="cap" style="margin-bottom:6px">All videos</div><div class="tbl"><div class="h" style="grid-template-columns:70px 1fr 150px 130px 90px"><span></span><span>Title</span><span>Stages</span><span>Status</span><span style="text-align:right">Edited</span></div>{rows}</div>
<div class="faint" style="margin-top:14px;font-size:12px">Stages: Script, Voice, Visuals, Render, Package. Titles are placeholder.</div></div></div>'''
save("S1",shell(inner,home=True))

# ---------- S2
def step(n,t,on=False,done=False):
    c="var(--clay)" if on else "var(--line2)"
    return f'<div class="fl g8" style="align-items:center;color:{"var(--text)" if on else "var(--faint)"}"><span class="num" style="width:22px;height:22px;border-radius:50%;border:1px solid {c};display:grid;place-items:center;font-size:11px;{"background:var(--clay);color:#1b130d" if done else ""}">{"&#10003;" if done else n}</span>{t}</div>'
steps='<div class="fl g12" style="align-items:center">'+step(1,"Video + Voice",True)+'<span class="faint">&mdash;</span>'+step(2,"Script")+'<span class="faint">&mdash;</span>'+step(3,"Hear it")+'<span class="faint">&mdash;</span>'+step(4,"Done")+'</div>'
vcard=lambda n,s,on,x="": f'<div class="card {"sel" if on else ""}" style="padding:12px 14px"><div class="row"><div class="fl g12" style="align-items:center"><div class="rad {"on" if on else ""}"></div><div><div style="font-weight:600">{n}</div><div class="faint" style="font-size:12px">{s}</div></div></div><div class="fl g8" style="align-items:center">{x}<span class="btn sm">&#9654; Sample</span></div></div></div>'
inner=f'''<div class="main" style="padding:30px 0;display:grid;grid-template-columns:1fr 1100px 1fr"><div></div><div><div class="row" style="margin-bottom:22px"><div><div class="cap">New video &middot; step 1 of 4</div><h1 class="t" style="margin-top:4px">Video and voice</h1></div>{steps}</div>
<div class="fl g12" style="align-items:flex-start"><div class="card" style="flex:1;padding:22px"><div class="cap" style="margin-bottom:12px">Video</div>
<div class="col g12" style="gap:14px"><div><div class="sub" style="margin-bottom:5px">Working title</div><div class="inp">Aqueducts of Rome</div></div>
<div><div class="sub" style="margin-bottom:5px">Format</div><div class="fl g12" style="align-items:center"><span class="seg2"><b class="on">16:9 video</b><b>9:16 Short</b></span><span class="faint" style="font-size:12px">Changeable later; Shorts re-cuts picks.</span></div></div>
<div><div class="sub" style="margin-bottom:5px">Target length</div><div class="fl g8" style="align-items:center"><div class="inp num" style="width:90px">8:00</div><span class="faint">min (estimate only)</span></div></div>
<div><div class="sub" style="margin-bottom:5px">Channel look</div><div class="inp">Archive-first, warm grain, serif cards &#9662;</div></div>
<div class="row"><span class="lab sub">AI-made media may appear in this video</span><span class="sw on"></span></div>
<div class="faint" style="font-size:12px">When on, the Package step reminds you about the AI-use disclosure.</div></div></div>
<div class="card" style="flex:1;padding:22px"><div class="row" style="margin-bottom:12px"><span class="cap">Narrator voice</span><span class="btn sm">&#8593; Import voice</span></div>
<div class="col" style="gap:10px">{vcard("narrator_v2","Your voice &middot; Drive &middot; 14 s reference",True,'<span class="tag ok">ready</span>')}{vcard("narrator_calm (placeholder)","Imported &middot; 9 s reference",False)}{vcard("Describe a voice...","Design from a text description",False,'<span class="tag">new</span>')}</div>
<div style="margin-top:16px"><div class="row"><span class="lab sub">Speed</span><span class="num">1.00&times;</span></div><div style="height:2px;background:var(--line2);margin:12px 0;position:relative"><i style="position:absolute;left:0;width:42%;height:2px;background:var(--clay)"></i><i style="position:absolute;left:42%;top:-6px;width:14px;height:14px;border-radius:50%;background:var(--text)"></i></div></div>
<div class="faint" style="font-size:12px">Speed applies to new audio only; existing paragraphs keep their audio.</div></div></div>
<div class="row" style="margin-top:22px"><span class="btn dim">Cancel</span><div class="fl g8"><span class="btn">&#123;&#125; Paste project JSON</span><span class="btn pri">Next: Script &rarr;</span></div></div></div><div></div></div>'''
save("S2",shell(inner,home=True))

# ---------- S3
paras=[("Introduction","ok","heard",32),("Why Rome needed water","ok","heard",41),("The first aqueduct, 312 BC","ok","heard",38),("Gradients and surveyors","wn","stale",46),("Arches, siphons, and lead","ok","new",44),("The Aqua Claudia","","",39),("Who paid and who stole","","",36),("Decline and the cut of 537","","",42),("What still runs today","","",30)]
rl=""
for i,(t,c,h,s) in enumerate(paras,1):
    chip={"heard":'<span class="tag ok">heard</span>',"stale":'<span class="tag wn">stale</span>',"new":'<span class="tag cl">to hear</span>',"":'<span class="tag">no audio</span>'}[h]
    rl+=f'<div class="ri{" on" if i==4 else ""}" style="padding:9px 16px 9px 20px"><span class="num faint" style="width:18px">{i}</span><span style="flex:1;overflow:hidden;white-space:nowrap;text-overflow:ellipsis">{t}</span>{chip}</div>'
inner=f'''<div class="body" style="grid-template-columns:300px 1fr 330px"><div class="rail"><div class="row" style="padding:0 20px 8px"><span class="cap" style="padding:0;margin:0">Paragraphs</span><span class="btn sm dim">+ Add</span></div>{rl}<div style="padding:16px 20px"><div class="bar"><i style="width:55%"></i></div><div class="faint num" style="font-size:12px;margin-top:6px">5 of 9 have audio &middot; 3 heard</div></div></div>
<div class="main" style="padding:26px 46px"><div class="row" style="margin-bottom:16px"><div><div class="cap">Script &middot; paragraph 4 of 9</div><h1 class="t" style="margin-top:2px">Gradients and surveyors</h1></div>{tools()}</div>
<div class="card" style="background:rgba(214,162,74,.08);border-color:rgba(214,162,74,.35);padding:10px 14px;margin-bottom:16px" ><div class="row"><span style="color:var(--warn)">&#9888; Audio is stale: the text changed after this audio was made. Regenerate before rendering.</span><span class="btn sm">Regenerate</span></div></div>
<div style="font:400 19px/1.75 var(--serif);max-width:700px;color:#e2dccf"><p style="opacity:.55;margin-bottom:18px">The channel carried water from springs fifty kilometres away, and the Romans had no pumps to help it along. (placeholder text)</p>
<p style="padding:10px 14px;margin:0 -14px;background:var(--sunk);border-radius:10px;border-left:2px solid var(--warn)">Everything depended on a gentle slope. Surveyors used a chorobates, a long table with a groove of water, to keep the fall near one part in four hundred<span style="background:rgba(214,162,74,.25);border-radius:3px;padding:0 2px"> &mdash; too steep and the water would wear the stone</span>, too shallow and it would stall.</p>
<p style="opacity:.55;margin-top:18px">In places the fall was only a few centimetres over a kilometre. (placeholder text)</p></div>
<div class="row" style="margin-top:20px;max-width:700px"><div class="fl g12 faint num" style="font-size:12px"><span>38 words</span><span>&middot;</span><span>est. 14.6 s</span><span>&middot;</span><span>audio 15.1 s (old text)</span></div><div class="fl g8"><span class="btn sm dim">Undo</span><span class="btn sm">&#9654; Make audio</span></div></div></div>
<div class="rail" style="border-right:0;border-left:1px solid var(--line);padding:18px 20px"><div class="cap" style="padding:0">Audio &middot; paragraph 4</div>
<div class="card" style="margin:10px 0 18px;padding:12px"><div class="row"><span class="btn sm">&#9654;</span><div class="ph" style="flex:1;height:34px;margin:0 10px;font-size:10px">waveform</div><span class="num faint">0:15</span></div><div class="faint" style="font-size:12px;margin-top:6px">Made 14:02 from the older text</div></div>
<div class="cap" style="padding:0;margin-bottom:8px">Heard back</div><div class="faint" style="font-size:12px;margin-bottom:8px">Automatic checks can miss a robotic word. Only your ear marks this.</div>
<div class="col" style="gap:6px"><div class="btn" style="justify-content:space-between"><span class="fl g8"><span class="cb on">&#10003;</span>Sounds right</span><span class="faint">H</span></div><div class="btn" style="justify-content:space-between"><span class="fl g8"><span class="cb"></span>Redo this one</span><span class="faint">R</span></div><div class="btn dim" style="justify-content:space-between"><span class="fl g8"><span class="cb"></span>Not heard yet</span></div></div>
<div class="faint" style="font-size:11px;margin-top:8px">Changing the text clears this mark.</div>
<div class="cap" style="padding:0;margin:20px 0 8px">Estimates</div><div class="tbl"><div class="r" style="grid-template-columns:1fr auto;padding:6px 0"><span class="sub">This paragraph</span><span class="num">~14.6 s</span></div><div class="r" style="grid-template-columns:1fr auto;padding:6px 0"><span class="sub">Whole script</span><span class="num">~6:12</span></div><div class="r" style="grid-template-columns:1fr auto;padding:6px 0"><span class="sub">Audio for 9 paragraphs</span><span class="num">~4 min</span></div></div>
<div class="faint" style="font-size:11px;margin-top:6px">Rough guide; see the Info card for this session's measured speed.</div>
<div class="row" style="margin-top:18px"><span class="btn sm">Words view &rarr;</span><span class="btn sm dim">Make all audio</span></div></div></div>'''
s3=shell(inner,"Script")
save("S3",s3)

# ---------- S4
def sc(n,t,chip,cls,sub,on=False):
    return f'<div class="card {"sel" if on else ""}" style="padding:12px 14px"><div class="row"><div class="fl g8" style="align-items:center"><span class="num" style="width:22px;height:22px;border-radius:50%;border:1px solid {"var(--clay)" if on else "var(--line2)"};display:grid;place-items:center;font-size:11px">{n}</span><b style="font-weight:600">{t}</b></div><span class="tag {cls}">{chip}</span></div><div class="faint" style="font-size:12px;margin:5px 0 0 30px">{sub}</div></div>'
pk=[("1","0:00","Aerial Pont du Gard","photo","12.3 &middot; CC0 &middot; Wikimedia","ok"),("2","0:07","Gradient diagram (card)","diagram","own &middot; generated","ok"),("3","0:15","Chorobates reconstruction","photo","needs pick (4 candidates)","wn"),("4","0:22","Siphon cross-section","diagram","own &middot; generated","ok"),("5","0:31","Lead pipe, Pompeii","photo","stale: text changed","wn"),("6","0:38","Aqua Claudia arches","photo","9.1 &middot; PD &middot; Wikimedia","ok"),("7","0:46","Legend of the Vestal flood (placeholder)","media","blocked: no AI label","bd")]
pr=""
for b,t0,t,k,p,s in pk:
    c={"ok":"ok","wn":"wn","bd":"bd"}[s]; st={"ok":"ok","wn":"needs pick","bd":"blocked"}[s]
    if "stale" in p: st="stale"
    pr+=f'<div class="r" style="grid-template-columns:28px 44px 44px 1fr 70px 230px 90px"><span class="num faint">{b}</span><span class="num faint">{t0}</span><div class="ph" style="width:44px;height:28px;font-size:9px">thumb</div><span>{t}</span><span class="tag">{k}</span><span class="sub" style="font-size:12px">{p}</span><span class="tag {c}">{st}</span></div>'
inner=f'''<div class="body" style="grid-template-columns:360px 1fr"><div class="rail" style="padding:22px 20px"><div class="cap" style="padding:0">Visuals workflow</div><div class="col" style="gap:8px;margin-top:10px">{sc(1,"Beats","14 beats","ok","From the approved script")}{sc(2,"Plan paste","ok","ok","visual_plan applied, 0 errors")}{sc(3,"Search","1 source slow","wn","Wikimedia ok, Commons rate-limited")}{sc(4,"Picks","9 of 14","cl","3 need a pick, 1 stale, 1 blocked",True)}{sc(5,"Compile","waiting","","Blocked until picks are done")}</div>
<div class="card" style="margin-top:14px;padding:12px 14px"><div class="cap" style="margin-bottom:6px">Easiest path</div><div class="sub" style="font-size:12px">1 Copy the packet. 2 Paste it to your AI. 3 Paste the answer back. The app checks it for you.</div></div></div>
<div class="main"><div class="row" style="margin-bottom:6px"><div><div class="cap">Step 4 of 5</div><h1 class="t" style="margin-top:2px">Picks</h1></div>{tools(copy=False)}</div>
<div class="sub" style="margin-bottom:16px;max-width:760px">The AI check ran first and flagged 5 beats. Pick the missing ones, then re-paste the plan. You review every beat in the Words view before render.</div>
<div class="fl g8" style="margin-bottom:16px"><span class="btn pri">&#10064; Copy picks packet</span><span class="btn">&#123;&#125; Paste visual_plan with picks</span><span class="btn dim">Search again</span><span class="btn" style="margin-left:auto">Open Words view &rarr;</span></div>
<div class="card" style="padding:6px 16px 12px"><div class="tbl"><div class="h" style="grid-template-columns:28px 44px 44px 1fr 70px 230px 90px"><span>#</span><span>At</span><span></span><span>Beat</span><span>Type</span><span>Pick</span><span>State</span></div>{pr}</div></div>
<div class="row" style="margin-top:16px"><span class="faint" style="font-size:12px">The packet wraps candidate text in an UNTRUSTED DATA block, so pasted titles cannot act as instructions.</span><div class="fl g8"><span class="btn dim">&larr; Search</span><span class="btn dis">Compile &rarr;</span></div></div></div></div>'''
save("S4",shell(inner,"Visuals"))

# ---------- S5
tl=[(7,"ok"),(9,"ok"),(8,"wn"),(10,"ok"),(6,"wn"),(12,"ok"),(8,"ok"),(9,"bd"),(7,"ok"),(8,"ok")]
col={"ok":"#3b4a31","wn":"#5c4a22","bd":"#5c2e28"};tot=sum(a for a,_ in tl)
tb="".join(f'<div style="flex:{a};background:{col[c]};border:1px solid {"rgba(212,105,90,.6)" if c=="bd" else "var(--line2)"};border-radius:6px;height:44px;padding:4px 6px;font:10px var(--mono);color:var(--mute);overflow:hidden">{i}<br>{a}s</div>' for i,(a,c) in enumerate(tl,1))
rd=[("Script approved, audio heard back",1),("All 14 beats have a pick",1),("Words-view review: 11 of 14 beats",0),("AI labels set on media beats",1),("No stale audio",0)]
rl="".join(f'<div class="row" style="padding:6px 0;border-top:1px solid var(--line);justify-content:flex-start"><span class="cb {"on" if d else ""}">{"&#10003;" if d else ""}</span><span class="{"" if d else "sub"}">{t}</span></div>' for t,d in rd)
inner=f'''<div class="body" style="grid-template-columns:1fr 380px"><div class="main" style="padding:22px 34px"><div class="row" style="margin-bottom:12px"><div><div class="cap">Preview</div><h1 class="t" style="margin-top:2px">Draft preview</h1></div><div class="fl g8"><span class="btn sm">&#9654; Play range</span><span class="btn sm dim">Beat 8 only</span></div></div>
<div class="ph" style="width:100%;height:468px;border-radius:12px;font-size:13px;position:relative">16:9 draft frame (placeholder)<div style="position:absolute;left:14px;bottom:12px;background:rgba(0,0,0,.55);padding:3px 10px;border-radius:5px;color:var(--text);font:12px var(--ui)">"too steep and the water would wear the stone"</div><div style="position:absolute;right:14px;top:12px" class="tag wn">draft 480p, no grain</div></div>
<div class="row" style="margin:12px 0 6px"><span class="num faint">0:46 / 1:24</span><div class="fl g8 faint" style="font-size:12px"><span><span class="dot ok"></span> ok</span><span><span class="dot wn"></span> needs look</span><span><span class="dot bd"></span> blocked</span></div></div>
<div class="fl" style="gap:3px">{tb}</div><div class="bar" style="margin-top:8px;height:3px"><i style="width:55%"></i></div>
<div class="faint" style="font-size:12px;margin-top:10px">Click a beat to jump; beat 8 is blocked (no pick). Beat 3 and 5 still need a look in Words view.</div></div>
<div class="rail" style="border-right:0;border-left:1px solid var(--line);padding:22px 22px"><div class="cap" style="padding:0">Render</div>
<div class="col" style="gap:14px;margin-top:12px"><div><div class="sub" style="margin-bottom:5px">Quality</div><span class="seg2"><b class="on">Draft</b><b>Final</b></span></div><div><div class="sub" style="margin-bottom:5px">Format</div><span class="seg2"><b class="on">16:9</b><b>Shorts 9:16</b></span></div></div>
<div class="cap" style="padding:0;margin:22px 0 6px">Ready to render?</div>{rl}
<div class="card" style="margin:18px 0 12px;padding:12px"><div class="row"><span>Rendering draft...</span><span class="num">6 / 14 clips</span></div><div class="bar" style="margin:8px 0"><i style="width:43%"></i></div><div class="row faint" style="font-size:12px"><span>Cached clips are reused</span><span class="btn sm danger">Cancel</span></div></div>
<span class="btn pri" style="width:100%;justify-content:center">Render draft</span><div class="faint" style="font-size:11px;margin-top:8px">Final stays locked until the checklist is complete.</div></div></div>'''
save("S5",shell(inner,"Preview"))

# ---------- S6
def mc(n,t,dur,chip,cls,narr,prompt,body,io,lab,hl=False):
    return f'''<div class="card {"sel" if hl else ""}" style="padding:14px;display:grid;grid-template-columns:1fr 260px 240px;gap:18px">
<div><div class="row" style="justify-content:flex-start;gap:10px"><b class="num">Beat {n}</b><span class="num faint">{t} &middot; {dur}</span><span class="tag {cls}">{chip}</span></div>
<div style="font:400 14px/1.5 var(--serif);color:var(--mute);margin:6px 0 8px">"{narr}"</div>
<div class="inp" style="min-height:0;font-size:12px;padding:7px 10px;color:var(--mute)">{prompt}</div><div class="fl g8" style="margin-top:7px"><span class="btn sm">&#10064; Copy prompt</span><span class="btn sm dim">Open Flow</span><span class="tag">9:16 variant off</span></div></div>
<div>{body}</div><div class="col" style="gap:8px">{io}<div><div class="faint" style="font-size:11px;margin-bottom:3px">On-screen label</div>{lab}</div></div></div>'''
drop='<div style="border:1.5px dashed var(--line2);border-radius:10px;height:112px;display:grid;place-items:center;text-align:center;color:var(--mute)"><div>&#8593; Drop or choose<br><span class="faint" style="font-size:12px">image, video, GIF</span></div></div>'
prev=lambda t:f'<div class="ph" style="height:112px;width:100%;position:relative">{t}<span class="tag" style="position:absolute;left:6px;bottom:6px;background:rgba(0,0,0,.5)">clip 3.0 s</span></div>'
io=lambda a,b,n="":f'<div class="row"><span class="sub">In</span><span class="inp num" style="padding:3px 10px;min-height:26px">{a}</span><span class="sub">Out</span><span class="inp num" style="padding:3px 10px;min-height:26px">{b}</span></div><div class="faint" style="font-size:12px">{n}</div>'
cards=mc(3,"0:15","7.0 s","ready","ok","Everything depended on a gentle slope.","Wide shot, Roman surveyor with a chorobates at dawn, painterly, 16:9, no text (placeholder prompt)",prev("preview: clip_03.mp4"),io("0:00.0","0:07.0","Clip 3.0 s: holds last frame 4.0 s"),'<span class="tag cl">AI illustration &#9662;</span>')
cards+=mc(7,"0:46","7.0 s","empty","","The Vestals were said to have prayed as the flood rose. Sources disagree.","Night, flooded forum, torchlight, stylised illustration, 16:9 (placeholder prompt)",drop,'<div class="faint" style="font-size:12px">Claim status: <span class="tag wn">legend</span><br>Narration must say it is disputed.</div>','<span class="tag bd">label required</span>',True)
cards+=mc(9,"1:02","8.0 s","warning","wn","The Aqua Claudia still stands in the park outside the city.","Photoreal drone view of arches at sunset (placeholder prompt)",prev("preview: clip_09.mp4"),io("0:01.2","0:09.2","Photoreal AI: add label or choose stylised"),'<span class="tag wn">Dramatisation, not real footage &#9662;</span>')
inner=f'''<div class="main" style="padding:22px 34px"><div class="row" style="margin-bottom:12px"><div><div class="cap">Media</div><h1 class="t" style="margin-top:2px">Beat media</h1></div>{tools()}</div>
<div class="row" style="margin-bottom:14px"><div class="fl g12" style="align-items:center"><span class="num">7 of 14 beats have media</span><div class="bar" style="width:160px"><i style="width:50%"></i></div></div><div class="fl g12" style="align-items:center"><span class="lab sub">Only empty</span><span class="sw"></span><span class="btn sm dim">Copy all prompts</span></div></div>
<div class="col" style="gap:12px">{cards}</div></div>'''
save("S6",shell(inner,"Media"))

# ---------- S7
tt=[("The Roman engineering trick that outlasted an empire",1,"AI pick"),("How Rome moved a river over mountains",0,""),("Aqueducts of Rome: the math nobody mentions",0,""),("Why Roman water never stopped (placeholder)",0,"")]
tl="".join(f'<div class="row" style="justify-content:flex-start;gap:10px;padding:7px 0;border-top:1px solid var(--line)"><span class="rad {"on" if o else ""}"></span><span style="flex:1">{t}</span><span class="num faint">{len(t)}</span>{"<span class=tag>"+x+"</span>" if x else ""}</div>' for t,o,x in tt)
ds=[("Realistic AI-made scenes are labelled in the video",1),("Studio setting 'Altered or synthetic content' = Yes",1),("Description line about AI visuals added",1),("Narration says legend / disputed where used",0),("No AI person made to look like a real one",1)]
dl="".join(f'<div class="row" style="justify-content:flex-start;padding:7px 0;border-top:1px solid var(--line)"><span class="cb {"on" if d else ""}">{"&#10003;" if d else ""}</span><span class="{"" if d else "sub"}">{t}</span></div>' for t,d in ds)
rr=[("Pont du Gard aerial","Wikimedia","CC0","none","ok"),("Lead pipe, Pompeii","Wikimedia","CC BY-SA 4.0","credit + share-alike","wn"),("Flood illustration","Flow (AI)","own","label on screen","wn"),("Narrator voice","narrator_v2","own","none","ok")]
rt="".join(f'<div class="r" style="grid-template-columns:1fr 130px 130px 190px 70px"><span>{a}</span><span class="sub">{b}</span><span class="sub">{c}</span><span class="sub">{d}</span><span class="tag {e}">{"ok" if e=="ok" else "check"}</span></div>' for a,b,c,d,e in rr)
inner=f'''<div class="main" style="padding:22px 34px"><div class="row" style="margin-bottom:14px"><div><div class="cap">Package &middot; upload sheet</div><h1 class="t" style="margin-top:2px">Ready to publish?</h1></div>{tools()}</div>
<div class="fl g12" style="align-items:flex-start"><div class="col" style="gap:12px;flex:1.25"><div class="card"><div class="cap" style="margin-bottom:6px">Title options</div>{tl}</div>
<div class="card"><div class="row" style="margin-bottom:6px"><span class="cap">Description</span><span class="btn sm dim">&#10064; Copy</span></div><div class="inp" style="font-size:12.5px;line-height:1.6;min-height:236px;color:var(--mute)">How Roman engineers moved water 90 km with no pumps. (placeholder)<br><br><span class="num">0:00</span> Introduction<br><span class="num">0:32</span> Why Rome needed water<br><span class="num">1:10</span> Gradients and surveyors<br><span class="num">2:05</span> Arches, siphons and lead<br><span class="num">3:40</span> What still runs today<br><br>Credits: Pont du Gard aerial, Wikimedia (CC0). Lead pipe, Pompeii, Wikimedia (CC BY-SA 4.0).<br>Some visuals are AI-generated reconstructions, not real footage.</div></div></div>
<div class="col" style="gap:12px;flex:1"><div class="card"><div class="row" style="margin-bottom:4px"><span class="cap">AI-use disclosure</span><span class="tag wn">4 of 5</span></div>{dl}</div>
<div class="card"><div class="cap" style="margin-bottom:8px">Claim status in this video</div><div class="fl g8 wrap"><span class="tag ok">documented &times; 11</span><span class="tag wn">disputed &times; 1</span><span class="tag bd">legend &times; 1</span><span class="tag">speculation &times; 0</span></div><div class="faint" style="font-size:12px;margin-top:10px">Legend and disputed beats are AI illustrations; the narration must say so.</div></div>
<div class="card" style="padding:12px 16px"><div class="row"><span class="sub">AI checked all fields</span><span class="tag ok">2 notes</span></div><div class="faint" style="font-size:12px;margin-top:4px">Then you read it once, top to bottom, before you copy it out.</div></div></div></div>
<div class="card" style="margin-top:12px;padding:6px 16px 8px"><div class="row"><span class="cap" style="padding-top:8px">Rights and credits</span><span class="btn sm dim">Export CSV</span></div><div class="tbl"><div class="h" style="grid-template-columns:1fr 130px 130px 190px 70px"><span>Item</span><span>Source</span><span>Licence</span><span>Needs</span><span></span></div>{rt}</div></div></div>'''
save("S7",shell(inner,"Package"))

# ---------- S8 (overlay over S3 body)
ov='''<div style="position:absolute;inset:0;background:rgba(10,9,8,.62);z-index:10"></div>
<div style="position:absolute;z-index:11;right:24px;top:56px;width:430px;background:var(--pop);border:1px solid var(--line2);border-radius:14px;padding:20px 22px;box-shadow:0 24px 60px rgba(0,0,0,.55)">
<div class="row"><h2 class="t">Session info</h2><span class="btn sm dim">Close &#215;</span></div><div class="faint" style="font-size:12px;margin:2px 0 14px">Shown only when you ask. Nothing here is needed to make a video.</div>
<div class="cap" style="margin-bottom:4px">Machine</div><div class="tbl"><div class="r" style="grid-template-columns:1fr auto;padding:6px 0"><span class="sub">GPU</span><span class="num">NVIDIA L4 &middot; 22 GB</span></div><div class="r" style="grid-template-columns:1fr auto;padding:6px 0"><span class="sub">GPU memory in use</span><span class="num">9.4 GB</span></div><div class="r" style="grid-template-columns:1fr auto;padding:6px 0"><span class="sub">Session running</span><span class="num">1 h 12 min</span></div></div>
<div class="cap" style="margin:14px 0 4px">Drive</div><div class="tbl"><div class="r" style="grid-template-columns:1fr auto;padding:6px 0"><span class="sub">Connection</span><span class="tag ok">connected</span></div><div class="r" style="grid-template-columns:1fr auto;padding:6px 0"><span class="sub">Last saved</span><span class="num">14:21:07</span></div><div class="r" style="grid-template-columns:1fr auto;padding:6px 0"><span class="sub">Project folder</span><span class="num faint">VoxCPM_Studio/aqueducts</span></div></div>
<div class="cap" style="margin:14px 0 4px">Timings (this session)</div><div class="tbl"><div class="r" style="grid-template-columns:1fr auto;padding:6px 0"><span class="sub">Audio, per second of speech</span><span class="num">0.9 s</span></div><div class="r" style="grid-template-columns:1fr auto;padding:6px 0"><span class="sub">Last audio batch (5 paragraphs)</span><span class="num">3 min 41 s</span></div><div class="r" style="grid-template-columns:1fr auto;padding:6px 0"><span class="sub">Image search</span><span class="num">48 s</span></div><div class="r" style="grid-template-columns:1fr auto;padding:6px 0"><span class="sub">Draft render, 84 s video</span><span class="num">2 min 10 s</span></div></div>
<div class="row" style="margin-top:16px"><span class="btn sm">&#10064; Copy as text</span><span class="btn sm">&#123;&#125; Copy as JSON</span></div></div>'''
save("S8",shell(inner:=None or "",None) if False else s3.replace("</body>",ov+"</body>"))
