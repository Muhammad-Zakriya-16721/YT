#!/usr/bin/env python3
"""narration_stats.py: numbers for a narration script, printed next to the reference numbers the reader sessions measured.

Usage:  python3 -I skills/tools/narration_stats.py SCRIPT.json|SCRIPT.txt [--gap 0.6] [--cps 13.6] [--total-seconds S] [--json] [--no-ref]
  --total-seconds = real length of the finished audio (after the voice step): adds a measured words-per-minute line.
  .json = the app's script section ({"section":"script","data":{"paragraphs":[...]}}), or just {"data":..} / {"paragraphs":[...]}.
  .txt  = paragraphs separated by blank lines.
Standalone: standard library only, does not import the app. It reads the file and prints; it writes nothing.

What is MEASURED from the text: words, sentence lengths, runs, pause markers, quotes, address, devices.
What is an ESTIMATE: speaking time (characters / cps; 13.6 spoken characters per second is the app's default in
studio-app/studio/estimate.py DEFAULT_CPS, measured for one voice on Colab) + marker seconds + the between-paragraph gap
(app default 0.6 s, store.py new_project "pause"). It is NOT audio. Replace by the real durations after the voice step.
Flags marked "OUR PROPOSAL" are thresholds nobody measured: test by ear (skills/02-narration-craft.md section 12).
Tokenizing copies the readers' tools (notes/narration/tools/stats_pace_sentences.py) so the numbers are comparable.
"""
import json, re, statistics as st, sys

WORD = re.compile(r"[A-Za-z0-9’'\-]+")
SENT = re.compile(r'(?<=[.!?])["”]?\s+(?=["“A-Z0-9])')
PAUSE = re.compile(r"\[\s*pause\s+((?:\d+(?:\.\d+)?|\.\d+))\s*s?\s*\]", re.I)   # same shape as studio/textprep.py _PAUSE
OTHER_BRACKET = re.compile(r"\[[^\]]*\]")                                          # anything else in [..] would be spoken
TELL = re.compile(r"\b(?:was|were|felt|feels|feel|is|are|became|grew)\s+(?:very\s+|so\s+|really\s+|too\s+)?"
                  r"(?:sad|happy|angry|afraid|scared|terrified|anxious|nervous|relieved|disappointed|excited|furious|"
                  r"heartbroken|devastated|joyful|lonely|jealous|ashamed|proud|worried|frightened|upset)\b"
                  r"|\bwith\s+(?:fear|joy|rage|anger|grief|sorrow|sadness)\b", re.I)                   # OUR PROPOSAL list
LESSON = re.compile(r"\b(?:notice|remember|think about|look at|hold on to|keep in mind|consider|pay attention|read slowly|"
                    r"let each|count what|listen to what)\b", re.I)                                       # narrator tells the listener what to do with the text
SOURCE = re.compile(r"\b(?:the poem|the tablet|the text|the copy|one copy|scholars?|translators?|retellings?)\b", re.I)  # narrator talks about the source, not the story
PRON = {"he", "she", "they", "it", "i", "we", "you"}

# --- reference numbers measured by the reader sessions (captions of real narration; Hindi files excluded). Source file in each key.
REF = [
    # label, Gilgamesh (SUMMARY_narr-reader-1 / gilgamesh_deep_dive_history.md s3), History of Civ (history_of_civilization.md s3),
    #        Cleopatra (cleopatra_ai_simple_english.md s3), Craziest (SUMMARY_narr-reader-1)
    ("words per min, real audio, net", "136 (91-154 by scene)", "140 (126-149)", "116 (109-131)", "159 (147-173)"),
    ("sentence mean words", "13.8", "18.5", "6.5", "14.1"),
    ("sentence median words", "12", "17", "6", "12"),
    ("share under 8 words %", "27.1", "7.2", "71.0", "27"),
    ("share over 25 words %", "10.2", "19.0", "0.0", "10"),
    ("quoted speech share of words %", "22.5", "n/a", "n/a", "0.5"),
    ("narrator 'you' per 1000 words", "~0.3", "1.1", "8.4", "~9.8"),
    ("narrator questions per 1000 words", "0.14 (2 in body)", "0.56", "1.3", "0.55 (6)"),
    ("narrator comments", "~1 per 15 min", "~1 per 10 min", "4 (all meta)", "constant jokes"),
    ("pauses visible in captions", "5-10 s at part ends (>=8 s trusted)", "7-10 s at topic changes", "none", "none"),
]
PROVOST = [3, 6, 5, 5, 9, 5, 5, 5, 5, 5, 2, 9, 2, 3, 9, 11, 19, 31, 14]   # reader 4's count of a lecture's demo passage (kallaway_storytelling.md P3)


def load(path):
    raw = open(path, encoding="utf-8").read()
    if path.lower().endswith(".json"):
        d = json.loads(raw)
        d = d.get("data", d)
        paras = d["paragraphs"]
    else:
        paras = [re.sub(r"\s+", " ", b).strip() for b in re.split(r"\n\s*\n", raw.strip()) if b.strip()]
    return paras


def runs(vals, ok):
    """Longest run and count of runs of length >= 4 where ok(prev, cur) holds between neighbours."""
    best = cur = 1 if vals else 0
    n4, ln = 0, 1
    for a, b in zip(vals, vals[1:]):
        if ok(a, b):
            ln += 1
        else:
            if ln >= 4: n4 += 1
            ln = 1
        best = max(best, ln)
    if ln >= 4: n4 += 1
    return best, n4


def analyse(paras, gap=0.6, cps=13.6):
    pauses, mid_flags, bare, clean_paras = [], [], [], []
    for i, p in enumerate(paras, 1):
        for m in PAUSE.finditer(p):
            before = p[:m.start()].rstrip()
            at_edge = (not before) or (not p[m.end():].strip())
            ends_sentence = bool(re.search(r'[.!?…]["”’)]*$', before))
            pauses.append((i, float(m.group(1)), at_edge))
            if not (ends_sentence or at_edge):
                mid_flags.append(i)
        bare += [(i, x) for x in OTHER_BRACKET.findall(PAUSE.sub("", p))]
        t = OTHER_BRACKET.sub(" ", PAUSE.sub(" ", p))
        clean_paras.append(re.sub(r"\s+", " ", t).strip())
    text = " ".join(clean_paras).replace("“", '"').replace("”", '"')
    sents, per_para = [], []
    for p in clean_paras:
        s = [x.strip() for x in SENT.split(p.replace("“", '"').replace("”", '"')) if x.strip()]
        sents += s
        per_para.append(len(s))
    L = [len(WORD.findall(s)) for s in sents]
    words = sum(L)
    n = len(L)
    chars = sum(len(re.sub(r"\s+", " ", p)) for p in clean_paras)
    speech_s = chars / cps
    pause_s = sum(x[1] for x in pauses)
    gap_s = gap * max(0, len(paras) - 1)
    total_s = speech_s + pause_s + gap_s
    parts = text.split('"')
    quoted = sum(len(WORD.findall(x)) for x in parts[1::2]) if (text.count('"') % 2 == 0 and text.count('"') > 0) else None  # None = no quote marks or unbalanced
    narr = " ".join(parts[0::2]) if quoted is not None else text
    per1k = lambda c: round(1000 * c / words, 2) if words else 0
    firsts = [WORD.findall(s)[0].lower() for s in sents if WORD.findall(s)]
    frun = cur = 1
    for a, b in zip(firsts, firsts[1:]):
        cur = cur + 1 if a == b else 1
        frun = max(frun, cur)
    short_run, short_n4 = runs(L, lambda a, b: a < 8 and b < 8)
    sim_run, sim_n4 = runs(L, lambda a, b: abs(a - b) <= 2)                         # OUR PROPOSAL: within 2 words = "same length"
    first_w = [f for f in firsts]
    r = dict(
        paragraphs=len(paras), words=words, sentences=n, sentences_per_paragraph=round(n / len(paras), 1),
        sent_mean=round(st.mean(L), 1), sent_median=st.median(L), sent_sd=round(st.pstdev(L), 1), sent_max=max(L),
        share_lt8=round(100 * sum(x < 8 for x in L) / n, 1), share_le4=round(100 * sum(x <= 4 for x in L) / n, 1),
        share_gt25=round(100 * sum(x > 25 for x in L) / n, 1),
        longest_run_lt8=short_run, runs4_lt8=short_n4, longest_run_similar=sim_run, runs4_similar=sim_n4,
        pronoun_opener_pct=round(100 * sum(f in PRON for f in first_w) / n, 1), longest_same_first_word_run=frun,
        est_speech_s=round(speech_s), est_pause_marker_s=round(pause_s, 1), est_gap_s=round(gap_s, 1), est_total_min=round(total_s / 60, 1),
        est_wpm_net=round(words / (speech_s / 60)) if speech_s else 0, est_wpm_with_pauses=round(words / (total_s / 60)) if total_s else 0,
        markers=len(pauses), markers_per_min=round(len(pauses) / (total_s / 60), 2) if total_s else 0,
        marker_s_median=st.median([x[1] for x in pauses]) if pauses else 0, marker_s_max=max([x[1] for x in pauses], default=0),
        marker_pct_time=round(100 * pause_s / total_s, 1) if total_s else 0,
        markers_at_para_edge=sum(x[2] for x in pauses), markers_mid_sentence=len(mid_flags),
        unknown_brackets=[(i, b) for i, b in bare],
        quoted_pct=round(100 * quoted / words, 1) if (quoted is not None and words) else None,
        you_per_1k=per1k(len(re.findall(r"\b(?:you|your)\b", narr, re.I))), we_per_1k=per1k(len(re.findall(r"\b(?:we|us|our|let's)\b", narr, re.I))),
        questions_narrator=narr.count("?"), questions_per_1k=per1k(narr.count("?")),
        and_then=len(re.findall(r"\band then\b", text, re.I)), but_or_therefore=len(re.findall(r"(?:^|[.!?\"] )(?:But|Yet|However|Until|So)\b|\b(?:therefore|except)\b", text)),
        telling_emotion=len(TELL.findall(text)), lesson_phrases_per_1k=per1k(len(LESSON.findall(narr))), source_talk_per_1k=per1k(len(SOURCE.findall(narr))),
        digits_per_1k=per1k(len(re.findall(r"\b\d[\d,.]*\b", text))),
    )
    r["_L"] = L
    r["_para_words"] = [len(WORD.findall(p)) for p in clean_paras]
    return r


def show(r, ref=True):
    L = r.pop("_L"); pw = r.pop("_para_words")
    out = lambda k, note="": print(f"  {k:34s} {str(r[k]):>10s}  {note}")
    print(f"paragraphs {r['paragraphs']}, words {r['words']}, sentences {r['sentences']} ({r['sentences_per_paragraph']} per paragraph); words per paragraph min/median/max {min(pw)}/{st.median(pw)}/{max(pw)}")
    print("\nRHYTHM (measured; compare reference table below)")
    for k, note in [("sent_mean", ""), ("sent_median", ""), ("sent_sd", "same-length text has a small SD"), ("sent_max", ""),
                    ("share_lt8", "% of sentences under 8 words"), ("share_le4", "% of 4 words or fewer"), ("share_gt25", "% over 25 words"),
                    ("longest_run_lt8", "consecutive sentences under 8 words"), ("runs4_lt8", "runs of 4+ such sentences"),
                    ("longest_run_similar", "consecutive sentences within 2 words of each other (OUR PROPOSAL def.)"), ("runs4_similar", "runs of 4+ (OUR PROPOSAL def.)"),
                    ("pronoun_opener_pct", "% of sentences opening with he/she/they/it/I/we/you"), ("longest_same_first_word_run", "same first word in a row")]:
        out(k, note)
    print("\nPACE (ESTIMATE from characters; not audio)")
    for k, note in [("est_speech_s", "seconds of speech at the chosen chars/second"), ("est_pause_marker_s", "seconds from [pause N] markers"), ("est_gap_s", "between-paragraph gap x (paragraphs-1)"),
                    ("est_total_min", ""), ("est_wpm_net", "words per speech minute"), ("est_wpm_with_pauses", "words per minute incl. pauses and gaps")]:
        out(k, note)
    print("\nPAUSES")
    for k, note in [("markers", ""), ("markers_per_min", "per estimated minute"), ("marker_s_median", ""), ("marker_s_max", ""), ("marker_pct_time", "% of estimated time"),
                    ("markers_at_para_edge", "at a paragraph start or end"), ("markers_mid_sentence", "after a non-final-punctuation word (splits the audio into two takes)")]:
        out(k, note)
    if r["unknown_brackets"]:
        print(f"  !! text in [brackets] the app does NOT treat as a pause: it would be spoken aloud: {r['unknown_brackets'][:6]}")
    print("\nVOICE / DEVICES")
    if r["quoted_pct"] is None:
        print("  note: no (or unbalanced) quote marks, so 'you' and question counts include the characters' speech; check the hits by hand")
    for k, note in [("quoted_pct", "% of words inside double quotes (None = no quote marks, or unbalanced: speech is not marked in the text)"), ("you_per_1k", "narrator 'you', per 1000 words"), ("we_per_1k", ""),
                    ("questions_narrator", "question marks outside quotes"), ("questions_per_1k", ""), ("and_then", "'and then' (lecture: weak link between beats)"),
                    ("but_or_therefore", "sentence-initial But/Yet/However/Until/So + therefore/except"), ("telling_emotion", "'was sad / felt afraid' labels (word list is OUR PROPOSAL)"),
                    ("lesson_phrases_per_1k", "'notice / remember / think about / look at ...' per 1000"), ("source_talk_per_1k", "'the poem / the tablet / scholars ...' per 1000"),
                    ("digits_per_1k", "digit tokens per 1000 (History of Civ: ~13)")]:
        out(k, note)
    if "real_wpm_incl_pauses" in r:
        print(f"\nMEASURED from the real audio length: {r['real_wpm_incl_pauses']} words per minute including pauses (Gilgamesh 136 net, History 140, Cleopatra 116)")
    if L:
        print("\nsentence lengths in order (first 60):", L[:60])
    if ref:
        print("\nREFERENCE (reader sessions, real narration captions; sentence rules copied from the readers' scripts; different tokenizers differ by a few %)")
        h = ("metric", "Gilgamesh (told story)", "History of Civ.", "Cleopatra (simple Eng.)", "Craziest (list)")
        print("  " + " | ".join(h))
        for row in REF:
            print("  " + " | ".join(row))
        print("  Provost demo passage (lecture demo of rhythm), sentence lengths:", PROVOST, "(runs of ~5, one 19-31 word sentence)")
        print("  Sources: notes/narration/SUMMARY_narr-reader-1..4.md and the per-file notes. Hindi files give no numbers here.")


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a or a[0].startswith("-"):
        sys.exit(__doc__)
    opt = lambda f, d: float(a[a.index(f) + 1]) if f in a else d
    paras = load(a[0])
    res = analyse(paras, gap=opt("--gap", 0.6), cps=opt("--cps", 13.6))
    if "--total-seconds" in a:
        res["real_wpm_incl_pauses"] = round(res["words"] / (opt("--total-seconds", 0) / 60))
    if "--json" in a:
        res.pop("_L"); res.pop("_para_words")
        print(json.dumps(res, indent=1))
    else:
        show(res, ref="--no-ref" not in a)
