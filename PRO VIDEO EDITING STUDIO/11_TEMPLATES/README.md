# Project Templates

Created with `python3 tools/new_project.py create <template> "<name>" [--script s.txt --tts ar --auto-time]`.
Each template is a complete `project.json` with **every track**: video (archive / B-roll), graphics (text), captions, voice, music, SFX, overlays and colour grade. New projects start as a renderable animatic (numbered placeholder slates).

| template | format | length | structure |
|---|---|---|---|
| 01_cinematic_reel_9x16 | 9:16 | ~25 s | hook → setup → turn → climax → CTA |
| 02_historical_documentary_reel | 9:16 | ~25 s | date+place → map → person → document → moment → aftermath → legacy |
| 03_football_story_reel | 9:16 | ~21 s | claim → who → challenge → stats → rival → moment → legacy |
| 04_mystery_story_reel | 9:16 | ~20 s | question → setting → clue → witness → theory → open loop |
| 05_crime_documentary_reel | 9:16 | ~19 s | crime → where/when → suspect → evidence → investigation → status |
| 06_youtube_documentary_16x9 | 16:9 | ~46 s skeleton | cold open → title → chapters → conclusion → end screen |
| 07_voice_over_storytelling | 9:16 | ~24 s | one image per sentence, captions carry retention |
| 08_talking_head_broll | 9:16 | ~18 s | A-roll + B-roll cutaways + punch-ins |

## project.json schema (short)
```jsonc
{
  "meta":  {"title": "...", "format": "9x16|16x9|1x1|4x5", "fps": 30},
  "style": {"lut": "02_Dark_Documentary", "lut_mix": 0.7, "grain": 0.25, "vignette": "vignette_soft", "letterbox": 2.39, "adjust": "eq=..."},
  "video": [ // sequential shots = the archive/B-roll track
    {"src": "01_assets/photos/x.jpg", "dur": 4, "motion": "push_in_slow", "focus": [0.5,0.35], "zoom": [1,1.15],
     "fit": "cover|blur_fill", "look": "archive|archive_bw|sepia|flashback|night_vision|cctv",
     "transition": "crossfade", "tdur": 0.5, "accent": "flash"},
    {"src": "01_assets/video/clip.mp4", "type": "video", "dur": 3, "trim": [12.5, null], "speed": 0.5}
  ],
  "graphics": [{"template": "headline", "text": "...", "start": 0.1, "dur": 2.5}],      // text track
  "captions": {"enabled": true, "words_file": "02_audio/voice/vo.words.json", "offset": 0.3, "max_words": 3},
  "audio": {"target_lufs": -14,
            "voice": [{"src": "02_audio/voice/vo.wav", "start": 0.3, "preset": "deep_documentary_voice"}],
            "music": [{"src": "05_MUSIC_LIBRARY/...wav", "start": 0, "end": 30, "offset": 0, "gain_db": -15, "duck": true, "fade_in": 1, "fade_out": 2}],
            "sfx":   [{"src": "04_SOUND_EFFECTS/...wav", "start": 2.1, "gain_db": -8, "dur": 3, "reverse": false, "pitch": 1.0}]},
  "overlays": [{"file": "08_OVERLAYS/...mp4|png", "blend": "screen|overlay|soft_light|multiply|add|normal", "opacity": 0.5, "start": 0, "dur": 5}],
  "export": ["instagram_reels", "master_prores"]
}
```
Keys starting with `_` are notes. Regenerate the templates with `python3 tools/make_templates.py`.
