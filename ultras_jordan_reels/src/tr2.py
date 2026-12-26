from faster_whisper import WhisperModel
import soundfile as sf
from concurrent.futures import ThreadPoolExecutor
m=WhisperModel("large-v3",compute_type="int8",cpu_threads=2,num_workers=2)
a=sf.read("c16.wav",dtype="float32")[0]
P="ألتراس الفيصلي UF13، ألتراس الزعيم، غرين ألتراس، غرين مين، غرين نايتس، القادسية الكويتي، لا تنسى المتابعة."
R=[(0,7),(6.9,16.4),(16.2,22.7),(22.5,31.5),(28.4,31.5),(31.4,37),(36.9,41.6),(41.6,44.93),(16.9,22.6),(42.9,44.93)]
def f(x):
  r,p,t=x
  s,_=m.transcribe(a[int(r[0]*16000):int(r[1]*16000)],language="ar",initial_prompt=p,temperature=t,beam_size=8)
  return r,bool(p),t," ".join(q.text for q in s)
with ThreadPoolExecutor(2) as e:
  for o in e.map(f,[(r,p,0) for r in R for p in (P,None)]): print(o,flush=True)
