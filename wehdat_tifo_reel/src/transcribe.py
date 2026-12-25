from faster_whisper import WhisperModel
import soundfile as sf,numpy as np,json
a,_=sf.read("a16.wav",dtype="float32")
m=WhisperModel("large-v3",device="cpu",compute_type="int8",cpu_threads=4)
s,i=m.transcribe(a,language="ar",word_timestamps=True,beam_size=5,condition_on_previous_text=False)
W=[]
for x in s:
    print(f"[{x.start:.2f}-{x.end:.2f}] {x.text}")
    print("   "+" ".join(f"{w.word.strip()}({w.start:.2f}-{w.end:.2f},{w.probability:.2f})" for w in x.words))
    W+=[[w.word.strip(),w.start,w.end] for w in x.words]
json.dump(W,open("words.json","w"),ensure_ascii=False)
