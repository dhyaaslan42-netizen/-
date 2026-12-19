#!/usr/bin/env python3
"""Render a small preview clip of every studio transition into 07_TRANSITIONS/previews
and full-HD transition 'accent' clips into 07_TRANSITIONS/clips (screen-blend, usable in any NLE).

    python3 tools/transition_previews.py [imgA imgB]
"""
import subprocess, sys, shutil
from pathlib import Path

TOOLS = Path(__file__).resolve().parent; STUDIO = TOOLS.parent
sys.path.insert(0, str(TOOLS))
from studio import XFADE, TRANSITION_ACCENTS  # noqa: E402

OUT = STUDIO / "07_TRANSITIONS"
A = sys.argv[1] if len(sys.argv) > 2 else str(STUDIO / "03_PHOTO_ARCHIVE/sports/Lionel_Messi_2018_Kirill_Venediktov_CC-BY-SA-3.0.jpg")
B = sys.argv[2] if len(sys.argv) > 2 else str(STUDIO / "09_COLOR_GRADING/previews/LUT_CONTACT_SHEET.jpg")
W, H, FPS = 360, 640, 30
FONT = STUDIO / "06_FONTS/english/robotocondensed/RobotoCondensed-Variable.ttf"


def sh(c): subprocess.run(c, check=True, capture_output=True)


def main():
    (OUT / "previews").mkdir(parents=True, exist_ok=True); (OUT / "clips").mkdir(exist_ok=True)
    src = lambda p, z: ["-loop", "1", "-t", "2", "-i", p]
    done = set()
    for name, xf in XFADE.items():
        if xf is None or xf in done and name not in ("flash", "glitch", "whip_left", "film_burn", "light_leak"): continue
        done.add(xf)
        out = OUT / "previews" / f"{name}.mp4"
        acc = TRANSITION_ACCENTS.get(name)
        fc = (f"[0]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1,fps={FPS},format=yuv420p[a];"
              f"[1]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1,fps={FPS},format=yuv420p[b];"
              f"[a][b]xfade=transition={xf}:duration=0.6:offset=1.0[x]")
        inputs = src(A, 0) + src(B, 0)
        if acc:
            inputs += ["-i", str(STUDIO / acc[0])]
            fc += (f";[2]scale={W}:{H},fps={FPS},format=gbrp,setpts=PTS-STARTPTS+{max(0, 1.3 - acc[1] / 2)}/TB[o];[x]format=gbrp[xg];"
                   f"[xg][o]blend=all_mode=screen:shortest=0:eof_action=pass[x2];[x2]format=yuv420p[x]")
        fc += f";[x]drawtext=fontfile={FONT}:text='{name}':x=10:y=10:fontsize=26:fontcolor=white:box=1:boxcolor=black@0.5[v]"
        try:
            sh(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", fc, "-map", "[v]", "-t", "3", "-c:v", "libx264",
                "-crf", "28", "-pix_fmt", "yuv420p", str(out)])
            print("preview", name)
        except subprocess.CalledProcessError as e:
            print("FAILED", name, e.stderr.decode()[-300:])
    # NLE-ready accent clips (1080x1920 screen-blend)
    for name, (f, _) in TRANSITION_ACCENTS.items():
        shutil.copy(STUDIO / f, OUT / "clips" / f"transition_{name}_SCREEN.mp4")
    # contact sheet (frame at the middle of each transition)
    frames = []
    for p in sorted((OUT / "previews").glob("*.mp4")):
        jp = p.with_suffix(".jpg"); sh(["ffmpeg", "-v", "error", "-y", "-ss", "1.3", "-i", str(p), "-frames:v", "1", str(jp)]); frames.append(str(jp))
    sh(["montage", *frames, "-tile", "8x", "-geometry", "+3+3", "-background", "#222", str(OUT / "TRANSITIONS_CONTACT_SHEET.jpg")])
    for f in frames: Path(f).unlink()
    print("contact sheet ->", OUT / "TRANSITIONS_CONTACT_SHEET.jpg")


if __name__ == "__main__":
    main()
