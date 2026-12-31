# Ming voice audition · four original voices

Use [opening A](opening-a.txt) verbatim on [Ming-3.0-tts-tiny](https://huggingface.co/inclusionAI/Ming-3.0-tts-tiny). 68 words, about 31 seconds at 130 wpm. B is archived. The creator chose a mixed audition with a mature, warm, deep and intimate male storyteller as the lead. The final narrator is open. Codex chose two male and two female designs. Use anonymous numbered copies for first listening. Keep direction out of the spoken input.

| Take | Intended voice |
|---|---|
| 01 | Warm mature male, close and quietly mysterious |
| 02 | Warm mature female, low alto, quiet concern |
| 03 | Mature British male, measured documentary delivery |
| 04 | Mature female, clear and poised with restrained sadness |

See [audition.py](audition.py) for the exact public design descriptions. Keep text, seed and inference settings fixed. Listen to each without reading the key first. Record the number that holds attention through the last name, and the runner-up. Reject any skipped text, distracting pitch changes or unstable speaker identity before selecting production audio.

If the creator supplies an authorized narrator reference, use the supported reference mode and test continuity first. Do not assume voice design produces the same identity on another call. Keep the approved audio and its exact transcript privately for reproducibility, subject to usage rights. Compare the best candidate with [the return](return.txt), 87 words or about 40 seconds. Listen for recognition, gratitude, controlled anger and a believable refusal. Check whether the name is said the same way twice. No automatic full run.

Record the exact upstream and checkpoint revisions, task, parameters, take IDs, duration, peak GPU memory, generation time, delivery issue and selection. Compare matched loudness without music or pictures. Verify every word, especially Inana and Ninshubur. Test Ereshkigala, Neti, Enki, Dumuzid, Utu, Shara, Lulal, Uruk, Nippur, Eridu and lapis lazuli in context before batching. Keep any phonetic substitutions in a separate rendering copy.

For the first picture test, use the chosen opening through the first historical transition. Follow the measured voice. Confirm that the garment and drum identify Ninshubur, that the threat lands before the cut, and that the change to historical evidence is obvious. Use original placeholder cards until image rights are confirmed.

## First L4 results

All four readings used the same 68 words. Elapsed generation excludes setup and model loading. The speed column divides the input length by the whole WAV duration. Memory reflects PyTorch peak allocation during each call.

| Take | Audio seconds | Words/min | Generation seconds | Peak GiB |
|---|---:|---:|---:|---:|
| 01 | 21.4 | 191 | 217.9 | 17.52 |
| 02 | 20.6 | 198 | 112.3 | 17.43 |
| 03 | 20.4 | 200 | 114.6 | 17.42 |
| 04 | 20.3 | 201 | 114.9 | 17.42 |

All originals are 44.1 kHz. Take 04 measured −44.68 LUFS before matching. Use listening copies for comparison. Gain alone brought them to −21.93 through −21.91 LUFS with true peaks at or below −1.5 dBTP.

**Listening notes** · I heard the full opening and both mentions of Ninshubur in each preview. This does not settle historical pronunciation. Take 01 gives the opening warning room and is my first pick for the requested intimate male voice. Take 02 lets a breath hang after “comes back” and is my alternative. Take 03 moves quickly through the first sentence. Take 04 has more audible background noise and breaths after gain matching. No creator selection yet.

**Next test** · Keep the words intact. Give the listener time to connect the name with the woman before the demons ask for her. Compare a slower narrative read and the return passage using the selected voice as an authorized reference. Check identity and name consistency before extending the performance. The original 130 wpm planning assumption still needs a timed test.
