"""Copies the whole-Quran dictionary build (mujam2) into the app: data files and the embedded index.
    python3 sync_dictionary.py
"""
import pathlib, re, shutil
R = pathlib.Path(__file__).resolve().parent
for f in (R / 'mujam2' / 'd').glob('*.json'): shutil.copy(f, R / 'app' / 'd' / f.name)
src = (R / 'mujam2' / 'index.html').read_text(encoding='utf-8')
m = re.search(r'const D=\{.*?\};D\.T=\{\}', src, re.S)
p = R / 'app' / 'mujam-v9.html'; s = p.read_text(encoding='utf-8')
s = re.sub(r'const D=\{.*?\};D\.T=\{\}', lambda _: m.group(0), s, flags=re.S)
p.write_text(s, encoding='utf-8'); (R / 'app' / 'mujam.html').write_text(s, encoding='utf-8')
print('dictionary synced into app/')
