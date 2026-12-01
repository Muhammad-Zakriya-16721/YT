import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from studio import check, textprep
exp = lambda t: [w for p in textprep.prepare_paragraph(t) for w in p.align_words]
ok = lambda script, heard: check.compare(exp(script), heard)["ok"]
# same number, different reading -> NOT an error (the real false alarm from the integration run)
assert ok("for fifteen hundred years", "for 1,500 years")
assert ok("for fifteen hundred years", "for one thousand five hundred years")
assert ok("in nineteen fifty-three", "in 1953") and ok("in 1953", "in nineteen fifty three")
assert ok("in two thousand five", "in 2005") and ok("in two thousand twenty-six", "in 2026")
assert ok("it had twenty-five hundred men", "it had 2,500 men") and ok("about 2,500 kilometers", "about 2,500 kilometers")
assert ok("in 476 CE", "in 476 C E") and ok("in 1066", "in ten sixty six")
# different numbers are still caught
for s, h in (("for fifteen hundred years", "for fourteen hundred years"), ("in 1453", "in 1454"), ("in 1066", "in 1067"),
             ("for fifteen hundred years", "for 1,600 years"), ("in 476 CE", "in 477 CE"), ("two armies met", "three armies met")):
    assert not ok(s, h), (s, h)
# a missing word next to a number is still caught
assert not ok("for fifteen hundred long years", "for 1,500 years")
assert check.number_values(["fifteen", "hundred"]) == {1500} and 1953 in check.number_values("nineteen fifty three".split()) and 1905 in check.number_values("nineteen oh five".split())
print("number-equivalence tests passed")

# real data from the 2026-11-30 integration run (paragraph 5): Whisper wrote "1,500 years" for "fifteen hundred years" and "Vergana" for Ferghana
_script = "In the second century before the common era, the Han court sent an envoy named Zhang Qian into the unknown west. He expected to find allies against the nomads who raided the northern border. Instead he was captured, held for ten years, and married into the very people who held him. Yet he never gave up his orders, and in the end he escaped and pressed on across the mountains. What he brought home was worth more than any alliance. He had seen tall horses in Ferghana, grapes, alfalfa, and cities that traded in goods no one at court had ever heard of. Within a generation, caravans were following his route. That road, later called the Silk Road, would carry silk, ideas, and disease between empires for fifteen hundred years. The emperor saw the value at once. He sent armies to guard the passes and officials to tax the traffic, and the western regions slowly became part of the empire's economy. But the road was never one road. It was a web of tracks, wells, and markets, and no single power ever controlled all of it for long."
_heard = " In the second century, before the common era, the Han court sent an envoy named Zhang Qian into the unknown west. He expected to find allies against the nomads who raided the northern border. Instead, he was captured, held for 10 years, and married into the very people who held him. Yet he never gave up his orders, and in the end he escaped and pressed on across the mountains. What he brought home was worth more than any alliance. He had seen tall horses in Vergana, grapes, alfalfa, and cities that traded in goods no one at court had ever heard of. Within a generation, caravans were following his route. That road, later called the Silk Road, would carry silk, ideas, and disease between empires for 1,500 years. The emperor saw the value at once. He sent armies to guard the passes and officials to tax the traffic, and the western regions slowly became part of the empire's economy. But the road was never one road. It was a web of tracks, wells, and markets, and no single power ever controlled all of it for long."
r = check.compare([w for p in textprep.prepare_paragraph(_script) for w in p.align_words], _heard)
assert r["ok"] and r["hard"] == [] and [x for x in r["soft"] if "ferghana" in x[0]], r
print("real-run paragraph 5 regression passed")
