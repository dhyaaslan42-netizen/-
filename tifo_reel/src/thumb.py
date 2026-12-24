import sys,cv2,numpy as np,onnxruntime as ort
from rend import txt,over,drop,GOLD
W,H=1080,1920; yy=np.mgrid[0:H,0:W][0].astype(np.float32)
# --- tifo photo, colours untouched
K=2.95; X0=W/2-335*K; Y0=40
im=cv2.resize(cv2.imread("w/tifo.jpg"),None,fx=K,fy=K,interpolation=cv2.INTER_LANCZOS4); im=cv2.addWeighted(im,1.4,cv2.GaussianBlur(im,(0,0),2.6),-.4,0)
bg=cv2.warpAffine(im,np.float32([[1,0,X0],[0,1,Y0]]),(W,H),borderMode=cv2.BORDER_REPLICATE).astype(np.float32); bg[:Y0+6]=cv2.GaussianBlur(bg[Y0+6:Y0+7],(0,0),40)
bl=cv2.GaussianBlur(bg,(0,0),7); k=np.clip((yy-830)/150,0,1)[...,None]; bg=bg*(1-k)+bl*k; bg*=(1-.8*np.clip((yy-800)/500,0,1))[...,None]; bg*=(1-.3*np.clip((240-yy)/240,0,1))[...,None]
# --- narrator cut-out (graphic sticker outline; face untouched)
c=cv2.VideoCapture("w/src.mp4"); c.set(1,int(sys.argv[1])); f=c.read()[1]
s=ort.InferenceSession("m/modnet.onnx",providers=["CPUExecutionProvider"])
x=cv2.resize(f,(576,1024),interpolation=cv2.INTER_AREA)[...,::-1].astype("f4"); a=s.run(None,{"input":((x/255-.5)/.5).transpose(2,0,1)[None]})[0][0,0]
S=1.5; D=150; M=np.float32([[S,0,0],[0,S,D]])
a=cv2.resize(a,(720,1280),interpolation=cv2.INTER_CUBIC); n,l,st,_=cv2.connectedComponentsWithStats((a>.5).astype(np.uint8)); big=1+st[1:,4].argmax(); a=a*cv2.dilate((l==big).astype(np.uint8),np.ones((9,9)))
p=cv2.warpAffine(f,M,(W,H),flags=cv2.INTER_LANCZOS4,borderMode=cv2.BORDER_REPLICATE).astype(np.float32); p=p+.45*(p-cv2.GaussianBlur(p,(0,0),1.8))
a=np.clip((np.clip(cv2.warpAffine(a,M,(W,H),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE),0,1)-.25)/.6,0,1); a[:D]=0
p=np.clip(p*np.array([.93,1.02,1.05],np.float32),0,255); p=255*(p/255)**.92  # neutralise the purple cast, small lift
el=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(19,19)); ed=np.clip((cv2.GaussianBlur(cv2.dilate(a,el),(0,0),1.6)-.3)/.4,0,1)[...,None]
sh=cv2.GaussianBlur(ed[...,0],(0,0),26); sh[14:]=sh[:-14].copy(); sh[:600]=0; sh=sh[...,None]
o=bg*(1-.75*sh); o=o*(1-ed)+np.array([245,248,250],np.float32)*ed; o=o*(1-a[...,None])+p*a[...,None]
o*=(1-.9*np.clip((yy-1290)/300,0,1)**.9)[...,None]
o*=np.clip((1730-yy)/190,0,1)[...,None]
def line(ws,y,gap=34):
    q=[(txt(s,(w,z)),c) for s,w,z,c in ws]; tot=sum(b[0].shape[1]-60 for b,_ in q)+gap*(len(q)-1); X=W/2+tot/2
    for (b,asc,pd),c in q:
        X-=b.shape[1]-60; drop(o,b,X-pd,y-asc,8,10,5,1); drop(o,b,X-pd,y-asc,0,0,14,.8); over(o,b,X-pd,y-asc,c); X-=gap
line([("أول تيفو","ExtraBold",200,(255,255,255)),("3D","ExtraBold",230,GOLD)],1500)
line([("في الملاعب الأردنية","Bold",108,(255,255,255))],1645)
o=np.clip(o,0,255).astype(np.uint8); cv2.imwrite(sys.argv[2],o)
g=cv2.resize(o[240:1680],(270,360),interpolation=cv2.INTER_AREA); v=np.zeros((1280,1010,3),np.uint8); v[:,:720]=cv2.resize(o,(720,1280),interpolation=cv2.INTER_AREA); v[60:420,730:1000]=g; v[480:660,790:925]=cv2.resize(g,(135,180),interpolation=cv2.INTER_AREA); cv2.imwrite("w/th.png",v)
