import sys, subprocess
from lib import *
import envs as E
from envs import CYAN, BLUE, ORANGE, RED, AMBER, SILVER

SRC = '/root/.claude/uploads/3c922239-e04b-5f78-8375-d9004f696977/8e1b2a19-video_small.mp4'
NSRC = 2025
TEND = 69.5
NFR = int(TEND * FPS)

# ------------------------------------------------------------------ text styles
def T3(text, size=220, font_='mont', wght=900, rtl=False, depth=26, warm=False, red=False, tracking=0):
    if warm:
        return text3d(text, font_, size, wght, rtl, depth, (0.0, 1.0), (1.0, 0.95, 0.85), (0.95, 0.62, 0.32),
                      (0.22, 0.08, 0.03), tracking, (1.0, 0.85, 0.6))
    if red:
        return text3d(text, font_, size, wght, rtl, depth, (0.0, 1.0), (1.0, 0.86, 0.8), (0.95, 0.35, 0.2),
                      (0.25, 0.03, 0.02), tracking, (1.0, 0.7, 0.55))
    return text3d(text, font_, size, wght, rtl, depth, (0.0, 1.0), tracking=tracking)

def LBL(text, size=34, col=(0.85, 0.92, 1.0), tracking=8, wght=600):
    return text_flat(text, 'mont', size, wght, False, col, tracking)

def AR(text, size=60, col=(1, 1, 1), wght=800):
    return text_flat(text, 'cairo', size, wght, True, col)

def reveal(img, emis, spr, t, t0, t1, cx, cy, scale=1.0, glow_col=(0.3, 0.6, 1.0), fin=0.55, fout=0.35,
           rot0=-0.5, drift=0.06, glow=0.5, shadow=0.45):
    """cinematic 3D reveal: emerges from depth with focus pull + Y rotation settle + specular sweep"""
    if t < t0 or t > t1: return
    a = env(t, t0, t1, fin, fout)
    k = eout((t - t0) / (fin * 1.6))
    sc = scale * (0.55 + 0.45 * k) * (1 + drift * (t - t0) / max(1, t1 - t0))
    ry = rot0 * (1 - k) + 0.05 * math.sin((t - t0) * 0.8)
    dof = (1 - k) * 10
    sw = ((t - t0 - 0.25) / 1.1)
    draw_text3d(img, emis, spr, cx, cy, a, sc, ry, 0.12 * (1 - k), 0, dof, glow_col, glow,
                sw if 0 < sw < 1 else None, shadow)

def label(img, spr, t, t0, t1, cx, cy, anchor='c', fi=0.35, fo=0.3, slide=30):
    if t < t0 or t > t1: return
    a = env(t, t0, t1, fi, fo)
    k = eout((t - t0) / 0.6)
    draw_flat(img, spr, cx + (1 - k) * slide * (1 if anchor != 'r' else -1), cy, a, anchor)

def chapter(img, t, t0, num, title):
    if t < t0 or t > t0 + 3.0: return
    a = env(t, t0, t0 + 3.0, 0.4, 0.5)
    k = eout((t - t0) / 0.8)
    s1 = LBL(num, 26, (0.45, 0.75, 1.0), 6, 700); s2 = LBL(title, 26, (0.92, 0.95, 1.0), 9, 500)
    x = 64
    draw_flat(img, s1, x, 96, a, 'l')
    cv2.line(img, (x + s1.shape[1] + 14, 96), (int(x + s1.shape[1] + 14 + 70 * k), 96), (0.6, 0.8, 1.0), 2, cv2.LINE_AA)
    draw_flat(img, s2, x + s1.shape[1] + 100 + (1 - k) * 20, 96, a, 'l')

# ------------------------------------------------------------------ timeline
IMPACTS = [7.5, 11.9, 14.62, 18.9, 26.72, 32.82, 37.0, 44.54, 47.02, 54.2, 56.18, 65.44, 66.5]

def shake(t):
    dx = dy = 0.0
    for ti in IMPACTS:
        if 0 <= t - ti < 0.6:
            e = math.exp(-(t - ti) * 9) * (14 if ti in (14.62, 44.54) else 6)
            dx += e * math.sin((t - ti) * 95); dy += e * math.cos((t - ti) * 71)
    return dx, dy

def zoom(t):
    segs = [(4.2, 8.6, 1.0, 1.07), (8.6, 15.3, 1.02, 1.08), (18.6, 24.6, 1.0, 1.06), (28.6, 36.3, 1.02, 1.08),
            (42.6, 44.6, 1.06, 1.10), (46.9, 56.7, 1.0, 1.08), (56.7, 64.0, 1.03, 1.08), (64.0, TEND, 1.08, 1.16)]
    for a, b, z0, z1 in segs:
        if a <= t < b: return lerp(z0, z1, eio((t - a) / (b - a)))
    return 1.0

def cg_weight(t):
    """full-CG cutaway weight"""
    cuts = [(-1, 4.3), (15.3, 18.6), (24.6, 28.6), (36.3, 40.4), (40.4, 42.75), (44.62, 46.95)]
    w = 0.0
    for a, b in cuts:
        w = max(w, env(t, a, b, 0.0 if a < 0 else 0.22, 0.28))
    return w

def bg_weights(t):
    return {
        'machine': env(t, -1, 8.9, 0, 0.45),
        'chat': env(t, 8.45, 21.95, 0.45, 0.35),
        'city': env(t, 21.6, 34.25, 0.35, 0.4),
        'globe': env(t, 33.85, 40.5, 0.4, 0.2),
        'dissolve': env(t, 40.4, 44.62, 0.1, 0.08),
        'warm': env(t, 46.9, 56.95, 0.05, 0.5),
        'studio': env(t, 56.5, TEND + 1, 0.5, 0),
    }

def mood_col(t):
    if t < 21.8: return CYAN
    if t < 44.6: return ORANGE * 0.7 + RED * 0.3
    if t < 56.7: return AMBER
    return np.array([0.45, 0.65, 1.0]) * 0.6 + AMBER * 0.4

# ------------------------------------------------------------------ background (behind presenter) renderers
def render_bg(name, t):
    if name == 'machine':
        lt = t - 4.0
        cam = Cam((0, 1.6, -6 + 0.5 * lt), 0.0, 0.0, f=1250, cy=600)
        base, emis = E.env_machine(t, cam, core=(0, 7.2, 46))
        img = base + bloom(emis, 0.9)
        glow = np.zeros_like(img)
        reveal(img, glow, T3('700', 330, depth=34), t, 7.35, 9.2, 540, 330, 1.0, (0.3, 0.65, 1.0), rot0=-0.7)
        label(img, LBL('× HUMAN WORKLOAD', 30, (0.75, 0.88, 1.0), 10), t, 7.8, 9.0, 540, 548)
        return img + bloom(glow * 0.6, 1.0)
    if name == 'chat':
        lt = t - 8.4
        cam = Cam((0.6 * math.sin(lt * 0.15), 1.5, -2 + 0.25 * lt), 0.0, 0.0, f=1300, cy=520)
        base, emis = E.env_chat(t, cam, core=(0, 5.5, 26))
        img = base + bloom(emis, 0.9)
        glow = np.zeros_like(img)
        reveal(img, glow, T3('2024', 200), t, 8.7, 11.75, 540, 300, 1.0)
        reveal(img, glow, T3('KLARNA', 190, tracking=6), t, 11.85, 15.35, 540, 290, 1.0)
        label(img, LBL('SWEDISH PAYMENTS COMPANY', 28, (0.7, 0.85, 1.0), 10), t, 12.3, 15.3, 540, 470)
        if 14.62 <= t < 15.35:
            label(img, LBL('MARKET SHOCK', 28, (1.0, 0.55, 0.35), 12, 700), t, 14.62, 15.35, 540, 525, fi=0.1)
        # 2/3 ring chart
        if 18.6 <= t < 22.0:
            a = env(t, 18.6, 22.0, 0.3, 0.35)
            k = eout((t - 18.75) / 1.3)
            cx, cy, R = 540, 300, 250
            ring = np.zeros_like(img)
            cv2.ellipse(ring, (cx * 4, cy * 4), (R * 4, int(R * 0.42) * 4), -8, 0, 360, (0.15, 0.25, 0.45), 6, cv2.LINE_AA, 2)
            cv2.ellipse(ring, (cx * 4, cy * 4), (R * 4, int(R * 0.42) * 4), -8, -90, -90 + 240 * k, tuple(float(x) for x in CYAN * 1.6), 14, cv2.LINE_AA, 2)
            img += ring * a
            glow += ring * a * 0.8
            reveal(img, glow, T3('2/3', 250, depth=30), t, 18.75, 22.0, 540, 290, 1.0, rot0=-0.6)
            label(img, LBL('OF ALL CUSTOMER CHATS — HANDLED BY AI', 25, (0.75, 0.9, 1.0), 6), t, 19.3, 21.9, 540, 520)
        return img + bloom(glow * 0.6, 1.0)
    if name == 'city':
        lt = t - 21.6
        cam = Cam((0, 7 + 0.1 * lt, -14 + 1.3 * lt), 0.0, 0.0, f=1150, cy=760)
        conv = sstep(22.0, 34.0, t)
        base, emis = E.env_city(t, cam, conv)
        img = base + bloom(emis, 1.0)
        glow = np.zeros_like(img)
        reveal(img, glow, T3('IBM', 230, tracking=20), t, 23.1, 24.75, 540, 300, 1.0, (1.0, 0.5, 0.25))
        reveal(img, glow, T3('7,800', 230, depth=30), t, 28.45, 34.1, 540, 270, 1.0, (1.0, 0.5, 0.25), rot0=0)
        label(img, LBL('JOBS  ·  REPLACEABLE WITHIN 5 YEARS', 26, (1.0, 0.82, 0.7), 8), t, 28.8, 34.1, 540, 440)
        if 32.82 <= t < 34.1:
            a = env(t, 32.82, 34.1, 0.06, 0.3); k = eback((t - 32.82) / 0.35)
            spr = LBL('HIRING PAUSED', 40, (1, 1, 1), 14, 800)
            h_, w_ = spr.shape[:2]
            bx0, by0 = int(540 - w_ / 2 - 26), int(530 - h_ / 2 - 14)
            pad = img[by0:by0 + h_ + 28, bx0:bx0 + w_ + 52]
            pad[:] = pad * (1 - a * 0.9) + np.array([0.75, 0.08, 0.05]) * a * 0.9
            glow[by0:by0 + h_ + 28, bx0:bx0 + w_ + 52] += np.array([0.9, 0.15, 0.05]) * a * 0.5
            draw_flat(img, spr, 540, 530, a)
        return img + bloom(glow * 0.6, 1.0)
    if name == 'globe':
        lt = t - 33.85
        cam = Cam((0, 0, -17 + 0.2 * lt), 0, 0, f=1300, cy=330)
        base, emis = E.env_globe(t, cam, rot=-1.0 + t * 0.12, prog=sstep(34.0, 38.0, t), heat=sstep(34.5, 37.5, t))
        img = base + bloom(emis, 1.0)
        label(img, LBL('GOLDMAN SACHS  ·  GLOBAL ESTIMATE', 26, (1.0, 0.85, 0.72), 8), t, 34.3, 36.5, 540, 640 - 40)
        return img
    if name == 'dissolve':
        cam = Cam((0, 1.2, -9), 0, 0, f=1300, cy=430)
        base = vgrad((0.04, 0.012, 0.01), (0.008, 0.005, 0.008))
        emis = np.zeros((H, W, 3), np.float32)
        E.figures(emis, cam, t, sstep(40.6, 44.4, t), amt=1.0, scale=2.0)
        E.dust(emis, cam, t, col=(1.0, 0.6, 0.4), amt=0.7)
        emis += god_rays(540, -200, t, ORANGE * 0.8, amt=0.2, falloff=1200, seed=21)
        img = base + bloom(emis, 1.0)
        glow = np.zeros_like(img)
        reveal(img, glow, T3('البشر... خلص دورهم؟', 88, 'cairo', 900, True, depth=18, red=True), t, 42.85, 44.62,
               540, 300, 1.0, (1.0, 0.4, 0.2), fout=0.1)
        return img + bloom(glow * 0.5, 1.0)
    if name == 'warm':
        cam = Cam((0, 1.2, -10), 0, 0, f=1300, cy=520)
        base, emis = E.env_warm(t, cam, 1.0)
        # humans re-assemble (reverse of the dissolve)
        E.figures(emis, cam, t, 1 - sstep(49.9, 53.2, t), warm=1.0, amt=0.75 * env(t, 49.6, 54.3, 0.4, 0.5), scale=1.8)
        img = base + bloom(emis, 1.0)
        glow = np.zeros_like(img)
        reveal(img, glow, T3('2025', 220, warm=True), t, 46.95, 49.9, 540, 290, 1.0, (1.0, 0.65, 0.3))
        label(img, LBL('KLARNA', 40, (1.0, 0.92, 0.82), 22, 800), t, 48.35, 51.4, 540, 470)
        label(img, LBL('IS HIRING HUMANS AGAIN', 28, (1.0, 0.75, 0.45), 10, 700), t, 50.2, 51.4, 540, 525)
        # CEO admission
        if 51.45 <= t < 54.15:
            a = env(t, 51.45, 54.15, 0.3, 0.3)
            reveal(img, glow, T3('“', 300, 'mont', 900, depth=10, warm=True), t, 51.45, 54.15, 540, 250, 1.0, (1.0, 0.6, 0.3))
            label(img, LBL('THE CEO ADMITTED', 30, (1.0, 0.88, 0.75), 12, 700), t, 51.7, 54.15, 540, 420)
            label(img, AR('لما صار همّنا التكلفة... الجودة نزلت', 46, (1.0, 0.93, 0.85), 700), t, 52.7, 54.15, 540, 500)
        # QUALITY vs COST
        if 54.1 <= t < 57.0:
            a = env(t, 54.1, 57.0, 0.25, 0.4)
            reveal(img, glow, T3('COST', 92, depth=16), t, 54.15, 57.0, 250, 150, 1.0, (0.3, 0.6, 1.0), rot0=0.6)
            reveal(img, glow, T3('QUALITY', 92, depth=16, warm=True), t, 54.4, 57.0, 800, 150, 1.0, (1.0, 0.6, 0.3), rot0=-0.6)
            label(img, LBL('VS', 34, (1, 1, 1), 6, 800), t, 54.3, 57.0, 540, 152)
            # 3D bars
            base_y = 575
            hc = 300 * (1 - 0.55 * eout((t - 54.4) / 0.9))     # cost cut
            hq = 300 * (1 - 0.78 * eout((t - 56.15) / 0.6))    # quality drops
            for bx, hh, col in ((250, hc, np.array([0.3, 0.6, 1.0])), (800, hq, AMBER * (1 - sstep(56.1, 56.6, t) * 0.5) + RED * sstep(56.1, 56.6, t) * 0.5)):
                hh = max(10, hh)
                wf, dd = 110, 36
                front = np.array([[bx - wf / 2, base_y], [bx + wf / 2, base_y], [bx + wf / 2, base_y - hh], [bx - wf / 2, base_y - hh]])
                top = np.array([[bx - wf / 2, base_y - hh], [bx + wf / 2, base_y - hh], [bx + wf / 2 + dd, base_y - hh - dd * 0.6], [bx - wf / 2 + dd, base_y - hh - dd * 0.6]])
                side = np.array([[bx + wf / 2, base_y], [bx + wf / 2 + dd, base_y - dd * 0.6], [bx + wf / 2 + dd, base_y - hh - dd * 0.6], [bx + wf / 2, base_y - hh]])
                lay = img.copy()
                E.poly(lay, front, col * 0.55); E.poly(lay, side, col * 0.3); E.poly(lay, top, col * 1.0)
                img[:] = img * (1 - a) + lay * a
                g2 = np.zeros_like(img); E.poly(g2, top, col); glow += g2 * a * 0.6
            if t > 56.15:
                label(img, LBL('QUALITY ↓', 26, (1.0, 0.45, 0.3), 8, 800), t, 56.15, 57.0, 800, 612, fi=0.1)
        return img + bloom(glow * 0.6, 1.0)
    if name == 'studio':
        lt = t - 56.5
        cam = Cam((0.3 * math.sin(lt * 0.1), 1.5, -2 + 0.08 * lt), 0, 0, f=1300, cy=900)
        base, emis = E.env_studio(t, cam, 1.0, warm=0.5)
        camt = env(t, 57.3, 66.0, 1.0, 1.6)
        E.cubes(base, emis, cam, t, camt, pulse=env(t, 63.0, 64.4, 0.1, 0.3))
        img = base + bloom(emis, 1.0)
        glow = np.zeros_like(img)
        reveal(img, glow, T3('AI ≠ HUMAN', 130, depth=20, tracking=4), t, 57.85, 60.35, 540, 300, 1.0)
        reveal(img, glow, T3('REPETITIVE', 140, depth=22), t, 60.5, 64.3, 540, 260, 1.0, (0.3, 0.7, 1.0))
        reveal(img, glow, T3('WORK', 140, depth=22), t, 60.75, 64.3, 540, 420, 1.0, (0.3, 0.7, 1.0))
        return img + bloom(glow * 0.5, 1.0)
    raise ValueError(name)

# ------------------------------------------------------------------ full CG cutaways
def render_cg(t):
    out = np.zeros((H, W, 3), np.float32)
    glow = np.zeros_like(out)
    tot = 0
    def add(img, w):
        nonlocal out
        out += img * w
    # hook
    if t < 4.6:
        cam = Cam((0, 1.8, -10 + 2.4 * t), 0.0, 0.05, f=1250, cy=900)
        base, emis = E.env_machine(t, cam, core=(0, 6.5, 40))
        img = base + bloom(emis, 1.0)
        reveal(img, glow, T3('موظف واحد', 135, 'cairo', 1000, True, depth=26), t, 0.95, 4.6, 540, 1330, 1.0, rot0=-0.5)
        for i, (tt, s) in enumerate([(2.6, '24/7'), (3.0, 'NO SLEEP'), (3.4, 'NO DAYS OFF')]):
            label(img, LBL(s, 30, (0.7, 0.88, 1.0) if i else (0.35, 0.85, 1.0), 10, 700), t, tt, 4.6, 270 + i * 270 - (40 if i == 2 else 0), 1520)
        add(img, 1)
    elif t < 18.9:
        lt = t - 15.3
        cam = Cam((0.8 * math.sin(lt * 0.3), 3.2, 11 + 0.9 * lt), 0.0, 0.03, f=1250, cy=960)
        base, emis = E.env_chat(t, cam, core=(0, 4.4, 26))
        img = base + bloom(emis, 1.0)
        reveal(img, glow, T3('AI CUSTOMER', 125, depth=20, tracking=2), t, 15.55, 18.9, 540, 1330, 1.0)
        reveal(img, glow, T3('SERVICE', 125, depth=20, tracking=8), t, 15.75, 18.9, 540, 1480, 1.0)
        n = int(eio((t - 15.6) / 3.0) * 2300000)
        if t > 16.2:
            label(img, text_flat('{:,}'.format(n // 1000 * 1000) + '  CONVERSATIONS', 'mont', 30, 700, False, (0.4, 0.85, 1.0), 4),
                  t, 16.2, 18.9, 540, 1630, slide=0)
        add(img, 1)
    elif t < 28.8:
        lt = t - 24.6
        cam = Cam((1.2 * math.sin(lt * 0.4), 9 - 0.9 * lt, -6 + 5.0 * lt), 0.0, -0.08 + 0.02 * lt, roll=0.03 * math.sin(lt * 0.5), f=1100, cy=900)
        base, emis = E.env_city(t, cam, sstep(22.0, 34.0, t))
        img = base + bloom(emis, 1.0)
        reveal(img, glow, T3('7,800', 300, depth=38, red=True), t, 26.62, 28.8, 540, 820, 1.0, (1.0, 0.45, 0.2), rot0=-0.8)
        label(img, LBL('JOBS AT IBM', 34, (1.0, 0.85, 0.75), 16, 700), t, 27.0, 28.8, 540, 1030)
        add(img, 1)
    elif t < 40.6:
        lt = t - 36.3
        cam = Cam((0, 0.3, -11.5 + 0.35 * lt), 0, 0, f=1300, cy=700)
        base, emis = E.env_globe(t, cam, rot=-0.3 + (t - 36.3) * 0.1, prog=sstep(34.0, 38.0, t), heat=sstep(34.5, 37.5, t))
        img = base + bloom(emis, 1.0)
        reveal(img, glow, T3('300', 300, depth=36, red=True), t, 36.9, 40.6, 540, 1430, 1.0, (1.0, 0.45, 0.2), rot0=-0.7)
        reveal(img, glow, T3('MILLION', 120, depth=18, red=True, tracking=10), t, 37.15, 40.6, 540, 1610, 1.0, (1.0, 0.45, 0.2))
        label(img, LBL('JOBS EXPOSED WORLDWIDE', 28, (1.0, 0.82, 0.7), 10, 700), t, 37.6, 40.6, 540, 1735)
        add(img, 1)
    elif t < 44.0:
        lt = t - 40.4
        cam = Cam((0.5 * math.sin(lt * 0.4), 0.2, 3.5 + 0.7 * lt), 0, 0, f=1300, cy=1000)
        base = vgrad((0.04, 0.012, 0.01), (0.008, 0.005, 0.008))
        emis = np.zeros((H, W, 3), np.float32)
        E.figures(emis, cam, t, sstep(40.6, 44.4, t), amt=1.0, scale=2.0)
        E.dust(emis, cam, t, col=(1.0, 0.6, 0.4), amt=0.7)
        emis += god_rays(540, 200, t, ORANGE * 0.8, amt=0.18, falloff=1200, seed=21)
        img = base + bloom(emis, 1.1)
        add(img, 1)
    else:
        lt = t - 44.6
        cam = Cam((0.4 * math.sin(lt * 2.1), 3.0, 13 + 0.4 * lt), 0.0, 0.0, roll=0.02 * math.sin(lt * 7), f=1250, cy=960)
        fail = sstep(44.8, 46.4, t)
        base, emis = E.env_chat(t, cam, core=(0, 4.0, 26), fail=fail, coreamt=1.0 - 0.5 * fail)
        img = base + bloom(emis, 1.0)
        # glitch: rgb split + band displacement
        g = env(t, 44.62, 47.0, 0.05, 0.3) * (0.4 + 0.6 * fail)
        if g > 0.05:
            rng = np.random.default_rng(int(t * 30))
            sh = int(6 + 14 * g)
            img[:, :, 0] = np.roll(img[:, :, 0], sh, 1); img[:, :, 2] = np.roll(img[:, :, 2], -sh, 1)
            for _ in range(int(6 * g)):
                y0 = rng.integers(0, H - 80); hh = rng.integers(8, 60)
                img[y0:y0 + hh] = np.roll(img[y0:y0 + hh], rng.integers(-60, 60), 1)
        label(img, LBL('UNRESOLVED', 36, (1.0, 0.45, 0.35), 18, 800), t, 45.3, 47.0, 540, 1450, slide=0)
        label(img, LBL('CUSTOMER SATISFACTION ↓', 28, (1.0, 0.7, 0.62), 8, 700), t, 45.7, 47.0, 540, 1520, slide=0)
        add(img, 1)
    return out + bloom(glow * 0.6, 1.0)

# ------------------------------------------------------------------ presenter
def grade_foot(f):
    x = f.astype(np.float32) / 255
    lum = x @ np.array([0.299, 0.587, 0.114], np.float32)
    x = 0.5 + (x - 0.5) * 1.07
    sat = 0.93
    x = lum[:, :, None] + (x - lum[:, :, None]) * sat
    x += (1 - lum[:, :, None]) ** 2 * np.array([-0.012, 0.0, 0.02], np.float32)   # cool shadows
    x += lum[:, :, None] ** 2 * np.array([0.015, 0.006, -0.01], np.float32)          # warm highlights
    return np.clip(x, 0, 1)

def frame(t, foot_u8, matte_u8):
    z = zoom(t)
    cx, cy = 640, 880
    M = np.float32([[z, 0, cx - z * cx], [0, z, cy - z * cy]])
    foot = grade_foot(foot_u8)
    foot = cv2.warpAffine(foot, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    m = cv2.resize(matte_u8.astype(np.float32) / 255, (W, H), interpolation=cv2.INTER_LINEAR)
    m = cv2.warpAffine(m, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    m = np.clip((m - 0.08) / 0.84, 0, 1)
    m = blur(m, 1.2)[:, :, None]

    cg = cg_weight(t)
    out = None
    if cg < 0.999:
        bw = bg_weights(t)
        envimg = np.zeros((H, W, 3), np.float32); tot = 0.0
        for k, w in bw.items():
            if w > 0.002:
                envimg += render_bg(k, t) * w; tot += w
        bgmix = min(1.0, tot)
        if tot > 1: envimg /= tot
        envimg = blur(envimg, 1.4)        # gentle depth of field behind the presenter
        # relight presenter to sit inside the environment
        mc = np.array(mood_col(t), np.float32)
        m2 = m[:, :, 0]; rim = np.clip(m2 - blur(m2, 10), 0, 1)[:, :, None]
        person = foot * (1 - 0.12 * bgmix)
        yy = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
        person = person * (1 - bgmix * 0.28 * np.clip((yy - 0.55) / 0.45, 0, 1))   # darken lower body
        person = person + rim * mc * 0.75 * bgmix
        if tot < 1: bg = foot * (1 - tot) + envimg
        else: bg = envimg
        out = bg * (1 - m) + person * m
        # light spill wrap at matte edge
        out += blur(envimg, 18) * (m * (1 - m) * 4) * 0.35
    if cg > 0.001:
        cgimg = render_cg(t)
        out = cgimg if out is None else out * (1 - cg) + cgimg * cg

    # ---------------- foreground overlays
    chapter(out, t, 0.3, '01', 'THE MACHINE')
    chapter(out, t, 8.75, '02', 'KLARNA  ·  2024')
    chapter(out, t, 21.8, '03', 'THE WAVE')
    chapter(out, t, 44.75, '04', 'THE TWIST')
    chapter(out, t, 56.8, '05', 'THE QUESTION')
    # final question (over torso, never over the face)
    if t > 65.3:
        glow = np.zeros_like(out)
        a = sstep(65.3, 65.9, t)
        yy = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
        out *= 1 - a * 0.65 * np.clip((yy - 0.62) / 0.25, 0, 1)
        reveal(out, glow, T3('شغلك إنت...', 150, 'cairo', 1000, True, depth=22), t, 65.35, TEND + 1, 540, 1440, 1.0,
               (0.35, 0.65, 1.0), fout=0.01, rot0=0.5, drift=0.03, glow=0.45)
        reveal(out, glow, T3('بيتكرّر؟', 210, 'cairo', 1000, True, depth=28, warm=True), t, 66.42, TEND + 1, 540, 1650, 1.0,
               (1.0, 0.6, 0.3), fout=0.01, rot0=-0.6, drift=0.03, glow=0.55)
        out += bloom(glow * 0.6, 1.0) - glow * 0.6

    # ---------------- transitions: light flashes on cuts
    fl = 0.0
    for tc, amp in [(4.3, 0.55), (15.3, 0.4), (18.6, 0.35), (21.8, 0.35), (24.6, 0.45), (28.6, 0.35), (36.3, 0.4),
                    (40.4, 0.3), (46.95, 0.6), (56.7, 0.35)]:
        fl += amp * math.exp(-((t - tc) / 0.09) ** 2)
    if fl > 0.01:
        out += fl * np.array([0.75, 0.85, 1.0], np.float32)
    # twist: hard cut to black for a beat
    if 44.52 <= t < 44.66: out *= 0.03
    # shake
    dx, dy = shake(t)
    if abs(dx) + abs(dy) > 0.3:
        out = cv2.warpAffine(out, np.float32([[1.01, 0, dx - 5.4], [0, 1.01, dy - 9.6]]), (W, H), borderMode=cv2.BORDER_REFLECT)
    return post(out, t)

VIG = None
def post(x, t):
    global VIG
    if VIG is None:
        y, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        r = np.sqrt(((xx - W / 2) / (W * 0.75)) ** 2 + ((y - H * 0.45) / (H * 0.7)) ** 2)
        VIG = np.clip(1 - 0.55 * r ** 2.2, 0.25, 1)[:, :, None]
    x = x * VIG
    # soft shoulder (protects skin, rolls off emissive highlights)
    hi = x > 0.8
    x = np.where(hi, 0.8 + 0.2 * np.tanh((x - 0.8) / 0.2), x)
    # fades
    x *= sstep(0.0, 0.35, t) * (1 - sstep(TEND - 0.7, TEND, t))
    # grain
    rng = np.random.default_rng(int(t * 1000))
    g = rng.normal(0, 0.012, (H // 2, W // 2)).astype(np.float32)
    x += cv2.resize(g, (W, H))[:, :, None]
    return np.clip(x, 0, 1)

# ------------------------------------------------------------------ worker
def run(f0, f1, outpath):
    import glob
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-ss', f'{min(f0, NSRC - 1) / FPS:.4f}', '-i', SRC,
                          '-vf', f'scale={W}:{H}:flags=lanczos', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
                         stdout=subprocess.PIPE)
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}',
                            '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '15',
                            '-pix_fmt', 'yuv420p', outpath], stdin=subprocess.PIPE)
    last = None; lastm = None
    for i in range(f0, f1):
        if i < NSRC:
            b = p.stdout.read(W * H * 3)
            if len(b) == W * H * 3:
                last = np.frombuffer(b, np.uint8).reshape(H, W, 3)
                lastm = cv2.imread(f'{S}/mattes/{min(i, NSRC - 1):05d}.png', 0)
        if last is None:
            # chunk starting past source end
            q = subprocess.run(['ffmpeg', '-v', 'error', '-sseof', '-0.1', '-i', SRC, '-vf', f'scale={W}:{H}:flags=lanczos',
                                '-frames:v', '1', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
            last = np.frombuffer(q[:W * H * 3], np.uint8).reshape(H, W, 3)
            lastm = cv2.imread(f'{S}/mattes/{NSRC - 1:05d}.png', 0)
        img = frame(i / FPS, last, lastm)
        enc.stdin.write((img * 255 + 0.5).astype(np.uint8).tobytes())
    enc.stdin.close(); enc.wait(); p.kill()

if __name__ == '__main__':
    if sys.argv[1] == 'still':
        import glob
        for tt in sys.argv[2:]:
            t = float(tt); i = min(int(t * FPS), NSRC - 6)
            fr = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{i / FPS:.4f}', '-i', SRC, '-vf', f'scale={W}:{H}:flags=lanczos',
                                 '-frames:v', '1', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
            foot = np.frombuffer(fr[:W * H * 3], np.uint8).reshape(H, W, 3)
            mt = cv2.imread(f'{S}/mattes/{i:05d}.png', 0)
            import time; t0 = time.time()
            img = frame(t, foot, mt)
            print(tt, f'{time.time() - t0:.2f}s')
            cv2.imwrite(f'{S}/stills/s_{t:05.2f}.jpg', (img[:, :, ::-1] * 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 88])
    else:
        run(int(sys.argv[2]), int(sys.argv[3]), sys.argv[4])
