# Plugins, tools & models

## Installed and tested in this environment
| tool | version | purpose |
|---|---|---|
| ffmpeg / ffprobe | 6.1.1 | rendering, xfade, lut3d, loudnorm, sidechaincompress, afftdn, deesser |
| Python | 3.13 + numpy + Pillow 13 (libraqm 0.11, HarfBuzz, FriBiDi) | engine, Arabic text shaping |
| ImageMagick | 6 | contact sheets |
| piper-tts (pip) | latest | **scratch** narration (Arabic `ar_JO-kareem-medium`, English `en_US-ryan-high`) |
| faster-whisper (pip) | latest, model `small` int8 | word-level transcription, Arabic + English |

Models (downloaded on first use, git-ignored): `voice_models/*.onnx` (Hugging Face rhasspy/piper-voices), `whisper_models/` (Systran faster-whisper-small).
**TTS licence note**: the piper voice datasets don't carry clear commercial licences (the kareem dataset says "see URL"). Use TTS for timing and drafts only, and publish with a recorded or properly licensed voice.

## Recommended on your own computer (free, not installable here)
| software | why |
|---|---|
| DaVinci Resolve (free) | NLE + Fusion (tracking, masking, compositing) + Fairlight; reads all studio LUTs, overlays and alpha `.mov` graphics |
| CapCut desktop (free) | fast social edits, Arabic text, auto-captions |
| Audacity (free) | manual audio fixes |
| ffmpeg + Python 3.11+ | run the studio tools locally: `pip install pillow numpy piper-tts faster-whisper` (Pillow wheels include libraqm on most platforms; check `python3 -c "from PIL import features; print(features.check('raqm'))"`) |

No paid software or unknown plugins were installed. Ask the user before adding any.
