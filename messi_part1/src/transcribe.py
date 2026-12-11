import json, sys, numpy as np
from faster_whisper import WhisperModel
m = WhisperModel(sys.argv[2], device="cpu", compute_type="int8", cpu_threads=4)
prompt = "وهو بعمر ١١ سنة، قالوا لأهله: ابنكم مش رح يطوّل… وحلمه بالكورة انتهى. هالولد اليوم أعظم لاعب بالتاريخ. بروساريو بالأرجنتين، نيولز أولد بويز، ريفر بليت، إسبانيا، منديل."
segs, info = m.transcribe(np.fromfile("work/vo16.f32", np.float32), language="ar", word_timestamps=True, beam_size=5, vad_filter=False)
out = []
for s in segs:
    for w in s.words:
        out.append(dict(w=w.word.strip(), s=round(w.start, 3), e=round(w.end, 3), p=round(w.probability, 3)))
        print(f"{w.start:7.2f} {w.end:7.2f} {w.probability:.2f} {w.word}", flush=True)
json.dump(out, open(sys.argv[1], "w"), ensure_ascii=False, indent=1)
