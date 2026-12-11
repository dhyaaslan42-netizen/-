import numpy as np
from faster_whisper import WhisperModel
a = np.fromfile("work/vo16.f32", np.float32)
m = WhisperModel("large-v3", device="cpu", compute_type="int8", cpu_threads=4)
for s, e in [(1.1, 3.0), (1.1, 7.4), (23.0, 27.5), (24.0, 26.0), (45.0, 49.4), (53.4, 56.8), (54.6, 56.8), (19.4, 20.4), (50.5, 53.5)]:
    seg = a[int(s*16000):int(e*16000)]
    for bs in (5,):
        r, _ = m.transcribe(seg, language="ar", beam_size=bs, word_timestamps=True, condition_on_previous_text=False)
        ws = [ (round(w.start+s,2), w.word) for x in r for w in x.words]
        print(s, e, ' '.join(w for _, w in ws), flush=True)
