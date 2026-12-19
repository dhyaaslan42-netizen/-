---
name: audio-engineering
description: Clean, shape and mix voice, music and effects to broadcast quality — noise reduction, EQ, compression, de-essing, loudness normalization (-14 LUFS), music ducking. Use for every project's audio, and whenever narration sounds noisy, thin, harsh or buried.
---

# Skill 04 — Audio Engineering  (هندسة الصوت)

## Golden rule
**The voice is always the clearest, front-most element.** Music sits 8–12 dB under the voice; effects never mask words.

## Signal chain (order matters) — implemented in `12_PRESETS/audio/audio_presets.json`
1. **High-pass** 65–100 Hz (removes rumble, handling noise).
2. **Noise reduction** `afftdn` (nr 8–14 dB). More = robotic; if noise is heavy record again or use `arnndn` model.
3. **Corrective EQ**: cut mud 250–400 Hz (−2…−3 dB), boost presence 2.5–4 kHz (+2…+4 dB), air 9–10 kHz shelf (+1…+2 dB).
4. **De-esser** (sibilance 5–8 kHz) — especially important for Arabic «س ش ص».
5. **Compression** ratio 3–5:1, threshold −18…−24 dB, attack 2–10 ms, release 60–150 ms, makeup 3–5 dB.
6. **Limiter** at −1 dBFS.
7. **Loudness** 2-pass `loudnorm` to target (Reels/YouTube **−14 LUFS integrated, −1 dBTP**; podcast −16).

## Presets
| preset | use |
|---|---|
| `voice_over_clean` | default narration |
| `deep_documentary_voice` | history / crime documentary |
| `cinematic_voice` | trailer-style hooks |
| `sports_commentary` | energetic, over crowd beds |
| `suspense_narration` | mystery, intimate & dark |
| `podcast_voice` | talking head |

## Ducking
`studio.py` builds a voice bus and sidechain-compresses the music with it
(`sidechaincompress threshold 0.025 ratio 10 attack 15 ms release 450 ms`). Bed gain −16 dB under voice, −8 dB in music-only parts.
Pull the music *up* in gaps longer than ~2 s (separate music entries or higher `gain_db` in those sections).

## Commands
```bash
python3 tools/voice_tool.py clean raw.wav vo.wav --preset deep_documentary_voice   # standalone clean + -16 LUFS
python3 tools/voice_tool.py tighten vo.wav vo_tight.wav --max-gap 0.45              # remove dead air
python3 tools/studio.py render <project> --only audio                               # mix only -> 04_render/mix_final.wav
python3 tools/qc.py <export.mp4>                                                    # loudness / peaks / silences
```

## Recording advice (tell the user)
Quiet small room with soft furnishings, mic 10–15 cm off-axis, peaks around −12 dBFS, 48 kHz/24-bit WAV, record 5 s of room tone.

## Checklist
- [ ] no hum/hiss audible in pauses · [ ] no harsh S · [ ] voice intelligible on phone speaker
- [ ] music never competes with words · [ ] −14 LUFS ±1, TP ≤ −1 dBTP (QC) · [ ] no clipping
