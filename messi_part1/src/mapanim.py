"""Historical-style map: Rosario (Argentina) -> Barcelona (Spain). Built from Natural Earth (public domain) data."""
import json, numpy as np, cv2, math
from engine import *

ROSARIO = (-60.65, -32.95)
BARCA = (2.17, 41.39)
LON0, LON1, LAT0, LAT1 = -100.0, 40.0, -62.0, 66.0
PPD = 30  # plate pixels per degree
PW, PH = int((LON1 - LON0) * PPD), int((LAT1 - LAT0) * PPD)

def ll2p(lon, lat): return ((lon - LON0) * PPD, (LAT1 - lat) * PPD)

_PLATE = None
def map_plate():
    global _PLATE
    if _PLATE is not None: return _PLATE
    gj = json.load(open(f'{ROOT}/assets/map/countries50.geojson'))
    SS = 2
    land = np.zeros((PH * SS // 2, PW * SS // 2), np.uint8)  # half-res masks, then upsample (keeps memory sane)
    hl_ar = np.zeros_like(land); hl_es = np.zeros_like(land); border = np.zeros_like(land)
    sc = SS / 2
    for ft in gj['features']:
        name = ft['properties'].get('ADMIN') or ft['properties'].get('NAME')
        g = ft['geometry']; polys = g['coordinates'] if g['type'] == 'MultiPolygon' else [g['coordinates']]
        for poly in polys:
            for ri, ring in enumerate(poly):
                pts = np.array([ll2p(x, y) for x, y in ring], np.float32) * sc
                pts = np.round(pts * 4).astype(np.int32)
                if ri == 0:
                    cv2.fillPoly(land, [pts], 255, cv2.LINE_AA, shift=2)
                    if name == 'Argentina': cv2.fillPoly(hl_ar, [pts], 255, cv2.LINE_AA, shift=2)
                    if name == 'Spain': cv2.fillPoly(hl_es, [pts], 255, cv2.LINE_AA, shift=2)
                cv2.polylines(border, [pts], True, 255, 1, cv2.LINE_AA, shift=2)
    up = lambda m: cv2.resize(m, (PW, PH), interpolation=cv2.INTER_LINEAR).astype(np.float32)[..., None] / 255
    land, hl_ar, hl_es, border = up(land), up(hl_ar), up(hl_es), up(border)
    sea = np.array([0.035, 0.045, 0.055], np.float32); ground = np.array([0.15, 0.135, 0.11], np.float32)
    base = np.ones((PH, PW, 3), np.float32) * sea
    # graticule
    for lon in range(-100, 41, 10):
        x = int(ll2p(lon, 0)[0]); base[:, max(0, x - 1):x + 1] += 0.025
    for lat in range(-60, 67, 10):
        y = int(ll2p(0, lat)[1]); base[max(0, y - 1):y + 1] += 0.025
    base = base * (1 - land) + ground * land
    coast = cv2.GaussianBlur(land[..., 0], (0, 0), 2.2)[..., None]
    base += (coast * (1 - land)) * np.array([0.05, 0.06, 0.06], np.float32)  # sea glow on coast
    base = base * (1 - border * 0.8) + np.array([0.52, 0.48, 0.40], np.float32) * border * 0.8
    # paper texture
    r = np.random.default_rng(3)
    tex = cv2.GaussianBlur(r.normal(0, 1, (PH // 8, PW // 8)).astype(np.float32), (0, 0), 2)
    tex = cv2.resize(tex, (PW, PH))[..., None]
    base *= (1 + tex * 0.06)
    _PLATE = dict(base=base, ar=hl_ar, es=hl_es)
    return _PLATE

def render_map(t, T0, T1, labels):
    """camera: Argentina close -> wide (both) -> Spain. Returns canvas image + label draws."""
    P = map_plate()
    k = (t - T0) / (T1 - T0)
    gold = np.array([0.62, 0.47, 0.20], np.float32)
    # highlight intensities
    a_ar = 0.55 * sstep(-0.02, 0.08, k)
    a_es = 0.65 * sstep(0.62, 0.78, k)
    # camera keyframes (centre lon/lat, canvas px per degree)
    keys = [(0.0, (-63, -35), 30.0), (0.18, (-60, -31), 26.0), (0.62, (-29, 4), 16.0), (1.0, (-1, 39), 34.0)]
    for i in range(len(keys) - 1):
        if keys[i][0] <= k <= keys[i + 1][0] or (i == len(keys) - 2):
            ka, kb = keys[i], keys[i + 1]; break
    u = eio(clamp((k - ka[0]) / (kb[0] - ka[0])))
    # interpolate zoom in log space for a smooth dolly
    z = math.exp(lerp(math.log(ka[2]), math.log(kb[2]), u))
    cx = lerp(ka[1][0], kb[1][0], u); cy = lerp(ka[1][1], kb[1][1], u)
    s = z / PPD
    px, py = ll2p(cx, cy)
    M = np.array([[s, 0, W / 2 - s * px], [0, s, H / 2 - s * py]], np.float32)
    base = P['base'] + P['ar'] * gold * a_ar + P['es'] * gold * a_es
    img = cv2.warpAffine(base, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0.035, 0.045, 0.055))
    to_c = lambda lon, lat: (M[0, 0] * ll2p(lon, lat)[0] + M[0, 2], M[1, 1] * ll2p(lon, lat)[1] + M[1, 2])
    # arc (quadratic bezier bowed north-west), drawn progressively
    p0 = np.array(to_c(*ROSARIO)); p2 = np.array(to_c(*BARCA))
    ctrl = np.array(to_c(-45, 30))
    prog = sstep(0.22, 0.80, k)
    ov = np.zeros((H, W), np.float32)
    if prog > 0:
        ts = np.linspace(0, prog, 160)
        pts = ((1 - ts) ** 2)[:, None] * p0 + (2 * (1 - ts) * ts)[:, None] * ctrl + (ts ** 2)[:, None] * p2
        pi = np.round(pts * 4).astype(np.int32)
        # dashed line
        for j in range(0, len(pi) - 1, 2):
            cv2.line(ov, tuple(pi[j]), tuple(pi[j + 1]), 1.0, 3, cv2.LINE_AA, shift=2)
        head = pts[-1]
        cv2.circle(ov, (int(head[0] * 4), int(head[1] * 4)), 4 * 7, 1.0, -1, cv2.LINE_AA, shift=2)
    glow = cv2.GaussianBlur(ov, (0, 0), 6)
    lc = np.array([1.0, 0.86, 0.55], np.float32)
    img = img * (1 - ov[..., None]) + lc * ov[..., None] + lc * glow[..., None] * 0.9
    # city dots with pulse
    for (lon, lat), on in ((ROSARIO, 0.02), (BARCA, 0.74)):
        if k < on: continue
        c = to_c(lon, lat); q = (t - (T0 + on * (T1 - T0)))
        d = np.zeros((H, W), np.float32)
        cv2.circle(d, (int(c[0] * 4), int(c[1] * 4)), 4 * 9, 1.0, -1, cv2.LINE_AA, shift=2)
        rr = 10 + 60 * ((q * 1.2) % 1.0); aa = 1 - ((q * 1.2) % 1.0)
        cv2.circle(d, (int(c[0] * 4), int(c[1] * 4)), int(4 * rr), float(aa), 3 * 4 // 4 + 2, cv2.LINE_AA, shift=2)
        img = img * (1 - d[..., None]) + np.array([1.0, 0.92, 0.7], np.float32) * d[..., None]
        img += cv2.GaussianBlur(d, (0, 0), 10)[..., None] * np.array([1.0, 0.7, 0.3], np.float32) * 0.6
    pos = dict(rosario=to_c(*ROSARIO), barca=to_c(*BARCA), ar=to_c(-66, -38), es=to_c(-3.7, 40.2))
    return img, pos, k
