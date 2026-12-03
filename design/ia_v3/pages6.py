from lib3 import *
from pages1 import D, C, W, L
from pages4 import inspector, f, num, rng
ST8 = [D, D, C, L, L, L, L, L]

def lookart(p, bg, t, c, label='Aa'):
    return '<div class="art a-look" style="--p:%s;--bg:%s;--t:%s;--c:%s"><b>%s</b></div>' % (p, bg, t, c, label)

LOOKS = [('Engraved sepia', ('#3a3228', '#d9c8a8', '#2a241c', '#b5895b'), 'Chosen &middot; used in 2 videos', True), ('Marble daylight', ('#8f98a6', '#e4e0d6', '#3a4150', '#c7a24a'), 'Used in 1 video', False),
         ('Blueprint', ('#1d3a5f', '#0f2540', '#dbe7f5', '#8fb6e8'), 'Diagrams', False), ('Torchlight night', ('#2a1d16', '#0d0a08', '#f0d3a0', '#d9803a'), 'Saved 28 Nov', False)]

def look_page(name='V3_21_look', pops='', hover=False):
    lk = ''.join('<div class="bl" style="padding:8px"%s><div class="thumb" style="width:64px;height:40px">%s</div><div class="flex1" style="min-width:0"><div style="font-weight:500">%s</div><div class="faint" style="font-size:11.5px">%s</div></div>%s</div>' % (
        ' data-cur' if on else '', lookart(*c), n, d, ('<span style="color:var(--vs-clay2)">%s</span>' % ic('check', 15)) if on else '') for n, c, d, on in LOOKS)
    tiles = ''.join('<div><div class="ph">%s</div><div class="faint" style="font-size:11.5px;margin-top:4px">%s</div></div>' % (lookart('#3a3228', '#d9c8a8', '#2a241c', '#b5895b', a), b) for a, b in [('', 'Beat 1 &middot; arches'), ('', 'Beat 6 &middot; Aqua Claudia'), ('Card', 'Title card')])
    pal = ''.join('<span class="sw3"><i style="background:%s"></i>%s</span>' % (c, n) for c, n in [('#3a3228', 'umber'), ('#d9c8a8', 'cream'), ('#b5895b', 'ochre'), ('#2a241c', 'ink'), ('#8a6f4d', 'bistre')])
    avoid = ''.join('<span class="chip-x">%s %s</span>' % (t, ic('close', 10)) for t in ['text in the image', 'logos', 'modern objects', 'people looking at camera'])
    body = '''<div class="stage" style="grid-template-columns:320px minmax(0,1fr) 400px"><div class="col rail" style="padding:14px 10px"><div class="row" style="padding:0 6px 8px"><span class="vs-cap">Saved looks</span><div class="sp"></div><a href="#" class="mini">Manage in Styles</a></div>%(lk)s
<div class="stack" style="margin:12px 6px;gap:6px"><button class="vs-btn vs-btn--secondary vs-btn--sm">%(sp)s AI proposes 3 for this script <span class="faint">(optional)</span></button><button class="vs-btn vs-btn--secondary vs-btn--sm">%(pl)s New look</button><button class="vs-btn vs-btn--ghost vs-btn--sm">%(br)s Paste a look as JSON</button></div>
<div class="faint" style="font-size:12px;margin:0 6px">Proposals use the script&rsquo;s topic and era. They are suggestions; nothing is generated until you choose one.</div></div>
<div class="col"><div class="row" style="align-items:flex-end"><div><div class="vs-cap">Step 3 of 8 &middot; picture style for this video</div><h1 class="h1" style="margin:2px 0">Look: Engraved sepia</h1></div><div class="sp"></div><button class="mini">%(ex)s Test on beat 3</button><button class="mini adv2">%(sl)s All look settings</button></div>
<p class="lead">The look is written into every picture and video prompt, together with hidden instructions the AI tool needs. Choose it once here; Scenes only uses it. Changing it later marks AI prompts as stale.</p>
<div class="grid3" style="max-width:900px">%(tiles)s</div>
<div class="panel" style="max-width:900px;margin-top:16px"><div class="grid2"><div>%(nm)s</div><div>%(med)s</div></div>
%(c1)s<div class="row" style="gap:6px;flex-wrap:wrap">%(pal)s<button class="mini">%(pl)s Colour</button></div>
<div class="grid3" style="margin-top:14px"><div><div class="vs-cap" style="margin-bottom:6px">Lighting</div>%(li)s</div><div><div class="vs-cap" style="margin-bottom:6px">Grain</div>%(gr)s</div><div><div class="vs-cap" style="margin-bottom:6px">Detail</div>%(de)s</div></div>
%(c2)s<div class="row" style="gap:6px;flex-wrap:wrap">%(av)s<button class="mini">%(pl)s Add</button></div></div>
<div class="max" style="max-width:900px">%(c3)s<div class="chain"><div class="hid"><b>%(lk2)s Hidden preamble</b>tool rules, aspect, safety</div><div><b>Look block</b>this page, as text</div><div class="hid"><b>%(lk2)s Tool template</b>image / video / search</div><div><b>Beat text</b>from Scenes</div></div>
<div class="faint" style="font-size:12px;margin-top:6px">Hatched parts are hidden in the app. They are always copied with the prompt. Open all look settings to read or edit them.</div></div></div>
<div class="col side"><div class="vs-cap">Paste in</div><p class="mute" style="margin:6px 0 8px">Another AI wrote a look, a style description or JSON? Paste it; it is checked and turned into fields.</p><textarea class="pbox2" style="width:100%%;min-height:96px" placeholder="Paste JSON or a plain description"></textarea><div class="row" style="margin-top:8px;gap:8px"><button class="vs-btn vs-btn--secondary vs-btn--sm">Check and fill fields</button><span class="faint" style="font-size:12px">Nothing changes until it is valid.</span></div>
%(c4)s<div class="pbox2" style="font-size:12px"><span class="hid">[hidden preamble]</span><br>One still image, 16:9, no text, no watermark.<br><span class="hid">[look]</span><br>Engraved sepia: fine cross-hatching, umber and cream, low grain, no modern objects.<br><b style="font-weight:500">[beat 3]</b><br>A chorobates on a hillside survey.</div>
<div class="row" style="margin-top:8px;gap:8px"><button class="vs-btn vs-btn--secondary flex1">%(cp)s Copy this test prompt</button></div>
<div class="line"></div><div class="vs-cap">AI instructions</div><p class="mute" style="margin:6px 0 8px;font-size:12px">Copy everything another AI needs to write a look: schema, field docs, examples, your script&rsquo;s topic.</p><button class="vs-btn vs-btn--secondary" style="width:100%%">%(cp)s Copy AI instructions</button>
<div class="line"></div><div class="row"><button class="vs-btn vs-btn--secondary flex1">Save as new look</button><button class="vs-btn vs-btn--ghost flex1">Reset</button></div></div></div>''' % dict(
        lk=lk, sp=ic('sparkle', 13), pl=ic('plus', 13), br=ic('braces', 13), ex=ic('image', 13), sl=ic('sliders', 14), tiles=tiles, nm=fld('ln', 'Name', 'Engraved sepia'), med='<div class="vs-cap" style="margin-bottom:6px">Medium</div>' + sel('md', '', ['Engraving / etching', 'Oil painting', 'Photograph', 'Watercolour', 'Line diagram']),
        c1=cap('Palette', 14, 6), pal=pal, li=seg(['Soft', 'Dramatic'], 0, 'Lighting', 70, True), gr=seg(['None', 'Low', 'High'], 1, 'Grain', 50, True), de=seg(['Low', 'Mid', 'High'], 2, 'Detail', 50, True), c2=cap('Avoid', 14, 6), av=avoid,
        c3=cap('What every prompt contains', 18, 6), lk2=ic('lock', 12), c4=cap('Test prompt for beat 3', 22, 6), cp=ic('copy', 13))
    foot = footer('Look chosen: Engraved sepia. 3 picture tools ready.', 'Nothing. Scenes will use it for every prompt.', 'ready', nxt='Scenes', back=True, combo='Test look on 3 beats')
    page(name, 'Look', body, states=ST8, cur='Look', sfrom='Voice', gfrom='home', foot=foot, pops=pops, counts={'Voice': '12/12', 'Look': '✓'})

def look_inspector():
    pre = lambda n, t: '<div class="fld"><div class="fh"><b>%s</b><span class="tag">%s hidden</span><code>preambles.%s</code></div><div class="code x" style="white-space:pre-wrap;min-height:80px">%s</div><p class="doc">Copied with every prompt for this tool. Variables: <i>{look}</i> <i>{beat}</i> <i>{aspect}</i>. Not shown in Scenes.</p></div>' % (n, ic('lock', 11), n.lower().split()[0], t)
    body = ''.join([f('Medium', 'medium', sel('md2', '', ['Engraving / etching', 'Oil painting', 'Photograph']), 'The kind of picture. <i>Drives the first sentence of the look block.</i>'),
        f('Grain', 'grain', seg(['None', 'Low', 'High'], 1, 'Grain', 50, True), 'Film grain amount. <i>Low is safe; High can fight with subtitles.</i>', True),
        f('Palette', 'palette', '<div class="row" style="gap:6px;flex-wrap:wrap"><span class="tag">#3a3228</span><span class="tag">#d9c8a8</span><span class="tag">#b5895b</span><button class="mini">%s Add</button></div>' % ic('plus', 13), '3 to 6 hex colours. <i>Listed in the prompt so the AI keeps to them.</i>'),
        f('Avoid', 'avoid', '<div class="row" style="gap:6px;flex-wrap:wrap"><span class="tag">text in image</span><span class="tag">logos</span><span class="tag">modern objects</span></div>', 'Things the picture must not contain. <i>Added as a clear sentence; checked in Review for legibility.</i>'),
        pre('Image AI preamble', 'One still image, {aspect}, no text, no watermark.\n{look}\nSubject: {beat}'), pre('Video AI preamble', 'One 5 second clip, {aspect}, slow camera move, no cuts.\n{look}\nSubject: {beat}')])
    pops = inspector('Look', 'Look &middot; Engraved sepia', 'Form', body, chg=2)
    look_page('V3_21b_inspector_look', pops=pops)

def docs_tab():
    rows = [('speed', 'number', '0.7 - 1.4', '1.00', 'How fast the voice speaks.', 'Solemn passage: 0.92'), ('cfg_value', 'number', '1.0 - 3.5', '2.0', 'How strongly the clip follows the sample voice.', 'Stiff voice: lower to 1.6'),
            ('steps', 'int', '4 - 30', '10', 'Quality passes; about twice as slow at 20.', 'Final clip: 20'), ('pause_after_s', 'number', '0 - 3', '0.6', 'Silence at the end of each clip.', 'Dramatic: 1.2'), ('seed', 'int', '0 - 99999', 'random', 'Same seed and text give the same clip.', 'Lock for one delivery')]
    tr = ''.join('<tr><td class="mono" style="color:var(--vs-clay2)">%s</td><td class="mono mute">%s</td><td class="mono">%s</td><td class="mono">%s</td><td>%s</td><td class="faint">%s</td></tr>' % r for r in rows)
    body = '<div class="row" style="margin-bottom:10px">%s<div class="vs-field" style="width:240px"><input class="vs-field__ctl" placeholder=" " id="ds" style="height:36px;padding:9px 12px 0"><label class="vs-field__label" for="ds" style="top:8px">Search fields</label><i class="vs-field__line"></i></div><div class="sp"></div><button class="mini">%s Copy docs as text</button></div><table class="tbl"><tr><th>Field</th><th>Type</th><th>Range</th><th>Default</th><th>What it does</th><th>Example</th></tr>%s</table>' % ('', ic('copy', 13), tr)
    body += '<div class="vs-cap" style="margin:20px 0 8px">Recipes</div><div class="rows"><div class="qrow"><b style="font-weight:500">Solemn narration</b><span class="mute">speed 0.92 &middot; pause 1.0</span><button class="mini" style="margin-left:auto">Apply as preset</button></div><div class="qrow"><b style="font-weight:500">Fast and punchy</b><span class="mute">speed 1.12 &middot; pause 0.3</span><button class="mini" style="margin-left:auto">Apply as preset</button></div></div><div class="faint" style="font-size:12px;margin-top:10px">Generated from the same schema as the form, the JSON checks and the AI instructions, so they cannot disagree.</div>'
    from pages1 import voice_step
    pops = inspector('Voice settings', 'Voice &middot; Narrator v2', 'Docs', body, chg=3)
    voice_step('V3_17b_inspector_docs', pops=pops)

def library():
    kinds = [('Pictures', 96, True), ('Clips', 21, False), ('GIFs', 8, False), ('Cards', 11, False), ('Diagrams', 6, False)]
    ch = ''.join('<button class="ch"%s>%s <b>%d</b></button>' % (' data-on' if o else '', n, c) for n, c, o in kinds)
    items = [('arch', 'Pont du Gard, three tiers', 'Wikimedia &middot; CC0', 'Used in 2'), ('arch2', 'Aqua Claudia arches', 'Wikimedia &middot; PD', 'Used in 1'), ('dome', 'Pantheon interior', 'Cleveland Museum &middot; CC0', 'Used in 1'), ('road', 'Roman road section', 'Cleveland Museum &middot; CC0', 'Used in 1'), ('sky', 'Byzantine harbour', 'Own &middot; AI stylised', 'Used in 0'), ('hatch', 'Chorobates sketch', 'Own', 'Used in 0')]
    tl = ''.join('<div class="vr" style="padding:8px 10px"><div class="thumb" style="width:84px;height:48px">%s</div><div class="t"><b style="font-size:14px">%s</b><small>%s</small></div><span class="chip-x">%s</span><button class="vs-btn vs-btn--ghost vs-btn--sm">Use in a beat</button><button class="vs-ibtn" aria-label="More">%s</button></div>' % (art(a), n, s, u, ic('dots')) for a, n, s, u in items)
    body = '''<div class="stage c2r"><div class="col"><div class="read" style="max-width:1100px;margin:0"><div class="row" style="align-items:flex-end"><div><div class="vs-cap">Global &middot; Library</div><h1 class="h1">Library</h1></div><div class="sp"></div>%(q)s<button class="vs-btn vs-btn--primary">%(up)s Add files</button></div>
<div class="row" style="gap:6px;flex-wrap:wrap;margin:10px 0">%(ch)s<div class="sp"></div><button class="ch">Licence: all</button><button class="ch">Used in: any</button><button class="ch">Sort: newest</button></div><div>%(tl)s</div></div></div>
<div class="col side"><div class="vs-cap">Pont du Gard, three tiers</div><div class="ph" style="margin-top:10px">%(a)s</div><dl class="kv" style="margin-top:14px"><dt>Source</dt><dd>Wikimedia Commons</dd><dt>Licence</dt><dd>CC0 <span style="color:var(--vs-ok)">%(ok)s</span></dd><dt>Credit</dt><dd class="faint">none required</dd><dt>Used in</dt><dd>Aqueducts of Rome (beat 1), Roman roads (beat 4)</dd><dt>Size</dt><dd class="mono">3840 x 2160 &middot; 2.1 MB</dd></dl>
<div class="row" style="margin-top:12px;gap:8px"><button class="vs-btn vs-btn--secondary flex1">Use in a beat&hellip;</button><button class="vs-btn vs-btn--secondary">%(gf)s GIF</button></div><div style="margin-top:12px"><button class="mini adv2">%(sl)s Library settings (inspector)</button></div><p class="faint" style="font-size:12px;margin-top:10px">Deleting asks for confirmation and warns when the file is used in a video. Licence and credit travel with the file into every Package.</p></div></div>''' % dict(
        q='<div class="vs-field" style="width:240px"><input class="vs-field__ctl" placeholder=" " id="lq" style="height:36px;padding:9px 12px 0"><label class="vs-field__label" for="lq" style="top:8px">Search the library</label><i class="vs-field__line"></i></div>', up=ic('upload', 14), ch=ch, tl=tl, a=art('arch'), ok=ic('check', 14), gf=ic('gif', 13), sl=ic('sliders', 14))
    page('V3_22_library', 'Library', body, g='library', vid=False)

def settings():
    body = '''<div class="stage" style="grid-template-columns:240px minmax(0,1fr)"><div class="col rail" style="padding:14px 10px"><div class="vs-cap" style="padding:0 6px 8px">Settings</div>%s</div>
<div class="col"><div class="read" style="max-width:860px;margin:0"><h1 class="h1">Appearance and motion</h1><p class="lead">Saved on Drive with your studio, so every device you open it on looks the same.</p>
<div class="rows"><div class="cl"><div class="flex1"><b style="font-weight:500">Motion</b><div class="faint" style="font-size:12px">Follows your system by default. Reduced motion removes movement and keeps essential progress.</div></div>%s</div>
<div class="cl"><div class="flex1"><b style="font-weight:500">Density</b><div class="faint" style="font-size:12px">Compact fits more rows on screen.</div></div>%s</div>
<div class="cl"><div class="flex1"><b style="font-weight:500">Script text size</b></div>%s</div>
<div class="cl"><div class="flex1">%s</div></div><div class="cl"><div class="flex1">%s</div></div><div class="cl"><div class="flex1">%s</div></div></div>
<div class="vs-cap" style="margin:24px 0 8px">Connection</div><div class="panel"><dl class="kv"><dt>Server</dt><dd>Running since 12:27 &middot; GPU T4 <span class="faint">(shown here only)</span></dd><dt>Drive</dt><dd>VoxCPM_Studio synced 14:31</dd><dt>Link</dt><dd class="faint">private; changes each time the notebook cell is run</dd></dl><div class="row" style="margin-top:10px;gap:8px"><button class="vs-btn vs-btn--secondary vs-btn--sm">Copy notebook steps</button><button class="vs-btn vs-btn--secondary vs-btn--sm">Check now</button></div></div>
<div style="margin-top:16px"><button class="mini adv2">%s All app preferences as JSON (inspector)</button></div></div></div></div>''' % (
        ''.join('<div class="bl"%s style="padding:9px 10px"><span class="tx">%s</span></div>' % (' data-cur' if i == 0 else '', n) for i, n in enumerate(['Appearance and motion', 'Notifications', 'Keyboard shortcuts', 'Connection', 'Wikimedia contact', 'Backup and export', 'About'])),
        seg(['System', 'Reduce', 'Full'], 0, 'Motion', 60), seg(['Comfortable', 'Compact'], 0, 'Density', 90), seg(['S', 'M', 'L'], 1, 'Size', 40),
        sw_('Quiet mode: only errors pop up (history still records)', False), sw_('Soft completion chime when a long job ends', False, 'Off by default; generated in the browser, no files'), sw_('Ask before leaving while a job runs', True), ic('sliders', 14))
    page('V3_23_settings', 'Settings', body, g='settings', vid=False)

def onboarding():
    body = '''<div class="stage c2r"><div class="col"><div class="read" style="max-width:860px;margin:0 auto;padding-top:30px"><div class="vs-cap">Welcome</div><h1 class="h1" style="font-size:34px">Make your first video</h1><p class="lead">Eight steps, one after another. The app tells you what is next at every step, and you can go back any time.</p>
<div class="panel" style="padding:0;margin-top:14px">%s</div><div class="row" style="margin-top:16px;gap:10px"><button class="vs-btn vs-btn--primary" style="height:40px;padding:0 20px">%s New video</button><button class="vs-btn vs-btn--secondary" style="height:40px">Try the demo script</button><div class="sp"></div><button class="vs-btn vs-btn--ghost vs-btn--sm">Dismiss this guide</button></div><div class="faint" style="font-size:12px;margin-top:10px">The demo is a short public-domain text. It creates a normal video you can delete.</div></div></div>
<div class="col side"><div class="vs-cap">Before you start</div><div class="rows" style="margin-top:8px"><div class="cl"><span style="color:var(--vs-ok)">%s</span><div><b style="font-weight:500">Server connected</b><div class="faint" style="font-size:12px">Colab session running</div></div></div><div class="cl"><span style="color:var(--vs-warn)">%s</span><div><b style="font-weight:500">No voice yet</b><div class="faint" style="font-size:12px">Record or import one in Voices (30 s or more)</div><button class="mini" style="margin-top:4px">Open Voices</button></div></div><div class="cl"><span style="color:var(--vs-faint)">%s</span><div><b style="font-weight:500">Wikimedia contact</b><div class="faint" style="font-size:12px">Needed for picture search; set in Settings</div></div></div></div></div></div>''' % (
        ''.join('<div class="cl" style="padding:12px 16px"><span class="mono faint" style="width:18px">%d</span><div class="flex1"><b style="font-weight:500">%s</b><div class="faint" style="font-size:12px">%s</div></div><span class="mono faint" style="font-size:11.5px">%s</span></div>' % (i + 1, n, d, t) for i, (n, d, t) in enumerate([
            ('Script', 'Paste the text; each paragraph gets a voice clip', '2 min'), ('Voice', 'Make and hear the clips', '10 min'), ('Look', 'Pick the picture style', '3 min'), ('Scenes', 'Add a picture, clip or card to every beat', '30 min'), ('Subtitles', 'Choose a style and check the words', '5 min'), ('Review', 'AI checks, then you check', '10 min'), ('Render', 'Draft, then final', '15 min'), ('Package', 'Title, description, credits', '5 min')])),
        ic('plus', 14), ic('check', 16), ic('warn', 16), ic('unreviewed', 16))
    page('V3_24_first_run', 'First run', body, g='home', vid=False)

def palette():
    items = [('Jump to', [('Paragraph 7: Who paid and who stole', 'Voice', 'G 7'), ('Beat 3: A chorobates', 'Scenes', 'G 3')]), ('Do', [('Search media for the 5 missing beats', 'Scenes', ''), ('Make all clips that are left', 'Voice', ''), ('Copy prompts for missing beats', 'Scenes', '')]), ('Open', [('Voice settings (inspector)', 'Alt .', ''), ('Switch video: Pantheon dome', '', ''), ('Shortcuts', '?', '')])]
    g = ''
    first = True
    for t, its in items:
        g += '<div class="grp"><span class="vs-cap">%s</span></div>' % t
        for a, b, c in its:
            g += '<div class="it"%s><span class="flex1">%s</span><span class="faint" style="font-size:12px">%s</span>%s</div>' % (' data-hl' if first else '', a, b, ('<kbd>%s</kbd>' % c) if c else '')
            first = False
    pops = '<div class="scrim2" style="background:rgba(10,9,8,.5)"></div><div class="cmd"><div class="row" style="padding:12px 14px;border-bottom:1px solid var(--vs-line)">%s<input style="flex:1;background:none;border:0;color:var(--vs-text);font:15px var(--vs-ui);outline:none" value="sear"><kbd>Esc</kbd></div>%s<div class="row" style="padding:8px 14px;border-top:1px solid var(--vs-line);font-size:12px" ><span class="faint">Type to filter. <kbd>&uarr;</kbd><kbd>&darr;</kbd> move <kbd>Enter</kbd> run. Words after a verb narrow it: &ldquo;make 3&rdquo;.</span></div></div>' % (ic('search', 16), g)
    from pages2 import scenes
    scenes('V3_25_palette', pops=pops)

def build():
    look_page(); look_inspector(); docs_tab(); library(); settings(); onboarding(); palette()
