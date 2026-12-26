from faster_whisper import WhisperModel
import sys,json
m=WhisperModel(sys.argv[1],compute_type="int8",cpu_threads=4)
import soundfile as sf
au=sf.read("c16.wav",dtype="float32")[0]
s,i=m.transcribe(au,language="ar",word_timestamps=True,beam_size=5,condition_on_previous_text=False)
out=[]
for x in s:
  print(f"[{x.start:.2f}-{x.end:.2f}] {x.text}",flush=True)
  out+= [(w.start,w.end,w.word,w.probability) for w in x.words]
json.dump(out,open("w_"+sys.argv[2]+".json","w"),ensure_ascii=False)
print(" ".join(f"{w[2].strip()}<{w[0]:.2f}-{w[1]:.2f}>" for w in out))
