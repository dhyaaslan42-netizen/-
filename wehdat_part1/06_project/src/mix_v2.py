"""Sound design + music + ducking for Al-Wehdat Part 1.  Output: 48 kHz stereo WAV (pre-master)."""
import subprocess, numpy as np, sys
from scipy.signal import butter, sosfilt

SR = 48000
DUR = 44.6
N = int(DUR * SR)
A = "/home/user/-/wehdat_part1/04_audio"
ORIG = "/home/user/-/wehdat_part1/00_backup_originals"
OUT = sys.argv[1] if len(sys.argv) > 1 else f"{A}/mix_premaster.wav"

def load(path, ch=2, rate=1.0):
    af = f"asetrate={int(SR*rate)},aresample={SR}" if rate != 1.0 else "anull"
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-af", af, "-ac", str(ch), "-ar", str(SR),
                          "-f", "f32le", "-"], capture_output=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, ch).copy()

def db(x): return 10 ** (x / 20)

def fade(x, fi=0.01, fo=0.05):
    n = len(x); a = int(fi * SR); b = int(fo * SR)
    if a: x[:a] *= np.linspace(0, 1, a)[:, None]
    if b: x[-b:] *= np.linspace(1, 0, b)[:, None]
    return x

def seg(x, s0, s1=None):
    a = int(s0 * SR); b = len(x) if s1 is None else int(s1 * SR)
    return x[a:b].copy()

def lp(x, f): return sosfilt(butter(2, f, 'low', fs=SR, output='sos'), x, axis=0)
def hp(x, f): return sosfilt(butter(2, f, 'high', fs=SR, output='sos'), x, axis=0)

music = np.zeros((N, 2), np.float32)   # ducked under voice
sfx = np.zeros((N, 2), np.float32)     # lightly ducked
amb = np.zeros((N, 2), np.float32)     # crowd ambience, ducked

def put(bus, x, t, gain_db=0.0, fi=0.005, fo=0.05):
    x = fade(x.copy(), fi, fo) * db(gain_db)
    a = int(t * SR)
    if a < 0: x = x[-a:]; a = 0
    b = min(N, a + len(x))
    bus[a:b] += x[:b - a]

def auto(bus, pts):
    """gain automation, pts = [(t, dB), ...] linear in dB"""
    ts = np.array([p[0] for p in pts]); gs = np.array([p[1] for p in pts])
    tt = np.arange(N) / SR
    bus *= db(np.interp(tt, ts, gs))[:, None].astype(np.float32)

# ------------------------------------------------------------------ MUSIC
M = lambda n: load(f"{A}/music/{n}.mp3")
dark = M("dark_atmos_488362")            # mysterious opening
strings = M("doc_strings_631776")        # nostalgic, B major
epic = M("epic_strings_382250")          # powerful, B minor
susp = M("cine_suspense_236894")         # suspense ending
oud = M("oud_F1_550874")                 # F# oud pluck (fits B)

put(music, seg(dark, 30.0, 40.6), 0.0, -2, 0.02, 0.8)            # 0 -> 10.6
put(music, seg(strings, 14.0, 27.3), 10.0, -1, 0.35, 1.2)         # 10 -> 23.2
put(music, seg(oud, 0, 5.5), 11.90, -9, 0.003, 1.5)               # "مركز شباب الوحدات"
put(music, seg(epic, 0.0, 18.0), 24.02, 0, 0.004, 0.9)            # the reveal -> 41.7
put(music, seg(susp, 0.0, 8.6), 36.6, -2, 1.2, 1.6)               # 36.4 -> 45
auto(music, [(0, -3), (3.5, -1), (9.6, 0), (10.02, -4), (10.55, 0), (20.5, 0), (22.4, -7),
             (23.30, -30), (23.45, -80), (24.0, -80), (24.02, 0), (35.6, 0), (37.4, -3),
             (40.0, -1), (42.6, 2), (44.6, -6)])

# ------------------------------------------------------------------ SFX (each event a different sound)
S = lambda n, r=1.0: load(f"{A}/sfx/{n}.mp3", rate=r)
boom = S("impact_boom_535412")           # three distinct hits at 0.05 / 2.6 / 7.25 s in the file
deepest = S("deepestboom_248150")
trailer = S("trailerboom_207755")
kinoton = S("hit_kinoton_347561")
deep = S("impact_deep_377303")
bass = S("bassboom_268084")
rtens = S("riser_tension_493542")
rimp = S("riser_impact_244249")
rpan = S("riser_panned_354171")
wdeep = S("whoosh_deep_351256")
wproc = S("whoosh_processed_327990")
sh1 = S("shutter_271010")
sh2 = S("shutter_554268")
film = S("film_wind_shutter_585474")

# 0.00 hook impact + air
put(sfx, seg(boom, 0.0, 2.4), 0.0, -6, 0.002, 0.6)
put(sfx, seg(wproc, 0.6, 2.6), -0.05, -10, 0.002, 0.5)
# 3.68 "مخيّم" text slam
put(sfx, seg(deep, 0, 2.0), 3.68, -9, 0.001, 0.5)
# 4.20 archive print reveal - camera shutter
put(sfx, seg(sh1, 0.55, 1.5), 4.34 - 0.15, -2, 0.002, 0.1)
# 4.2 -> 7.84 tension riser landing on "أول ألتراس"
put(sfx, seg(rtens, 5.8, 9.62), 7.44 - 3.82, -14, 0.6, 0.03)
# 5.86 archive -> colour whip
put(sfx, seg(wdeep, 0.2, 1.6), 5.97 - 0.40, -6, 0.01, 0.4)
# 7.84 slam
put(sfx, seg(boom, 7.15, 9.0), 7.44 - 0.1, -8, 0.002, 0.7)
# 10.00 rewind through time: reversed whoosh + film clicks, 10.95 "1956" slam
put(sfx, seg(wproc, 0.7, 1.9)[::-1].copy(), 10.55 - 1.2, -8, 0.2, 0.02)
put(sfx, seg(sh2, 3.7, 4.1), 10.05, -10, 0.001, 0.05)
put(sfx, seg(sh2, 3.7, 4.1), 10.22, -13, 0.001, 0.05)
put(sfx, seg(sh2, 3.7, 4.1), 10.38, -15, 0.001, 0.05)
put(sfx, hp(seg(trailer, 0.0, 2.6), 30), 10.55 - 0.05, -9, 0.001, 1.0)
# 13.18 map: whoosh into the zoom, low pin pulse on the camp
put(sfx, seg(wdeep, 0.3, 2.6, ), 12.97 - 0.30, -9, 0.01, 0.6)
put(sfx, seg(bass, 0.05, 2.5), 13.54, -14, 0.003, 0.8)
# 17.36 archive detail: film winding + shutter
put(sfx, seg(film, 1.2, 4.4), 17.88 - 0.40, -5, 0.02, 0.4)
# 20.45 -> 23.45 THE BUILD, then silence, then 23.74 REVEAL
put(sfx, seg(rimp, 6.3, 9.3), 20.30, -7, 0.6, 0.05)
auto_s = None
put(sfx, seg(wproc, 0.7, 1.6)[::-1].copy(), 24.02 - 0.9, -16, 0.2, 0.02)   # tiny inhale into the hit
put(sfx, seg(deepest, 0.0, 3.5), 24.02 - 0.08, -6, 0.001, 1.2)
put(sfx, lp(seg(kinoton, 1.55, 4.5), 2500), 24.02, -14, 0.002, 1.2)
# 26.46 tifo: crowd carries it (no extra sfx)
# chant words: varied low thumps, not identical
put(sfx, seg(bass, 0.05, 1.6), 30.56 - 0.04, -7, 0.002, 0.5)
put(sfx, seg(S("bassboom_268084", 1.12), 0.05, 1.4), 30.95 - 0.04, -9, 0.002, 0.5)
put(sfx, seg(S("bassboom_268084", 0.92), 0.05, 1.6), 31.82 - 0.04, -11, 0.002, 0.5)
put(sfx, seg(boom, 2.45, 4.0), 32.37 - 0.1, -11, 0.002, 0.5)
# 32.82 player photo: camera shutter (different shutter)
put(sfx, seg(sh2, 3.65, 4.3), 33.0 - 0.15, -3, 0.002, 0.1)
# 37.12 -> 42.64 suspense riser into the end card
r = seg(rpan, 0.4, 6.0)
r *= np.linspace(0.15, 1.0, len(r))[:, None] ** 1.5
put(sfx, r, 37.20, -10, 0.4, 0.05)
put(sfx, seg(boom, 4.85, 7.0), 42.80 - 0.08, -5, 0.002, 1.4)

# ------------------------------------------------------------------ CROWD AMBIENCE (authentic clip audio + CC0)
clip3 = load(f"{ORIG}/clip_3.mov")
cheer = load(f"{A}/sfx/crowd_cheer_629884.mp3")
put(amb, seg(clip3, 0.0, 1.47), 5.97, -12, 0.15, 0.25)                 # flags close-up (diegetic)
put(amb, lp(seg(cheer, 2.0, 16.0), 3000), 24.02, -11, 0.004, 1.0)                # roar on the reveal -> 37.7
put(amb, seg(clip3, 5.0 + 24.02 - 23.30, 9.9), 24.02, -10, 0.004, 0.6)
put(amb, seg(cheer, 14.0, 24.0), 33.4, -12, 0.8, 2.5)
auto(amb, [(0, 0), (24.02, 2), (24.8, 0), (26.0, -3), (30.2, -2), (30.56, 2), (33.0, 2),
           (33.6, -3), (37.0, -5), (40.0, -12), (42.8, -20)])

# ------------------------------------------------------------------ VOICE + DUCKING
voice = load(f"{A}/voice/voice_clean.wav", ch=1)[:, 0]
v = np.zeros(N, np.float32); v[:min(N, len(voice))] = voice[:N]
v *= db(7.5)                                   # voice gain to sit on top
env = np.abs(v)
# smooth envelope (attack 10 ms, release 250 ms)
a_c = np.exp(-1 / (0.010 * SR)); r_c = np.exp(-1 / (0.250 * SR))
e = np.zeros_like(env); acc = 0.0
step = 48
for k in range(0, N, step):                    # block-wise for speed
    x = env[k:k + step].max()
    acc = (a_c ** step) * acc + (1 - a_c ** step) * x if x > acc else (r_c ** step) * acc + (1 - r_c ** step) * x
    e[k:k + step] = acc
edb = 20 * np.log10(e + 1e-6)
# duck depth: up to -11 dB on music, -7 dB on ambience, -3 dB on sfx while speaking
speak = np.clip((edb + 42) / 14, 0, 1)
music *= db(-11 * speak)[:, None]
amb *= db(-7 * speak)[:, None]
sfx *= db(-6 * speak)[:, None]

music = hp(music, 40)
bed = music * db(-6) + amb * db(3) + sfx * db(-4)
mix = bed + np.stack([v, v], 1)
peak = np.abs(mix).max()
print("peak before trim", 20 * np.log10(peak))
mix = mix / max(1.0, peak / 0.89)

import wave
x16 = (np.clip(mix, -1, 1) * 32767).astype(np.int16)
with wave.open(OUT, "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(x16.tobytes())
# stems for the editable project
for name, bus in (("stem_music", music * db(-6)), ("stem_sfx", sfx * db(-4)), ("stem_crowd", amb * db(3)),
                  ("stem_voice", np.stack([v, v], 1))):
    y = (np.clip(bus, -1, 1) * 32767).astype(np.int16)
    with wave.open(f"{A}/{name}.wav", "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(y.tobytes())
print("wrote", OUT)
