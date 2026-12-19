---
name: advanced-typography
description: Design on-screen text in Arabic and English — font choice by role, RTL-safe rendering, word-synced captions, emphasis of key words, text animation. Use whenever a video has titles, captions, names, dates or statistics.
---

# Skill 06 — Advanced Typography  (الطباعة والنصوص المتقدمة)

## Fonts by role (`06_FONTS/FONT_GUIDE.md`, aliases in `tools/mograph.py`)
| role | Arabic | English |
|---|---|---|
| shock headline | Alexandria Black (`ar_shock`), Lalezar | Anton (`en_shock`), Archivo Black |
| cinematic title | Reem Kufi Bold (`ar_cinematic`), El Messiri | Cinzel (`en_cinematic`), Playfair Display |
| headline | Cairo Black (`ar_headline`) | Bebas Neue (`en_headline`), Oswald |
| documentary body | IBM Plex Sans Arabic (`ar_body`), Noto Sans Arabic | Inter (`en_body`) |
| captions | Tajawal ExtraBold (`ar_caption`), Almarai | Montserrat ExtraBold (`en_caption`) |
| names & dates / labels | Readex Pro (`ar_label`) | Roboto Condensed (`en_label`) |
| numbers & stats | Changa ExtraBold (`ar_numbers`) | Oswald Bold (`en_numbers`) |
| historic / quotes | Amiri, Aref Ruqaa | Playfair Display |
Roles auto-switch by script: give `role: "headline"` and Arabic text uses `ar_headline`.

## Arabic rules (non-negotiable)
- Render only through the studio engine (Pillow + libraqm/HarfBuzz/FriBiDi) or an NLE with proper Arabic support
  (Premiere: Middle-Eastern text engine ON; CapCut ✓; DaVinci Resolve ≥ 18 ✓). **Never** type Arabic in tools that show
  disconnected letters (old After Effects without ME engine, some ffmpeg drawtext builds).
- Paragraph direction RTL, right-aligned; mixed numbers/Latin keep their LTR order inside (bidi) — verified by the engine.
- Choose Western (123) or Arabic-Indic (١٢٣) digits once per video and keep it consistent (`stat.arabic_digits`).
- Don't letter-space Arabic and never use fake bold/italic; use font weights (variable fonts).
- Arabic needs ~10–15 % more size than Latin for the same visual weight; line spacing ≥ 1.15.

## Captions
- Generated from the narration: `voice_tool.py transcribe vo.wav --lang ar --script script.txt` → exact script spelling + word timings.
- 2–4 words per chunk (reels), 5–8 (16:9); active word highlighted `#FFD400`; 6 px black stroke + shadow → readable on any image.
- Position: `y 0.68–0.74` in 9:16 (above UI), `y 0.86` in 16:9.

## Emphasis
- One highlighted word per headline (`highlight`) in accent colour (red `#E50914` drama, green `#00D26A` sport, blue `#4FA3FF` mystery, gold `#F5B700` history).
- Max 2 colours + white per video. Numbers bigger than words.

## Animation guidance
| template | in | out | when |
|---|---|---|---|
| headline `pop` | ease-out-back scale 0.75→1 | fade | hooks, shocks |
| headline `slide` | slide up + fade | fade | cinematic / mystery |
| lower_third | bar wipe → name slide → role fade | fade | first appearance of a person |
| date | typewriter + cursor | fade | time jumps |
| stat | count-up 1.6 s | fade | numbers |
Text must stay ≥ 1.2 s + 0.3 s per word on screen; sync the in-point to the spoken word (± 2 frames).

## Commands
```bash
python3 tools/mograph.py list
python3 tools/mograph.py preview headline out.mp4 --text "الرجل الذي اختفى"
python3 tools/mograph.py render my_title.json title.mov       # alpha .mov for Premiere/CapCut/Resolve
```
