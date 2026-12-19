# Motion Graphics Library

Fourteen parametric templates, rendered by `tools/mograph.py` (Arabic RTL-safe). They're editable: change the JSON (text, colours, fonts, timing, position) and re-render.

| template | what | main params |
|---|---|---|
| `headline` | Shock / cinematic headline: scale-pop + optional highlight word in accent colour + underline bar. | text, highlight, role, size, color, accent, x, y, max_width, bar, style |
| `lower_third` | Name + role lower third: accent bar wipes in, name slides, role fades. RTL mirrors automatically. | text, sub, accent, color, box, box_opacity, size, y, margin |
| `name_title` | Large centred-height name title (same animation as lower_third, no box). | text, sub, accent, color, box, box_opacity, size, y, margin |
| `date` | Typewriter date / time-stamp with blinking cursor + thin rule. e.g. '24 NOV 1971' or '٢٤ نوفمبر ١٩٧١'. | text, role, size, color, accent, x, y, cps |
| `location` | Map-pin icon drops, place name slides in, coordinates type on. | text, sub, size, color, accent, x, y |
| `stat` | Animated number counter (statistics): counts from 0 to value; prefix/suffix; label below. | value, decimals, prefix, suffix, label, size, color, accent, x, y, count_dur, arabic_digits |
| `label` | Small boxed documentary tag: 'ARCHIVE FOOTAGE', 'RECONSTRUCTION', 'صورة أرشيفية', 'FBI FILE #...' | text, size, color, box, x, y, anchor, dot, accent |
| `timeline` | Horizontal timeline: line draws, then events (year + caption) pop in one after another. | events, y, color, accent, size, margin |
| `map_route` | Animated map: optional map image (cover-fit), pins pop, route line draws between points. | map, points, accent, color, size, line, darken, dashed |
| `photo_reveal` | Archive photo drops in with paper frame, shadow and slight rotation, then slow push-in. | src, caption, x, y, width, rotate, frame, sepia |
| `newspaper` | Newspaper clipping spins/zooms in (classic documentary). Generated masthead + headline + body lines. | masthead, date, headline, image, x, y, width, spin |
| `countdown` | Academy-leader style countdown (3..1) with sweep and circles. | from, color |
| `cta` | Subscribe / Follow / Like / Share / Save pills pop in sequence (+ click ripple on the first). | buttons, colors, y, size, text_color |
| `captions` | Word-by-word social captions. words: [[text, start, end], ...] (absolute seconds, from a transcript/SRT). | words, max_words, size, color, highlight, y, stroke, box, upper |

Common params: `start`, `dur` (s), `in`/`out` (animation seconds), `x`, `y` (0..1 of the frame), `size` (px at 1080 short side), `color`, `accent`, `role` (font role, see `06_FONTS/FONT_GUIDE.md`).

## Use
- **Inside a studio project**: add the JSON object to `project.json` → `"graphics": [...]` (start = timeline seconds).
- **In any editing program (Premiere / Resolve / FCP / CapCut / After Effects)**: render an alpha clip
  `python3 tools/mograph.py render 10_MOTION_GRAPHICS/templates/lower_third.json lower_third.mov` (QuickTime Animation, RGBA, 1080×1920; `--size 1920x1080` for 16:9).
- Quick look: `python3 tools/mograph.py preview headline out.mp4 --text "..." --bg some.jpg`.

Example files: `templates/*.json` (Arabic and English examples). Preview: `previews/TEMPLATES_CONTACT_SHEET.jpg`.
Map animation: give `map` (an image path), and `points` as `[x, y, label]` in frame coordinates. Use `motion: static` on the underlying shot so pins stay aligned.
