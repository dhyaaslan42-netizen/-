# The Somerton Man: Part 1 (Instagram Reel edit)

## Final video
`export/somerton_man_reel_final.mp4`

| Setting | Value |
|---|---|
| Resolution | 1080 × 1920 (same as the original, nothing stretched) |
| Frame rate | 30 fps (same as the original) |
| Duration | 41.5 s (original 43.3 s, with pauses tightened) |
| Video | H.264 High @ L4.2, CRF 16, preset slow, yuv420p, BT.709 tagged, faststart |
| Audio | AAC-LC 320 kb/s, 48 kHz stereo, −14.5 LUFS integrated, −1.4 dBTP |
| Encoding | One H.264 encode from the source (subtitles burned in the same pass) |
| Lip sync | Measured against the original at 5 points: 0.0–0.1 ms offset |

## What was done
- **Voice:** your original recording only, with no AI voice, cloning or resynthesis. The chain is high-pass at 80 Hz, a mild FFT denoise (`afftdn nr=8`), −2 dB at 250 Hz, +2 dB at 3.2 kHz, a light de-esser and gentle 2.8:1 compression. The ~28 ms delay this chain and the AAC encoder add was measured and taken back out.
- **Cuts:** 10 dead-air gaps were shortened to about 0.32 s. Every cut lands in silence and on a frame boundary. Dramatic pauses were kept: after "1948", "تمام شد … انتهى" and the closing question. A 0.57 s silent black beat was added after "بس استنى" to build suspense.
- **Face:** only a colour grade was applied (contrast, slight desaturation, warm-brown tone, vignette, film grain). Nothing reshapes or smooths the face. Punch-ins are 6–12 % at most and keep your face in frame.
- **Subtitles:** synced from Whisper large-v3 word timestamps (run locally; the audio never left the machine). The text follows your script's spelling. The ending follows what you actually said: "اكتبلي رأيك بالتعليقات … عشان تشوف الجزء الثاني". Font is Tajawal ExtraBold with key words in muted gold, placed inside the Reels safe area.
- **Music and sound effects:** all synthesized from scratch by `scripts/sfx.py` and `scripts/score.py`, so they are original and royalty-free. They include heartbeat, sub-boom, reverse swell, whoosh, paper, clock tick, radio static, wind and surf, drone, sparse A-minor piano and an unresolved closing tone. Music ducks under your voice, and the voice stays 11 dB or more above everything else.

## Archival images (all authentic, none generated)
| Used for | File | Source / licence |
|---|---|---|
| Death site, beach with police "X" | `h_death_site_beach.jpg` | SA Police, 1948 · Wikimedia Commons · PD-Australia |
| Tamám Shud slip | `h_tamam_shud_slip.jpg` (= Commons "Actual-tamam-shud.jpg") | SA Police · PD-Australia |
| The unknown man | `h_somerton_man_body.jpg` | SA Police, Dec 1948 · PD-Australia |
| Suitcase / clothing | `h_suitcase_detectives.jpg` | SA Police, Jan 1949 · PD-Australia |
| The code (back of the book) | `h_cipher_code.jpg` | SA Police · PD-Australia |
| King William Street, Adelaide (negative dated 9-8-48) | `adelaide/Adelaide_-_King_William_Street_GN14976.jpg` | State Library of South Australia, GN14976 · via Wikimedia Commons |
| Australia map | `assets/map/ne_50m_admin_0_countries.geojson` | Natural Earth · public domain |

Not used: `archival/_rejected/Tamám_Shud.jpg` has a website watermark and looks like a reproduction.
No authentic photo of the actual Rubáiyát copy is publicly available because the original was later lost. The book shot is therefore a typographic title card next to the real slip. It is not a fake book photo.
The other files in `assets/archival/` (burial, grave, fingerprints, laundry tag, death-mask bust, Adelaide station) are authentic public-domain/CC0 extras, kept for Part 2.

## Rebuild
```
python3 scripts/sfx.py && python3 scripts/score.py     # sound design + score
(cd work && python3 ../scripts/cut_voice.py && python3 ../scripts/mix.py)   # then loudness step, see log
python3 scripts/subs.py                                # Arabic ASS subtitles
scripts/build.sh                                       # render + encode
```
`scripts/timeline.py` is the edit decision list (cuts and time map). `project/` holds the subtitles (`subs.ass`), the final mix WAV, the enhanced voice WAV and the word timestamps.
