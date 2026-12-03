"""IA v3 shell: v2 lib + improvements. Output: design/ia_v3/html/*.html. All text is invented placeholder."""
import os
import lib
from lib import *   # noqa
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'html')
lib.OUT = OUT
P['gif'] = '<rect x="3.5" y="7" width="17" height="10" rx="2"/><path d="M8.5 10.5H7a1 1 0 0 0-1 1v1a1 1 0 0 0 1 1h1.5v-1.2H7.6M11.5 10.5v3M14 13.5v-3h2.2M14 12h1.6"/>'
P['expand'] = '<path d="M14 4h6v6M10 20H4v-6M20 4l-7 7M4 20l7-7"/>'
P['shrink'] = '<path d="M20 10h-6V4M4 14h6v6M14 10l7-7M10 14l-7 7"/>'
P['sliders'] = '<path d="M5 7h8M17 7h2M5 17h2M11 17h8"/><circle cx="15" cy="7" r="2"/><circle cx="9" cy="17" r="2"/>'
P['book'] = '<path d="M5 5.5A1.5 1.5 0 0 1 6.5 4H19v13H6.5A1.5 1.5 0 0 0 5 18.5z"/><path d="M5 18.5A1.5 1.5 0 0 0 6.5 20H19v-3"/>'
P['sparkle'] = '<path d="M12 4l1.8 5.2L19 11l-5.2 1.8L12 18l-1.8-5.2L5 11l5.2-1.8z"/>'
P['history'] = '<path d="M4 12a8 8 0 1 0 2.4-5.7M4 5v4h4"/><path d="M12 8v4.2l2.8 1.6"/>'
P['diff'] = '<path d="M8 4v16M16 4v16M5.5 8H8M16 16h2.5"/>'
P['cmd'] = '<path d="M9 9V6.5A2.5 2.5 0 1 0 6.5 9H9zm0 0h6m-6 0v6m6-6V6.5A2.5 2.5 0 1 1 17.5 9H15zm0 0v6m0 0h2.5a2.5 2.5 0 1 1-2.5 2.5V15zm0 0H9m0 0H6.5A2.5 2.5 0 1 0 9 17.5V15z"/>'
P['undo'] = '<path d="M9 7L4.5 11.5 9 16"/><path d="M5 11.5h9a5 5 0 0 1 0 10h-3"/>'
P['pin'] = '<path d="M9 4h6l-1 5 3 3v1.5H7V12l3-3z"/><path d="M12 13.5V20"/>'
P['frame'] = '<path d="M4 8V5.5A1.5 1.5 0 0 1 5.5 4H8M16 4h2.5A1.5 1.5 0 0 1 20 5.5V8M20 16v2.5a1.5 1.5 0 0 1-1.5 1.5H16M8 20H5.5A1.5 1.5 0 0 1 4 18.5V16"/>'
P['scissors'] = '<circle cx="7" cy="7" r="2.5"/><circle cx="7" cy="17" r="2.5"/><path d="M9 8.5L20 17M9 15.5L20 7"/>'
P['grid'] = '<path d="M4 9h16M4 15h16M9 4v16M15 4v16"/>'

STEPS = ['Script', 'Voice', 'Look', 'Scenes', 'Subtitles', 'Review', 'Render', 'Package']
lib.STEPS = STEPS

HINTS = {'Script': 'Paste the script, check the title and voice, then press Start process.', 'Voice': 'Make every clip, then listen to the 3 that are not heard yet (optional). Next is Look.',
         'Look': 'Pick a look or let AI propose three. Scenes uses it for every prompt.', 'Scenes': 'Give each beat a picture. Start with the 5 that have none: press J.',
         'Subtitles': 'Choose a style, check the highlighted word on a real frame, then save it if you will reuse it.', 'Review': 'AI checks are done. Approve beats with A, flag problems with F, then watch the whole video once.',
         'Render': 'Render a draft first. It is quick and free to repeat. Final comes after you are happy.', 'Package': 'Confirm the 5 AI-use items, then download the zip.'}

def to8(states):
    states = list(states)
    if len(states) == 8:
        return states
    sc = states[2]
    look = 'done' if sc in ('done', 'prog', 'attn') else ('todo' if states[1] == 'done' else 'lock')
    return states[:2] + [look] + states[2:]

def bar1(g, vid=None, vtitle='Aqueducts of Rome', saved='Saved 14:31', sw_open=False, plus_open=False):
    tabs = ''.join('<a href="#" data-k="%s"%s>%s%s</a>' % (k, ' aria-current="page"' if k == g else '', ic(i), t) for k, t, i in GLOBAL)
    sw = ('<button class="sw"%s%s aria-haspopup="listbox"><span class="t"><small>%s</small><b>%s</b></span>%s</button>' % (
        ' data-cur' if vid else '', ' data-open' if sw_open else '', 'Video' if vid else 'Videos', vtitle if vid else 'Switch video', ic('chev')))
    st = 'bad' if 'stopped' in saved else ('warn' if ('Offline' in saved or 'Reconnecting' in saved) else '')
    return ('<header class="b1"><div class="in"><div class="brand"><i class="mark"></i>Voice Studio</div>%s'
            '<button class="vs-ibtn vs-ibtn--outline plus%s" aria-label="New video or short (N)" aria-haspopup="menu" data-vs-tip="New video or short">%s</button>'
            '<nav class="gt" aria-label="Main">%s<i class="ind"></i></nav><div class="sp"></div>'
            '<button class="kcmd" aria-label="Quick actions">%s<span>Quick actions</span><kbd>Ctrl K</kbd></button>'
            '<button class="saved" role="status" %s aria-label="Save and connection details"><i></i><span>%s</span>%s</button>'
            '<button class="vs-ibtn badge" aria-label="Notifications">%s</button><button class="vs-ibtn" aria-label="Quick settings">%s</button>'
            '<button class="vs-btn vs-btn--secondary vs-btn--sm pj" aria-label="Paste JSON">%s<span>Paste JSON</span></button>'
            '<button class="vs-ibtn vs-ibtn--outline" aria-label="Help and shortcuts (?)">%s</button></div></header>') % (
        sw, ' on' if plus_open else '', ic('plus'), tabs, ic('search', 14), ('data-%s' % st) if st else '', saved, ic('chev', 12), ic('bell'), ic('gear'), ic('braces'), ic('info'))


def bar2(vtitle, states, cur, extra_chip='', counts=None, adv=True):
    counts = counts or {}
    states = to8(states)
    n_done = sum(1 for s in states if s == 'done')
    tabs = ''
    for nm, st in zip(STEPS, states):
        c = counts.get(nm)
        tabs += '<a href="#" class="s" role="tab" data-k="%s" data-state="%s" aria-selected="%s"%s>%s%s%s</a>' % (
            nm, st, 'true' if nm == cur else 'false', ' aria-disabled="true"' if st == 'lock' else '', glyph(st), nm, ('<em class="mono">%s</em>' % c) if c else '')
    advb = ('<button class="vs-btn vs-btn--secondary vs-btn--sm adv" aria-label="Advanced settings for this step (Alt+.)" data-vs-tip="Every setting of this step, with JSON and docs">%s<span>Advanced</span><kbd>Alt .</kbd></button>' % ic('sliders', 14)) if adv else ''
    return ('<div class="b2"><div class="pl" style="--p:%s"><i></i></div><div class="in">'
            '<div class="vt"><a href="#" class="back" aria-label="Back to Home">%s Home</a><h2 title="%s">%s</h2>%s</div>'
            '<nav class="steps" role="tablist" aria-label="Steps of this video">%s<i class="ind" data-pad="6"></i></nav><div class="sp"></div>'
            '<div class="stat"><b>%d</b> of 8 done</div>%s</div></div>') % ('%.3f' % (n_done / 8), ic('arrL', 14), vtitle, vtitle, extra_chip, tabs, n_done, advb)


def footer(done, missing, state='ready', nxt='Scenes', why=None, label=None, back=True, combo=None):
    ok = state == 'ready'
    left = ('<div class="st"><span style="color:var(--vs-%s)">%s</span><div class="t"><b><span style="color:var(--vs-ok);font-weight:500">Done</span> &nbsp;%s</b>'
            '<small><span style="color:var(--vs-%s)">%s</span> &nbsp;%s</small></div></div>') % (
        'ok' if ok else 'warn', ic('check', 18) if ok else ic('warn', 18), done, 'mute' if ok else 'warn', 'Missing', missing)
    lab = label or ('Next: %s' % nxt)
    right = ''
    if combo:
        right += '<button class="vs-btn vs-btn--secondary combo" data-vs-tip="One click runs every automatic fix, then waits for you">%s %s</button>' % (ic('sparkle', 14), combo)
    if why:
        right += '<div class="why">%s<span>%s</span></div>' % (ic('lock', 14), why)
    if back:
        right += '<button class="vs-btn vs-btn--ghost">%s Back</button>' % ic('arrL', 14)
    right += '<button class="vs-btn vs-btn--primary next"%s>%s %s<kbd>Alt &rarr;</kbd></button>' % ('' if ok else ' disabled aria-disabled="true"', lab, ic('arrR', 16))
    return '<footer class="ft"><div class="in">%s<div class="sp"></div><div class="row" style="gap:12px">%s</div></div></footer>' % (left, right)


def page(name, title, body, *, g=None, vid=True, states=None, cur=None, gfrom=None, sfrom=None, foot='', vtitle='Aqueducts of Rome',
         pops='', banner='', sw_open=False, plus_open=False, saved='Saved 14:31', chip_extra='', bar=True, body_attr='', counts=None, adv=True, css=''):
    b2 = bar2(vtitle, states, cur, chip_extra, counts, adv) if (vid and states) else ''
    top = bar1(g, vid, vtitle, saved, sw_open, plus_open) if bar else ''
    if b2 and cur in HINTS and not banner and 'stopped' not in saved and 'Reconnecting' not in saved:
        b2 += '<div class="hintbar"><span style="color:var(--vs-info)">%s</span><span><b>What is next</b> &nbsp;%s</span><div class="sp"></div><button class="mini">Why this order?</button><button class="vs-ibtn vs-ibtn--sm" aria-label="Hide hints for this video">%s</button></div>' % (ic('info', 14), HINTS[cur], ic('close', 13))
    doc = ('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
           '<title>%s</title><link rel="stylesheet" href="%sui.css"><link rel="stylesheet" href="ia.css"><link rel="stylesheet" href="v3.css">%s</head>'
           '<body data-gfrom="%s" data-sfrom="%s" %s><div class="app">%s%s%s<main class="main">%s</main>%s%s</div>'
           '<script src="%sui.js"></script><script src="ia.js"></script></body></html>') % (
        title, lib.KIT, css, gfrom or '', sfrom or '', body_attr, top, b2, banner, body, foot, pops, lib.KIT)
    with open(os.path.join(OUT, name + '.html'), 'w') as f:
        f.write(doc)

def cap(t, mt=0, mb=0):
    return '<div class="vs-cap" style="display:block;margin:%dpx 0 %dpx">%s</div>' % (mt, mb, t)

def fld(id_, label, val='', extra=''):
    return '<div class="vs-field"><input class="vs-field__ctl" id="%s" placeholder=" " value="%s" %s><label class="vs-field__label" for="%s">%s</label><i class="vs-field__line"></i></div>' % (id_, val, extra, id_, label)

def seg(opts, cur=0, label='', minw=90, full=False):
    b = ''.join('<button class="vs-seg__opt" role="radio" aria-checked="%s">%s</button>' % ('true' if i == cur else 'false', o) for i, o in enumerate(opts))
    return '<div class="vs-seg" data-vs="seg" role="radiogroup" aria-label="%s" style="--vs-seg-min:%dpx%s"><i class="vs-seg__thumb"></i>%s</div>' % (label, minw, ';width:100%' if full else '', b)

def sel(id_, label, opts, cur=0, opened=False):
    o = ''.join('<div role="option" data-value="%d"%s>%s</div>' % (i, ' data-selected' if i == cur else '', t) for i, t in enumerate(opts))
    return ('<div class="vs-select" data-vs="select" id="%s"%s><span class="vs-select__label">%s</span><button class="vs-select__btn" type="button"><span class="vs-select__val"></span>'
            '<span class="vs-select__chev" data-vs-icon="chevron"></span></button><div class="vs-list">%s</div></div>') % (id_, ' data-autoopen' if opened else '', label, o)

def sw_(label, on=True, sub=''):
    return ('<label class="vs-switch trow"><input type="checkbox" role="switch"%s><span class="vs-switch__track"></span><span><b style="font-weight:400">%s</b> <span class="mono faint" style="font-size:11px">%s</span>%s</span></label>' % (
        ' checked' if on else '', label, 'On' if on else 'Off', ('<small class="faint" style="display:block;font-size:11.5px">%s</small>' % sub) if sub else ''))

def tip(t):
    return '<button class="ihelp" aria-label="What is this?" data-vs-tip="%s">%s</button>' % (t, ic('info', 13))
