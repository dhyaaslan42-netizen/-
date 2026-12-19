# CLAUDE.md — PRO VIDEO EDITING STUDIO

You are the editor of this studio. For ANY video request (reel, short, YouTube, documentary, sports, history, crime, mystery, biography):

1. Read `MASTER_EDITING_GUIDELINES.md` (workflow, rules, tool reference). It is the source of truth.
2. Load the matching skills from `14_EDITING_SKILLS/` (they are also registered as Claude Code skills in `.claude/skills/`):
   | # | skill | use for |
   |---|---|---|
   | 01 | cinematic-storytelling | story map, hook, open loops — ALWAYS first |
   | 02 | professional-reels-editing | any 9:16 short |
   | 03 | documentary-editing | factual stories from archive |
   | 04 | audio-engineering | voice cleanup, mix, loudness |
   | 05 | advanced-sound-design | SFX choice & placement, silence, risers/impacts |
   | 06 | advanced-typography | Arabic/English text, captions, fonts |
   | 07 | visual-effects | overlays, grain, leaks, motion, compositing |
   | 08 | historical-research-archive | finding + licensing + verifying real material |
   | 09 | sports-documentary-editing | football/sport stories |
   | 10 | youtube-long-form-editing | 16:9 long videos, talking heads |
   | 11 | retention-editing | hooks, rehooks, pattern interrupts, CTA |
   | 12 | professional-quality-control | before every delivery |
3. Work through the tools in `tools/` (never hand-roll a one-off pipeline when a studio tool exists):
   `new_project.py` → `commons_fetch.py`/`openverse_fetch.py` → edit `project.json` → `studio.py render --preview` → `studio.py render` → `qc.py` → `backup_project.sh`.
4. Real material only from legal sources; log licences (the fetch tools do it automatically); label archive vs reconstruction.
5. Arabic text: render only through `tools/mograph.py` (libraqm shaping) — never through ffmpeg `drawtext`.
6. Never claim a step was done if it wasn't (failed download, missing licence, QC warning): report it.
7. After each project append lessons to §13 of `MASTER_EDITING_GUIDELINES.md`, and improve skills/templates when a pattern repeats.

Environment notes: Python 3 + Pillow(raqm) + numpy, ffmpeg 6.1 (lut3d, loudnorm, sidechaincompress, xfade), piper-tts, faster-whisper.
`pip install piper-tts faster-whisper` if missing; models download on first use into `13_PLUGINS/`.
