"""Writes d/groups.json: the dictionary's index (groups, display names, colours).
The app's «الظواهر» screen reads this file, so it always matches the dictionary. Run after build.py."""
import json, re, pathlib
H = pathlib.Path(__file__).resolve().parent
src = (H / 'index.html').read_text(encoding='utf-8')
D = json.loads(re.search(r'const D=(\{.*?\});D\.T=\{\}', src, re.S).group(1))
CC = json.loads(re.search(r'const CC=(\{.*?\})[,;]', (H / 'tpl.html').read_text(encoding='utf-8')).group(1))
for g, items in D['G']:
    for it in items:
        if isinstance(it, str) and it not in CC and it.startswith('ألف لينة'): CC[it] = '#00a651'
(H / 'd' / 'groups.json').write_text(json.dumps({'G': D['G'], 'NM': D['NM'], 'CC': CC}, ensure_ascii=False), encoding='utf-8')
print('d/groups.json:', sum(isinstance(i, str) for _, its in D['G'] for i in its), 'tables')
