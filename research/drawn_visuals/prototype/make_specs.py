"""Writes the five demo specs (plain JSON; this script only saves hand-computing arrow coordinates for the arch)."""
import json, math, os
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "specs")
def save(n, d): json.dump(d, open(os.path.join(OUT, n + ".json"), "w"), indent=1)
def T(id, x, y, text, size=3.5, **k): return dict(type="text", id=id, x=x, y=y, text=text, size=size, **k)
def st(id, a, s, dur=0.6, **k): return dict(id=id, action=a, start=s, duration=dur, **k)

# (i) arch
cx, cy, r = 80, 44, 24
pt = lambda a: [round(cx + r * math.cos(math.radians(a)), 1), round(cy + r * math.sin(math.radians(a)), 1)]
els = [dict(type="rect", id="ground", x=10, y=74, w=140, h=6, fill="earth", color="brown", layer=0),
       dict(type="rect", id="pier_l", x=44, y=44, w=12, h=30, fill="sand", color="brown", layer=1),
       dict(type="rect", id="pier_r", x=104, y=44, w=12, h=30, fill="sand", color="brown", layer=1),
       dict(type="arc", id="arch", cx=cx, cy=cy, r=r, start=180, end=360, width=5, color="brown", layer=2),
       dict(type="arrow", id="load", **{"from": [80, 9.5]}, to=[80, 17.5], width=1.2, color="red", layer=3),
       T("load_t", 86, 13, "load", color="red", align="left", bold=True)]
steps = [st("ground", "fade_in", 0, .6), st("pier_l", "grow", .4, .9), st("pier_r", "grow", .4, .9), st("arch", "draw_on", 1.4, 1.8),
         st("load", "draw_on", 3.6, .7), st("load_t", "fade_in", 3.8, .5)]
t0 = 4.8
for side, angs, px in (("l", [(262, 232), (226, 196)], 50), ("r", [(278, 308), (314, 344)], 110)):
    for i, (a, b) in enumerate(angs):
        i_ = f"f{side}{i}"; els.append(dict(type="arrow", id=i_, **{"from": pt(a)}, to=pt(b), width=1.0, color="red", layer=3)); steps.append(st(i_, "draw_on", t0 + i * .7, .6))
    i_ = f"f{side}p"; els.append(dict(type="arrow", id=i_, **{"from": [px, 46]}, to=[px, 71], width=1.0, color="red", layer=3)); steps.append(st(i_, "draw_on", t0 + 1.5, .8))
t0 = 7.8
for side, x0, x1, tx in (("l", 43, 34, 24), ("r", 117, 126, 136)):
    els += [dict(type="arrow", id=f"th{side}", **{"from": [x0, 60]}, to=[x1, 60], width=1.0, color="green", layer=3), T(f"th{side}_t", tx, 53, "outward thrust", color="green", size=3)]
    steps += [st(f"th{side}", "draw_on", t0, .7), st(f"th{side}_t", "fade_in", t0 + .3, .5)]
els.append(T("msg", 80, 83, "the load runs along the arch into the abutments", size=3.2, bold=True)); steps.append(st("msg", "fade_in", 9.0, .6))
save("1_roman_arch", dict(title="Roman arch: how the load travels", duration=11.5, label="Schematic, not to scale - not a historical record", elements=els, steps=steps))

# (ii) road layers
L = [("subgrade", 66, 10, "earth", "subgrade: compacted earth"), ("statumen", 58, 8, "stone", "statumen: large stones"), ("rudus", 50, 8, "sand", "rudus: rubble and gravel"),
     ("nucleus", 44, 6, "gold", "nucleus: fine gravel mix"), ("crusta", 40, 4, "gray", "summa crusta: paving")]
els, steps = [dict(type="rect", id=i, x=20, y=y, w=90, h=h, fill=c, color="ink", width=.3, layer=1) for i, y, h, c, _ in L], []
for n, (i, y, h, c, lab) in enumerate(L):
    els += [dict(type="polyline", id=f"ld{n}", points=[[110, y + h / 2], [114, y + h / 2]], width=.3, color="gray"), T(f"lb{n}", 116, y + h / 2, lab, size=3.2, align="left")]
    s = .5 + n * 1.3
    steps += [st(i, "grow", s, .9), st(f"ld{n}", "fade_in", s + .9, .3), st(f"lb{n}", "fade_in", s + .9, .4)]
els += [T("note", 65, 22, "layers are built from the bottom up", size=3.8, bold=True)]
steps += [st("note", "fade_in", 7.2, .6)]
save("2_roman_road_layers", dict(title="Cross-section of a Roman road", duration=9.5, label="Schematic, not to scale; layers simplified", elements=els, steps=steps))

# (iii) timeline
ev = [(30, "312 BC", "Aqua Appia"), (80, "144 BC", "Aqua Marcia"), (130, "52 AD", "Aqua Claudia")]
els = [dict(type="polyline", id="axis", points=[[15, 45], [145, 45]], width=1.0, color="ink"),
       dict(type="point", id="now", x=30, y=45, r=2.6, color="gold", fill="gold", layer=3)]
steps = [st("axis", "draw_on", .2, 1.2)]
for n, (x, dt, nm) in enumerate(ev):
    s = 1.6 + n * 2.5
    els += [dict(type="point", id=f"p{n}", x=x, y=45, r=1.6, color="ink", fill="paper", layer=2), T(f"d{n}", x, 35, dt, size=6, bold=True), T(f"n{n}", x, 56, nm, size=3.8)]
    steps += [st(f"p{n}", "appear", s, 0), st(f"d{n}", "fade_in", s, .5), st(f"n{n}", "fade_in", s + .3, .5)]
    if n: steps.append(st("now", "move", s - 1.2, 1.0, dx=50))
steps.append(st("now", "appear", 1.6, 0))
save("3_timeline", dict(title="Three aqueducts of Rome (demo dates)", duration=9.0, label="Schematic - dates are demo values, verify before use", elements=els, steps=steps))

# (iv) route
els = [dict(type="grid", id="grid", x=10, y=12, w=140, h=64, step=10, color="stone", width=.15, visible=True),
       dict(type="polyline", id="leg1", points=[[30, 58], [48, 44], [62, 40], [85, 30]], width=1.2, color="red", layer=2),
       dict(type="polyline", id="leg2", points=[[85, 30], [105, 36], [120, 50], [135, 58]], width=1.2, color="red", layer=2),
       dict(type="polyline", id="alt", points=[[30, 58], [60, 70], [100, 72], [135, 58]], width=.8, color="gray", dash=True, layer=1)]
steps = [st("leg1", "draw_on", 1.2, 1.8), st("leg2", "draw_on", 3.6, 1.8), st("alt", "draw_on", 6.2, 1.8)]
for n, (x, y, nm, dy) in enumerate([(30, 58, "Start", 6), (85, 30, "Midway", -6), (135, 58, "Port", 6)]):
    s = .3 + n * 2.1
    els += [dict(type="point", id=f"c{n}", x=x, y=y, r=2.2, color="ink", fill="gold", layer=3), T(f"cn{n}", x, y + dy, nm, size=4, bold=True)]
    steps += [st(f"c{n}", "fade_in", s, .4), st(f"cn{n}", "fade_in", s + .2, .4)]
els += [dict(type="polyline", id="lg1", points=[[15, 82], [25, 82]], width=1.2, color="red", visible=True), T("lgt1", 27, 82, "main route", size=2.8, align="left", visible=True),
        dict(type="polyline", id="lg2", points=[[62, 82], [72, 82]], width=.8, color="gray", dash=True, visible=True), T("lgt2", 74, 82, "alternative track", size=2.8, align="left", visible=True)]
save("4_route", dict(title="A route between three places", duration=9.5, label="Schematic: positions are illustrative, not a map", elements=els, steps=steps))

# (v) before / after
els = [dict(type="polyline", id="base", points=[[20, 70], [140, 70]], width=.8, color="ink", visible=True),
       dict(type="rect", id="b1", x=35, y=52, w=30, h=18, fill="stone", color="ink", width=.3), dict(type="rect", id="b2", x=95, y=24, w=30, h=46, fill="water", color="ink", width=.3),
       T("t1", 50, 76, "Before", size=4.5, bold=True), T("t2", 110, 76, "After", size=4.5, bold=True),
       dict(type="counter", id="c1", x=50, y=45, value=0, suffix=" units", size=6.5), dict(type="counter", id="c2", x=110, y=17, value=0, suffix=" units", size=6.5, color="green"),
       dict(type="arrow", id="arr", **{"from": [70, 60]}, to=[90, 44], width=1.2, color="red"), T("x25", 80, 36, "x 2.5", size=5, bold=True, color="red")]
steps = [st("t1", "fade_in", 0, .4), st("b1", "grow", .3, 1.0), st("c1", "fade_in", .3, .3), st("c1", "count", .3, 1.0, to=100),
         st("arr", "draw_on", 2.3, .8), st("x25", "fade_in", 2.8, .4), st("t2", "fade_in", 3.2, .4), st("b2", "grow", 3.4, 1.4), st("c2", "fade_in", 3.4, .3), st("c2", "count", 3.4, 1.4, to=250)]
save("5_before_after", dict(title="Before and after (demo numbers)", duration=8.0, label="Schematic comparison - numbers are placeholders, not data", elements=els, steps=steps))

# invalid on purpose
save("bad_example", dict(title="Bad spec", duration=5, elements=[
    dict(type="text", id="a", x=80, y=45, text="First label here", visible=True), dict(type="text", id="b", x=84, y=46, text="Second label here", visible=True),
    dict(type="rect", id="r", x=140, y=70, w=30, h=10, visible=True), dict(type="text", id="a", x=10, y=10, text="dup", visible=True),
    dict(type="water", id="w", x=10, y=10, w=20, h=20, level=0)],
    steps=[dict(id="aa", action="fade_in", start=1), dict(id="r", action="fill", start=1, to=.5), dict(id="b", action="fade_in", start=4.5, duration=1), dict(id="w", action="fill", start=1, to=.5)]))
save("bad_schema", dict(duration=5, elements=[dict(type="text", id="Tiny One", x=10, y=20, text="tiny", size=1.0), dict(type="blob", id="z")], steps=[dict(id="z", action="fill", start=1)]))
