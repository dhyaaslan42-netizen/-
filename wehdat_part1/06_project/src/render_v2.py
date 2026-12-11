"""Al-Wehdat SC - Part 1: The Origin of the Story.  Main picture render.

Timeline is locked to word timestamps of the original narration (words.json).
The talking-head frames are passed through untouched (only HDR->SDR conversion),
with text only in the lower negative space (below the face).
"""
import sys, os, math, json, subprocess, time
import numpy as np, cv2
from fx import *

ORIG = f"{ROOT}/00_backup_originals"
ARC = f"{ROOT}/02_archival_photos"
OUT = sys.argv[1] if len(sys.argv) > 1 else f"{ROOT}/07_exports/_picture.mov"
ONLY = None
if len(sys.argv) > 2:                      # preview: comma list of times
    ONLY = [float(v) for v in sys.argv[2].split(",")]

DUR = 44.6
NF = int(round(DUR * FPS))

# ---------------------------------------------------------------- sources
TH_FILTER = ("zscale=t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,"
             "tonemap=tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=full:d=ordered,format=gbrp,format=rgb24")

class Reader:
    """sequential frame reader through ffmpeg"""
    def __init__(self, path, vf, w, h, ss=0.0):
        self.w, self.h = w, h
        self.p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{ss:.3f}", "-i", path, "-vf", vf,
                                   "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE, bufsize=10 ** 8)
        self.idx = -1; self.last = None
    def get(self, i):
        while self.idx < i:
            b = self.p.stdout.read(self.w * self.h * 3)
            if len(b) < self.w * self.h * 3: break
            self.last = b; self.idx += 1
        return np.frombuffer(self.last, np.uint8).reshape(self.h, self.w, 3)

def load_clip(n):
    cm = "bt601" if n == 1 else "bt709"
    vf = f"scale=in_color_matrix={cm}:in_range=tv:flags=lanczos,format=rgb24"
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", f"{ORIG}/clip_{n}.mov", "-vf", vf, "-f", "rawvideo",
                          "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, 1280, 720, 3)

print("loading clips...", flush=True)
CLIPS = {n: load_clip(n) for n in (1, 2, 3)}
print({n: c.shape[0] for n, c in CLIPS.items()}, flush=True)

def clip_frame(n, src_t):
    c = CLIPS[n]
    i = int(clamp(round(src_t * 30), 0, len(c) - 1))
    return c[i].astype(np.float32) / 255.0

A1 = load(f"{ARC}/A1_unrwa_1970_wehdat_camp_GeorgeNehmeh.jpg")      # B&W 1024x679
A2 = load(f"{ARC}/A2_wehdat_camp_sunset_2013_Rehaga123.jpg")        # 1080x810
A3 = load(f"{ARC}/A3_map_amman_wehdat_camp_OSM.png")                # 1104x716
A4 = load(f"{ARC}/A4_salt_vs_wehdat_2018_Addustour.jpg")            # 2000x1645

# remove the UNRWA corner watermark area from nothing: keep it (credit is visible & honest)
A1g = desat(A1, 1.0)

# --- A2 parallax layers: skyline/minaret foreground vs. sky background
def build_a2_layers():
    u8 = to_u8(A2)
    l = luma(A2)
    m = (l < 0.36).astype(np.uint8)
    m[: int(0.40 * A2.shape[0])] = 0                       # sky region excluded except minaret
    # minaret column (right side, tall dark structure)
    mm = (l < 0.42).astype(np.uint8); mm[:, :690] = 0; mm[:, 830:] = 0; mm[:340] = 0
    m = np.maximum(m, mm)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    fg_mask = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 2.0)
    inp = cv2.inpaint(u8, cv2.dilate(m, np.ones((15, 15), np.uint8)), 9, cv2.INPAINT_TELEA)
    bg = inp.astype(np.float32) / 255.0
    return bg, np.clip(fg_mask * 1.3, 0, 1)
A2_BG, A2_FGM = build_a2_layers()

# --- A3 map: remove baked English label, restyle
def build_map():
    u8 = to_u8(A3)
    r, g, b = [u8[..., i].astype(int) for i in range(3)]
    red = (r > 200) & (g < 90) & (b < 70)
    lab = np.zeros(red.shape, np.uint8)
    reg = (r < 90) & (g < 90) & (b < 90)
    lab[548:595, 640:895] = reg[548:595, 640:895]
    lab = cv2.dilate(lab, np.ones((5, 5), np.uint8)); lab[red] = 0
    clean = cv2.inpaint(u8, lab, 5, cv2.INPAINT_TELEA).astype(np.float32) / 255.0
    # also remove old red outline (redrawn by us, glowing)
    rm = cv2.dilate(red.astype(np.uint8), np.ones((3, 3), np.uint8))
    clean = cv2.inpaint(to_u8(clean), rm, 4, cv2.INPAINT_TELEA).astype(np.float32) / 255.0
    styled = desat(clean, 0.85)
    styled = grade(styled, contrast=1.15, gamma=1.25, tint=(0.80, 0.95, 0.86))
    styled = styled * 0.62
    return styled, red
MAP, MAP_RED = build_map()
MAP_C = (677.5 / A3.shape[1], 606.0 / A3.shape[0])
_ry, _rx = np.nonzero(MAP_RED)
MAP_PTS = np.stack([_rx, _ry], 1).astype(np.float32)

# ---------------------------------------------------------------- typography
def T(text, size, weight=900, color=(1, 1, 1), ext=None, depth=0, glow=None, shadow=0.8):
    return text_sprite(text, size, weight, tuple(map(float, color)), None if ext is None else tuple(map(float, ext)),
                       depth, shadow, None if glow is None else tuple(map(float, glow)))

DKGREEN = (0.0, 0.30, 0.15)
DKRED = (0.45, 0.03, 0.05)

def anim_in(t, t0, dur=0.32, rise=40):
    """returns alpha, scale, dy, blur for a smooth documentary text reveal"""
    k = eout(lin(t0, t0 + dur, t))
    return k, 1.06 - 0.06 * k, rise * (1 - k), 6 * (1 - k)

def anim_slam(t, t0, dur=0.22):
    k = lin(t0, t0 + dur, t)
    s = 1.55 - 0.55 * eback(k, 1.2) if k < 1 else 1.0
    return min(1.0, k * 3), s, 0.0, 4 * (1 - k)

def anim_out(t, t1, dur=0.2):
    return 1 - eio(lin(t1 - dur, t1, t))

def put(fr, spr, t, t0, t1, cx, cy, mode="in", out=0.2, dy_extra=0.0):
    if t < t0 or t > t1: return fr
    a, s, dy, bl = (anim_slam if mode == "slam" else anim_in)(t, t0)
    a *= anim_out(t, t1, out) if out else 1.0
    return draw_text(fr, spr, cx, cy + dy + dy_extra, a, s, bl)

def shake(t, t0, amp=14, dur=0.25):
    if t < t0 or t > t0 + dur: return 0.0, 0.0
    k = 1 - (t - t0) / dur
    return amp * k * math.sin(t * 97), amp * k * math.cos(t * 83)

def credit(fr, t, t0, t1, text):
    spr = T(text, 26, 500, (0.92, 0.92, 0.92), shadow=0.9)
    a = sstep(t0 + 0.15, t0 + 0.5, t) * (1 - sstep(t1 - 0.25, t1, t)) * 0.85
    return draw_text(fr, spr, 1000, 1478, a, 1.0, 0, anchor="r")

def post(fr, i, g=0.028, vig=0.5, d=False):
    fr = vignette(fr, vig)
    if d: fr = dust(fr, i)
    return grain(fr, g, i)

# ---------------------------------------------------------------- shots
def clip_look(f, sat=1.08, con=1.06):
    f = cv2.resize(f, (W, H), interpolation=cv2.INTER_LANCZOS4)
    f = sharpen(f, 0.3, 1.4)
    return grade(f, contrast=con, sat=sat)

def clip_shot(n, src_t, push0=1.0, push1=1.08, k=0.0, cx=0.5, cy=0.5):
    f = clip_frame(n, src_t)
    s = lerp(push0, push1, k)
    f = clip_look(f)
    if s != 1.0:
        f = view(f, s, cx, cy)
    return f

def photo_card_bg(img, k, bw=False):
    bg = view(img, 1.25 + 0.05 * k, 0.5, 0.5)
    bg = blur(bg, 28) * 0.38
    return desat(bg, 1.0) if bw else bg

def print_card(fr, img, k, width=1000, rot0=-2.5, rot1=-0.6, cy=880, border=18, scale0=1.0, scale1=1.06):
    """archival 'photo print' with white border, drop shadow, slow rotation/push"""
    s = lerp(scale0, scale1, eio(k))
    ih, iw = img.shape[:2]
    w = int(width * s); h = int(w * ih / iw)
    im = cv2.resize(img, (w, h), interpolation=cv2.INTER_AREA if w < iw else cv2.INTER_CUBIC)
    card = np.full((h + 2 * border, w + 2 * border, 3), 0.93, np.float32)
    card[border:border + h, border:border + w] = im
    ang = lerp(rot0, rot1, eio(k))
    ch, cw = card.shape[:2]
    pad = 80
    canvas = np.zeros((ch + 2 * pad, cw + 2 * pad, 3), np.float32)
    mask = np.zeros((ch + 2 * pad, cw + 2 * pad), np.float32)
    canvas[pad:pad + ch, pad:pad + cw] = card; mask[pad:pad + ch, pad:pad + cw] = 1
    M = cv2.getRotationMatrix2D((canvas.shape[1] / 2, canvas.shape[0] / 2), ang, 1)
    canvas = cv2.warpAffine(canvas, M, canvas.shape[1::-1], flags=cv2.INTER_CUBIC)
    mask = cv2.warpAffine(mask, M, mask.shape[::-1], flags=cv2.INTER_LINEAR)
    sh = cv2.GaussianBlur(mask, (0, 0), 22)
    x0 = W / 2 - canvas.shape[1] / 2; y0 = cy - canvas.shape[0] / 2
    place(fr, np.zeros_like(canvas), x0 + 10, y0 + 24, 0.75, sh)
    place(fr, canvas, x0, y0, 1.0, mask)
    return fr

# =====================================================================================
#  V2: every word of the script on screen, each word appearing exactly when it is spoken.
#  Word times measured from the narration (speech-energy segments + per-segment ASR).
#  Text = the creator's script, verbatim. No added wording (except the +50 counter, kept on request).
# =====================================================================================
STY = {  # size, weight, colour, extrude, depth
    "w": (82, 900, (1, 1, 1), None, 0),
    "g": (82, 1000, GREEN_LT, DKGREEN, 4),
    "r": (82, 1000, RED, DKGREEN, 4),
    "R": (150, 1000, RED, DKGREEN, 8),      # capitals = slam-in emphasis
    "W": (118, 1000, (1, 1, 1), None, 0),
    "G": (104, 1000, GREEN_LT, DKGREEN, 5),
    "C": (150, 1000, (1, 1, 1), None, 0),
    "CG": (150, 1000, GREEN_LT, DKGREEN, 6),
    "CR": (150, 1000, RED, DKGREEN, 7),
}
def wspr(word, st):
    s, wt, c, e, d = STY[st]
    return T(word, s, wt, c, ext=e, depth=d)

# (t_in, t_out, centre_y, [line, ...]); line = [(word, t_spoken, style), ...]   (script order, RTL)
CAPS = [
    # Hook
    (0.03, 2.59, 1290, [[("في", 0.03, "w"), ("نادي", 0.30, "w"), ("بالأردن", 0.55, "w")],
                        [("مش", 1.54, "w"), ("طالع", 1.80, "w"), ("من", 2.10, "w"), ("مدينة…", 2.25, "w")]]),
    (3.25, 4.34, 1290, [[("طالع", 3.25, "w"), ("من", 3.52, "w")], [("مخيّم.", 3.68, "R")]]),
    # Superhook
    (4.34, 5.97, 1330, [[("وبعد", 4.34, "w"), ("أكثر", 4.92, "w"), ("من", 5.20, "w"), ("50", 5.30, "r"), ("سنة،", 5.60, "w")]]),
    (5.97, 7.44, 1290, [[("هالمخيّم", 5.97, "w"), ("طلّع", 7.02, "w")]]),
    (7.44, 10.02, 560, [[("أول", 7.44, "R"), ("ألتراس", 7.68, "R")],
                        [("بتاريخ", 8.94, "w"), ("الأردن", 9.34, "w"), ("كله.", 9.75, "w")]]),
    # Body 1
    (10.10, 12.97, 620, [[("سنة", 10.10, "w")]]),
    (11.61, 12.97, 1100, [[("تأسس", 11.61, "w"), ('"مركز', 11.90, "g"), ("شباب", 12.21, "g"), ('الوحدات"', 12.45, "g")]]),
    (12.97, 15.15, 1290, [[("جوّا", 12.97, "w"), ("مخيّم", 13.54, "w"), ("الوحدات", 13.95, "w")],
                          [("بعمّان.", 14.50, "w")]]),
    (15.15, 17.88, 1290, [[("نادي", 15.15, "w"), ("صغير،", 15.48, "w")], [("ملعب", 16.46, "w"), ("ترابي،", 16.94, "w")]]),
    (17.88, 20.97, 1290, [[("وشباب", 17.88, "w"), ("كانوا", 18.34, "w"), ("يلعبوا", 18.60, "w")],
                          [("عشان", 19.55, "w"), ("يحسّوا", 19.85, "w"), ("إنهم", 20.20, "w"), ("موجودين.", 20.40, "w")]]),
    # Rehook
    (20.97, 22.42, 1290, [[("بس", 20.97, "w"), ("السر", 21.25, "w"), ("الحقيقي", 21.60, "w")]]),
    (22.42, 23.74, 1290, [[("ما", 22.42, "w"), ("كان", 22.60, "w"), ("باللاعبين…", 22.75, "w")]]),
    (23.76, 25.60, 470, [[("كان", 23.76, "W")], [("بالمدرجات.", 24.02, "R")]]),
    # Body 2
    (24.75, 26.92, 1290, [[("الجمهور", 24.75, "w"), ("كبر", 25.68, "w"), ("مع", 25.95, "w"), ("النادي،", 26.05, "w")]]),
    (26.92, 28.74, 1290, [[("وصار", 26.92, "w"), ("يهتف", 27.25, "w")], [("هتاف", 27.60, "w"), ("واحد", 28.00, "w")]]),
    (28.74, 30.56, 1290, [[("ما", 28.74, "w"), ("بتغيّر", 28.74, "w"), ("لليوم:", 28.74, "w")]]),
    (30.56, 33.00, 760, [[('"الله،', 30.56, "C"), ("وحدات،", 30.95, "CG")], [("القدس", 31.82, "C"), ('عربية"', 32.37, "CR")]]),
    (33.00, 35.98, 1290, [[("النادي", 33.00, "w"), ("صار", 33.84, "w"), ("رمز", 34.30, "w")],
                          [("لهوية", 34.70, "w"), ("كاملة،", 35.10, "w")]]),
    (35.98, 37.24, 1290, [[("مش", 35.98, "w"), ("بس", 36.30, "w"), ("فريق", 36.50, "w"), ("كورة.", 36.75, "w")]]),
    # CTA
    (37.24, 40.51, 500, [[("بس", 37.24, "w"), ("كيف", 37.60, "w"), ("تحوّل", 37.80, "w"), ("هالجمهور", 38.20, "w")],
                         [("لألتراس", 39.19, "R"), ("منظّم؟", 39.60, "R")]]),
    (40.51, 44.25, 1290, [[("تابعني،", 40.51, "w")], [("الجزء", 41.60, "G"), ("الثاني", 42.13, "G"), ("جاي.", 42.45, "G")]]),
]

def captions(fr, t):
    for t_in, t_out, cy, lines in CAPS:
        if t < t_in or t > t_out: continue
        fade = anim_out(t, t_out, 0.14)
        fits = []
        for ln in lines:
            sprs = [wspr(w, st) for w, _, st in ln]
            inks = [ink_w(sp, STY[st][0], STY[st][4]) for sp, (_, _, st) in zip(sprs, ln)]
            gap = max(STY[st][0] for _, _, st in ln) * 0.27
            raw = sum(inks) + gap * (len(ln) - 1)
            fits.append(min(1.0, 930.0 / raw))
        heights = [max(STY[st][0] for _, _, st in ln) * 1.22 * f for ln, f in zip(lines, fits)]
        y = cy - sum(heights) / 2
        for ln, hgt, f in zip(lines, heights, fits):
            yc = y + hgt / 2
            sprs = [wspr(w, st) for w, _, st in ln]
            inks = [ink_w(sp, STY[st][0], STY[st][4]) * f for sp, (_, _, st) in zip(sprs, ln)]
            gap = max(STY[st][0] for _, _, st in ln) * 0.27 * f
            total = sum(inks) + gap * (len(ln) - 1)
            x = 540 + total / 2                                   # RTL: first word on the right
            for sp, iw, (w, t0, st) in zip(sprs, inks, ln):
                cx = x - iw / 2
                if t >= t0:
                    slam = st[0].isupper()
                    a, s, dy, bl = (anim_slam(t, t0) if slam else anim_in(t, t0, 0.22, 26))
                    dx = dy2 = 0.0
                    if slam:
                        dx, dy2 = shake(t, t0, 9, 0.22)
                    fr = draw_text(fr, sp, cx + dx, yc + dy + dy2, a * fade, s * f, bl)
                x -= iw + gap
            y += hgt
    return fr

# ---------------------------------------------------------------- v2 helpers
def timeline2(fr, t, t0=4.34, t1=5.97):
    """timeline with the +years counter (kept as requested); no extra words"""
    a = sstep(t0 + 0.05, t0 + 0.3, t) * (1 - sstep(t1 - 0.08, t1, t))
    if a <= 0: return fr
    y = 1130; xr, xl = 900, 180
    ov = fr.copy()
    p = eio(lin(4.92, 5.70, t))
    xm = lerp(xr, xl, p)
    cv2.line(ov, (xl, y), (xr, y), (0.85, 0.85, 0.85), 3, cv2.LINE_AA)
    cv2.line(ov, (int(xm), y), (xr, y), tuple(map(float, RED)), 7, cv2.LINE_AA)
    for j in range(11):
        x = int(lerp(xr, xl, j / 10)); hgt = 22 if j % 5 == 0 else 11
        cv2.line(ov, (x, y - hgt), (x, y + hgt), (0.85, 0.85, 0.85), 2, cv2.LINE_AA)
    cv2.circle(ov, (int(xm), y), 16, tuple(map(float, RED)), -1, cv2.LINE_AA)
    cv2.circle(ov, (int(xm), y), 26, (1, 1, 1), 2, cv2.LINE_AA)
    fr = fr * (1 - a) + ov * a
    n = int(round(11 + 39 * eio(lin(4.92, 5.45, t))))
    return draw_text(fr, S_50[n], 540, y - 100, a)

S_50 = {n: T(f"أكثر من {n} سنة", 70, 1000, (1, 1, 1)) for n in range(11, 51)}
S_1956 = T("1956", 300, 1000, (1, 1, 1), ext=DKRED, depth=14)
S_YEARS = {y: T(str(y), 200, 900, (1, 1, 1), shadow=0.0) for y in (2026, 2010, 1995, 1980, 1970, 1962)}

def film_bg(t):
    bg = view(A1g, 1.3 + 0.04 * (t - 10), 0.55, 0.5)
    bg = blur(bg, 14) * 0.22
    return bg * np.array([0.75, 0.95, 0.85], np.float32) + np.array([0.0, 0.025, 0.015], np.float32)

SLAM56 = 10.55
def scene_1956(t, i):
    fr = film_bg(t)
    vp = (540, 800)
    cam = eio(lin(10.02, SLAM56, t))
    rail_a = 1 - sstep(SLAM56, SLAM56 + 0.5, t) * 0.7
    ov = fr.copy()
    for side in (-1, 1):
        cv2.line(ov, (int(540 + side * 1200), 1920), vp, (0.55, 0.55, 0.55), 2, cv2.LINE_AA)
    for j, y in enumerate([2026, 2010, 1995, 1980, 1970, 1962]):
        z = 1.0 + j * 1.0 - cam * 6.2
        if z <= 0.12 or z > 7: continue
        s = 1 / z
        yy = vp[1] + 820 * s * 0.55
        half = 1200 * s
        cv2.line(ov, (int(540 - half), int(yy)), (int(540 + half), int(yy)), (0.7, 0.7, 0.7), max(1, int(3 * s)), cv2.LINE_AA)
        alpha = clamp((7 - z) / 3) * clamp((z - 0.12) / 0.4)
        fr2 = draw_text(ov.copy(), S_YEARS[y], 540, yy - 260 * s, 1.0, min(2.2, s * 0.9))
        ov = ov * (1 - alpha * 0.9) + fr2 * (alpha * 0.9)
    fr = fr * (1 - rail_a) + ov * rail_a
    fr = zoom_blur(fr, 0.06 * math.sin(math.pi * clamp(lin(10.02, SLAM56, t))), 540, 800)
    dx, dy = shake(t, SLAM56, 18, 0.3)
    if t >= SLAM56:
        fr = light_leak(fr, 0.55 * (1 - eout(lin(SLAM56, SLAM56 + 0.4, t))), (1.0, 0.85, 0.7), 0.5, 0.42, 0.7)
    fr = put(fr, S_1956, t, SLAM56, 12.97, 540 + dx, 830 + dy, mode="slam", out=0.15)
    if t > SLAM56 + 0.25:
        p = eout(lin(SLAM56 + 0.25, SLAM56 + 0.65, t)) * (1 - sstep(12.8, 12.97, t))
        cv2.line(fr, (int(540 + 260 * p), 1005), (int(540 - 260 * p), 1005), tuple(map(float, RED)), 6, cv2.LINE_AA)
    fr = post(fr, i, 0.04, 0.55, d=True)
    return flash(fr, 0.5 * (1 - eout(lin(10.02, 10.14, t))))

def scene_map(t, i, t0=12.97, t1=15.15):
    k = lin(t0, t1, t)
    zk = eio(lin(t0, t0 + 1.0, t))
    z = lerp(1.0, 3.4, zk) * (1 + 0.04 * k)
    cx = lerp(0.5, MAP_C[0], zk); cy = lerp(0.5, MAP_C[1], zk)
    fr = view(MAP, z, cx, cy)
    ih, iw = MAP.shape[:2]
    s = max(W / iw, H / ih) * z
    hw, hh = W / (2 * s), H / (2 * s)
    px = clamp(cx * iw, hw, iw - hw); py = clamp(cy * ih, hh, ih - hh)
    pts = (MAP_PTS - [px, py]) * s + [W / 2, H / 2]
    lay = np.zeros((H, W), np.float32)
    for (x, y) in pts:
        cv2.circle(lay, (int(x), int(y)), max(2, int(s * 1.2)), 1.0, -1, cv2.LINE_AA)
    glow = (cv2.GaussianBlur(lay, (0, 0), 10) * 2.2 + lay) * eout(lin(13.30, 13.90, t))
    g3 = np.clip(glow, 0, 1)[..., None]
    fr = fr * (1 - g3) + g3 * RED
    c = pts.mean(0).astype(int)
    for ph in (0.0, 0.5):
        if t > 13.54:
            q = (t - 13.54 + ph) % 1.0
            ring = np.zeros((H, W), np.float32)
            cv2.circle(ring, tuple(c), int(60 + 260 * q), 1.0, 4, cv2.LINE_AA)
            a = (1 - q) * 0.8
            fr = fr * (1 - ring[..., None] * a) + RED * ring[..., None] * a
    fr = zoom_blur(fr, 0.08 * (1 - eout(lin(t0, t0 + 0.27, t))), W / 2, H / 2)
    fr = post(fr, i, 0.025, 0.6)
    return flash(fr, 0.45 * (1 - eout(lin(t0, t0 + 0.12, t))))

REV = 24.02          # "بالمدرجات"
def scene_reveal(t, i):
    ka = lin(22.42, 23.9, t)
    arch = view(A1g, lerp(1.0, 1.12, eio(ka)), 0.60, 0.52, persp=0.06 * eio(ka))
    arch = grade(arch, contrast=1.12) * (1 - 0.25 * sstep(23.4, 23.9, t))
    arch = flash(arch, 0.7 * (1 - eout(lin(22.42, 22.6, t))))
    if t < 23.30:
        return post(arch, i, 0.04, 0.65, d=True)
    src = 5.0 + (t - 23.30)
    st = clip_shot(3, src, 1.0, 1.0)
    st = view(st, lerp(1.22, 1.04, eout(lin(23.30, REV + 0.3, t))) + 0.05 * lin(23.30, 26.92, t), 0.5, 0.55)
    colour = eout(lin(REV, REV + 0.36, t))
    if colour < 1:
        if colour > 0:
            yy, xx = np.ogrid[0:H, 0:W]
            d = np.sqrt((xx - 540) ** 2 + ((yy - 980) * 0.75) ** 2) / 1100
            m = np.clip((colour * 1.4 - d) / 0.25, 0, 1)[..., None]
            st = desat(st, 1.0) * (1 - m) + st * m
        else:
            st = desat(st, 1.0)
    if t < REV:                     # archive dissolves THROUGH into the stands (double exposure)
        m = eio(lin(23.30, REV, t))
        archz = view(arch, 1.0 + 0.9 * m, 0.5, 0.5)
        fr = archz * (1 - m) + st * 0.8 * m
        fr = zoom_blur(fr, 0.05 * m, 540, 900)
        return post(fr, i, 0.04, 0.7, d=True)
    dx, dy = shake(t, REV, 20, 0.35)
    if dx: st = view(st, 1.015, 0.5 + dx / W, 0.5 + dy / H)
    fr = flash(st, 0.95 * (1 - eout(lin(REV, REV + 0.24, t))), (1, 0.92, 0.85))
    fr = zoom_blur(fr, 0.07 * (1 - eout(lin(REV, REV + 0.31, t))), 540, 900)
    return post(fr, i, 0.022, 0.55)

CHANT = [30.56, 30.95, 31.82, 32.37]

def picture(i, th, t):
    # ===== HOOK
    if t < 2.59:
        k = t / 2.59
        push = 1.0 + 0.10 * eout(lin(0, 0.7, t)) + 0.08 * k
        bgl = view(A2_BG, push, 0.62, 0.55)
        sc = push * (1.0 + 0.05 * eout(k, 2))
        fgl = view(A2, sc, 0.62, 0.58)
        fgm = view(A2_FGM[..., None].repeat(3, 2), sc, 0.62, 0.58)[..., 0:1]
        fr = bgl * (1 - fgm) + fgl * fgm
        fr = grade(fr, contrast=1.1, sat=1.05, tint=(1.0, 0.97, 0.95))
        fr = flash(fr, 0.55 * (1 - eout(lin(0, 0.22, t))), (1, 0.95, 0.9))
        fr = light_leak(fr, 0.18 * sstep(0.3, 1.5, t))
        return post(fr, i, 0.03, 0.62)
    if t < 4.34:
        return th.copy()
    # ===== SUPERHOOK
    if t < 5.97:
        k = lin(4.34, 5.97, t)
        fr = photo_card_bg(A1g, k, True)
        fr = print_card(fr, A1g, k, width=960, cy=690)
        fr = flash(fr, 0.9 * (1 - eout(lin(4.34, 4.52, t))))
        fr = post(fr, i, 0.035, 0.6, d=True)
        return timeline2(fr, t)
    if t < 7.44:
        k = lin(5.97, 7.44, t)
        fr = clip_shot(3, 0.0 + (t - 5.97) * 1.0, 1.0, 1.07, k)
        fr = desat(fr, 1 - eout(lin(5.97, 6.40, t)))
        fr = dir_blur(fr, 70 * (1 - eout(lin(5.97, 6.15, t))), 0)
        return post(fr, i, 0.02, 0.5)
    if t < 10.02:
        k = lin(7.44, 10.02, t)
        fr = clip_shot(2, 3.0 + (t - 7.44) * 0.95, 1.04, 1.12, k, 0.5, 0.55)
        dx, dy = shake(t, 7.44, 16, 0.3)
        if dx: fr = view(fr, 1.01, 0.5 + dx / W, 0.5 + dy / H)
        fr = flash(fr, 0.6 * (1 - eout(lin(7.44, 7.65, t))), (1, 0.6, 0.55))
        return post(fr, i, 0.02, 0.55)
    # ===== BODY 1
    if t < 12.97:
        return scene_1956(t, i)
    if t < 15.15:
        return scene_map(t, i)
    if t < 17.88:
        return th.copy()
    if t < 20.97:
        k = lin(17.88, 20.97, t)
        fr = view(A1g, lerp(1.0, 1.10, eio(k)), lerp(0.60, 0.585, k), 0.52, persp=lerp(0.0, 0.10, eio(k)))
        fr = grade(fr, contrast=1.08)
        fr = flash(fr, 0.8 * (1 - eout(lin(17.88, 18.06, t))))
        return post(fr, i, 0.04, 0.62, d=True)
    # ===== REHOOK
    if t < 22.42:
        return th.copy()
    if t < 26.92:
        return scene_reveal(t, i)
    # ===== BODY 2
    if t < 28.74:
        k = lin(26.92, 28.74, t)
        fr = clip_shot(1, 0.0 + (t - 26.92), 1.22, 1.32, eio(k), 0.5, 0.47)
        return post(fr, i, 0.02, 0.5)
    if t < 30.56:
        return th.copy()
    if t < 33.00:
        k = lin(30.56, 33.0, t)
        fr = clip_shot(2, 8.0 + (t - 30.56), 1.05, 1.14, k, 0.5, 0.6)
        sx = sy = 0.0
        for h in CHANT:
            dx, dy = shake(t, h, 9, 0.18); sx += dx; sy += dy
        if sx or sy: fr = view(fr, 1.012, 0.5 + sx / W, 0.5 + sy / H)
        for h in CHANT:
            fr = flash(fr, 0.22 * (1 - eout(lin(h, h + 0.12, t))), (1, 0.85, 0.8))
        fr = grade(fr, contrast=1.05) * 0.85
        return post(fr, i, 0.02, 0.6)
    if t < 35.98:
        k = lin(33.0, 35.98, t)
        fr = view(A4, lerp(1.0, 1.10, eio(k)), lerp(0.70, 0.80, eio(k)), 0.46)
        fr = grade(fr, contrast=1.05, sat=1.05)
        fr = flash(fr, 0.85 * (1 - eout(lin(33.0, 33.18, t))))
        return post(fr, i, 0.025, 0.55)
    if t < 37.24:
        k = lin(35.98, 37.24, t)
        fr = clip_shot(2, 1.25 + (t - 35.98), 1.06, 1.12, eio(k), 0.5, 0.6)
        return post(fr, i, 0.02, 0.55)
    # ===== CTA
    if t < 40.51:
        k = lin(37.24, 40.51, t)
        fr = clip_shot(1, 8.6 + (t - 37.24) * 0.9, 1.08, 1.22, eio(k), 0.5, 0.6)
        fr = fr * (1 - 0.35 * eio(k))
        return post(fr, i, 0.022, 0.65)
    if t < 42.80:
        return th.copy()
    k = lin(42.80, DUR, t)                       # tail: blurred tifo under the last line
    fr = clip_shot(1, 11.6 + (t - 42.80), 1.2, 1.28, k, 0.5, 0.6)
    fr = blur(fr, 3 + 10 * eout(k)) * (0.42 - 0.12 * k)
    fr = flash(fr, 0.3 * (1 - eout(lin(42.80, 42.98, t))), (1, 0.9, 0.85))
    fr = post(fr, i, 0.025, 0.7)
    return fr

def frame(i, th):
    t = i / FPS
    fr = picture(i, th, t)
    fr = captions(fr, t)
    if t > DUR - 0.35:
        fr = fr * (1 - sstep(DUR - 0.35, DUR, t))
    return fr

def main():
    th_reader = Reader(f"{ORIG}/talking_head_original.mov", TH_FILTER, W, H)
    if ONLY:
        os.makedirs(OUT, exist_ok=True)
        for tt in ONLY:
            i = int(round(tt * FPS))
            th = th_reader.get(min(i, 1283)).astype(np.float32) / 255.0
            cv2.imwrite(f"{OUT}/p_{tt:06.2f}.jpg", cv2.cvtColor(to_u8(frame(i, th)), cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 88])
        return
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                            "-r", str(FPS), "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
                            "-c:v", "libx264", "-preset", "slow", "-crf", "14", "-tune", "film",
                            "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                            "-movflags", "+faststart", OUT], stdin=subprocess.PIPE)
    t0 = time.time()
    for i in range(NF):
        th_u8 = th_reader.get(min(i, 1283))
        fr = frame(i, th_u8.astype(np.float32) / 255.0)
        enc.stdin.write(to_u8(fr).tobytes())
        if i % 120 == 0:
            print(f"frame {i}/{NF}  {time.time() - t0:.0f}s", flush=True)
    enc.stdin.close(); enc.wait()
    print("done", OUT)

def pad_of(size, depth=0): return int(size * 0.55) + depth
def ink_w(spr, size, depth=0): return sprite_w(spr) - 2 * pad_of(size, depth)

if __name__ == "__main__":
    main()
