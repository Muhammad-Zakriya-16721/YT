import sys, os, json, tempfile; sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from studio.spec import *
from studio.ass import build_ass, _bgr
from studio.subtitles import Word

def bad(section, data, needle):
    try: validate(section, data)
    except SpecError as e:
        assert needle in str(e), (needle, str(e)); return
    raise AssertionError(f"accepted bad {section}: {data}")

# defaults validate, every section has docs
st = validate("subtitle_style", {})
assert st.shift == 0.0 and st.max_chars == 42 and st.text_color == "#FFFFFF"
for s in SECTIONS:
    d = docs(s); assert f"# Section: {s}" in d and "RULES FOR THE AI" in d
assert "highlight_mode | one of \"word\" | \"karaoke\" | \"none\"" in docs("subtitle_style")
assert "box.opacity | number | min 0, max 1" in docs("subtitle_style"), docs("subtitle_style")
assert "scenes[].asset.licence" in docs("scene_plan"), docs("scene_plan")

# strict: typos, ranges, colours, enums
bad("subtitle_style", {"colour": "#fff"}, "colour")
bad("subtitle_style", {"shift": 0.5}, "shift")
bad("subtitle_style", {"text_color": "white"}, "#RRGGBB")
bad("subtitle_style", {"position": "left"}, "position")
bad("nonsense", {}, "unknown section")
assert validate("subtitle_style", {"text_color": "#ffcc00"}).text_color == "#FFCC00"

# licence rules: unknown licence blocked, CC-BY needs credit
A = dict(source="cleveland", id="2011.116", url="https://openaccess-cdn.clevelandart.org/x.jpg", licence="CC0")
validate("scene_plan", {"scenes": [{"paragraph": 1, "asset": A}]})
bad("scene_plan", {"scenes": [{"paragraph": 1, "asset": {**A, "licence": "CC-BY-NC"}}]}, "licence")
bad("scene_plan", {"scenes": [{"paragraph": 1, "asset": {**A, "licence": "CC-BY"}}]}, "credit line")
bad("scene_plan", {"scenes": [{"paragraph": 1, "asset": {**A, "url": "file:///etc/passwd"}}]}, "url")
bad("script", {"title": "x", "paragraphs": ["ok", "  "]}, "paragraph 2 is empty")

# paste box: envelope, list, bare data with default section, and readable errors
m = parse_paste(json.dumps({"section": "render", "name": "draft", "data": {"resolution": "480p"}}))
assert m[0][0] == "render" and m[0][2].resolution == "480p"
assert len(parse_paste(json.dumps([{"section": "render", "data": {}}, {"section": "subtitle_style", "data": {}}]))) == 2
assert parse_paste('{"fps": 24}', default_section="render")[0][2].fps == 24
for txt, needle in (("{oops", "not valid JSON"), ('{"fps": 24}', 'missing "section"'),
                    (json.dumps([{"section": "render", "data": {}}, {"section": "render", "data": {"crf": 99}}]), "[1]render.crf")):
    try: parse_paste(txt)
    except SpecError as e: assert needle in str(e), str(e)
    else: raise AssertionError(txt)

# ASS output
assert _bgr("#F2C14E") == "&H004EC1F2"
ws = [Word(w, 1 + i * 0.3, 1 + i * 0.3 + 0.25) for i, w in enumerate("Rome built roads that outlasted the empire itself".split())]
a = build_ass(ws, st)
assert "PlayResX: 1920" in a and "Style: Main,Inter,64" in a and a.count("Dialogue:") >= 1
assert "{\\k30}Rome" in a and "\\fad(80,80)" in a, a
a2 = build_ass(ws, validate("subtitle_style", {"highlight_mode": "none", "uppercase": True, "position": "top", "fade_ms": 0}))
assert "ROME" in a2 and "\\k" not in a2 and "\\fad" not in a2 and ",8," in a2.split("Style: Main")[1].splitlines()[0]
a3 = build_ass(ws, validate("subtitle_style", {"box": {"enabled": True}, "shift": 0.2}))
assert ",3," in a3.split("Style: Main")[1].splitlines()[0] and "0:00:01.20" in a3
assert "\\N" in build_ass([Word(w, i * 0.3, i * 0.3 + .25) for i, w in enumerate("one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen".split())], validate("subtitle_style", {"max_chars": 20}))
# braces in narration cannot inject ASS override tags
assert "{\\an" not in build_ass([Word("{\\an8}hi", 0, .3)], st).split("[Events]")[1].replace("{\\k", "").replace("{\\fad", "")
print("spec ok")
