"""Run once after unpacking: points every script at this folder instead of the original workspace.
    python3 set_root.py
"""
import os, pathlib
ROOT = str(pathlib.Path(__file__).resolve().parent)
OLD = {'/home/claude/': ROOT + '/', '/tmp/qm/quran-morphology/': ROOT + '/corpus/quran-morphology/'}
n = 0
for p in pathlib.Path(ROOT).rglob('*.py'):
    if p.name == 'set_root.py' or 'corpus' in p.parts: continue
    s = p.read_text(encoding='utf-8'); t = s
    for a, b in OLD.items(): t = t.replace(a, b)
    if t != s: p.write_text(t, encoding='utf-8'); n += 1
print('updated', n, 'scripts; root =', ROOT)
