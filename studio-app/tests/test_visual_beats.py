import sys, os, json; sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from studio import timeline
from studio.visual import beats as B

HERE = os.path.dirname(os.path.abspath(__file__))
P1 = ("12:30 was the hour the crew met at St. Martin in Nîmes. [pause 1.5] They paid $5 for 1,000 stones. The water ran down the channel. "
      "The water ran down the hill, and the arches held it. Short one. Done.")
P2 = "In the long hard winter of that year the crew counted 1999. Men came to the river that morning, and they stayed there all night long."
P3 = "A single long sentence stays one beat, because nothing can be cut safely here."

bs = B.split_beats([P1, P2, P3])
assert [b.id for b in bs] == list(range(1, len(bs) + 1)) and [b.paragraph for b in bs][0] == 1
p1 = [b for b in bs if b.paragraph == 1]
assert len(p1) >= 3, p1
assert all("pause" not in b.text for b in bs)                                   # markers are not narration text
assert [b.tok0 for b in p1] == [sum(x.n_tok for x in p1[:i]) for i in range(len(p1))]   # tok0 = aligned tokens before the beat
words = B.words_of(P1)
assert sum(b.n_tok for b in p1) == len(words)                                   # 12:30 has no spoken form: not counted, kept out of the word list
assert not any(w[0].startswith("12:30") for w in words) and words[0][0] == "was"
# a sentence shorter than 2.5 s joins its neighbour; nothing crosses a paragraph
assert p1[1].text == "They paid $5 for 1,000 stones. The water ran down the channel." and p1[-1].text == "Short one. Done."   # 2.2 s sentence + neighbour; two short ones
assert [b.paragraph for b in bs] == sorted(b.paragraph for b in bs)
# sha ignores pause markers and punctuation, changes with the words
a = B.split_beats(["The crew met at dawn, near the river. They waited."])[0].sha
assert a == B.split_beats(["The crew met at dawn near the river [pause 2] ... They waited!"])[0].sha
assert a != B.split_beats(["The crew met at noon, near the river. They waited."])[0].sha and len(a) == 8
# sentence-wise tokens that do not add up (1999 is a year alone, a quantity before 'Men'): the paragraph stays ONE beat
b2 = [b for b in bs if b.paragraph == 2]
assert len(b2) == 1 and b2[0].tok0 == 0 and b2[0].n_tok == len(B.words_of(P2))
assert len([b for b in bs if b.paragraph == 3]) == 1
# anchors resolve to exactly tok0 under timeline.find_phrase, also for the repeated phrase "The water ran down"
tw = [[w[0], 0.5 * i, 0.5 * i + 0.4] for i, w in enumerate(words)]
cursor = 0
for b in p1:
    ph = B.anchor(b, tw, cursor)
    assert ph and timeline.find_phrase(tw, ph, cursor) == b.tok0, (b, ph)
    cursor = b.tok0 + 1
rep = [b for b in p1 if b.text.startswith("The water ran down the hill")]
assert rep and len(B.anchor(rep[0], tw, 0).split()) > 4                         # had to be extended past "The water ran down" to be unique
# no phrase can be built when the word list is shorter than the beat
assert B.anchor(p1[-1], tw[:2], 0) is None
# a leading '&' (normalises to nothing) is skipped, never mis-timed
w2 = B.words_of("Salt & pepper were traded. Tin came later in the year from far away.")
assert B.anchor_at(w2, 1, 0)[1] == 2
# demo script: one beat per paragraph, ids 1..6
demo = json.load(open(os.path.join(HERE, "..", "demo", "demo_script.json")))["data"]["paragraphs"]
db = B.split_beats(demo)
assert [b.id for b in db] == [1, 2, 3, 4, 5, 6] and [b.paragraph for b in db] == [1, 2, 3, 4, 5, 6]
print("visual beats: ok")
