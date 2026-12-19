---
name: retention-editing
description: Maximise audience retention — pattern interrupts, visual hooks, open loops, rehooks, strategic cuts and CTA placement, with a per-second retention plan. Use on every reel and when reviewing an edit's pacing or analytics drop-offs.
---

# Skill 11 — Retention Editing  (مونتاج الاحتفاظ بالمشاهد)

## Toolkit
| technique | what | studio implementation |
|---|---|---|
| Visual hook | frame 1 is the most striking image, already moving | shot 1 `motion: push_in_fast` / `shake_in`, no fade-in |
| Text hook | ≤ 6 words, 1 highlighted word, on screen at 0.1 s | `headline` with `highlight`, start 0.1 |
| Audio hook | impact/boom at 0.0 s, first word ≤ 0.4 s | sfx impact at 0, voice `start` 0.3 |
| Pattern interrupt | change of rhythm every 2–3 s | new shot / zoom / text / SFX / colour flash / B&W shot |
| Open loop | question raised, answer delayed | script line + `headline` "BUT…" |
| Rehook | re-promise at ~40 % and ~70 % | headline `style: slide` + riser→impact |
| Strategic cut | cut ON the stressed word or beat | `--auto-time` cuts on sentence starts; fine-tune `dur` |
| Curiosity gap visual | show a detail before context | `focus` + `push_in` on a detail, reveal wide later |
| CTA | ask once, at the end (or after the payoff) | `cta` template last 2–3 s; never in the first 10 s |
| Loop | last line/frame leads into first | end on the hook image or a question |

## Retention map (write in BRIEF.md)
```
0.0  hook image + impact + headline
0.3  first VO word (the claim)
3.0  context starts  (date / location graphic)
~8   first rehook / new information
40%  rehook #1 ("but here's the strange part")
65%  turn (flash / silence / braam)
80%  climax (music peak)
end  payoff + CTA + loop
```

## Diagnose a weak edit
- Drop in the first 3 s → hook not visual enough or starts with context. Move the payoff image to frame 1.
- Drop mid-video → two beats with the same information, or a shot > 4 s without change. Cut/merge.
- Drop before the end → the answer was given too early. Move the reveal later; add a rehook.

## Checklist
- [ ] nothing static > 3 s · [ ] 2 rehooks · [ ] CTA only at the end · [ ] ending loops or provokes a comment
