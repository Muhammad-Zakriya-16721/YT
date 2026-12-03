from lib import *
import lib
D, C, W, L = 'done', 'prog', 'attn', 'lock'


def login():
    arc = lambda n, c: ''.join('<i></i>' for _ in range(n))
    stars = ''.join('<b style="left:%d%%;top:%d%%;animation-delay:%.1fs;width:%dpx;height:%dpx"></b>' % (x, y, d, s, s) for x, y, d, s in
                    [(6, 9, 0, 2), (14, 22, 1.2, 2), (23, 6, .6, 3), (31, 17, 2.1, 2), (41, 8, 1.7, 2), (52, 19, .3, 2), (58, 5, 2.6, 3), (66, 14, 1.1, 2), (74, 24, 2.3, 2), (81, 8, .9, 2), (90, 18, 1.5, 3), (96, 6, .2, 2), (47, 28, 2.8, 2), (10, 34, 1.9, 2)])
    body = '''<div class="lg">
 <div class="stars">%(stars)s</div>
 <div class="moon"><i></i></div>
 <div class="ridge far"><div class="band"></div></div>
 <div class="arc a-far"><div class="belt"></div></div>
 <div class="arc a-mid"><div class="belt"></div></div>
 <div class="deckline"><u></u><u class="b"></u></div>
 <div class="arc a-near"><div class="belt"></div></div>
 <div class="ground"></div>
 <div class="mic" aria-hidden="true"><span class="r r1"></span><span class="r r2"></span><span class="r r3"></span><div class="cap"></div><div class="yoke"></div><div class="stem"></div><div class="foot"></div></div>
 <header class="lgh"><div class="brand"><i class="mark"></i>Voice Studio</div></header>
 <section class="lgc" aria-label="Sign in">
  <div class="vs-cap" style="color:var(--vs-clay2)">Private studio</div>
  <h1>Narration, pictures, captions. One quiet room.</h1>
  <p>Sign in to continue the video you left open.</p>
  <form onsubmit="return false" class="lgf">
   <div class="vs-field"><input class="vs-field__ctl" id="u" placeholder=" " value="narrator" autocomplete="username"><label class="vs-field__label" for="u">Username</label><i class="vs-field__line"></i></div>
   <div class="vs-field"><input class="vs-field__ctl" id="p" type="password" placeholder=" " value="correct horse" autocomplete="current-password" style="letter-spacing:.2em;padding-right:44px"><label class="vs-field__label" for="p">Password</label><i class="vs-field__line"></i><button type="button" class="vs-ibtn eye" aria-label="Show password">%(eye)s</button></div>
   <button class="vs-btn vs-btn--primary enter" style="height:44px;font-size:14px">Enter the studio %(ar)s</button>
  </form>
  <div class="lgn mono"><span class="dotok"></span>Colab session running &middot; started 14:02 &middot; this link works for this session only</div>
 </section>
 <footer class="lgfoot mono">Only people with the password can enter. Nothing here is public.</footer>
</div>''' % dict(stars=stars, eye=ic('eye', 16), ar=ic('arrR', 16))
    page('IA11_login', 'Sign in', body, vid=False, bar=False)


def editor_head(crumb, kind):
    return ('<header class="b1 eh"><div class="in"><button class="back" aria-label="Back to Scenes">%s Scenes</button><div class="crumb"><span class="faint">Aqueducts of Rome</span> / <span class="faint">Beat 4</span> / <b>%s</b></div>'
            '<div class="vs-seg" data-vs="seg" role="radiogroup" aria-label="Mode" style="--vs-seg-min:84px;margin-left:18px"><i class="vs-seg__thumb"></i><button class="vs-seg__opt" role="radio" aria-checked="true">Design</button><button class="vs-seg__opt" role="radio" aria-checked="false">JSON only</button></div>'
            '<div class="sp"></div><span class="saved" data-warn><i></i><span>Unsaved changes</span></span><button class="vs-btn vs-btn--secondary">%s Save as style</button><button class="vs-btn vs-btn--primary">Save to beat %s</button>'
            '<button class="vs-ibtn" aria-label="Close editor">%s</button></div></header>') % (ic('arrL', 14), kind, ic('star', 14), ic('check', 14), ic('close'))


JSON_CARD = '''<span class="jk">{</span>
  <span class="js">"type"</span>: <span class="jv">"title_card"</span>,
  <span class="js">"title"</span>: <span class="jv">"The Inverted Siphon"</span>,
  <span class="js">"subtitle"</span>: <span class="jv">"Pressure pushes water back up"</span>,
  <span class="js">"label"</span>: <span class="jv">"Beat 4"</span>,
  <span class="js">"layout"</span>: <span class="jv">"center"</span>,
  <span class="js">"colors"</span>: <span class="jk">{</span> <span class="js">"bg"</span>: <span class="jv">"#1c1b19"</span>,
    <span class="js">"text"</span>: <span class="jv">"#ebe6dd"</span>, <span class="js">"accent"</span>: <span class="jv">"#d08a5c"</span> <span class="jk">}</span>,
  <span class="js">"font"</span>: <span class="jv">"serif"</span>,
  <span class="js">"rule"</span>: <span class="jv">true</span>
<span class="jk">}</span>'''

JSON_DIAG = '''<span class="jk">{</span>
  <span class="js">"type"</span>: <span class="jv">"diagram"</span>,
  <span class="js">"nodes"</span>: <span class="jk">[</span>
    <span class="jk">{</span> <span class="js">"id"</span>: <span class="jv">"src"</span>, <span class="js">"label"</span>: <span class="jv">"Spring"</span>, <span class="js">"x"</span>: 8, <span class="js">"y"</span>: 18 <span class="jk">}</span>,
    <span class="jk">{</span> <span class="js">"id"</span>: <span class="jv">"low"</span>, <span class="js">"label"</span>: <span class="jv">"Valley"</span>, <span class="js">"x"</span>: 46, <span class="js">"y"</span>: 74 <span class="jk">}</span>,
    <span class="jk">{</span> <span class="js">"id"</span>: <span class="jv">"city"</span>, <span class="js">"label"</span>: <span class="jv">"City"</span>, <span class="js">"x"</span>: 84, <span class="js">"y"</span>: 24 <span class="jk">}</span>
  <span class="jk">]</span>,
  <span class="js">"edges"</span>: <span class="jk">[</span>
    <span class="jk">{</span> <span class="js">"from"</span>: <span class="jv">"src"</span>, <span class="js">"to"</span>: <span class="jv">"low"</span>, <span class="js">"kind"</span>: <span class="jv">"pipe"</span> <span class="jk">}</span>,
    <span class="jk">{</span> <span class="js">"from"</span>: <span class="jv">"low"</span>, <span class="js">"to"</span>: <span class="jv">"city"</span>, <span class="js">"kind"</span>: <span class="jv">"pipe"</span> <span class="jk">}</span>
  <span class="jk">]</span>,
  <span class="js">"reveal"</span>: <span class="jk">[</span><span class="jv">"src"</span>, <span class="jv">"low"</span>, <span class="jv">"city"</span><span class="jk">]</span>
<span class="jk">}</span>'''


def jsonpanel(code, what, valid):
    return '''<div class="col side jp"><div class="row"><span class="vs-cap">JSON</span><div class="sp"></div>%(v)s</div>
 <div class="code mono" role="textbox" aria-label="JSON" tabindex="0"><pre>%(code)s</pre></div>
 <div class="row" style="gap:8px;margin-top:10px"><button class="vs-btn vs-btn--secondary vs-btn--sm">%(pa)s Paste from clipboard</button><button class="vs-btn vs-btn--secondary vs-btn--sm">%(cp)s Copy</button><div class="sp"></div><button class="vs-btn vs-btn--primary vs-btn--sm">Apply</button></div>
 <p class="faint" style="font-size:12px;margin:10px 0 0">%(w)s Paste what Claude or another AI wrote. It stays editable on the left. Nothing is applied until you press Apply.</p>
 <button class="vs-btn vs-btn--ghost vs-btn--sm" style="margin-top:6px">%(cp)s Copy instructions for the AI</button>
 <div class="hr"></div><div class="vs-cap" style="margin-bottom:8px;display:block">Save as style</div>
 <div class="vs-field"><input class="vs-field__ctl" id="sn" placeholder=" " value="Engraved title"><label class="vs-field__label" for="sn">Style name</label><i class="vs-field__line"></i></div>
 <label class="vs-check" style="margin-top:10px"><input type="checkbox" checked><span class="vs-check__box"><svg viewBox="0 0 14 14"><path d="M2.5 7.5l3 3 6-6.5"/></svg></span>Keep text out of the style (colours, font, layout only)</label>
 <div class="vs-cap" style="margin:16px 0 8px;display:block">Saved styles</div><div class="row" style="flex-wrap:wrap;gap:6px"><span class="chip-x" style="color:var(--vs-text);border-color:var(--vs-clay)">Engraved title</span><span class="chip-x">Blueprint stat</span><span class="chip-x">Quote, left</span><span class="chip-x">%(pl)s New</span></div></div>''' % dict(
        v=valid, code=code, pa=ic('copy', 13), cp=ic('copy', 13), w='', pl=ic('plus', 11))


def card_editor():
    sw = lambda cols, on: '<div class="sw-row">%s</div>' % ''.join('<i style="background:%s"%s></i>' % (c, ' class="on"' if i == on else '') for i, c in enumerate(cols))
    body = '''<div class="stage c3 ed">
<div class="col rail"><div class="vs-select" data-vs="select" id="tpl"><span class="vs-select__label">Template</span><button class="vs-select__btn" type="button"><span class="vs-select__val"></span><span class="vs-select__chev" data-vs-icon="chevron"></span></button><div class="vs-list"><div role="option" data-selected>Title card</div><div role="option">Quote</div><div role="option">Big number</div><div role="option">Lower third</div><div role="option">Blank canvas</div></div></div>
 <div class="vs-cap" style="margin:20px 0 8px;display:block">Text</div><div style="display:grid;gap:12px">
  <div class="vs-field"><input class="vs-field__ctl" id="c1" placeholder=" " value="The Inverted Siphon"><label class="vs-field__label" for="c1">Title</label><i class="vs-field__line"></i></div>
  <div class="vs-field"><input class="vs-field__ctl" id="c2" placeholder=" " value="Pressure pushes water back up"><label class="vs-field__label" for="c2">Subtitle</label><i class="vs-field__line"></i></div>
  <div class="vs-field"><input class="vs-field__ctl" id="c3" placeholder=" " value="Beat 4"><label class="vs-field__label" for="c3">Small label</label><i class="vs-field__line"></i></div></div>
 <div class="vs-cap" style="margin:20px 0 8px;display:block">Look</div><div style="display:grid;gap:12px">
  <div class="row"><label class="mute" style="width:90px">Layout</label><div class="vs-seg" data-vs="seg" role="radiogroup" aria-label="Layout" style="--vs-seg-min:62px"><i class="vs-seg__thumb"></i><button class="vs-seg__opt" role="radio" aria-checked="true">Centre</button><button class="vs-seg__opt" role="radio" aria-checked="false">Left</button></div></div>
  <div class="row"><label class="mute" style="width:90px">Background</label>%(s1)s</div><div class="row"><label class="mute" style="width:90px">Text</label>%(s2)s</div><div class="row"><label class="mute" style="width:90px">Accent</label>%(s3)s</div>
  <label class="vs-switch"><input type="checkbox" role="switch" checked><span class="vs-switch__track"><i></i></span>Thin rule under the title</label>
  <label class="vs-switch"><input type="checkbox" role="switch"><span class="vs-switch__track"><i></i></span>Show label</label></div>
</div>
<div class="col cv"><div class="row" style="margin-bottom:10px"><span class="vs-cap">Live preview &middot; 16:9</span><div class="sp"></div><label class="vs-switch"><input type="checkbox" role="switch" checked><span class="vs-switch__track"><i></i></span>Safe area</label>
  <div class="vs-seg" data-vs="seg" role="radiogroup" aria-label="Preview aspect" style="--vs-seg-min:56px"><i class="vs-seg__thumb"></i><button class="vs-seg__opt" role="radio" aria-checked="true">16:9</button><button class="vs-seg__opt" role="radio" aria-checked="false">9:16</button></div></div>
 <div class="frame stage-card"><div class="safe"></div><div class="tc"><small class="mono">BEAT 4</small><b class="serif">The Inverted Siphon</b><i></i><span>Pressure pushes water back up</span></div></div>
 <div class="row faint" style="margin-top:12px;font-size:12px;gap:18px"><span>Shown for 3.0 s from 0:22</span><span class="chip-x" style="color:var(--vs-ok);border-color:rgba(147,181,122,.4)">%(ck)s Text fits</span><span class="chip-x" style="color:var(--vs-ok);border-color:rgba(147,181,122,.4)">%(ck)s Contrast 12:1</span></div>
 <div class="vs-cap" style="margin:24px 0 8px;display:block">Other cards in this video</div><div class="strip"><div class="frame"><div class="art a-card"><div><b>Gradients</b><span>One in 400</span></div></div></div><div class="frame"><div class="art a-card"><div><b>1,000,000 m3</b><span>per day</span></div></div></div><div class="frame" style="border-style:dashed;background:transparent"><div class="art" style="display:grid;place-items:center;color:var(--vs-mute)">+ New card</div></div></div></div>
%(jp)s</div>''' % dict(s1=sw(['#1c1b19', '#12110f', '#2b261f', '#e8e0d0'], 0), s2=sw(['#ebe6dd', '#d9d3c8', '#1c1b19'], 0), s3=sw(['#d08a5c', '#93b57a', '#7fa0c6', '#d6a24a'], 0), ck=ic('check', 12),
                           jp=jsonpanel(JSON_CARD, 'card', chip('ok', 'valid JSON, 8 fields', 'reviewed')))
    lib.page('IA12a_card_editor', 'Card editor', body, vid=False, bar=False, banner=editor_head('Beat 4', 'Title card'))


def diagram_editor():
    nodes = [('Spring', 'src', True), ('Valley pipe', 'low', False), ('City tank', 'city', False)]
    nl = ''.join('<div class="nl" %s><span>%s</span><b>%s</b><small class="mono">%s</small></div>' % ('aria-current="true"' if c else '', ic('node', 14), n, i) for n, i, c in nodes)
    body = '''<div class="stage c3 ed">
<div class="col rail"><div class="row"><span class="vs-cap">Elements</span><div class="sp"></div><button class="vs-btn vs-btn--secondary vs-btn--sm">%(pl)s Node</button><button class="vs-btn vs-btn--secondary vs-btn--sm">%(pl)s Link</button></div>
 <div style="margin-top:10px;display:grid;gap:4px">%(nl)s</div>
 <div class="hr"></div><div class="vs-cap" style="margin-bottom:8px;display:block">Spring</div><div style="display:grid;gap:12px">
  <div class="vs-field"><input class="vs-field__ctl" id="d1" placeholder=" " value="Spring"><label class="vs-field__label" for="d1">Label</label><i class="vs-field__line"></i></div>
  <div class="vs-select" data-vs="select" id="shp"><span class="vs-select__label">Shape</span><button class="vs-select__btn" type="button"><span class="vs-select__val"></span><span class="vs-select__chev" data-vs-icon="chevron"></span></button><div class="vs-list"><div role="option" data-selected>Tank</div><div role="option">Pipe</div><div role="option">Box</div><div role="option">Arch</div></div></div>
  <div class="row"><label class="mute" style="width:70px">Position</label><span class="mono faint">x 8 &nbsp; y 18</span></div>
  <div class="row"><label class="mute" style="width:70px">Appears</label><div class="vs-stepper" data-vs="stepper"><button class="vs-stepper__b" data-dir="-1" aria-label="Decrease"><span data-vs-icon="minus" data-size="14"></span></button><input type="number" value="1" min="1" max="9" aria-label="Order"><button class="vs-stepper__b" data-dir="1" aria-label="Increase"><span data-vs-icon="plus" data-size="14"></span></button></div><span class="faint">step</span></div>
  <label class="vs-switch"><input type="checkbox" role="switch" checked><span class="vs-switch__track"><i></i></span>Animate water level</label></div></div>
<div class="col cv"><div class="row" style="margin-bottom:10px"><span class="vs-cap">Live preview &middot; diagram</span><div class="sp"></div><div class="vs-seg" data-vs="seg" role="radiogroup" aria-label="Style" style="--vs-seg-min:84px"><i class="vs-seg__thumb"></i><button class="vs-seg__opt" role="radio" aria-checked="true">Engraved</button><button class="vs-seg__opt" role="radio" aria-checked="false">Blueprint</button></div>
  <button class="vs-btn vs-btn--secondary vs-btn--sm">%(pl)s Replay reveal</button></div>
 <div class="frame dg"><svg viewBox="0 0 160 90" width="100%%" height="100%%" fill="none" stroke="#cfc8ba" stroke-width=".7" stroke-linecap="round" stroke-linejoin="round">
  <path d="M0 78c20-8 30-24 46-10s24 4 40-6 48-30 74-34V90H0z" fill="#26231f" stroke="none"/>
  <path d="M0 78c20-8 30-24 46-10s24 4 40-6 48-30 74-34" stroke="#6f685c"/>
  <g class="dr1"><rect x="8" y="12" width="26" height="14" rx="1.5" stroke="#d08a5c"/><path d="M10 20h22" stroke="#d08a5c" stroke-dasharray="1.5 1.2"/><text x="21" y="9" fill="#cfc8ba" stroke="none" font-size="4" text-anchor="middle" font-family="Georgia,serif">Spring</text></g>
  <path class="dr2" d="M34 22h8c4 0 6 2 8 8l8 34c1 4 3 5 6 5h12c3 0 5-1 6-5l8-34c2-6 4-8 8-8h24" stroke="#cfc8ba" stroke-width="3.2"/><path class="dr2" d="M34 22h8c4 0 6 2 8 8l8 34c1 4 3 5 6 5h12c3 0 5-1 6-5l8-34c2-6 4-8 8-8h24" stroke="#1c1b19" stroke-width="1.6"/>
  <g class="dr3"><rect x="122" y="14" width="30" height="16" rx="1.5" stroke="#d08a5c"/><path d="M124 22h26" stroke="#d08a5c" stroke-dasharray="1.5 1.2"/><text x="137" y="11" fill="#cfc8ba" stroke="none" font-size="4" text-anchor="middle" font-family="Georgia,serif">City tank</text></g>
  <path d="M8 22H152" stroke="#d08a5c" stroke-width=".4" stroke-dasharray="2 2" opacity=".7"/><text x="80" y="20" fill="#d08a5c" stroke="none" font-size="3.200" text-anchor="middle" font-family="monospace">same level</text>
  <g stroke="#d08a5c" stroke-width=".8"><rect x="5" y="9" width="3" height="3" fill="#171614"/><rect x="34" y="9" width="3" height="3" fill="#171614"/><rect x="5" y="26" width="3" height="3" fill="#171614"/><rect x="34" y="26" width="3" height="3" fill="#171614"/></g>
  <text x="80" y="86" fill="#948e82" stroke="none" font-size="3.500" text-anchor="middle" font-family="Georgia,serif">An inverted siphon: water finds its level</text></svg></div>
 <div class="row faint" style="margin-top:12px;font-size:12px;gap:18px"><span>3 nodes, 2 links, reveal in 3 steps</span><span class="chip-x" style="color:var(--vs-ok);border-color:rgba(147,181,122,.4)">%(ck)s Matches the Engraved sepia look</span></div>
 <div class="vs-cap" style="margin:24px 0 8px;display:block">Reveal order</div><div class="strip rev"><div><span class="mono">1</span><b>Spring tank</b></div><div><span class="mono">2</span><b>Pipe fills</b></div><div><span class="mono">3</span><b>City tank</b></div></div></div>
%(jp)s</div>''' % dict(pl=ic('plus', 12), nl=nl, ck=ic('check', 12), jp=jsonpanel(JSON_DIAG, 'diagram', chip('ok', 'valid JSON, 3 nodes', 'reviewed')))
    lib.page('IA12b_diagram_editor', 'Diagram editor', body, vid=False, bar=False, banner=editor_head('Beat 2', 'Diagram').replace('Beat 4', 'Beat 2'))


def voices():
    vs = [('Narrator v2', 'Default', 'Recorded 12 Nov &middot; 62 min of samples', 'ok', 4, True), ('Narrator v1', '', 'Older take of the same voice &middot; 31 min', 'ok', 1, False), ('Soft documentary', '', 'Imported 28 Nov &middot; 9 min of samples', 'warn', 0, False)]
    wf = lambda n: ''.join('<i style="height:%dpx"></i>' % (5 + (i * 11 + n * 7) % 20) for i in range(30))
    rows = ''.join('<div class="vcard" %s><button class="pbtn" style="width:36px;height:36px" aria-label="Play sample">%s</button><div class="t"><div class="row" style="gap:8px"><b class="serif">%s</b>%s</div><small>%s</small></div><div class="wf mini">%s</div>%s<span class="mono faint" style="width:104px;text-align:right;white-space:nowrap">%s</span><button class="vs-ibtn" aria-label="More">%s</button></div>' % (
        'aria-current="true"' if cur else '', ic('play', 14), n, chip('clay', d) if d else '', s, wf(k), chip('ok' if q == 'ok' else 'warn', 'good quality' if q == 'ok' else 'a little hiss', 'reviewed' if q == 'ok' else 'warn'), ('used in %d' % u) if u else 'not used yet', ic('dots'))
        for k, (n, d, s, q, u, cur) in enumerate(vs))
    body = '''<div class="stage c2r">
<div class="col"><div class="read" style="max-width:940px"><div class="row" style="align-items:flex-end;margin-bottom:16px"><div><div class="vs-cap">Global &middot; every video can use these</div><h1 class="h1">Voices</h1></div><div class="sp"></div>
  <button class="vs-btn vs-btn--secondary">%(up)s Import audio</button><button class="vs-btn vs-btn--secondary">%(rec)s Record</button><button class="vs-btn vs-btn--primary">%(pl)s Make a new voice</button></div>
 <div class="dzone">%(up)s <span>Drop audio files here to make a voice from them (wav, mp3, m4a, 30 s or more of clean speech)</span></div>
 <div class="vs-cap" style="margin:22px 0 8px;display:block">Your voices &middot; 3</div><div class="vlist2">%(rows)s</div>
 <div class="vs-cap" style="margin:26px 0 8px;display:block">For a good voice</div><div class="tips"><div><b>Quiet room</b><small>Soft furnishings, fridge off, windows shut.</small></div><div><b>60 to 90 seconds</b><small>Read steadily. More is not better after 3 minutes.</small></div><div><b>One mic distance</b><small>A fist from the mic, same spot each take.</small></div></div></div></div>
<div class="col side"><div class="row"><span class="vs-cap">Narrator v2</span><div class="sp"></div>%(c)s</div>
 <div class="panel" style="margin-top:10px"><div class="row"><button class="pbtn" aria-label="Play">%(play)s</button><div class="wf" style="flex:1">%(wf)s</div><span class="mono mute">0:12</span></div></div>
 <div class="vs-field" style="margin-top:16px"><textarea class="vs-field__ctl" id="try" placeholder=" " style="min-height:84px">The water came down out of the hills, a little at a time.</textarea><label class="vs-field__label" for="try">Try a sentence</label><i class="vs-field__line"></i></div>
 <div class="row" style="margin-top:8px"><button class="vs-btn vs-btn--secondary vs-btn--sm">Make sample</button><span class="faint mono" style="font-size:12px">~3 s</span></div>
 <dl class="kv" style="margin-top:20px"><dt>Source</dt><dd>Own recording</dd><dt>Samples</dt><dd class="mono">62 min</dd><dt>Rights</dt><dd>Own voice</dd><dt>Used in</dt><dd>4 videos</dd></dl>
 <div class="hr"></div><div class="row" style="gap:8px"><button class="vs-btn vs-btn--secondary" style="flex:1">Rename</button><button class="vs-btn vs-btn--secondary" style="flex:1">Set as default</button><button class="vs-btn vs-btn--ghost" aria-label="Delete">%(tr)s</button></div></div></div>''' % dict(
        up=ic('upload', 14), rec=ic('rec', 14), pl=ic('plus', 14), rows=rows, c=chip('clay', 'Default'), play=ic('play', 16), wf=wf(0), tr=ic('trash', 15))
    lib.page('IA13a_voices', 'Voices', body, g='voices', vid=False, gfrom='home')


def styles():
    looks = [('Engraved sepia', ['#2b261f', '#3a3228', '#d9d3c8', '#d08a5c'], 'arch', 'Used in 3 videos', True), ('Blueprint white', ['#12202e', '#1d3550', '#d8e4f0', '#7fa0c6'], 'diag', 'Used in 1 video', False),
             ('Woodcut black', ['#12110f', '#2a2723', '#ebe6dd', '#aea89b'], 'road', 'Not used yet', False), ('Parchment', ['#3b342b', '#5b4f3f', '#f0e4cc', '#d6a24a'], 'sky', 'Used in 2 videos', False)]
    cards = ''.join('<article class="look" %s><div class="frame" style="border-radius:0;border:0;border-bottom:1px solid var(--vs-line)">%s</div><div class="lb"><div class="row"><b class="serif" style="font-size:16px">%s</b><div class="sp"></div>%s</div><div class="sws">%s</div><small class="faint">%s</small></div></article>' % (
        'aria-current="true"' if cur else '', ('<div class="art a-look" style="--bg:%s;--p:%s;--t:%s;--c:%s"><b class="serif">Aa</b></div>' % tuple(c)), n, chip('clay', 'Default') if cur else '', ''.join('<i style="background:%s"></i>' % x for x in c), u) for n, c, a, u, cur in looks)
    body = '''<div class="stage c2r">
<div class="col"><div class="read" style="max-width:980px"><div class="row" style="align-items:flex-end"><div><div class="vs-cap">Global &middot; presets you reuse</div><h1 class="h1">Styles</h1></div><div class="sp"></div><button class="vs-btn vs-btn--primary">%(pl)s New channel look</button></div>
 <div class="ptabs" role="tablist" aria-label="Style kinds"><a href="#" role="tab" aria-selected="false">Subtitle styles<span class="mono">6</span></a><a href="#" role="tab" aria-selected="true">Channel looks<span class="mono">4</span></a><a href="#" role="tab" aria-selected="false">Card and diagram styles<span class="mono">7</span></a><i class="ind" data-pad="0"></i></div>
 <p class="lead" style="margin-top:16px">A channel look is picked first for each video. Its words and colours are added to every image prompt you copy, and to cards and diagrams.</p>
 <div class="lgrid">%(cards)s</div></div></div>
<div class="col side"><div class="row"><span class="vs-cap">Engraved sepia</span><div class="sp"></div><button class="vs-btn vs-btn--ghost vs-btn--sm">%(ed)s Edit</button></div>
 <div class="vs-cap" style="margin:16px 0 6px;display:block;color:var(--vs-mute)">Prompt prefix (visible)</div>
 <div class="pbox" style="font-size:12.5px">Monochrome engraving, warm sepia paper, fine hatching, no text, no modern objects, 16:9.</div>
 <div class="vs-cap" style="margin:16px 0 6px;display:block;color:var(--vs-mute)">Hidden AI instructions</div>
 <div class="pbox faint" style="font-size:12.5px;display:flex;gap:8px;align-items:center">%(lk)s <span>4 lines for the image AI. Open in Edit to read them.</span></div>
 <div class="vs-cap" style="margin:16px 0 6px;display:block;color:var(--vs-mute)">Also sets</div>
 <div class="rows"><div class="ck">Palette <span class="sws" style="margin-left:auto"><i style="background:#2b261f"></i><i style="background:#3a3228"></i><i style="background:#d9d3c8"></i><i style="background:#d08a5c"></i></span></div><div class="ck">Card font <span class="faint" style="margin-left:auto">Serif</span></div><div class="ck">Default subtitles <span class="faint" style="margin-left:auto">Warm serif</span></div></div>
 <div class="hr"></div><div class="row" style="gap:8px"><button class="vs-btn vs-btn--secondary" style="flex:1">Duplicate</button><button class="vs-btn vs-btn--ghost" aria-label="Delete">%(tr)s</button></div></div></div>''' % dict(pl=ic('plus', 14), cards=cards, ed=ic('edit', 13), lk=ic('lock', 14), tr=ic('trash', 15))
    lib.page('IA13b_styles', 'Styles', body, g='styles', vid=False, gfrom='voices')


def build():
    login(); card_editor(); diagram_editor(); voices(); styles()
