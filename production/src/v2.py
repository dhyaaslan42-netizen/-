"""v2 compositor: presenter keeps the ORIGINAL room background; 3D lives in full-screen B-roll cutaways."""
import sys, subprocess
from lib import *
import envs as E
from envs import CYAN, BLUE, ORANGE, RED, AMBER
import main as M
from main import T3, LBL, AR, reveal, label, chapter, grade_foot, post, SRC, NSRC, TEND, NFR
import scenes2 as S2

CUTS = [(-1, 4.3), (5.6, 7.35), (12.95, 18.6), (24.6, 28.6), (30.9, 33.9), (36.3, 40.4), (40.4, 42.75),
        (44.62, 46.95), (49.9, 52.6), (60.4, 63.9)]
FLASH = [4.3, 5.6, 7.35, 12.95, 15.3, 18.6, 24.6, 28.6, 30.9, 33.9, 36.3, 40.4, 42.75, 46.95, 49.9, 52.6, 60.4, 63.9]
ZOOMS = [(4.3, 5.6, 1.0, 1.03), (7.35, 12.95, 1.0, 1.07), (18.6, 24.6, 1.0, 1.06), (28.6, 30.9, 1.02, 1.05),
         (33.9, 36.3, 1.0, 1.04), (42.75, 44.6, 1.05, 1.09), (46.95, 49.9, 1.0, 1.04), (52.6, 60.4, 1.0, 1.08),
         (63.9, TEND, 1.06, 1.15)]

def cg_weight(t):
    w = 0.0
    for a, b in CUTS:
        w = max(w, env(t, a, b, 0.0 if a < 0 else 0.2, 0.25))
    return w

def zoom(t):
    for a, b, z0, z1 in ZOOMS:
        if a <= t < b: return lerp(z0, z1, eio((t - a) / (b - a)))
    return 1.0

def render_cg(t):
    if 5.6 <= t <= 7.35: return S2.scene_icons(t)
    if 12.95 <= t < 15.3: return S2.scene_chart(t)
    if 30.9 <= t <= 33.9: return S2.scene_files(t)
    if 49.9 <= t <= 52.6: return S2.scene_humans(t)
    if 60.4 <= t <= 63.9: return S2.scene_conveyor(t)
    return M.render_cg(t)

def grade_tint(t):
    if t < 21.6: return np.array([0.93, 0.98, 1.06], np.float32)
    if t < 44.6: return np.array([1.06, 0.96, 0.92], np.float32)
    if t < 56.7: return np.array([1.07, 1.0, 0.9], np.float32)
    return np.array([0.98, 0.99, 1.03], np.float32)

TOPG = np.clip(1 - np.linspace(0, 1, H, dtype=np.float32) / 0.42, 0, 1)[:, None, None] ** 1.1

def overlays(img, glow, t):
    """titles drawn on the real room, BEHIND the presenter (head passes in front)."""
    reveal(img, glow, T3('700', 330, depth=34), t, 7.35, 8.9, 540, 320, 1.0, rot0=-0.7)
    label(img, LBL('× HUMAN WORKLOAD', 30, (0.85, 0.93, 1.0), 10, 700), t, 7.7, 8.85, 540, 545)
    reveal(img, glow, T3('2024', 200), t, 8.7, 11.75, 540, 300, 1.0)
    reveal(img, glow, T3('KLARNA', 190, tracking=6), t, 11.8, 12.95, 540, 290, 1.0, fout=0.15)
    label(img, LBL('SWEDISH PAYMENTS COMPANY', 28, (0.85, 0.92, 1.0), 10, 700), t, 12.05, 12.95, 540, 470, fo=0.15)
    if 18.6 <= t < 22.0:
        a = env(t, 18.6, 22.0, 0.3, 0.35); k = eout((t - 18.75) / 1.3)
        cx, cy, R = 540, 300, 250
        ring = np.zeros_like(img)
        cv2.ellipse(ring, (cx * 4, cy * 4), (R * 4, int(R * 0.42) * 4), -8, 0, 360, (0.25, 0.35, 0.55), 6, cv2.LINE_AA, 2)
        cv2.ellipse(ring, (cx * 4, cy * 4), (R * 4, int(R * 0.42) * 4), -8, -90, -90 + 240 * k, tuple(float(x) for x in CYAN * 1.5), 14, cv2.LINE_AA, 2)
        img += ring * a; glow += ring * a * 0.8
        reveal(img, glow, T3('2/3', 250, depth=30), t, 18.75, 22.0, 540, 290, 1.0, rot0=-0.6)
        label(img, LBL('OF CUSTOMER CHATS — HANDLED BY AI', 25, (0.88, 0.95, 1.0), 6, 700), t, 19.3, 21.9, 540, 520)
    reveal(img, glow, T3('IBM', 230, tracking=20), t, 23.1, 24.6, 540, 300, 1.0, (1.0, 0.5, 0.25), fout=0.15)
    reveal(img, glow, T3('7,800', 230, depth=30, red=True), t, 28.45, 30.9, 540, 270, 1.0, (1.0, 0.5, 0.25), rot0=0, fout=0.15)
    label(img, LBL('JOBS  ·  REPLACEABLE WITHIN 5 YEARS', 26, (1.0, 0.88, 0.8), 8, 700), t, 28.8, 30.9, 540, 440, fo=0.15)
    reveal(img, glow, T3('GOLDMAN', 150, tracking=8), t, 34.2, 36.3, 540, 230, 1.0, (1.0, 0.55, 0.3), fout=0.15)
    reveal(img, glow, T3('SACHS', 150, tracking=14), t, 34.4, 36.3, 540, 390, 1.0, (1.0, 0.55, 0.3), fout=0.15)
    label(img, LBL('GLOBAL ESTIMATE', 28, (1.0, 0.88, 0.78), 12, 700), t, 34.7, 36.3, 540, 530, fo=0.15)
    reveal(img, glow, T3('البشر... خلص دورهم؟', 88, 'cairo', 900, True, depth=18, red=True), t, 42.85, 44.52,
           540, 300, 1.0, (1.0, 0.4, 0.2), fout=0.05)
    reveal(img, glow, T3('2025', 220, warm=True), t, 46.95, 49.9, 540, 290, 1.0, (1.0, 0.65, 0.3), fout=0.15)
    label(img, LBL('SAME COMPANY: KLARNA', 30, (1.0, 0.92, 0.82), 12, 800), t, 48.35, 49.9, 540, 480, fo=0.15)
    if 52.6 <= t < 54.15:
        reveal(img, glow, T3('“', 300, 'mont', 900, depth=10, warm=True), t, 52.6, 54.15, 540, 240, 1.0, (1.0, 0.6, 0.3))
        label(img, LBL('THE CEO ADMITTED', 30, (1.0, 0.92, 0.82), 12, 700), t, 52.7, 54.15, 540, 410)
        label(img, AR('لما صار همّنا التكلفة... الجودة نزلت', 46, (1.0, 0.95, 0.88), 800), t, 52.9, 54.15, 540, 495)
    if 54.1 <= t < 57.0:
        a = env(t, 54.1, 57.0, 0.25, 0.4)
        reveal(img, glow, T3('COST', 92, depth=16), t, 54.15, 57.0, 250, 150, 1.0, (0.3, 0.6, 1.0), rot0=0.6)
        reveal(img, glow, T3('QUALITY', 92, depth=16, warm=True), t, 54.4, 57.0, 800, 150, 1.0, (1.0, 0.6, 0.3), rot0=-0.6)
        label(img, LBL('VS', 34, (1, 1, 1), 6, 800), t, 54.3, 57.0, 540, 152)
        base_y = 575
        hc = 300 * (1 - 0.55 * eout((t - 54.4) / 0.9))
        hq = 300 * (1 - 0.78 * eout((t - 56.15) / 0.6))
        for bx, hh, col in ((250, hc, np.array([0.3, 0.6, 1.0])), (800, hq, AMBER * (1 - sstep(56.1, 56.6, t) * 0.5) + RED * sstep(56.1, 56.6, t) * 0.5)):
            hh = max(10, hh); wf, dd = 110, 36
            front = np.array([[bx - wf / 2, base_y], [bx + wf / 2, base_y], [bx + wf / 2, base_y - hh], [bx - wf / 2, base_y - hh]])
            top = np.array([[bx - wf / 2, base_y - hh], [bx + wf / 2, base_y - hh], [bx + wf / 2 + dd, base_y - hh - dd * 0.6], [bx - wf / 2 + dd, base_y - hh - dd * 0.6]])
            side = np.array([[bx + wf / 2, base_y], [bx + wf / 2 + dd, base_y - dd * 0.6], [bx + wf / 2 + dd, base_y - hh - dd * 0.6], [bx + wf / 2, base_y - hh]])
            lay = img.copy()
            E.poly(lay, front, col * 0.55); E.poly(lay, side, col * 0.3); E.poly(lay, top, col * 1.0)
            img[:] = img * (1 - a) + lay * a
            g2 = np.zeros_like(img); E.poly(g2, top, col); glow += g2 * a * 0.6
        if t > 56.15:
            label(img, LBL('QUALITY ↓', 26, (1.0, 0.5, 0.35), 8, 800), t, 56.15, 57.0, 800, 612, fi=0.1)
    reveal(img, glow, T3('AI ≠ HUMAN', 130, depth=20, tracking=4), t, 57.85, 60.4, 540, 300, 1.0, fout=0.15)

def title_band(t):
    """how much to darken the top of the room for title legibility"""
    tt = [(7.3, 8.9), (8.6, 12.95), (18.6, 22.0), (23.0, 24.6), (28.4, 30.9), (34.1, 36.3), (42.8, 44.52),
          (46.95, 49.9), (52.6, 57.0), (57.8, 60.4)]
    return max([env(t, a, b, 0.35, 0.3) for a, b in tt] + [0.0])

def frame(t, foot_u8, matte_u8):
    z = zoom(t); cx, cy = 640, 880
    Mx = np.float32([[z, 0, cx - z * cx], [0, z, cy - z * cy]])
    cg = cg_weight(t)
    out = None
    if cg < 0.999:
        foot = grade_foot(foot_u8)
        foot = cv2.warpAffine(foot, Mx, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        m = cv2.resize(matte_u8.astype(np.float32) / 255, (W, H), interpolation=cv2.INTER_LINEAR)
        m = cv2.warpAffine(m, Mx, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        m = blur(np.clip((m - 0.08) / 0.84, 0, 1), 1.2)[:, :, None]
        foot = foot * grade_tint(t)
        room = foot * (1 - 0.68 * title_band(t) * TOPG)          # original room, only graded / darkened at top
        glow = np.zeros_like(room)
        overlays(room, glow, t)
        room = room + bloom(glow * 0.5, 1.0) - glow * 0.5
        out = room * (1 - m) + foot * m
    if cg > 0.001:
        cgimg = render_cg(t)
        out = cgimg if out is None else out * (1 - cg) + cgimg * cg
    chapter(out, t, 0.3, '01', 'THE MACHINE')
    chapter(out, t, 8.75, '02', 'KLARNA  ·  2024')
    chapter(out, t, 21.8, '03', 'THE WAVE')
    chapter(out, t, 44.75, '04', 'THE TWIST')
    chapter(out, t, 56.8, '05', 'THE QUESTION')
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
    fl = sum(0.4 * math.exp(-((t - tc) / 0.09) ** 2) for tc in FLASH)
    if fl > 0.01: out = out + fl * np.array([0.75, 0.85, 1.0], np.float32)
    if 44.52 <= t < 44.66: out = out * 0.03
    dx, dy = M.shake(t)
    if abs(dx) + abs(dy) > 0.3:
        out = cv2.warpAffine(out, np.float32([[1.01, 0, dx - 5.4], [0, 1.01, dy - 9.6]]), (W, H), borderMode=cv2.BORDER_REFLECT)
    return post(out, t)

M.frame = frame   # main.run() uses frame()

if __name__ == '__main__':
    if sys.argv[1] == 'still':
        for tt in sys.argv[2:]:
            t = float(tt); i = min(int(t * FPS), NSRC - 6)
            fr = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{i / FPS:.4f}', '-i', SRC, '-vf', f'scale={W}:{H}:flags=lanczos',
                                 '-frames:v', '1', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
            foot = np.frombuffer(fr[:W * H * 3], np.uint8).reshape(H, W, 3)
            mt = cv2.imread(f'{S}/mattes/{i:05d}.png', 0)
            img = frame(t, foot, mt)
            cv2.imwrite(f'{S}/stills2/s_{t:05.2f}.jpg', (img[:, :, ::-1] * 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 88])
        print('ok')
    else:
        M.run(int(sys.argv[2]), int(sys.argv[3]), sys.argv[4])
