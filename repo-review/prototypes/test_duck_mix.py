"""Plain-script test (like studio-app/tests): python3 repo-review/prototypes/test_duck_mix.py
Narration = 4 kHz tone (far from 300 Hz so it does not leak into the measured band) ON 0-2 s and 4-6 s, silent 2-4 s and 6-8 s. Music = 300 Hz tone for 8 s.
Check: in the mix, the 300 Hz band is at least 6 dB quieter while the narrator speaks than in the gaps.
Mutation: the same check run with duck=False must FAIL (shows the check can catch a missing duck)."""
import os
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(__file__))
from duck_mix import duck_mix


def sh(*a):
    return subprocess.run(a, check=True, capture_output=True, text=True)


def band_rms_db(path, start, dur):
    r = sh("ffmpeg", "-v", "info", "-ss", str(start), "-t", str(dur), "-i", path,
           "-af", "bandpass=f=300:width_type=h:w=60,bandpass=f=300:width_type=h:w=60,lowpass=f=600,astats=metadata=0", "-f", "null", "-")
    vals = re.findall(r"RMS level dB:\s*(-?[\d.]+|-inf)", r.stderr)
    return float(vals[-1]) if vals and vals[-1] != "-inf" else -200.0


def make_inputs(d):
    nar, mus = os.path.join(d, "n.wav"), os.path.join(d, "m.wav")
    sh("ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=frequency=4000:duration=8:sample_rate=48000",
       "-af", "volume='if(lt(mod(t,4),2),1,0)':eval=frame", nar)
    sh("ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=frequency=300:duration=8:sample_rate=48000", mus)
    return nar, mus


def drop_db(out):
    speak = (band_rms_db(out, 0.6, 1.2) + band_rms_db(out, 4.6, 1.2)) / 2
    gap = (band_rms_db(out, 2.6, 1.2) + band_rms_db(out, 6.6, 1.2)) / 2
    return gap - speak


def main():
    with tempfile.TemporaryDirectory() as d:
        nar, mus = make_inputs(d)
        ok_out, bad_out = os.path.join(d, "ducked.wav"), os.path.join(d, "plain.wav")
        duck_mix(nar, mus, ok_out)
        duck_mix(nar, mus, bad_out, duck=False)
        good, bad = drop_db(ok_out), drop_db(bad_out)
        dur = float(sh("ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", ok_out).stdout)
        print(f"music drop while speaking: ducked {good:.1f} dB, no-duck {bad:.1f} dB; output {dur:.2f} s")
        fails = 0
        if good < 6.0: print("FAIL: ducked mix drops music < 6 dB"); fails += 1
        if bad >= 6.0: print("FAIL: mutation not caught (no-duck mix also drops >= 6 dB)"); fails += 1
        if abs(dur - 8.0) > 0.1: print("FAIL: output length is not the narration length"); fails += 1
        print("PASS" if not fails else f"{fails} FAILED")
        sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
