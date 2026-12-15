"""Background music under narration, ducked while the narrator speaks (prototype, NOT wired into the app).

Gap it fills: notes/suggestions/effects_audio.md item (1) "background music + ducking under narration".
How: plain FFmpeg filters (already a dependency of the app), no new package and no model.
  music -> loop/trim to narration length -> base volume -> sidechaincompress keyed by the narration
  -> amix with the narration -> loudnorm.
Ideas from (read, not copied): mromidev/claude-animated-shorts templates/audio (MIT, ducking + loudness),
sarpstar/cinecode README (-14 LUFS mastering step). The -14 LUFS default is that README's number, not a
YouTube fact checked here.
Licence rule from the app (spec.py: music only "none" today, Content ID + licence risk): only pass music you
own or that is CC0. This file does not pick or download any music.
"""
import subprocess
import sys


def duck_mix(narration, music, out, music_db=-18.0, threshold=0.03, ratio=8.0,
             attack_ms=20, release_ms=400, lufs=-14.0, duck=True):
    """Write `out` (wav or m4a by extension). Returns the ffmpeg command list it ran."""
    base = f"[1:a]aloop=loop=-1:size=2e9,volume={music_db}dB[m]"
    if duck:
        graph = (f"{base};[0:a]asplit=2[n1][key];"
                 f"[m][key]sidechaincompress=threshold={threshold}:ratio={ratio}:attack={attack_ms}:release={release_ms}[md];"
                 f"[n1][md]amix=inputs=2:duration=first:normalize=0,loudnorm=I={lufs}:TP=-1.5:LRA=11[out]")
    else:   # used by the test to prove the ducking check fails without ducking
        graph = f"{base};[0:a][m]amix=inputs=2:duration=first:normalize=0,loudnorm=I={lufs}:TP=-1.5:LRA=11[out]"
    cmd = ["ffmpeg", "-v", "error", "-y", "-i", narration, "-i", music,
           "-filter_complex", graph, "-map", "[out]", "-ar", "48000", out]
    subprocess.run(cmd, check=True)
    return cmd


if __name__ == "__main__":
    if len(sys.argv) < 4:
        sys.exit("usage: duck_mix.py narration.wav music.wav out.wav")
    duck_mix(*sys.argv[1:4])
