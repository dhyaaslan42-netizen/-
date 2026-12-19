# Transitions Library

Use in `project.json` → `video[i].transition` (transition INTO clip i) + `tdur` (seconds).
Previews: `previews/<name>.mp4` and `TRANSITIONS_CONTACT_SHEET.jpg` (rebuild with `tools/transition_previews.py`).

| name | engine | feel | typical tdur | pair with SFX |
|---|---|---|---|---|
| `cut` | hard cut | invisible, fastest | 0 | — |
| `crossfade` / `dissolve` | xfade fade / dissolve | time passing, calm / textured | 0.4–1.0 | soft whoosh / none |
| `dip_black` | fadeblack | chapter, time jump, drama | 0.4–0.8 | sub boom, riser before |
| `dip_white` | fadewhite | memory, heaven, bright | 0.4–0.8 | shimmer |
| `flash` | fadewhite + white flash overlay | shock, camera flash, impact | 0.2–0.3 | impact, flash_pop |
| `whip_left/right` | smoothleft/right | energy, swish pan | 0.25–0.35 | whoosh_fast |
| `slide_left/right/up/down` | slide | graphic, social | 0.3–0.5 | swish |
| `smooth_left/right/up` | smooth | soft directional | 0.4–0.6 | whoosh_soft |
| `zoom_in` | zoomin | punch into detail | 0.3–0.4 | whoosh_medium |
| `blur` | hblur | dreamy, motion-blur | 0.3–0.5 | air sweep |
| `circle_open/close`, `radial` | iris / clock wipe | retro, documentary reveal | 0.5–0.8 | projector click |
| `pixelize` / `glitch` | pixelize (+RGB glitch overlay) | digital, unreliable, CCTV | 0.25–0.4 | glitch |
| `film_burn` | fade + film-burn overlay | memory, archive, era change | 0.6–1.0 | projector / riser |
| `light_leak` | fade + amber leak overlay | warm, nostalgic | 0.6–1.2 | soft whoosh |
| `wipe_left/right`, `distance`, `squeeze_v` | xfade | stylised | 0.4–0.6 | swish |

Accent clips for editing programs (1080×1920, screen blend): `clips/transition_*_SCREEN.mp4`.

**Speed ramps & camera-movement transitions**: split a video clip into two entries with different `speed` (e.g. 1.0 → 0.4), or match `motion` directions across the cut (`pan_left` → `whip_left` → `pan_left`). **Camera shake**: `motion: "shake_in"` or `"shake": 8` on a clip. **Motion blur**: `blur` transition, or real motion blur in the editing program.
Rule: at most 2–3 transition styles per video, and always motivated by the story.
