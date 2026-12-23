"""يقطّع تسجيلًا طويلًا لدفعة من قائمة التسجيل إلى مقاطع مسمّاة.
الاستعمال: python3 cut.py <ملف الصوت> <رمز الدفعة مثل R3-1> [مجلد الإخراج]
يقرأ القارئ مقاطع الدفعة بالترتيب، وبين كل مقطعين سكتة (نحو ثانية).
"""
import sys, json, subprocess, os
import numpy as np

SR = 22050
HOP = 0.01


def load(path):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-ac', '1', '-ar', str(SR), '-f', 's16le', '-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.int16).astype(np.float32) / 32768


def segments(x, gap):
    h = int(SR * HOP)
    fr = x[:len(x) // h * h].reshape(-1, h)
    db = 20 * np.log10(np.sqrt((fr ** 2).mean(1)) + 1e-9)
    lo, hi = np.percentile(db, 10), np.percentile(db, 97)
    thr = lo + 0.3 * (hi - lo)
    on = db > thr
    segs, s = [], None
    for i, v in enumerate(on):
        if v and s is None: s = i
        if not v and s is not None: segs.append([s, i]); s = None
    if s is not None: segs.append([s, len(on)])
    g = int(gap / HOP); out = []
    for a, b in segs:
        if out and a - out[-1][1] < g: out[-1][1] = b
        else: out.append([a, b])
    return [(a * HOP, b * HOP) for a, b in out if (b - a) * HOP >= 0.12]


def fit(x, n):
    """يجرّب أطوال سكتات مختلفة حتى يطابق عدد المقاطع عدد البنود."""
    best = None
    for gap in [0.25, 0.3, 0.35, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0]:
        s = segments(x, gap)
        if len(s) == n + 1: s = s[1:]       # قرأ عنوان الدفعة في البداية
        if len(s) == n: return s, gap
        if best is None or abs(len(s) - n) < abs(len(best[0]) - n): best = (s, gap)
    return best


def main():
    src, code = sys.argv[1], sys.argv[2]
    out = sys.argv[3] if len(sys.argv) > 3 else '/home/claude/app/r'
    cats = json.load(open(os.path.join(os.path.dirname(__file__), 'recl.json')))
    items = [x for c in cats for x in c['i'] if x.get('b') == code]
    if not items: sys.exit(f'لا توجد دفعة بالرمز {code}')
    x = load(src)
    segs, gap = fit(x, len(items))
    rep = dict(code=code, expected=len(items), found=len(segs), gap=gap, ok=len(segs) == len(items), files=[])
    if rep['ok']:
        os.makedirs(out, exist_ok=True)
        for it, (a, b) in zip(items, segs):
            a = max(0, a - 0.06); b = min(len(x) / SR, b + 0.12)
            dst = os.path.join(out, it['f'] + '.mp3')
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{a:.3f}', '-to', f'{b:.3f}', '-i', src, '-ac', '1', '-ar', '44100',
                            '-af', 'afade=t=in:d=0.01,areverse,afade=t=in:d=0.03,areverse,loudnorm=I=-18:TP=-1.5:LRA=7',
                            '-b:a', '64k', dst], check=True)
            rep['files'].append(dict(f=it['f'], t=it['t'], dur=round(b - a, 2)))
    print(json.dumps(rep, ensure_ascii=False))


if __name__ == '__main__':
    main()
