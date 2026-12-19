---
name: documentary-editing
description: Edit historical, crime and biography documentaries from real archive material — photo/document sequencing, maps, timelines, archive looks, clear separation of archive vs reconstruction. Use whenever the story is factual and built from photos, documents or archive footage.
---

# Skill 03 — Documentary Editing  (المونتاج الوثائقي)

## Principles
1. **Truth first**: the picture must never claim more than the sources do. If an image is illustrative (not the real person/place/event), label it: `label` template → "RECONSTRUCTION" / «مشهد تمثيلي» / «صورة توضيحية».
2. **Archive is labelled**: first appearance of archive material gets `label` → "ARCHIVE" / «أرشيف» + year.
3. **Chronology is visible**: date stamps (`date`), timeline graphics (`timeline`), and maps (`map_route`) orient the viewer.
4. **Documents are evidence**: show them big, push in on the key line, add a highlight/underline (headline bar or crop).

## Sequencing archive photos
- Order: establishing (place/era) → people → evidence → event → aftermath → today.
- Each still: Ken Burns toward the subject's eyes or the key detail (`focus: [x, y]` in 0..1, `motion: push_in_slow`).
- Portrait photo in a 9:16 reel: `fit: "blur_fill"` (contained over its own blurred copy) — never stretch, never crop faces.
- Old/low-res photo: keep it smaller (blur_fill) rather than upscaling to mush; add `look: "archive"` + grain to unify.
- Mix of colour & B/W: either convert all period images (`archive_bw`) or keep colour only for "today" shots (contrast = time).

## Maps & timelines
- `map_route` with a real map image (Commons / Natural Earth / public-domain historical maps) + points in 0..1 coords.
  Always show the map **before** the event that moves across it.
- `timeline` for ≥ 3 dates; `date` for one key date; `location` for one place.

## Historical scenes without footage
- Build from: period photographs + slow camera moves + ambience (wind, projector, typewriter) + light leaks/dust overlays.
- Newspapers: `newspaper` template (generated clipping) **only** for paraphrased headlines — mark as illustration; if a real front page exists and is public domain, use the real scan instead.

## Recommended settings
| element | value |
|---|---|
| LUT | `04_Warm_Historical`, `12_Archive_Sepia`, `06_Desaturated_Documentary`, `02_Dark_Documentary` (crime) |
| grain | 0.25–0.35 (overlay blend) |
| overlays | `dust_scratches_old_film_SCREEN` 0.4–0.5, light leaks on transitions only |
| transitions | `dissolve`, `dip_black`, `film_burn` (sparingly) |
| voice preset | `deep_documentary_voice` |
| music | historical_epic_orchestral / dark_mystery_suspense, ducked |

## Execution
1. Research (Skill 08) → files in `01_assets/{photos,maps,documents}` + `SOURCES.csv`.
2. `new_project.py create 02_historical_documentary_reel "<title>" --script ... --auto-time`.
3. For each shot: set `src`, `focus`, `look`, `fit`; add `label`/`date`/`location` graphics at shot start + 0.3 s.
4. Render preview → check every name/date on screen against sources → final render.

## Checklist
- [ ] every on-screen fact sourced · [ ] archive/reconstruction labelled · [ ] map before movement
- [ ] no face cropped/stretched · [ ] credits/attribution in description (17_LICENSES_AND_SOURCES)
