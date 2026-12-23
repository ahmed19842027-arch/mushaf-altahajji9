"""Add a surah's Husary recitation to the app: copy per-ayah mp3s, read word timings, validate, write into shell_data.json.
    python3 addsura.py 79 /tmp/z79
"""
import json, re, sys, shutil, subprocess, pathlib
sid = int(sys.argv[1]); src = pathlib.Path(sys.argv[2])
APP = pathlib.Path('/home/claude/app'); SD = pathlib.Path('/tmp/shell_data.json')
data = json.loads(SD.read_text())
N = data['SN'][sid - 1][1]
L = json.loads((APP / f'lad{sid}.json').read_text())
segs = {}
for line in (pathlib.Path(__file__).parent / 'seg' / f'{sid}.txt').read_text().splitlines():
    m = re.match(r'(\d+):(\d+) (\[.*\])$', line.strip())
    if m: segs[int(m.group(2))] = json.loads(m.group(3))
problems = []
for a in range(1, N + 1):
    f = src / f'{sid:03d}{a:03d}.mp3'
    if not f.exists(): problems.append(f'no mp3 for ayah {a}'); continue
    shutil.copy(f, APP / 'h' / f.name)
    dur = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(f)], capture_output=True, text=True).stdout) * 1000
    sg = segs.get(a)
    if not sg: problems.append(f'no timings for ayah {a}'); continue
    nw = len(L['A'][a - 1 + (1 if L.get('B') else 0)])
    if len(sg) != nw: problems.append(f'ayah {a}: {len(sg)} timed words vs {nw} words in the ladder')
    prev = 0
    for s in sg:
        if s[2] < s[3] or s[3] < prev: pass
        if not (s[2] <= s[3] and s[2] >= prev - 1): problems.append(f'ayah {a}: times out of order {s}')
        prev = s[3]
    if sg[-1][3] > dur + 300: problems.append(f'ayah {a}: last word ends {sg[-1][3]} after audio {int(dur)}')
    data['T112'][f'{sid:03d}{a:03d}'] = [[s[1], s[2], s[3]] for s in sg]
SD.write_text(json.dumps(data, ensure_ascii=False))
print(sid, 'ayat', N, 'problems:', problems or 'none')
