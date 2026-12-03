"""Shared pieces for the IA v2 mockups. Output: design/ia_v2/html/*.html. All text is invented placeholder."""
import os, html as _h

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'html')
KIT = '../../../studio-app/studio/static/vs/'

P = {
 'home': '<path d="M4 11l8-6.5 8 6.5"/><path d="M6 10v9h12v-9"/>',
 'voice': '<rect x="9" y="4" width="6" height="10" rx="3"/><path d="M6 11.5a6 6 0 0 0 12 0M12 17.5V20"/>',
 'styles': '<path d="M12 4a8 8 0 1 0 0 16c1.2 0 1.7-.8 1.4-1.7-.3-.9.2-1.8 1.2-1.8H16a4 4 0 0 0 4-4C20 6.6 16.4 4 12 4z"/><circle cx="8.5" cy="11" r=".9" fill="currentColor"/><circle cx="12" cy="8" r=".9" fill="currentColor"/><circle cx="15.5" cy="10.5" r=".9" fill="currentColor"/>',
 'library': '<rect x="4" y="4" width="7" height="7" rx="1.5"/><rect x="13" y="4" width="7" height="7" rx="1.5"/><rect x="4" y="13" width="7" height="7" rx="1.5"/><rect x="13" y="13" width="7" height="7" rx="1.5"/>',
 'settings': '<path d="M5 8h9M18 8h1M5 16h1M10 16h9"/><circle cx="16" cy="8" r="2"/><circle cx="8" cy="16" r="2"/>',
 'bell': '<path d="M6.5 16.5V11a5.5 5.5 0 0 1 11 0v5.5l1.5 2h-14z"/><path d="M10 20.5a2 2 0 0 0 4 0"/>',
 'gear': '<circle cx="12" cy="12" r="3"/><path d="M12 3.5v2.3M12 18.2v2.3M3.5 12h2.3M18.2 12h2.3M6 6l1.6 1.6M16.4 16.4L18 18M18 6l-1.6 1.6M7.6 16.4L6 18"/>',
 'braces': '<path d="M9 4.5c-2 0-2.5 1-2.5 2.5v2c0 1.2-.7 2-2 3 1.3 1 2 1.8 2 3v2c0 1.5.5 2.5 2.5 2.5M15 4.5c2 0 2.5 1 2.5 2.5v2c0 1.2.7 2 2 3-1.3 1-2 1.8-2 3v2c0 1.5-.5 2.5-2.5 2.5"/>',
 'info': '<circle cx="12" cy="12" r="8.5"/><path d="M12 11v5.2"/><circle cx="12" cy="7.8" r=".6" fill="currentColor"/>',
 'plus': '<path d="M12 5v14M5 12h14"/>', 'chev': '<path d="M6 9l6 6 6-6"/>', 'check': '<path d="M5 12.5l4.5 4.5L19 7.5"/>',
 'close': '<path d="M6 6l12 12M18 6L6 18"/>', 'copy': '<rect x="8.5" y="8.5" width="11" height="11" rx="2"/><path d="M15.5 8.5V6.5a2 2 0 0 0-2-2h-7a2 2 0 0 0-2 2v7a2 2 0 0 0 2 2h2"/>',
 'play': '<path d="M8 5.5v13l11-6.5z" fill="currentColor"/>', 'pause': '<rect x="6.5" y="5" width="3.8" height="14" rx="1" fill="currentColor"/><rect x="13.7" y="5" width="3.8" height="14" rx="1" fill="currentColor"/>',
 'retry': '<path d="M19 12a7 7 0 1 1-2.1-5"/><path d="M19 4.5v4h-4"/>',
 'arrR': '<path d="M5 12h14M13 6l6 6-6 6"/>', 'arrL': '<path d="M19 12H5M11 6l-6 6 6 6"/>',
 'lock': '<rect x="5.5" y="10.5" width="13" height="9" rx="2"/><path d="M8.5 10.5V8a3.5 3.5 0 0 1 7 0v2.5"/>',
 'search': '<circle cx="11" cy="11" r="6"/><path d="M15.5 15.5L20 20"/>',
 'upload': '<path d="M12 16V5M7.5 9.5L12 5l4.5 4.5M5 19h14"/>', 'download': '<path d="M12 4v11M7.5 10.5L12 15l4.5-4.5M5 19h14"/>',
 'rec': '<circle cx="12" cy="12" r="8"/><circle cx="12" cy="12" r="3.2" fill="currentColor"/>',
 'wave': '<path d="M4 12h.5M8 8.5v7M12 5v14M16 8.5v7M20 12h-.5"/>',
 'edit': '<path d="M5 19l1-4L16.5 4.5a2 2 0 0 1 3 3L9 18z"/>',
 'warn': '<path d="M12 4.5l8.5 14.5h-17z"/><path d="M12 10v4"/><circle cx="12" cy="16.4" r=".5" fill="currentColor"/>',
 'stale': '<circle cx="12" cy="12" r="8"/><path d="M12 8v4.2l2.8 1.6"/>',
 'blocked': '<path d="M8.6 4h6.8L20 8.6v6.8L15.4 20H8.6L4 15.4V8.6z"/><path d="M8.5 12h7"/>',
 'film': '<rect x="4" y="5" width="16" height="14" rx="2"/><path d="M4 9h16M4 15h16M8 5v14M16 5v14"/>',
 'image': '<rect x="4" y="5" width="16" height="14" rx="2"/><circle cx="9" cy="10" r="1.6"/><path d="M4.5 17l5-4.5 3.5 3 3-2.5 3.5 3"/>',
 'box': '<path d="M4 8l8-4 8 4v8l-8 4-8-4z"/><path d="M4 8l8 4 8-4M12 12v8"/>',
 'eye': '<path d="M3 12s3.5-6 9-6 9 6 9 6-3.5 6-9 6-9-6-9-6z"/><circle cx="12" cy="12" r="2.6"/>',
 'type': '<path d="M5 18l5-12 5 12M7 14h6M17 9h3M18.5 9v9"/>',
 'cloud': '<path d="M7 18a4 4 0 0 1-.4-8 5.5 5.5 0 0 1 10.6 1.2A3.4 3.4 0 0 1 17 18z"/>',
 'plug': '<path d="M9 4v4M15 4v4M6.5 8h11v3a5.5 5.5 0 0 1-11 0z"/><path d="M12 16.5V20"/>',
 'user': '<circle cx="12" cy="9" r="3.5"/><path d="M5 19.5c.8-3.3 3.6-5 7-5s6.2 1.7 7 5"/>',
 'trash': '<path d="M5 7h14M10 7V5h4v2M7 7l1 12h8l1-12"/>',
 'star': '<path d="M12 4.5l2.3 4.9 5.2.6-3.9 3.6 1.1 5.2-4.7-2.7-4.7 2.7 1.1-5.2-3.9-3.6 5.2-.6z"/>',
 'wifi': '<path d="M4 9.5a12 12 0 0 1 16 0M7 13a7.5 7.5 0 0 1 10 0M10 16.5a3 3 0 0 1 4 0"/><circle cx="12" cy="19.5" r=".6" fill="currentColor"/>',
 'folder': '<path d="M4 7.5a1.5 1.5 0 0 1 1.5-1.5H10l2 2.5h6.5A1.5 1.5 0 0 1 20 10v7a1.5 1.5 0 0 1-1.5 1.5h-13A1.5 1.5 0 0 1 4 17z"/>',
 'dots': '<circle cx="6" cy="12" r="1.2" fill="currentColor"/><circle cx="12" cy="12" r="1.2" fill="currentColor"/><circle cx="18" cy="12" r="1.2" fill="currentColor"/>',
 'short': '<rect x="8" y="3.5" width="8" height="17" rx="2"/><path d="M11 17.5h2"/>',
 'video': '<rect x="3.5" y="6" width="12" height="12" rx="2"/><path d="M15.5 10.5l5-3v9l-5-3"/>',
 'reviewed': '<circle cx="12" cy="12" r="8"/><path d="M8.3 12.3l2.6 2.6 4.8-5"/>',
 'needs': '<rect x="4.5" y="4.5" width="15" height="15" rx="2"/><path d="M9.8 9.6a2.3 2.3 0 1 1 3.3 2c-.7.4-1.1.8-1.1 1.6"/><circle cx="12" cy="16.3" r=".5" fill="currentColor"/>',
 'unreviewed': '<circle cx="12" cy="12" r="7.5"/>',
 'node': '<rect x="4" y="9" width="6" height="6" rx="1.5"/><rect x="14" y="4" width="6" height="6" rx="1.5"/><rect x="14" y="14" width="6" height="6" rx="1.5"/><path d="M10 12h2.5v-5H14M12.5 12v5H14"/>',
}


def ic(n, s=16, cls=''):
    return '<svg class="vs-i %s" viewBox="0 0 24 24" aria-hidden="true" style="width:%dpx;height:%dpx">%s</svg>' % (cls, s, s, P[n])


def glyph(state):
    b = '<svg class="g g-%s" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    if state == 'done':
        return b % 'done' + '<circle cx="12" cy="12" r="8.5" fill="currentColor" fill-opacity=".16"/><path class="dr" d="M8.2 12.4l2.6 2.6 5-5.4"/></svg>'
    if state == 'prog':
        return b % 'prog' + '<circle cx="12" cy="12" r="8.5" opacity=".3"/><path class="ring" d="M12 3.5a8.5 8.5 0 0 1 8.5 8.5"/><circle cx="12" cy="12" r="2.6" fill="currentColor" stroke="none"/></svg>'
    if state == 'attn':
        return b % 'attn' + '<path d="M12 4.5l8.5 14.5h-17z" fill="currentColor" fill-opacity=".14"/><path d="M12 10v3.6"/><circle cx="12" cy="16.2" r=".4" fill="currentColor"/></svg>'
    if state == 'lock':
        return b % 'lock' + '<rect x="5.5" y="10.5" width="13" height="9" rx="2"/><path d="M8.5 10.5V8a3.5 3.5 0 0 1 7 0v2.5"/></svg>'
    return b % 'todo' + '<circle cx="12" cy="12" r="8.5" stroke-dasharray="3 3.2"/></svg>'


def chip(tone, text, icon=None):
    i = ic(icon, 12) if icon else ''
    return '<span class="vs-chip%s" data-tone="%s">%s%s</span>' % ('' if icon else ' vs-chip--text', tone, i, text)


STEPS = ['Script', 'Voice', 'Scenes', 'Subtitles', 'Review', 'Render', 'Package']
GLOBAL = [('home', 'Home', 'home'), ('voices', 'Voices', 'voice'), ('styles', 'Styles', 'styles'), ('library', 'Library', 'library'), ('settings', 'Settings', 'settings')]


def bar1(g, vid=None, vtitle='Aqueducts of Rome', saved='Saved 14:31', sw_open=False, plus_open=False):
    tabs = ''.join('<a href="#" data-k="%s"%s>%s%s</a>' % (k, ' aria-current="page"' if k == g else '', ic(i), t) for k, t, i in GLOBAL)
    if vid:
        sw = '<button class="sw" data-cur%s aria-haspopup="listbox"><span class="t"><small>Video</small><b>%s</b></span>%s</button>' % (' data-open' if sw_open else '', vtitle, ic('chev'))
    else:
        sw = '<button class="sw"%s aria-haspopup="listbox"><span class="t"><small>Videos</small><b>Switch video</b></span>%s</button>' % (' data-open' if sw_open else '', ic('chev'))
    return ('<header class="b1"><div class="in"><div class="brand"><i class="mark"></i>Voice Studio</div>%s'
            '<button class="vs-ibtn vs-ibtn--outline" aria-label="New video or short" aria-haspopup="menu" data-vs-tip="New video or short"%s>%s</button>'
            '<nav class="gt" aria-label="Main">%s<i class="ind"></i></nav><div class="sp"></div>'
            '<div class="saved" role="status"%s><i></i><span>%s</span></div>'
            '<button class="vs-ibtn badge" aria-label="Notifications">%s</button><button class="vs-ibtn" aria-label="Quick settings">%s</button>'
            '<button class="vs-btn vs-btn--secondary vs-btn--sm pj" aria-label="Paste JSON">%s<span>Paste JSON</span></button>'
            '<button class="vs-ibtn vs-ibtn--outline" aria-label="Info">%s</button></div></header>') % (
        sw, ' style="background:rgba(255,244,228,.08);color:var(--vs-text)"' if plus_open else '', ic('plus'), tabs, ' data-bad' if 'stopped' in saved else (' data-warn' if 'Offline' in saved else ''), saved, ic('bell'), ic('gear'), ic('braces'), ic('info'))


def bar2(vtitle, states, cur, extra_chip=''):
    n_done = sum(1 for s in states if s == 'done')
    tabs = ''
    for i, (nm, st) in enumerate(zip(STEPS, states)):
        tabs += '<a href="#" class="s" role="tab" data-k="%s" data-state="%s" aria-selected="%s"%s>%s%s</a>' % (
            nm, st, 'true' if nm == cur else 'false', ' aria-disabled="true"' if st == 'lock' else '', glyph(st), nm)
    return ('<div class="b2"><div class="pl" style="--p:%s"><i></i></div><div class="in">'
            '<div class="vt"><a href="#" class="back" aria-label="Back to Home">%s Home</a><h2 title="%s">%s</h2>%s</div>'
            '<nav class="steps" role="tablist" aria-label="Steps of this video">%s<i class="ind" data-pad="6"></i></nav><div class="sp"></div>'
            '<div class="stat"><b>%d</b> of 7 steps done</div></div></div>') % ('%.3f' % (n_done / 7), ic('arrL', 14), vtitle, vtitle, extra_chip, tabs, n_done)


def footer(done, missing, state='ready', nxt='Scenes', why=None, label=None, back=True):
    ok = state == 'ready'
    left = ('<div class="st"><span style="color:var(--vs-%s)">%s</span><div class="t"><b><span style="color:var(--vs-ok);font-weight:500">Done</span> &nbsp;%s</b>'
            '<small><span style="color:var(--vs-%s)">%s</span> &nbsp;%s</small></div></div>') % (
        'ok' if ok else 'warn', ic('check', 18) if ok else ic('warn', 18), done, 'mute' if ok else 'warn', 'Missing', missing)
    lab = label or ('Next: %s' % nxt)
    right = ''
    if why:
        right += '<div class="why">%s<span>%s</span></div>' % (ic('lock', 14), why)
    if back:
        right += '<button class="vs-btn vs-btn--ghost">%s Back</button>' % ic('arrL', 14)
    right += '<button class="vs-btn vs-btn--primary next"%s>%s %s</button>' % ('' if ok else ' disabled aria-disabled="true"', lab, ic('arrR', 16))
    return '<footer class="ft"><div class="in">%s<div class="sp"></div><div class="row" style="gap:12px">%s</div></div></footer>' % (left, right)


def page(name, title, body, *, g=None, vid=True, states=None, cur=None, gfrom=None, sfrom=None, foot='', vtitle='Aqueducts of Rome',
         pops='', banner='', sw_open=False, plus_open=False, saved='Saved 14:31', chip_extra='', bar=True, body_attr=''):
    b2 = bar2(vtitle, states, cur, chip_extra) if (vid and states) else ''
    top = bar1(g, vid, vtitle, saved, sw_open, plus_open) if bar else ''
    doc = ('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
           '<title>%s</title><link rel="stylesheet" href="%sui.css"><link rel="stylesheet" href="ia.css"></head>'
           '<body data-gfrom="%s" data-sfrom="%s" %s><div class="app">%s%s%s<main class="main">%s</main>%s%s</div>'
           '<script src="%sui.js"></script><script src="ia.js"></script></body></html>') % (
        title, KIT, gfrom or '', sfrom or '', body_attr, top, b2, banner, body, foot, pops, KIT)
    with open(os.path.join(OUT, name + '.html'), 'w') as f:
        f.write(doc)


def art(kind, extra=''):
    return '<div class="art a-%s">%s</div>' % (kind, extra)


def thumb(kind, w=56, h=36, label=''):
    return '<div class="thumb" style="width:%dpx;height:%dpx">%s</div>' % (w, h, art(kind, label))
