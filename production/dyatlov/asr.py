import sys, json
from faster_whisper import WhisperModel
m = WhisperModel(sys.argv[1], device="cpu", compute_type="int8")
import numpy as np, soundfile as sf
aud,_=sf.read(sys.argv[2],dtype="float32")
segs, info = m.transcribe(aud, language="ar", word_timestamps=True, beam_size=5, vad_filter=False,
  initial_prompt="سنة 1959 بجبال الأورال بروسيا. تسع متسلقين. التحقيق السوفييتي. علماء سويسريين. فيلم Frozen. انهيار ثلجي.")
out=[]
for s in segs:
    print(f"[{s.start:.2f}-{s.end:.2f}] {s.text}")
    for w in s.words: out.append([round(w.start,2), round(w.end,2), w.word])
json.dump(out, open(sys.argv[3],"w"), ensure_ascii=False)
