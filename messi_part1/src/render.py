"""Main render: shot list + overlays + captions -> frames piped to ffmpeg."""
import sys, os, json, subprocess, numpy as np, cv2, math, time
from engine import *
from captions import Captions
from mapanim import render_map

TOTAL = 59.5
RAW = f'{ROOT}/assets/raw/'
CUES = []          # (time, kind, gain) sound cues collected while building the timeline
def cue(t, kind, gain=1.0): CUES.append((round(t, 3), kind, gain))

GEN = f'{ROOT}/assets/gen/'
def A(name):
    for d in (RAW, GEN):
        if name and os.path.exists(d + name): return d + name
    return None

# ------------------------------------------------------------------ shot list
# z: zoom start/end, f: focus start/end (normalised plate coords), fi/fo: fade in/out seconds
SHOTS = []
def shot(t0, t1, src, mode='fill', g='doc', z=(1.0, 1.08), f=((0.5, 0.5), (0.5, 0.5)), fi=0.25, fo=0.25, crop=None,
         dust=0.0, flicker=0.0, weave=0.0, maxz=1.45, fg_w=None, ease='io', fx=None, bg_dark=0.32, shutter=True):
    SHOTS.append(dict(t0=t0, t1=t1, src=src, mode=mode, g=g, z=z, f=f, fi=fi, fo=fo, crop=crop, dust=dust,
                      flicker=flicker, weave=weave, maxz=maxz, fg_w=fg_w, ease=ease, fx=fx or {}, bg_dark=bg_dark))
    if shutter and src and not src.startswith('@'): cue(t0, 'shutter', 0.55)

M2005 = 'Leo_messi_barce_2005.jpg'
M2007 = 'Lionel_Messi_31mar2007.jpg'
M2011 = 'Lionel_Messi_Player_of_the_Year_3,_2011.jpg'
M2018 = 'Lionel_Messi_20180626.jpg'
M2022 = 'Lionel_Messi_WC2022.jpg'
HERO = M2022 if A(M2022) else M2018

def first(*names):
    for n in names:
        if n.startswith('@') or A(n): return n
    return None

# HOOK 0 - 7.9 -------------------------------------------------------
shot(0.00, 3.18, M2005, g='archive', z=(3.1, 2.75), f=((0.44, 0.115), (0.44, 0.12)), fi=0.45, fo=0.12, dust=0.5, flicker=0.05, weave=0.6, maxz=1.0)
cue(0.0, 'impact_big', 0.9); cue(0.05, 'heartbeat_seq:0.35:7.4:0.95', 0.7)
OLD_FOOT = first('Newells_vs_central_en_el_parque_1974.jpg', 'Estadio_newells_1970.jpg', 'pitch_old.png')
shot(3.10, 5.90, OLD_FOOT, mode='fill', g='archive', z=(1.25, 1.12), f=((0.5, 0.72), (0.5, 0.7)), fi=0.12, fo=0.3, dust=0.9, flicker=0.07, weave=0.8)
cue(3.10, 'projector', 0.4)
shot(5.80, 8.12, M2005, mode='fill', g='archive', z=(1.0, 1.2), f=((0.5, 0.42), (0.47, 0.35)), fi=0.3, fo=0.12, dust=0.7, flicker=0.06, weave=0.6, maxz=1.25,
     fx=dict(drain=(6.6, 7.6), floor=0.5))
cue(6.762, 'impact', 1.0)

# SUPERHOOK 7.9 - 14.1 ------------------------------------------------
cue(7.25, 'riser:0.8', 0.5)
shot(8.04, 9.02, M2007, g='doc', z=(1.55, 1.68), f=((0.48, 0.28), (0.48, 0.27)), fi=0.06, fo=0.05, maxz=1.0, fx=dict(flash=8.04))
cue(8.04, 'whoosh', 0.7)
shot(9.00, 10.45, HERO, g='hero', z=(1.0, 1.32), f=((0.5, 0.32), (0.5, 0.28)), fi=0.04, fo=0.2, maxz=1.0, fx=dict(flash=9.0, punch=9.0))
cue(9.0, 'impact_big', 1.0); cue(9.0, 'whoosh_rev', 0.5)
shot(10.38, 13.9, M2011, g='bw', z=(1.05, 1.5), f=((0.55, 0.3), (0.6, 0.27)), fi=0.35, fo=0.7, maxz=1.2)
cue(12.443, 'impact_low', 0.8)

# BODY 1: Rosario 14.1 - 20.9 ----------------------------------------
ROS1 = first('Rosario_National_Flag_Memorial_View-20110510-RM-144139.jpg', 'Sunset_in_Rosario.jpg', 'city.png')
ROS2 = first('Calle_Córdoba_en_Rosario_en_2022.jpg', 'Sunset_in_Rosario.jpg', 'Ciudad_del_Rosario_de_Santa_Fe_(1858).jpg')
shot(13.20, 16.20, ROS1, g='warm', z=(1.3, 1.08), f=((0.42, 0.55), (0.5, 0.52)), fi=0.7, fo=0.25)
shot(16.05, 18.50, M2005, mode='fit', g='doc', z=(1.0, 1.1), f=((0.5, 0.5), (0.5, 0.46)), fi=0.25, fo=0.2, fg_w=0.78, maxz=1.15, bg_dark=0.22)
NEW1 = first('Estadio_newells_tribuna_1987.jpg', 'Estadio_newells_1970.jpg', 'pitch_newells.png')
shot(18.42, 21.0, NEW1, g='doc', z=(1.1, 1.3), f=((0.4, 0.4), (0.6, 0.45)), fi=0.15, fo=0.3, dust=0.3, weave=0.3)
cue(18.42, 'projector', 0.35)

# BODY 2: diagnosis + cost 20.9 - 34.8 --------------------------------
shot(20.70, 26.62, '@growth', fi=0.25, fo=0.25)
cue(20.905, 'heartbeat_seq:20.95:26.4:0.85', 0.85); cue(23.026, 'impact_low', 0.7)
MED = first('injection.jpg', 'somatropin.jpg', 'syringe.png')
shot(26.55, 30.15, MED, g='cold', z=(1.25, 1.05), f=((0.5, 0.5), (0.5, 0.5)), fi=0.12, fo=0.3)
cue(26.607, 'whoosh', 0.5); cue(27.2, 'riser:1.55', 0.45)
cue(28.807, 'impact_big', 0.9)
FACT = first('factory.jpg', 'Acindar.jpg', 'factory.png')
shot(30.05, 35.9, FACT, g='doc', z=(1.08, 1.32), f=((0.45, 0.55), (0.58, 0.55)), fi=0.3, fo=0.8, dust=0.2)
cue(32.888, 'impact_low', 0.55)

# REHOOK 34.8 - 38.6 ---------------------------------------------------
shot(35.45, 38.70, M2007, g='bw', z=(1.0, 1.55), f=((0.5, 0.33), (0.48, 0.27)), fi=0.25, fo=0.12, maxz=1.0, ease='lin', dust=0.3)
cue(35.729, 'impact_big', 1.0); cue(37.53, 'impact_low', 0.6)

# BODY 3: doors closing 38.6 - 47.1 ---------------------------------------
NEW2 = first('ColosoDelParque2026.jpg', 'Estadio_Marcelo_Bielsa.jpg', 'pitch_newells.png')
shot(38.55, 41.90, NEW2, g='doc', z=(1.35, 1.15), f=((0.5, 0.22), (0.5, 0.3)), fi=0.08, fo=0.2, fx=dict(drain=(40.25, 41.2)))
cue(38.61, 'whoosh', 0.55); cue(40.25, 'stamp', 0.8)
RIV1 = first('River_Plate_Supporters_1950s.jpg', 'Estadio_Monumental_River_Plate_1944.jpg', 'Reserva_de_River_1990.jpg', 'pitch_river.png')
RIV2 = first('Estadio_Monumental.jpg', 'Estadio_de_River_Plate.jpg', 'pitch_river.png')
shot(41.84, 43.95, RIV1, g='archive' if 'pitch' not in RIV1 else 'doc', z=(1.75, 1.5), f=((0.3, 0.3), (0.4, 0.35)), fi=0.08, fo=0.15, dust=0.4, weave=0.3)
shot(43.90, 45.80, RIV2, g='doc', z=(1.2, 1.1), f=((0.5, 0.75), (0.5, 0.7)), fi=0.12, fo=0.12, fx=dict(drain=(44.05, 45.0)))
shot(45.68, 47.20, 'doors.png', g='doc', z=(1.0, 1.22), f=((0.5, 0.48), (0.5, 0.48)), fi=0.08, fo=0.2, fx=dict(doors=(45.85, 46.33)))
cue(44.051, 'stamp', 0.7); cue(45.73, 'door_creak', 0.5); cue(46.33, 'door_slam', 1.0)

# map 47.1 - 49.85 ------------------------------------------------------------
shot(46.40, 49.95, '@map', fi=0.3, fo=0.2)
cue(46.5, 'riser:3.25', 0.55); cue(48.19, 'phone', 0.55); cue(48.77, 'impact', 0.75)

# CTA 49.85 - end -------------------------------------------------------------
NAP = first('napkin.jpg', 'napkin.png')
shot(49.80, 55.95, NAP, g='doc', z=(1.05, 1.6), f=((0.5, 0.56), (0.56, 0.5)), fi=0.15, fo=0.08, ease='lin', dust=0.25)
cue(49.85, 'paper', 0.6); cue(52.073, 'impact_low', 0.6); cue(53.6, 'riser:2.95', 0.6)
shot(55.90, TOTAL, M2005, mode='fit', g='archive', z=(1.0, 1.0), f=((0.5, 0.45), (0.5, 0.45)), fi=0.02, fo=0.9, maxz=1.05, fg_w=0.86, bg_dark=0.18,
     fx=dict(flash=55.9, freeze=56.35, frame=56.35))
cue(55.9, 'shutter', 1.0); cue(56.62, 'impact_big', 1.0)

# ------------------------------------------------------------------ overlays
OVL = []
def label(t0, t1, txt, x, y, size=44, sub=None, col=(255, 255, 255), align='c', snd='type'):
    OVL.append(dict(kind='label', t0=t0, t1=t1, txt=txt, x=x, y=y, size=size, sub=sub, col=col))
    if snd: cue(t0, snd, 0.55)
def tag(t0, t1, txt):
    OVL.append(dict(kind='tag', t0=t0, t1=t1, txt=txt)); cue(t0, 'tick', 0.4)

tag(0.35, 3.1, 'أرشيف  ·  برشلونة 2005')
if 'Newells_vs' in OLD_FOOT: tag(3.25, 5.85, 'أرشيف  ·  روساريو 1974')
tag(8.10, 8.98, '2007')
tag(9.05, 10.4, '2022' if HERO == M2022 else '2018')
label(14.25, 16.0, 'روساريو', 540, 520, size=92, sub='الأرجنتين')
OVL.append(dict(kind='latin', t0=14.6, t1=16.0, txt='32°57′S   60°39′W', x=540, y=690))
label(17.48, 18.4, 'ليونيل أندريس ميسي', 540, 470, size=60, sub='مواليد 24 حزيران 1987 · روساريو')
label(18.55, 20.85, 'نادي نيولز أولد بويز', 540, 470, size=62, sub='ملعب النادي · أرشيف 1987' if 'tribuna_1987' in NEW1 else 'روساريو · الأرجنتين')
OVL.append(dict(kind='stat', t0=28.807, t1=30.1, txt='1000$', sub='شهرياً'))
label(38.65, 41.8, 'نيولز أولد بويز', 540, 470, size=66, sub='توقّف عن دفع العلاج', snd='type')
OVL.append(dict(kind='strike', t0=40.25, t1=41.8, y=470, w=520))
label(41.95, 45.6, 'ريفر بليت', 540, 470, size=72, sub='بوينس آيرس', snd='type')
OVL.append(dict(kind='strike', t0=44.05, t1=45.6, y=470, w=360))
OVL.append(dict(kind='maplabels', t0=46.95, t1=49.95))
OVL.append(dict(kind='end', t0=56.62, t1=TOTAL))
cue(56.62, 'whoosh', 0.6)

# ------------------------------------------------------------------ procedural plates (graphics, not archival)
def growth_plate(t, k):
    """Stylised growth-chart graphic (illustrative, no patient data)."""
    img = np.zeros((H, W, 3), np.float32) + np.array([0.06, 0.075, 0.095], np.float32)
    img += (np.linspace(0.05, 0, H, dtype=np.float32)[:, None, None] * np.array([0.2, 0.4, 0.6], np.float32))
    ov = np.zeros((H, W), np.float32); ov2 = np.zeros((H, W), np.float32)
    x0, x1, y0, y1 = 140, 940, 1040, 380
    for i in range(9):
        y = int(lerp(y0, y1, i / 8)); cv2.line(ov2, (x0, y), (x1, y), 0.25, 1, cv2.LINE_AA)
    for i in range(11):
        x = int(lerp(x0, x1, i / 10)); cv2.line(ov2, (x, y0), (x, y1), 0.25, 1, cv2.LINE_AA)
    ages = np.linspace(0, 1, 120)
    draw = clamp((t - 20.7) / 1.4)
    for p, a in [(0.15, 0.45), (0.5, 0.75), (0.85, 0.45)]:
        ys = y0 - (y0 - y1) * (0.12 + 0.75 * (1 - np.exp(-2.2 * ages)) * (0.82 + 0.25 * p))
        n = max(2, int(len(ages) * draw))
        pts = np.stack([lerp(x0, x1, ages[:n]), ys[:n]], 1)
        cv2.polylines(ov, [np.round(pts * 4).astype(np.int32)], False, a, 3, cv2.LINE_AA, shift=2)
    # patient line drops away from the curves after "نقص"
    d2 = clamp((t - 22.75) / 1.6)
    if d2 > 0:
        n = max(2, int(80 * d2))
        a2 = ages[:n]
        ys = y0 - (y0 - y1) * (0.12 + 0.75 * (1 - np.exp(-2.2 * a2)) * 0.78 - 0.33 * np.clip(a2 - 0.25, 0, 1) ** 1.6)
        pts = np.stack([lerp(x0, x1, a2), ys], 1)
        red = np.zeros((H, W), np.float32)
        cv2.polylines(red, [np.round(pts * 4).astype(np.int32)], False, 1.0, 5, cv2.LINE_AA, shift=2)
        cv2.circle(red, tuple(np.round(pts[-1] * 4).astype(np.int32)), 4 * 9, 1.0, -1, cv2.LINE_AA, shift=2)
        rc = np.array([0.95, 0.25, 0.2], np.float32)
        img += cv2.GaussianBlur(red, (0, 0), 9)[..., None] * rc * 0.8
        img = img * (1 - red[..., None]) + rc * red[..., None]
    gc = np.array([0.75, 0.72, 0.62], np.float32)
    img += ov2[..., None] * gc * 0.5 + ov[..., None] * gc
    img += cv2.GaussianBlur(ov, (0, 0), 6)[..., None] * gc * 0.25
    # ECG strip at the top that pulses with the heartbeat
    e = np.zeros((H, W), np.float32)
    xs = np.arange(60, 1020, 2)
    ph = (t * 1.25) % 1.0
    beat = lambda u: 120 * np.exp(-((u - 0.5) * 60) ** 2) - 40 * np.exp(-((u - 0.54) * 50) ** 2) + 18 * np.exp(-((u - 0.75) * 14) ** 2)
    u = ((xs - 60) / 960 * 2.2 + 0.0) % 1.0
    ys = 1260 + 0 * xs - beat(u)
    head = ((t - 20.9) * 520) % 960 + 60
    alpha = np.clip(1 - ((head - xs) % 960) / 700, 0, 1)
    for j in range(len(xs) - 1):
        if alpha[j] > 0.02:
            cv2.line(e, (int(xs[j]), int(ys[j])), (int(xs[j + 1]), int(ys[j + 1])), float(alpha[j]), 2, cv2.LINE_AA)
    e = np.roll(e, -500, 0)  # place the ECG high in frame (y≈760)
    ec = np.array([0.3, 0.95, 0.75], np.float32)
    img += cv2.GaussianBlur(e, (0, 0), 5)[..., None] * ec * 0.5 + e[..., None] * ec * 0.8
    return img

GROWTH_TXT = None
def draw_growth_text(img, t):
    global GROWTH_TXT
    if GROWTH_TXT is None:
        GROWTH_TXT = dict(a=text_layer('العمر', 30, var='Bold', fill=(170, 170, 160), shadow=0, pad=10),
                          b=text_layer('الطول', 30, var='Bold', fill=(170, 170, 160), shadow=0, pad=10),
                          )
    a = sstep(21.0, 21.6, t)
    blit_text(img, GROWTH_TXT['a'], 540, 1085, alpha=a * 0.9)
    blit_text(img, GROWTH_TXT['b'], 975, 360, alpha=a * 0.9)

def procedural(src, t, s):
    if src == '@black': return np.zeros((H, W, 3), np.float32)
    if src == '@growth':
        img = growth_plate(t, 0); draw_growth_text(img, t); return img
    if src == '@map':
        img, pos, k = render_map(t, s['t0'] + 0.05, s['t1'] - 0.2, None)
        s['_mappos'] = pos
        return img
    # fallback for a missing asset (never in the final cut: render refuses to export with these)
    img = np.zeros((H, W, 3), np.float32) + 0.04
    tl = text_layer('MISSING ' + src, 40, FONT_LAT, None, ar=False)
    blit_text(img, tl, W / 2, H / 2)
    return img

# ------------------------------------------------------------------ overlay drawing
TL_CACHE = {}
def tlc(key, *a, **k):
    if key not in TL_CACHE: TL_CACHE[key] = text_layer(*a, **k)
    return TL_CACHE[key]

def draw_overlays(img, t):
    for o in OVL:
        if not (o['t0'] <= t < o['t1']): continue
        k_in = eout(clamp((t - o['t0']) / 0.35)); k_out = 1 - sstep(o['t1'] - 0.3, o['t1'], t)
        a = k_in * k_out
        if o['kind'] == 'tag':
            tl = tlc(('tag', o['txt']), o['txt'], 30, FONT_AR, 'Bold', fill=(235, 225, 200), shadow=0.6, blur=6, pad=16)
            cx = W - 110 - tl['ink'][0] / 2
            # thin rule + text, top right inside the safe zone
            y = 300
            img[y + 30:y + 32, int(cx - tl['ink'][0] / 2):int(cx + tl['ink'][0] / 2)] = img[y + 30:y + 32, int(cx - tl['ink'][0] / 2):int(cx + tl['ink'][0] / 2)] * (1 - 0.6 * a) + 0.85 * 0.6 * a
            blit_text(img, tl, cx, y, alpha=a * 0.92)
        elif o['kind'] == 'label':
            tl = tlc(('lab', o['txt'], o['size']), o['txt'], o['size'], FONT_AR, 'Black', fill=o['col'], shadow=0.8, blur=12, pad=40)
            # letter-by-letter feel: reveal with a horizontal wipe from right to left (RTL)
            wipe = eout(clamp((t - o['t0']) / 0.45))
            sub = None
            blit_text_wipe(img, tl, o['x'], o['y'], a, wipe)
            if o['sub']:
                ts = tlc(('sub', o['sub']), o['sub'], 32, FONT_AR, 'SemiBold', fill=(225, 205, 150), shadow=0.8, blur=8, pad=20)
                ka = sstep(o['t0'] + 0.25, o['t0'] + 0.6, t) * k_out
                blit_text(img, ts, o['x'], o['y'] + o['size'] * 0.75 + 26 + 8 * (1 - ka), alpha=ka)
                # gold rule between title and subtitle
                rw = int(150 * eout(clamp((t - o['t0'] - 0.15) / 0.5)))
                y = int(o['y'] + o['size'] * 0.62)
                img[y:y + 3, o['x'] - rw:o['x'] + rw] = img[y:y + 3, o['x'] - rw:o['x'] + rw] * (1 - a) + np.array([0.95, 0.77, 0.36], np.float32) * a
        elif o['kind'] == 'strike':
            p = eout(clamp((t - o['t0']) / 0.25))
            x1 = 540 + o['w'] / 2; x0 = x1 - o['w'] * p
            y = o['y'] - 4
            cv2.line(img, (int(x1), y + 6), (int(x0), y - 4), (0.85, 0.16, 0.12), 9, cv2.LINE_AA)
        elif o['kind'] == 'latin':
            tl = tlc(('lat', o['txt']), o['txt'], 30, FONT_LAT, 'Regular', fill=(200, 195, 180), shadow=0.8, blur=6, pad=16, ar=False)
            blit_text(img, tl, o['x'], o['y'], alpha=a * 0.85)
        elif o['kind'] == 'stat':
            pk = clamp((t - o['t0']) / 0.22)
            sc = 1.0 + 0.6 * (1 - eout(pk))
            tl = tlc('stat', o['txt'], 220, FONT_LAT, 'Bold', fill=(242, 196, 92), shadow=0.9, blur=16, pad=60, ar=False)
            blit_text(img, tl, 540, 760, alpha=a, scale=sc, glow=0.5 * (1 - pk) + 0.15)
            ts = tlc('statsub', o['sub'], 76, FONT_AR, 'Black', fill=(255, 255, 255), shadow=0.9, blur=12, pad=30)
            blit_text(img, ts, 540, 935, alpha=sstep(o['t0'] + 0.15, o['t0'] + 0.4, t) * k_out)
        elif o['kind'] == 'maplabels':
            s = [x for x in SHOTS if x['src'] == '@map'][0]
            pos = s.get('_mappos')
            if not pos: continue
            la = tlc('ar', 'الأرجنتين', 54, FONT_AR, 'Black', fill=(245, 225, 175), shadow=0.9, blur=10, pad=24)
            lr = tlc('ro', 'روساريو', 34, FONT_AR, 'Bold', fill=(255, 255, 255), shadow=0.9, blur=8, pad=16)
            le = tlc('es', 'إسبانيا', 54, FONT_AR, 'Black', fill=(245, 225, 175), shadow=0.9, blur=10, pad=24)
            lb = tlc('bc', 'برشلونة', 34, FONT_AR, 'Bold', fill=(255, 255, 255), shadow=0.9, blur=8, pad=16)
            ly = tlc('yr', '2000', 64, FONT_LAT, 'Bold', fill=(242, 196, 92), shadow=0.9, blur=10, pad=24, ar=False)
            a1 = sstep(47.05, 47.35, t) * (1 - sstep(48.1, 48.4, t))
            blit_text(img, la, pos['ar'][0], pos['ar'][1], alpha=a1)
            blit_text(img, lr, pos['rosario'][0] - 10, pos['rosario'][1] + 48, alpha=a1)
            a2 = sstep(48.75, 49.0, t)
            blit_text(img, le, pos['es'][0] - 40, pos['es'][1] + 110, alpha=a2)
            blit_text(img, lb, min(pos['barca'][0] - 60, W - 140), pos['barca'][1] - 55, alpha=a2)
            a3 = sstep(47.7, 48.0, t)
            blit_text(img, ly, 540, 330, alpha=a3 * 0.95)
        elif o['kind'] == 'end':
            te = tlc('end', 'القصة لسه ما انتهت...', 82, FONT_AR, 'Black', fill=(255, 255, 255), shadow=0.95, blur=14, pad=40)
            tp = tlc('p2', 'الجزء الثاني  ·  قريباً', 40, FONT_AR, 'Bold', fill=(242, 196, 92), shadow=0.9, blur=10, pad=20)
            kk = eout(clamp((t - o['t0']) / 0.6)) * (1 - sstep(TOTAL - 0.8, TOTAL - 0.1, t))
            blit_text(img, te, 540, 1320 + 14 * (1 - kk), alpha=kk, glow=0.15)
            k2 = sstep(o['t0'] + 0.7, o['t0'] + 1.2, t) * (1 - sstep(TOTAL - 0.8, TOTAL - 0.1, t))
            blit_text(img, tp, 540, 1440, alpha=k2)

def blit_text_wipe(img, tl, cx, cy, a, wipe):
    if wipe >= 1: return blit_text(img, tl, cx, cy, alpha=a)
    m = tl['m'].copy(); sh = tl['sh'].copy()
    w = m.shape[1]; cut = int(w * (1 - wipe))
    ramp = np.clip((np.arange(w) - cut) / 30.0, 0, 1)[None, :]
    t2 = dict(tl); t2['m'] = m * ramp; t2['sh'] = sh * ramp
    blit_text(img, t2, cx, cy, alpha=a)

# ------------------------------------------------------------------ shot rendering
def shot_frame(s, t):
    k = clamp((t - s['t0']) / max(1e-3, s['t1'] - s['t0']))
    fr = s['fx'].get('freeze')
    if fr and t > fr: k = clamp((fr - s['t0']) / max(1e-3, s['t1'] - s['t0']))
    u = k if s['ease'] == 'lin' else eio(k)
    if s['src'] is None or s['src'].startswith('@') or not A(s['src']):
        return procedural(s['src'] or 'none', t, s)
    pl = plate(A(s['src']), s['mode'], s['g'], s['crop'], s['maxz'], s['bg_dark'], s['fg_w'])
    z = lerp(s['z'][0], s['z'][1], u)
    if 'punch' in s['fx']:
        z *= 1 + 0.18 * math.exp(-max(0, t - s['fx']['punch']) * 7)
    fx_ = lerp(s['f'][0][0], s['f'][1][0], u); fy_ = lerp(s['f'][0][1], s['f'][1][1], u)
    j = (0, 0)
    if s['weave'] > 0:
        fi = int(t * FPS)
        r = np.random.default_rng(fi)
        j = (r.normal(0, 0.6) * s['weave'], r.normal(0, 0.9) * s['weave'])
    img = camera(pl, max(z, 1.0), fx_, fy_, jitter=j)
    if 'drain' in s['fx']:
        a, b = s['fx']['drain']; q = sstep(a, b, t)
        lum = img.mean(2, keepdims=True)
        img = (img * (1 - q) + lum * q) * (1 - (0.3 if s['fx'].get('floor') else 0.45) * q)
    if 'doors' in s['fx']:
        a, b = s['fx']['doors']; q = eio(clamp((t - a) / (b - a))) ** 1.3
        half = int(W / 2 * q)
        if half > 0:
            door = np.zeros((H, half, 3), np.float32) + 0.012
            img[:, :half] = door; img[:, W - half:] = door
            # light leak through the closing gap
            gap = max(1, W - 2 * half)
            edge = np.exp(-np.abs(np.arange(W) - W / 2) / max(8, gap * 0.4))[None, :, None]
            img += edge * np.array([1.0, 0.85, 0.6], np.float32) * 0.25 * (1 - q)
    if s['dust'] or s['flicker']:
        img = film(img, int(t * FPS) * 3 + 1, amount=0.0, flicker=s['flicker'], dust=s['dust'], t=t)
    if 'frame' in s['fx'] and t >= s['fx']['frame']:
        # freeze-frame treatment: slight zoom-out border + desaturate + paper border
        q = sstep(s['fx']['frame'], s['fx']['frame'] + 0.25, t)
        small = cv2.resize(img, None, fx=0.86, fy=0.86, interpolation=cv2.INTER_AREA)
        canvas = img * 0.25 * (1 - q) + img * (1 - q) * 0 + np.zeros_like(img)
        canvas = img * (1 - q) + (cv2.GaussianBlur(img, (0, 0), 25) * 0.25) * q
        h2, w2 = small.shape[:2]; y0 = (H - h2) // 2 - 120; x0 = (W - w2) // 2
        b = 14
        canvas[y0 - b:y0 + h2 + b, x0 - b:x0 + w2 + b] = canvas[y0 - b:y0 + h2 + b, x0 - b:x0 + w2 + b] * (1 - q) + np.array([0.86, 0.83, 0.76], np.float32) * q
        canvas[y0:y0 + h2, x0:x0 + w2] = canvas[y0:y0 + h2, x0:x0 + w2] * (1 - q) + small * q
        img = canvas
    return img

def shot_alpha(s, t):
    a = 1.0
    if s['fi'] > 0: a = min(a, sstep(s['t0'], s['t0'] + s['fi'], t))
    elif t < s['t0']: a = 0
    if s['fo'] > 0: a = min(a, 1 - sstep(s['t1'] - s['fo'], s['t1'], t))
    elif t >= s['t1']: a = 0
    return a

CAP = Captions()
_yy = np.arange(H, dtype=np.float32)
SCRIM = (1 - 0.42 * np.exp(-((_yy - 1255) / 190) ** 2))[:, None, None].astype(np.float32)  # soft darkening behind captions (no box)
for t_on in [L['t0'] for L in CAP.layout]: cue(t_on, 'text', 0.35)

def frame(t, fi):
    img = np.zeros((H, W, 3), np.float32)
    for s in SHOTS:
        if not (s['t0'] - 0.001 <= t < s['t1']): continue
        a = shot_alpha(s, t)
        if a <= 0: continue
        img = img * (1 - a) + shot_frame(s, t) * a
        if 'flash' in s['fx']:
            fl = math.exp(-max(0, t - s['fx']['flash']) * 14) if t >= s['fx']['flash'] else 0
            img = img + fl * 0.85
    draw_overlays(img, t)
    # global finishing: vignette, grain, gentle halation of highlights
    img = img * VIG * SCRIM
    img = film(img, fi, amount=0.04)
    CAP.draw(img, t)
    # global fade in from black at the very start and out at the end
    img *= sstep(-0.01, 0.12, t) * (1 - sstep(TOTAL - 0.35, TOTAL, t))
    return np.clip(img, 0, 1)

def main(out, t0=0.0, t1=TOTAL, step=1):
    missing = sorted({s['src'] for s in SHOTS if s['src'] and not s['src'].startswith('@') and not A(s['src'])} |
                     {s['src'] for s in SHOTS if s['src'] is None})
    print('missing assets:', missing, flush=True)
    json.dump(sorted(CUES), open(f'{ROOT}/work/cues.json', 'w'), ensure_ascii=False, indent=0)
    n0, n1 = int(round(t0 * FPS)), int(round(t1 * FPS))
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS // step),
                          '-i', '-', '-c:v', 'libx264', '-preset', 'slow', '-crf', '15', '-pix_fmt', 'yuv420p',
                          '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-movflags', '+faststart', out],
                         stdin=subprocess.PIPE)
    st = time.time()
    for fi in range(n0, n1, step):
        t = fi / FPS
        f = frame(t, fi)
        p.stdin.write((f * 255 + 0.5).astype(np.uint8).tobytes())
        if fi % 150 == 0: print(f'{t:6.2f}s  {time.time() - st:6.1f}s', flush=True)
    p.stdin.close(); p.wait()

if __name__ == '__main__':
    if sys.argv[1] == 'stills':
        from PIL import Image
        ts = [float(x) for x in sys.argv[2].split(',')]
        for t in ts:
            Image.fromarray((frame(t, int(t * FPS)) * 255).astype(np.uint8)).save(f'/tmp/claude-0/s/733630413102/scratchpad/f_{t:05.2f}.png')
        print('missing', sorted({s['src'] for s in SHOTS if s['src'] and not s['src'].startswith('@') and not A(s['src'])}))
    elif sys.argv[1] == 'cues':
        json.dump(sorted(CUES), open(f'{ROOT}/work/cues.json', 'w'), ensure_ascii=False, indent=0)
    else:
        main(sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else 0, float(sys.argv[3]) if len(sys.argv) > 3 else TOTAL,
             int(sys.argv[4]) if len(sys.argv) > 4 else 1)
