---
name: historical-research-archive
description: Find, verify, download and log real archive photos, footage, maps, documents and flags with correct licences — Wikimedia Commons, Openverse, public-domain government archives — and fact-check dates and names. Use whenever a video needs real-world material or facts.
---

# Skill 08 — Historical Research & Archive  (البحث التاريخي والأرشيف)

## Rules
1. **Only legal sources**: public domain, CC0, CC BY, CC BY-SA (share-alike: credit + same licence for the derivative), or material the user owns/licensed. Reject NC / ND / "fair use" / unknown.
2. **Never bypass** logins, paywalls, DRM, rate limits or "no download" protections. If a source refuses automated access, slow down or tell the user.
3. **Every file is logged** with creator, licence, URL (`17_LICENSES_AND_SOURCES/SOURCES_LEDGER.csv`, auto by the tools) and copied to the project `SOURCES.csv`.
4. **Facts need two independent sources** (encyclopedia + primary/official or reputable press). Record them in BRIEF.md.
5. Real person ≠ illustrative person. If you can't find the real image, use a labelled illustration, never a look-alike presented as real.

## Tools
```bash
# search + licence filter + download original/thumbnail + ledger
python3 tools/commons_fetch.py "D. B. Cooper" 01_PROJECTS/<p>/01_assets/photos -n 6 --type image --width 1920
python3 tools/commons_fetch.py "map of Washington state 1970" 01_PROJECTS/<p>/01_assets/maps -n 3 --type image --width 1920
python3 tools/commons_fetch.py "File:Exact_File_Name.jpg" <dest> --exact --width 1920
python3 tools/commons_fetch.py "<query>" <dest> --dry            # list candidates + licences first
python3 tools/commons_fetch.py "1966 World Cup final" <dest> --type video -n 2     # archive footage (webm/ogv)
python3 tools/openverse_fetch.py image "<query>" <dest> -n 5     # Openverse (Flickr, museums, Commons)
python3 tools/openverse_fetch.py audio "<query>" <dest> -n 3 --source freesound
```
Wikimedia thumbnails: only standard widths (250, 330, 500, 960, 1280, 1920, 3840). On HTTP 429 the tools back off — keep requests sequential and spaced.

## Where to look (by need)
| need | best open sources |
|---|---|
| historical photos | Wikimedia Commons (search in English + local language), Library of Congress & national archives (PD), Openverse |
| government / FBI / NASA / military | US federal works are public domain (check each file page) |
| maps | Commons (historical maps), Natural Earth (PD), OpenStreetMap (ODbL — credit "© OpenStreetMap contributors") |
| flags & coats of arms | Commons SVG (`--width 1920` renders PNG) |
| documents / newspapers | Commons scans, Chronicling America (LoC, PD pre-1929), national libraries |
| archive footage | Commons video, Internet Archive (check each item licence), NASA, national film archives |
| sports | Commons (players often CC BY-SA from fans/photographers); club/league footage is copyrighted → don't use without licence |

Note: hosts outside this environment's network allowlist (e.g. archive.org, loc.gov) cannot be fetched from the cloud container; ask the user to allow them or download them on their machine.

## Verification checklist per image
- [ ] file page licence tag read (tool does it) · [ ] creator & date plausible · [ ] depicts what we say (caption/description)
- [ ] resolution ≥ 1080 on the short side, or used smaller (blur_fill) · [ ] no watermark of a stock agency

## Credits text (paste in video description)
Generated from the ledger: every CC BY/BY-SA asset → `"Title" by Creator, LICENCE, via Wikimedia Commons`.
