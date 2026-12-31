"""Verify the four downloaded originals, then create gain-matched listening copies."""
import array
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys


def measure(wav):
    result = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', str(wav),
                             '-af', 'loudnorm=print_format=json', '-f', 'null', '-'],
                            capture_output=True, text=True, check=True)
    info = json.loads(result.stderr[result.stderr.rindex('{'):])
    return float(info['input_i']), float(info['input_tp'])


def verify(folder):
    takes = []
    for name in ('01', '02', '03', '04'):
        wav = folder / (name + '.wav')
        report = json.loads(wav.with_suffix('.json').read_text())
        if report['take'] != name or hashlib.sha256(wav.read_bytes()).hexdigest() != report['sha256']:
            raise ValueError(f'Wrong take or checksum for {name}')
        pcm = array.array('f', subprocess.check_output([
            'ffmpeg', '-v', 'error', '-xerror', '-i', str(wav), '-ac', '1', '-f', 'f32le', '-']))
        if not pcm or not all(map(math.isfinite, pcm)):
            raise ValueError(f'Empty or invalid audio for {name}')
        if abs(len(pcm) / report['rate'] - report['seconds']) > 0.001:
            raise ValueError(f'Duration mismatch for {name}')
        loud, peak = measure(wav)
        if not all(map(math.isfinite, [loud, peak])):
            raise ValueError(f'No measurable sound for {name}')
        print(name, report['seconds'], loud, peak, 'stopped', report['stopped'])
        takes.append((wav, loud, peak))
    return takes


if __name__ == '__main__':
    folder = Path(sys.argv[1])
    takes = verify(folder)
    if len(sys.argv) == 3:
        out = Path(sys.argv[2])
        out.mkdir()
        target = min(-18, min(loud - peak - 1.5 for _, loud, peak in takes))
        for wav, loud, peak in takes:
            dest = out / wav.name
            subprocess.run(['ffmpeg', '-v', 'error', '-n', '-i', str(wav), '-af',
                            f'volume={target-loud}dB', '-c:a', 'pcm_s24le', str(dest)], check=True)
            level, new_peak = measure(dest)
            print(dest, level, new_peak)
            if abs(level-target) > 0.5 or new_peak > -1:
                raise ValueError(f'Check playback gain for {dest}')
