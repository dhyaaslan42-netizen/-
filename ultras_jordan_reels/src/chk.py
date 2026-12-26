import sys,soundfile as sf
from faster_whisper import WhisperModel
import subprocess
v=sys.argv[1];subprocess.run(f"ffmpeg -v error -y -i {v} -ac 1 -ar 16000 /tmp/claude-0/s/555668909978/scratchpad/chk{v[1]}.wav",shell=True)
m=WhisperModel("large-v3",compute_type="int8",cpu_threads=2)
s,_=m.transcribe(sf.read(f"chk{v[1]}.wav",dtype="float32")[0],language="ar",beam_size=5,condition_on_previous_text=False)
for x in s:print(round(x.start,2),x.text)
