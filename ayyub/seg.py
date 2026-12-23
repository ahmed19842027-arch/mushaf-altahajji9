import json, sys, numpy as np, parselmouth
sys.path.insert(0, '/home/claude/mujam')
from boxes import segs_of

SR = 16000; HOP = 160  # 10 ms
snd = parselmouth.Sound('/home/claude/ayyub/a.wav')
x = snd.values[0]

# --- features -------------------------------------------------------------
def stft_logmel(x):
    n = 400; win = np.hanning(n)
    fr = np.lib.stride_tricks.sliding_window_view(np.pad(x, (n//2, n//2)), n)[::HOP] * win
    S = np.abs(np.fft.rfft(fr, 512)) ** 2
    f = np.fft.rfftfreq(512, 1/SR)
    mel = lambda h: 2595*np.log10(1+h/700)
    m = np.linspace(mel(60), mel(7600), 42); hz = 700*(10**(m/2595)-1)
    fb = np.zeros((40, len(f)))
    for i in range(40):
        l, c, r = hz[i:i+3]
        fb[i] = np.clip(np.minimum((f-l)/(c-l), (r-f)/(r-c)), 0, None)
    M = np.log(S @ fb.T + 1e-9)
    hf = np.log(S[:, f > 3500].sum(1)+1e-9) - np.log(S.sum(1)+1e-9)
    return M, hf, np.log(S.sum(1)+1e-9)

M, HF, E = stft_logmel(x)
T = len(E)
pitch = snd.to_pitch(time_step=0.01, pitch_floor=75, pitch_ceiling=400)
f0 = np.array([pitch.get_value_at_time(i*0.01) for i in range(T)])
voiced = ~np.isnan(f0)

def zs(v):
    return (v - v.mean()) / (v.std() + 1e-9)

# spectral change: distance between means of 40 ms either side
K = 4
cs = np.cumsum(np.vstack([np.zeros(40), M]), 0)
chg = np.zeros(T)
for t in range(K, T-K):
    a = (cs[t]-cs[t-K])/K; b = (cs[t+K]-cs[t])/K
    chg[t] = np.linalg.norm(a-b)
# energy dip: how far below the surrounding max (+-60 ms)
Es = np.convolve(E, np.ones(3)/3, 'same')
dip = np.array([max(Es[max(0,t-6):t+7].max()-Es[t], 0) for t in range(T)])
# rise in energy just after t (consonant -> vowel onset is after the boundary; we want the boundary at consonant onset)
fm = snd.to_formant_burg(time_step=0.01, max_number_of_formants=5, maximum_formant=5000)
F1 = np.array([fm.get_value_at_time(1, i*0.01) for i in range(T)]); F1 = np.nan_to_num(F1, nan=500)
F1s = np.convolve(F1, np.ones(5)/5, 'same')
fj = np.zeros(T); fj[K:-K] = np.abs(F1s[2*K:] - F1s[:-2*K])
ce = np.concatenate([[0], np.cumsum(Es)])
fall = np.zeros(T)
for t in range(K, T-K): fall[t] = (ce[t]-ce[t-K])/K - (ce[t+K]-ce[t])/K
score = zs(chg) + 0.6*zs(dip) + 0.6*zs(np.minimum(fj,400)) + 0.8*zs(np.clip(fall,-3,3))

from scipy.ndimage import median_filter
fr = (median_filter(HF, 5) > -4.0).astype(float)
cf = np.concatenate([[0], np.cumsum(fr)])
fon = np.zeros(T); foff = np.zeros(T)
for t in range(6, T-6):
    a_ = (cf[t]-cf[t-6])/6; b_ = (cf[t+6]-cf[t])/6
    fon[t] = max(b_-a_, 0); foff[t] = max(a_-b_, 0)
from scipy.ndimage import maximum_filter1d
fonW = maximum_filter1d(fon, 7); foffW = maximum_filter1d(foff, 7)
UF = set('سشصفثخ')
def bscore(bx, k, t):
    o = bx[k]; p = bx[k-1]
    sc = score[t]
    first = o['t'].lstrip('ٱ').lstrip('لۡ') if o['k']=='qamari+' else o['t']
    if first and first[0] in UF: sc += 4*fon[t]
    else: sc -= 5*fonW[t]
    pt = p['t'].rstrip('ْۡ')
    if p['t'][-1:] in 'ْۡ' and pt[-1:] in UF: sc += 4*foff[t]
    return sc

# --- the boxes ------------------------------------------------------------
q = json.load(open('/home/claude/q/package/dist/quran.json'))
AY = [(a['id'], a['text']) for a in q[113]['verses']]
# chunks found by silence detection (s): basmala, then 6 ayat
CH = [(2.54, 8.82), (9.63, 15.03), (15.91, 19.77), (20.62, 25.11), (26.10, 33.21), (34.19, 41.95), (43.07, 49.09)]

import re
HAR='\u064e\u064f\u0650'; SUK='\u06e1\u0652'; SH='\u0651'; TAN='\u064b\u064c\u064d'
IKH=set('تثجدذزسشصضطظفقك')
def wt(o, first_in_ayah, next_word):
    t=o['t']; k=o['k']; w=0.0
    if o.get('last')=='waqf':
        return 1.3
    w+=sum(t.count(c) for c in HAR)
    w+=0.7*sum(t.count(c) for c in TAN)
    for i,ch in enumerate(t):
        if ch==SH:
            w+= 7 if t[i-1] in 'نم' else 1.3
        if ch in SUK:
            base=t[i-1]
            if base in 'نم' and next_word and next_word[0] in IKH and i==len(t)-1: w+=6.7
            else: w+=0.7
    if t[-1] in 'نم' and next_word and next_word[0] in IKH: w+=6.7
    if t.startswith('ٱ'):
        w+= 0.8 if first_in_ayah else 0
    if re.search('[اوىي](?![\u064e-\u0652\u06e1\u0651])',t[1:]) or '\u0670' in t:
        w+= 7.5 if o.get('last')=='madd' else 1.2
    return max(w,0.6)

def boxes(text):
    out = []
    ws = text.split()
    for wi, w in enumerate(ws):
        sg = segs_of(w)
        for bi, s in enumerate(sg):
            txt = ''.join(w[i] for i in s[1])
            out.append(dict(w=wi, word=w, k=s[0], t=txt, nw=ws[wi+1] if wi+1<len(ws) else ''))
    # waqf on the last word: last box loses its vowel; the box before it gets the madd 'arid
    out[-1]['last'] = 'waqf'
    if len(out) > 1 and ('ا' in out[-2]['t'] or 'ي' in out[-2]['t'] or 'و' in out[-2]['t']):
        out[-2]['last'] = 'madd'
    return out

def align(c0, c1, bx, lam=2.5):
    a, b = int(c0*100), int(c1*100)
    n = len(bx)
    W = np.array([wt(o, i==0, o.get('nw')) for i,o in enumerate(bx)])
    exp = W / W.sum() * (b - a)
    # candidate boundaries: local maxima of score
    cand = sorted(set([t for t in range(a+5, b-5) if score[t] >= score[t-1] and score[t] >= score[t+1]] + [t for t in range(a+5,b-5) for v in (fon,foff) if v[t]>0.5 and v[t]>=v[t-1] and v[t]>=v[t+1]]))
    P = [a] + cand + [b]
    m = len(P)
    INF = 1e18
    D = np.full((n+1, m), INF); B = np.zeros((n+1, m), int)
    D[0, 0] = 0
    cum = np.concatenate([[0], np.cumsum(exp)])
    for k in range(1, n+1):
        for j in range(1, m):
            if k == n and j != m-1: continue
            if k < n and j == m-1: continue
            for i in range(j):
                if D[k-1, i] >= INF: continue
                d = P[j]-P[i]
                if d < 5: continue
                c = D[k-1, i] + lam*np.log(d/exp[k-1])**2 - (bscore(bx, k, P[j]) if j < m-1 else 0)
                if c < D[k, j]: D[k, j] = c; B[k, j] = i
    cuts = [m-1]
    for k in range(n, 0, -1): cuts.append(B[k, cuts[-1]])
    cuts = [P[j]/100 for j in reversed(cuts)]
    return cuts

if __name__ == '__main__':
    res = []
    for ai, (c0, c1) in enumerate(CH[1:]):
        aid, text = AY[ai]
        bx = boxes(text)
        cuts = align(c0, c1, bx)
        for o, s, e in zip(bx, cuts, cuts[1:]):
            o['s'], o['e'] = round(s, 2), round(e, 2)
        res.append(dict(a=aid, s=c0, e=c1, b=bx))
        print(aid, [round(x,1) for x in (lambda W:W/W.sum()*(c1-c0))(np.array([wt(o,i==0,o.get('nw')) for i,o in enumerate(bx)]))]);print(aid, ' '.join(f"{o['t']}[{o['s']:.2f}-{o['e']:.2f}]" for o in bx))
    json.dump(dict(res=res), open('/home/claude/ayyub/auto.json', 'w'), ensure_ascii=False)
    np.savez('/home/claude/ayyub/feat.npz', M=M, score=score, E=E, HF=HF, voiced=voiced)
