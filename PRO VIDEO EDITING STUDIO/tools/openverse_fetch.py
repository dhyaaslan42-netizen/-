#!/usr/bin/env python3
"""Search Openverse (openly licensed media index) and download results with a license ledger.

Openverse indexes Freesound, Wikimedia Commons, Flickr, museums, etc.
Only licenses that allow commercial use are requested by default (CC0, PDM, CC BY, CC BY-SA).

Examples
  # sound effects
  python3 tools/openverse_fetch.py audio "cinematic impact" 04_SOUND_EFFECTS/01_cinematic/impacts -n 3 --max-dur 8
  # archive photos for a project
  python3 tools/openverse_fetch.py image "D.B. Cooper" 01_PROJECTS/cooper/assets/photos -n 10 --source wikimedia
Every download is appended to 17_LICENSES_AND_SOURCES/SOURCES_LEDGER.csv
"""
import argparse, csv, json, os, re, sys, time, urllib.parse, urllib.request
from pathlib import Path

STUDIO = Path(__file__).resolve().parent.parent
LEDGER = STUDIO / "17_LICENSES_AND_SOURCES" / "SOURCES_LEDGER.csv"
UA = "ProVideoStudio-AssetFetcher/1.0 (open-license media research)"
API = "https://api.openverse.org/v1"
COMMERCIAL = "cc0,pdm,by,by-sa"


def get_json(url, tries=int(os.environ.get('OV_TRIES', 4))):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=40) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 429 and i < tries - 1:
                time.sleep(min(30 * (i + 1), 120)); continue
            raise
        except Exception:
            if i < tries - 1:
                time.sleep(3); continue
            raise


def download(url, dest, tries=3):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=90) as r, open(dest, "wb") as f:
                f.write(r.read())
            return dest.stat().st_size > 1000
        except Exception as e:
            if i == tries - 1:
                print("   download failed:", e, file=sys.stderr)
            time.sleep(3)
    return False


def slug(s, n=48):
    s = re.sub(r"[^A-Za-z0-9]+", "_", s).strip("_").lower()
    return s[:n] or "untitled"


def ledger_row(row):
    LEDGER.parent.mkdir(parents=True, exist_ok=True)
    new = not LEDGER.exists()
    with open(LEDGER, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["local_path", "title", "creator", "license", "license_version",
                                          "license_url", "source", "landing_url", "file_url", "attribution",
                                          "downloaded"])
        if new:
            w.writeheader()
        w.writerow(row)


def search(kind, q, n, license, source=None, max_dur=None, min_dur=None, category=None, extra=None):
    params = {"q": q, "license": license, "page_size": min(max(n * 4, 10), 20), "mature": "false"}
    if source:
        params["source"] = source
    if category:
        params["category"] = category
    if extra:
        params.update(extra)
    data = get_json(f"{API}/{kind}/?" + urllib.parse.urlencode(params))
    out = []
    for r in data.get("results", []):
        d = r.get("duration")  # ms for audio
        if kind == "audio" and d:
            s = d / 1000
            if max_dur and s > max_dur: continue
            if min_dur and s < min_dur: continue
        out.append(r)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("kind", choices=["audio", "image"])
    ap.add_argument("query")
    ap.add_argument("dest")
    ap.add_argument("-n", type=int, default=3)
    ap.add_argument("--license", default=COMMERCIAL)
    ap.add_argument("--source")
    ap.add_argument("--category")
    ap.add_argument("--max-dur", type=float)
    ap.add_argument("--min-dur", type=float)
    ap.add_argument("--prefix", default="")
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()

    dest = Path(a.dest)
    if not dest.is_absolute():
        dest = STUDIO / dest
    dest.mkdir(parents=True, exist_ok=True)
    seen = set()
    if LEDGER.exists():
        with open(LEDGER, encoding="utf-8") as f:
            seen = {r["landing_url"] for r in csv.DictReader(f)}
    res = search(a.kind, a.query, a.n, a.license, a.source, a.max_dur, a.min_dur, a.category)
    got = 0
    for r in res:
        if got >= a.n: break
        if r.get("foreign_landing_url") in seen: continue
        url = r["url"]
        ext = (r.get("filetype") or Path(urllib.parse.urlparse(url).path).suffix.lstrip(".") or "bin").lower()
        name = f"{a.prefix}{slug(r.get('title',''))}_{slug(r.get('creator') or 'unknown',20)}.{ext}"
        path = dest / name
        lic = f"{r['license'].upper()} {r.get('license_version') or ''}".strip()
        print(f" - {r.get('title')!r} by {r.get('creator')} [{lic}] {r.get('duration') or ''}")
        if a.dry: got += 1; continue
        if download(url, path):
            got += 1
            ledger_row({
                "local_path": str(path.relative_to(STUDIO)), "title": r.get("title"), "creator": r.get("creator"),
                "license": r["license"], "license_version": r.get("license_version"),
                "license_url": r.get("license_url"), "source": r.get("source"),
                "landing_url": r.get("foreign_landing_url"), "file_url": url,
                "attribution": r.get("attribution") or f"\"{r.get('title')}\" by {r.get('creator')} ({lic})",
                "downloaded": time.strftime("%Y-%m-%d")})
    print(f"downloaded {got} -> {dest}")


if __name__ == "__main__":
    main()
