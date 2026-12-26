import ctranslate2,numpy as np,soundfile as sf
from faster_whisper import WhisperModel
from faster_whisper.tokenizer import Tokenizer
m=WhisperModel("large-v3",compute_type="int8",cpu_threads=2)
a=sf.read("c16.wav",dtype="float32")[0]
tk=Tokenizer(m.hf_tokenizer,True,task="transcribe",language="ar")
from faster_whisper.audio import pad_or_trim
def sc(r,c):
  s=a[int(r[0]*16000):int(r[1]*16000)]
  f=pad_or_trim(m.feature_extractor(s)); e=m.encode(f)
  for t in c:
    tt=tk.encode(" "+t)
    x=m.model.align(e,tk.sot_sequence,[tt],int(len(s)/160)//2*2)[0]
    p=np.log(np.array(x.text_token_probs)+1e-9); print(r,t,round(p.sum(),2),round(p.mean(),2),flush=True)
sc((41.6,44.93),["هذا اللي رح نعرفه بالجزء الثاني فلا تنسى "+x for x in["التابع","تتابع","المتابعة","تتابعني","تتابعنا","تابعني","المتابع"]])
sc((16.2,22.7),["وبعدها مر المدرج بمحطات مثل غرين مين في 2016 "+x+" لغرين نايتس في يناير 2018" for x in["وصولنا","ووصولنا","وصولاً","وصولا","ووصلنا"]])
sc((22.5,31.5),["وبالمقابل وبمدرجات الزعيم انطلق ألتراس الفيصلي UF13 رسمياً ب22 أكتوبر 2013 في "+x for x in["المباراة القادسية الكويتي","مباراة القادسية الكويتي","مباراة القادسية الكويت","المباراة القادسية الكويت"]])
sc((31.4,37),["وبرغم انهم بلشوا "+x+" قدروا يفرضوا استمرارية وثبات باسم واحد وهوية واحدة" for x in["بعد","بعدهم","بعدين"]])
sc((36.9,41.6),["بس السؤال الأهم "+x+" بالتيفو والأغاني والتسعين دقيقة" for x in["من الأقوى","مين الأقوى","مين أقوى"]])
