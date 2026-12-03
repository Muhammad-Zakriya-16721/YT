from lib3 import *
from pages1 import SH, D, C, W, L, voice_step
from pages2 import scenes
from pages3 import subtitles, render
import lib3

def inspector(title, sub, tab, body, *, full=False, err=0, scope=0, chg=3, valid=True, width=560, foot_extra=''):
    tabs = [('Form', 'sliders'), ('JSON', 'braces'), ('Docs', 'book'), ('Ask AI', 'sparkle'), ('History', 'history')]
    tb = ''.join('<a href="#" aria-selected="%s">%s%s%s</a>' % ('true' if n == tab else 'false', ic(i), n, ('<em>%d</em>' % err) if (n == 'JSON' and err) else '') for n, i in tabs)
    vstat = '<span class="valid ok">%s Valid</span>' % ic('check', 13) if valid else '<span class="valid bad">%s %d error</span>' % (ic('warn', 13), err)
    return '''<div class="scrim2"></div><aside class="insp%s" style="%s" role="dialog" aria-label="%s inspector"><div class="ih"><div class="row"><div class="flex1"><div class="vs-cap">%s</div><h2>%s</h2></div>
<div class="sel-wrap" style="width:190px">%s</div><button class="vs-ibtn" aria-label="%s">%s</button><button class="vs-ibtn" aria-label="Close (Esc)">%s</button></div><nav class="it">%s</nav></div>
<div class="strip"><span style="white-space:nowrap">Applies to</span>%s<span class="faint">|</span>%s<span class="faint">|</span><span><b style="color:var(--vs-clay2);font-weight:500">%d changes</b> vs saved</span><div class="sp"></div>%s</div>
<div class="ib" %s>%s</div>
<div class="if"><button class="vs-btn vs-btn--ghost vs-btn--sm">%s Reset</button><button class="vs-btn vs-btn--ghost vs-btn--sm">%s Diff</button><button class="vs-btn vs-btn--ghost vs-btn--sm">%s Undo</button><button class="vs-btn vs-btn--ghost vs-btn--sm">Redo</button><div class="sp"></div>%s<button class="vs-btn vs-btn--secondary">Save as preset</button><button class="vs-btn vs-btn--primary" data-vs-tip="Ctrl Enter"%s>Apply</button></div></aside>''' % (
        ' full' if full else '', '' if full else 'width:%dpx' % width, title, sub, title,
        sel('pre', 'Preset', ['No preset (this video)', 'Calm narration', 'Fast and punchy', 'Save current as&hellip;']), 'Expand' if not full else 'Dock', ic('expand' if not full else 'shrink'), ic('close'), tb,
        seg(['This video', 'Default'], scope, 'Scope', 80), vstat, chg, '', 'style="padding:0"' if full else '', body, ic('retry', 13), ic('diff', 13), ic('undo', 13), foot_extra, ' disabled aria-disabled="true"' if (chg == 0 or not valid) else '')

def f(label, key, ctl, doc, chg=False, err=False, help_=''):
    return '<div class="fld"%s%s><div class="fh"><b>%s</b>%s%s<code>%s</code></div>%s<p class="doc">%s</p></div>' % (' data-chg' if chg else '', ' data-err' if err else '', label, tip(help_) if help_ else '', ('<button class="mini rst" data-vs-tip="Back to the default">%s Reset</button>' % ic('retry', 12)) if chg else '', key, ctl, doc)

def num(v, mn, mx):
    return '<div class="vs-stepper" data-vs="stepper"><button class="vs-stepper__b" data-dir="-1" aria-label="Decrease"><span data-vs-icon="minus" data-size="14"></span></button><input type="number" value="%s" min="%s" max="%s"><button class="vs-stepper__b" data-dir="1" aria-label="Increase"><span data-vs-icon="plus" data-size="14"></span></button></div>' % (v, mn, mx)

def rng(p):
    return '<div class="rng"><i style="width:%d%%"></i><b style="left:%d%%"></b></div>' % (p, p)

def voice_inspector():
    body = ''.join([
        f('Speed', 'speed', rng(48) + '<div class="row mono mute" style="font-size:12px"><span>0.7</span><div class="sp"></div><b style="color:var(--vs-text);font-weight:500">1.00</b><div class="sp"></div><span>1.4</span></div>', 'How fast the voice speaks. <i>Range 0.7 to 1.4, default 1.00.</i> Above 1.2 some words blur. Example: 0.92 for solemn passages.'),
        f('Voice similarity', 'cfg_value', rng(62) + '<div class="mono mute" style="font-size:12px">2.0 &middot; range 1.0 to 3.5</div>', 'How strongly the clip follows the sample voice. <i>Higher is closer but can sound stiff. Default 2.0.</i>', True, False, 'Called cfg_value in the engine'),
        f('Steps', 'steps', num(10, 4, 30), 'Quality passes. <i>10 is the tested default; 20 only for a final clip, about twice as slow.</i>'),
        f('Pause after paragraph', 'pause_after_s', num('0.6', 0, 3) + ' <span class="mute">seconds</span>', 'Silence added at the end of each clip. <i>0 to 3 s, default 0.6.</i> Use [pause 1.5s] inside text for a pause mid-paragraph.', True),
        f('Pronunciation', 'pronounce', '<div class="row" style="gap:8px;flex-wrap:wrap"><span class="tag">Appius &rarr; AP-ee-us</span><span class="tag">chorobates &rarr; kor-OB-ah-teez</span><button class="mini">%s Add word</button></div>' % ic('plus', 13), 'Respellings used before synthesis. <i>Shared by every video of this narrator.</i> Auto online lookup is off by default.', True),
        f('Years and numbers', 'normalize', sw_('Speak years as words ("three twelve B C")', True), 'Reads &ldquo;312 BC&rdquo;, centuries and ordinals aloud. <i>Turn off only if your script already spells them.</i>'),
        f('Seed', 'seed', '<div class="row">' + num(4121, 0, 99999) + '<button class="mini">%s New</button><button class="mini">Lock for all clips</button></div>' % ic('retry', 13), 'Randomness. <i>Same seed and text give the same clip. Lock it for one consistent delivery.</i>')])
    pops = inspector('Voice settings', 'Voice &middot; Narrator v2', 'Form', body, chg=3, err=0)
    voice_step('V3_17_inspector_voice', pops=pops)

def subs_inspector():
    left = ''.join([f('Font', 'font.family', sel('ff', '', ['Serif (Iowan / Charter)', 'Clean sans', 'Mono']), 'Typeface used for every line. <i>Serif suits history; sans reads better small.</i>'),
        f('Size', 'font.size_px', num(48, 20, 120), 'Pixels at 1080p; scales with the video. <i>20 to 120, default 48.</i>', True),
        f('Highlight mode', 'highlight.mode', seg(['Off', 'Word', 'Karaoke', 'Underline', 'Pop'], 1, 'Mode', 52, True), 'How the spoken word is marked. <i>Karaoke fills the word as it is said.</i>'),
        f('Line length', 'pacing.max_chars', num(42, 20, 70), 'Characters before a line breaks. <i>Above 50 gets hard to read on phones.</i>'),
        f('Reading speed', 'pacing.max_cps', num(17, 8, 30), 'Characters per second a viewer must read. <i>Over 20 is flagged. Default 17.</i>', False, True),
        f('Fade', 'fade.ms', num(120, 0, 600), 'Fade in and out. <i>0 to 600 ms.</i>')])
    code = ('<div class="code x gut" style="min-height:420px"><div class="ln">1<br>2<br>3<br>4<br>5<br>6<br>7<br>8<br>9</div><div>{<br>  <span class="sxk">"name"</span>: <span class="sxs">"Warm serif"</span>,<br>  <span class="sxk">"font"</span>: { <span class="sxk">"family"</span>: <span class="sxs">"serif"</span>, <span class="sxk">"size_px"</span>: <span class="sxn">48</span> },<br>  <span class="sxk">"highlight"</span>: { <span class="sxk">"mode"</span>: <span class="sxs">"word"</span>, <span class="sxk">"color"</span>: <span class="sxs">"#e6b48f"</span> },<br>  <span class="sxk">"box"</span>: { <span class="sxk">"on"</span>: <span class="sxn">false</span> },<br><span class="bad">  <span class="sxk">"pacing"</span>: { <span class="sxk">"max_chars"</span>: <span class="sxn">42</span>, <span class="sxk">"max_cps"</span>: <span class="sxn">"fast"</span> },</span><br>  <span class="sxk">"fade"</span>: { <span class="sxk">"ms"</span>: <span class="sxn">120</span> },<br>  <span class="sxk">"position"</span>: <span class="sxs">"bottom"</span><br>}</div></div>'
            '<div class="row" style="margin-top:10px;color:var(--vs-bad)">%s<span><b style="font-weight:500">Line 6</b> &middot; pacing.max_cps must be a number from 8 to 30, got text &ldquo;fast&rdquo;. <a href="#" style="color:var(--vs-clay2)">Fix to 17</a></span></div>' % ic('warn', 15)
            + '<div class="row" style="margin-top:12px;gap:8px"><button class="vs-btn vs-btn--secondary vs-btn--sm">%s Copy JSON</button><button class="vs-btn vs-btn--secondary vs-btn--sm">%s Paste JSON</button><button class="vs-btn vs-btn--secondary vs-btn--sm">Format</button><span class="faint" style="font-size:12px">Form and JSON stay in sync. Unknown keys are kept and flagged.</span></div>' % (ic('copy', 13), ic('braces', 13)))
    body = '<div class="split"><div>%s</div><div><div class="vs-cap" style="margin-bottom:8px">JSON &middot; live validation</div>%s</div></div>' % (left, code)
    pops = inspector('Subtitle style', 'Subtitles &middot; Warm serif', 'JSON', body, full=True, err=1, valid=False, chg=3)
    subtitles('V3_18_inspector_subtitles')
    pg = open(os.path.join(OUT, 'V3_18_inspector_subtitles.html')).read()
    pg = pg.replace('</main>', '</main>' + pops, 1) if False else pg.replace('</div><script src', pops + '</div><script src', 1)
    open(os.path.join(OUT, 'V3_18_inspector_subtitles.html'), 'w').write(pg)

def scene_inspector():
    body = '''<div class="vs-cap">Copy AI instructions</div><p class="mute" style="margin:6px 0 12px">Everything another AI needs to fill this section correctly: field docs, allowed values, examples and the task wording. Pick what to include.</p>
<div class="stack" style="gap:8px"><div class="opt" data-on><div class="flex1"><b>Schema + field docs</b><small>every field, range, example (2.1k tokens)</small></div></div>
<div class="opt" data-on><div class="flex1"><b>Task wording</b><small>&ldquo;Write the scene settings for beat 3. Return only JSON.&rdquo;</small></div></div>
<div class="opt"><div class="flex1"><b>Hidden preamble: strict JSON</b><small>not shown in the app; stops the AI adding commentary</small></div></div>
<div class="opt"><div class="flex1"><b>Hidden preamble: image AI</b><small>aspect, no text, look block; used for picture prompts</small></div></div></div>
<div class="row" style="margin:12px 0"><button class="vs-btn vs-btn--primary">%s Copy instructions</button><button class="vs-btn vs-btn--secondary">%s Copy blank JSON template</button></div>
<div class="vs-cap" style="margin:18px 0 8px">Preview of what is copied</div><div class="code x" style="min-height:220px"><span class="c">// [hidden preamble: 2 lines, added when you copy]</span>

<span class="c">// task</span>
Fill the settings for beat 3: &ldquo;A chorobates&rdquo;.

<span class="c">// schema (shortened)</span>
{ <span class="sxk">"media"</span>: {<span class="sxk">"kind"</span>: <span class="sxs">"photo|video|gif|card|diagram"</span>},
  <span class="sxk">"on_screen_tag"</span>: <span class="sxs">"none|ai|legend|disputed"</span>, &hellip; }</div>
<div class="vs-cap" style="margin:18px 0 8px">Paste the AI&rsquo;s answer</div><textarea class="pbox2" style="width:100%%;min-height:70px" placeholder="Paste JSON here. It is validated before anything changes."></textarea>''' % (ic('copy', 14), ic('braces', 14))
    pops = inspector('Beat settings', 'Scenes &middot; beat 3', 'Ask AI', body, chg=0)
    scenes('V3_19_inspector_scene', pops=pops)

def render_inspector():
    rows = [('quality.crf', '20', '18', True), ('audio.loudness_lufs', '-16', '-14', True), ('fade.in_out', 'false', 'true', True)]
    tr = ''.join('<tr><td class="mono">%s</td><td class="mono mute">%s</td><td class="mono" style="color:%s">%s</td></tr>' % (k, a, 'var(--vs-clay2)' if c else 'var(--vs-mute)', b) for k, a, b, c in rows)
    body = '''<div class="vs-cap">Changes vs saved &middot; 3</div><table class="tbl" style="margin-top:8px"><tr><th>Setting</th><th>Saved</th><th>Now</th></tr>%s</table><div class="faint" style="font-size:12px;margin-top:6px">2 unchanged settings hidden. <a href="#" style="color:var(--vs-clay2)">Show all</a></div>
<div class="vs-cap" style="margin:20px 0 8px">Versions</div><div class="rows"><div class="qrow"><span style="color:var(--vs-clay)">%s</span><span class="flex1">Now (unsaved)</span><span class="faint mono">14:40</span></div><div class="qrow"><span class="faint">%s</span><span class="flex1">Draft 1 settings</span><span class="faint mono">14:31</span><button class="mini">Restore</button></div><div class="qrow"><span class="faint">%s</span><span class="flex1">Preset &ldquo;YouTube 1080p&rdquo;</span><span class="faint mono">2 Dec</span><button class="mini">Load</button></div></div>
<div class="faint" style="font-size:12px;margin-top:10px">History keeps the last 20 versions of this section for this video. Presets are shared between videos.</div>''' % (tr, ic('edit', 14), ic('history', 14), ic('star', 14))
    pops = inspector('Render settings', 'Render &middot; 3 changes', 'History', body, chg=3, width=480)
    render()
    pg = open(os.path.join(OUT, 'V3_08_render.html')).read().replace('</div><script src', pops + '</div><script src', 1)
    open(os.path.join(OUT, 'V3_20_inspector_render.html'), 'w').write(pg)

def build():
    voice_inspector(); subs_inspector(); scene_inspector(); render_inspector()
