"""Builds app/index.html from the template and its small data file.
    python3 app/build/build_app.py
"""
import pathlib
B = pathlib.Path(__file__).resolve().parent
html = (B / 'shell_tpl.html').read_text(encoding='utf-8').replace('__DATA__', (B / 'shell_data.json').read_text(encoding='utf-8'))
(B.parent / 'index.html').write_text(html, encoding='utf-8')
print('app/index.html written', len(html), 'bytes')
