# Colour Uthmani Hafs text by the 12 phenomena of Mushaf al-Tahajji.
import sys, re, html
sys.path.insert(0, '/home/claude/tajweed')
from engine import units, FAT, KAS, DAM, SHD, DAG, MADDAH, SW, SY, ZERO_ROUND, ZERO_RECT

COL = dict(jalala='#044f28', silent='#939598', short='#21409a', long='#00a651', sakin='#ed1c24', tanween='#00aeef',
           shadda='#6a3c00', wasl='#f7941d', qamari='#231f20', shamsi='#d5b700', marbuta='#92278f', maftuha='#c77eb5')
SUKS = {'\u0652', '\u06e1'}
TANS = {'\u064b', '\u0657', '\u064c', '\u065e', '\u064d', '\u0656'}

def vowel(u):
    for v in (FAT, KAS, DAM):
        if v in u.m: return v
    return None
def is_silent(u): return ZERO_ROUND in u.m or (u.l in 'اوي' and '\u0652' in u.m)
def bare(u): return not (set(u.m) - {'\u0654', '\u0655'})  # no harakat at all
def madd_after(c, n):
    """is letter n a madd letter after consonant c?"""
    if n is None or is_silent(n): return False
    v = vowel(c)
    if MADDAH in n.m and n.l in 'اوي': return True
    if n.l == 'آ': return True
    if n.l in 'اى' and (bare(n) or set(n.m) <= {DAG}) and v == FAT: return True
    if n.l == 'ى' and bare(n) and v == KAS: return True
    if n.l == 'و' and bare(n) and v == DAM: return True
    if n.l == 'ي' and bare(n) and v == KAS: return True
    return False

ROOT_T = ('نبات','موات','قوات','شتات','يقات','فرات','يهات','بيات','سبات','ثبات','صوات','بيوت')
def root_t(w):
    # every final open taa counts (the author's rule); only taa with tanween fath is left to the tanween
    u = w[-1] if w else None
    return u is not None and bool({'\u064b', '\u0657'} & set(u.m))

def word_units(w):
    """w: list of U. returns list of (kind, [U...])"""
    out = []; i = 0; n = len(w)
    txt = ''.join(u.l for u in w)
    jal = re.search('لله', txt)
    jstart = jend = -1
    if jal and (txt.endswith('لله') or re.search('لله(م)?$', txt)) and any(SHD in u.m for u in w[jal.start():jal.end()]):
        jstart = jal.start(); jend = n
        if jstart >= 1 and w[jstart-1].l == 'ٱ': jstart -= 1
    while i < n:
        u = w[i]; nx = w[i+1] if i + 1 < n else None
        if i == jstart:
            out.append(('jalala', w[i:jend])); i = jend; continue
        if is_silent(u) or ZERO_RECT in u.m:
            out.append(('silent', [u])); i += 1; continue
        if u.l == 'ٱ':
            out.append(('wasl', [u])); i += 1
            if nx is not None and nx.l == 'ل' and i + 1 < n:
                if bare(nx) and SHD in w[i+1].m:
                    out.append(('shamsi', [nx])); i += 1
                elif set(nx.m) & SUKS:
                    out.append(('qamari', [nx])); i += 1
            continue
        if u.l == 'ة':
            seg = [u]; i += 1
            if i < n and w[i].l == 'ا' and bare(w[i]): seg.append(w[i]); i += 1
            out.append(('marbuta', seg)); continue
        if SHD in u.m:
            seg = [u]; i += 1
            if set(u.m) & TANS:
                if i < n and w[i].l in 'اى' and bare(w[i]): seg.append(w[i]); i += 1
            elif i < n and w[i].l == 'ت' and i + 1 == n and set(w[i].m) & SUKS:
                pass
            elif SW in u.m or SY in u.m: pass
            elif i < n and madd_after(u, w[i]): seg.append(w[i]); i += 1
            # the shadda takes the syllable before it in the same word
            if out and out[-1][0] in ('short', 'sakin') and not (out[-1][0] == 'sakin' and set(out[-1][1][-1].m) & SUKS):
                prev = out.pop(); seg = prev[1] + seg
            out.append(('shadda', seg))
            if i < n and w[i].l == 'ت' and i + 1 == n and set(w[i].m) & SUKS:
                out.append(('maftuha', [w[i]])); i += 1
            continue
        if set(u.m) & TANS and u.l == 'ت' and i == n - 1 and out and out[-1][0] == 'long' and (out[-1][1][-1].l == 'ا' or DAG in out[-1][1][-1].m) and not root_t(w):
            out.append(('maftuha+tanween', [u])); i += 1; continue
        if set(u.m) & TANS:
            seg = [u]; i += 1
            if i < n and w[i].l in 'اى' and bare(w[i]): seg.append(w[i]); i += 1
            out.append(('tanween', seg)); continue
        v = vowel(u)
        if v or DAG in u.m:
            if DAG in u.m or SW in u.m or SY in u.m:
                seg = [u]; i += 1
                if i < n and MADDAH in w[i].m and w[i].l in 'اى': seg.append(w[i]); i += 1
                out.append(('long', seg)); continue
            if madd_after(u, nx):
                out.append(('long', [u, nx])); i += 2; continue
            # closed syllable: next letter has sukun, or is a bare consonant (hidden / merged sakin)
            if nx is not None and not is_silent(nx) and ((set(nx.m) & SUKS) or (bare(nx) and nx.l not in 'اىٱةآ')):
                if nx.l == 'ت' and i + 2 == n and set(nx.m) & SUKS:
                    out.append(('maftuha', [u, nx])); i += 2; continue
                nn = w[i+2] if i + 2 < n else None
                out.append(('sakin', [u, nx])); i += 2
                continue
            # feminine open taa at a word end after a long alif
            if u.l == 'ت' and i == n - 1 and out and out[-1][0] == 'long' and (out[-1][1][-1].l in 'ا' or DAG in out[-1][1][-1].m) and not root_t(w):
                out.append(('maftuha', [u])); i += 1; continue
            out.append(('short', [u])); i += 1; continue
        # a bare letter left over (e.g. word-initial sakin after a prefix)
        out.append(('sakin', [u])); i += 1
    # prefix + hamzat wasl (not of ال) + sakin letter: «فَٱرۡ» is one closed syllable «فَرْ»;
    # the prefix takes the sakin colour, the wasl keeps its own (author's rule)
    for j in range(len(out) - 2):
        if out[j][0] == 'short' and len(out[j][1]) == 1 and out[j+1][0] == 'wasl' and out[j+2][0] == 'sakin' and not vowel(out[j+2][1][0]):
            out[j] = ('sakin', out[j][1])
    return out

def color_html(text):
    parts = []
    for w in units(text, 0, 0):
        spans = []
        for kind, seg in word_units(w):
            if kind == 'maftuha+tanween':
                # Chrome paints a mark in its letter's colour, so the tanween mark is drawn by a clipped overlay copy
                # (mark below the letter: kasratan). Needs .tt/.ov/.ov-b/.base-b CSS from the page.
                u = seg[0]; t = html.escape(u.l + ''.join(u.m))
                spans.append(f'<span class="tt"><span class="base-b" style="color:{COL["maftuha"]}" data-k="maftuha">{t}</span><span class="ov ov-b" style="color:{COL["tanween"]}" data-k="tanween" aria-hidden="true">{t}</span></span>')
                continue
            t = ''.join(u.txt.replace('ـ', '') if u.l != 'ـ' else u.txt for u in seg)
            spans.append(f'<span style="color:{COL[kind]}" data-k="{kind}">{html.escape(t)}</span>')
        parts.append(''.join(spans))
    return ' '.join(parts)
