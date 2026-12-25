import numpy as np,cv2,json,sys,subprocess
from PIL import Image,ImageDraw,ImageFont,ImageFilter
from timeline import mp,segs
W,H,FPS=1080,1920,30; END=sum(b-a for a,b in segs)+1.2; NF=round(END*FPS)
A=np.load('a.npy',mmap_mode='r'); B=np.load('b.npy',mmap_mode='r')
import glob
FB=glob.glob('../font/*/*-ExtraBold.otf')[0]; FM=glob.glob('../font/*/*-Bold.otf')[0]
GREEN=(48,224,116)
T=cv2.cvtColor(cv2.imread('../src/tifo.jpg'),cv2.COLOR_BGR2RGB)
T=cv2.bilateralFilter(T,5,14,3)               # only softens JPEG blocks
th,tw=T.shape[:2]
# ---- tall canvas: real photo, with blurred+darkened mirror of its own edges above / below
K=4; ph,pw=th*K,tw*K
P=cv2.resize(T,(pw,ph),interpolation=cv2.INTER_LANCZOS4).astype('f4')
CH=int(pw*H/W*1.25); pad=(CH-ph)//2
def ext(edge,n):  # edge rows ordered outward
    s=cv2.GaussianBlur(edge,(0,0),45); idx=np.minimum(np.arange(n)*len(s)//n,len(s)-1); return cv2.GaussianBlur(s[idx],(0,0),30)
top=ext(P[:260][::1][::-1]*0+P[:260],pad)[::-1]; bot=ext(P[-200:][::-1],pad)
top=cv2.GaussianBlur(top,(0,0),sigmaX=150,sigmaY=60)
dt=np.linspace(1,0,pad)[:,None,None]
top=top*(0.05+.95*(1-dt))**2.0; bot=bot*(0.10+.90*dt)**1.7
CAN=np.concatenate([top,P,bot]).astype('f4')
for y0,s in((pad,1),(pad+ph,-1)):               # feather seams
    f=70; bl=cv2.GaussianBlur(CAN[y0-f*3:y0+f*3],(0,0),26); w=np.exp(-((np.arange(-f*3,f*3))/f)**2*1.6)[:,None,None]; CAN[y0-f*3:y0+f*3]=CAN[y0-f*3:y0+f*3]*(1-w)+bl*w
CAN=CAN.clip(0,255).astype('u1')
def cam(img,cx,cy,sc,rot=0):   # centre in img px, sc= output px per img px
    M=cv2.getRotationMatrix2D((0,0),rot,sc); c=M[:,:2]@np.array([cx,cy]); M[:,2]=np.array([W/2,H/2])-c
    return cv2.warpAffine(img,M,(W,H),flags=cv2.INTER_AREA if sc<.7 else cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
def tifo(x,y,s,out_y=.42):     # x,y in original photo px, s= output px per photo px, point lands at out_y
    hw=W/2/s+1; x=np.clip(x,hw,tw-hw) if 2*hw<tw else tw/2
    sc=s/K; return cam(CAN,x*K,pad+y*K+(.5-out_y)*H/sc,sc)
e3=lambda u:u*u*(3-2*u)
def grade(im):   # footage: tame neon pitch, a little contrast; keep flags/skin natural
    f=im.astype('f4')/255; l=f@np.array([.3,.59,.11],'f4'); r,g,b=f[...,0],f[...,1],f[...,2]
    m=np.clip((np.minimum(r,g)-b-.18)*3,0,1)*np.clip((g-r)*6+.4,0,1)
    f=f*(1-.55*m[...,None])+ (l[...,None]*.55*np.array([.75,.92,.62],'f4'))*(.9*m[...,None])
    f=f*.94; f=f+.10*(f-.5)*np.clip(f*(1-f)*4,0,1); return (f.clip(0,1)*255)
def vid(t,z=1,cx=.5,cy=.5):
    x=np.clip(t*FPS,0,len(B)-1.001); i=int(x); u=x-i
    f=B[i] if u<.12 else (B[i+1] if u>.88 else cv2.addWeighted(B[i],1-u,B[i+1],u,0))
    w,h=720/z,1280/z; x0=np.clip(cx*720-w/2,0,720-w); y0=np.clip(cy*1280-h/2,0,1280-h)
    M=np.array([[W/w,0,-x0*W/w],[0,H/h,-y0*H/h]]); return grade(cv2.warpAffine(np.ascontiguousarray(f),M,(W,H),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE))
def srct(t):
    o=0
    for a,b in segs:
        if t<o+b-a-1e-6: return a+t-o
        o+=b-a
    return segs[-1][1]+t-o
def aroll(t): return cv2.resize(A[min(len(A)-1,round(srct(t)*FPS))],(W,H),interpolation=cv2.INTER_LANCZOS4).astype('f4')
# ---- 90' numerals
F90=ImageFont.truetype(FB,820)
m=Image.new('L',(2160,2160)); d=ImageDraw.Draw(m); bb=d.textbbox((0,0),"90",font=F90); d.text((1080-(bb[0]+bb[2])/2,1080-(bb[1]+bb[3])/2),"90",font=F90,fill=255); M90=np.array(m)
_ys,_xs=np.where(M90>200); print('90 bbox',_xs.min(),_xs.max(),_ys.min(),_ys.max()) if len(sys.argv)<2 else 0
FT=ImageFont.truetype(FB,150); FS=ImageFont.truetype(FM,38)
def over(im,lay):   # lay RGBA PIL at full frame with soft shadow
    a=np.asarray(lay).astype('f4'); al=a[...,3]/255
    sh=cv2.GaussianBlur(al,(0,0),14); sh2=cv2.GaussianBlur(al,(0,0),4); sh=np.clip(np.roll(sh,8,0)*.85+np.roll(sh2,5,0)*.55,0,.9)
    im=im*(1-sh[...,None]); return im*(1-al[...,None])+a[...,:3]*al[...,None]
def clock(im,u,al=1):
    mi=90*u; tx=f"{int(mi):02d}:{int(mi*60)%60:02d}" if u<1 else "90:00"
    L=Image.new('RGBA',(W,H)); d=ImageDraw.Draw(L); A_=int(255*al)
    x=W/2-sum(FT.getlength('0')*(1 if c!=':' else .5) for c in tx)/2
    for c in tx: 
        cw=FT.getlength('0')*(1 if c!=':' else .5); d.text((x+cw/2,430),c,font=FT,fill=(255,255,255,A_),anchor='mm'); x+=cw
    x0,x1,y=170,910,560; d.rounded_rectangle((x0,y-3,x1,y+3),3,fill=(255,255,255,int(90*al))); d.rounded_rectangle((x0,y-3,x0+(x1-x0)*u,y+3),3,fill=GREEN+(A_,))
    for q,s in((0,"0"),(.5,"45"),(1,"90")):
        xx=x0+(x1-x0)*q; on=u>=q-1e-3; d.ellipse((xx-9,y-9,xx+9,y+9),fill=(GREEN if on else (190,190,190))+(A_,)); d.text((xx,y+42),s+"'",font=FS,fill=(255,255,255,A_),anchor='mm')
    return over(im,L)
S=lambda t:round(mp(t)*FPS)/FPS
c=[0,S(1.5),S(3.45),S(5.95),S(8.56),S(10.34),S(12.3),S(14.15),S(16.5),S(18.80),S(20.42),S(22.42),S(23.3),S(24.45),S(26.9),S(28.98),S(31.56),S(33.95),S(35.92),S(37.05),S(38.5),S(40.1),S(42.62),END]
def shot(k,t,u,d):
    if k==0: return vid(.12+t*.95,1.12+.10*u,.55,.55)
    if k==1: return vid(1.15+t*.62,1.62+.12*u,.52,.86)
    if k==2: return vid(3.05+t*1.02+.0,1.04+.05*u,.5,.5)
    if k in(3,7,13,18,21): return None
    if k==4: return vid(1.28+t*.62,1.0+.06*u,.6,.4)
    if k==5: return vid(5.25+t*.8,1.5+.12*u,.5,.52)
    if k==6: return vid(7.7+t*.75,1.22+.06*u,.6,.62)
    if k==8:   # tease: real photo, fully defocused + a moving light. nothing legible.
        im=tifo(150+170*e3(u),112,7.5,.45); s=60-16*u; im=cv2.GaussianBlur(cv2.resize(im,(270,480)),(0,0),s/4); im=cv2.resize(im,(W,H),interpolation=cv2.INTER_CUBIC).astype('f4')
        yy,xx=np.mgrid[0:H,0:W]; g=np.exp(-(((xx-W*(.15+.7*u))/430)**2+((yy-H*.42)/520)**2)); im=im*(.10+1.55*g[...,None])
        return im*np.clip((d-t)/.13,0,1)
    if k==9: return tifo(tw/2,138,W/tw*(1.0+.05*e3(u)),.42).astype('f4')
    if k==10: return tifo(112+330*e3(u),116,4.1,.42).astype('f4')
    if k==11: return tifo(168+10*u,112,3.3+.18*u,.42).astype('f4')
    if k==12: return tifo(440+6*u,140,3.5+.16*u,.44).astype('f4')
    if k==14: return tifo(tw/2+22-24*u,122,2.75-.45*e3(u),.42).astype('f4')
    if k==15: return clock(tifo(tw/2,138,W/tw*1.05,.48).astype('f4'),min(1,(t/(d-.12))),min(1,t/.2))
    if k==16:  # 90 filled with the photo, then travel through it
        v=np.clip((t-.95)/(d-1.0),0,1); v=v*v*v; z=.98+.06*min(1,t/.95)+13*v
        bg=tifo(tw/2,120,W/tw*(1.95-.85*e3(np.clip((t-.6)/(d-.6),0,1))),.42).astype('f4')
        # zoom centre: inside the stroke of the 9
        px,py=ANC; M=np.array([[z,0,0],[0,z,0]],'f4'); w=min(1,v*6)
        ox=(W/2)*(1-w)+(W/2)*w; ax=1080*(1-w)+px*w; ay=1080*(1-w)+py*w
        M[0,2]=ox-ax*z; M[1,2]=H*.42-ay*z
        a=cv2.warpAffine(M90,M,(W,H),flags=cv2.INTER_LINEAR).astype('f4')/255
        ed=np.clip(cv2.dilate(a,np.ones((5,5)))-a,0,1)*max(0,1-v*8)
        k_=1.35 if v<.3 else 1.35-.35*(v-.3)/.7
        im=bg*k_*a[...,None]+(bg*.10+np.array([3,9,6]))*(1-a[...,None]); return im+ed[...,None]*150
    if k==17: return vid(6.2+t*.95,1.12+.10*u,.45,.5)
    if k==19: return tifo(430-20*u,132,4.0-.25*u,.42).astype('f4')
    if k==20: return vid(.35+t*.62,1.75-.12*u,.6,.40)
    if k==22: return tifo(tw/2,138,W/tw*(1.10-.07*e3(u)),.42).astype('f4')*np.clip((END-t0-.08)/.75,0,1)
# anchor inside the 9's right stroke = widest solid spot
dtm=cv2.distanceTransform((M90[:, :1080]>128).astype('u1'),cv2.DIST_L2,5); ANC=np.unravel_index(dtm.argmax(),dtm.shape)[::-1]
shut=[c[9],c[10],c[11],c[12],c[14],c[16],c[19],c[22]]; json.dump(shut,open('shutter.json','w'))
# ---- subtitles
W_=json.load(open('../words.json'))
FIX={'الاردنية':'الأردنية','نبلش':'نبلّش','انك':'إنك','اكثر':'أكثر','لفتها':'لفتًا','للانظار':'للأنظار','خلته':'خلّته','تماما':'تمامًا','الابعاد':'الأبعاد','ولفث':'ولفت','انظار':'أنظار','اعلام':'إعلام','استنى':'استنّى','صفرة':'صافرة','انه':'إنه','اعظم':'أعظم','ابداعات':'إبداعات','الاردنية؟':'الأردنية؟'}
G=json.load(open('groups.json')) if 0 else None
words=[w[0] for w in W_]
if len(sys.argv)<2: print([(i,w) for i,w in enumerate(words)])
words=[FIX.get(w,w) for w in words]; words[70]='التيفو'
if len(sys.argv)<2: print(' '.join(words)); print([round(x,2) for x in c],NF,ANC)
BR=[0,4,8,11,14,18,22,26,29,33,35,39,41,43,46,50,52,55,57,59,61,64,67,71,73,76,78,82,84,86,90,93,95,98,99,103]
HL={'تيفو','التيفو','90','دقيقة','الوحدات','ثابت','ثلاثي','الأبعاد','مرفوع'}
FSU=ImageFont.truetype(FB,88); SY=1352
def sublay(g,t):
    a,b=BR[g],BR[g+1]; ws=words[a:b]; sp=26; ln=[FSU.getlength(w,direction='rtl' if w!='90' else 'ltr') for w in ws]; tot=sum(ln)+sp*(len(ws)-1)
    L=Image.new('RGBA',(W,H)); d=ImageDraw.Draw(L); x=W/2+tot/2
    for i,w in enumerate(ws):
        st=mp(W_[a+i][1]); al=np.clip((t-st+.05)/.07,0,1)
        if al>0: d.text((x,SY),w,font=FSU,fill=(GREEN if w.strip('؟،') in HL else (255,255,255))+(int(255*al),),anchor='rs',direction='ltr' if w=='90' else 'rtl')
        x-=ln[i]+sp
    return L,tot
GS=[mp(W_[BR[g]][1])-.05 for g in range(len(BR)-1)]; GE=GS[1:]+[mp(W_[-1][2])+.15]
rng=np.random.default_rng(1); GR=[cv2.GaussianBlur(rng.normal(0,1,(H,W)).astype('f4'),(0,0),.8)*5.5 for _ in range(6)]
yy,xx=np.mgrid[0:H,0:W].astype('f4'); VG=(1-.34*np.clip((((xx-W/2)/(W*.75))**2+((yy-H/2)/(H*.68))**2)-.25,0,1))[...,None]
def base(k,t):
    global t0; t0=t; d=c[k+1]-c[k]; r=shot(k,t-c[k],np.clip((t-c[k])/d,0,1),d); return r
def frame(n):
    t=n/FPS; k=max(i for i in range(23) if c[i]<=t+1e-6); im=base(k,t)
    if im is None: im=aroll(t); talk=1
    else:
        talk=0
        if k in(11,12) and t-c[k]<.14: u=(t-c[k])/.14; im=im*u+base(k-1,t)*(1-u)
        if k==9: im=im+255*.55*np.exp(-(t-c[9])/.075)      # photographic flash (visual only)
        im=im*VG+GR[n%6][...,None]*(1 if k!=8 else .6)
    for g in range(len(GS)):
        if GS[g]<=t<GE[g]: im=over(im,sublay(g,t)[0]); break
    return im.clip(0,255).astype('u1')
if __name__=='__main__':
    if len(sys.argv)<2:
        print('maxw',max((sublay(g,0)[1],g) for g in range(len(GS))),len(GS),len(words))
    elif sys.argv[1]=='s':
        fs=[int(x) for x in sys.argv[3:]]; ims=[cv2.resize(frame(f),(270,480),interpolation=cv2.INTER_AREA) for f in fs]
        while len(ims)%9: ims.append(ims[0]*0)
        cv2.imwrite(sys.argv[2],np.vstack([np.hstack(ims[i:i+9]) for i in range(0,len(ims),9)])[...,::-1])
    else:
        cv2.setNumThreads(1); i,n=int(sys.argv[1]),int(sys.argv[2]); a,b=NF*i//n,NF*(i+1)//n
        p=subprocess.Popen(f'ffmpeg -v error -y -f rawvideo -pix_fmt rgb24 -s {W}x{H} -r 30 -i - -vf scale=out_color_matrix=bt709:out_range=tv -c:v libx264 -preset veryfast -crf 8 -pix_fmt yuv420p -threads 1 part{i}.mp4',shell=True,stdin=subprocess.PIPE)
        for f in range(a,b): p.stdin.write(frame(f).tobytes())
        p.stdin.close(); p.wait()
