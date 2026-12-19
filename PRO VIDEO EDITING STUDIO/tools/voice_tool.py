#!/usr/bin/env python3
"""Voice utilities: scratch TTS narration, word-level transcription (caption sync), voice clean-up.

  # 1) word-timed transcript for captions & cut planning (faster-whisper, runs offline after first model download)
  python3 tools/voice_tool.py transcribe 01_PROJECTS/x/02_audio/voice/vo.wav --lang ar
      -> vo.words.json  (for project.json "captions": {"words": ...})  +  vo.srt
  # 2) scratch / temp narration to time an edit before the real VO is recorded (piper TTS)
  python3 tools/voice_tool.py tts "النص هنا" out.wav --voice ar      (or --voice en)
  # 3) apply an audio preset to a voice file (12_PRESETS/audio/audio_presets.json) + loudness
  python3 tools/voice_tool.py clean in.wav out.wav --preset deep_documentary_voice
  # 4) remove long pauses from a narration (keeps natural breathing gaps)
  python3 tools/voice_tool.py tighten in.wav out.wav --max-gap 0.45

NOTE: the bundled piper voices are for SCRATCH / TIMING only. Their training-data licences are not clearly
commercial (see 13_PLUGINS/README.md). Publish with your own recorded voice or a properly licensed voice.
"""
import argparse, json, re, subprocess, sys, wave
from pathlib import Path

STUDIO = Path(__file__).resolve().parent.parent
MODELS = STUDIO / "13_PLUGINS" / "voice_models"
VOICES = {"ar": "ar_JO-kareem-medium", "en": "en_US-ryan-high"}
PIPER_BASE = "https://huggingface.co/rhasspy/piper-voices/resolve/main"
PIPER_PATHS = {"ar_JO-kareem-medium": "ar/ar_JO/kareem/medium", "en_US-ryan-high": "en/en_US/ryan/high"}

def read_text_or_literal(s):
    """argument may be a path to a text file or the text itself"""
    try:
        if len(s) < 512 and "\n" not in s and Path(s).is_file():
            return Path(s).read_text(encoding="utf-8")
    except OSError:
        pass
    return s



def ensure_voice(name):
    m = MODELS / f"{name}.onnx"
    if not m.exists():
        import urllib.request
        MODELS.mkdir(parents=True, exist_ok=True)
        for ext in ("onnx", "onnx.json"):
            url = f"{PIPER_BASE}/{PIPER_PATHS[name]}/{name}.{ext}"
            print("downloading", url); urllib.request.urlretrieve(url, MODELS / f"{name}.{ext}")
    return m


def tts(text, out, voice="ar", length_scale=1.0):
    from piper import PiperVoice
    from piper.config import SynthesisConfig
    name = VOICES.get(voice, voice)
    v = PiperVoice.load(str(ensure_voice(name)))
    cfg = SynthesisConfig(length_scale=length_scale)
    tmp = Path(out).with_suffix(".raw.wav")
    with wave.open(str(tmp), "wb") as wf:
        v.synthesize_wav(text, wf, syn_config=cfg)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(tmp), "-ar", "48000", "-ac", "1", "-c:a", "pcm_s24le", str(out)], check=True)
    tmp.unlink()
    print("wrote", out)


def transcribe(path, lang=None, model="small", script=None):
    from faster_whisper import WhisperModel
    m = WhisperModel(model, device="cpu", compute_type="int8", download_root=str(STUDIO / "13_PLUGINS" / "whisper_models"))
    import numpy as np  # decode with ffmpeg (robust to any container; avoids PyAV version issues)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    audio = np.frombuffer(raw, np.float32)
    segs, info = m.transcribe(audio, language=lang, word_timestamps=True, vad_filter=True)
    words, srt = [], []
    for i, s in enumerate(segs, 1):
        for w in s.words or []:
            words.append([w.word.strip(), round(w.start, 3), round(w.end, 3)])
        f = lambda t: f"{int(t//3600):02d}:{int(t%3600//60):02d}:{int(t%60):02d},{int(t*1000%1000):03d}"
        srt.append(f"{i}\n{f(s.start)} --> {f(s.end)}\n{s.text.strip()}\n")
    p = Path(path)
    if script:
        txt = read_text_or_literal(script)
        words = align_script(txt, words)
        print("aligned to script:", len(words), "words")
    p.with_suffix(".words.json").write_text(json.dumps(words, ensure_ascii=False), encoding="utf-8")
    p.with_suffix(".srt").write_text("\n".join(srt), encoding="utf-8")
    print(f"language={info.language} ({info.language_probability:.2f}); {len(words)} words -> {p.with_suffix('.words.json').name}, {p.with_suffix('.srt').name}")
    return words


AR_NORM = str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ى": "ي", "ة": "ه", "ؤ": "و", "ئ": "ي", "ـ": None})


def _norm(w):
    w = re.sub(r"[\u064B-\u0652\u0670]", "", w)  # strip harakat
    return re.sub(r"[^\w]", "", w.translate(AR_NORM).lower())


def align_script(script, words):
    """Put the SCRIPT's exact words on the recogniser's timings (character-level alignment)."""
    import difflib
    sw = script.split()
    a_chars, a_idx = [], []
    for i, w in enumerate(sw):
        for ch in _norm(w): a_chars.append(ch); a_idx.append(i)
    b_chars, b_idx = [], []
    for j, (w, *_t) in enumerate(words):
        for ch in _norm(w): b_chars.append(ch); b_idx.append(j)
    sm = difflib.SequenceMatcher(None, a_chars, b_chars, autojunk=False)
    hit = {}
    for blk in sm.get_matching_blocks():
        for k in range(blk.size):
            hit.setdefault(a_idx[blk.a + k], set()).add(b_idx[blk.b + k])
    out = []
    for i, w in enumerate(sw):
        if i in hit:
            js = sorted(hit[i]); out.append([w, words[js[0]][1], words[js[-1]][2]])
        else:
            out.append([w, None, None])
    # interpolate unmatched words between neighbours
    for i, o in enumerate(out):
        if o[1] is None:
            prev = next((out[k][2] for k in range(i - 1, -1, -1) if out[k][2] is not None), 0.0)
            nxt = next((out[k][1] for k in range(i + 1, len(out)) if out[k][1] is not None), prev + 0.4)
            o[1], o[2] = prev, max(prev + 0.05, nxt)
    for i in range(len(out) - 1):  # no overlaps
        out[i][2] = min(out[i][2], out[i + 1][1]) if out[i + 1][1] > out[i][1] else out[i][2]
    return out


def clean(inp, out, preset="voice_over_clean", lufs=-16):
    P = json.load(open(STUDIO / "12_PRESETS/audio/audio_presets.json", encoding="utf-8"))
    chain = P[preset]["chain"]
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(inp), "-af", f"{chain},loudnorm=I={lufs}:TP=-1.5:LRA=11",
                    "-ar", "48000", "-c:a", "pcm_s24le", str(out)], check=True)
    print("wrote", out)


def tighten(inp, out, max_gap=0.45, thresh="-40dB"):
    """shorten pauses longer than max_gap to max_gap (keeps rhythm natural)."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(inp), "-af", f"silencedetect=n={thresh}:d={max_gap}", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", r)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", r)]
    keep, cur = [], 0.0
    for s, e in zip(starts, ends):
        keep.append((cur, s + max_gap / 2)); cur = e - max_gap / 2
    keep.append((cur, None))
    parts = "".join(f"between(t,{a:.3f},{b:.3f})+" if b else f"gte(t,{a:.3f})+" for a, b in keep).rstrip("+")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(inp), "-af", f"aselect='{parts}',asetpts=N/SR/TB",
                    "-c:a", "pcm_s24le", str(out)], check=True)
    print(f"removed {len(starts)} long pauses -> {out}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    t = sp.add_parser("tts"); t.add_argument("text"); t.add_argument("out"); t.add_argument("--voice", default="ar"); t.add_argument("--speed", type=float, default=1.0)
    tr = sp.add_parser("transcribe"); tr.add_argument("audio"); tr.add_argument("--lang"); tr.add_argument("--model", default="small"); tr.add_argument("--script", help="script text or .txt: use its exact spelling")
    c = sp.add_parser("clean"); c.add_argument("inp"); c.add_argument("out"); c.add_argument("--preset", default="voice_over_clean"); c.add_argument("--lufs", type=float, default=-16)
    g = sp.add_parser("tighten"); g.add_argument("inp"); g.add_argument("out"); g.add_argument("--max-gap", type=float, default=0.45)
    a = ap.parse_args()
    if a.cmd == "tts":
        txt = read_text_or_literal(a.text)
        tts(txt, a.out, a.voice, 1 / a.speed)
    elif a.cmd == "transcribe": transcribe(a.audio, a.lang, a.model, a.script)
    elif a.cmd == "clean": clean(a.inp, a.out, a.preset, a.lufs)
    else: tighten(a.inp, a.out, a.max_gap)
