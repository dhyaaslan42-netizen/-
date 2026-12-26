import json,numpy as np,soundfile as sf,subprocess
W=json.load(open("w_l3.json")); 
TXT="مين فعلياً أسّس عقلية الألتراس بالأردن؟ الفيصلي ولا الوحدات؟ اسمع القصة واحكم بمدرجات الوحدات كانت البداية التاريخية مع الغرين ألتراس اللي تأسست في إبريل 2008 كأول مجموعة ألتراس بالأردن وغرب آسيا وبعدها مرّ المدرج بمحطات مثل غرين مين في 2016 ووصولنا لغرين نايتس في يناير 2018 وبالمقابل وبمدرجات الزعيم انطلق ألتراس الفيصلي UF 13 رسمياً بـ22 أكتوبر 2013 في مباراة القادسية الكويتي وبرغم إنهم بلشوا بعد قدروا يفرضوا استمرارية وثبات باسم واحد وهوية واحدة بس السؤال الأهم مين الأقوى بالتيفو والأغاني والتسعين دقيقة هذا اللي رح نعرفه بالجزء الثاني فلا تنسى تتابع".split()
assert len(TXT)==len(W),(len(TXT),len(W))
a,sr=sf.read("vclean.wav"); h=240
e=np.array([20*np.log10(np.sqrt((a[i:i+h]**2).mean())+1e-9) for i in range(0,len(a)-h,h)])
sp=e>-47
# speech runs; gaps >=90ms are pauses
runs=[];i=0;n=len(sp)
while i<n:
  if sp[i]:
    j=i
    while j<n and sp[j]: j+=1
    runs.append([i,j]); i=j
  else: i+=1
runs=[r for r in runs if r[1]-r[0]>=4]
m=[runs[0]]
for r in runs[1:]:
  if (r[0]-m[-1][1])*5<130: m[-1][1]=r[1]
  else: m.append(r)
# hysteresis: keep quiet word endings/onsets (final م، ت، ة) that sit below the main threshold
for k,r in enumerate(m):
  lim=m[k+1][0] if k+1<len(m) else n
  q=[i for i in range(r[1],min(r[1]+34,lim)) if e[i]>-59]
  if q: r[1]=q[-1]+1
  p0=m[k-1][1] if k else 0
  q=[i for i in range(max(r[0]-12,p0),r[0]) if e[i]>-59]
  if q: r[0]=q[0]
runs=[(x*.005,y*.005) for x,y in m]
def build(gap):
  """keep list of (src0,src1); each pause reduced to ~gap seconds, rounded so total stays on frame grid"""
  segs=[];pre=.035;post=gap-.035
  for k,(s,t) in enumerate(runs):
    s0=max(0,s-pre); t0=min(len(a)/sr,t+post)
    if k+1<len(runs): t0=min(t0,runs[k+1][0]-pre)
    if segs and s0-segs[-1][1]<.034: segs[-1][1]=t0
    else: segs.append([s0,t0])
  # quantise segment lengths to frames (video cut on grid)
  out=[]
  for s,t in segs:
    f0=round(s*30-.001); f0=int(np.floor(s*30)); f1=int(np.ceil(t*30)); 
    if out and f0<out[-1][1]: f0=out[-1][1]
    if out and f0-out[-1][1]<1: out[-1][1]=f1
    elif f1>f0: out.append([f0,f1])
  return out
def tmap(segs,t):
  o=0
  for f0,f1 in segs:
    if t<f0/30: return o/30
    if t<f1/30: return o/30+t-f0/30
    o+=f1-f0
  return o/30
def words(segs):
  st=[]
  for k,(s,t,_,_) in enumerate(W):
    # snap to speech onset if whisper start falls inside/near a pause
    for r0,r1 in runs:
      if s-.12<=r0<=min(s+.33,t): 
        prev_end=[x[1] for x in runs if x[1]<=r0]
        if prev_end and s>=prev_end[-1]-.12: s=r0
        break
    st.append(s)
  o=[tmap(segs,s) for s in st]
  for i in range(1,len(o)): o[i]=max(o[i],o[i-1]+.06)
  return o
def audio(segs,path):
  x=int(.006*sr);out=[]
  for f0,f1 in segs:
    c=a[int(f0*sr/30):int(f1*sr/30)].copy(); 
    if len(c)<(f1-f0)*sr//30: c=np.pad(c,(0,(f1-f0)*sr//30-len(c)))
    r=np.linspace(0,1,x); c[:x]*=r; c[-x:]*=r[::-1]; out.append(c)
  sf.write(path,np.concatenate(out),sr)
if __name__=="__main__":
  for v,g in((1,.10),(2,.07),(3,.085)):
    s=build(g);audio(s,f"v{v}_raw.wav");w=words(s)
    json.dump({"segs":s,"t":w,"txt":TXT,"dur":sum(b-a for a,b in s)/30},open(f"cut{v}.json","w"),ensure_ascii=False)
    print(v,len(s),"cuts",round(sum(b-a for a,b in s)/30,2),"s")
    subprocess.run(f'ffmpeg -v error -y -i v{v}_raw.wav -af "highpass=f=80,equalizer=f=220:t=q:w=1:g=-2,equalizer=f=3500:t=q:w=1.2:g=2.5,equalizer=f=9000:t=q:w=1:g=1.5,deesser=i=0.3,acompressor=threshold=-22dB:ratio=3:attack=6:release=90:makeup=4,alimiter=limit=0.9,loudnorm=I=-15:TP=-1.5:LRA=6" -ar 48000 v{v}.wav',shell=True)
  print([(x,round(y,2)) for x,y in zip(TXT,w)])
