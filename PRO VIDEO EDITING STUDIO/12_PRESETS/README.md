# Presets

- `audio/audio_presets.json`: voice chains (Voice Over Clean, Deep Documentary, Cinematic, Sports Commentary, Suspense Narration, Podcast), music ducking (sidechain), SFX bus and loudness targets. Used by `studio.py` (voice `preset`) and `voice_tool.py clean`.
- `export/export_presets.json`: Instagram Reels, YouTube Shorts, YouTube 1080p H.264/H.265, 4K, ProRes master, review proxy. Used by `studio.py` (`"export": [...]`).

The voice always stays in front: music bed −14…−16 dB and ducked 8–12 dB under speech. Final mix: 2-pass EBU R128 to −14 LUFS with a −1.5 dBTP limiter.
To use the same settings in an editing program: Premiere Essential Sound / Resolve Fairlight. Mirror the EQ/compressor values from the JSON; loudness −14 LUFS, true peak −1 dBTP.
