#!/usr/bin/env python3
"""PRO VIDEO EDITING STUDIO — timeline renderer.

    python3 tools/studio.py render 01_PROJECTS/<project>            # full render -> 05_exports/
    python3 tools/studio.py render 01_PROJECTS/<project> --preview  # half-res fast preview
    python3 tools/studio.py render <project> --only audio|video
    python3 tools/studio.py check  01_PROJECTS/<project>            # validate project.json + assets

Pipeline (each stage cached in <project>/04_render/):
  1 VIDEO TRACK   images (Ken Burns, blur-fill) / video clips -> normalised segments -> xfade transitions
  2 GRADE         LUT (with mix %) + per-clip looks
  3 COMPOSITE     overlays (screen / overlay / normal blend), grain, vignette, letterbox,
                  motion graphics + word captions (tools/mograph.py, Arabic RTL-safe)
  4 AUDIO         voice presets -> music (fades + sidechain ducking) -> SFX -> 2-pass loudnorm
  5 EXPORT        every preset in project.json "export" (12_PRESETS/export/export_presets.json)
  6 QC            tools/qc.py report next to each export
See 11_TEMPLATES/README.md for the project.json schema.
"""
import argparse, hashlib, json, math, os, re, shutil, subprocess, sys, time
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter

TOOLS = Path(__file__).resolve().parent
STUDIO = TOOLS.parent
sys.path.insert(0, str(TOOLS))
import mograph  # noqa: E402

AUDIO_PRESETS = json.load(open(STUDIO / "12_PRESETS/audio/audio_presets.json", encoding="utf-8"))
EXPORT_PRESETS = json.load(open(STUDIO / "12_PRESETS/export/export_presets.json", encoding="utf-8"))
FORMATS = {"9x16": (1080, 1920), "16x9": (1920, 1080), "1x1": (1080, 1080), "4x5": (1080, 1350)}
XFADE = {  # studio transition name -> ffmpeg xfade transition
    "crossfade": "fade", "dissolve": "dissolve", "dip_black": "fadeblack", "dip_white": "fadewhite",
    "flash": "fadewhite", "slide_left": "slideleft", "slide_right": "slideright", "slide_up": "slideup",
    "slide_down": "slidedown", "smooth_left": "smoothleft", "smooth_right": "smoothright", "smooth_up": "smoothup",
    "whip_left": "smoothleft", "whip_right": "smoothright", "zoom_in": "zoomin", "blur": "hblur",
    "circle_open": "circleopen", "circle_close": "circleclose", "radial": "radial", "pixelize": "pixelize",
    "wipe_left": "wipeleft", "wipe_right": "wiperight", "distance": "distance", "squeeze_v": "squeezev",
    "glitch": "pixelize", "film_burn": "fade", "light_leak": "fade", "cut": None,
}
# overlay accents that are auto-placed on certain transitions (07_TRANSITIONS/README.md)
TRANSITION_ACCENTS = {
    "flash": ("08_OVERLAYS/flash/flash_white_0.5s_SCREEN.mp4", 0.25),
    "glitch": ("08_OVERLAYS/vhs_glitch/rgb_glitch_burst_1s_SCREEN.mp4", 0.5),
    "film_burn": ("08_OVERLAYS/flash/film_burn_transition_1.6s_SCREEN.mp4", 0.8),
    "light_leak": ("08_OVERLAYS/light_leaks/light_leak_01_warm_amber_SCREEN.mp4", 1.5),
}


def log(*a): print("[studio]", *a, flush=True)


def run(cmd, quiet=True):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        sys.stderr.write(r.stderr[-3000:])
        raise RuntimeError("command failed: " + " ".join(map(str, cmd[:12])) + " ...")
    return r


def probe(path):
    r = run(["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(path)])
    return json.loads(r.stdout)


def duration(path):
    return float(probe(path)["format"]["duration"])


def resolve(p, proj):
    """asset path: absolute | relative to project | relative to studio"""
    p = Path(p)
    if p.is_absolute(): return p
    for base in (proj, STUDIO):
        if (base / p).exists(): return base / p
    return proj / p


def h(*parts):
    return hashlib.md5(json.dumps(parts, sort_keys=True, default=str).encode()).hexdigest()[:10]


# =============================================================== 1. VIDEO SEGMENTS
def cover_fit(im, W, H, scale=1.0):
    s = max(W / im.width, H / im.height) * scale
    return im.resize((max(1, round(im.width * s)), max(1, round(im.height * s))), Image.LANCZOS)


def blur_fill(im, W, H, scale=1.0):
    """contain the image over a blurred, darkened cover of itself (archive photos in the wrong aspect)."""
    bg = cover_fit(im, W // 4, H // 4).filter(ImageFilter.GaussianBlur(8))
    bg = bg.resize((int(bg.width * 4), int(bg.height * 4)), Image.BICUBIC)
    bg = Image.eval(bg, lambda v: int(v * 0.45))
    s = min(W / im.width, H / im.height) * 0.94
    fg = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    canvas = bg.crop(((bg.width - W) // 2, (bg.height - H) // 2, (bg.width - W) // 2 + W, (bg.height - H) // 2 + H))
    canvas.paste(fg, ((W - fg.width) // 2, (H - fg.height) // 2))
    return canvas.resize((int(W * scale), int(H * scale)), Image.LANCZOS)


MOTIONS = {
    # name: (zoom_start, zoom_end, dx_start, dx_end, dy_start, dy_end)  dx/dy in fraction of free travel (-1..1)
    "static": (1.0, 1.0, 0, 0, 0, 0),
    "push_in": (1.0, 1.15, 0, 0, 0, 0),
    "push_in_slow": (1.0, 1.07, 0, 0, 0, 0),
    "push_in_fast": (1.0, 1.3, 0, 0, 0, 0),
    "pull_out": (1.15, 1.0, 0, 0, 0, 0),
    "pan_left": (1.12, 1.12, 0.9, -0.9, 0, 0),
    "pan_right": (1.12, 1.12, -0.9, 0.9, 0, 0),
    "pan_up": (1.12, 1.12, 0, 0, 0.9, -0.9),
    "pan_down": (1.12, 1.12, 0, 0, -0.9, 0.9),
    "push_in_left": (1.05, 1.2, 0.5, -0.5, 0, 0),
    "push_in_right": (1.05, 1.2, -0.5, 0.5, 0, 0),
    "drift": (1.08, 1.12, -0.3, 0.3, 0.2, -0.2),
    "shake_in": (1.05, 1.18, 0, 0, 0, 0),
}


def render_image_segment(clip, proj, W, H, fps, out, length):
    src = resolve(clip["src"], proj)
    im = Image.open(src).convert("RGB")
    z0, z1, dx0, dx1, dy0, dy1 = MOTIONS.get(clip.get("motion", "push_in_slow"), MOTIONS["push_in_slow"])
    if "zoom" in clip: z0, z1 = clip["zoom"]
    focus = clip.get("focus", [0.5, 0.5])  # where to keep the subject (0..1) when cropping
    S = 1.35  # render-space oversampling for sub-pixel smooth motion
    base = blur_fill(im, W, H, max(z0, z1) * S) if clip.get("fit") == "blur_fill" else cover_fit(im, W, H, max(z0, z1) * S)
    n = max(1, int(round(length * fps)))
    shake = clip.get("motion") == "shake_in" or clip.get("shake", 0)
    rng = np.random.default_rng(7)
    pr = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps),
                           "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "12", "-pix_fmt", "yuv420p", str(out)],
                          stdin=subprocess.PIPE)
    zmax = max(z0, z1)
    for i in range(n):
        t = i / max(n - 1, 1)
        e = t * t * (3 - 2 * t) if clip.get("ease", True) else t
        z = z0 + (z1 - z0) * e
        cw, ch = W * S * zmax / z, H * S * zmax / z  # crop window in base pixels
        cw = min(cw, base.width); ch = min(ch, base.height)
        freex, freey = base.width - cw, base.height - ch
        dx = dx0 + (dx1 - dx0) * e; dy = dy0 + (dy1 - dy0) * e
        cx = freex * (focus[0] + dx * 0.5); cy = freey * (focus[1] + dy * 0.5)
        cx = min(max(cx, 0), freex); cy = min(max(cy, 0), freey)
        if shake:
            amp = (shake if isinstance(shake, (int, float)) and shake > 1 else 6) * S
            cx = min(max(cx + rng.normal(0, amp), 0), freex); cy = min(max(cy + rng.normal(0, amp), 0), freey)
        a = cw / W; d = ch / H
        fr = base.transform((W, H), Image.AFFINE, (a, 0, cx, 0, d, cy), resample=Image.BICUBIC)
        pr.stdin.write(fr.tobytes())
    pr.stdin.close(); pr.wait()


def render_video_segment(clip, proj, W, H, fps, out, length):
    src = resolve(clip["src"], proj)
    ss = clip.get("trim", [0, None])[0] or 0
    speed = float(clip.get("speed", 1.0))
    fit = clip.get("fit", "cover")
    if fit == "blur_fill":
        vf = (f"split[a][b];[a]scale={W//4}:{H//4}:force_original_aspect_ratio=increase,crop={W//4}:{H//4},boxblur=8:2,"
              f"scale={W}:{H},eq=brightness=-0.25[bg];[b]scale={int(W*0.94)}:{int(H*0.94)}:force_original_aspect_ratio=decrease[fg];"
              f"[bg][fg]overlay=(W-w)/2:(H-h)/2")
    else:
        fx, fy = clip.get("focus", [0.5, 0.5])
        vf = f"scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H}:(iw-{W})*{fx}:(ih-{H})*{fy}"
    vf += f",setpts=(PTS-STARTPTS)/{speed},fps={fps},setsar=1"
    if clip.get("zoom"):
        z0, z1 = clip["zoom"]
        vf += f",scale=w='{W}*({z0}+({z1}-{z0})*t/{length})':h=-2:eval=frame,crop={W}:{H}"
        vf = vf.replace("h=-2", f"h='{H}*({z0}+({z1}-{z0})*t/{length})'")
    vf += ",format=yuv420p"
    cmd = ["ffmpeg", "-v", "error", "-y", "-ss", str(ss), "-i", str(src), "-t", str(length * speed + 0.5),
           "-filter_complex", vf, "-t", str(length), "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "12", str(out)]
    run(cmd)
    # pad if source was shorter than requested (freeze last frame)
    got = duration(out)
    if got < length - 0.05:
        tmp = out.with_suffix(".pad.mp4")
        run(["ffmpeg", "-v", "error", "-y", "-i", str(out), "-vf", f"tpad=stop_mode=clone:stop_duration={length - got + 0.1}",
             "-t", str(length), "-c:v", "libx264", "-preset", "veryfast", "-crf", "12", str(tmp)])
        tmp.replace(out)


def render_color_segment(clip, W, H, fps, out, length):
    c = clip.get("color", "black")
    run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=c={c}:s={W}x{H}:r={fps}:d={length}",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "12", "-pix_fmt", "yuv420p", str(out)])


LOOKS = {  # per-clip looks (ffmpeg -vf) applied to a segment
    "archive": "hue=s=0.25,curves=preset=vintage,noise=alls=10:allf=t,vignette=PI/4.5",
    "archive_bw": "hue=s=0,eq=contrast=1.15:brightness=-0.02,noise=alls=14:allf=t,vignette=PI/4",
    "sepia": "colorchannelmixer=.393:.769:.189:0:.349:.686:.168:0:.272:.534:.131,noise=alls=8:allf=t",
    "flashback": "hue=s=0.4,gblur=sigma=0.6,eq=brightness=0.04:contrast=0.9,vignette=PI/4",
    "night_vision": "hue=s=0,colorchannelmixer=0:0:0:0:.6:1.2:.2:0:0:0:0:0,noise=alls=25:allf=t",
    "cctv": "hue=s=0.1,eq=contrast=1.2,noise=alls=18:allf=t,scale=iw/2:ih/2,scale=iw*2:ih*2:flags=neighbor",
}


def build_video_track(P, proj, W, H, fps, cache):
    clips = P.get("video", [])
    if not clips: raise SystemExit("project has no video clips")
    segs, starts, t = [], [], 0.0
    for i, c in enumerate(clips):
        d = float(c.get("dur", 3.0))
        nxt_t = float(clips[i + 1].get("tdur", 0.5)) if i + 1 < len(clips) and clips[i + 1].get("transition", "cut") != "cut" else 0.0
        length = d + nxt_t
        kind = c.get("type") or ("image" if Path(c.get("src", "x.jpg")).suffix.lower() in (".jpg", ".jpeg", ".png", ".webp", ".tif", ".tiff", ".bmp") else "video" if c.get("src") else "color")
        key = h(c, W, H, fps, length, kind, os.path.getmtime(resolve(c["src"], proj)) if c.get("src") else 0)
        out = cache / f"seg_{i:03d}_{key}.mp4"
        if not out.exists():
            log(f"segment {i+1}/{len(clips)} {kind} {c.get('src', c.get('color',''))} ({length:.2f}s)")
            tmp = out.with_suffix(".tmp.mp4")
            if kind == "image": render_image_segment(c, proj, W, H, fps, tmp, length)
            elif kind == "video": render_video_segment(c, proj, W, H, fps, tmp, length)
            else: render_color_segment(c, W, H, fps, tmp, length)
            look = c.get("look")
            if look:
                lk = tmp.with_suffix(".look.mp4")
                run(["ffmpeg", "-v", "error", "-y", "-i", str(tmp), "-vf", LOOKS.get(look, look) + ",format=yuv420p",
                     "-c:v", "libx264", "-preset", "veryfast", "-crf", "12", str(lk)])
                lk.replace(tmp)
            tmp.replace(out)
        segs.append((out, c, d, length)); starts.append(t); t += d
    total = t
    # xfade chain
    key = h([str(s[0]) for s in segs], [(c.get("transition"), c.get("tdur")) for _, c, _, _ in segs])
    out = cache / f"base_{key}.mp4"
    if out.exists(): return out, starts, total, segs
    log(f"joining {len(segs)} segments with transitions -> {total:.2f}s")
    inputs, fc, last, off = [], [], "0:v", 0.0
    for i, (p, c, d, L) in enumerate(segs):
        inputs += ["-i", str(p)]
    for i in range(1, len(segs)):
        c = segs[i][1]; tr = c.get("transition", "cut"); td = float(c.get("tdur", 0.5))
        off = starts[i]
        if tr == "cut" or XFADE.get(tr) is None:
            # hard cut: trim previous chain to `off`, concat
            fc.append(f"[{last}]trim=0:{off:.4f},setpts=PTS-STARTPTS[p{i}];[{i}:v]setpts=PTS-STARTPTS[q{i}];[p{i}][q{i}]concat=n=2:v=1:a=0[v{i}]")
        else:
            fc.append(f"[{last}][{i}:v]xfade=transition={XFADE[tr]}:duration={td:.3f}:offset={off:.4f}[v{i}]")
        last = f"v{i}"
    if len(segs) == 1:
        shutil.copy(segs[0][0], out); return out, starts, total, segs
    run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(fc), "-map", f"[{last}]", "-t", f"{total:.4f}",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "12", "-pix_fmt", "yuv420p", str(out)])
    return out, starts, total, segs


# =============================================================== 2. GRADE
def apply_grade(base, P, cache):
    st = P.get("style", {})
    lut = st.get("lut")
    if not lut: return base
    lp = Path(lut)
    if not lp.suffix: lp = STUDIO / "09_COLOR_GRADING/luts" / f"{lut}.cube"
    elif not lp.is_absolute(): lp = STUDIO / lp
    mix = float(st.get("lut_mix", 0.8))
    out = cache / f"graded_{h(str(base), str(lp), mix)}.mp4"
    if out.exists(): return out
    log(f"grading with {lp.name} @ {int(mix*100)}%")
    adj = st.get("adjust", "")  # optional eq=... before the LUT, e.g. "eq=contrast=1.05:saturation=1.05"
    pre = (adj + ",") if adj else ""
    fc = f"[0:v]{pre}format=gbrp,split[a][b];[b]lut3d=file='{lp}':interp=tetrahedral[l];[a][l]blend=all_mode=normal:all_opacity={mix},format=yuv420p[v]"
    run(["ffmpeg", "-v", "error", "-y", "-i", str(base), "-filter_complex", fc, "-map", "[v]", "-c:v", "libx264",
         "-preset", "veryfast", "-crf", "12", str(out)])
    return out


# =============================================================== 3. COMPOSITE
class FrameReader:
    def __init__(self, path, W, H, fps, loop=False, start=0.0):
        args = ["ffmpeg", "-v", "error"] + (["-stream_loop", "-1"] if loop else []) + ["-ss", str(start), "-i", str(path),
                "-vf", f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={fps}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
        self.p = subprocess.Popen(args, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        self.n = W * H * 3; self.W, self.H = W, H; self.last = None

    def read(self):
        b = self.p.stdout.read(self.n)
        if len(b) < self.n:
            return self.last
        self.last = np.frombuffer(b, np.uint8).reshape(self.H, self.W, 3)
        return self.last

    def close(self):
        try: self.p.kill()
        except Exception: pass


def blend(base_f, ov_f, mode, opacity):
    a = base_f; b = ov_f
    if mode == "screen": r = 1 - (1 - a) * (1 - b)
    elif mode == "add": r = np.minimum(1, a + b)
    elif mode == "overlay": r = np.where(a < 0.5, 2 * a * b, 1 - 2 * (1 - a) * (1 - b))
    elif mode == "soft_light": r = (1 - 2 * b) * a * a + 2 * b * a
    elif mode == "multiply": r = a * b
    else: r = b
    return a + (r - a) * opacity


def composite(graded, P, proj, W, H, fps, total, starts, segs, out_path, preview=False):
    st = P.get("style", {})
    overlays = list(P.get("overlays", []))
    # auto accents for transitions such as flash / glitch / film_burn / light_leak
    for i, (_, c, _, _) in enumerate(segs):
        acc = c.get("accent") or (c.get("transition") if c.get("transition") in TRANSITION_ACCENTS else None)
        if acc and acc in TRANSITION_ACCENTS and i > 0:
            f, d = TRANSITION_ACCENTS[acc]
            overlays.append({"file": f, "blend": "screen", "opacity": 0.9, "start": max(0, starts[i] - d / 2), "dur": d})
    if st.get("grain", 0):
        overlays.append({"file": "08_OVERLAYS/film_grain/film_grain_35mm_720x1280_OVERLAY.mp4", "blend": "overlay",
                         "opacity": float(st["grain"]), "start": 0, "dur": total, "loop": True})
    for o in overlays:
        o.setdefault("start", 0); o.setdefault("dur", total); o.setdefault("opacity", 0.6); o.setdefault("blend", "screen")
    vign = None
    if st.get("vignette"):
        vp = STUDIO / "08_OVERLAYS/vignettes" / f"{st['vignette']}_{1080 if W < H else 1920}x{1920 if W < H else 1080}.png"
        if vp.exists():
            v = Image.open(vp).resize((W, H)); vign = (np.asarray(v)[..., 3:4].astype(np.float32) / 255) * float(st.get("vignette_opacity", 1.0))
    letterbox = st.get("letterbox")  # e.g. 2.39 for cinematic bars (16:9 only)
    graphics = [mograph.make(g, W, H) for g in P.get("graphics", [])]
    cap = P.get("captions")
    if cap and cap.get("words_file") and not cap.get("words"):
        wf = resolve(cap["words_file"], proj)
        if wf.exists():
            off = float(cap.get("offset", 0))
            cap = {**cap, "words": [[w, a + off, b + off] for w, a, b in json.load(open(wf, encoding="utf-8"))]}
        cap.pop("words_file", None)
    if cap and cap.get("enabled", True) and cap.get("words"):
        spec = {"template": "captions", **{k: v for k, v in cap.items() if k not in ("from_voice", "words_file", "offset", "enabled")}}
        graphics.append(mograph.make(spec, W, H))
    rd = FrameReader(graded, W, H, fps)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps),
                            "-i", "-", "-c:v", "libx264", "-preset", "veryfast" if preview else "medium", "-crf", "20" if preview else "13",
                            "-pix_fmt", "yuv420p", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", str(out_path)],
                           stdin=subprocess.PIPE)
    n = int(round(total * fps)); open_ov = {}
    t0 = time.time()
    for i in range(n):
        t = i / fps
        fr = rd.read()
        if fr is None: break
        need_float = any(o["start"] <= t < o["start"] + o["dur"] for o in overlays) or vign is not None
        if need_float:
            f = fr.astype(np.float32) / 255
            for k, o in enumerate(overlays):
                if o["start"] <= t < o["start"] + o["dur"]:
                    if k not in open_ov:
                        src = resolve(o["file"], proj)
                        if src.suffix.lower() in (".png", ".webp"):  # still with alpha -> cached RGBA
                            im = np.asarray(Image.open(src).convert("RGBA").resize((W, H), Image.LANCZOS), dtype=np.float32) / 255
                            open_ov[k] = ("still", im)
                        else:
                            open_ov[k] = FrameReader(src, W, H, fps, loop=o.get("loop", True), start=o.get("offset", 0))
                    if isinstance(open_ov[k], tuple):
                        im = open_ov[k][1]; op = o["opacity"]; fd = o.get("fade", 0.3)
                        if fd: op *= min(1, (t - o["start"]) / fd, (o["start"] + o["dur"] - t) / fd)
                        a_ = im[..., 3:4] * max(0, op)
                        f = f * (1 - a_) + blend(f, im[..., :3], o["blend"], 1.0) * a_
                        continue
                    ov = open_ov[k].read()
                    if ov is not None:
                        op = o["opacity"]
                        fd = o.get("fade", 0.3)
                        if fd: op *= min(1, (t - o["start"]) / fd, (o["start"] + o["dur"] - t) / fd)
                        f = blend(f, ov.astype(np.float32) / 255, o["blend"], max(0, op))
                elif k in open_ov:
                    r_ = open_ov.pop(k)
                    if not isinstance(r_, tuple): r_.close()
            if vign is not None: f = f * (1 - vign)
            fr = (np.clip(f, 0, 1) * 255).astype(np.uint8)
        else:
            fr = fr.copy()
        if letterbox and W > H:
            bar = int((H - W / float(letterbox)) / 2)
            if bar > 0: fr[:bar] = 0; fr[H - bar:] = 0
        for g in graphics:
            layer = g.frame(t)
            if layer is not None: mograph.composite(fr, layer)
        enc.stdin.write(fr.tobytes())
        if i % (fps * 5) == 0: log(f"composite {t:6.1f}/{total:.1f}s  ({(time.time()-t0):.0f}s elapsed)")
    enc.stdin.close(); enc.wait(); rd.close()
    for r in open_ov.values():
        if not isinstance(r, tuple): r.close()
    return out_path


# =============================================================== 4. AUDIO
def db(x): return 10 ** (x / 20)


def build_audio(P, proj, total, cache):
    A = P.get("audio", {})
    target = A.get("target_lufs", -14); tp = min(A.get("true_peak", -1.0), -1.5)  # -1.5 leaves headroom for AAC/H.264 encoder overshoot
    inputs, fc, voice_labels, music_labels, sfx_labels = [], [], [], [], []
    idx = 0

    def add_input(src, loop=False):
        nonlocal idx
        inputs.extend((["-stream_loop", "-1"] if loop else []) + ["-i", str(resolve(src, proj))]); idx += 1
        return idx - 1

    for j, v in enumerate(A.get("voice", [])):
        k = add_input(v["src"])
        chain = AUDIO_PRESETS.get(v.get("preset", "voice_over_clean"), {}).get("chain", "anull")
        ms = int(float(v.get("start", 0)) * 1000)
        trim = v.get("trim")
        tr = f"atrim={trim[0]}:{trim[1]},asetpts=PTS-STARTPTS," if trim else ""
        fc.append(f"[{k}:a]{tr}aresample=48000,aformat=channel_layouts=stereo,{chain},volume={v.get('gain_db', 0)}dB,adelay={ms}|{ms}[v{j}]")
        voice_labels.append(f"[v{j}]")
    for j, m in enumerate(A.get("music", [])):
        k = add_input(m["src"], loop=m.get("loop", False))
        st = float(m.get("start", 0)); end = float(m.get("end", total)); L = max(0.1, end - st)
        fi, fo = m.get("fade_in", 1.0), m.get("fade_out", 2.0)
        ms = int(st * 1000)
        g = m.get("gain_db", AUDIO_PRESETS["music_ducking"]["music_bed_gain_db"] if voice_labels else AUDIO_PRESETS["music_ducking"]["music_no_voice_gain_db"])
        fc.append(f"[{k}:a]atrim={m.get('offset', 0)}:{m.get('offset', 0) + L},asetpts=PTS-STARTPTS,aresample=48000,aformat=channel_layouts=stereo,"
                  f"afade=t=in:d={fi},afade=t=out:st={max(0, L - fo)}:d={fo},volume={g}dB,adelay={ms}|{ms}[m{j}]")
        music_labels.append((f"[m{j}]", m.get("duck", True)))
    for j, s in enumerate(A.get("sfx", [])):
        k = add_input(s["src"])
        ms = int(float(s["start"]) * 1000)
        extra = ""
        if s.get("dur"): extra += f"atrim=0:{s['dur']},afade=t=out:st={max(0, s['dur'] - 0.3)}:d=0.3,"
        if s.get("reverse"): extra += "areverse,"
        if s.get("pitch"): extra += f"asetrate=48000*{s['pitch']},aresample=48000,"
        fc.append(f"[{k}:a]aresample=48000,aformat=channel_layouts=stereo,{extra}volume={s.get('gain_db', AUDIO_PRESETS['sfx_mixing']['default_gain_db'])}dB,adelay={ms}|{ms}[s{j}]")
        sfx_labels.append(f"[s{j}]")
    if not (voice_labels or music_labels or sfx_labels):
        out = cache / "silence.wav"
        run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"anullsrc=r=48000:cl=stereo", "-t", str(total), str(out)])
        return out
    buses = []
    if voice_labels:
        if len(voice_labels) > 1:
            fc.append("".join(voice_labels) + f"amix=inputs={len(voice_labels)}:normalize=0:duration=longest[vox]")
        else:
            fc.append(f"{voice_labels[0]}anull[vox]")
    if music_labels:
        ml = [l for l, _ in music_labels]
        fc.append("".join(ml) + (f"amix=inputs={len(ml)}:normalize=0:duration=longest[mus0]" if len(ml) > 1 else "anull[mus0]"))
        if voice_labels and any(d for _, d in music_labels):
            fc.append("[vox]asplit=2[vox][voxkey]")
            fc.append(f"[mus0][voxkey]{AUDIO_PRESETS['music_ducking']['sidechain']}[mus]")
        else:
            fc.append("[mus0]anull[mus]")
        buses.append("[mus]")
    if voice_labels: buses.insert(0, "[vox]")
    if sfx_labels:
        fc.append("".join(sfx_labels) + (f"amix=inputs={len(sfx_labels)}:normalize=0:duration=longest," if len(sfx_labels) > 1 else "anull,")
                  + AUDIO_PRESETS["sfx_mixing"]["bus_chain"] + "[sfx]")
        buses.append("[sfx]")
    fc.append("".join(buses) + (f"amix=inputs={len(buses)}:normalize=0:duration=longest," if len(buses) > 1 else "anull,")
              + f"apad,atrim=0:{total:.3f},afade=t=out:st={max(0, total - 0.25):.3f}:d=0.25[mix]")
    pre = cache / "mix_pre.wav"
    run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(fc), "-map", "[mix]", "-ar", "48000", "-c:a", "pcm_s24le", str(pre)])
    # 2-pass loudness normalisation
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(pre), "-af", f"loudnorm=I={target}:TP={tp}:LRA=11:print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True)
    m = json.loads(r.stderr[r.stderr.rfind("{"):r.stderr.rfind("}") + 1])
    out = cache / "mix_final.wav"
    run(["ffmpeg", "-v", "error", "-y", "-i", str(pre), "-af",
         f"loudnorm=I={target}:TP={tp}:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:"
         f"measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true,aresample=192000,alimiter=limit={10 ** ((tp - 0.3) / 20):.4f}:attack=2:release=50:level=false,aresample=48000", "-c:a", "pcm_s24le", str(out)])
    log(f"audio: measured {m['input_i']} LUFS -> target {target} LUFS")
    return out


# =============================================================== 5. EXPORT
def export(video, audio, preset_name, out):
    p = EXPORT_PRESETS[preset_name]
    vf = []
    if p.get("w") or p.get("h"):
        w = p.get("w") or -2; hh = p.get("h") or -2
        vf.append(f"scale={w}:{hh}:flags=lanczos")
    if p.get("fps"): vf.append(f"fps={p['fps']}")
    pix = [] if "-pix_fmt" in p["args"] else ["-pix_fmt", "yuv420p"]
    cmd = ["ffmpeg", "-v", "error", "-y", "-i", str(video), "-i", str(audio), "-map", "0:v", "-map", "1:a"]
    if vf: cmd += ["-vf", ",".join(vf)]
    cmd += ["-c:v", p["vcodec"], *p["args"], *pix, "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
            *p["acodec"], "-shortest", "-movflags", "+faststart", str(out)]
    run(cmd)
    return out


# =============================================================== driver
def load_project(proj):
    pj = proj / "project.json"
    P = json.load(open(pj, encoding="utf-8"))
    return P


def check(proj):
    P = load_project(proj); problems = []
    for c in P.get("video", []):
        if c.get("src") and not resolve(c["src"], proj).exists(): problems.append(f"missing video asset: {c['src']}")
        if c.get("transition", "cut") not in XFADE and c.get("transition") not in TRANSITION_ACCENTS: problems.append(f"unknown transition {c.get('transition')}")
        if c.get("motion") and c["motion"] not in MOTIONS: problems.append(f"unknown motion {c['motion']}")
    for kind in ("voice", "music", "sfx"):
        for a in P.get("audio", {}).get(kind, []):
            if not resolve(a["src"], proj).exists(): problems.append(f"missing {kind}: {a['src']}")
    for g in P.get("graphics", []):
        if g.get("template") not in mograph.TEMPLATES: problems.append(f"unknown graphic template {g.get('template')}")
    for e in P.get("export", []):
        if e not in EXPORT_PRESETS: problems.append(f"unknown export preset {e}")
    lut = P.get("style", {}).get("lut")
    if lut and not (STUDIO / "09_COLOR_GRADING/luts" / f"{lut}.cube").exists() and not Path(lut).exists(): problems.append(f"missing LUT {lut}")
    return P, problems


def render(proj, preview=False, only=None):
    proj = Path(proj).resolve()
    P, problems = check(proj)
    if problems:
        for p in problems: log("PROBLEM:", p)
        raise SystemExit(1)
    meta = P.get("meta", {})
    W, H = FORMATS[meta.get("format", "9x16")]
    fps = int(meta.get("fps", 30))
    if preview: W, H = W // 2 // 2 * 2, H // 2 // 2 * 2
    cache = proj / "04_render"; cache.mkdir(exist_ok=True)
    exports = proj / "05_exports"; exports.mkdir(exist_ok=True)
    t0 = time.time()
    base, starts, total, segs = build_video_track(P, proj, W, H, fps, cache)
    log(f"timeline length {total:.2f}s; clip starts: " + ", ".join(f"{s:.1f}" for s in starts))
    (cache / "timeline_starts.json").write_text(json.dumps({"total": total, "starts": starts}, indent=1))
    audio = build_audio(P, proj, total, cache) if only != "video" else None
    if only == "audio": return audio
    graded = apply_grade(base, P, cache)
    comp = composite(graded, P, proj, W, H, fps, total, starts, segs, cache / ("comp_preview.mp4" if preview else "comp_master.mp4"), preview)
    if audio is None: audio = build_audio(P, proj, total, cache)
    name = re.sub(r"[^\w\-]+", "_", meta.get("title", proj.name)).strip("_")
    outs = []
    presets = ["review_proxy"] if preview else P.get("export", ["instagram_reels"])
    for e in presets:
        out = exports / f"{name}{'_PREVIEW' if preview else ''}_{e}.{EXPORT_PRESETS[e]['ext']}"
        log("export", e, "->", out.relative_to(proj))
        export(comp, audio, e, out); outs.append(out)
        try:
            import qc
            rep = qc.report(out, expect=EXPORT_PRESETS[e])
            out.with_suffix(".QC.md").write_text(rep, encoding="utf-8")
            log("QC:", rep.splitlines()[1] if len(rep.splitlines()) > 1 else rep)
        except Exception as ex:
            log("QC failed:", ex)
    log(f"done in {time.time() - t0:.0f}s")
    return outs


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    r = sp.add_parser("render"); r.add_argument("project"); r.add_argument("--preview", action="store_true"); r.add_argument("--only", choices=["audio", "video"])
    c = sp.add_parser("check"); c.add_argument("project")
    a = ap.parse_args()
    if a.cmd == "render": render(a.project, a.preview, a.only)
    else:
        P, problems = check(Path(a.project).resolve())
        print("\n".join(problems) if problems else "project OK")


if __name__ == "__main__":
    main()
