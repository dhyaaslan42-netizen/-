---
name: advanced-sound-design
description: Design the sound layer of an edit — choose the right SFX per moment, build risers and impacts into climaxes, layer ambience, use dramatic silence, echo and reverb. Use after the picture lock of any cinematic, documentary or sports edit.
---

# Skill 05 — Advanced Sound Design  (التصميم الصوتي المتقدم)

## Library map (`04_SOUND_EFFECTS/`)
| need | folder | studio originals (STUDIO_*) |
|---|---|---|
| shock / title hit | 01_cinematic/impacts, trailer | impact_cinematic_01, impact_trailer_huge, braam_dark |
| low-end weight | 01_cinematic/bass_hits | sub_boom_01, bass_drop_01 |
| build-up | 01_cinematic/risers | riser_2s_short / 4s / 8s_long |
| release after peak | 01_cinematic/downlifters | downlifter_3s |
| unease | 01_cinematic/suspense_hits | suspense_hit_01 |
| cuts & motion | 02_transitions/* | whoosh_soft/medium/fast/heavy_low, swish, whoosh_reverse, glitch_01-03 |
| documentary texture | 03_documentary/* | camera_shutter, camera_flash_pop, film_projector_loop, typewriter, radio_static |
| sports | 04_sports/* | tension_pulse_96bpm (+ downloaded crowds/whistles) |
| atmosphere | 05_atmospheric/* | drone_dark, drone_mystery, wind, desert_wind |
| body / time | 06_additional/* | heartbeat 62/110 bpm, clock_tick, echo_hit_pingpong, notification |
Downloaded files (prefix `FS_` Freesound, `WC_` Wikimedia) are listed with licences in `17_LICENSES_AND_SOURCES/SOURCES_LEDGER.csv`.
New variants: `python3 tools/sfx_synth.py --only riser` (edit parameters in CATALOG).

## Placement rules
- **Whoosh**: peak of the whoosh ON the cut → start it ≈ 0.45 s (medium) / 0.25 s (fast) before the cut.
- **Riser**: ends exactly on the impact/cut; length = build length (2/4/8 s). Duck music slightly under it.
- **Impact**: on frame 1 of the reveal; combine with a hard cut or flash; layer sub_boom for size.
- **Reverse whoosh**: ends on the new shot (start = cut − 1.3 s).
- **Ambience** under whole scenes at −20…−26 dB; change ambience when location changes (sells the cut).
- **Max density**: one featured SFX every ~1.5–2 s in reels; never stack two whooshes.
- **Hierarchy**: voice > featured SFX > music > ambience.

## Dramatic silence
Cut music and ambience for 0.3–1.0 s right *before* the key line or impact (set music `end` early and add a second music entry after). Silence is the loudest effect.

## Echo & reverb
- `echo_hit_pingpong` for a title that "echoes" in memory.
- `cinematic_voice` / `suspense_narration` presets add a short/long tail to the voice; use only for hooks or final lines (separate voice entry).
- SFX `pitch` (e.g. 0.8 = deeper) and `reverse: true` options in project.json `audio.sfx[]`.

## Music + SFX together
- Align impacts with music downbeats (bpm in file name → beat = 60/bpm s).
- At the climax: riser (music swell) → 0.3 s silence → impact + music drop.

## project.json example
```json
"sfx": [
  {"src": "04_SOUND_EFFECTS/01_cinematic/risers/STUDIO_riser_4s.wav", "start": 8.0, "gain_db": -9},
  {"src": "04_SOUND_EFFECTS/01_cinematic/impacts/STUDIO_impact_cinematic_01.wav", "start": 12.0, "gain_db": -4},
  {"src": "04_SOUND_EFFECTS/02_transitions/whoosh/STUDIO_whoosh_fast.wav", "start": 15.75, "gain_db": -10},
  {"src": "04_SOUND_EFFECTS/05_atmospheric/wind/STUDIO_desert_wind_20s.wav", "start": 0, "gain_db": -24, "dur": 12}
]
```
