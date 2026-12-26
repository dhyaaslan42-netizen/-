import subprocess,numpy as np
from faster_whisper import WhisperModel
m=WhisperModel("large-v3",compute_type="int8",cpu_threads=2)
for f in ["v1.wav","v2.wav","v3.wav"]:
  b=subprocess.run(["ffmpeg","-v","error","-i",f,"-ac","1","-ar","16000","-f","f32le","-"],capture_output=True).stdout
  s,_=m.transcribe(np.frombuffer(b,np.float32),language="ar",beam_size=3,condition_on_previous_text=False)
  print(f,flush=True)
  for q in s: print("  %.1f-%.1f"%(q.start,q.end),q.text,flush=True)
