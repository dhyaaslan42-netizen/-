# نادي الوحدات – الجزء الأول: أصل الحكاية
## Al-Wehdat SC – Part 1: The Origin of the Story (Instagram Reel)

**Final export:** `07_exports/AlWehdat_Part1_Origin_Reel.mp4`
1080×1920 (9:16) · 30 fps (same as the original) · H.264 High, about 28 Mb/s · AAC 320 kb/s 48 kHz · 44.6 s · -14 LUFS / -1.5 dBTP

## Folder layout
| Folder | Contents |
|---|---|
| `00_backup_originals/` | Untouched originals as received (read-only) + the original WeTransfer zip + `SHA256SUMS.txt` |
| `01_original_footage/` | Link to the original talking-head recording (never modified) |
| `02_archival_photos/` | Archive photos used (see `ARCHIVE_SOURCES.md`) |
| `03_additional_videos/` | Working copies of the three stadium clips |
| `04_audio/` | `voice/` (raw + cleaned voice), `music/`, `sfx/`, stems (`stem_voice/music/sfx/crowd.wav`), `mix_premaster.wav`, `mix_master.wav`, `audio_sources.tsv` |
| `05_graphics/fonts/` | Cairo variable font (OFL) |
| `06_project/` | **Editable project (v2)**: `src/render_v2.py` (picture timeline + full script captions), `src/fx.py` (effects and typography), `src/mix_v2.py` (sound design, music, ducking), `narration_word_timestamps.json`. v1 scripts (`render.py`, `mix.py`) kept for reference |
| `07_exports/` | Final Reel + picture-only render |

## Re-rendering (the editable project)
```bash
cd 06_project/src
python3 render_v2.py ../../07_exports/_picture.mp4       # picture (about 5 min)
python3 render_v2.py /tmp/preview "3.9,24.1,30.8"         # stills at chosen times
python3 mix_v2.py                                             # audio -> 04_audio/mix_premaster.wav
# master to -14 LUFS and mux: see the ffmpeg commands at the end of this file
```
Every shot and sound effect is one line in `render_v2.py` / `mix_v2.py`, with its time in seconds. All on-screen text is in the `CAPS` table in `render_v2.py`: each script word with the second it is spoken. To change a word, colour, time or picture, edit that line and re-run.
Needs: Python 3, numpy, opencv-python-headless, Pillow (with raqm for Arabic), scipy, ffmpeg with zscale.

## On-screen text (v2): the full script, word by word
Every word of the script is written on screen, verbatim and in script order, and each word appears at the moment it is spoken.
Word times were measured from your voice: speech/silence detection gives the start of each phrase, and speech recognition on each phrase gives the words inside it.
The only graphic that is not a script word is the "أكثر من 11…50 سنة" counter on the timeline, kept as you asked.
Colour emphasis: **مخيّم / أول ألتراس / بالمدرجات / لألتراس منظّم؟** in red, **"مركز شباب الوحدات" / الجزء الثاني جاي** in green, and the chant in white / green / white / red.

| Time | Script text on screen | Picture |
|---|---|---|
| 0.03–2.59 | في نادي بالأردن / مش طالع من مدينة… | Al-Wehdat camp skyline, push-in + 2.5D parallax |
| 3.25–4.34 | طالع من / **مخيّم.** | Talking head |
| 4.34–5.97 | وبعد أكثر من 50 سنة، | UNRWA 1970 camp photo (print) + timeline/counter |
| 5.97–7.44 | هالمخيّم طلّع | Fans with green flags, colour bleeds in |
| 7.44–10.02 | **أول ألتراس** / بتاريخ الأردن كله. | Red flares |
| 10.10–12.97 | سنة **1956** / تأسس "مركز شباب الوحدات" | 3D timeline rewind, 1956 slam at 10.55 |
| 12.97–15.15 | جوّا مخيّم الوحدات / بعمّان. | Animated map of the camp |
| 15.15–17.88 | نادي صغير، / ملعب ترابي، | Talking head |
| 17.88–20.97 | وشباب كانوا يلعبوا / عشان يحسّوا إنهم موجودين. | 1970 camp photo, 2.5D drift |
| 20.97–22.42 | بس السر الحقيقي | Talking head |
| 22.42–23.74 | ما كان باللاعبين… | 1970 photo, then dissolve into the stands (B&W) |
| 23.76–25.60 | كان / **بالمدرجات.** (24.02) | Colour floods the packed green & red stands |
| 24.75–26.92 | الجمهور كبر مع النادي، | Stands |
| 26.92–28.74 | وصار يهتف / هتاف واحد | Green tifo |
| 28.74–30.56 | ما بتغيّر لليوم: | Talking head |
| 30.56–33.00 | "الله، وحدات، / القدس عربية" (30.56 / 30.95 / 31.82 / 32.37) | Red smoke |
| 33.00–35.98 | النادي صار رمز / لهوية كاملة، | Al-Wehdat player 2018 |
| 35.98–37.24 | مش بس فريق كورة. | Whole stadium |
| 37.24–40.51 | بس كيف تحوّل هالجمهور / **لألتراس منظّم؟** | Organised tifo |
| 40.51–44.60 | تابعني، / الجزء الثاني جاي. | Talking head, then blurred tifo, fade |

Photo and music credits are **not** shown on screen (no extra words). They go in the post caption: see `CREDITS_caption.txt`.

## How your footage was treated
- Your talking-head shots are **cut in exactly as recorded**: same framing, no crop, no zoom, no blur, no background change, no retouching. Frames go to the encoder unchanged.
- The only conversion is **HDR→SDR**. The iPhone file is HLG/Dolby Vision 10-bit, and an SDR Reel cannot carry HDR, so it was converted with a Hable tone curve to keep skin tones and the room looking natural.
- Text on your shots sits only on the hoodie area (y ≈ 1150–1400 px), below your face (face ≈ 530–960 px).
- All text stays inside Instagram's safe zone (x 90–990, y 300–1490).

## Audio chain
Voice: high-pass 75 Hz → light spectral denoise (the recording was already clean, -93 dB between phrases) → -2.5 dB at 220 Hz (mud) → +2.5 dB at 3.2 kHz (clarity) → +1.5 dB air → de-esser → 3:1 compressor → limiter.
Mix: music, effects and crowd are ducked automatically under the voice (up to -11 dB on music). The voice sits on top: at least 8 dB over the bed on nearly every spoken half-second, except brief accent hits on the key words.
Master: two-pass loudness normalisation to -14 LUFS integrated, -1.5 dBTP.

## Final ffmpeg master/mux
```bash
ffmpeg -i 04_audio/mix_premaster.wav -af loudnorm=I=-14:TP=-1.5:LRA=9:<measured values>:linear=true 04_audio/mix_master.wav
ffmpeg -i 07_exports/_picture_v3.mp4 -i 04_audio/mix_master.wav -map 0:v -map 1:a -c:v libx264 -preset slow -crf 16 \
  -profile:v high -pix_fmt yuv420p -c:a aac -b:a 320k -movflags +faststart 07_exports/AlWehdat_Part1_Origin_Reel.mp4
```
