import os;os.environ["DRAFT"]="1"
from core import *
import v1,v3
P="png"
def T_(F,s,size,x,y,col=(255,255,255),w="ExtraBold",stroke=0,rot=0,sh=16): return blit(F,text(s,w,size,col,sh,1,stroke),x,y,1,rot)
# 1 underground: smoke, print, stamp
F=v1.desk(3); F=(F*.9).astype(np.uint8); S1=mono(clip("b",9.0,1.55,.55,.2),(26,10,3),(240,215,184),.0,1.4,-.1); m=np.clip((1250-np.arange(H))/420,0,1)[:,None,None]; F=(S1*m+F*(1-m)).astype(np.uint8); F=np.ascontiguousarray(vig(F,.55))
blit(F,v1.printed("oSt3cFxfyK8.hq2",760,500,1.0,.5,.5,.0),540,1230,1,-4); v1.tape(F,520,955,-7)
T_(F,"مين أسّس",190,540,400); T_(F,"عقلية الألتراس؟",150,540,610,v1.ICE); v1.stamp(F,"؟",820,1440,1,380,-9); F=grain(F,3,9); cv2.imwrite("out/Cover_01_Underground.png",F)
# 2 terrace: colour clash
fb=np.asarray(MM["b"][int(9.6*30)]);fa=np.asarray(MM["a"][int(12.2*30)])
A=np.zeros((H,W,3),np.uint8);A[:1200]=sharp(view(fb[420:920],W,1200,1,.55,.5));B=np.zeros((H,W,3),np.uint8);B[760:]=sharp(view(fa[190:745],W,1160,1,.42,.5));y,x=np.mgrid[:H,:W]; m=((y-(960+(540-x)*.32))>0)[...,None]; F=np.where(m,B,A).astype(np.uint8)
g=F.mean(2,keepdims=True);F=((g+(F-g)*1.25)*1.05-6).clip(0,255); F*=(1-.55*np.exp(-((y-960)/330.)**2))[...,None]; F=np.ascontiguousarray(vig(F.astype(np.uint8),.45))
cv2.line(F,(0,int(960+540*.32)),(W,int(960-540*.32)),(255,255,255),10,cv2.LINE_AA)
T_(F,"الفيصلي",230,560,735,(90,200,255),stroke=8); T_(F,"ولا",120,540,965,stroke=6); T_(F,"الوحدات؟",230,540,1180,(60,235,120),stroke=8); cv2.imwrite("out/Cover_02_Terrace.png",F)
# 3 investigation
F=v3.bg(); G=json.load(open(S+"geo.json")); s=230
for nm,rs in G.items():
  for r in rs:
    p=np.array([[(540+(a-36.9)*s*.86)*8,(1010-(b-31.3)*s)*8] for a,b in r]).astype(np.int32); j=nm=="Jordan"
    cv2.fillPoly(F,[p],(38,58,78) if j else (38,28,21),cv2.LINE_AA,3); 
    cv2.polylines(F,[p],True,(32,176,255) if j else (78,62,50),7 if j else 2,cv2.LINE_AA,3)
q=(int(540+(35.92-36.9)*s*.86),int(1010-(31.95-31.3)*s))
for r in(40,90,150): cv2.circle(F,q,r,(32,176,255),3,cv2.LINE_AA)
cv2.circle(F,q,18,(70,84,255),-1,cv2.LINE_AA)
T_(F,"مين فعلياً",150,540,360); T_(F,"أسّس عقلية الألتراس؟",122,540,540,v3.AM); T_(F,"؟",620,640,1090,(255,255,255))
v3.rail(F,900,None,1500) ; cv2.imwrite("out/Cover_03_Investigation.png",F)
W3=np.hstack([cv2.resize(cv2.imread(f"out/{f}"),(540,960)) for f in("Cover_01_Underground.png","Cover_02_Terrace.png","Cover_03_Investigation.png")]);cv2.imwrite("prev/cov.jpg",W3)
