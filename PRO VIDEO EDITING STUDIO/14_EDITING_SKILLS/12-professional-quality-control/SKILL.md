---
name: professional-quality-control
description: Final QC before delivery — automated checks (resolution, codec, loudness, true peak, silences, black/frozen frames, A/V sync) plus manual checks of text, Arabic direction, sync, image quality, transitions, rights. Use before declaring any export finished.
---

# Skill 12 — Professional Quality Control  (فحص الجودة الاحترافي)

## Automated (runs after every `studio.py render`; manual: `python3 tools/qc.py <file> --preset instagram_reels`)
| check | pass |
|---|---|
| resolution / fps / pixel format | matches preset, yuv420p, BT.709 tags |
| A/V length | difference < 0.1 s |
| loudness | −14 LUFS ±1.5 (Reels/YouTube) |
| true peak | ≤ −1 dBTP |
| loudness range | ≤ 15 LU |
| dead air | no silence > 1.5 s below −50 dB (unless intentional) |
| black frames | none > 0.4 s (except intentional dips) |
| frozen picture | none > 2.5 s |
Report saved next to the export as `<name>.QC.md`. A FAIL must be fixed before delivery; a WARN must be explained.

## Manual review (watch the export, full screen, on a phone if possible)
1. **Audio**: voice intelligible on phone speaker; no clicks at cuts; music never masks words; SFX not too loud; no hiss in pauses.
2. **Text**: spelling of names/places/dates (Arabic and English) against sources; Arabic letters connected, RTL order correct, digits style consistent; nothing in Reels unsafe zones; each text readable (on screen ≥ 1.2 s).
3. **Sync**: captions within ±2 frames of speech; graphics appear on the word they illustrate; cuts on beats/words.
4. **Images**: no stretched/squashed photos, no cropped faces/foreheads at key moments, no pixelated upscales, no watermarks.
5. **Transitions**: no flash frames from the wrong clip, no black gaps, transitions consistent in style.
6. **Colour**: skin natural, no clipped highlights on faces, archive vs modern looks intentional.
7. **Rights**: every asset in `SOURCES.csv` with licence; credits text ready for the description.
8. **Export**: correct preset, file plays in VLC/QuickTime, size reasonable (Reels 30–60 s ≈ 40–120 MB).

## Contact sheet for quick visual review
```bash
ffmpeg -i export.mp4 -vf "fps=1,scale=270:-1,tile=8x4" -frames:v 1 contact.jpg
```

## Backup
After PASS: keep `project.json`, `00_brief`, `01_assets`, `02_audio`, and the export; delete `04_render` cache. `tools/backup_project.sh <project>` makes a dated archive in `15_EXPORTS/_backups/`.
