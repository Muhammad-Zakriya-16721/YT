from lib3 import *
from pages1 import SH, D, C, W, L
BEATS = [('arch', 'ok', 'Aerial view of the Pont du Gard, three tiers of arches.', '0:00', 'photo'), ('diag', 'ok', 'Gradient diagram: one part in four hundred.', '0:07', 'diagram'),
         ('hatch', 'need', "A chorobates, the surveyor's water table.", '0:15', 'photo'), ('card', 'ok', 'Title card: The Inverted Siphon.', '0:22', 'card'),
         ('hatch', 'need', 'Lead pipe from Pompeii, close up.', '0:31', 'video'), ('arch2', 'ok', 'The Aqua Claudia arches crossing the plain.', '0:38', 'photo'),
         ('dome', 'blocked', 'Legend of the Vestal flood, an imagined scene.', '0:46', 'ai image'), ('hatch', 'need', 'Water level animation, source to city.', '0:54', 'gif'),
         ('road', 'ok', 'A Roman road beside the channel.', '1:02', 'photo')]
def scenes(name='V3_05_scenes', pops='', sw_open=False, plus_open=False, sel_i=2):
    rows = ''
    for i, (a, st, tx, at, ty) in enumerate(BEATS):
        g = {'ok': '<span style="color:var(--vs-ok)">%s</span>' % ic('reviewed', 14), 'need': '<span style="color:var(--vs-warn)">%s</span>' % ic('needs', 14), 'blocked': '<span style="color:var(--vs-bad)">%s</span>' % ic('blocked', 14)}[st]
        rows += '<div class="bl"%s><span class="n">%d</span><div class="thumb" style="width:52px;height:30px">%s</div><span class="tx">%s</span><span class="st" title="%s">%s</span></div>' % (
            ' data-cur' if i == sel_i else '', i + 1, art(a), tx, {'ok': 'ready', 'need': 'needs media', 'blocked': 'blocked'}[st], g)
    ticks = ''.join('<i class="%s"></i>' % c for c in 'd d w d w d b w d d d d d w'.split()).replace('class="b"', 'class="w"')
    body = '''<div class="stage sc3" style="grid-template-columns:340px minmax(0,1fr) 400px"><div class="col rail" style="padding:14px 10px"><div class="row" style="padding:0 6px"><span class="vs-cap">Beats</span><div class="sp"></div><span class="mono"><b style="font-size:20px;font-weight:500">9</b><span class="faint"> / 14 have media</span></span></div>
<div class="tl3" style="margin:8px 6px 10px">%(ticks)s</div>
<div style="display:flex;gap:6px;flex-wrap:wrap;padding:0 6px 8px"><button class="ch" data-on>All <b>14</b></button><button class="ch">Need media <b>5</b></button><button class="ch">Blocked <b>1</b></button><button class="ch">Cards <b>3</b></button></div>
<button class="vs-btn vs-btn--secondary vs-btn--sm" style="margin:0 6px 8px;width:calc(100%% - 12px)">%(ar)s Next beat that needs media <kbd>J</kbd></button><div>%(rows)s</div></div>
<div class="col"><div class="row" style="align-items:flex-end;margin-bottom:12px"><div><div class="vs-cap">Step 4 of 8 &middot; beat 3 of 14 &middot; 0:15</div><h1 class="h1" style="margin:2px 0">A chorobates, the surveyor&rsquo;s water table.</h1></div><div class="sp"></div><button class="mini">%(ed)s Edit beat text</button></div>
<div class="row" style="gap:6px;margin-bottom:10px;flex-wrap:wrap"><span class="vs-cap" style="margin-right:4px">All beats at once</span><button class="vs-btn vs-btn--secondary vs-btn--sm">%(sp)s Search media for 5 missing</button><button class="vs-btn vs-btn--secondary vs-btn--sm">%(cp)s Copy prompts for 5 missing</button><button class="vs-btn vs-btn--secondary vs-btn--sm">%(up)s Upload many, auto-assign&hellip;</button><button class="vs-btn vs-btn--secondary vs-btn--sm">%(bx)s Make 3 cards &amp; diagrams</button></div>
<div class="dz2" style="height:clamp(200px,34vh,360px)"><div><div style="width:44px;height:44px;border-radius:50%%;border:1px solid var(--vs-line3);display:grid;place-items:center;margin:0 auto 10px">%(up2)s</div><b style="font-weight:500;color:var(--vs-text)">Drop a picture, clip or GIF here</b><div style="font-size:12px;margin-top:4px">or paste from the clipboard <kbd>Ctrl V</kbd> &middot; or choose a file</div></div></div>
<div class="row" style="margin-top:12px;gap:8px;flex-wrap:wrap"><button class="vs-btn vs-btn--secondary">%(up)s Choose file</button><button class="vs-btn vs-btn--secondary">%(se)s Search again</button><button class="vs-btn vs-btn--secondary">%(sp)s Prompt builder %(ar2)s</button><button class="vs-btn vs-btn--secondary">Make a card</button><button class="vs-btn vs-btn--secondary">Make a diagram</button><button class="vs-btn vs-btn--secondary">%(gf)s Make a GIF</button></div>
%(cand)s%(c1)s<div class="grid2" style="max-width:640px"><div>%(tag)s</div><div>%(ai)s</div></div></div>
<div class="col side" style="padding:18px 20px"><div class="row"><span class="vs-cap">Prompt for your image AI</span><div class="sp"></div><button class="mini adv2">%(sl)s Beat settings</button></div>
<div class="row" style="margin:10px 0 8px;gap:8px">%(tool)s</div>
<div class="pbox2">A chorobates, a long Roman levelling table with a water-filled groove, on a hillside survey; engraved sepia look, fine cross-hatching, no text, no people looking at camera, 16:9.<br><span class="hid">+ look block &middot; + tool rules &middot; hidden, copied with it</span></div>
<div class="row" style="margin-top:10px;gap:8px"><button class="vs-btn vs-btn--primary" style="flex:1">%(cp)s Copy prompt <kbd style="border-color:rgba(28,18,11,.35);color:rgba(28,18,11,.7)">C</kbd></button><button class="vs-btn vs-btn--secondary">%(sl)s Variants</button></div>
<p class="faint" style="font-size:12px;margin:8px 0 0">The look &ldquo;Engraved sepia&rdquo; and the hidden instructions are added for you. Nothing to read, nothing to edit unless you want to.</p>
%(c2)s<textarea class="pbox2" style="width:100%%;min-height:84px;resize:vertical;font-family:var(--vs-mono)" placeholder="Paste the prompt or JSON another AI wrote for this beat"></textarea>
<div class="row" style="margin-top:8px"><button class="vs-btn vs-btn--secondary vs-btn--sm">Use as this beat&rsquo;s prompt</button><span class="faint" style="font-size:12px">Per-beat override. Checked before saving.</span></div>
<div class="line"></div><dl class="kv"><dt>Source</dt><dd class="faint">no media yet</dd><dt>Licence</dt><dd class="faint">&mdash;</dd><dt>On screen</dt><dd>No tag</dd></dl></div></div>''' % dict(
        ticks=ticks, rows=rows, ar=ic('arrR', 13), ed=ic('edit', 14), sp=ic('sparkle', 13), cp=ic('copy', 13), up=ic('upload', 13), bx=ic('box', 13), up2=ic('upload', 20), se=ic('search', 13), ar2=ic('arrR', 12), gf=ic('gif', 13),
        c1=cap('This beat', 18, 8), cand=cap('Search candidates for this beat (licence-safe)', 16, 6) + '<div class="grid3" style="max-width:none;grid-template-columns:repeat(auto-fill,minmax(170px,1fr))">' + ''.join('<div><div class="ph">%s</div><div class="row" style="margin-top:4px"><span class="faint" style="font-size:11.5px">%s</span><div class="sp"></div><button class="mini">Use</button></div></div>' % (art(a), l) for a, l in [('arch2', 'Wikimedia \u00b7 CC0'), ('road', 'Cleveland \u00b7 CC0'), ('dome', 'Wikimedia \u00b7 PD'), ('arch', 'Wikimedia \u00b7 CC-BY')]) + '</div>',
        tag=sel('tag', 'On-screen tag', ['None', 'AI-made image', 'Legend, not proven', 'Disputed claim', 'Reconstruction']) + '<div class="faint" style="font-size:12px;margin-top:4px">A small label drawn on the picture. Needed for imagined or disputed scenes. %s</div>' % tip('Shown to viewers on top of the picture, for example &ldquo;AI-made image&rdquo;'),
        ai=sel('aib', 'Picture type', ['Real photo or drawing', 'AI-made, realistic', 'AI-made, stylised']) + '<div class="faint" style="font-size:12px;margin-top:4px">Realistic AI needs the label before Review.</div>',
        sl=ic('sliders', 14), c2=cap('Paste a prompt another AI wrote', 20, 6),
        tool=seg(['Image AI', 'Video AI', 'Search'], 0, 'Tool', 80))
    foot = footer('9 of 14 beats have media. 3 cards and diagrams are made.', '5 beats need media, 1 needs an AI label.', 'blocked', nxt='Subtitles', why='Next unlocks when every beat has media', combo='Search media for the 5 missing')
    page(name, 'Scenes', body, states=[D, D, W, L, L, L, L], cur='Scenes', sfrom='Voice', gfrom='home', foot=foot, pops=pops, sw_open=sw_open, plus_open=plus_open, counts={'Voice': '12/12', 'Scenes': '9/14'})

def prompt_builder():
    body = '''<div class="stage" style="grid-template-columns:minmax(0,1fr) 440px"><div class="col"><div class="read" style="max-width:1000px;margin:0">
<div class="vs-cap">Scenes &middot; prompt builder</div><h1 class="h1">Prompts for your picture and video AI</h1>
<p class="lead">The look comes from the Look step. This page only controls how each tool&rsquo;s prompt is built. Hidden instructions are added for you and copied with every prompt.</p>
<div class="panel row" style="gap:14px;max-width:760px"><div class="thumb" style="width:84px;height:48px">%(lk)s</div><div class="flex1"><div class="vs-cap">Look for this video</div><b style="font-weight:500;font-size:15px">Engraved sepia</b><div class="faint" style="font-size:12px">fine cross-hatching, umber and cream, low grain</div></div><button class="vs-btn vs-btn--secondary vs-btn--sm">Change in Look step %(ar)s</button></div>
%(c1)s<table class="tbl"><tr><th>Tool</th><th>Template</th><th>Hidden preamble</th><th>Output</th></tr>
<tr><td><b style="font-weight:500">Image AI</b></td><td>look + subject + framing, no text in image</td><td><span class="tag">hidden</span> aspect, no logos, safe-area</td><td>one still per beat</td></tr>
<tr><td><b style="font-weight:500">Video AI</b></td><td>look + subject + 5 s camera move</td><td><span class="tag">hidden</span> motion, loop, no cuts</td><td>5 s clip</td></tr>
<tr><td><b style="font-weight:500">Search</b></td><td>keywords from the beat, licence filter</td><td><span class="tag">hidden</span> CC0 / PD / CC-BY only</td><td>candidates</td></tr></table>
%(c2)s<div class="row" style="gap:8px;flex-wrap:wrap"><button class="vs-btn vs-btn--primary">%(cp)s Copy all 5 missing prompts, numbered</button><button class="vs-btn vs-btn--secondary">%(cp)s Copy the AI task brief for a chat AI</button><button class="vs-btn vs-btn--secondary">%(br)s Paste prompts from another AI</button></div>
<p class="faint" style="font-size:12px;margin-top:8px">Pasted JSON is checked: one entry per beat, no beat missing, length limit, tool named. Errors point at the beat.</p></div></div>
<div class="col side"><div class="vs-cap">What is copied for beat 3 (preview)</div><div class="pbox2" style="margin-top:10px"><span class="hid">[hidden preamble]</span><br>You are making one still for a documentary. Output exactly one image, 16:9, no text, no watermark.<br><br><span class="hid">[look: Engraved sepia]</span><br>Fine cross-hatching, sepia on cream, limited palette #3a3228 #d9c8a8&hellip;<br><br><b style="font-weight:500">[beat]</b><br>A chorobates, a long Roman levelling table with a water groove on a hillside survey.</div>
<p class="faint" style="font-size:12px">This preview is for checking only. In Scenes the copy button gives the whole thing.</p><div class="line"></div><button class="mini adv2">%(sl)s Edit templates and preambles (inspector)</button></div></div>''' % dict(
        lk=lookart_stub(), ar=ic('arrR', 12), c1=cap('Per-tool templates', 24, 6), c2=cap('Copy and paste', 24, 8), cp=ic('copy', 14), br=ic('braces', 14), sl=ic('sliders', 14))
    page('V3_16_prompt_builder', 'Prompt builder', body, states=[D, D, W, L, L, L, L], cur='Scenes', gfrom='home', counts={'Scenes': '9/14'}, foot=footer('Look: Engraved sepia', '5 prompts not yet copied (optional).', 'ready', nxt='Back to Scenes', label='Back to Scenes', back=False))

def lookart_stub():
    return '<div class="art a-look" style="--p:#3a3228;--bg:#d9c8a8;--t:#2a241c;--c:#b5895b"><b></b></div>'

def build():
    scenes(); prompt_builder()
    # switcher/plus over scenes
    import pages1
    sw = open(os.path.join(OUT, 'V3_09a_switcher.html')).read()
