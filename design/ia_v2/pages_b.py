from lib import *
import pages_a
D, C, W, L = 'done', 'prog', 'attn', 'lock'


def subtitles():
    styles = [('Clean white', 'Aa', 'font:600 17px var(--vs-ui);color:#f2ede3;background:rgba(10,9,8,.78)', 'Default for 16:9', False),
              ('Warm serif', 'Aa', 'font:600 18px var(--vs-serif);color:#f2e6d0;background:transparent;text-shadow:0 1px 3px #000,0 0 2px #000', 'Used in 3 videos', True),
              ('Word highlight', 'Aa', 'font:700 17px var(--vs-ui);color:#f2ede3;background:rgba(10,9,8,.78)', 'Spoken word in clay', False),
              ('Shorts big', 'Aa', 'font:800 20px var(--vs-ui);color:#fff;background:transparent;text-shadow:0 2px 4px #000', 'For 9:16', False),
              ('Lower third', 'Aa', 'font:500 15px var(--vs-ui);color:#ebe6dd;background:#1c1a17;border-left:3px solid #d08a5c', 'Quotes only', False)]
    items = ''.join('<button class="sty" %s><span class="sam" style="%s">%s</span><span class="t"><b>%s</b><small>%s</small></span>%s</button>' % (
        'aria-current="true"' if cur else '', css, a, n, sub, ic('check', 14) if cur else '') for n, a, css, sub, cur in styles)
    body = '''<div class="stage c3">
<div class="col rail"><div class="row" style="padding:2px 6px 10px"><span class="vs-cap">Saved styles</span><div class="sp"></div><a href="#" class="mute" style="font-size:12px">Manage in Styles %(ar)s</a></div>
 <div class="sty-list">%(items)s</div>
 <button class="vs-btn vs-btn--secondary" style="width:100%%;margin-top:12px">%(pl)s Start from scratch</button></div>
<div class="col"><div class="read" style="max-width:900px"><div class="vs-cap">Step 4 of 7</div><h1 class="h1">Subtitles</h1>
 <p class="lead">Pick a saved style or change it. The preview uses your real words and a real beat.</p>
 <div class="frame" style="max-width:860px">%(art)s<div class="cap-bar sub" style="bottom:9%%;font:600 24px var(--vs-serif);background:transparent;text-shadow:0 2px 6px #000,0 0 2px #000;color:#f2e6d0">too steep and the water would <em style="color:#e6b48f">wear</em> the stone</div></div>
 <div class="row" style="margin-top:12px;max-width:860px"><button class="pbtn" style="width:34px;height:34px" aria-label="Play">%(play)s</button><div class="vs-progress" style="flex:1"><i class="vs-progress__fill" style="--p:.38"></i></div><span class="mono faint">0:32 / 1:24</span>
  <div class="vs-seg" data-vs="seg" role="radiogroup" aria-label="Preview beat" style="--vs-seg-min:64px"><i class="vs-seg__thumb"></i><button class="vs-seg__opt" role="radio" aria-checked="true">16:9</button><button class="vs-seg__opt" role="radio" aria-checked="false">9:16</button></div></div>
 <div class="row faint" style="margin-top:14px;font-size:12px;gap:16px"><span>Beat 4 of 14</span><span>Longest line: 41 characters, fits in 2 lines</span><span>No line overlaps a title card</span></div>
</div></div>
<div class="col side"><div class="row"><span class="vs-cap">Customise</span><div class="sp"></div>%(c1)s</div>
 <div style="display:grid;gap:14px;margin-top:12px">
  <div class="vs-select" data-vs="select" id="font"><span class="vs-select__label">Font</span><button class="vs-select__btn" type="button"><span class="vs-select__val"></span><span class="vs-select__chev" data-vs-icon="chevron"></span></button><div class="vs-list"><div role="option" data-selected>Serif (Iowan / Charter)</div><div role="option">Sans (Inter)</div><div role="option">Mono</div></div></div>
  <div class="row"><label class="mute" style="width:84px">Size</label><div class="vs-stepper" data-vs="stepper"><button class="vs-stepper__b" data-dir="-1" aria-label="Decrease"><span data-vs-icon="minus" data-size="14"></span></button><input type="number" value="48" min="20" max="90" step="2" aria-label="Size"><button class="vs-stepper__b" data-dir="1" aria-label="Increase"><span data-vs-icon="plus" data-size="14"></span></button></div><span class="faint">px at 1080p</span></div>
  <div class="row"><label class="mute" style="width:84px">Position</label><div class="vs-seg" data-vs="seg" role="radiogroup" aria-label="Position" style="--vs-seg-min:64px"><i class="vs-seg__thumb"></i><button class="vs-seg__opt" role="radio" aria-checked="false">Top</button><button class="vs-seg__opt" role="radio" aria-checked="false">Middle</button><button class="vs-seg__opt" role="radio" aria-checked="true">Bottom</button></div></div>
  <div class="row"><label class="mute" style="width:84px">Lines</label><div class="vs-seg" data-vs="seg" role="radiogroup" aria-label="Lines" style="--vs-seg-min:64px"><i class="vs-seg__thumb"></i><button class="vs-seg__opt" role="radio" aria-checked="false">1</button><button class="vs-seg__opt" role="radio" aria-checked="true">2</button><button class="vs-seg__opt" role="radio" aria-checked="false">3</button></div></div>
  <div class="row"><label class="mute" style="width:84px">Text</label><div class="sw-row"><i style="background:#f2ede3"></i><i style="background:#f2e6d0" class="on"></i><i style="background:#e6b48f"></i><i style="background:#c9d6e4"></i></div></div>
  <div class="row"><label class="mute" style="width:84px">Highlight</label><div class="sw-row"><i style="background:#e6b48f" class="on"></i><i style="background:#93b57a"></i><i style="background:#d6a24a"></i><i style="background:transparent;border-style:dashed"></i></div></div>
  <label class="vs-switch"><input type="checkbox" role="switch" checked><span class="vs-switch__track"><i></i></span>Highlight the spoken word</label>
  <label class="vs-switch"><input type="checkbox" role="switch" checked><span class="vs-switch__track"><i></i></span>Soft shadow</label>
  <label class="vs-switch"><input type="checkbox" role="switch"><span class="vs-switch__track"><i></i></span>Dark box behind text</label>
 </div>
 <div class="hr"></div>
 <div class="row" style="gap:8px"><button class="vs-btn vs-btn--secondary" style="flex:1">Save as new style</button><button class="vs-btn vs-btn--ghost">Reset</button></div>
 <p class="faint" style="font-size:12px;margin:8px 0 0">Changes apply to this video only until you save them as a style.</p>
</div></div>''' % dict(items=items, ar=ic('arrR', 12), pl=ic('plus', 14), art=art('arch2'), play=ic('play', 14), c1=chip('clay', 'Edited, not saved'))
    foot = footer('Style chosen: Warm serif (edited)', 'Nothing. Tip: check the preview on a title card before moving on.', 'ready', nxt='Review')
    page('IA6_subtitles', 'Subtitles', body, g=None, states=[D, D, D, C, 'todo', L, L], cur='Subtitles', sfrom='Scenes', gfrom='home', foot=foot)


def review():
    rows = [(7, 'card', 'reviewed', 'Card · own', 'Water pressure pushed the water back up, in what is called an inverted siphon.', 'Water'),
            (8, 'arch', 'cur', 'Wellcome · PDM', 'Many of these structures still stand today.', 'Many'),
            (9, 'arch2', 'flag', 'Wellcome · PDM', 'In places the fall was only a few centimetres over a kilometre.', 'In'),
            (10, 'road', 'un', 'Cleveland · CC0', 'Rome\'s major aqueducts fed fountains, baths and private houses.', 'Rome\'s'),
            (11, 'dome', 'un', 'Own · generated', 'The last Roman channel still delivers water to the Trevi fountain.', 'The'),
            (12, 'sky', 'un', 'Wikimedia · CC0', 'And that is the whole trick: a patient slope.', 'And')]
    rs = ''
    for n, a, st, src, tx, w in rows:
        inner = art(a) if a != 'card' else '<div class="art a-card"><div><b>Inverted siphon</b><span>Pressure</span></div></div>'
        chs = {'reviewed': chip('ok', 'reviewed', 'reviewed'), 'cur': chip('clay', 'reviewing', 'unreviewed'), 'flag': chip('warn', 'flagged', 'warn'), 'un': chip('neutral', 'not reviewed', 'unreviewed')}[st]
        rs += ('<div class="wr" %s><span class="mono faint wn">%d</span><div class="thumb" style="width:124px;height:70px;border-radius:7px">%s</div><div class="wt"><div class="row" style="gap:6px;margin-bottom:5px">%s<span class="chip-x">%s</span><span class="chip-x mono">3.2 s</span></div>'
               '<p class="serif"><u>%s</u>%s</p></div></div>') % ('aria-current="true"' if st == 'cur' else '', n, inner, chs, src, w, tx[len(w):])
    cand = ''.join('<div class="cd" %s><div class="frame" style="border-radius:6px">%s</div><span class="mono">%d</span></div>' % ('aria-current="true"' if i == 0 else '', art(a), i + 1) for i, a in enumerate(['arch', 'arch2', 'road', 'sky', 'dome', 'hatch']))
    body = '''<div class="stage c2r">
<div class="col" style="padding-top:0"><div class="read" style="max-width:860px">
 <div class="revbar"><div><div class="vs-cap">Step 5 of 7</div><h1 class="h1" style="margin:2px 0 0;font-size:24px">Review</h1></div><div class="sp"></div>
  <div style="width:200px"><div class="row mono" style="font-size:12px;margin-bottom:5px"><b style="font-weight:500">4</b><span class="faint">of 14 reviewed</span></div><div class="vs-progress"><i class="vs-progress__fill" style="--p:.29"></i></div></div>
  <div class="keys"><span class="kbd">J</span><span class="kbd">K</span> step <span class="kbd">A</span> approve <span class="kbd">F</span> flag <span class="kbd">1-6</span> candidate</div></div>
 <div class="wl">%(rs)s</div>
</div></div>
<div class="col side"><div class="row"><div><div class="vs-cap">Beat 8 of 14</div><div class="serif" style="font:500 20px var(--vs-serif);margin-top:2px">Many of these structures</div></div><div class="sp"></div>%(c)s</div>
 <div class="frame" style="margin-top:12px">%(a)s</div>
 <div class="faint" style="font-size:12px;margin:6px 0 14px">Roman aqueduct, Merida, near Badajoz, Spain. Photograph, 1912. Wellcome Collection, public domain.</div>
 <div class="vs-cap" style="margin-bottom:6px;display:block">Show as</div>
 <div class="vs-seg" data-vs="seg" role="radiogroup" aria-label="Show as" style="width:100%%"><i class="vs-seg__thumb"></i><button class="vs-seg__opt" role="radio" aria-checked="true">Picture</button><button class="vs-seg__opt" role="radio" aria-checked="false">Diagram</button><button class="vs-seg__opt" role="radio" aria-checked="false">Card</button></div>
 <div class="vs-cap" style="margin:16px 0 6px;display:block">Candidates</div><div class="cds">%(cand)s</div>
 <div class="vs-cap" style="margin:16px 0 6px;display:block">Flags</div><div class="faint">None. AI check found nothing.</div>
 <div class="row" style="gap:8px;margin-top:16px"><button class="vs-btn vs-btn--primary" style="flex:1">Approve beat <span class="kbd" style="color:var(--vs-clay-ink);border-color:rgba(28,18,11,.4)">A</span></button><button class="vs-btn vs-btn--secondary">%(fl)s Flag</button></div>
</div></div>''' % dict(rs=rs, c=chip('clay', 'reviewing', 'unreviewed'), a=art('arch'), cand=cand, fl=ic('warn', 14))
    foot = footer('4 of 14 beats reviewed, 1 flagged to fix', '10 beats left to review, 1 flag to clear.', 'blocked', nxt='Render', why='Render unlocks when every beat is reviewed')
    page('IA7_review', 'Review', body, g=None, states=[D, D, D, D, C, L, L], cur='Review', sfrom='Subtitles', gfrom='home', foot=foot)


def render():
    tl = ''.join('<i class="%s" style="flex:%d"></i>' % (c, f) for c, f in [('ok', 7), ('ok', 9), ('ok', 8), ('ok', 10), ('ok', 6), ('ok', 12), ('ok', 8), ('ok', 9), ('ok', 7), ('ok', 8)])
    chk = ''.join('<div class="ck">%s %s</div>' % ('<span style="color:var(--vs-ok)">%s</span>' % ic('check', 15), t) for t in
                  ['Script approved, audio heard back', 'All 14 beats have media', 'Review done: 14 of 14', 'AI labels set on media beats', 'No stale audio'])
    body = '''<div class="stage c2r">
<div class="col"><div class="read" style="max-width:960px"><div class="row" style="align-items:flex-end"><div><div class="vs-cap">Step 6 of 7</div><h1 class="h1">Render</h1></div><div class="sp"></div><button class="vs-btn vs-btn--secondary vs-btn--sm">Play range</button><button class="vs-btn vs-btn--secondary vs-btn--sm">Beat 8 only</button></div>
 <div class="frame" style="margin-top:10px">%(art)s<span class="tagd">draft 480p, no grain</span><div class="cap-bar" style="font:600 22px var(--vs-serif)">too steep and the water would wear the stone</div>
  <button class="pbtn bigp" aria-label="Play">%(play)s</button></div>
 <div class="row mono faint" style="margin:10px 0 8px"><span>0:46 / 1:24</span><div class="sp"></div><span>ok</span><span>1 needs look</span></div>
 <div class="tline">%(tl)s<b class="ph"></b></div>
 <p class="faint" style="font-size:12px;margin-top:10px">Click a beat to jump. Draft renders reuse cached clips.</p>
</div></div>
<div class="col side"><div class="vs-cap">Render settings</div>
 <div class="vs-cap" style="margin:14px 0 6px;display:block;color:var(--vs-mute)">Quality</div><div class="vs-seg" data-vs="seg" role="radiogroup" aria-label="Quality" style="width:100%%"><i class="vs-seg__thumb"></i><button class="vs-seg__opt" role="radio" aria-checked="true">Draft</button><button class="vs-seg__opt" role="radio" aria-checked="false">Final</button></div>
 <div class="vs-cap" style="margin:14px 0 6px;display:block;color:var(--vs-mute)">Format</div><div class="vs-seg" data-vs="seg" role="radiogroup" aria-label="Format" style="width:100%%"><i class="vs-seg__thumb"></i><button class="vs-seg__opt" role="radio" aria-checked="true">16:9</button><button class="vs-seg__opt" role="radio" aria-checked="false">Shorts 9:16</button></div>
 <div class="vs-cap" style="margin:20px 0 4px;display:block">Ready to render?</div><div class="rows">%(chk)s</div>
 <div class="panel done" style="margin-top:18px"><div class="row"><span style="color:var(--vs-ok)">%(ck)s</span><b style="font-weight:500">Draft ready</b><div class="sp"></div><span class="mono faint">14 / 14 clips</span></div>
  <div class="vs-progress" style="margin:10px 0"><i class="vs-progress__fill" style="--p:1;background:var(--vs-ok)"></i></div><div class="faint mono" style="font-size:12px">1:24 &middot; 480p &middot; 12.4 MB &middot; rendered in 0:48</div>
  <div class="row" style="margin-top:12px;gap:8px"><button class="vs-btn vs-btn--secondary" style="flex:1">%(dl)s Download</button><button class="vs-btn vs-btn--secondary">Render again</button></div></div>
 <button class="vs-btn vs-btn--primary" style="width:100%%;height:40px;margin-top:12px">Render final 1080p</button>
 <p class="faint" style="font-size:12px;margin:8px 0 0">Final takes about 6 minutes. You can keep editing Package while it runs.</p>
</div></div>''' % dict(art=art('arch2'), play=ic('play', 22), tl=tl, chk=chk, ck=ic('reviewed', 18), dl=ic('download', 14))
    foot = footer('Draft rendered. All 5 checks pass.', 'Nothing. A final render is optional here.', 'ready', nxt='Package')
    page('IA8_render', 'Render', body, g=None, states=[D, D, D, D, D, C, 'todo'], cur='Render', sfrom='Review', gfrom='home', foot=foot)


def switcher():
    vids = [('Aqueducts of Rome', 'arch', 'Scenes, 9 of 14 beats', ('clay', 'In progress'), 'Scenes', True),
            ('How the Pantheon dome stays up', 'dome', 'Voice, 3 clips to hear', ('clay', 'In progress'), 'Video home', False),
            ('Roman roads: the 400,000 km myth', 'road', 'Published 28 Nov', ('ok', 'Published'), 'Scenes', False),
            ('Byzantine fire: what we know', 'sky', 'Scenes, search failed', ('warn', 'Needs attention'), 'Scenes', False),
            ('Short: Concrete that heals', 'hatch', 'Package, disclosure unchecked', ('clay', 'In progress'), 'Scenes', False)]
    rows = ''.join('<a href="#" class="pi%s" %s><div class="thumb" style="width:52px;height:30px">%s</div><div class="t"><b>%s</b><small>%s</small></div>%s<span class="mono faint" style="font-size:11px;width:96px;text-align:right;white-space:nowrap">%s</span></a>' % (
        '', 'aria-current="true"' if cur else '', art(a), t, sub, chip(*ch), ('current' if cur else '&rarr; ' + to)) for t, a, sub, ch, to, cur in vids)
    pops = '''<div class="pop" style="left:167px;top:46px;width:470px"><div class="srch">%(s)s<span>Search videos</span><i class="caret"></i><div class="sp"></div><span class="kbd">/</span></div>
 <div class="vs-cap g-h">Recent</div>%(rows)s
 <div class="pop-foot">%(i)s<span>Opens the <b style="color:var(--vs-text);font-weight:500">Scenes</b> step of the video you pick. If that step is still locked, it opens that video's home.</span></div></div>
 <div class="pop" style="left:648px;top:46px;width:300px;animation-delay:420ms"><div class="vs-cap g-h">Make</div>
 <a href="#" class="pi hov"><span class="sli">%(v)s</span><div class="t"><b>New video</b><small>Blank. Paste a script, press Start process</small></div></a>
 <a href="#" class="pi"><span class="sli">%(sh)s</span><div class="t"><b>New short</b><small>Vertical 9:16, up to 60 s</small></div></a>
 <div class="pop-foot" style="display:block"><a href="#" class="pi" style="padding:6px 0">%(br)s<div class="t"><b style="font-weight:400;color:var(--vs-mute)">Import project JSON</b></div></a></div></div>
 <div class="mono faint" style="position:absolute;left:660px;top:262px;font-size:11px;z-index:30">Both menus shown together for review. Only one is open at a time.</div>''' % dict(
        s=ic('search', 15), rows=rows, i=ic('info', 14), v=ic('video', 16), sh=ic('short', 16), br=ic('braces', 14))
    pages_a.scenes_step('IA9_switcher_plus_menu', pops=pops, sw_open=True, plus_open=True)


def conn_banner():
    ban = ('<div class="banner" role="status"><span class="vs-spinner"></span><b>Reconnecting&hellip;</b><span class="mute">Attempt 3 of 8. Next try in <span class="mono" style="white-space:nowrap">4&nbsp;s</span>. '
           'Your text is kept in this browser; actions that need the server are paused.</span><div class="sp"></div><button class="vs-btn vs-btn--secondary vs-btn--sm">Try now</button><button class="vs-btn vs-btn--ghost vs-btn--sm">Details</button></div>')
    pages_a.voice_step(name='IA10a_reconnecting', banner=ban, saved='Offline, not saved', dim=True, autoopen=False)


def stopped():
    body = '''<div class="stage" style="grid-template-columns:minmax(0,1.15fr) minmax(0,1fr);gap:0">
<div class="col" style="padding:40px 48px"><div style="max-width:620px;margin-left:auto">
 <div class="row" style="gap:8px"><span style="color:var(--vs-bad)">%(blk)s</span><span class="vs-cap" style="color:var(--vs-bad)">Server stopped</span></div>
 <h1 class="serif" style="font:500 36px/1.15 var(--vs-serif);margin:10px 0 12px">The Colab session ended</h1>
 <p class="lead" style="font-size:15px">The studio engine runs inside a Colab session, and Colab stopped it (idle time or GPU limit). The app stopped asking, so nothing is spinning. <b style="font-weight:500;color:var(--vs-text)">Your videos, scripts and audio are safe in Drive.</b></p>
 <div class="vs-cap" style="margin:26px 0 8px;display:block">What to do</div>
 <ol class="todo"><li><span class="mono">1</span><div><b>Open the Colab notebook</b><small>Then choose Runtime, Run all.</small></div></li><li><span class="mono">2</span><div><b>Wait for the new public link</b><small>The last cell prints it (share=True). About 2 minutes.</small></div></li><li><span class="mono">3</span><div><b>Open that link and sign in</b><small>You come back to this exact page. Or paste the link below and this page reconnects itself.</small></div></li></ol>
 <div class="row" style="margin-top:20px;gap:10px"><button class="vs-btn vs-btn--primary" style="height:40px">Open Colab notebook %(ex)s</button><button class="vs-btn vs-btn--secondary" style="height:40px">%(rt)s Check again</button><button class="vs-btn vs-btn--ghost" style="height:40px">Copy these steps</button></div>
 <div class="vs-field" style="margin-top:22px;max-width:480px"><input class="vs-field__ctl" id="lk" placeholder=" "><label class="vs-field__label" for="lk">New public link (optional)</label><i class="vs-field__line"></i></div>
 <div class="vs-cap" style="margin:30px 0 8px;display:block">Why it happens and how to avoid it</div>
 <div class="rows" style="max-width:560px"><div class="ck mute">Colab stops idle sessions. Keep this tab open while you work on a video.</div><div class="ck mute">Each Colab session has a GPU time limit. Long final renders are the usual victim.</div><div class="ck mute">The studio saves after every action, so a stop costs at most the clip that was being made.</div></div>
</div></div>
<div class="col side" style="padding:40px 40px;border-left:1px solid var(--vs-line);background:var(--vs-rail)"><div class="vs-cap">What happened</div>
 <div class="link"><div class="nd"><span>%(br)s</span><b>This browser</b><small>ok</small></div><div class="ln"><i></i><u class="pulse"></u><s>%(x)s</s></div><div class="nd dead"><span>%(plug)s</span><b>Colab server</b><small>stopped</small></div><div class="ln ok"><i></i></div><div class="nd"><span>%(cl)s</span><b>Drive</b><small>safe</small></div></div>
 <ol class="tl mono" style="margin-top:26px"><li><b>14:12</b>Last answer from the server</li><li><b>14:13</b>Retries 1 to 3 failed</li><li><b>14:15</b>8 retries failed: stopped asking</li><li><b>14:31</b>This page, still waiting</li></ol>
 <div class="vs-cap" style="margin:26px 0 8px;display:block">Kept for you</div>
 <div class="rows"><div class="ck">%(ok)s Drive files, last sync 14:12</div><div class="ck">%(ok)s Unsaved edit to paragraph 7 (kept in this browser)</div><div class="ck">%(wr)s Clip being remade at 14:12 was lost; remake it</div></div>
</div></div>''' % dict(blk=ic('blocked', 16), ex=ic('arrR', 14), rt=ic('retry', 14), br=ic('video', 18), plug=ic('plug', 18), cl=ic('folder', 18), x=ic('close', 12),
                       ok='<span style="color:var(--vs-ok)">%s</span>' % ic('check', 15), wr='<span style="color:var(--vs-warn)">%s</span>' % ic('warn', 15))
    page('IA10b_server_stopped', 'Server stopped', body, g=None, states=[D, D, 'todo', L, L, L, L], cur=None, gfrom='home', saved='Server stopped', foot='')


def build():
    subtitles(); review(); render(); switcher(); conn_banner(); stopped()
