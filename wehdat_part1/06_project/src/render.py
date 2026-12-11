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

# ---------------------------------------------------------------- text sprites
S_HOOK1 = T("نادي طالع من", 104, 900, (1, 1, 1))
S_HOOK2 = T("مخيّم؟!", 196, 1000, RED, ext=DKGREEN, depth=9)
S_LOC = T("مخيّم الوحدات · عمّان", 46, 700, (1, 1, 1))
S_UL1 = T("أول ألتراس", 150, 1000, RED, ext=DKGREEN, depth=8)
S_UL2 = T("بتاريخ الأردن؟!", 104, 900, (1, 1, 1))
S_50 = {n: T(f"أكثر من {n} سنة", 84, 1000, (1, 1, 1)) for n in range(11, 51)}
S_SANA = T("سنة", 52, 700, (0.9, 0.9, 0.9))
S_START = T("البداية", 40, 700, (1, 1, 1)); S_NOW = T("اليوم", 40, 700, GREEN_LT)
S_1956 = T("1956", 300, 1000, (1, 1, 1), ext=DKRED, depth=14)
S_TAS = T("تأسّس", 62, 700, (0.92, 0.92, 0.92))
S_MARKAZ = T("مركز شباب الوحدات", 104, 1000, GREEN_LT, ext=DKGREEN, depth=5)
S_MAPLBL = T("مخيّم الوحدات – عمّان", 82, 900, (1, 1, 1))
S_YEARS = {y: T(str(y), 200, 900, (1, 1, 1), shadow=0.0) for y in (2026, 2010, 1995, 1980, 1970, 1962)}
S_SMALL = T("نادي صغير", 74, 800, (1, 1, 1))
S_TURAB = T("ملعب ترابي", 74, 800, (1, 1, 1))
S_EXIST = T("عشان يحسّوا إنهم موجودين", 68, 800, (1, 1, 1))
S_SIRR1 = T("السر كان", 118, 900, (1, 1, 1))
S_SIRR2 = T("بالمدرجات!", 178, 1000, RED, ext=DKGREEN, depth=9)
CH = {w: T(w, 150, 1000, c, ext=e, depth=d) for w, c, e, d in [
    ("الله،", (1, 1, 1), None, 0), ("وحدات،", GREEN_LT, DKGREEN, 6),
    ("القدس", (1, 1, 1), None, 0), ("عربية", RED, DKGREEN, 7)]}
S_RAMZ = T("رمز لهوية كاملة", 92, 900, (1, 1, 1))
S_KAYF = T("كيف بدأت حكاية", 98, 900, (1, 1, 1))
S_ULTRAS = T("الألتراس؟", 168, 1000, RED, ext=DKGREEN, depth=8)
S_PART2 = T("الجزء الثاني قريب...", 84, 800, (1, 1, 1))
S_PART2b = T("الجزء الثاني قريب...", 92, 800, GREEN_LT, ext=DKGREEN, depth=4)

def pad_of(size, depth=0): return int(size * 0.55) + depth
def ink_w(spr, size, depth=0): return sprite_w(spr) - 2 * pad_of(size, depth)

# ---------------------------------------------------------------- frame
def frame(i, th):
    t = i / FPS
    fr = None

    # ===== SCENE 1 - HOOK =====================================================
    if t < 2.56:                                    # camp skyline, fast push-in + 2.5D parallax
        k = t / 2.56
        push = 1.0 + 0.10 * eout(lin(0, 0.7, t)) + 0.08 * k
        bgl = view(A2_BG, push * 1.0, 0.62, 0.55)
        fgl = view(A2, push * (1.0 + 0.05 * eout(k, 2)), 0.62, 0.58)
        fgm = view(A2_FGM[..., None].repeat(3, 2), push * (1.0 + 0.05 * eout(k, 2)), 0.62, 0.58)[..., 0:1]
        fr = bgl * (1 - fgm) + fgl * fgm
        fr = grade(fr, contrast=1.1, sat=1.05, tint=(1.0, 0.97, 0.95))
        fr = flash(fr, 0.55 * (1 - eout(lin(0, 0.22, t))), (1, 0.95, 0.9))
        fr = light_leak(fr, 0.18 * sstep(0.3, 1.5, t))
        fr = post(fr, i, 0.03, 0.62)
        fr = put(fr, S_LOC, t, 0.35, 2.56, 540, 1330, out=0.15)
        fr = credit(fr, t, 0.35, 2.56, "صورة: Rehaga123 · ويكيميديا (CC BY-SA 4.0)")
    elif t < 4.20:                                  # talking head + hook text (below face)
        fr = th.copy()
        fr = put(fr, S_HOOK1, t, 2.56, 4.20, 540, 1180, out=0.12)
        dx, dy = shake(t, 3.68, 10)
        fr = put(fr, S_HOOK2, t, 3.68, 4.20, 540 + dx, 1345 + dy, mode="slam", out=0.1)

    # ===== SCENE 2 - SUPERHOOK =================================================
    elif t < 5.86:                                  # 1970 UNRWA archive print + timeline
        k = lin(4.20, 5.86, t)
        fr = photo_card_bg(A1g, k, True)
        fr = print_card(fr, A1g, k, width=980, cy=820)
        fr = flash(fr, 0.9 * (1 - eout(lin(4.20, 4.40, t))))
        fr = post(fr, i, 0.035, 0.6, d=True)
        fr = timeline(fr, t)
        fr = credit(fr, t, 4.25, 5.86, "مخيّم الوحدات 1970 · تصوير جورج نعمة / الأونروا")
    elif t < 7.84:                                  # modern colour: flags in the stands
        k = lin(5.86, 7.84, t)
        fr = clip_shot(3, 0.0 + (t - 5.86), 1.0, 1.07, k)
        # colour bleeds in from the archive B&W
        c = eout(lin(5.86, 6.30, t))
        fr = desat(fr, 1 - c)
        wb = 1 - eout(lin(5.86, 6.05, t))
        fr = dir_blur(fr, 70 * wb, 0)
        fr = post(fr, i, 0.02, 0.5)
    elif t < 10.00:                                 # red flares + "first ultras" slam
        k = lin(7.84, 10.0, t)
        fr = clip_shot(2, 3.0 + (t - 7.84), 1.04, 1.12, k, 0.5, 0.55)
        dx, dy = shake(t, 7.84, 16, 0.3)
        if dx: fr = view(fr, 1.0 + 0.01, 0.5 + dx / W, 0.5 + dy / H)
        fr = flash(fr, 0.6 * (1 - eout(lin(7.84, 8.05, t))), (1, 0.6, 0.55))
        fr = post(fr, i, 0.02, 0.55)
        fr = put(fr, S_UL1, t, 7.84, 10.0, 540, 520, mode="slam", out=0.15)
        fr = put(fr, S_UL2, t, 8.42, 10.0, 540, 700, out=0.15)

    # ===== SCENE 3 - BODY (1956) ===============================================
    elif t < 13.18:
        fr = scene_1956(t, i)
    elif t < 15.20:
        fr = scene_map(t, i)
    elif t < 17.36:                                 # talking head + key words
        fr = th.copy()
        fr = put(fr, S_SMALL, t, 15.20, 17.36, 540, 1200, out=0.15)
        fr = put(fr, S_TURAB, t, 15.96, 17.36, 540, 1320, out=0.15)
    elif t < 20.88:                                 # camp life archive detail, 2.5D drift
        k = lin(17.36, 20.88, t)
        fr = view(A1g, lerp(1.0, 1.10, eio(k)), lerp(0.60, 0.585, k), 0.52, persp=lerp(0.0, 0.10, eio(k)))
        fr = grade(fr, contrast=1.08)
        fr = flash(fr, 0.8 * (1 - eout(lin(17.36, 17.55, t))))
        fr = post(fr, i, 0.04, 0.62, d=True)
        fr = put(fr, S_EXIST, t, 19.44, 20.88, 540, 1330, out=0.15)
        fr = credit(fr, t, 17.4, 20.88, "مخيّم الوحدات 1970 · تصوير جورج نعمة / الأونروا")

    # ===== SCENE 4 - REHOOK (centerpiece) ======================================
    elif t < 22.00:
        fr = th.copy()
    elif t < 26.46:
        fr = scene_reveal(t, i)

    # ===== SCENE 5 - BODY (supporters) =========================================
    elif t < 28.44:                                 # the green tifo
        k = lin(26.46, 28.44, t)
        fr = clip_shot(1, 0.0 + (t - 26.46), 1.22, 1.32, eio(k), 0.5, 0.47)
        fr = post(fr, i, 0.02, 0.5)
    elif t < 29.92:
        fr = th.copy()
    elif t < 32.82:                                 # THE CHANT
        k = lin(29.92, 32.82, t)
        fr = clip_shot(2, 8.0 + (t - 29.92) * 0.95, 1.05, 1.14, k, 0.5, 0.6)
        hits = [29.92, 30.74, 31.60, 32.26]
        sx = sy = 0.0
        for h in hits:
            dx, dy = shake(t, h, 9, 0.18); sx += dx; sy += dy
        if sx or sy: fr = view(fr, 1.012, 0.5 + sx / W, 0.5 + sy / H)
        for h in hits:
            fr = flash(fr, 0.22 * (1 - eout(lin(h, h + 0.12, t))), (1, 0.85, 0.8))
        fr = grade(fr, contrast=1.05) * (0.78 + 0.22 * 0)  # darken for text
        fr = post(fr, i, 0.02, 0.6)
        fr = chant(fr, t)
    elif t < 34.90:                                 # Wehdat player, green & red kit
        k = lin(32.82, 34.90, t)
        img = A4
        fr = view(img, lerp(1.0, 1.08, eio(k)), lerp(0.72, 0.80, eio(k)), 0.46)
        fr = grade(fr, contrast=1.05, sat=1.05)
        fr = flash(fr, 0.85 * (1 - eout(lin(32.82, 33.0, t))))
        fr = post(fr, i, 0.025, 0.55)
        fr = put(fr, S_RAMZ, t, 34.02, 34.90, 540, 1300, out=0.12)
        fr = credit(fr, t, 32.9, 34.90, "الوحدات 2018 · تصوير سامي الخشمان / الدستور (CC BY-SA 4.0)")
    elif t < 37.12:                                 # whole stadium, banners
        k = lin(34.90, 37.12, t)
        if t < 36.0:
            fr = clip_shot(2, 1.05 + (t - 34.90), 1.06, 1.12, eio(k), 0.5, 0.6)
        else:
            fr = clip_shot(2, 11.0 + (t - 36.0), 1.10, 1.16, eio(k), 0.5, 0.6)
        fr = post(fr, i, 0.02, 0.55)
        fr = put(fr, S_RAMZ, t, 34.90, 36.0, 540, 1300, out=0.3)

    # ===== SCENE 6 - CTA ======================================================
    elif t < 40.10:
        k = lin(37.12, 40.10, t)
        fr = clip_shot(1, 8.6 + (t - 37.12), 1.08, 1.22, eio(k), 0.5, 0.6)
        fr = fr * (1 - 0.35 * eio(k))
        fr = post(fr, i, 0.022, 0.65)
        fr = put(fr, S_KAYF, t, 37.54, 40.10, 540, 440, out=0.12)
        dx, dy = shake(t, 38.80, 8)
        fr = put(fr, S_ULTRAS, t, 38.80, 40.10, 540 + dx, 610 + dy, mode="slam", out=0.12)
    elif t < 42.64:
        fr = th.copy()
        fr = put(fr, S_PART2, t, 41.46, 42.64, 540, 1300, out=0.0)
    else:                                           # end card
        k = lin(42.64, DUR, t)
        fr = clip_shot(1, 11.6 + (t - 42.64), 1.2, 1.28, k, 0.5, 0.6)
        fr = blur(fr, 3 + 10 * eout(k)) * (0.42 - 0.12 * k)
        fr = flash(fr, 0.35 * (1 - eout(lin(42.64, 42.85, t))), (1, 0.9, 0.85))
        fr = post(fr, i, 0.025, 0.7)
        a = sstep(42.70, 43.0, t)
        fr = draw_text(fr, S_KAYF, 540, 770, a, 1.0)
        fr = draw_text(fr, S_ULTRAS, 540, 940, sstep(42.80, 43.1, t), 1.0 + 0.03 * k)
        fr = draw_text(fr, S_PART2b, 540, 1150, sstep(43.1, 43.45, t), 1.0)
        fr = fr * (1 - sstep(DUR - 0.35, DUR, t))
    return fr


# ---------------------------------------------------------------- scene builders
def timeline(fr, t):
    """2D cinematic timeline: start (camp) -> today, '+50' counter (Scene 2)"""
    a = sstep(4.30, 4.60, t) * (1 - sstep(5.80, 5.86, t))
    if a <= 0: return fr
    y = 1330; xr, xl = 900, 180
    ov = fr.copy()
    p = eio(lin(4.40, 5.80, t))                      # progress right -> left (RTL)
    xm = lerp(xr, xl, p)
    cv2.line(ov, (xl, y), (xr, y), (0.85, 0.85, 0.85), 3, cv2.LINE_AA)
    cv2.line(ov, (int(xm), y), (xr, y), tuple(map(float, RED)), 7, cv2.LINE_AA)
    for j in range(11):
        x = int(lerp(xr, xl, j / 10)); hgt = 22 if j % 5 == 0 else 11
        cv2.line(ov, (x, y - hgt), (x, y + hgt), (0.85, 0.85, 0.85), 2, cv2.LINE_AA)
    cv2.circle(ov, (int(xm), y), 16, tuple(map(float, RED)), -1, cv2.LINE_AA)
    cv2.circle(ov, (int(xm), y), 26, (1, 1, 1), 2, cv2.LINE_AA)
    fr = fr * (1 - a) + ov * a
    fr = draw_text(fr, S_START, xr, y + 62, a)
    fr = draw_text(fr, S_NOW, xl, y + 62, a * sstep(5.4, 5.8, t) + a * 0.45 * (1 - sstep(5.4, 5.8, t)))
    n = int(round(11 + 39 * eio(lin(4.40, 5.56, t))))
    fr = draw_text(fr, S_50[n], 540, y - 120, a)
    return fr

def film_bg(t, i):
    """dark archival backdrop: the camp photo, very dark, blurred, green-black tint"""
    bg = view(A1g, 1.3 + 0.04 * (t - 10), 0.55, 0.5)
    bg = blur(bg, 14) * 0.22
    bg = bg * np.array([0.75, 0.95, 0.85], np.float32) + np.array([0.0, 0.025, 0.015], np.float32)
    return bg

def scene_1956(t, i):
    fr = film_bg(t, i)
    # 3D rail of time receding to a vanishing point (rewind 2026 -> 1956)
    vp = (540, 760)
    cam = eio(lin(10.0, 10.95, t))                       # 0..1 travel
    rail_a = 1 - sstep(10.95, 11.5, t) * 0.7
    ov = fr.copy()
    for side in (-1, 1):
        cv2.line(ov, (int(540 + side * 1200), 1920), vp, (0.55, 0.55, 0.55), 2, cv2.LINE_AA)
    years = [2026, 2010, 1995, 1980, 1970, 1962]
    f = 520.0
    for j, y in enumerate(years):
        z = 1.0 + j * 1.0 - cam * 6.2                    # each year passes the camera
        if z <= 0.12 or z > 7: continue
        s = 1 / z
        yy = vp[1] + 820 * s * 0.55
        half = 1200 * s
        cv2.line(ov, (int(540 - half), int(yy)), (int(540 + half), int(yy)), (0.7, 0.7, 0.7), max(1, int(3 * s)), cv2.LINE_AA)
        alpha = clamp((7 - z) / 3) * clamp((z - 0.12) / 0.4)
        fr2 = draw_text(ov.copy(), S_YEARS[y], 540, yy - 260 * s, 1.0, min(2.2, s * 0.9))
        ov = ov * (1 - alpha * 0.9) + fr2 * (alpha * 0.9)
    fr = fr * (1 - rail_a) + ov * rail_a
    fr = zoom_blur(fr, 0.06 * math.sin(math.pi * clamp(lin(10.0, 10.95, t))), 540, 760)
    # 1956 SLAM
    dx, dy = shake(t, 10.95, 18, 0.3)
    burst = 1 - eout(lin(10.95, 11.35, t))
    if t >= 10.95:
        fr = light_leak(fr, 0.55 * burst, (1.0, 0.85, 0.7), 0.5, 0.40, 0.7)
    fr = put(fr, S_TAS, t, 11.08, 13.18, 540, 600, out=0.15)
    fr = put(fr, S_1956, t, 10.95, 13.18, 540 + dx, 800 + dy, mode="slam", out=0.15)
    # underline sweep
    if t > 11.2:
        p = eout(lin(11.2, 11.6, t)) * (1 - sstep(13.0, 13.18, t))
        cv2.line(fr, (int(540 + 260 * p), 975), (int(540 - 260 * p), 975), tuple(map(float, RED)), 6, cv2.LINE_AA)
    fr = put(fr, S_MARKAZ, t, 11.84, 13.18, 540, 1090, out=0.15)
    fr = post(fr, i, 0.04, 0.55, d=True)
    fr = flash(fr, 0.5 * (1 - eout(lin(10.0, 10.12, t))), (1, 1, 1))
    return fr

def scene_map(t, i):
    k = lin(13.18, 15.20, t)
    z = lerp(1.0, 3.4, eio(lin(13.18, 14.3, t))) * (1 + 0.04 * k)
    cx = lerp(0.5, MAP_C[0], eio(lin(13.18, 14.3, t)))
    cy = lerp(0.5, MAP_C[1], eio(lin(13.18, 14.3, t)))
    fr = view(MAP, z, cx, cy)
    # where does the camp outline land? reproduce view() mapping
    ih, iw = MAP.shape[:2]
    s = max(W / iw, H / ih) * z
    hw, hh = W / (2 * s), H / (2 * s)
    px = clamp(cx * iw, hw, iw - hw); py = clamp(cy * ih, hh, ih - hh)
    pts = (MAP_PTS - [px, py]) * s + [W / 2, H / 2]
    lay = np.zeros((H, W), np.float32)
    for (x, y) in pts:
        cv2.circle(lay, (int(x), int(y)), max(2, int(s * 1.2)), 1.0, -1, cv2.LINE_AA)
    draw = eout(lin(13.5, 14.2, t))
    glow = cv2.GaussianBlur(lay, (0, 0), 10) * 2.2 + lay
    glow *= draw
    fr = fr * (1 - np.clip(glow, 0, 1)[..., None]) + np.clip(glow, 0, 1)[..., None] * RED
    # pulsing ring on the camp
    c = (pts.mean(0)).astype(int)
    for ph in (0.0, 0.5):
        q = ((t - 14.14 + ph) % 1.0) if t > 14.14 else -1
        if q >= 0:
            r = int(60 + 260 * q)
            ring = np.zeros((H, W), np.float32)
            cv2.circle(ring, tuple(c), r, 1.0, 4, cv2.LINE_AA)
            a = (1 - q) * 0.8
            fr = fr * (1 - ring[..., None] * a) + RED * ring[..., None] * a
    fr = zoom_blur(fr, 0.08 * (1 - eout(lin(13.18, 13.45, t))), W / 2, H / 2)
    fr = post(fr, i, 0.025, 0.6)
    fr = put(fr, S_MAPLBL, t, 13.66, 15.20, 540, 470, out=0.12)
    fr = credit(fr, t, 13.3, 15.2, "خريطة: OpenStreetMap · ويكيميديا (CC0)")
    fr = flash(fr, 0.45 * (1 - eout(lin(13.18, 13.3, t))))
    return fr

def scene_reveal(t, i):
    """THE CENTERPIECE: 1970 camp photograph -> packed green & red stands."""
    # archive layer: full-bleed B&W, slow push, getting darker towards the silence
    ka = lin(22.0, 23.74, t)
    arch = view(A1g, lerp(1.0, 1.12, eio(ka)), 0.60, 0.52, persp=0.06 * eio(ka))
    arch = grade(arch, contrast=1.12) * (1 - 0.25 * sstep(23.2, 23.7, t))
    arch = flash(arch, 0.7 * (1 - eout(lin(22.0, 22.2, t))))
    if t < 23.30:
        fr = post(arch, i, 0.04, 0.65, d=True)
        return fr
    # stadium layer (clip3 from 5.0s): starts B&W, matched framing, colour floods at 23.74
    src = 5.0 + (t - 23.30)
    kst = lin(23.30, 26.46, t)
    st = clip_shot(3, src, 1.0, 1.0)
    st = view(st, lerp(1.22, 1.04, eout(lin(23.30, 24.1, t))) + 0.05 * kst, 0.5, 0.55)
    colour = eout(lin(23.74, 24.10, t))
    # radial colour flood from the centre of the stands
    if 0 < colour < 1:
        yy, xx = np.ogrid[0:H, 0:W]
        d = np.sqrt((xx - 540) ** 2 + ((yy - 980) * 0.75) ** 2) / 1100
        m = np.clip((colour * 1.4 - d) / 0.25, 0, 1)[..., None]
        st = desat(st, 1.0) * (1 - m) + st * m
    elif colour == 0:
        st = desat(st, 1.0)
    if t < 23.74:                                   # morph: archive zooms THROUGH into the stands
        m = eio(lin(23.30, 23.74, t))
        archz = view(arch, 1.0 + 0.9 * m, 0.5, 0.5)
        st_dark = st * 0.8
        fr = archz * (1 - m) + st_dark * m
        fr = zoom_blur(fr, 0.05 * m, 540, 900)
        fr = post(fr, i, 0.04, 0.7, d=True)
        return fr
    dx, dy = shake(t, 23.74, 20, 0.35)
    if dx: st = view(st, 1.015, 0.5 + dx / W, 0.5 + dy / H)
    fr = flash(st, 0.95 * (1 - eout(lin(23.74, 23.98, t))), (1, 0.92, 0.85))
    fr = zoom_blur(fr, 0.07 * (1 - eout(lin(23.74, 24.05, t))), 540, 900)
    fr = post(fr, i, 0.022, 0.55)
    fr = put(fr, S_SIRR1, t, 23.74, 26.1, 540, 330, out=0.3)
    dx2, dy2 = shake(t, 23.80, 12)
    fr = put(fr, S_SIRR2, t, 23.80, 26.1, 540 + dx2, 500 + dy2, mode="slam", out=0.3)
    return fr

def chant(fr, t):
    """'الله، وحدات، القدس عربية' - each word lands exactly on the spoken word"""
    rows = [(["الله،", "وحدات،"], 690, [29.92, 30.74]), (["القدس", "عربية"], 890, [31.60, 32.26])]
    gap = 34
    for words, y, ts in rows:
        sizes = [(150, 0 if w in ("الله،", "القدس") else (6 if w == "وحدات،" else 7)) for w in words]
        inks = [ink_w(CH[w], s, d) for w, (s, d) in zip(words, sizes)]
        total = sum(inks) + gap * (len(words) - 1)
        x = 540 + total / 2                       # RTL: first word on the right
        for w, iw, t0 in zip(words, inks, ts):
            cx = x - iw / 2
            fr = put(fr, CH[w], t, t0, 32.82, cx, y, mode="slam", out=0.12)
            x -= iw + gap
    return fr


# ---------------------------------------------------------------- main
def main():
    th_reader = Reader(f"{ORIG}/talking_head_original.mov", TH_FILTER, W, H)
    if ONLY:
        os.makedirs(OUT, exist_ok=True)
        for tt in ONLY:
            i = int(round(tt * FPS))
            th = th_reader.get(min(i, 1283)).astype(np.float32) / 255.0
            fr = frame(i, th)
            cv2.imwrite(f"{OUT}/p_{tt:06.2f}.jpg", cv2.cvtColor(to_u8(fr), cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 88])
        return
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                            "-r", str(FPS), "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
                            "-c:v", "libx264", "-preset", "slow", "-crf", "12", "-tune", "film",
                            "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                            "-movflags", "+faststart", OUT], stdin=subprocess.PIPE)
    t0 = time.time()
    for i in range(NF):
        th_u8 = th_reader.get(min(i, 1283))
        th = th_u8.astype(np.float32) / 255.0
        fr = frame(i, th)
        if fr is None: fr = th
        if fr is th:
            enc.stdin.write(th_u8.tobytes())       # bit-exact passthrough of the speaker
        else:
            enc.stdin.write(to_u8(fr).tobytes())
        if i % 60 == 0:
            print(f"frame {i}/{NF}  {time.time() - t0:.0f}s", flush=True)
    enc.stdin.close(); enc.wait()
    print("done", OUT)

if __name__ == "__main__":
    main()
