---
name: youtube-long-form-editing
description: Edit long-form 16:9 YouTube videos — remove dead air and repetition, keep natural speech rhythm, maintain continuity and story order, chapters, b-roll coverage, end screens. Use for any horizontal video longer than ~3 minutes or a talking-head recording.
---

# Skill 10 — YouTube Long-Form Editing  (مونتاج يوتيوب الطويل)

## Rough cut (talking head / narration)
1. Transcribe: `python3 tools/voice_tool.py transcribe raw.wav --lang ar` → `.srt` + `.words.json` (word timings).
2. Mark in the SRT: repeated takes (keep the **last good** one), false starts, filler («يعني»، «أمم», "um", "like"), off-topic.
3. Remove pauses longer than ~0.45 s but keep breaths before important lines: `voice_tool.py tighten raw.wav tight.wav --max-gap 0.45`.
4. Never cut inside a word; cut points 2–3 frames after a word ends, before the next breath.
5. Keep natural speed: no speed-up of speech above 1.05×.

## Covering cuts (continuity)
- Jump cuts in A-roll are covered by: punch-in (`zoom: [1.12,1.12]` on alternate segments), B-roll, or graphics.
- B-roll every 5–15 s and *always* when the speaker names something visual (place, person, object, number).
- Match action/eyeline; don't cut from a moving shot to a static shot of the same subject without motivation.

## Structure
- 0–30 s cold open (best moment) → title card → promise → chapters (2–4 min each) → conclusion → end screen (last 20 s, nothing important under the end-screen elements).
- Rehook at each chapter start (question / stakes). Chapter `label` graphics + YouTube chapter timestamps in the description (00:00 first).

## Template & settings
`06_youtube_documentary_16x9` (letterbox 2.39 optional), export `youtube_1080p_h264` (or `youtube_1080p_h265` for smaller uploads, `master_prores` to archive).
Captions: upload the `.srt` to YouTube instead of burning in (better SEO, multilingual).

## Long-form in the studio
Long projects are just longer `video` lists. Build in chapters: one project per chapter rendered with `master_prores`, then concatenate:
```bash
printf "file '%s'\n" ch1.mov ch2.mov ch3.mov > list.txt
ffmpeg -f concat -safe 0 -i list.txt -c copy full_master.mov
```
For heavy A-roll editing, use DaVinci Resolve / Premiere with the studio's LUTs, overlays, alpha graphics and audio presets.

## Checklist
- [ ] no repeated sentences · [ ] no pause > 0.6 s unless intentional · [ ] every chapter rehooks · [ ] B-roll on every visual reference
- [ ] end screen clean · [ ] chapters + credits in description · [ ] QC PASS
