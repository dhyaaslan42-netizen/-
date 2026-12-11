"""Word-synchronised Arabic captions. Each word appears on the frame its sound starts (CTC forced alignment)."""
import json, re, numpy as np, cv2
from engine import *

LEAD = 0.04          # show a word ~1 frame before the aligned onset so text never lags the voice
CAP_Y = 1255         # caption baseline centre (inside the Reels safe zone)
MAXW = 880          # keep clear of the right-hand UI column
SIZE = 80
GOLD = (242, 196, 92)
WHITE = (255, 255, 255)

# words (by display text, in order) that get the gold emphasis
EMPH = {'الـ١١', 'يطوّل…', 'انتهى', 'أعظم', 'لاعب', 'بالتاريخ…', 'بيعرفه', 'ليو', 'أشطرهم', 'نقص', 'بهرمون', 'النمو',
        'إبرة', 'ليلة', 'ألف', 'دولار', 'بيقدر', 'أصعب…', 'وقف', 'قبل', 'تسكّرت…', 'إسبانيا', 'المنديل', 'الثاني'}

FORCE_BREAK = {'المنديل'}

def disp(w):
    # drop sentence punctuation (، . :) from the on-screen word, keep ؟ and …
    return re.sub(r'[،.:]', '', w)

def build_groups(words):
    groups, cur = [], []
    f = font(FONT_AR, SIZE, 'Black')
    sp = f.getlength(' ', direction='rtl')
    def width(g): return sum(f.getlength(disp(x['w']), direction='rtl') for x in g) + sp * (len(g) - 1)
    for i, w in enumerate(words):
        if cur and (len(cur) >= 5 or width(cur + [w]) > MAXW):
            groups.append(cur); cur = []
        cur.append(w)
        nxt = words[i + 1] if i + 1 < len(words) else None
        brk = re.search(r'[،.:؟…]$', w['w']) is not None or w['w'] in FORCE_BREAK
        gap = nxt is not None and nxt['cs'] - w['ce'] > 0.35
        if brk or gap or nxt is None:
            # avoid a lonely 1-word group when the sentence continues straight on
            if not (len(cur) == 1 and not gap and nxt is not None and not re.search(r'[.؟…]$', w['w'])):
                groups.append(cur); cur = []
    if cur: groups.append(cur)
    return groups

class Captions:
    def __init__(self, path=f'{ROOT}/work/words_ctc.json'):
        self.words = json.load(open(path))
        sizes = [4, 2, 4, 3, 2, 3, 4, 4, 2, 4, 2, 3, 2, 2, 4, 2, 4, 2, 3, 4, 2, 3, 3, 2, 4, 4, 4, 4, 3, 4, 2, 3, 3, 2, 3, 3, 3]
        assert sum(sizes) == len(self.words), (sum(sizes), len(self.words))
        self.groups, i = [], 0
        for n in sizes: self.groups.append(self.words[i:i + n]); i += n
        f = font(FONT_AR, SIZE, 'Black')
        sp = f.getlength(' ', direction='rtl')
        self.layout = []
        for gi, g in enumerate(self.groups):
            items = []
            widths = [f.getlength(disp(w['w']), direction='rtl') for w in g]
            total = sum(widths) + sp * (len(g) - 1)
            x = W / 2 + total / 2  # RTL: first word on the right
            for w, wd in zip(g, widths):
                col = GOLD if disp(w['w']) in EMPH else WHITE
                tl = text_layer(disp(w['w']), SIZE, fill=col, shadow=0.85, blur=9, pad=40)
                items.append(dict(w=w, tl=tl, cx=x - wd / 2, t_on=w['cs'] - LEAD, t_end=w['ce'], emph=col == GOLD))
                x -= wd + sp
            t_start = items[0]['t_on']
            nxt = self.groups[gi + 1][0]['cs'] - LEAD if gi + 1 < len(self.groups) else 1e9
            t_off = min(nxt, g[-1]['ce'] + 0.9, 56.6)
            self.layout.append(dict(items=items, t0=t_start, t1=t_off, cut=nxt <= g[-1]['ce'] + 0.9))

    def draw(self, img, t):
        for L in self.layout:
            if not (L['t0'] - 0.01 <= t < L['t1'] + 0.2): continue
            # group fade-out only when it is not instantly replaced by the next group
            gout = 1.0 if L['cut'] else 1 - sstep(L['t1'], L['t1'] + 0.2, t)
            if L['cut'] and t >= L['t1']: continue
            for it in L['items']:
                if t < it['t_on']: continue
                k = clamp((t - it['t_on']) / 0.10)
                a = eout(k) * gout
                sc = 1.0 + 0.10 * (1 - eout(clamp((t - it['t_on']) / 0.16)))
                dy = 10 * (1 - eout(k))
                speaking = it['t_on'] <= t <= it['t_end'] + 0.05
                glow = 0.35 if (it['emph'] and speaking) else (0.12 if speaking else 0.0)
                blit_text(img, it['tl'], it['cx'], CAP_Y + dy, alpha=a, scale=sc, glow=glow)

    def onsets(self):
        return [it['t_on'] for L in self.layout for it in L['items']]

if __name__ == '__main__':
    c = Captions()
    for L in c.layout:
        print(f"{L['t0']:6.2f}-{L['t1']:6.2f}", ' '.join(disp(i['w']['w']) for i in L['items']))
