# Messi — Part 1 Reel: sources and credits

## Real photographs (Wikimedia Commons)
| File | Used at | Licence |
|---|---|---|
| Leo messi barce 2005.jpg | hook, "ليو", final freeze-frame | CC BY-SA 4.0 |
| Lionel Messi 31mar2007.jpg | superhook, rehook | listed on Commons, licence not re-checked (API rate-limited) |
| Lionel Messi Player of the Year 3, 2011.jpg | "ما حدا بيعرفه" | listed on Commons, licence not re-checked |
| Lionel Messi 20180626.jpg | "أعظم لاعب بالتاريخ" | listed on Commons, licence not re-checked |

Map: Natural Earth 1:50m countries (public domain).
Fonts: Cairo, Oswald (SIL Open Font License).

## Generated in this project (not archival)
Night pitch and ball, Rosario dusk skyline, syringe, factory, napkin, door corridor, growth-chart and ECG graphic, map animation.
Music and all sound effects are synthesised in `src/audio.py`.

## Voice
Original narration, cleaned (`src/` chain: high-pass, light spectral denoise, EQ, de-ess, compression, expander), captions force-aligned word by word (Whisper large-v3 + wav2vec2 CTC).
