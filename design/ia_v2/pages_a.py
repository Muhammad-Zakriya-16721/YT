from lib import *

D, C, W, L = 'done', 'prog', 'attn', 'lock'
SH = [D, D, C, L, L, L, L]  # Aqueducts: states used by several pages

PARAS = [
 ('Introduction', 'heard'), ('Why Rome needed water', 'heard'), ('The first aqueduct, 312 BC', 'heard'), ('Gradients and surveyors', 'heard'),
 ('Arches, siphons, and lead', 'heard'), ('The Aqua Claudia', 'heard'), ('Who paid and who stole', 'making'), ('Decline and the cut of 537', 'heard'),
 ('Pompeii and the lead pipe', 'tohear'), ('Water in the Middle Ages', 'tohear'), ('What still runs today', 'heard'), ('Closing', 'heard')]


def segs(states):
    cls = {D: 'd', C: 'c', W: 'w'}
    return '<div class="segs">%s</div>' % ''.join('<i class="%s"></i>' % cls.get(s, '') for s in states)


def home():
    vids = [
        ('Aqueducts of Rome', 'arch', 'Scenes: 9 of 14 beats have media', [D, D, C, L, L, L, L], ('clay', 'In progress'), 'Today 14:20', True),
        ('How the Pantheon dome stays up', 'dome', 'Voice: 12 voices made, 3 to hear', [D, C, L, L, L, L, L], ('clay', 'In progress'), 'Yesterday', False),
        ('Roman roads: the 400,000 km myth', 'road', 'Published 28 Nov', [D] * 7, ('ok', 'Published'), '28 Nov', False),
        ('Byzantine fire: what we know', 'sky', 'Scenes: search failed (rate limit)', [D, D, W, L, L, L, L], ('warn', 'Needs attention'), '25 Nov', False),
        ('Short: Concrete that heals', 'hatch', 'Package: disclosure unchecked', [D, D, D, D, D, D, C], ('clay', 'In progress'), '22 Nov', False),
    ]
    rows = ''
    for t, a, sub, st, (tone, lab), ed, cur in vids:
        rows += ('<a href="#" class="vrow" style="animation-delay:%dms"><div class="thumb" style="width:92px;height:52px">%s</div><div class="vt2"><b class="serif">%s</b><small>%s</small></div>%s%s<span class="mono faint" style="width:84px;text-align:right">%s</span>%s</a>' % (
            120 + 50 * len(rows) % 300, art(a), t, sub, segs(st), chip(tone, lab), ed, ic('chev', 14, 'go')))
    body = '''<div class="stage c2r">
<div class="col"><div class="read" style="max-width:980px;margin:0 auto">
 <div class="row" style="align-items:flex-end;margin-bottom:16px"><div><div class="vs-cap">Welcome back</div><h1 class="h1">Your videos</h1></div><div class="sp"></div>
  <div class="vs-field" style="width:240px"><input class="vs-field__ctl" placeholder=" " id="q" style="height:38px;padding:9px 12px 0"><label class="vs-field__label" for="q" style="top:9px">Search videos</label><i class="vs-field__line"></i></div>
  <button class="vs-btn vs-btn--primary" style="height:38px">%(plus)s New video</button></div>
 <div class="hero">
  <div class="panel cont"><div class="art a-arch2" style="opacity:.55"></div><div class="cont-in"><div class="vs-cap" style="color:var(--vs-clay2)">Continue</div>
   <h2 class="serif" style="font:500 27px/1.2 var(--vs-serif);margin:6px 0 4px">Aqueducts of Rome</h2>
   <p class="mute" style="margin:0 0 16px">Next: add media to the 5 beats that have none, in Scenes.</p>
   <div class="trk">%(trk)s</div>
   <div class="row" style="margin-top:18px"><button class="vs-btn vs-btn--primary">Continue: Scenes %(arr)s</button><button class="vs-btn vs-btn--secondary">Video home</button><div class="sp"></div><span class="mono faint">3 of 7 steps done</span></div></div></div>
  <div class="panel newv"><div class="vs-cap">Start</div><h2 class="serif" style="font:500 20px var(--vs-serif);margin:6px 0 6px">New video</h2>
   <p class="mute" style="margin:0 0 14px">Always blank. Paste a script and press Start process.</p>
   <div class="row" style="flex-wrap:wrap"><button class="vs-btn vs-btn--secondary">%(vid)s Video</button><button class="vs-btn vs-btn--secondary">%(short)s Short</button><button class="vs-btn vs-btn--ghost vs-btn--sm">%(br)s Import project JSON</button></div></div>
 </div>
 <div class="vs-cap" style="margin:26px 0 8px;display:block">All videos &middot; 5</div>
 <div class="vlist">%(rows)s</div>
</div></div>
<div class="col side"><div class="vs-cap">Studio</div>
 <div class="rows" style="margin-top:10px">
  <a href="#" class="sl"><span class="sli">%(voice)s</span><span class="t"><b>Voices</b><small>Narrator v2 is the default</small></span><span class="mono mute">3</span></a>
  <a href="#" class="sl"><span class="sli">%(styles)s</span><span class="t"><b>Styles</b><small>6 subtitle, 3 looks, 4 cards</small></span><span class="mono mute">13</span></a>
  <a href="#" class="sl"><span class="sli">%(lib)s</span><span class="t"><b>Library</b><small>Reusable images, clips, music</small></span><span class="mono mute">142</span></a>
 </div>
 <div class="vs-cap" style="margin-top:26px;display:block">Connection</div>
 <div class="panel" style="margin-top:10px;padding:12px 14px"><div class="row"><span class="dotok"></span><b style="font-weight:500">Server running</b><div class="sp"></div><span class="mono faint">GPU T4 &middot; 2h 14m</span></div>
  <p class="faint" style="margin:8px 0 0;font-size:12px">Colab sessions end after idle time. If it stops, the app tells you what to do.</p></div>
</div></div>''' % dict(plus=ic('plus'), arr=ic('arrR'), vid=ic('video'), short=ic('short'), br=ic('braces', 14), rows=rows, voice=ic('voice'), styles=ic('styles'), lib=ic('library'),
                        trk=''.join('<div class="tk" data-s="%s"><i></i>%s<span>%s</span></div>' % (s, glyph(s), n) for n, s in zip(STEPS, SH)))
    page('IA1_home', 'Home', body, g='home', vid=False, foot='')


def video_home():
    info = [
        ('Script', D, 'Pasted 2 Dec, 12 paragraphs, 548 words', 'Done'),
        ('Voice', D, '12 of 12 voices made with Narrator v2, 9 heard back', 'Done'),
        ('Scenes', C, '9 of 14 beats have media. 5 need media, 1 needs an AI label.', 'In progress'),
        ('Subtitles', L, 'Choose a saved style or customise it', 'Unlocks after Scenes'),
        ('Review', L, 'Words-first check of every beat', 'Unlocks after Subtitles'),
        ('Render', L, 'Draft or final, 16:9 or Shorts', 'Unlocks after Review'),
        ('Package', L, 'Title, description, credits, AI-use checklist', 'Unlocks after Render'),
    ]
    rows = ''
    for i, (n, s, d, lab) in enumerate(info):
        cur = s == C
        rows += ('<div class="srow" data-s="%s"%s style="animation-delay:%dms"><div class="sn mono">%d</div>%s<div class="t"><b class="serif">%s</b><small>%s</small></div>%s</div>' % (
            s, ' data-cur' if cur else '', 140 + 45 * i, i + 1, glyph(s).replace('class="g ', 'style="width:20px;height:20px" class="g '), n, d,
            ('<button class="vs-btn vs-btn--primary vs-btn--sm">Continue %s</button>' % ic('arrR', 13)) if cur else
            ('<button class="vs-btn vs-btn--ghost vs-btn--sm">Open</button>' if s == D else '<span class="faint" style="font-size:12px">%s</span>' % lab)))
    body = '''<div class="stage c2r">
<div class="col"><div class="read" style="max-width:900px;margin:0 auto">
 <div class="vs-cap">Video home</div><h1 class="h1">Aqueducts of Rome</h1>
 <div class="row" style="gap:8px;margin-bottom:18px;flex-wrap:wrap">%(c1)s%(c2)s%(c3)s<span class="faint" style="font-size:12px">Created 2 Dec &middot; edited today 14:20</span></div>
 <div class="panel cont2"><div class="row"><div><div class="vs-cap" style="color:var(--vs-clay2)">Where you left off</div><div class="serif" style="font:500 20px/1.3 var(--vs-serif);margin-top:4px">Add media to 5 beats, then fix 1 AI label</div>
  <div class="mute" style="margin-top:3px">About 10 minutes. Everything else in Scenes is done.</div></div><div class="sp"></div><button class="vs-btn vs-btn--primary" style="height:40px;padding:0 20px">Continue: Scenes %(arr)s</button></div>
  <div class="vs-progress" style="margin-top:16px" role="progressbar" aria-valuenow="43" aria-valuemin="0" aria-valuemax="100" aria-label="Overall"><i class="vs-progress__fill" style="--p:.43"></i></div></div>
 <div class="vs-cap" style="margin:24px 0 8px;display:block">The 7 steps</div>
 <div class="slist">%(rows)s</div>
</div></div>
<div class="col side"><div class="vs-cap">This video</div>
 <dl class="kv" style="margin-top:10px"><dt>Narrator</dt><dd>Narrator v2</dd><dt>Look</dt><dd>Engraved sepia</dd><dt>Subtitles</dt><dd class="faint">not chosen yet</dd><dt>Length</dt><dd class="mono">1:24 est.</dd><dt>Output</dt><dd>16:9 draft</dd></dl>
 <div class="vs-cap" style="margin-top:24px;display:block">Hints for this video</div>
 <div class="hint"><span style="color:var(--vs-warn)">%(warn)s</span><div><b style="font-weight:500">Beat 7 has no AI label</b><div class="faint" style="font-size:12px">Needed before Review. Set it in Scenes.</div></div></div>
 <div class="hint"><span style="color:var(--vs-info)">%(info)s</span><div><b style="font-weight:500">3 voices not heard back</b><div class="faint" style="font-size:12px">Optional now; Review asks again.</div></div></div>
 <div class="vs-cap" style="margin-top:24px;display:block">Activity</div>
 <ol class="tl mono"><li><b>14:20</b>Beat 4 media added</li><li><b>14:02</b>Voice 9 re-made</li><li><b>Yesterday</b>All 12 voices made</li><li><b>2 Dec</b>Script pasted</li></ol>
</div></div>''' % dict(c1=chip('neutral', '16:9'), c2=chip('clay', 'In progress'), c3=chip('neutral', 'Narrator v2'), arr=ic('arrR'), rows=rows, warn=ic('warn', 16), info=ic('info', 16))
    page('IA2_video_home', 'Video home', body, g=None, states=SH, cur=None, gfrom='home', foot='')


def script_step():
    paras = [
        'Every drop that reached Rome had to fall, a little at a time, for fifty kilometres. This is a story of surveyors and slope.',
        'In 312 BC the censor Appius Claudius began the first aqueduct, the Aqua Appia, almost entirely underground. (placeholder text)',
        'Surveyors used a chorobates, a long table with a groove of water, to keep the fall near one part in four hundred.',
        'Where a valley was too deep, the Romans built arches. Where it was deeper still, they pushed water through lead pipes under pressure.',
        'By the third century, eleven aqueducts delivered more than a million cubic metres a day. (placeholder text)']
    ed = ''.join('<div class="pg"><span class="pn mono">%d</span><p>%s</p></div>' % (i + 1, t) for i, t in enumerate(paras))
    ed += '<div class="pg"><span class="pn mono">6</span><p class="faint">Paste or type more&hellip;<i class="caret"></i></p></div>'
    body = '''<div class="stage c2r">
<div class="col"><div class="read" style="max-width:860px">
 <div class="row" style="align-items:flex-end"><div><div class="vs-cap">Step 1 of 7 &middot; New video</div><h1 class="h1">Script</h1></div><div class="sp"></div><div class="tools"><button class="vs-btn vs-btn--secondary vs-btn--sm">%(br)s Paste JSON</button></div></div>
 <p class="lead">Paste or write the whole script. Blank lines split it into paragraphs; each paragraph gets one voice clip. You can edit text later.</p>
 <div class="editor" tabindex="0">%(ed)s</div>
 <div class="row mono faint" style="margin-top:10px;font-size:12px"><span>548 words</span><span>&middot;</span><span>12 paragraphs found</span><span>&middot;</span><span>about 3:40 spoken</span><div class="sp"></div><button class="vs-btn vs-btn--ghost vs-btn--sm">Clear</button></div>
</div></div>
<div class="col side"><div class="vs-cap">About this video</div>
 <div style="display:grid;gap:14px;margin-top:12px">
  <div class="vs-field"><input class="vs-field__ctl" id="ttl" placeholder=" " value="Aqueducts of Rome"><label class="vs-field__label" for="ttl">Title</label><i class="vs-field__line"></i></div>
  <div><div class="vs-cap" style="margin-bottom:6px">Format</div><div class="vs-seg" data-vs="seg" role="radiogroup" aria-label="Format" style="width:100%%"><i class="vs-seg__thumb"></i><button class="vs-seg__opt" role="radio" aria-checked="true">16:9 video</button><button class="vs-seg__opt" role="radio" aria-checked="false">9:16 Short</button></div></div>
  <div class="vs-select" data-vs="select" id="svoice"><span class="vs-select__label">Narrator voice</span><button class="vs-select__btn" type="button"><span class="vs-select__val"></span><span class="vs-select__chev" data-vs-icon="chevron"></span></button><div class="vs-list"><div role="option" data-value="v2" data-selected>Narrator v2</div><div role="option" data-value="v1">Narrator v1 (older)</div></div></div>
  <div class="vs-select" data-vs="select" id="slook"><span class="vs-select__label">Look (used in every AI prompt)</span><button class="vs-select__btn" type="button"><span class="vs-select__val"></span><span class="vs-select__chev" data-vs-icon="chevron"></span></button><div class="vs-list"><div role="option" data-value="e" data-selected>Engraved sepia</div><div role="option" data-value="b">Blueprint white</div></div></div>
 </div>
 <p class="faint" style="font-size:12px;margin:14px 0 0">Voice and look can be changed later in their steps. Nothing is generated yet.</p>
 <div class="hr"></div><div class="vs-cap">What happens next</div>
 <ol class="nx"><li>The video is created and saved to Drive.</li><li>You land on the Voice step with 12 paragraphs ready.</li><li>Generate clips one by one or all at once, then listen.</li></ol>
</div></div>''' % dict(br=ic('braces', 14), ed=ed)
    foot = footer('Script pasted: 12 paragraphs, 548 words', 'Nothing. Title and voice are set.', 'ready', label='Start process', back=False)
    page('IA3_script', 'Script', body, g=None, states=[C, L, L, L, L, L, L], cur='Script', vtitle='New video', foot=foot, gfrom='home', chip_extra=chip('neutral', 'draft'))


def voice_step(drawer=False, name=None, banner='', saved='Saved 14:31', dim=False, autoopen=True):
    items = ''
    for i, (t, s) in enumerate(PARAS):
        ch = {'heard': chip('ok', 'heard', 'reviewed'), 'tohear': chip('warn', 'to hear', 'needs'), 'making': chip('clay', 'remaking', 'stale')}[s]
        items += '<li class="vs-rail__item" %s><span class="vs-rail__n vs-num">%d</span><span class="vs-rail__t">%s</span>%s</li>' % ('aria-current="true"' if i == 6 else '', i + 1, t, ch)
    wf = ''.join('<i style="height:%dpx"></i>' % h for h in [6, 12, 20, 9, 24, 14, 26, 18, 8, 22, 28, 12, 16, 25, 10, 19, 27, 13, 7, 21, 15, 24, 9, 17, 23, 11, 6, 14, 20, 8, 12, 22, 16, 10, 7, 18])
    body = '''<div class="stage c3">
<div class="col rail"><div class="row" style="padding:2px 6px 10px"><span class="vs-cap">Paragraphs</span><div class="sp"></div><span class="mono faint">11 of 12 ready</span></div>
 <ul class="vs-rail" aria-label="Paragraphs">%(items)s</ul></div>
<div class="col"><div class="read" style="max-width:760px">
 <div class="vs-cap">Paragraph 7 of 12</div><h1 class="h1">Who paid and who stole</h1>
 <p class="script">Aqueducts were paid for by conquest and kept alive by clerks. Under Frontinus, an inspector, the water office found that pipe-fitters had been tapping the mains for private gain. (placeholder text)</p>
 <div class="panel player" style="margin-top:18px"><button class="pbtn" aria-label="Play">%(play)s</button><div class="wf">%(wf)s<i class="head"></i></div><span class="mono mute">0:14</span></div>
 <div class="working-row"><span class="vs-working" role="status"><span class="vs-working__eq" aria-hidden="true"><i></i><i></i><i></i><i></i><i></i></span><span>Remaking this clip with Narrator v2</span><span class="vs-working__t">0:07</span></span><span class="faint" style="font-size:12px">The old take stays until the new one is ready.</span></div>
 <div class="vs-cap" style="margin:22px 0 8px;display:block">Heard back</div>
 <div class="vs-seg" data-vs="seg" role="radiogroup" aria-label="Heard back" style="--vs-seg-min:130px"><i class="vs-seg__thumb"></i><button class="vs-seg__opt" role="radio" aria-checked="true">Sounds right</button><button class="vs-seg__opt" role="radio" aria-checked="false">Redo this one</button><button class="vs-seg__opt" role="radio" aria-checked="false">Not heard yet</button></div>
 <p class="faint" style="font-size:12px;margin:8px 0 0">Keys <span class="kbd">H</span> sounds right &nbsp;<span class="kbd">R</span> redo. Changing the text clears the mark.</p>
</div></div>
<div class="col side"><div class="vs-cap">Voice for this video</div>
 <div class="vs-select" data-vs="select" id="vsel" %(ao)s style="margin-top:10px"><button class="vs-select__btn" type="button" aria-label="Voice" style="min-height:48px"><span class="vs-select__val"></span><span class="vs-select__chev" data-vs-icon="chevron"></span></button>
  <div class="vs-list"><div role="option" data-value="v2" data-selected><span>Narrator v2<small>Default &middot; warm, 62 min of samples &middot; used in 4 videos</small></span></div>
  <div role="option" data-value="v1"><span>Narrator v1<small>Older take of the same voice</small></span></div>
  <div role="option" data-value="sd"><span>Soft documentary<small>Imported 28 Nov &middot; 9 min of samples</small></span></div>
  <div role="option" data-value="new"><span>Make a new voice&hellip;<small>Record or import in the voice library</small></span></div></div></div>
 <p class="faint" style="font-size:12px;margin:8px 0 18px">Changing the voice marks all clips as stale.</p>
 <div class="vs-cap">Generate</div>
 <div class="panel" style="margin-top:8px;padding:14px">
  <div class="row"><svg class="ring-mini" viewBox="0 0 36 36"><circle cx="18" cy="18" r="14" fill="none" stroke="rgba(255,244,228,.1)" stroke-width="3"/><circle cx="18" cy="18" r="14" fill="none" stroke="var(--vs-ok)" stroke-width="3" stroke-linecap="round" stroke-dasharray="80.7 88" transform="rotate(-90 18 18)" class="rg"/></svg>
   <div><b style="font-weight:500">11 of 12 clips ready</b><div class="faint" style="font-size:12px">1 being remade &middot; about 20 s left</div></div></div>
  <div class="row" style="margin-top:12px;gap:8px"><button class="vs-btn vs-btn--secondary" style="flex:1">%(play13)s Make clip</button><button class="vs-btn vs-btn--secondary" style="flex:1">Make all left</button></div></div>
 <dl class="kv" style="margin-top:18px"><dt>This paragraph</dt><dd class="mono">~14.6 s</dd><dt>Whole script</dt><dd class="mono">~3:40</dd><dt>Heard back</dt><dd class="mono">9 of 12</dd></dl>
</div></div>''' % dict(items=items, ao='data-autoopen' if (autoopen and not drawer) else '', wf=wf, play=ic('play', 18), play13=ic('play', 12))
    foot = footer('12 voices made, 9 heard back', 'Nothing blocking. 3 clips not heard yet (optional).', 'ready', nxt='Scenes')
    pops = ''
    if drawer:
        pops = '''<div class="scrim2"></div><aside class="drawer" role="dialog" aria-label="Make a new voice">
 <div class="dh"><div><div class="vs-cap">Voices &middot; new</div><h2 class="serif" style="font:500 21px var(--vs-serif);margin:3px 0 0">Make a new voice</h2></div><div class="sp"></div><button class="vs-ibtn" aria-label="Close">%(close)s</button></div>
 <div class="db">
  <div class="vs-seg" data-vs="seg" role="radiogroup" aria-label="Source" style="--vs-seg-min:110px;width:100%%"><i class="vs-seg__thumb"></i><button class="vs-seg__opt" role="radio" aria-checked="true">Record</button><button class="vs-seg__opt" role="radio" aria-checked="false">Import audio</button><button class="vs-seg__opt" role="radio" aria-checked="false">Library</button></div>
  <div class="vs-cap" style="margin:20px 0 8px;display:block">1 &middot; Record 30 to 90 seconds of clean speech</div>
  <div class="panel rec"><div class="lv">%(lv)s</div><div class="row" style="margin-top:12px"><button class="vs-btn vs-btn--danger" style="gap:8px">%(rec)s Stop</button><span class="mono">0:41</span><div class="sp"></div><span class="faint" style="font-size:12px">Mic level good, room quiet</span></div>
   <p class="script2">&ldquo;The water came down out of the hills, a little at a time, and the city learned to wait for it.&rdquo; <span class="faint">(read this aloud, or any text)</span></p></div>
  <div class="vs-cap" style="margin:20px 0 8px;display:block">2 &middot; Checks</div>
  <div class="rows"><div class="ck">%(g1)s Length 41 s <span class="faint">(30 s or more)</span></div><div class="ck">%(g1)s No clipping</div><div class="ck">%(g2)s Background hiss, slight <span class="faint">(usable)</span></div></div>
  <div class="vs-cap" style="margin:20px 0 8px;display:block">3 &middot; Name and rights</div>
  <div class="vs-field"><input class="vs-field__ctl" id="vn" placeholder=" " value="Narrator v3 (study)"><label class="vs-field__label" for="vn">Voice name</label><i class="vs-field__line"></i></div>
  <label class="vs-check" style="margin-top:12px"><input type="checkbox" checked><span class="vs-check__box"><svg viewBox="0 0 14 14"><path d="M2.5 7.5l3 3 6-6.5"/></svg></span>This is my own voice, or I have permission to use it</label>
 </div>
 <div class="df"><button class="vs-btn vs-btn--ghost">Cancel</button><div class="sp"></div><button class="vs-btn vs-btn--secondary">Save to library</button><button class="vs-btn vs-btn--primary">Save and use for this video</button></div></aside>''' % dict(
            close=ic('close'), rec=ic('rec', 14), g1='<span style="color:var(--vs-ok)">%s</span>' % ic('check', 15), g2='<span style="color:var(--vs-warn)">%s</span>' % ic('warn', 15),
            lv=''.join('<i style="--d:%d;height:%dpx"></i>' % (i * 37 % 11, 8 + (i * 7) % 26) for i in range(44)))
    st = [D, C, 'todo', L, L, L, L]
    page(name or ('IA4b_voice_drawer' if drawer else 'IA4_voice'), 'Voice', body, g=None, states=st, cur='Voice', sfrom='Script', gfrom='home', foot=foot, pops=pops, banner=banner, saved=saved, body_attr='class="offline"' if dim else '')


def scenes_step(name='IA5_scenes', pops='', sw_open=False, plus_open=False):
    cards = [
        ('arch', 'photo', 1, '0:00', 'Aerial view of the Pont du Gard, three tiers of arches.', 'ok', 'Wikimedia, CC0', None),
        ('diag', 'diagram', 2, '0:07', 'Gradient diagram: one part in four hundred.', 'ok', 'Own, generated', 'Diagram editor'),
        ('hatch', 'photo', 3, '0:15', 'A chorobates, the surveyor\'s water table.', 'need', 'No media yet', None),
        ('card', 'card', 4, '0:22', 'Title card: The Inverted Siphon.', 'ok', 'Own, generated', 'Card editor'),
        ('hatch', 'video', 5, '0:31', 'Lead pipe from Pompeii, close up.', 'need', 'No media yet', None),
        ('arch2', 'photo', 6, '0:38', 'The Aqua Claudia arches crossing the plain.', 'ok', 'Wikimedia, PD', None),
        ('dome', 'ai image', 7, '0:46', 'Legend of the Vestal flood, an imagined scene.', 'blocked', 'Needs an on-screen AI label', None),
        ('hatch', 'gif', 8, '0:54', 'Water level animation, source to city.', 'need', 'No media yet', None),
        ('road', 'photo', 9, '1:02', 'A Roman road beside the channel.', 'ok', 'Cleveland, CC0', None),
    ]
    cs = ''
    for i, (a, ty, n, at, tx, st, pk, ed) in enumerate(cards):
        if a == 'diag':
            inner = '<div class="art a-diag"><svg viewBox="0 0 160 90" style="width:100%;height:100%"><g fill="none" stroke="#9c9486" stroke-width="1.2"><rect x="12" y="14" width="30" height="16" rx="2"/><path d="M42 22h22l16 40 16-40h26"/><rect x="118" y="14" width="30" height="16" rx="2"/></g><path d="M12 70h136" stroke="#d08a5c" stroke-width="1.2" stroke-dasharray="3 3"/></svg></div>'
        elif a == 'card':
            inner = '<div class="art a-card"><div><b>The Inverted Siphon</b><span>Pressure pushes water back up</span></div></div>'
        elif a == 'hatch':
            inner = '<div class="art a-hatch"></div><div class="dz">%s Drop or choose a file</div>' % ic('upload', 14)
        else:
            inner = art(a)
        tone = {'ok': 'ok', 'need': 'warn', 'blocked': 'bad'}[st]
        chp = chip(tone, {'ok': 'ready', 'need': 'needs media', 'blocked': 'blocked'}[st], {'ok': 'reviewed', 'need': 'needs', 'blocked': 'blocked'}[st])
        btns = '<button class="vs-btn vs-btn--secondary vs-btn--sm">%s %s</button>' % (ic('upload', 13), 'Replace' if st == 'ok' else 'Upload')
        btns += '<button class="vs-btn vs-btn--secondary vs-btn--sm">%s</button>' % (ed + ' ' + ic('arrR', 12) if ed else 'Search again')
        cs += ('<article class="bc" data-st="%s" style="animation-delay:%dms"><div class="frame bt">%s<span class="ty">%s</span></div>'
               '<div class="bb"><div class="row"><span class="mono faint">%d &middot; %s</span><div class="sp"></div>%s</div>'
               '<p class="serif">%s</p><div class="pk">%s %s</div>'
               '<details class="pr"%s><summary>%s<span>Prompt for your image AI</span></summary><div class="pbox">Engraved sepia look, Roman aqueduct crossing a valley, no text. <span class="faint">+ hidden instructions are copied with it</span></div></details>'
               '<div class="row" style="gap:8px;margin-top:10px">%s<div class="sp"></div><button class="vs-ibtn vs-ibtn--sm" aria-label="Copy prompt" data-vs-tip="Copy prompt">%s</button></div></div></article>') % (
            st, 90 + 40 * i, inner, ty, n, at, chp, tx, ic('image', 13), pk, ' open' if i == 2 else '', ic('chev', 12), btns, ic('copy', 14))
    ticks = ''.join('<i class="%s" style="animation-delay:%dms"></i>' % (c, 300 + 45 * k) for k, c in enumerate('ok ok need ok need ok blocked need ok ok ok ok ok need'.split()[:14]))
    body = '''<div class="stage c2l">
<div class="col rail"><div class="vs-cap">Scenes</div>
 <div class="mono" style="font-size:26px;margin:8px 0 2px"><span id="cnt">9</span><span class="faint" style="font-size:16px"> / 14 beats</span></div><div class="faint" style="font-size:12px;margin-bottom:10px">have media</div>
 <div class="ticks">%(ticks)s</div>
 <div class="vs-select" data-vs="select" id="look" style="margin-top:20px"><span class="vs-select__label">Look for this video</span><button class="vs-select__btn" type="button"><span class="vs-select__val"></span><span class="vs-select__chev" data-vs-icon="chevron"></span></button><div class="vs-list"><div role="option" data-selected>Engraved sepia</div><div role="option">Blueprint white</div></div></div>
 <p class="faint" style="font-size:12px;margin:8px 0 18px">Added to every prompt you copy, with hidden instructions the app adds itself.</p>
 <div class="vs-cap" style="margin-bottom:6px;display:block">Show</div>
 <ul class="vs-rail" aria-label="Filter"><li class="vs-rail__item" aria-current="true"><span class="vs-rail__t">All beats</span><span class="mono faint">14</span></li><li class="vs-rail__item"><span class="vs-rail__t">Need media</span><span class="mono" style="color:var(--vs-warn)">5</span></li><li class="vs-rail__item"><span class="vs-rail__t">Blocked</span><span class="mono" style="color:var(--vs-bad)">1</span></li><li class="vs-rail__item"><span class="vs-rail__t">Cards and diagrams</span><span class="mono faint">3</span></li></ul>
</div>
<div class="col"><div class="row" style="align-items:flex-end;margin-bottom:16px"><div><div class="vs-cap">Step 3 of 7</div><h1 class="h1">Scenes</h1><p class="lead" style="margin:0">One card per beat. Add a picture, clip or GIF, or make a card or diagram.</p></div><div class="sp"></div>
 <div class="tools"><button class="vs-btn vs-btn--secondary">%(br)s Paste JSON from Claude</button><button class="vs-btn vs-btn--secondary">%(cp)s Copy AI instructions</button></div></div>
 <div class="bgrid">%(cs)s</div></div></div>''' % dict(ticks=ticks, br=ic('braces', 14), cp=ic('copy', 14), cs=cs)
    foot = footer('9 of 14 beats have media. 3 cards and diagrams are made.', '5 beats need media, 1 needs an AI label.', 'blocked', nxt='Subtitles', why='Next unlocks when every beat has media')
    page(name, 'Scenes', body, g=None, states=[D, D, W, L, L, L, L], cur='Scenes', sfrom='Voice', gfrom='home', foot=foot, pops=pops, sw_open=sw_open, plus_open=plus_open)


def build():
    home(); video_home(); script_step(); voice_step(); voice_step(True); scenes_step()
