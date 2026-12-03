from lib3 import *
D, C, W, L = 'done', 'prog', 'attn', 'lock'
SH = [D, D, C, L, L, L, L]
PARAS = [('Introduction', 'heard'), ('Why Rome needed water', 'heard'), ('The first aqueduct, 312 BC', 'heard'), ('Gradients and surveyors', 'heard'),
 ('Arches, siphons, and lead', 'heard'), ('The Aqua Claudia', 'heard'), ('Who paid and who stole', 'making'), ('Decline and the cut of 537', 'heard'),
 ('Pompeii and the lead pipe', 'tohear'), ('Water in the Middle Ages', 'tohear'), ('What still runs today', 'heard'), ('Closing', 'heard')]

def strip(states, labels=STEPS):
    states = to8(states)
    cls = {D: 'd', C: 'c', W: 'w'}
    return '<div class="tl3" role="img" aria-label="Steps: %s">%s</div>' % (', '.join('%s %s' % (n, {D: 'done', C: 'in progress', W: 'needs attention'}.get(s, 'not started')) for n, s in zip(labels, states)),
        ''.join('<i class="%s" title="%s"></i>' % (cls.get(s, ''), n) for n, s in zip(labels, states)))

def home():
    vids = [('Aqueducts of Rome', 'arch', 'Scenes: 5 beats need media', SH, ('clay', 'In progress', 'stale'), 'Today 14:20', 1),
            ('How the Pantheon dome stays up', 'dome', 'Voice: 3 clips to hear back (optional)', [D, C, L, L, L, L, L], ('clay', 'In progress', 'stale'), 'Yesterday', 0),
            ('Byzantine fire: what we know', 'sky', 'Scenes: image search failed, retry', [D, D, W, L, L, L, L], ('warn', 'Needs attention', 'warn'), '25 Nov', 0),
            ('Short: Concrete that heals', 'hatch', 'Package: AI-use checklist 3 of 5', [D] * 6 + [C], ('clay', 'In progress', 'stale'), '22 Nov', 0),
            ('Roman roads: the 400,000 km myth', 'road', 'Published 28 Nov', [D] * 7, ('ok', 'Published', 'reviewed'), '28 Nov', 0)]
    rows = ''.join('<a href="#" class="vr"%s><div class="thumb" style="width:92px;height:52px">%s</div><div class="t"><b>%s</b><small>%s</small></div><div style="width:150px">%s</div>%s<span class="mono faint" style="width:96px;text-align:right">%s</span><span class="vs-ibtn" style="opacity:.5">%s</span></a>' % (
        ' data-sel' if s else '', art(a), t, sub, strip(st), chip(tone, lab, ico), ed, ic('dots')) for t, a, sub, st, (tone, lab, ico), ed, s in vids)
    body = '''<div class="stage c2r"><div class="col"><div class="read" style="max-width:1120px;margin:0 auto">
<div class="row" style="align-items:flex-end;margin-bottom:16px"><div><div class="vs-cap">Welcome back</div><h1 class="h1">Your videos</h1></div><div class="sp"></div>
 %(q)s<div class="vs-seg" data-vs="seg" role="radiogroup" aria-label="Filter" style="--vs-seg-min:70px"><i class="vs-seg__thumb"></i><button class="vs-seg__opt" role="radio" aria-checked="true">All 5</button><button class="vs-seg__opt" role="radio" aria-checked="false">Active 4</button><button class="vs-seg__opt" role="radio" aria-checked="false">Done 1</button></div></div>
<div class="panel" style="display:flex;gap:18px;align-items:center;padding:18px 20px;margin-bottom:18px;border-color:rgba(208,138,92,.5)">
 <div class="thumb" style="width:150px;height:84px;flex:none">%(arch)s</div><div class="flex1"><div class="vs-cap" style="color:var(--vs-clay2)">Continue where you left off</div>
 <h2 style="font:500 24px/1.2 var(--vs-serif);margin:4px 0 2px">Aqueducts of Rome</h2><div class="mute">Scenes: add media to 5 beats. About 10 minutes.</div><div style="margin-top:10px;max-width:420px">%(st)s</div></div>
 <div style="display:grid;gap:8px"><button class="vs-btn vs-btn--primary" style="height:38px;padding:0 18px">Continue: Scenes %(arr)s</button><button class="vs-btn vs-btn--ghost vs-btn--sm">Open video home</button></div></div>
<div class="vs-cap" style="margin:6px 0 6px;display:block">All videos &middot; each strip shows the 8 steps: filled = done, clay = in progress, hatched = needs attention (tap a segment to open that step)</div>
<div>%(rows)s</div>
<div class="faint" style="font-size:12px;margin-top:10px">Row menu: Open at step &middot; Duplicate as blank script &middot; Archive &middot; Delete (asks to confirm, 8 s undo). <kbd>/</kbd> search &nbsp;<kbd>N</kbd> new &nbsp;<kbd>&uarr;&darr;</kbd> select &nbsp;<kbd>Enter</kbd> open</div>
</div></div>
<div class="col side"><div class="vs-cap">Start something</div>
 <div class="stack" style="margin-top:10px"><button class="vs-btn vs-btn--secondary" style="height:40px;justify-content:flex-start">%(vid)s New video</button><button class="vs-btn vs-btn--secondary" style="height:40px;justify-content:flex-start">%(short)s New short (9:16)</button></div>
 <p class="faint" style="font-size:12px;margin:8px 0 0">Both open a blank Script step. Nothing is reused.</p>
 %(c1)s<div class="rows" style="margin-top:8px">
  <a href="#" class="sl"><span class="sli">%(voice)s</span><span class="t"><b>Voices</b><small>3 voices &middot; default Narrator v2</small></span></a>
  <a href="#" class="sl"><span class="sli">%(styles)s</span><span class="t"><b>Styles</b><small>6 subtitle &middot; 3 looks &middot; 4 cards &middot; 2 diagrams</small></span></a>
  <a href="#" class="sl"><span class="sli">%(lib)s</span><span class="t"><b>Library</b><small>142 reusable files</small></span></a></div>
 %(c2)s<div class="panel" style="margin-top:8px;padding:12px 14px"><div class="row"><span style="color:var(--vs-ok)">%(chk)s</span><b style="font-weight:500">Server running</b></div>
  <p class="faint" style="margin:6px 0 0;font-size:12px">Colab ends sessions when idle. If it stops, the app says what to do. Details: click Saved at the top.</p></div>
 %(c3)s<div class="faint" style="font-size:12px;line-height:1.6">Nothing from other videos is shown as a hint here. Hints appear only inside an opened video.</div>
</div></div>''' % dict(q='<div class="vs-field" style="width:220px"><input class="vs-field__ctl" placeholder=" " id="q" style="height:36px;padding:9px 12px 0"><label class="vs-field__label" for="q" style="top:8px">Search videos</label><i class="vs-field__line"></i></div>',
        arch=art('arch'), st=strip(SH), arr=ic('arrR'), rows=rows, vid=ic('video'), short=ic('short'), voice=ic('voice'), styles=ic('styles'), lib=ic('library'), chk=ic('check', 16),
        c1=cap('Studio', 26, 0), c2=cap('Connection', 22, 0), c3=cap('About hints', 22, 6))
    page('V3_01_home', 'Home', body, g='home', vid=False)

def video_home():
    info = [('Script', D, '12 paragraphs, 548 words, pasted 2 Dec', 'Open'), ('Voice', D, '12 of 12 clips made with Narrator v2, 9 heard back', 'Open'),
            ('Look', D, 'Engraved sepia, chosen 2 Dec; 3 picture tools ready', 'Open'), ('Scenes', C, '9 of 14 beats have media; 1 needs an AI label', None), ('Subtitles', L, 'Pick a saved style or build one', 'Preview'),
            ('Review', L, 'AI checks every beat, then you check all', 'Preview'), ('Render', L, 'Draft first, then final', 'Preview'), ('Package', L, 'Title, description, chapters, credits, AI-use list', 'Preview')]
    rows = ''
    for i, (n, s, d, a) in enumerate(info):
        act = ('<button class="vs-btn vs-btn--secondary vs-btn--sm">Continue %s</button>' % ic('arrR', 13)) if a is None else \
              ('<button class="vs-btn vs-btn--ghost vs-btn--sm">%s</button>' % a) + ('' if s != L else '')
        ex = ''
        if s == C:
            ex = '<div style="margin-top:8px;display:flex;gap:6px;flex-wrap:wrap"><button class="ch" data-on>5 need media <b>go</b></button><button class="ch">1 AI label <b>go</b></button><button class="ch">3 cards made</button></div>'
        if s == L:
            ex = '<div class="faint" style="font-size:12px;margin-top:4px">Locked until the step before is done. Preview shows what you will do and what it needs.</div>' if i == 4 else ''
        rows += '<div class="vr" style="align-items:flex-start;%s"><span class="mono faint" style="width:18px;padding-top:2px">%d</span><span style="padding-top:1px">%s</span><div class="t"><b>%s</b><small>%s</small>%s</div>%s</div>' % (
            'background:var(--vs-clay-soft);box-shadow:inset 2px 0 var(--vs-clay)' if s == C else '', i + 1, glyph(s), n, d, ex, act)
    body = '''<div class="stage c2r"><div class="col"><div class="read" style="max-width:900px;margin:0 auto">
<div class="vs-cap">Video home</div><h1 class="h1">Aqueducts of Rome</h1>
<div class="row" style="gap:8px;margin-bottom:16px;flex-wrap:wrap">%(c1)s%(c2)s%(c3)s<span class="faint" style="font-size:12px">Created 2 Dec &middot; edited today 14:20</span></div>
<div class="panel" style="border-color:rgba(208,138,92,.5)"><div class="row"><div class="flex1"><div class="vs-cap" style="color:var(--vs-clay2)">Next best action</div><div style="font:500 20px/1.3 var(--vs-serif);margin-top:4px">Add media to 5 beats, then fix 1 AI label</div>
<div class="mute" style="margin-top:2px">About 10 minutes. 3 of the 5 can be done in one click (search again for all).</div></div>
<div style="display:grid;gap:6px"><button class="vs-btn vs-btn--primary" style="height:38px;padding:0 18px">Continue: Scenes %(arr)s</button><button class="vs-btn vs-btn--secondary vs-btn--sm">%(sp)s Search all missing</button></div></div>
<div class="pbar live" style="margin-top:14px;--p:.43"><i></i></div><div class="mono faint" style="font-size:11.5px;margin-top:5px">3 of 8 steps done</div></div>
%(c4)s<div>%(rows)s</div></div></div>
<div class="col side"><div class="vs-cap">This video</div>
<dl class="kv" style="margin-top:10px"><dt>Narrator</dt><dd>Narrator v2 %(i1)s</dd><dt>Look</dt><dd>Engraved sepia</dd><dt>Subtitles</dt><dd class="faint">not chosen</dd><dt>Length</dt><dd class="mono">~3:40 est.</dd><dt>Output</dt><dd>16:9 draft</dd></dl>
<div class="mute" style="font-size:12px;margin-top:6px">Click a value to change it. Changing the voice marks clips stale.</div>
%(c5)s<div class="hint"><span style="color:var(--vs-warn)">%(warn)s</span><div><b style="font-weight:500">Beat 7 has no AI label</b><div class="faint" style="font-size:12px">Needed before Review. <a href="#" style="color:var(--vs-clay2)">Fix in Scenes</a></div></div></div>
<div class="hint"><span style="color:var(--vs-info)">%(info)s</span><div><b style="font-weight:500">3 clips not heard back</b><div class="faint" style="font-size:12px">Optional now. Review asks again. <a href="#" style="color:var(--vs-clay2)">Listen through</a></div></div></div>
%(c6)s<ol class="tl mono"><li><b>14:20</b>Beat 4 media added</li><li><b>14:02</b>Voice 9 re-made</li><li><b>Yesterday</b>All 12 clips made</li></ol>
<div style="margin-top:18px"><button class="mini adv2">%(sl)s Video settings (all)</button></div></div></div>''' % dict(
        c1=chip('neutral', '16:9'), c2=chip('clay', 'In progress', 'stale'), c3=chip('neutral', 'Narrator v2'), arr=ic('arrR'), sp=ic('sparkle', 13), c4=cap('The 8 steps', 22, 6), rows=rows,
        i1=tip('Voice used for every clip of this video'), c5=cap('Hints for this video', 22, 4), warn=ic('warn', 16), info=ic('info', 16), c6=cap('Activity', 22, 4), sl=ic('sliders', 14))
    page('V3_02_video_home', 'Video home', body, states=SH, gfrom='home', counts={'Voice': '12/12', 'Scenes': '9/14'})

def script_step():
    paras = ['Every drop that reached Rome had to fall, a little at a time, for fifty kilometres. This is a story of surveyors and slope.',
             'In 312 BC the censor Appius Claudius began the first aqueduct, the Aqua Appia, almost entirely underground.',
             'Surveyors used a chorobates, a long table with a groove of water, to keep the fall near one part in four hundred.',
             'Where a valley was too deep, the Romans built arches. Where it was deeper still, they pushed water through lead pipes under pressure.',
             'By the third century, eleven aqueducts delivered more than a million cubic metres a day.']
    hints = ['38 words &middot; ~14 s', '312 BC &rarr; "three twelve B C"', '36 words &middot; ~13 s', '41 words &middot; ~15 s', '2 numbers read aloud']
    ed = ''.join('<div class="pg2"%s><span class="pn">%d</span><p>%s</p><span class="hint2">%s</span></div>' % (' data-warn' if i == 1 else '', i + 1, t, hints[i]) for i, t in enumerate(paras))
    body = '''<div class="stage c2r" style="--h:100%%"><div class="col" style="display:flex;flex-direction:column"><div class="read" style="max-width:900px;margin:0;width:100%%;flex:1;display:flex;flex-direction:column;min-height:0">
<div class="row" style="align-items:flex-end"><div><div class="vs-cap">Step 1 of 8 &middot; new video</div><h1 class="h1">Script</h1></div><div class="sp"></div>
 <button class="mini">%(cl)s Paste from clipboard</button><button class="mini">%(up)s Open .txt / .md</button><button class="mini adv2">%(br)s Paste JSON</button></div>
<p class="lead">Paste or write the whole script. A blank line starts a new paragraph; each paragraph gets one voice clip. Text can still be edited later.</p>
<div class="ed2"><div class="pgs">%(ed)s<div class="pg2" style="opacity:.55"><span class="pn"></span><p class="faint" style="font-size:16px">Keep typing, or paste more. A blank line makes a new paragraph.</p></div></div>
 <div class="bar" style="white-space:nowrap;overflow:hidden"><span>548 words</span><span>12 paragraphs (5 shown)</span><span>~3:40</span><div class="sp"></div><span style="color:var(--vs-warn)">%(wr)s 1 hint</span><button class="vs-btn vs-btn--secondary vs-btn--sm">Clean quotes &amp; spaces</button><button class="vs-btn vs-btn--secondary vs-btn--sm">Split long paragraphs&hellip;</button></div></div>
</div></div>
<div class="col side"><div class="vs-cap">About this video</div><div class="stack" style="margin-top:12px;gap:16px">%(t)s
 <div>%(c1)s%(fmt)s</div>%(v)s
 <div class="row" style="align-items:flex-end;gap:8px"><div class="flex1">%(look)s</div></div></div>
 <p class="faint" style="font-size:12px;margin:8px 0 0">The Look step comes after Voice and defines the picture style used in every AI prompt. Change both later; clips and prompts go stale with a warning.</p>
 <div class="line"></div>%(c2)s<ol class="nx"><li>The video is created and saved to Drive.</li><li>You land on Voice with the paragraphs ready.</li><li>Make clips one by one or all at once, then continue.</li></ol>
 <div style="margin-top:14px"><button class="mini adv2">%(sl)s Script settings: splitting, pause rules, pronunciation</button></div></div></div>''' % dict(
        cl=ic('copy', 14), up=ic('upload', 14), br=ic('braces', 14), ed=ed, wr=ic('warn', 13), t=fld('ttl', 'Title (working name)', 'Aqueducts of Rome'), c1=cap('Format', 0, 6), fmt=seg(['16:9 video', '9:16 short'], 0, 'Format', 100, True),
        v=sel('svoice', 'Narrator voice', ['Narrator v2 &middot; default', 'Narrator v1', 'Soft documentary', 'Make a new voice&hellip;']),
        look=sel('slook', 'Starting look (refined in the Look step)', ['Engraved sepia', 'Marble daylight', 'Blueprint', 'Decide later']), c2=cap('What happens when you press Start', 0, 4), sl=ic('sliders', 14))
    foot = footer('Script: 12 paragraphs, 548 words', 'Nothing yet is created. Start process makes the video and opens Voice.', 'ready', label='Start process', back=False)
    foot = foot.replace('<span style="color:var(--vs-ok);font-weight:500">Done</span> &nbsp;Script: 12 paragraphs, 548 words', '<span style="color:var(--vs-faint);font-weight:500">Ready</span> &nbsp;12 paragraphs, 548 words').replace('var(--vs-ok)">'+ic('check', 18), 'var(--vs-mute)">'+ic('arrR', 18)).replace('Missing</span> &nbsp;Nothing yet is created.', 'Next</span> &nbsp;Nothing is created yet.')
    page('V3_03_script', 'Script', body, states=[C, L, L, L, L, L, L], cur='Script', vtitle='New video', foot=foot, gfrom='home', chip_extra=chip('neutral', 'draft'), counts={'Script': '12 \u00b6'})

def voice_step(name='V3_04_voice', pops='', banner='', saved='Saved 14:31', off=False):
    items = ''
    for i, (t, s) in enumerate(PARAS):
        ch = {'heard': chip('ok', 'heard', 'reviewed'), 'tohear': chip('warn', 'to hear', 'needs'), 'making': chip('clay', 'remaking', 'stale')}[s]
        items += '<li class="vs-rail__item" %s><span class="vs-rail__n vs-num">%d</span><span class="vs-rail__t">%s</span>%s</li>' % ('aria-current="true"' if i == 6 else '', i + 1, t, ch)
    wf = ''.join('<i style="height:%dpx" class="%s"></i>' % (h, 'on' if k < 18 else '') for k, h in enumerate([6, 12, 20, 9, 24, 14, 26, 18, 8, 22, 28, 12, 16, 25, 10, 19, 27, 13, 7, 21, 15, 24, 9, 17, 23, 11, 6, 14, 20, 8, 12, 22, 16, 10, 7, 18, 13, 9, 21, 14]))
    dis = ' disabled aria-disabled="true"' if off else ''
    body = '''<div class="stage c3"><div class="col rail"><div class="row" style="padding:2px 6px 8px"><span class="vs-cap">Paragraphs</span><div class="sp"></div><span class="mono faint">11 of 12</span></div>
<div style="display:flex;gap:6px;flex-wrap:wrap;padding:0 4px 10px"><button class="ch" data-on>All <b>12</b></button><button class="ch">No audio <b>0</b></button><button class="ch">Stale <b>1</b></button><button class="ch">To hear <b>3</b></button></div>
<ul class="vs-rail" aria-label="Paragraphs">%(items)s</ul></div>
<div class="col"><div class="read" style="max-width:780px">
<div class="row"><span class="vs-cap">Paragraph 7 of 12 &middot; ~14 s</span><div class="sp"></div><button class="mini">%(ed)s Edit text <kbd>E</kbd></button><button class="mini">%(sl)s Paragraph options</button></div>
<h1 class="h1">Who paid and who stole</h1>
<p class="script">Aqueducts were paid for by conquest and kept alive by clerks. Under Frontinus, an inspector, the water office found that pipe-fitters had been tapping the mains for private gain.</p>
<div class="panel" style="padding:0;margin-top:16px"><div class="dpl"><button class="pbtn2" aria-label="Play (Space)">%(play)s</button><div class="wave flex1">%(wf)s</div><span class="mono mute">0:09 / 0:14</span><button class="ibtn" style="display:none"></button>%(spd)s</div>
 <div class="row" style="padding:0 14px 12px;gap:8px"><span class="vs-working" role="status"><span class="vs-working__eq" aria-hidden="true"><i></i><i></i><i></i><i></i><i></i></span><span>Remaking with Narrator v2</span><span class="vs-working__t">0:07</span></span><div class="sp"></div><span class="faint" style="font-size:12px">Old take plays until the new one is ready</span></div></div>
<div class="row" style="margin-top:14px;gap:8px;flex-wrap:wrap"><button class="vs-btn vs-btn--primary"%(d)s>%(pl)s Make clip <kbd style="border-color:rgba(28,18,11,.35);color:rgba(28,18,11,.7)">G</kbd></button><button class="vs-btn vs-btn--secondary"%(d)s>Make all that are left (1)</button><button class="vs-btn vs-btn--secondary"%(d)s>%(rt)s Remake stale</button><button class="vs-btn vs-btn--secondary"%(d)s>%(ls)s Listen through</button></div><div class="row" style="margin-top:6px"><button class="mini">Stop queue</button></div>
%(c1)s%(heard)s<p class="faint" style="font-size:12px;margin:8px 0 0"><kbd>H</kbd> sounds right &nbsp;<kbd>R</kbd> redo &nbsp;<kbd>N</kbd> next that needs attention &nbsp;<kbd>Space</kbd> play. Changing the text clears the mark.</p>
%(c2)s<div class="stack"><div class="take" data-on><span style="color:var(--vs-ok)">%(chk)s</span><b style="font-weight:500">Take 2 &middot; current</b><span class="faint mono">seed 4121 &middot; 0:14</span><div class="sp"></div><button class="mini">Play</button></div>
<div class="take"><span class="faint">%(chk0)s</span><b style="font-weight:500">Take 1</b><span class="faint mono">seed 88 &middot; 0:13</span><div class="sp"></div><button class="mini">Play</button><button class="mini">Use this</button></div></div>
</div></div>
<div class="col side"><div class="vs-cap">Voice for this video</div><div style="margin-top:10px">%(vsel)s</div>
<div class="row" style="margin-top:8px"><button class="mini">%(rec)s New voice&hellip;</button><button class="mini">%(fo)s Open voice library</button></div><p class="faint" style="font-size:12px;margin:6px 0 0">Changing the voice marks all clips stale; you choose when to remake.</p>
%(c3)s<div class="panel" style="padding:14px"><div class="row" style="gap:12px"><svg viewBox="0 0 36 36" style="width:40px;height:40px"><circle cx="18" cy="18" r="14" fill="none" stroke="rgba(255,244,228,.1)" stroke-width="3"/><circle cx="18" cy="18" r="14" fill="none" stroke="var(--vs-ok)" stroke-width="3" stroke-linecap="round" stroke-dasharray="80.7 88" transform="rotate(-90 18 18)"/></svg>
<div><b style="font-weight:500">11 of 12 clips ready</b><div class="faint" style="font-size:12px">1 remaking, about 20 s</div></div></div><div class="pbar live" style="margin-top:12px;--p:.92"><i></i></div></div>
%(c4)s<div class="panel" style="padding:4px 12px"><div class="qrow"><span style="color:var(--vs-clay)">%(rt2)s</span><span class="flex1">Para 7 &middot; remaking</span><span class="mono faint">0:07</span></div><div class="qrow"><span style="color:var(--vs-ok)">%(chk)s</span><span class="flex1">Para 12 &middot; done</span><span class="mono faint">0:11</span></div></div>
<dl class="kv" style="margin-top:16px"><dt>This clip</dt><dd class="mono">~14.6 s</dd><dt>Whole script</dt><dd class="mono">~3:40</dd><dt>Heard back</dt><dd class="mono">9 of 12</dd></dl>
<div style="margin-top:14px"><button class="mini adv2">%(sl)s Voice advanced (all options)</button></div></div></div>''' % dict(
        items=items, ed=ic('edit', 14), sl=ic('sliders', 14), play=ic('play', 18), wf=wf, spd='<span class="chip-x">1x</span>', d=dis, pl=ic('play', 13), rt=ic('retry', 13), ls=ic('wave', 13),
        c1=cap('Heard back', 20, 8), heard=seg(['Sounds right', 'Redo this one', 'Not heard yet'], 2, 'Heard back', 120), c2=cap('Takes of this paragraph', 22, 8), chk=ic('check', 15), chk0=ic('unreviewed', 15),
        vsel=sel('vsel', 'Voice', ['Narrator v2<small>Default, warm &middot; 62 min samples &middot; 4 videos</small>', 'Narrator v1', 'Soft documentary', 'Make a new voice&hellip;']), rec=ic('rec', 13), fo=ic('folder', 13),
        c3=cap('Progress', 22, 8), c4=cap('Queue', 22, 8), rt2=ic('retry', 14))
    foot = footer('11 of 12 clips ready, 9 heard back', '1 clip is remaking. 3 not heard yet (optional).', 'blocked', nxt='Look', why='Next unlocks when no clip is remaking', combo='Make rest, then listen through')
    if off:
        body = body.replace('Remaking with Narrator v2','Status unknown while offline').replace('1 remaking, about 20 s','1 clip: status unknown (offline)').replace('Para 7 &middot; remaking','Para 7 &middot; unknown').replace('Old take plays until the new one is ready','No countdown while the server cannot be reached')
    page(name, 'Voice', body, states=[D, C, 'todo', L, L, L, L], cur='Voice', sfrom='Script', gfrom='home', foot=foot, pops=pops, banner=banner, saved=saved, counts={'Voice': '11/12'})

def voice_drawer():
    lv = ''.join('<i style="height:%dpx" class="%s"></i>' % (8 + (i * 7) % 26, 'on' if i < 30 else '') for i in range(44))
    pops = '''<div class="scrim2"></div><aside class="drawer" style="width:520px" role="dialog" aria-label="New voice"><div class="dh"><div><div class="vs-cap">Voices &middot; new</div><h2 class="serif" style="font:500 21px var(--vs-serif);margin:3px 0 0">New voice</h2></div><div class="sp"></div><button class="vs-ibtn" aria-label="Close">%(x)s</button></div>
<div class="db"><div style="display:flex;gap:6px;align-items:center" class="mono faint"><span style="color:var(--vs-clay2)">1 Record or import</span><span>&rarr;</span><span>2 Check</span><span>&rarr;</span><span>3 Name &amp; rights</span></div>
<div style="margin-top:14px">%(seg)s</div>
%(c1)s<div class="panel"><div class="wave" style="height:50px">%(lv)s</div><div class="row" style="margin-top:10px"><button class="vs-btn vs-btn--danger" style="gap:8px">%(rec)s Pause</button><button class="vs-btn vs-btn--secondary">%(rt)s Redo sentence</button><span class="mono">0:41</span><div class="sp"></div><span class="faint" style="font-size:12px">Mic level good</span></div>
<div class="pbar" style="margin-top:12px;--p:.45"><i></i></div><div class="row mono faint" style="font-size:11.5px;margin-top:4px"><span>0:41</span><div class="sp"></div><span>aim for 30 to 90 s</span></div>
<p class="script" style="font-size:16px;margin-top:12px">&ldquo;The water came down out of the hills, <span style="color:var(--vs-clay2);border-bottom:1px solid var(--vs-clay)">a little at a time</span>, and the city learned to wait for it. Frontinus counted every pipe&hellip;&rdquo;</p><div class="faint" style="font-size:12px">Reading text scrolls with you. Or read anything you like.</div></div>
%(c2)s<div class="rows"><div class="qrow"><span style="color:var(--vs-clay)">%(rt)s</span>Length 0:41 <span class="faint">(30 s or more) so far, still recording</span></div><div class="qrow"><span class="faint">%(un)s</span>No clipping <span class="faint">checked when you stop</span></div><div class="qrow"><span class="faint">%(un)s</span>Background noise <span class="faint">checked when you stop</span><div class="sp"></div><button class="mini" disabled>Play what I recorded</button></div></div>
%(c3)s%(nm)s<label class="vs-check" style="margin-top:12px"><input type="checkbox" checked><span class="vs-check__box"><svg viewBox="0 0 14 14"><path d="M2.5 7.5l3 3 6-6.5"/></svg></span>This is my own voice, or I have permission to use it</label></div>
<div class="df"><button class="vs-btn vs-btn--ghost">Cancel</button><div class="sp"></div><button class="vs-btn vs-btn--secondary">Save to library</button><button class="vs-btn vs-btn--primary">Save and use here</button></div></aside>''' % dict(
        x=ic('close'), seg=seg(['Record', 'Import audio'], 0, 'Source', 130, True), c1=cap('1 &middot; Record', 18, 8), lv=lv, rec=ic('pause', 14), rt=ic('retry', 13), c2=cap('2 &middot; Checks', 18, 6), un=ic('unreviewed', 15), c3=cap('3 &middot; Name and rights', 18, 8), nm=fld('vn', 'Voice name', 'Narrator v3 (study)'))
    voice_step('V3_04b_new_voice_drawer', pops=pops)

def switcher():
    pops = '''<div class="menu3" style="left:150px;top:46px;width:420px"><div class="vs-field" style="margin:4px 4px 6px"><input class="vs-field__ctl" placeholder=" " id="sq" style="height:36px;padding:9px 12px 0"><label class="vs-field__label" for="sq" style="top:8px">Find a video</label><i class="vs-field__line"></i></div>
%s</div>
<div class="menu3" style="left:588px;top:46px;width:270px;animation-delay:80ms;display:none"></div>''' % ''.join(
        '<div class="mi"%s><span style="color:var(--vs-%s)">%s</span><div class="flex1"><b>%s</b><small>%s</small></div><span class="sub"><a>Video home</a><a>%s</a></span></div>' % (' data-hl' if i == 0 else '', c, glyph(g).replace('class="g ', 'style="width:18px;height:18px" class="g '), t, s, l)
        for i, (t, s, c, g, l) in enumerate([('Aqueducts of Rome', 'Current &middot; Scenes', 'clay', 'prog', 'Scenes'), ('How the Pantheon dome stays up', 'Voice &middot; 3 to hear &middot; opens at Voice', 'clay', 'prog', 'Voice'),
        ('Byzantine fire: what we know', 'Scenes &middot; needs attention', 'warn', 'attn', 'Scenes'), ('Short: Concrete that heals', 'Package &middot; 3 of 5 checks', 'clay', 'prog', 'Package'), ('Roman roads: the 400,000 km myth', 'Published', 'ok', 'done', 'Home')]))
    pops += '''<div class="menu3" style="left:588px;top:46px;width:300px;display:none"></div>'''
    pops2 = '<div class="menu3" style="left:408px;top:46px;width:270px;display:none"></div>'
    from pages2 import scenes
    scenes('V3_09a_switcher', pops=pops, sw_open=True)
    pm = '<div class="menu3" style="left:392px;top:46px;width:290px"><div class="mi" data-hl><span>%s</span><div><b>New video</b><small>Blank script, 16:9</small></div><kbd style="margin-left:auto">N</kbd></div><div class="mi"><span>%s</span><div><b>New short</b><small>Blank script, 9:16</small></div><kbd style="margin-left:auto">Shift N</kbd></div><div class="line" style="margin:4px 0"></div><div class="mi"><span>%s</span><div><b>Import project JSON</b></div></div></div>' % (ic('video'), ic('short'), ic('braces'))
    scenes('V3_09b_plus_menu', pops=pm, plus_open=True)

def build():
    home(); video_home(); script_step(); voice_step(); voice_drawer(); switcher()
