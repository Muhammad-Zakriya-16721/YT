"""Scratch generator: expands 4 recipes into engine JSON (the JSON is the real artefact). Run: python3 make_recipes.py"""
import json, math, os
HERE = os.path.dirname(os.path.abspath(__file__))

def pol(cx, cy, r, ang):
    a = math.radians(ang); return [round(cx + r * math.cos(a), 2), round(cy + r * math.sin(a), 2)]

def voussoir(cx, cy, r_in, r_out, a0, a1):
    """Wedge stone between angles a0..a1 (deg, y down); 3 points per arc so the curve is close to true."""
    m = (a0 + a1) / 2
    return [pol(cx, cy, r_out, a0), pol(cx, cy, r_out, m), pol(cx, cy, r_out, a1),
            pol(cx, cy, r_in, a1), pol(cx, cy, r_in, m), pol(cx, cy, r_in, a0)]

def dump(name, d):
    els = ",\n".join("  " + json.dumps(e, separators=(", ", ": ")) for e in d["elements"])
    stp = ",\n".join("  " + json.dumps(s, separators=(", ", ": ")) for s in d["steps"])
    head = {k: v for k, v in d.items() if k not in ("elements", "steps")}
    h = json.dumps(head, indent=1)[:-2]
    open(os.path.join(HERE, name + ".json"), "w").write(f'{h},\n "elements": [\n{els}\n ],\n "steps": [\n{stp}\n ]\n}}\n')

def T(id, x, y, text, size=3.4, color="ink", bold=True, align="center", layer=6):
    return dict(type="text", id=id, x=x, y=y, text=text, size=size, color=color, bold=bold, align=align, layer=layer)

# ---------------------------------------------------------------- 1. arch: how load travels
def arch():
    cx, cy, ri, ro, n = 80, 48, 23, 30, 9
    els = [dict(type="rect", id="ground", x=24, y=76, w=112, h=4, fill="earth", color="brown", layer=0),
           dict(type="rect", id="pier_l", x=45, y=cy, w=12, h=28, fill="stone", color="brown", layer=1),
           dict(type="rect", id="pier_r", x=103, y=cy, w=12, h=28, fill="stone", color="brown", layer=1)]
    st = [dict(id="ground", action="fade_in", start=0.0, duration=0.5), dict(id="pier_l", action="fade_in", start=0.2, duration=0.5),
          dict(id="pier_r", action="fade_in", start=0.2, duration=0.5)]
    step = 180 / n
    for i in range(n):
        key = i == n // 2
        els.append(dict(type="polygon", id=f"s{i}", points=voussoir(cx, cy, ri, ro, 180 + i * step, 180 + (i + 1) * step),
                        fill="gold" if key else "sand", color="brown", width=0.4, layer=2))
    # stones go in from both springers up to the keystone, one pair every 0.6 s
    order = [(0, 8), (1, 7), (2, 6), (3, 5), (4,)]
    for k, grp in enumerate(order):
        for i in grp:
            st.append(dict(id=f"s{i}", action="fade_in", start=0.9 + 0.6 * k, duration=0.4))
    els += [T("key_t", cx, 36, "keystone", 3.4, "brown"),
            dict(type="arrow", id="key_a", **{"from": [80, 32], "to": [80, 26.4]}, color="brown", width=0.6, layer=6)]
    st += [dict(id="key_t", action="fade_in", start=3.5, duration=0.4), dict(id="key_a", action="draw_on", start=3.5, duration=0.4)]
    els += [dict(type="arrow", id="load", **{"from": [80, 9.5], "to": [80, 17.2]}, color="red", width=1.3, layer=6),
            T("load_t", 86, 13, "load from above", 3.4, "red", align="left")]
    st += [dict(id="load", action="draw_on", start=4.5, duration=0.6), dict(id="load_t", action="fade_in", start=4.8, duration=0.4)]
    rm = (ri + ro) / 2   # force path: along the middle of the stones, keystone -> springer -> straight down the pier
    els += [dict(type="arc", id="path_l", cx=cx, cy=cy, r=rm, start=270, end=180, color="red", width=0.9, layer=5),
            dict(type="arc", id="path_r", cx=cx, cy=cy, r=rm, start=270, end=360, color="red", width=0.9, layer=5),
            dict(type="arrow", id="down_l", **{"from": [cx - rm, cy], "to": [cx - rm, 74]}, color="red", width=0.9, layer=5),
            dict(type="arrow", id="down_r", **{"from": [cx + rm, cy], "to": [cx + rm, 74]}, color="red", width=0.9, layer=5),
            T("path_t", 80, 66, "stones press on each other", 3.4, "red")]
    st += [dict(id="path_l", action="draw_on", start=5.7, duration=1.6), dict(id="path_r", action="draw_on", start=5.7, duration=1.6),
           dict(id="down_l", action="draw_on", start=7.3, duration=0.8), dict(id="down_r", action="draw_on", start=7.3, duration=0.8),
           dict(id="path_t", action="fade_in", start=6.0, duration=0.5)]
    els += [dict(type="arrow", id="thr_l", **{"from": [44, 62], "to": [34, 62]}, color="green", width=1.1, layer=6),
            dict(type="arrow", id="thr_r", **{"from": [116, 62], "to": [126, 62]}, color="green", width=1.1, layer=6),
            T("thr_t", 28, 53, "outward", 3.2, "green", align="center"), T("thr_t2", 132, 53, "thrust", 3.2, "green"),
            T("msg", 80, 83.6, "so the piers and ground must push back", 3.2, "ink", layer=7)]
    st += [dict(id="thr_l", action="draw_on", start=8.7, duration=0.6), dict(id="thr_r", action="draw_on", start=8.7, duration=0.6),
           dict(id="thr_t", action="fade_in", start=9.0, duration=0.4), dict(id="thr_t2", action="fade_in", start=9.0, duration=0.4),
           dict(id="path_t", action="fade_out", start=9.6, duration=0.4), dict(id="msg", action="fade_in", start=10.2, duration=0.5)]
    dump("1_arch_load_path", dict(title="Roman arch: how the load travels", duration=12.5, elements=els, steps=st,
                                  label="Schematic, not to scale - simplified"))

# ---------------------------------------------------------------- 2. layered build-up (road cross-section)
def layers():
    X0, X1 = 14, 100
    # (id, label, y_top, h, fill, texture kind)
    L = [("sub", "subgrade: earth", 62, 10, "earth", None), ("stat", "statumen: large stones", 52, 10, "#c9c2b0", "stones"),
         ("rud", "rudus: gravel in mortar", 42, 10, "sand", "gravel"), ("nuc", "nucleus: fine layer", 34, 8, "sand", "fine"),
         ("sum", "summa crusta: paving", 28, 6, "stone", "slabs")]
    els, st, t = [], [], 0.3
    rnd = lambda k: (math.sin(k * 12.9898) * 43758.5453) % 1     # fixed pseudo-random so the JSON is reproducible
    for lid, lab, y, h, fill, tex in L:
        els.append(dict(type="rect", id=lid, x=X0, y=y, w=X1 - X0, h=h, fill=fill, color="brown", width=0.4, layer=1))
        st.append(dict(id=lid, action="grow", start=t, duration=0.8))
        n = 0
        if tex == "stones":      # 5 big irregular stones
            for j in range(5):
                x = X0 + 4 + j * 16.5; els.append(dict(type="polygon", id=f"{lid}{j}", points=[[x, y + 8.6], [x + 1.5, y + 2.2], [x + 8, y + 1.4], [x + 13.5, y + 3.2], [x + 14, y + 8.6]],
                                                       fill="stone", color="brown", width=0.3, layer=2)); n += 1
        elif tex == "gravel":
            for j in range(10):
                els.append(dict(type="point", id=f"{lid}{j}", x=round(X0 + 5 + (j % 5) * 17 + rnd(j) * 6, 1), y=round(y + 2.5 + (j // 5) * 5 + rnd(j + 9) * 2, 1), r=round(0.8 + rnd(j + 3) * 0.7, 1), fill="brown", color="brown", width=0.2, layer=2)); n += 1
        elif tex == "fine":
            for j in range(8):
                els.append(dict(type="point", id=f"{lid}{j}", x=round(X0 + 6 + j * 10.5 + rnd(j + 5) * 3, 1), y=round(y + 2.5 + (j % 2) * 3 + rnd(j + 2), 1), r=0.5, fill="brown", color="brown", width=0.2, layer=2)); n += 1
        elif tex == "slabs":
            for j in range(4):
                els.append(dict(type="rect", id=f"{lid}{j}", x=X0 + 1 + j * 21.5, y=y + 0.6, w=20, h=h - 1.2, fill="white", color="brown", width=0.3, layer=2)); n += 1
        for j in range(n):
            st.append(dict(id=f"{lid}{j}", action="fade_in", start=round(t + 0.7, 2), duration=0.4))
        els.append(T(lid + "_t", X1 + 5, y + h / 2, lab, 3.2, "ink", align="left"))
        st.append(dict(id=lid + "_t", action="fade_in", start=round(t + 0.5, 2), duration=0.4))
        t += 1.7
    # traffic load spreading down through the layers
    els.append(dict(type="arrow", id="ld0", **{"from": [57, 14], "to": [57, 27]}, color="red", width=1.2, layer=6))
    els += [dict(type="arrow", id="ld1", **{"from": [57, 33], "to": [38, 61]}, color="red", width=0.7, layer=6),
            dict(type="arrow", id="ld2", **{"from": [57, 33], "to": [76, 61]}, color="red", width=0.7, layer=6),
            dict(type="arrow", id="ld3", **{"from": [57, 33], "to": [57, 61]}, color="red", width=0.7, layer=6),
            T("ld_t", 63, 18, "wheel load", 3.2, "red", align="left")]
    st += [dict(id="ld0", action="draw_on", start=9.2, duration=0.6), dict(id="ld_t", action="fade_in", start=9.5, duration=0.4)]
    for k in ("ld1", "ld2", "ld3"):
        st.append(dict(id=k, action="draw_on", start=10.0, duration=1.0))
    els.append(T("msg", 80, 80, "each layer spreads the load wider", 3.2, "ink", layer=7))
    st.append(dict(id="msg", action="fade_in", start=11.3, duration=0.5))
    dump("2_road_layers_buildup", dict(title="Road cross-section: built from the bottom up", duration=13.5, elements=els, steps=st,
                                       label="Schematic, thicknesses not to scale"))

# ---------------------------------------------------------------- 3. timeline with moving marker and counters
def timeline():
    x0, x1, y = 20, 140, 52
    span = 363.0                                   # 312 BC -> AD 52, no year zero
    xm = x0 + 168 / span * (x1 - x0)
    ev = [("a", x0, "312 BC", "Aqua Appia"), ("b", xm, "144 BC", "Aqua Marcia"), ("c", x1, "AD 52", "Aqua Claudia")]
    els = [dict(type="polyline", id="axis", points=[[12, y], [148, y]], color="ink", width=1.0, layer=1)]
    st = [dict(id="axis", action="draw_on", start=0.0, duration=1.0)]
    for k, (i, x, d, name) in enumerate(ev):
        els += [dict(type="point", id="dot" + i, x=round(x, 2), y=y, r=2.3, fill="paper", color="ink", width=0.8, layer=3),
                T("date" + i, round(x, 2), 28, d, 5.5, "ink"), T("name" + i, round(x, 2), 62, name, 3.4, "brown")]
    for i, x, d, name in ev:
        els.append(dict(type="polyline", id="ld" + i, points=[[round(x, 2), 33], [round(x, 2), 48.5]], color="stone", width=0.3, dash=True, layer=1))
    els += [dict(type="polyline", id="brk1", points=[[x0, 47], [x0, 44.5], [round(xm, 2), 44.5], [round(xm, 2), 47]], color="water", width=0.7, layer=2),
            dict(type="polyline", id="brk2", points=[[round(xm, 2), 47], [round(xm, 2), 44.5], [x1, 44.5], [x1, 47]], color="red", width=0.7, layer=2),
            dict(type="counter", id="cnt1", x=round((x0 + xm) / 2, 2), y=37, value=0, suffix=" years", size=6, color="water"),
            dict(type="counter", id="cnt2", x=round((xm + x1) / 2, 2), y=37, value=0, suffix=" years", size=6, color="red"),
            dict(type="point", id="mark", x=x0, y=y, r=3.2, fill="gold", color="ink", width=0.6, layer=5),
            T("msg", 80, 76, "gaps between the three dates are not equal", 3.4, "ink", layer=7)]
    # timeline: dot a -> marker travels -> dot b -> marker travels -> dot c
    st += [dict(id="dota", action="fade_in", start=0.9, duration=0.4), dict(id="lda", action="fade_in", start=0.9, duration=0.4), dict(id="datea", action="fade_in", start=0.9, duration=0.4), dict(id="namea", action="fade_in", start=1.2, duration=0.4),
           dict(id="mark", action="appear", start=1.4),
           dict(id="mark", action="move", start=2.2, duration=1.8, dx=round(xm - x0, 2), dy=0),
           dict(id="brk1", action="draw_on", start=2.2, duration=1.8), dict(id="cnt1", action="fade_in", start=2.2, duration=0.3), dict(id="cnt1", action="count", start=2.2, duration=1.8, to=168),
           dict(id="dotb", action="fade_in", start=3.9, duration=0.4), dict(id="ldb", action="fade_in", start=3.9, duration=0.4), dict(id="dateb", action="fade_in", start=3.9, duration=0.4), dict(id="nameb", action="fade_in", start=4.2, duration=0.4),
           dict(id="mark", action="move", start=5.4, duration=2.0, dx=round(x1 - xm, 2), dy=0),
           dict(id="brk2", action="draw_on", start=5.4, duration=2.0), dict(id="cnt2", action="fade_in", start=5.4, duration=0.3), dict(id="cnt2", action="count", start=5.4, duration=2.0, to=195),
           dict(id="dotc", action="fade_in", start=7.3, duration=0.4), dict(id="ldc", action="fade_in", start=7.3, duration=0.4), dict(id="datec", action="fade_in", start=7.3, duration=0.4), dict(id="namec", action="fade_in", start=7.6, duration=0.4),
           dict(id="msg", action="fade_in", start=8.6, duration=0.5)]
    dump("3_timeline_three_dates", dict(title="Three dates on one line, to scale", duration=11.0, elements=els, steps=st,
                                        label="Demo dates for layout only - verify before use"))

# ---------------------------------------------------------------- 4. before / after: flat beam vs arch
def before_after():
    els = [dict(type="polyline", id="div", points=[[80, 12], [80, 76]], color="stone", width=0.4, dash=True, layer=1, visible=True),
           T("h_l", 40, 14, "BEFORE: flat beam", 3.8, "brown"), T("h_r", 120, 14, "AFTER: arch", 3.8, "brown")]
    st = [dict(id="h_l", action="fade_in", start=0.2, duration=0.4)]
    # left
    els += [dict(type="rect", id="lp1", x=12, y=52, w=10, h=24, fill="stone", color="brown", layer=1), dict(type="rect", id="lp2", x=58, y=52, w=10, h=24, fill="stone", color="brown", layer=1),
            dict(type="rect", id="beam", x=8, y=43, w=64, h=9, fill="sand", color="brown", layer=2),
            dict(type="arrow", id="l_load", **{"from": [40, 22], "to": [40, 41]}, color="red", width=1.3, layer=5), T("l_load_t", 47, 27, "load", 3.4, "red", align="left"),
            dict(type="polyline", id="crack", points=[[40, 52], [38.8, 49.5], [41.2, 47.5], [39.6, 45.2], [40.6, 43.6]], color="ink", width=0.6, layer=4),
            dict(type="arrow", id="l_t1", **{"from": [39, 56], "to": [28, 56]}, color="red", width=1.0, layer=5), dict(type="arrow", id="l_t2", **{"from": [41, 56], "to": [52, 56]}, color="red", width=1.0, layer=5),
            T("l_t", 40, 63, "pulled apart", 3.2, "red")]
    st += [dict(id="lp1", action="fade_in", start=0.4, duration=0.5), dict(id="lp2", action="fade_in", start=0.4, duration=0.5), dict(id="beam", action="fade_in", start=0.8, duration=0.5),
           dict(id="l_load", action="draw_on", start=1.6, duration=0.6), dict(id="l_load_t", action="fade_in", start=1.9, duration=0.3),
           dict(id="l_t1", action="draw_on", start=2.6, duration=0.6), dict(id="l_t2", action="draw_on", start=2.6, duration=0.6), dict(id="l_t", action="fade_in", start=2.9, duration=0.4),
           dict(id="crack", action="draw_on", start=3.4, duration=0.8)]
    # right
    cx, cy, ri, ro, n = 120, 52, 18, 25, 7
    els += [dict(type="rect", id="rp1", x=92, y=cy, w=10, h=24, fill="stone", color="brown", layer=1), dict(type="rect", id="rp2", x=138, y=cy, w=10, h=24, fill="stone", color="brown", layer=1)]
    st += [dict(id="h_r", action="fade_in", start=5.2, duration=0.4), dict(id="rp1", action="fade_in", start=5.3, duration=0.5), dict(id="rp2", action="fade_in", start=5.3, duration=0.5)]
    for i in range(n):
        els.append(dict(type="polygon", id=f"a{i}", points=voussoir(cx, cy, ri, ro, 180 + i * 180 / n, 180 + (i + 1) * 180 / n), fill="gold" if i == n // 2 else "sand", color="brown", width=0.4, layer=2))
        st.append(dict(id=f"a{i}", action="fade_in", start=5.8 + 0.25 * min(i, n - 1 - i), duration=0.3))
    rm = (ri + ro) / 2
    els += [dict(type="arrow", id="r_load", **{"from": [120, 19], "to": [120, 25.5]}, color="red", width=1.3, layer=5),
            dict(type="arc", id="r_pl", cx=cx, cy=cy, r=rm, start=270, end=180, color="green", width=0.9, layer=5), dict(type="arc", id="r_pr", cx=cx, cy=cy, r=rm, start=270, end=360, color="green", width=0.9, layer=5),
            dict(type="arrow", id="r_dl", **{"from": [cx - rm, cy], "to": [cx - rm, 74]}, color="green", width=0.9, layer=5), dict(type="arrow", id="r_dr", **{"from": [cx + rm, cy], "to": [cx + rm, 74]}, color="green", width=0.9, layer=5),
            T("r_t", 120, 63, "pressed together", 3.2, "green"), T("msg", 80, 83.6, "same stone, same load: only the shape changes", 3.2, "ink", layer=7)]
    st += [dict(id="r_load", action="draw_on", start=7.4, duration=0.4),
           dict(id="r_pl", action="draw_on", start=8.0, duration=1.4), dict(id="r_pr", action="draw_on", start=8.0, duration=1.4), dict(id="r_dl", action="draw_on", start=9.4, duration=0.6), dict(id="r_dr", action="draw_on", start=9.4, duration=0.6),
           dict(id="r_t", action="fade_in", start=9.6, duration=0.4), dict(id="msg", action="fade_in", start=10.4, duration=0.5)]
    dump("4_before_after_beam_arch", dict(title="Same gap, same load, two shapes", duration=12.5, elements=els, steps=st,
                                          label="Schematic, not to scale - simplified"))

if __name__ == "__main__":
    arch(); layers(); timeline(); before_after()
