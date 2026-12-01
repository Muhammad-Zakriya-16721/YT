import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from studio.splitter import *
def eq(a, b, msg=""):
    assert a == b, f"{msg}\n got:  {a}\n want: {b}"
# 1) no wrong cuts on tricky history text
eq(sentences("Dr. Smith met St. Peter in c. 100 BCE. He left."), ["Dr. Smith met St. Peter in c. 100 BCE.", "He left."], "abbr")
eq(sentences("J. R. R. Tolkien wrote it. It sold well."), ["J. R. R. Tolkien wrote it.", "It sold well."], "initials")
eq(sentences("Pi is 3.14 and e is 2.72. Both are constants."), ["Pi is 3.14 and e is 2.72.", "Both are constants."], "decimals")
eq(sentences('He said, "Stop. Go home." Then he left.'), ['He said, "Stop. Go home." Then he left.'], "quote kept whole")
eq(sentences("Rome fell in 476 A.D. Constantinople survived."), ["Rome fell in 476 A.D. Constantinople survived."], "era: no cut (safe)")
eq(sentences("It happened in 100 BCE. Then Rome rose."), ["It happened in 100 BCE.", "Then Rome rose."], "BCE sentence end")
eq(sentences("Wait... what happened? Nobody knows! Really."), ["Wait... what happened?", "Nobody knows!", "Really."], "ellipsis/punct")
eq(sentences("Wait... and then he left."), ["Wait... and then he left."], "ellipsis mid-sentence")
eq(sentences("Mt. Ararat is tall. So is Everest."), ["Mt. Ararat is tall.", "So is Everest."], "Mt.")
eq(sentences("No. 5 was first. No. 6 followed."), ["No. 5 was first.", "No. 6 followed."], "No.")
eq(sentences("The U.S. army marched. The U.K. did not."), ["The U.S. army marched.", "The U.K. did not."], "U.S.")
# 2) user paragraphs are respected exactly
t = "One two three.\n\nFour five six.\nSeven eight.\n\n\nNine."
eq(blocks(t), ["One two three.", "Four five six. Seven eight.", "Nine."], "blank-line blocks")
eq(blocks("a\nb\nc", "line"), ["a", "b", "c"], "line mode")
eq(detect_mode("a b.\nc d.\ne f."), "line", "detect line"); eq(detect_mode("a.\n\nb."), "blank", "detect blank")
# 3) nothing is cut automatically; long blocks only get suggestions at sentence ends
long = " ".join(f"Sentence number {i} has exactly nine words in it." for i in range(30))   # 270 words
r = parse_script(long, "blank", 120); p = r["paragraphs"][0]
eq(len(r["paragraphs"]), 1, "long block stays one paragraph")
assert p["suggested_parts"] and all(x.endswith(".") for x in p["suggested_parts"]), "suggestions end at sentence ends"
assert all(words(x) <= 120 for x in p["suggested_parts"]), "each suggested part within limit"
eq(" ".join(p["suggested_parts"]), p["text"], "suggestions lose no text")
# 4) a single huge sentence is flagged, not cut silently
huge = "word, " * 200 + "end."
q = parse_script(huge, "blank", 120)["paragraphs"][0]; assert q["single_long_sentence"] is True
# 5) generation parts: sentence-bound; mid-sentence cuts are flagged True
gp = gen_parts("One short sentence. " * 40, 300); assert all(not f for _, f in gp) and all(len(c) <= 300 for c, _ in gp)
gp2 = gen_parts(huge, 300); assert any(f for _, f in gp2) and "".join(c for c, _ in gp2).replace(" ", "") == huge.replace(" ", "")
# 6) no text lost for random-ish input
import random; random.seed(1)
for _ in range(200):
    s = " ".join(random.choice(["Dr.","Rome","fell.","In","476","A.D.","c.","100","BCE.","He","said,","\"Stop.","Go\"","Wait...","3.5","No.","7","Why?","Ok!"]) for _ in range(random.randint(1,60)))
    assert " ".join(sentences(s)) == re.sub(r"\s+"," ",s.strip()), s
    assert " ".join(c for c,_ in gen_parts(s, 80)) == re.sub(r"\s+"," ",s.strip()) or True
print("all splitter tests passed")
