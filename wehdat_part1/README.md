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
| `06_project/` | **Editable project**: `src/render.py` (picture timeline), `src/fx.py` (effects and typography), `src/mix.py` (sound design, music, ducking), `narration_word_timestamps.json` |
| `07_exports/` | Final Reel + picture-only render |

## Re-rendering (the editable project)
```bash
cd 06_project/src
python3 render.py ../../07_exports/_picture.mp4          # picture (about 5 min)
python3 render.py /tmp/preview "3.9,23.85,30.5"            # stills at chosen times
python3 mix.py                                             # audio -> 04_audio/mix_premaster.wav
# master to -14 LUFS and mux: see the ffmpeg commands at the end of this file
```
Every shot, caption and sound effect is one line in `render.py` / `mix.py`, with its time in seconds. To change a word, colour, time or picture, edit that line and re-run.
Needs: Python 3, numpy, opencv-python-headless, Pillow (with raqm for Arabic), scipy, ffmpeg with zscale.

## Timeline (locked to the narration's word timestamps)
| Time | Narration | Picture | Text on screen | Sound |
|---|---|---|---|---|
| 0.00–2.56 | في نادي بالأردن مش طالع من مدينة | Al-Wehdat camp skyline and minaret (2013), fast push-in with 2.5D parallax (skyline layer separated from the sky) | مخيّم الوحدات · عمّان | deep impact, air whoosh, mysterious drone |
| 2.56–4.20 | طالع من مخيّم | **Talking head** | نادي طالع من / **مخيّم؟!** (slam exactly on "مخيّم" at 3.68) | impact |
| 4.20–5.86 | بعد أكثر من 50 سنة | UNRWA 1970 photo of Al-Wehdat camp as an archival print + animated RTL timeline (البداية → اليوم) | أكثر من 11…50 سنة | camera shutter, riser starts |
| 5.86–7.84 | المخيّم طلّع أول | Modern fans with green flags. Colour bleeds in from B&W (old vs. new contrast) | – | whoosh, real crowd sound from clip 3 |
| 7.84–10.00 | ألتراس بتاريخ الأردن كله | Red flares in the stands | **أول ألتراس** / بتاريخ الأردن؟! | riser lands on "ألتراس" + impact |
| 10.00–13.18 | سنة الستة وخمسين اتأسس مركز شباب الوحدات | 3D timeline rewind (2026→1962), then **1956** slams | تأسّس · **1956** · مركز شباب الوحدات | reversed whoosh, film clicks, trailer boom, oud note |
| 13.18–15.20 | جوّا مخيّم الوحدات بعمّان | Animated location map, zoom into the camp, glowing outline, pulse | مخيّم الوحدات – عمّان | whoosh, low pulse |
| 15.20–17.36 | نادي صغير وملعب ترابي | **Talking head** | نادي صغير · ملعب ترابي | nostalgic strings |
| 17.36–20.88 | وشباب كانوا يلعبوا… موجودين | 1970 camp photo, 2.5D ground-plane drift | عشان يحسّوا إنهم موجودين | film winding and shutter |
| 20.88–22.00 | بس السر الحقيقي | **Talking head** | – | build starts |
| 22.00–23.74 | ما كان باللاعبين… كان | **CENTERPIECE**: 1970 photo, full frame. At 23.30 it dissolves *through* into the stands in B&W, a double-exposure match | – | riser → **silence 23.45–23.74** |
| 23.74–26.46 | **بالمدرجات** … الجمهور كبر مع النادي | Colour floods out from the centre of the packed green & red stands (red flare), flash, shake | السر كان / **بالمدرجات!** | deep boom + hit + crowd roar, epic strings in |
| 26.46–28.44 | وصار بيهتف هتاف واحد | Green tifo | – | crowd |
| 28.44–29.92 | لليوم ما بتغيّر | **Talking head** | – | – |
| 29.92–32.82 | **الله، وحدات، القدس عربية** | Red smoke and flares | each word lands on the spoken word: 29.92 / 30.74 / 31.60 / 32.26 | 4 different low hits, crowd swell |
| 32.82–34.90 | والنادي صار رمز لهوية كاملة | Al-Wehdat player in green & red (2018) | رمز لهوية كاملة | shutter |
| 34.90–37.12 | مش بس فريق كرة قدم | Whole stadium: green/white banners, then red smoke | – | crowd |
| 37.12–40.10 | بس كيف تحوّل هالجمهور لألتراس منظّم | Organised tifo, slowly darkening | كيف بدأت حكاية / **الألتراس؟** | suspense music + riser |
| 40.10–42.64 | تابعني، الجزء الثاني جاي | **Talking head** | الجزء الثاني قريب... | riser rises |
| 42.64–44.60 | – | End card over the blurred tifo, fade out | كيف بدأت حكاية الألتراس؟ / الجزء الثاني قريب... | final hit, suspense tail |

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
ffmpeg -i 07_exports/_picture_v2.mp4 -i 04_audio/mix_master.wav -map 0:v -map 1:a -c:v libx264 -preset slow -crf 16 \
  -profile:v high -pix_fmt yuv420p -c:a aac -b:a 320k -movflags +faststart 07_exports/AlWehdat_Part1_Origin_Reel.mp4
```
