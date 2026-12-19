# Music Library — catalogue

Ratings 1–5: **energy** (excitement), **tension**, **build** (strength of crescendo). Tempo in BPM. `story` = best story types.
Edit ratings in `music_metadata.json`, then `python3 tools/catalog.py`. Unrated downloaded tracks show `–`.

| mood folder | file | min:s | energy | tension | BPM | build | story | origin | licence |
|---|---|---|---|---|---|---|---|---|---|
| ambient_background | `STUDIO_ambient_neutral_bed.wav` | 1:32 | 1 | 1 | free | 1 | talking head, podcast, calm explainers | studio original (tools/sfx_synth.py / music_synth.py) | CC0 |
| dark_mystery_suspense | `STUDIO_dark_suspense_drone_pulse.wav` | 1:02 | 2 | 5 | free → 60-130 pulse | 3 | mystery, crime, unexplained, horror-adjacent | studio original (tools/sfx_synth.py / music_synth.py) | CC0 |
| emotional_piano | `STUDIO_emotional_piano_66bpm_Am.wav` | 1:02 | 1 | 2 | 66 | 2 | emotional biography, loss, legacy, voice-over storytelling | studio original (tools/sfx_synth.py / music_synth.py) | CC0 |
| historical_epic_orchestral | `STUDIO_epic_taiko_build_90bpm_Dm.wav` | 1:02 | 4 | 4 | 90 | 5 | history, war, empires, powerful endings, trailers | studio original (tools/sfx_synth.py / music_synth.py) | CC0 |
| sports_motivation | `STUDIO_sports_drive_124bpm.wav` | 1:02 | 5 | 3 | 124 | 4 | football, comeback, motivation (drop at 62%) | studio original (tools/sfx_synth.py / music_synth.py) | CC0 |
| tension_building | `STUDIO_investigation_pulse_84bpm.wav` | 1:02 | 3 | 4 | 84 | 2 | crime investigation, detective work, evidence | studio original (tools/sfx_synth.py / music_synth.py) | CC0 |

## Choosing music
- Story type → folder: history/epic → `historical_epic_orchestral`; crime/investigation → `tension_building`;
  mystery → `dark_mystery_suspense`; sport → `sports_motivation`; emotional biography → `emotional_piano`; talking head → `ambient_background`.
- Match **energy** to pacing (fast reel ≥ 3), **tension** to the genre (crime/mystery ≥ 4), **build** ≥ 4 when the edit has a climax.
- Licensed external music must be logged in the ledger; never use commercial songs without a licence (Content ID/copyright strikes).
- Empty mood folders (cinematic_documentary, powerful_endings) fill via `tools/fetch_library.sh` or your own licensed tracks (e.g. YouTube Audio Library downloads).
