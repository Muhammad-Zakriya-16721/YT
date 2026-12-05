title: Voice settings
section: voice
How the cloned voice is generated for this video, how its captions are timed and how words are respelled.

Changing voice similarity, chunk size or a pronunciation makes the clips that depend on it stale and queues them again. Quality passes, pauses and caption timing do not.

**Speed.** The voice model has no speed setting (its documentation steers pace only through the style of the text), so there is no voice speed here. The 0.75 to 2 times speed on the Voice step is only for listening: it does not change the clip.

**Quality range.** VoxCPM's documentation recommends 4 to 30 passes and a similarity (cfg) of 1.0 to 3.0. The settings accept wider values; outside the recommended range the Voice step shows a note, because those values are untested with this app.

**Numbers and years.** They are always spoken in words (1453 becomes fourteen fifty-three), because the model is run without its own text normaliser. A switch that sent digits to the model would make it read them wrongly, so there is none. Use Pronunciation for a name or a word that needs a different reading.

**Seed.** The model does not take a seed, so the app sets random seeds before each clip as well as it can; the same seed does not promise the same audio. Keep the same seed when remaking keeps the number the clip was made with.

