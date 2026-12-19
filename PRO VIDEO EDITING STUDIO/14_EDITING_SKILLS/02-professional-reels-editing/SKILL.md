---
name: professional-reels-editing
description: Edit vertical 9:16 Instagram Reels / YouTube Shorts / TikTok for maximum retention — 3-second hook, fast smooth transitions, safe zones, captions, loopable endings. Use for any short vertical video.
---

# Skill 02 — Professional Reels Editing  (مونتاج الريلز الاحترافي)

## Format
- 1080×1920, 9:16, 30 fps (60 only if the source is 60 and motion matters), export preset `instagram_reels`.
- **Safe zones** (UI overlays): keep text out of the top 220 px, the bottom 380 px and the right 140 px.
  Templates default to `y` between 0.12 and 0.78 for this reason.
- Length: 20–45 s performs best for stories; up to 90 s if every 3 s earns its place.

## The first 3 seconds
1. Frame 1 must already be interesting (no logo, no fade-in from black, no "hi guys").
2. Combine **three hooks at once**: visual (strongest image, motion `push_in_fast`/`shake_in`),
   text (headline template, ≤ 6 words, highlight 1 word), audio (impact / sub boom at 0.0 s + first VO word ≤ 0.4 s).
3. State the stakes or the question in the first sentence.

## Retention mechanics (see also Skill 11)
- Cut every 1.5–3.5 s; never two static shots in a row (all stills get Ken Burns).
- Word-by-word captions ON (`captions.enabled`), 2–4 words per chunk, active word highlighted.
- Rehook at ~40 % and ~70 %: "But here's what nobody noticed…" + headline + SFX.
- End on a loop: last frame/line flows back into the first, or ask a question to drive comments.

## Transitions — fast but smooth
| moment | transition (`video[].transition`) | tdur | SFX |
|---|---|---|---|
| same scene, new angle | `cut` | 0 | — |
| energy jump | `whip_left` / `whip_right` | 0.25–0.35 | whoosh_fast |
| reveal / zoom into detail | `zoom_in` | 0.3–0.4 | whoosh_medium |
| time jump | `dip_black` | 0.4–0.6 | sub boom / riser before |
| shock | `flash` (auto white-flash overlay) | 0.25 | impact |
| digital / glitchy topic | `glitch` (auto RGB burst) | 0.3 | glitch |
Use max 2–3 transition styles per reel. Smoothness comes from motion continuity: e.g. `pan_left` into `whip_left`.

## Visual rhythm
- Alternate motion direction (in / out, left / right) to avoid monotony.
- Put the visual change ON the beat or ON the first syllable of a word, never mid-word.
- Brightness: Instagram compresses shadows. Keep the subject ≥ 25 % luma; LUT mix 0.6–0.8.

## Execution
```bash
python3 tools/new_project.py create 01_cinematic_reel_9x16 "My Story" --script script.txt --tts ar --auto-time
# replace slates in 01_assets/photos, edit project.json texts
python3 tools/studio.py render "01_PROJECTS/<date>_my_story" --preview   # 540p check
python3 tools/studio.py render "01_PROJECTS/<date>_my_story"             # final + QC report
```

## Checklist
- [ ] hook ≤ 3 s with image+text+sound · [ ] no text in unsafe zones · [ ] captions synced · [ ] ≤ 3.5 s per shot
- [ ] 2 rehooks · [ ] loop/CTA ending · [ ] QC PASS (−14 LUFS, −1 dBTP)
