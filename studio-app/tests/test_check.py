import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from studio.check import compare
from studio.textprep import prepare_text

def exp(t, pl=None): return [w for k in prepare_text(t, pl) for w in k.align]
t = "In the second century BCE, Zhang Qian rode west. He returned in 126 BCE."
# natural Whisper writing (BCE, digits) matches our spoken form: no false alarm
r = compare(exp(t), "In the second century BCE, Zhang Qian rode west. He returned in 126 BCE.")
assert r["ok"] and r["hard"] == [] and r["soft"] == [], r
# a real miss is hard
r = compare(exp(t), "In the second century BCE, Zhang Qian rode east. He returned in 126 BCE.")
assert not r["ok"] and r["hard"] == [["west", "east"]], r
# name spelled differently: soft note only, still ok
r = compare(exp("He reached Ferghana."), "He reached Fergana.")
assert r["ok"] and r["soft"] == [["ferghana", "fergana"]] and r["hard"] == [], r
# a skipped phrase and an invented phrase are both hard
assert not compare(exp("He was captured twice and returned."), "He was captured and returned.")["ok"]
assert not compare(exp("He was captured twice."), "He was captured twice and then he escaped.")["ok"]
# a pronunciation-list entry is applied to what was heard too
r = compare(exp("Say Ferghana.", {"Ferghana": "Fur-gah-na"}), "Say Fur-gah-na.", {"Ferghana": "Fur-gah-na"}); assert r["ok"], r
print("check tests passed")
