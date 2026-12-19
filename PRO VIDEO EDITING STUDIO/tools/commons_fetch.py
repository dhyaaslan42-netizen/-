#!/usr/bin/env python3
"""Wikimedia Commons research & download tool (images, audio, video, maps, documents, flags).

* Searches Commons, reads each file page's machine-readable license + author,
  KEEPS only licenses that allow commercial reuse (Public Domain, CC0, CC BY, CC BY-SA),
  REJECTS NC / ND / fair-use / unknown,
* downloads the ORIGINAL file (Special:FilePath), optionally a scaled width for images,
* checks the file (ffprobe / PIL) and duration limits,
* appends every download to 17_LICENSES_AND_SOURCES/SOURCES_LEDGER.csv (attribution ready).

Examples
  python3 tools/commons_fetch.py "D. B. Cooper FBI sketch" 01_PROJECTS/cooper/assets/photos -n 6 --type image --width 2400
  python3 tools/commons_fetch.py "thunder" 04_SOUND_EFFECTS/05_atmospheric/rain_thunder -n 3 --type audio --max-dur 40
  python3 tools/commons_fetch.py "1966 World Cup final" 01_PROJECTS/x/assets/archive_video -n 3 --type video
  python3 tools/commons_fetch.py "map of Arabian Peninsula 1914" 03_PHOTO_ARCHIVE/maps -n 4 --type image
  python3 tools/commons_fetch.py "File:Exact_name.jpg" dest --exact          # download a known file
"""
import argparse, csv, html, json, re, subprocess, sys, time, urllib.parse, urllib.request
from pathlib import Path

STUDIO = Path(__file__).resolve().parent.parent
LEDGER = STUDIO / "17_LICENSES_AND_SOURCES" / "SOURCES_LEDGER.csv"
UA = "ProVideoStudio-AssetFetcher/1.0 (open-license media research; polite single-thread)"
BASE = "https://commons.wikimedia.org"
EXT = {"image": ("jpg", "jpeg", "png", "tif", "tiff", "webp", "svg", "gif"),
       "audio": ("wav", "flac", "ogg", "oga", "mp3", "opus"),
       "video": ("webm", "ogv", "mp4", "mpg", "mpeg")}
OK_LIC = re.compile(r"^(public domain|pd|cc0|cc[- ]by(-sa)?( [0-9.]+)?|cc by(-sa)?.*)", re.I)
BAD_LIC = re.compile(r"(nc|nd|non-?commercial|no ?deriv|fair use)", re.I)
FIELDS = ["local_path", "title", "creator", "license", "license_version", "license_url", "source",
          "landing_url", "file_url", "attribution", "downloaded"]


def get(url, binary=False, tries=5):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=120) as r:
                d = r.read()
                return d if binary else d.decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            if e.code in (429, 503) and i < tries - 1:
                time.sleep(min(20 * (i + 1), 90)); continue
            raise
        except Exception:
            if i < tries - 1: time.sleep(4); continue
            raise


STD_WIDTHS = (250, 330, 500, 960, 1280, 1920, 3840)  # Wikimedia standard thumbnail steps (others -> HTTP 400)


def direct_url(name, width=None):
    """upload.wikimedia.org URL (original, or a standard thumbnail width) — avoids the throttled FilePath redirect."""
    import hashlib
    fn = name.removeprefix("File:").replace(" ", "_"); m = hashlib.md5(fn.encode("utf-8")).hexdigest()
    q = urllib.parse.quote(fn)
    if not width:
        return f"https://upload.wikimedia.org/wikipedia/commons/{m[0]}/{m[:2]}/{q}"
    std = [w for w in STD_WIDTHS if w >= width]
    w = std[0] if std else 3840  # Wikimedia asks clients to use standard thumbnail steps
    suffix = ".png" if fn.lower().endswith(".svg") else (".jpg" if fn.lower().endswith((".tif", ".tiff")) else "")
    pre = "lossy-page1-" if fn.lower().endswith((".tif", ".tiff")) else ""
    return f"https://upload.wikimedia.org/wikipedia/commons/thumb/{m[0]}/{m[:2]}/{q}/{pre}{w}px-{q}{suffix}"


def search(q, kind, limit=40):
    term = q if kind == "any" else f"{q} filetype:{'bitmap' if kind == 'image' else kind}"
    url = f"{BASE}/w/index.php?" + urllib.parse.urlencode(
        {"search": term, "title": "Special:Search", "ns6": 1, "fulltext": 1, "limit": limit})
    page = get(url)
    names, seen = [], set()
    for m in re.finditer(r'href="/wiki/(File:[^"#?]+)"', page):
        n = urllib.parse.unquote(html.unescape(m.group(1)))
        if n not in seen:
            seen.add(n); names.append(n)
    return names


def strip(s):
    s = re.sub(r"<(style|script)[^>]*>.*?</\1>", " ", s, flags=re.S)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s))).strip()


def file_info(name):
    page = get(f"{BASE}/wiki/" + urllib.parse.quote(name.replace(" ", "_"))).replace("&#95;", "_")
    lic = [strip(x) for x in re.findall(r'class="licensetpl_short"[^>]*>(.*?)</span>', page, re.S)]
    lic_url = re.findall(r'class="licensetpl_link"[^>]*>(.*?)</span>', page, re.S)
    attr = re.findall(r'class="licensetpl_attr"[^>]*>(.*?)</span>', page, re.S)
    aut = re.search(r'id="fileinfotpl_aut"[^>]*>.*?</td>\s*<td[^>]*>(.*?)</td>', page, re.S)
    src = re.search(r'id="fileinfotpl_src"[^>]*>.*?</td>\s*<td[^>]*>(.*?)</td>', page, re.S)
    date = re.search(r'id="fileinfotpl_date"[^>]*>.*?</td>\s*<td[^>]*>(.*?)</td>', page, re.S)
    desc = re.search(r'class="description[^"]*"[^>]*>(.*?)</div>', page, re.S)
    return {"licenses": lic, "license_url": strip(lic_url[0]) if lic_url else "",
            "attr": strip(attr[0]) if attr else "", "author": strip(aut.group(1))[:200] if aut else "",
            "source": strip(src.group(1))[:200] if src else "", "date": strip(date.group(1))[:80] if date else "",
            "desc": strip(desc.group(1))[:300] if desc else ""}


def pick_license(lics):
    good = [l for l in lics if OK_LIC.search(l) and not BAD_LIC.search(l)]
    if not good: return None
    order = lambda l: (0 if re.search("public domain|pd|cc0", l, re.I) else 1 if "SA" not in l.upper() else 2)
    return sorted(good, key=order)[0]


def probe_duration(p):
    try:
        out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
                             capture_output=True, text=True, timeout=60).stdout.strip()
        return float(out)
    except Exception:
        return None


def ledger_seen():
    if not LEDGER.exists(): return set()
    with open(LEDGER, encoding="utf-8") as f:
        return {r["landing_url"] for r in csv.DictReader(f)}


def ledger_add(row):
    LEDGER.parent.mkdir(parents=True, exist_ok=True)
    new = not LEDGER.exists()
    with open(LEDGER, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if new: w.writeheader()
        w.writerow(row)


def safe_name(n, prefix=""):
    stem, _, ext = n.removeprefix("File:").rpartition(".")
    stem = re.sub(r"[^\w\-]+", "_", stem, flags=re.UNICODE).strip("_")[:70]
    return f"{prefix}{stem}.{ext.lower()}"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("query"); ap.add_argument("dest")
    ap.add_argument("-n", type=int, default=3)
    ap.add_argument("--type", choices=["image", "audio", "video", "any"], default="any")
    ap.add_argument("--max-dur", type=float); ap.add_argument("--min-dur", type=float)
    ap.add_argument("--max-mb", type=float, default=60)
    ap.add_argument("--width", type=int, help="download images scaled to this width (saves space)")
    ap.add_argument("--prefix", default="WC_")
    ap.add_argument("--allow-sa", action="store_true", default=True)
    ap.add_argument("--no-sa", dest="allow_sa", action="store_false", help="reject share-alike licences")
    ap.add_argument("--exact", action="store_true", help="query is an exact File: name")
    ap.add_argument("--dry", action="store_true", help="list candidates + licences, download nothing")
    a = ap.parse_args()

    dest = Path(a.dest); dest = dest if dest.is_absolute() else STUDIO / dest
    dest.mkdir(parents=True, exist_ok=True)
    names = [a.query if a.query.startswith("File:") else "File:" + a.query] if a.exact else search(a.query, a.type)
    exts = EXT.get(a.type, sum(EXT.values(), ()))
    seen, got = ledger_seen(), 0
    for name in names:
        if got >= a.n: break
        ext = name.rsplit(".", 1)[-1].lower()
        if ext not in exts: continue
        landing = f"{BASE}/wiki/" + urllib.parse.quote(name.replace(" ", "_"))
        if landing in seen: continue
        time.sleep(1.0)
        try: info = file_info(name)
        except Exception as e: print("  info failed", name, e); continue
        lic = pick_license(info["licenses"])
        if not lic or (not a.allow_sa and "SA" in lic.upper()):
            print(f"  skip (license {info['licenses'][:2] or 'unknown'}): {name}"); continue
        print(f" + {name}  [{lic}]  by {info['author'][:60]}")
        if a.dry: got += 1; continue
        url = direct_url(name, a.width if (a.width and ext in EXT["image"]) else None)
        out = dest / safe_name(name, a.prefix)
        if a.width and ext in ("svg", "tif", "tiff"): out = out.with_suffix(".png" if ext == "svg" else ".jpg")
        data = None
        tries = [url]
        if a.width and ext in EXT["image"]:  # fall back to smaller standard sizes when throttled
            tries += [direct_url(name, w) for w in STD_WIDTHS if w < a.width and w >= 960][::-1]
        for u in tries:
            try:
                data = get(u, binary=True); url = u; break
            except Exception as e:
                print("  download failed", u.rsplit("/", 1)[-1], e)
        if data is None: continue
        if len(data) > a.max_mb * 1e6: print("  too large, skipped"); continue
        out.write_bytes(data)
        if ext in EXT["audio"] + EXT["video"]:
            d = probe_duration(out)
            if d is None or (a.max_dur and d > a.max_dur) or (a.min_dur and d < a.min_dur):
                print(f"  duration {d} outside limits -> removed"); out.unlink(); continue
        creator = info["author"] or "unknown"
        attribution = info["attr"] or f'"{name.removeprefix("File:")}" by {creator}, {lic}, via Wikimedia Commons'
        ledger_add({"local_path": str(out.relative_to(STUDIO)) if out.is_relative_to(STUDIO) else str(out),
                    "title": name.removeprefix("File:"), "creator": creator, "license": lic, "license_version": "",
                    "license_url": info["license_url"], "source": "wikimedia_commons" + (f" ({info['source'][:80]})" if info["source"] else ""),
                    "landing_url": landing, "file_url": url, "attribution": attribution,
                    "downloaded": time.strftime("%Y-%m-%d")})
        got += 1
    print(f"downloaded {got} -> {dest}")


if __name__ == "__main__":
    main()
