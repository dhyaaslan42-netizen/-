#!/usr/bin/env python3
"""Builds the 8 reusable project templates in 11_TEMPLATES/*.json.

Each template is a complete project.json whose shots point at placeholder slates
(01_assets/photos/shot_XX.jpg) that tools/new_project.py generates — so a brand-new project renders
immediately as an animatic; you then replace slates with real footage/photos one by one.
Every template contains ALL tracks: video (archive/b-roll), graphics (text), captions, voice,
music, sfx, overlays and the colour-grading layer (style.lut).
"""
import json
from pathlib import Path

STUDIO = Path(__file__).resolve().parent.parent
OUT = STUDIO / "11_TEMPLATES"
SFX = "04_SOUND_EFFECTS"
M = "05_MUSIC_LIBRARY"


def shot(i, dur, motion="push_in_slow", transition="crossfade", tdur=0.4, note="", look=None, fit="cover", accent=None):
    s = {"src": f"01_assets/photos/shot_{i:02d}.jpg", "dur": dur, "motion": motion, "transition": transition if i > 1 else "cut",
         "tdur": tdur, "fit": fit, "_replace_with": note}
    if look: s["look"] = look
    if accent: s["accent"] = accent
    return s


def starts(shots):
    t, out = 0.0, []
    for s in shots: out.append(round(t, 2)); t += s["dur"]
    return out, round(t, 2)


def sfx_on_cuts(shots, kinds):
    st, _ = starts(shots); cues = []
    for i, k in kinds.items():
        if i < len(st):
            src, gain, pre = k
            cues.append({"src": src, "start": round(max(0, st[i] - pre), 2), "gain_db": gain, "_at_shot": i + 1})
    return cues


W_MED = (f"{SFX}/02_transitions/whoosh/STUDIO_whoosh_medium.wav", -10, 0.45)
W_FAST = (f"{SFX}/02_transitions/whoosh/STUDIO_whoosh_fast.wav", -10, 0.25)
SWISH = (f"{SFX}/02_transitions/swish/STUDIO_swish_01.wav", -12, 0.15)
IMPACT = (f"{SFX}/01_cinematic/impacts/STUDIO_impact_cinematic_01.wav", -4, 0.0)
TIGHT = (f"{SFX}/01_cinematic/impacts/STUDIO_impact_cinematic_02_tight.wav", -6, 0.0)
BOOM = (f"{SFX}/01_cinematic/bass_hits/STUDIO_sub_boom_01.wav", -5, 0.0)
SHUTTER = (f"{SFX}/03_documentary/camera/STUDIO_camera_shutter.wav", -8, 0.05)
FLASHPOP = (f"{SFX}/03_documentary/camera/STUDIO_camera_flash_pop.wav", -9, 0.6)
GLITCH = (f"{SFX}/02_transitions/glitch/STUDIO_glitch_01.wav", -12, 0.1)
SUSP = (f"{SFX}/01_cinematic/suspense_hits/STUDIO_suspense_hit_01.wav", -5, 0.0)
BRAAM = (f"{SFX}/01_cinematic/trailer/STUDIO_braam_dark.wav", -6, 0.0)
REV = (f"{SFX}/02_transitions/reverse/STUDIO_whoosh_reverse.wav", -10, 1.3)


def base(title, fmt, lut, mix, grain, music, voice_preset, structure, shots, graphics, sfx, overlays=None, export=None, extra_style=None, notes=""):
    st, total = starts(shots)
    return {
        "_template": title, "_notes": notes, "_structure": structure,
        "meta": {"title": "CHANGE_ME", "format": fmt, "fps": 30},
        "style": {"lut": lut, "lut_mix": mix, "grain": grain, "vignette": "vignette_soft", **(extra_style or {})},
        "video": shots,
        "graphics": graphics,
        "captions": {"enabled": True, "words_file": "02_audio/voice/vo.words.json", "offset": 0.3, "max_words": 3 if fmt == "9x16" else 6,
                     "size": 74 if fmt == "9x16" else 56, "y": 0.72 if fmt == "9x16" else 0.86, "highlight": "#FFD400"},
        "audio": {"target_lufs": -14, "true_peak": -1.0,
                  "voice": [{"src": "02_audio/voice/vo.wav", "start": 0.3, "preset": voice_preset, "gain_db": 0}],
                  "music": [{"src": music, "start": 0, "end": total, "fade_in": 1.5, "fade_out": 2.5, "duck": True}],
                  "sfx": sfx},
        "overlays": overlays or [],
        "export": export or (["instagram_reels"] if fmt == "9x16" else ["youtube_1080p_h264"]),
        "_timeline_starts": st, "_total_seconds": total,
    }


T = {}

# 1 ---------------------------------------------------------------- Cinematic Instagram Reel
sh = [shot(1, 2.6, "push_in_fast", note="HOOK: the single most striking image", accent=None),
      shot(2, 3.0, "pan_left", "whip_left", 0.35, "context shot"),
      shot(3, 3.2, "push_in", "zoom_in", 0.4, "detail / reveal"),
      shot(4, 3.0, "pan_right", "crossfade", 0.5, "escalation"),
      shot(5, 3.2, "push_in_left", "flash", 0.3, "turning point", accent="flash"),
      shot(6, 3.0, "drift", "whip_right", 0.35, "consequence"),
      shot(7, 3.6, "push_in_slow", "dip_black", 0.6, "payoff / climax image"),
      shot(8, 3.0, "static", "crossfade", 0.6, "end card / loop back to hook")]
st, tot = starts(sh)
T["01_cinematic_reel_9x16"] = base(
    "Cinematic Instagram Reel 9:16", "9x16", "01_Cinematic_Teal_Orange", 0.7, 0.18,
    f"{M}/historical_epic_orchestral/STUDIO_epic_taiko_build_90bpm_Dm.wav", "cinematic_voice",
    ["0-2.6s HOOK: shock headline over strongest image + impact", "2.6-12s SETUP: 3 fast context shots, open loop question",
     "12-18s TURN: flash transition + rehook line", "18-22s CLIMAX: biggest reveal + braam", "22-24s END: answer / CTA / loop"],
    sh,
    [{"template": "headline", "text": "HOOK HEADLINE", "highlight": "KEY WORD", "start": 0.1, "dur": 2.4},
     {"template": "label", "text": "TRUE STORY", "start": 2.8, "dur": 2.5},
     {"template": "headline", "text": "BUT THEN…", "style": "slide", "size": 110, "start": st[4] + 0.1, "dur": 1.8, "y": 0.4},
     {"template": "cta", "buttons": ["FOLLOW", "SHARE", "SAVE"], "colors": ["#E50914", "#1D9BF0", "#F5B700"], "start": st[7] + 0.4, "dur": 2.4}],
    sfx_on_cuts(sh, {0: IMPACT, 1: W_FAST, 2: W_MED, 4: TIGHT, 5: W_FAST, 6: BRAAM}),
    [{"file": "08_OVERLAYS/light_leaks/light_leak_03_golden_hour_SCREEN.mp4", "blend": "screen", "opacity": 0.45, "start": st[3], "dur": 2.5}],
    notes="General cinematic reel. Captions on. Keep every shot <= 3.5s. Music peak aligned to shot 7.")

# 2 ---------------------------------------------------------------- Historical Documentary Reel
sh = [shot(1, 3.0, "push_in", note="HOOK: iconic archive photo of the event", look="archive", fit="blur_fill"),
      shot(2, 3.5, "pan_right", "dissolve", 0.8, "map of the region / era", fit="blur_fill"),
      shot(3, 3.5, "push_in_slow", "dip_black", 0.7, "portrait of the key figure", look="archive", fit="blur_fill"),
      shot(4, 3.5, "pan_left", "film_burn", 0.6, "document / letter / newspaper", look="archive", fit="blur_fill", accent="film_burn"),
      shot(5, 3.5, "push_in", "dissolve", 0.8, "the decisive moment", look="archive", fit="blur_fill"),
      shot(6, 3.5, "pull_out", "dip_black", 0.7, "aftermath", fit="blur_fill"),
      shot(7, 4.0, "push_in_slow", "dissolve", 1.0, "legacy today (modern photo)", fit="blur_fill")]
st, tot = starts(sh)
T["02_historical_documentary_reel"] = base(
    "Historical Documentary Reel", "9x16", "04_Warm_Historical", 0.8, 0.3,
    f"{M}/historical_epic_orchestral/STUDIO_epic_taiko_build_90bpm_Dm.wav", "deep_documentary_voice",
    ["HOOK date + place over archive image", "MAP: where", "WHO: name title", "EVIDENCE: newspaper / document",
     "MOMENT", "AFTERMATH", "LEGACY + final line"], sh,
    [{"template": "date", "text": "24 NOVEMBER 1971", "start": 0.3, "dur": 2.6, "y": 0.18},
     {"template": "label", "text": "ARCHIVE PHOTO", "start": 0.3, "dur": 2.5, "y": 0.06},
     {"template": "location", "text": "PLACE NAME", "sub": "00.00° N, 00.00° E", "start": st[1] + 0.4, "dur": 3.0, "y": 0.78},
     {"template": "lower_third", "text": "FULL NAME", "sub": "who they were", "start": st[2] + 0.5, "dur": 3.0},
     {"template": "newspaper", "masthead": "THE DAILY CHRONICLE", "date": "NOVEMBER 25, 1971", "headline": "NEWSPAPER HEADLINE", "start": st[3] + 0.2, "dur": 3.2},
     {"template": "timeline", "events": [["1969", "before"], ["1971", "event"], ["1980", "after"]], "start": st[5] + 0.3, "dur": 3.2, "y": 0.5}],
    sfx_on_cuts(sh, {0: BOOM, 1: (f"{SFX}/03_documentary/projector/STUDIO_film_projector_loop_10s.wav", -22, 0.0), 2: SHUTTER, 3: (f"{SFX}/03_documentary/typewriter/STUDIO_typewriter_6s.wav", -16, 0.0), 4: SUSP, 6: IMPACT}),
    [{"file": "08_OVERLAYS/dust_scratches/dust_scratches_old_film_SCREEN.mp4", "blend": "screen", "opacity": 0.5, "start": 0, "dur": tot}],
    notes="Archive look on period images, clean look on modern ones. Always label archive vs reconstruction.")

# 3 ---------------------------------------------------------------- Football Story Reel
sh = [shot(1, 2.4, "shake_in", note="HOOK: player/celebration moment"),
      shot(2, 2.8, "push_in_fast", "whip_left", 0.3, "stadium wide"),
      shot(3, 3.0, "pan_right", "whip_right", 0.3, "player portrait"),
      shot(4, 3.0, "push_in", "glitch", 0.3, "stat moment", accent="glitch"),
      shot(5, 3.0, "pan_left", "whip_left", 0.3, "rival / obstacle"),
      shot(6, 3.4, "push_in_fast", "flash", 0.25, "THE moment (goal / final)", accent="flash"),
      shot(7, 3.4, "pull_out", "dip_black", 0.5, "trophy / aftermath")]
st, tot = starts(sh)
T["03_football_story_reel"] = base(
    "Football Story Reel", "9x16", "07_Sports_Cinematic", 0.75, 0.12,
    f"{M}/sports_motivation/STUDIO_sports_drive_124bpm.wav", "sports_commentary",
    ["HOOK stat/claim + crowd roar", "WHO + stadium", "CHALLENGE", "STATS counter", "RIVAL", "THE MOMENT: flash + crowd explosion", "LEGACY + CTA"], sh,
    [{"template": "headline", "text": "HE DID THE IMPOSSIBLE", "highlight": "", "start": 0.1, "dur": 2.2, "accent": "#00D26A"},
     {"template": "lower_third", "text": "PLAYER NAME", "sub": "Club · Position", "start": st[2] + 0.3, "dur": 2.6, "accent": "#00D26A"},
     {"template": "stat", "value": 91, "label": "GOALS IN ONE YEAR", "start": st[3] + 0.2, "dur": 2.7, "accent": "#00D26A"},
     {"template": "cta", "buttons": ["FOLLOW FOR MORE"], "colors": ["#00D26A"], "start": st[6] + 0.8, "dur": 2.4}],
    sfx_on_cuts(sh, {0: (f"{SFX}/04_sports/tension/STUDIO_tension_pulse_96bpm.wav", -14, 0.0), 1: W_FAST, 2: W_FAST, 3: GLITCH, 4: W_FAST, 5: IMPACT}),
    [{"file": "08_OVERLAYS/flares_rays/anamorphic_flare_sweep_3s_SCREEN.mp4", "blend": "screen", "opacity": 0.6, "start": st[5], "dur": 3.0}],
    notes="Add 04_SOUND_EFFECTS/04_sports/crowd/* under shots 2 and 6 (gain -16 / -8). Faster cuts allowed (2-3s).")

# 4 ---------------------------------------------------------------- Mystery Story Reel
sh = [shot(1, 3.0, "push_in_slow", note="HOOK: the unexplained image", look="flashback"),
      shot(2, 3.5, "drift", "dip_black", 0.6, "the setting at night"),
      shot(3, 3.5, "push_in", "dissolve", 0.7, "the clue"),
      shot(4, 3.0, "pan_left", "glitch", 0.3, "the witness / document", accent="glitch"),
      shot(5, 3.5, "push_in_fast", "dip_black", 0.5, "the theory"),
      shot(6, 4.0, "push_in_slow", "dissolve", 1.0, "unanswered question (end on open loop)")]
st, tot = starts(sh)
T["04_mystery_story_reel"] = base(
    "Mystery Story Reel", "9x16", "03_Moody_Blue", 0.8, 0.25,
    f"{M}/dark_mystery_suspense/STUDIO_dark_suspense_drone_pulse.wav", "suspense_narration",
    ["HOOK question", "SETTING", "CLUE", "WITNESS (glitch)", "THEORY", "OPEN LOOP ending -> comments"], sh,
    [{"template": "headline", "text": "NO ONE CAN EXPLAIN THIS", "role": "cinematic", "size": 96, "start": 0.2, "dur": 2.6, "accent": "#4FA3FF", "style": "slide"},
     {"template": "date", "text": "03:17 AM", "start": st[1] + 0.3, "dur": 2.6, "y": 0.2},
     {"template": "label", "text": "UNVERIFIED", "start": st[3] + 0.2, "dur": 2.4, "box": "#4FA3FF"},
     {"template": "headline", "text": "WHAT DO YOU THINK?", "size": 90, "start": st[5] + 1.0, "dur": 2.8, "accent": "#4FA3FF", "style": "slide"}],
    sfx_on_cuts(sh, {0: SUSP, 1: (f"{SFX}/05_atmospheric/drones/STUDIO_drone_mystery_20s.wav", -20, 0.0), 2: (f"{SFX}/06_additional/heartbeat/STUDIO_heartbeat_62bpm.wav", -12, 0.0), 3: GLITCH, 4: REV, 5: BOOM}),
    [{"file": "08_OVERLAYS/smoke/smoke_fog_drift_SCREEN.mp4", "blend": "screen", "opacity": 0.35, "start": 0, "dur": tot}],
    notes="Use silence before the last line. Never 'solve' the mystery if the sources don't.")

# 5 ---------------------------------------------------------------- Crime Documentary Reel
sh = [shot(1, 3.0, "push_in", note="HOOK: case photo / mugshot / scene", look="archive_bw", fit="blur_fill"),
      shot(2, 3.2, "pan_right", "dip_black", 0.5, "location map", fit="blur_fill"),
      shot(3, 3.2, "push_in_slow", "pixelize", 0.4, "suspect / sketch", look="archive_bw", fit="blur_fill"),
      shot(4, 3.2, "pan_left", "dip_black", 0.5, "evidence document", fit="blur_fill"),
      shot(5, 3.2, "push_in", "dissolve", 0.6, "investigation / police", look="archive", fit="blur_fill"),
      shot(6, 3.6, "push_in_slow", "dip_black", 0.7, "case status today", fit="blur_fill")]
st, tot = starts(sh)
T["05_crime_documentary_reel"] = base(
    "Crime Documentary Reel", "9x16", "13_Crime_Thriller_Green", 0.75, 0.25,
    f"{M}/tension_building/STUDIO_investigation_pulse_84bpm.wav", "deep_documentary_voice",
    ["HOOK: crime in one line", "WHERE/WHEN", "SUSPECT", "EVIDENCE (file label)", "INVESTIGATION", "STATUS: solved/unsolved"], sh,
    [{"template": "label", "text": "CASE FILE #000", "start": 0.2, "dur": 2.6, "box": "#E8E8E8"},
     {"template": "headline", "text": "HEADLINE OF THE CRIME", "size": 100, "start": 0.4, "dur": 2.4},
     {"template": "location", "text": "CITY, STATE", "sub": "DATE", "start": st[1] + 0.3, "dur": 2.8},
     {"template": "photo_reveal", "src": "01_assets/photos/shot_03.jpg", "caption": "suspect sketch", "start": st[2] + 0.2, "dur": 2.9, "sepia": False},
     {"template": "label", "text": "EVIDENCE", "start": st[3] + 0.2, "dur": 2.8},
     {"template": "headline", "text": "STILL UNSOLVED", "size": 110, "start": st[5] + 1.2, "dur": 2.3}],
    sfx_on_cuts(sh, {0: IMPACT, 1: W_MED, 2: FLASHPOP, 3: (f"{SFX}/03_documentary/typewriter/STUDIO_typewriter_6s.wav", -16, 0.0), 4: (f"{SFX}/06_additional/clock/STUDIO_clock_tick_10s.wav", -16, 0.0), 5: BRAAM}),
    [{"file": "08_OVERLAYS/vhs_glitch/vhs_tracking_scanlines_SCREEN.mp4", "blend": "screen", "opacity": 0.35, "start": st[4], "dur": 3.2}],
    notes="Respect victims: no gore, no speculation presented as fact, name only public figures/convicted persons.")

# 6 ---------------------------------------------------------------- YouTube Documentary 16:9
sh = [shot(1, 5.0, "push_in_slow", note="COLD OPEN: strongest moment of the film"),
      shot(2, 4.0, "static", "dip_black", 0.8, "TITLE CARD background"),
      shot(3, 6.0, "pan_right", "dissolve", 1.0, "chapter 1 establishing"),
      shot(4, 6.0, "push_in", "crossfade", 0.8, "chapter 1 detail", look="archive"),
      shot(5, 6.0, "pan_left", "crossfade", 0.8, "map / timeline"),
      shot(6, 6.0, "push_in", "dip_black", 1.0, "chapter 2: conflict"),
      shot(7, 6.0, "drift", "crossfade", 0.8, "evidence"),
      shot(8, 7.0, "push_in_slow", "dip_black", 1.2, "conclusion")]
st, tot = starts(sh)
T["06_youtube_documentary_16x9"] = base(
    "YouTube Documentary 16:9", "16x9", "10_Film_Emulation", 0.75, 0.2,
    f"{M}/historical_epic_orchestral/STUDIO_epic_taiko_build_90bpm_Dm.wav", "deep_documentary_voice",
    ["0-30s COLD OPEN + promise", "TITLE CARD", "CH1 context (archive)", "MAP/TIMELINE", "CH2 conflict", "EVIDENCE", "CONCLUSION + end screen (last 20s on YouTube)"], sh,
    [{"template": "headline", "text": "FILM TITLE", "role": "cinematic", "size": 120, "start": st[1] + 0.3, "dur": 3.2, "y": 0.5, "style": "slide"},
     {"template": "label", "text": "CHAPTER 1", "start": st[2] + 0.4, "dur": 3.0, "x": 0.05, "y": 0.08},
     {"template": "timeline", "events": [["1914", "event"], ["1918", "event"], ["1939", "event"]], "start": st[4] + 0.4, "dur": 5.0},
     {"template": "label", "text": "CHAPTER 2", "start": st[5] + 0.4, "dur": 3.0, "x": 0.05, "y": 0.08},
     {"template": "cta", "buttons": ["SUBSCRIBE"], "start": st[7] + 2.5, "dur": 3.5, "y": 0.85}],
    sfx_on_cuts(sh, {0: BOOM, 1: IMPACT, 3: SHUTTER, 5: SUSP, 7: BRAAM}),
    extra_style={"letterbox": 2.39},
    notes="Long-form: chapters every 2-4 min; rehook at each chapter; letterbox 2.39 optional; captions burnt-in off by default on YouTube (upload SRT instead).")
T["06_youtube_documentary_16x9"]["captions"]["enabled"] = False

# 7 ---------------------------------------------------------------- Voice Over Storytelling
sh = [shot(i, d, m, tr, 0.6, n, fit="blur_fill") for i, (d, m, tr, n) in enumerate([
    (4.0, "push_in_slow", "cut", "opening image matching first sentence"), (4.0, "pan_right", "crossfade", "sentence 2"),
    (4.0, "push_in", "crossfade", "sentence 3"), (4.0, "pan_left", "crossfade", "sentence 4"),
    (4.0, "push_in_slow", "crossfade", "sentence 5"), (4.0, "pull_out", "dip_black", "closing image")], 1)]
T["07_voice_over_storytelling"] = base(
    "Voice Over Storytelling", "9x16", "08_Natural_Skin_Tones", 0.6, 0.12,
    f"{M}/emotional_piano/STUDIO_emotional_piano_66bpm_Am.wav", "voice_over_clean",
    ["One image per sentence; cut ON the sentence start", "Captions carry the retention", "Music emotional, -16 dB under voice"], sh,
    [], sfx_on_cuts(sh, {1: SWISH, 3: SWISH, 5: SUSP}),
    notes="Re-time 'dur' of each shot to the sentence timings in vo.words.json (new_project.py --auto-time does it).")

# 8 ---------------------------------------------------------------- Talking Head + B-Roll
sh = [{"src": "01_assets/video/talking_head.mp4", "type": "video", "dur": 4.0, "transition": "cut", "trim": [0, None], "_replace_with": "A-roll: speaker (first 4s)"},
      shot(2, 3.0, "push_in", "cut", 0.0, "B-roll illustrating sentence 2"),
      {"src": "01_assets/video/talking_head.mp4", "type": "video", "dur": 4.0, "transition": "cut", "trim": [7, None], "zoom": [1.12, 1.12], "_replace_with": "A-roll punch-in (jump-cut cover)"},
      shot(4, 3.0, "pan_left", "cut", 0.0, "B-roll 2"),
      {"src": "01_assets/video/talking_head.mp4", "type": "video", "dur": 4.0, "transition": "cut", "trim": [14, None], "_replace_with": "A-roll"}]
T["08_talking_head_broll"] = base(
    "Talking Head + B-Roll", "9x16", "08_Natural_Skin_Tones", 0.5, 0.0,
    f"{M}/ambient_background/STUDIO_ambient_neutral_bed.wav", "podcast_voice",
    ["A-roll carries audio for the whole piece", "B-roll every 3-5s over jump cuts", "punch-in 112% on alternate A-roll cuts"], sh,
    [{"template": "lower_third", "text": "SPEAKER NAME", "sub": "title", "start": 0.6, "dur": 3.2}],
    [], notes="Voice comes from the talking-head clip: extract it with new_project.py (02_audio/voice/vo.wav) — video clips are rendered muted.")

if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    for k, v in T.items():
        (OUT / f"{k}.json").write_text(json.dumps(v, ensure_ascii=False, indent=2), encoding="utf-8")
        print("wrote", k, f"{v['_total_seconds']}s, {len(v['video'])} shots")
