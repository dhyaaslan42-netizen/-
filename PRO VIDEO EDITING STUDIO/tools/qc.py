#!/usr/bin/env python3
"""Professional Quality Control for an exported video (Skill 12).

    python3 tools/qc.py 01_PROJECTS/x/05_exports/video.mp4 [--preset instagram_reels]

Checks: container/codec/resolution/fps/pixel format/colour tags, A/V duration match,
integrated loudness + true peak + LRA (EBU R128), long silences, black frames, frozen frames,
clipping. Writes a Markdown report (PASS / WARN / FAIL per line).
"""
import argparse, json, re, subprocess, sys
from pathlib import Path

STUDIO = Path(__file__).resolve().parent.parent


def sh(cmd): return subprocess.run(cmd, capture_output=True, text=True)


def report(path, expect=None):
    path = Path(path); expect = expect or {}
    pr = json.loads(sh(["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(path)]).stdout)
    v = next((s for s in pr["streams"] if s["codec_type"] == "video"), None)
    a = next((s for s in pr["streams"] if s["codec_type"] == "audio"), None)
    rows = []

    def add(status, item, detail): rows.append((status, item, detail))

    dur = float(pr["format"]["duration"])
    add("INFO", "file", f"{path.name} — {float(pr['format']['size'])/1e6:.1f} MB, {dur:.2f}s, {int(pr['format'].get('bit_rate', 0))/1e6:.1f} Mbps")
    if v:
        fr = v.get("avg_frame_rate", "0/1"); n, d = map(int, fr.split("/")); fps = n / d if d else 0
        add("INFO", "video", f"{v['codec_name']} {v['width']}x{v['height']} {fps:.2f}fps {v.get('pix_fmt')} {v.get('color_primaries','?')}")
        if expect.get("w") and expect.get("h"):
            ok = (v["width"], v["height"]) == (expect["w"], expect["h"])
            add("PASS" if ok else "FAIL", "resolution", f"{v['width']}x{v['height']} (expected {expect['w']}x{expect['h']})")
        if expect.get("fps"): add("PASS" if abs(fps - expect["fps"]) < 0.05 else "WARN", "frame rate", f"{fps:.2f}")
        add("PASS" if v.get("pix_fmt") in ("yuv420p", "yuv422p10le") else "WARN", "pixel format", v.get("pix_fmt"))
        add("PASS" if v.get("color_primaries") == "bt709" else "WARN", "colour tags", f"primaries={v.get('color_primaries')} trc={v.get('color_transfer')}")
    else:
        add("FAIL", "video", "no video stream")
    if a:
        add("INFO", "audio", f"{a['codec_name']} {a.get('sample_rate')} Hz {a.get('channels')} ch {int(a.get('bit_rate', 0) or 0)//1000} kbps")
        ad = float(a.get("duration", dur)); vd = float(v.get("duration", dur)) if v else dur
        add("PASS" if abs(ad - vd) < 0.1 else "WARN", "A/V length", f"video {vd:.2f}s / audio {ad:.2f}s")
        r = sh(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-map", "0:a:0", "-af", "ebur128=peak=true", "-f", "null", "-"]).stderr
        summ = r[r.rfind("Summary:"):]
        I = float(re.search(r"I:\s+(-?[\d.]+) LUFS", summ).group(1)); LRA = float(re.search(r"LRA:\s+([\d.]+) LU", summ).group(1))
        TP = float(re.search(r"Peak:\s+(-?[\d.]+|-inf) dBFS", summ).group(1))
        add("PASS" if -15.5 <= I <= -12.5 else ("WARN" if -18 <= I <= -10 else "FAIL"), "loudness", f"{I:.1f} LUFS integrated (target -14 for Reels/YouTube)")
        add("PASS" if TP <= -0.9 else ("WARN" if TP <= 0 else "FAIL"), "true peak", f"{TP:.1f} dBTP (max -1.0)")
        add("PASS" if LRA <= 15 else "WARN", "loudness range", f"{LRA:.1f} LU")
        s = sh(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-map", "0:a:0", "-af", "silencedetect=n=-50dB:d=1.5", "-f", "null", "-"]).stderr
        sil = re.findall(r"silence_start: ([\d.]+)", s)
        add("PASS" if not sil else "WARN", "dead air (>1.5s below -50 dB)", "none" if not sil else ", ".join(f"{float(x):.1f}s" for x in sil[:8]))
    else:
        add("FAIL", "audio", "no audio stream")
    if v:
        b = sh(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-map", "0:v:0", "-vf", "blackdetect=d=0.4:pix_th=0.06,freezedetect=n=0.002:d=2.5", "-an", "-f", "null", "-"]).stderr
        blacks = re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", b)
        add("PASS" if not blacks else "WARN", "black frames (>0.4s)", "none" if not blacks else ", ".join(f"{float(x):.1f}-{float(y):.1f}s" for x, y in blacks[:6]))
        fz = re.findall(r"freeze_start: ([\d.]+)", b)
        add("PASS" if not fz else "WARN", "frozen picture (>2.5s)", "none" if not fz else ", ".join(f"{float(x):.1f}s" for x in fz[:6]))
    fails = sum(1 for r in rows if r[0] == "FAIL"); warns = sum(1 for r in rows if r[0] == "WARN")
    verdict = "FAIL" if fails else ("PASS with warnings" if warns else "PASS")
    out = [f"# QC report — {path.name}", f"**Verdict: {verdict}** ({fails} fail, {warns} warn)", "", "| status | check | detail |", "|---|---|---|"]
    out += [f"| {s} | {i} | {d} |" for s, i, d in rows]
    out += ["", "Manual checks still required (Skill 12): spelling of names/dates, Arabic text direction, lip/caption sync by eye, rights of every asset (17_LICENSES_AND_SOURCES)."]
    return "\n".join(out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("video"); ap.add_argument("--preset")
    a = ap.parse_args()
    exp = json.load(open(STUDIO / "12_PRESETS/export/export_presets.json"))[a.preset] if a.preset else {}
    print(report(a.video, exp))
