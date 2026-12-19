---
name: cinematic-storytelling
description: Build the story structure of any video before touching the timeline — hook, open loops, escalation, climax, payoff, pacing map. Use at the START of every new video/reel/documentary project and whenever an edit "feels flat".
---

# Skill 01 — Cinematic Storytelling  (بناء القصة السينمائية)

## When
Always first. No asset hunting, no timeline, until the story map below exists in `00_brief/BRIEF.md`.

## Core principles
1. **One question drives the video.** Write it down: *"How did a man hijack a plane and vanish forever?"* Every shot must serve it.
2. **Hook = promise + tension**, delivered in the first 1–3 s (image + line + sound together).
3. **Open loops**: raise a question, delay the answer. Keep at least one loop open at every moment; close the main one only at the end.
4. **Escalation**: each beat must raise stakes or reveal new information. If two beats carry the same information → cut one.
5. **Contrast creates emotion**: calm → shock, silence → impact, slow → fast, dark → light.
6. **Specific beats generic**: "$200,000 in twenties" beats "a lot of money".
7. **Payoff** answers the question *or* honestly leaves it open (mystery) and invites comments.

## Story map (fill in BRIEF.md)
| beat | reel (20–60 s) | long-form (8–20 min) | job |
|---|---|---|---|
| HOOK | 0–3 s | 0–30 s cold open | strongest image + claim/question |
| CONTEXT | 3–10 s | 30 s–2 min | who / where / when (titles: date, location, name) |
| RISING | 10–20 s | chapters 1–2 | complications, evidence, rehook every ~8 s (reel) / ~60 s (YT) |
| TURN | ~65 % | midpoint | the twist / "but then…" (flash, impact, silence) |
| CLIMAX | ~80 % | final chapter | biggest reveal, music peak |
| PAYOFF | last 3–5 s | last 1–2 min | answer / open loop / CTA / loop back to frame 1 |

## Pacing rules
- Reels: average shot 1.5–3.5 s; never > 4 s without movement or new text.
- Documentary: let key images breathe (4–7 s) but keep motion (Ken Burns) on stills.
- Change *something* every 2–3 s: shot, zoom, text, SFX, or music event (pattern interrupt — see Skill 11).
- Put the music peak (and the biggest SFX) on the climax shot; dip music 1–2 s *before* it.

## Execution with the studio
1. Choose the template that matches the story type (`python3 tools/new_project.py list`).
2. Write the script into `00_brief/script.txt`: short sentences, one idea per sentence (each sentence ≈ one shot).
3. Create the project with `--auto-time` so shots are cut ON sentence starts.
4. Mark in `project.json` the hook headline, rehook headline at the TURN, CTA at the end.

## Example (Arabic reel, D.B. Cooper)
- HOOK: «رجلٌ خطف طائرة… واختفى إلى الأبد» + FBI sketch + impact.
- CONTEXT: date stamp «٢٤ نوفمبر ١٩٧١» + map Portland→Seattle.
- RISING: the note, the $200,000, the parachutes.
- TURN: «ثم فتح الباب الخلفي… في منتصف الرحلة» (silence 0.5 s → braam).
- PAYOFF: «حتى اليوم، لا أحد يعرف من هو» + "ما رأيك؟" (open loop → comments).

## Checklist
- [ ] question written · [ ] hook ≤ 3 s · [ ] ≥ 1 open loop at all times · [ ] turn at ~65 % · [ ] payoff/CTA · [ ] nothing repeated
