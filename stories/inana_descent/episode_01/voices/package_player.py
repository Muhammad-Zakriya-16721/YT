"""Build offline blind comparisons from the four gain-matched listening WAVs."""
from base64 import b64encode
import json
from pathlib import Path
from subprocess import check_output, run

root = Path(__file__).resolve().parent
clips = {}
parts = []
frames = 0
for number in ('01', '02', '03', '04'):
    wav = root / 'listening' / (number + '.wav')
    source = ['ffmpeg', '-v', 'error', '-xerror', '-i', str(wav), '-ac', '1', '-ar', '44100']
    data = check_output(source + ['-f', 's24le', '-'])
    if parts:
        parts.append(bytes(3 * 44100))
        frames += 44100
    print(number, 'starts', frames / 44100)
    parts.append(data)
    frames += len(data) // 3
    clips[number] = 'data:audio/wav;base64,' + b64encode(wav.read_bytes()).decode()
template = (root / 'index.html').read_text()
target = "player.src='listening/'+id+'.wav';"
if template.count(target) != 1:
    raise ValueError('Check player template')
html = template.replace('const takes=', 'const clips=' + json.dumps(clips) + ';\nconst takes=')
with (root / 'auditions.html').open('x') as f:
    f.write(html.replace(target, 'player.src=clips[id];'))
run(['ffmpeg', '-v', 'error', '-n', '-f', 's24le', '-ar', '44100', '-ac', '1',
     '-i', '-', '-b:a', '192k', str(root / 'comparison.mp3')], input=b''.join(parts), check=True)
print('Total seconds', frames / 44100)
