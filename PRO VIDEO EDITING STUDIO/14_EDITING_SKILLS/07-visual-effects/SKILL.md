---
name: visual-effects
description: Add motion graphics, overlays, compositing, masking, tracking-style effects and transitions with restraint — light leaks, grain, dust, flares, smoke, glitch, VHS, vignettes, camera shake, speed ramps. Use when an edit needs texture, energy or a cinematic finish.
---

# Skill 07 — Visual Effects  (المؤثرات البصرية)

## Overlay library (`08_OVERLAYS/`, all studio-original CC0, 1080×1920; `--landscape` builds 1920×1080)
| file suffix | blend | typical opacity | use |
|---|---|---|---|
| `light_leaks/*_SCREEN.mp4` (amber, red, golden, teal) | screen | 0.35–0.6 | transitions, warm memories, title cards |
| `film_grain/*_OVERLAY.mp4` | overlay | 0.15–0.35 (`style.grain`) | unify mixed sources, film feel |
| `dust_scratches/dust_scratches_old_film_SCREEN.mp4` | screen | 0.4–0.6 | archive / historical |
| `dust_scratches/floating_dust_particles_SCREEN.mp4` | screen | 0.4–0.7 | atmosphere, light beams |
| `flares_rays/anamorphic_flare_sweep_3s_SCREEN.mp4` | screen | 0.5–0.8 | hero moments, sport |
| `flares_rays/god_rays_top_right_SCREEN.mp4` | screen | 0.3–0.5 | religious / epic / hope |
| `smoke/smoke_fog_drift_SCREEN.mp4` | screen | 0.25–0.45 | mystery, war, night |
| `vhs_glitch/vhs_tracking_scanlines_SCREEN.mp4` | screen | 0.3–0.5 | CCTV, 80s/90s, found footage |
| `vhs_glitch/rgb_glitch_burst_1s_SCREEN.mp4` | screen | 0.8–1 | glitch transition accent (auto on `glitch`) |
| `flash/flash_white_0.5s_SCREEN.mp4`, `flash_warm_dip_0.8s` | screen | 1 | flash transition accent (auto on `flash`) |
| `flash/film_burn_transition_1.6s_SCREEN.mp4` | screen | 1 | film-burn transition (auto on `film_burn`) |
| `vignettes/*.png` | normal (alpha) | `style.vignette` | always-on subtle focus |
| `frames/*.png` | normal (alpha) | 1 | viewfinder REC, film strip, polaroid frame |
Rebuild/extend: `python3 tools/overlay_generator.py [--only leak] [--landscape]`.

## Compositing in project.json
```json
"overlays": [
  {"file": "08_OVERLAYS/light_leaks/light_leak_01_warm_amber_SCREEN.mp4", "blend": "screen", "opacity": 0.5, "start": 6.2, "dur": 2.0, "fade": 0.4},
  {"file": "08_OVERLAYS/frames/camera_viewfinder_REC_1080x1920.png", "blend": "normal", "opacity": 1, "start": 10, "dur": 3}
]
```
Blends available: `screen`, `add`, `overlay`, `soft_light`, `multiply`, `normal`. PNG/WebP overlays keep their alpha (frames, viewfinder, logos).

## Camera moves on stills (2.5D feel)
`motion`: `push_in`, `push_in_slow/fast`, `pull_out`, `pan_left/right/up/down`, `push_in_left/right`, `drift`, `shake_in`;
`focus: [x, y]` keeps the subject in frame; `zoom: [1.0, 1.2]` overrides. Sub-pixel rendering = no jitter.
For video clips: `zoom: [1.0, 1.1]` = digital push; `speed: 0.5` slow-motion; speed ramps = split the clip into two entries (1.0 → 0.4).

## Masking / tracking / advanced compositing
These need an NLE/compositor (DaVinci Resolve Fusion — free, After Effects, CapCut desktop):
- export graphics as alpha `.mov` with `mograph.py render ... out.mov` and track them there;
- export clean plates with `studio.py render --only video` if needed.
The studio does not fake tracking — state this to the user when a shot truly needs it.

## Restraint rules
- One "hero" effect per 10 s of reel. Grain + vignette can be constant; leaks/flares only at moments.
- Effects must motivate: flash = shock, glitch = digital/unreliable, burn = memory/time, smoke = mystery.
- Never put overlays over captions' area at full opacity — the renderer draws text after overlays (always readable).
