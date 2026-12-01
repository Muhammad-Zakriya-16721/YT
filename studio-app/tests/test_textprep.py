import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from studio.textprep import *

def eq(a, b, m=""): assert a == b, f"{m}\n got:  {a!r}\n want: {b!r}"
# numbers
eq(int_to_words(0), "zero"); eq(int_to_words(476), "four hundred seventy-six"); eq(int_to_words(1200), "one thousand two hundred")
eq(int_to_words(1_000_000), "one million"); eq(int_to_words(2_050_300), "two million fifty thousand three hundred")
# years the way people say them
for n, w in [(1066, "ten sixty-six"), (1453, "fourteen fifty-three"), (1900, "nineteen hundred"), (1905, "nineteen oh five"),
             (2000, "two thousand"), (2005, "two thousand five"), (2010, "twenty ten"), (2023, "twenty twenty-three"),
             (476, "four seventy-six"), (105, "one oh five"), (26, "twenty-six"), (100, "one hundred"), (800, "eight hundred")]:
    eq(year_to_words(n) if n != 2005 else year_to_words(n), w, f"year {n}")
# ordinals
for n, w in [(1, "first"), (2, "second"), (3, "third"), (4, "fourth"), (5, "fifth"), (12, "twelfth"), (20, "twentieth"),
             (21, "twenty-first"), (100, "one hundredth"), (101, "one hundred first"), (30, "thirtieth")]:
    eq(ordinal_to_words(n), w, f"ordinal {n}")

def tts(t, pl=None): return " ".join(x.tts for x in prepare_text(t, pl))
def al(t, pl=None): return [w for x in prepare_text(t, pl) for w in x.align]
eq(tts("Rome fell in 476 CE, and Byzantium lived on."), "Rome fell in four seventy-six C E, and Byzantium lived on.")
eq(tts("He died in 26 BCE."), "He died in twenty-six B C E.")
eq(tts("About 476 soldiers died."), "About four hundred seventy-six soldiers died.", "counts stay full numbers")
eq(tts("The Battle of Hastings was in 1066."), "The Battle of Hastings was in ten sixty-six.")
eq(tts("He had 1500 soldiers."), "He had one thousand five hundred soldiers.", "quantity noun beats year")
eq(tts("About 1,200 men died."), "About one thousand two hundred men died.")
eq(tts("The 5th century and the 21st."), "The fifth century and the twenty-first.")
eq(tts("Pi is 3.14."), "Pi is three point one four.")
eq(tts("Taxes rose 15% in 100 BCE."), "Taxes rose fifteen percent in one hundred B C E.")
eq(tts("It cost $25."), "It cost twenty-five dollars.")
eq(tts("From 1066-1087 he ruled."), "From ten sixty-six to ten eighty-seven he ruled.")
eq(tts("Around c. 100 BCE it fell."), "Around circa one hundred B C E it fell.")
eq(tts("In 500 BC. Then Rome."), "In five hundred B C. Then Rome.", "era with trailing period keeps the period")
eq(tts("Dr. Smith met St. Peter."), "Doctor Smith met Saint Peter.")
# user pronunciation list: single, multi-word, phonemes, punctuation preserved
eq(tts("He met Zhang Qian, then left.", {"Zhang Qian": "Jahng Chyen"}), "He met Jahng Chyen, then left.")
eq(tts("Ferghana.", {"Ferghana": "Fur-gah-na"}), "Fur-gah-na.")
eq(tts("Say Ferghana now.", {"Ferghana": "{F ER1 G AA1 N AH0}"}), "Say {F ER1 G AA1 N AH0} now.")
eq(al("Say Ferghana now.", {"Ferghana": "{F ER1 G AA1 N AH0}"}), ["say", "ferghana", "now"], "phonemes align on written word")
eq(al("In 476 CE."), ["in", "four", "seventy", "six", "c", "e"])
# display tokens are preserved untouched for subtitles
eq([t.display for t in prepare_text('He said "476 CE."')], ["He", "said", '"476', 'CE."'])
# IPA entries: converted to phonemes when possible, bare IPA otherwise; alignment always uses the written word
eq(tts("He reached Ferghana at last.", {"Ferghana": "/ˈfɜːrɡənə/"}), "He reached {F ER1 G AH0 N AH0} at last.")
eq(al("He reached Ferghana.", {"Ferghana": "/ˈfɜːrɡənə/"}), ["he", "reached", "ferghana"])
eq(tts("Zhang Qian rode.", {"Zhang Qian": "/ʈʂɑŋ tɕjɛn/"}), "ʈʂɑŋ tɕjɛn rode.", "unknown IPA symbol: bare IPA fallback")
eq(al("Zhang Qian rode.", {"Zhang Qian": "/ʈʂɑŋ tɕjɛn/"}), ["zhang", "qian", "rode"])
# pause markers
ps = prepare_paragraph("First part. [pause 0.8s] Second part. [pause 1] [pause 0.5] Third.")
eq([(p.tts_text, p.pause_after) for p in ps], [("First part.", 0.8), ("Second part.", 1.5), ("Third.", 0.0)])
eq(prepare_paragraph("No pauses here.")[0].pause_after, 0.0)
eq(lead_pause("[pause 0.6s] Start."), 0.6); eq(lead_pause("Start."), 0.0)
eq(len(prepare_paragraph("[pause 1s]")), 0, "only a marker yields no parts")
eq(tts("In 2026 he left."), "In twenty twenty-six he left."); eq(tts("He died in 726 CE."), "He died in seven twenty-six C E.")
eq(tts("In the 5th-century church."), "In the fifth-century church."); eq(tts("The 1990s were long."), "The nineteen nineties were long.")
eq(tts("In the 1600s and the 480s."), "In the sixteen hundreds and the four eighties."); eq(tts("The 1st century BC."), "The first century B C.")
# every character of user text survives (nothing silently dropped) when no rules apply
src = "Caravans did not cross the desert as one road."
eq(tts(src), src)
print("textprep tests passed")
