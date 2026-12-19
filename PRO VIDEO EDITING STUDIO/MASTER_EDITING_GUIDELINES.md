# MASTER EDITING GUIDELINES — PRO VIDEO EDITING STUDIO

The operating manual for every video produced in this studio (Instagram Reels, YouTube Shorts, YouTube long-form, documentary, sports, history, crime, mystery, biographies). Claude reads this file (via `CLAUDE.md`) at the start of every project. Update it when a project teaches something new (section 13).

---

## 0. Workflow (every project, in this order)
| step | what | tool / skill |
|---|---|---|
| 1 | Understand the story: type, audience, platform, length, tone, the ONE question | Skill 01 |
| 2 | Pick template + skills (table §2) | `tools/new_project.py list` |
| 3 | Research facts (2 sources each) & collect real material with licences | Skill 08, `tools/commons_fetch.py`, `tools/openverse_fetch.py` |
| 4 | Write the script (one idea per sentence) → `00_brief/script.txt` | Skill 01, 11 |
| 5 | Create project (+ scratch VO, aligned captions, auto-timing) | `new_project.py create <tpl> "<name>" --script ... --tts ar --auto-time` |
| 6 | Replace slates with real assets, set focus / motion / look / fit per shot | Skill 03, 07, 09 |
| 7 | Graphics: titles, dates, places, names, stats, maps, labels | Skill 06, `tools/mograph.py` |
| 8 | Sound design + music choice + mix | Skill 04, 05 |
| 9 | Preview render (540p) → review → fix | `studio.py render <p> --preview` |
| 10 | Final render + automatic QC → manual QC | `studio.py render <p>`, Skill 12 |
| 11 | Deliver: export, description credits, backup | `tools/backup_project.sh <p>` |
| 12 | Lessons learned → this file / skills | §13 |

If the user supplies their own narration, use it (`--voice file.wav`); the bundled TTS voices are only for **scratch timing**.

## 1. Studio map
| folder | contents |
|---|---|
| `01_PROJECTS/` | one folder per video: `00_brief 01_assets 02_audio 03_graphics 04_render 05_exports project.json SOURCES.csv`; `_research_cache/` = downloaded material not yet assigned |
| `02_VIDEO_ASSETS/` | reusable b-roll & archive footage, test patterns |
| `03_PHOTO_ARCHIVE/` | reusable photos by theme (history, sports, people, places, maps, flags, documents) |
| `04_SOUND_EFFECTS/` | 6 categories × sub-folders; `STUDIO_*` = original CC0 (synth), `FS_*` Freesound, `WC_*` Wikimedia — see `04_SOUND_EFFECTS/README.md` |
| `05_MUSIC_LIBRARY/` | by mood; `MUSIC_CATALOG.md` rates energy/tension/tempo/story/build |
| `06_FONTS/` | 15 Arabic + 11 English OFL families, `FONT_GUIDE.md` (roles + 8 pairings) |
| `07_TRANSITIONS/` | transition catalogue (`README.md`) + preview clips |
| `08_OVERLAYS/` | light leaks, grain, dust, particles, VHS, glitch, flashes, film burn, flares, rays, smoke, vignettes, frames |
| `09_COLOR_GRADING/` | 13 tested `.cube` LUTs + contact sheet |
| `10_MOTION_GRAPHICS/` | 14 parametric templates (JSON) + previews; engine = `tools/mograph.py` |
| `11_TEMPLATES/` | 8 project templates (`project.json` skeletons with every track) |
| `12_PRESETS/` | `audio/audio_presets.json`, `export/export_presets.json` |
| `13_PLUGINS/` | installed tools, voice / whisper models, NLE notes |
| `14_EDITING_SKILLS/` | the 12 skills (also exposed to Claude Code as `.claude/skills`) |
| `15_EXPORTS/` | delivered masters + `_backups/` |
| `16_BRAND_ASSETS/` | channel identity: `brand.json`, logo, colours, intro/outro |
| `17_LICENSES_AND_SOURCES/` | `SOURCES_LEDGER.csv` (every downloaded file), licence notes |
| `tools/` | all executable tools (below) |

## 2. Choosing the style & skill
| story type | template | LUT | music folder | voice preset | key skills |
|---|---|---|---|---|---|
| general cinematic reel | 01_cinematic_reel_9x16 | 01_Cinematic_Teal_Orange | historical_epic / sports | cinematic_voice | 01 02 05 11 |
| history | 02_historical_documentary_reel | 04_Warm_Historical / 12_Archive_Sepia | historical_epic_orchestral | deep_documentary_voice | 01 03 08 |
| football / sport | 03_football_story_reel | 07_Sports_Cinematic | sports_motivation | sports_commentary | 09 05 11 |
| mystery / unexplained | 04_mystery_story_reel | 03_Moody_Blue | dark_mystery_suspense | suspense_narration | 01 05 11 |
| crime | 05_crime_documentary_reel | 13_Crime_Thriller_Green / 02_Dark_Documentary | tension_building | deep_documentary_voice | 03 08 05 |
| YouTube documentary | 06_youtube_documentary_16x9 | 10_Film_Emulation | any (chapters) | deep_documentary_voice | 10 03 11 |
| narration over images | 07_voice_over_storytelling | 08_Natural_Skin_Tones | emotional_piano | voice_over_clean | 01 06 |
| talking head | 08_talking_head_broll | 08_Natural_Skin_Tones | ambient_background | podcast_voice | 10 04 |
| famous person biography | 01 or 02 + lower thirds + timeline | 10_Film_Emulation | emotional / epic | deep_documentary_voice | 01 03 06 |

## 3. Editing rules (all projects)
1. **Hook ≤ 3 s**: image + text + sound together; no logos, no slow fade-ins (Skills 02 and 11).
2. **Every still moves** (Ken Burns), and every shot ≤ 3.5 s in reels and ≤ 7 s in documentary, unless it is intentional.
3. **Cut on the word or the beat**, never mid-word. `--auto-time` cuts on sentence starts, so fine-tune from there.
4. **One idea per shot**; remove anything repeated.
5. **Archive vs reconstruction is always labelled**; facts on screen are sourced.
6. **Consistency**: 2–3 transition types, 2 fonts, 2 accent colours, 1 LUT family per video.
7. **Restraint**: one hero effect per ~10 s; grain and vignette can be constant.
8. **End** on payoff, an open question, a loop or a CTA. A CTA never appears in the first 10 s.

## 4. Sound-effects usage
- Featured SFX roughly every 1.5–2 s in reels; voice > SFX > music > ambience.
- Whoosh peak on the cut (start 0.25–0.45 s before); riser ends on the impact; impact on frame 1 of the reveal.
- Ambience changes with location; silence 0.3–1 s before the key line.
- Typical gains: impact −3…−6 dB, whoosh −9…−12, ambience −20…−26, music bed −14…−16 (ducked).
- Full guide: Skill 05 and `04_SOUND_EFFECTS/README.md`.

## 5. Font selection
Use the role table in `06_FONTS/FONT_GUIDE.md`; in project JSON give `role` (`shock, headline, cinematic, body, caption, label, numbers, historic`) and the engine picks the Arabic or English font automatically. Arabic must be rendered by the studio engine or an Arabic-capable NLE (see the font guide). Pairings 1–8 are pre-tested.

## 6. Archive research
Skill 08. Commons first (licence parsed automatically, NC/ND rejected), then Openverse. Requests are sequential, the tools back off politely on HTTP 429, and they never bypass protection. Every file goes into `17_LICENSES_AND_SOURCES/SOURCES_LEDGER.csv` and the project's `SOURCES.csv`. Verify every date, name and number with two sources.

## 7. Voice cleaning rules
Chain: high-pass → `afftdn` noise reduction → EQ (−mud 250–400 Hz, +presence 2.5–4 kHz, +air) → de-esser → compressor 3–5:1 → limiter. The presets are in `12_PRESETS/audio/audio_presets.json`. Music is ducked by sidechain and the final mix gets 2-pass loudnorm at **−14 LUFS and −1.5 dBTP** (QC passes ≤ −1 dBTP). Record at 48 kHz/24-bit with 5 s of room tone.

## 8. Sync rules
- Captions come from `voice_tool.py transcribe vo.wav --lang ar --script script.txt`, which puts the script's exact spelling on the recogniser's timings.
- `captions.offset` = the voice `start` in the timeline (default 0.3 s).
- Graphics start on the spoken word (look up the word time in `vo.words.json`, then add the offset).
- SFX: whooshes lead the cut and impacts sit on it. Music downbeats come from the bpm in the file name (beat = 60/bpm).
- Tolerance: ±2 frames (±0.066 s at 30 fps).

## 9. Colour
Correct first (exposure, white balance via `style.adjust`, e.g. `"eq=contrast=1.05:saturation=1.05"`), then apply the look LUT at 60–80 % (`lut_mix`). Per-clip `look` options (`archive`, `archive_bw`, `sepia`, `flashback`, `night_vision`, `cctv`) separate time periods. Never apply the same strong LUT blindly to everything, and check skin tones on the contact sheet.

## 10. Export settings
| preset | spec |
|---|---|
| `instagram_reels` | 1080×1920 30 fps H.264 High 4.2, 16 Mbps (max 20), AAC 320k 48 kHz, BT.709, faststart |
| `youtube_shorts` | 1080×1920 H.264 CRF 16 |
| `youtube_1080p_h264` | 1920×1080 H.264 CRF 16, AAC 384k |
| `youtube_1080p_h265` | 1920×1080 H.265 CRF 19 (`hvc1` tag) |
| `youtube_4k_h264` | 3840×2160 (only with 4K sources) |
| `master_prores` | ProRes 422 HQ 10-bit + PCM 24-bit, for archiving and re-edits |
| `review_proxy` | 540p, small file for phone review |
Set them in `project.json` → `"export": [...]`. QC runs automatically after each export.

## 11. Backups & organisation
- Project naming: `YYYY-MM-DD_slug`. Never rename assets after they are referenced in `project.json`.
- `04_render/` is cache (safe to delete). Keep `project.json`, `00_brief`, `01_assets`, `02_audio`, `05_exports`.
- After delivery: `tools/backup_project.sh 01_PROJECTS/<p>` → `15_EXPORTS/_backups/<p>_<date>.tar.gz` and copies exports to `15_EXPORTS/<p>/`.
- Large binaries (models, render cache, finished videos) are git-ignored; the studio's tools and libraries are versioned in git.

## 12. Tool reference
```bash
python3 tools/new_project.py list | create <tpl> "<name>" [--script f] [--tts ar|en] [--voice f] [--auto-time] | retime <p>
python3 tools/studio.py check <p> | render <p> [--preview] [--only audio|video]
python3 tools/mograph.py list | preview <template> out.mp4 --text ".." | render spec.json out.mov
python3 tools/voice_tool.py tts "<text>" out.wav --voice ar | transcribe vo.wav --lang ar --script s.txt | clean in out --preset X | tighten in out
python3 tools/commons_fetch.py "<query>" <dest> -n N --type image|audio|video [--width 1920] [--dry]
python3 tools/openverse_fetch.py audio|image "<query>" <dest> -n N [--source freesound]
python3 tools/qc.py <video> [--preset instagram_reels]
python3 tools/sfx_synth.py [--only name]        # rebuild/extend studio SFX
python3 tools/music_synth.py [--only name]      # rebuild/extend studio music beds
python3 tools/overlay_generator.py [--landscape]
python3 tools/lut_generator.py                   # rebuild/extend LUTs
tools/fetch_library.sh                           # (re)download the open-licence SFX/music list (tools/library_sources.tsv)
tools/backup_project.sh <p>
```

## 13. Lessons learned (append after each project)
- 2026-12-19 (studio build): Variable-font file names containing `[` `]` break ffmpeg filter strings, so fonts were renamed `*-Variable.ttf`.
- 2026-12-19: Wikimedia throttles bursts (HTTP 429) on both `Special:FilePath` and `upload.wikimedia.org`. Use sequential requests, standard thumbnail widths only (250/330/500/960/1280/1920/3840), and 20–60 s between files when fetching in bulk.
- 2026-12-19: The AAC encode adds about 0.5 dB of true peak, so the mix is limited to −1.5 dBTP.
- 2026-12-19: The recogniser misspells Arabic names and numbers, so always transcribe with `--script` for caption spelling.
- 2026-12-19: Auto-timing must cut on full sentences (`. ! ? ؟`), not commas.
