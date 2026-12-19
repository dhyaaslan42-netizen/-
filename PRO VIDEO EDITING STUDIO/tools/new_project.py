#!/usr/bin/env python3
"""Create a new project from a template (11_TEMPLATES) — ready to render immediately as an animatic.

  python3 tools/new_project.py list
  python3 tools/new_project.py create 02_historical_documentary_reel "DB Cooper" \
        --script brief/script_ar.txt --tts ar --auto-time
  python3 tools/new_project.py retime 01_PROJECTS/2026-12-19_db_cooper      # re-fit shots to vo.words.json

Creates 01_PROJECTS/<date>_<slug>/
  00_brief/BRIEF.md  script.txt          story, angle, sources checklist
  01_assets/{photos,video,maps,documents,flags}   placeholder slates shot_XX.jpg (replace them)
  02_audio/{voice,music,sfx}             vo.wav (+ vo.words.json for captions)
  03_graphics/  04_render/ (cache)  05_exports/
  project.json  SOURCES.csv
"""
import argparse, csv, datetime, json, re, shutil, subprocess, sys
from pathlib import Path
from PIL import Image, ImageDraw

TOOLS = Path(__file__).resolve().parent
STUDIO = TOOLS.parent
sys.path.insert(0, str(TOOLS))
TPL = STUDIO / "11_TEMPLATES"
FORMATS = {"9x16": (1080, 1920), "16x9": (1920, 1080), "1x1": (1080, 1080), "4x5": (1080, 1350)}

def read_text_or_literal(s):
    """argument may be a path to a text file or the text itself"""
    try:
        if len(s) < 512 and "\n" not in s and Path(s).is_file():
            return Path(s).read_text(encoding="utf-8")
    except OSError:
        pass
    return s



def slug(s): return re.sub(r"[^\w]+", "_", s.lower(), flags=re.UNICODE).strip("_")[:40] or "project"


def slate(path, W, H, i, note, title):
    import mograph
    im = Image.new("RGB", (W, H), (20, 22, 26)); d = ImageDraw.Draw(im)
    for y in range(H):  # subtle gradient
        c = int(20 + 25 * (y / H)); d.line([(0, y), (W, y)], fill=(c, c + 2, c + 6))
    d.rectangle([W * 0.06, H * 0.06, W * 0.94, H * 0.94], outline=(90, 90, 95), width=4)
    for spr, y in ((mograph.text_sprite(f"SHOT {i:02d}", "en_headline", W * 0.16, (229, 9, 20, 255)), 0.4),
                   (mograph.text_sprite(note or "replace me", "en_body", W * 0.045, (230, 230, 230, 255), max_width=W * 0.8, align="center"), 0.52),
                   (mograph.text_sprite(title, "en_label", W * 0.03, (150, 150, 150, 255)), 0.88)):
        im.paste(spr, (int((W - spr.width) / 2), int(H * y - spr.height / 2)), spr)
    im.save(path, quality=92)


def retime(P, words, min_d=1.6):
    """Fit shot durations to sentences of the narration (cut ON sentence starts). Moves graphics & sfx with their shots."""
    shots = P["video"]; n = len(shots)
    if not words: return P
    off = float(P.get("captions", {}).get("offset", 0.3))
    # sentence boundaries
    def split(pattern):
        out, cur = [], []
        for w in words:
            cur.append(w)
            if re.search(pattern, w[0]): out.append(cur); cur = []
        if cur: out.append(cur)
        return out
    sents = split(r"[.!?؟…]$")          # full sentences first
    if len(sents) < n: sents = split(r"[.!?؟…،,:]$")  # not enough -> clauses too
    # merge/split sentence groups to n shots
    groups = [[s] for s in sents]
    while len(groups) > n:  # merge the shortest adjacent pair
        k = min(range(len(groups) - 1), key=lambda j: sum(len(s) for s in groups[j] + groups[j + 1]))
        groups[k:k + 2] = [groups[k] + groups[k + 1]]
    starts = [g[0][0][1] + off for g in groups]
    while len(starts) < n:  # split longest span
        spans = [(starts[j + 1] if j + 1 < len(starts) else words[-1][2] + off) - starts[j] for j in range(len(starts))]
        k = max(range(len(spans)), key=lambda j: spans[j]); starts.insert(k + 1, starts[k] + spans[k] / 2)
    starts[0] = 0.0
    end = words[-1][2] + off + 1.2
    old_st, t = [], 0.0
    for s in shots: old_st.append(t); t += s["dur"]
    new_d = [max(min_d, (starts[i + 1] if i + 1 < n else end) - starts[i]) for i in range(n)]
    new_st, t = [], 0.0
    for d in new_d: new_st.append(t); t += d

    def remap(x):
        i = max([j for j in range(n) if old_st[j] <= x] or [0])
        return round(new_st[i] + min(x - old_st[i], new_d[i] - 0.2), 2)
    for s, d in zip(shots, new_d): s["dur"] = round(d, 2)
    for g in P.get("graphics", []): g["start"] = remap(g.get("start", 0))
    for s in P.get("audio", {}).get("sfx", []): s["start"] = max(0, remap(s["start"]))
    for o in P.get("overlays", []): o["start"] = remap(o.get("start", 0))
    for m in P.get("audio", {}).get("music", []): m["end"] = round(t, 2)
    P["_total_seconds"] = round(t, 2); P["_timeline_starts"] = [round(x, 2) for x in new_st]
    return P


def create(a):
    tp = TPL / f"{a.template}.json"
    if not tp.exists(): raise SystemExit(f"no template {a.template}; run: new_project.py list")
    P = json.load(open(tp, encoding="utf-8"))
    d = STUDIO / "01_PROJECTS" / f"{datetime.date.today()}_{slug(a.name)}"
    if d.exists() and not a.force: raise SystemExit(f"{d} exists (use --force)")
    for sub in ["00_brief", "01_assets/photos", "01_assets/video", "01_assets/maps", "01_assets/documents", "01_assets/flags",
                "02_audio/voice", "02_audio/music", "02_audio/sfx", "03_graphics", "04_render", "05_exports"]:
        (d / sub).mkdir(parents=True, exist_ok=True)
    W, H = FORMATS[P["meta"]["format"]]
    P["meta"]["title"] = a.name
    for i, s in enumerate(P["video"], 1):
        if s.get("src", "").startswith("01_assets/photos/shot_"):
            slate(d / s["src"], W, H, i, s.get("_replace_with", ""), a.name)
    if any(s.get("type") == "video" for s in P["video"]):
        th = d / "01_assets/video/talking_head.mp4"
        if a.talking_head:
            shutil.copy(a.talking_head, th)
        else:  # placeholder A-roll so the template renders
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"testsrc2=s={W}x{H}:r=30:d=30", "-f", "lavfi", "-i", "sine=f=220:d=30",
                            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(th)], check=True)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(th), "-vn", "-ac", "1", "-ar", "48000", "-c:a", "pcm_s24le", str(d / "02_audio/voice/vo.wav")], check=True)
    script = None
    if a.script:
        script = read_text_or_literal(a.script)
        (d / "00_brief/script.txt").write_text(script, encoding="utf-8")
    vo = d / "02_audio/voice/vo.wav"
    if a.voice:
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a.voice, "-ar", "48000", "-c:a", "pcm_s24le", str(vo)], check=True)
    elif script and a.tts and not vo.exists():
        import voice_tool
        voice_tool.tts(script, vo, a.tts)
    if not vo.exists():  # silent placeholder: the timeline still renders
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono", "-t", str(P["_total_seconds"]),
                        "-c:a", "pcm_s24le", str(vo)], check=True)
        (d / "02_audio/voice/vo.words.json").write_text("[]")
    elif not (d / "02_audio/voice/vo.words.json").exists():
        import voice_tool
        voice_tool.transcribe(vo, a.lang, "small", script)
    if a.auto_time:
        words = json.load(open(d / "02_audio/voice/vo.words.json", encoding="utf-8"))
        P = retime(P, words)
    (d / "project.json").write_text(json.dumps(P, ensure_ascii=False, indent=2), encoding="utf-8")
    with open(d / "SOURCES.csv", "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerow(["local_path", "title", "creator", "license", "license_url", "landing_url", "used_at", "notes"])
    (d / "00_brief/BRIEF.md").write_text(BRIEF.format(name=a.name, template=P["_template"], structure="\n".join(f"- {x}" for x in P["_structure"]),
                                                       shots="\n".join(f"| {i} | {s['dur']}s | {s.get('_replace_with','')} | {s.get('src','')} |" for i, s in enumerate(P["video"], 1)),
                                                       notes=P.get("_notes", "")), encoding="utf-8")
    print(f"created {d.relative_to(STUDIO)}  ({len(P['video'])} shots, {P['_total_seconds']}s)\nnext: replace slates in 01_assets/photos, then\n  python3 tools/studio.py render \"{d.relative_to(STUDIO)}\" --preview")
    return d


BRIEF = """# {name}

Template: **{template}**

## Story brief (fill in)
- One-sentence story:
- Angle / why now:
- Hook (first 3 seconds):
- Open loop (question we answer at the end):
- Ending / payoff:
- Tone: (cinematic / dark / emotional / energetic)

## Structure
{structure}

## Shot list (replace the slates in 01_assets/photos with real material — keep file names or edit project.json)
| # | dur | content | file |
|---|---|---|---|
{shots}

## Research checklist (Skill 08)
- [ ] every photo/clip has source + licence in SOURCES.csv
- [ ] dates, names, numbers verified with 2 independent sources
- [ ] archive vs reconstruction is labelled on screen
- [ ] no material from behind paywalls / logins / DRM

## Notes
{notes}
"""

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    sp.add_parser("list")
    c = sp.add_parser("create"); c.add_argument("template"); c.add_argument("name")
    c.add_argument("--script"); c.add_argument("--tts", choices=["ar", "en"]); c.add_argument("--voice", help="existing narration audio")
    c.add_argument("--lang"); c.add_argument("--auto-time", action="store_true"); c.add_argument("--talking-head"); c.add_argument("--force", action="store_true")
    r = sp.add_parser("retime"); r.add_argument("project")
    a = ap.parse_args()
    if a.cmd == "list":
        for p in sorted(TPL.glob("*.json")):
            P = json.load(open(p, encoding="utf-8")); print(f"{p.stem:34s} {P['meta']['format']:5s} {P['_total_seconds']:5.1f}s  {P['_template']}")
    elif a.cmd == "create": create(a)
    else:
        d = Path(a.project); P = json.load(open(d / "project.json", encoding="utf-8"))
        P = retime(P, json.load(open(d / "02_audio/voice/vo.words.json", encoding="utf-8")))
        (d / "project.json").write_text(json.dumps(P, ensure_ascii=False, indent=2), encoding="utf-8"); print("retimed", P["_total_seconds"], "s")
