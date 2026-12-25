import cv2,numpy as np,subprocess,sys,math
from PIL import Image,ImageDraw,ImageFont
from tl import *
cv2.setNumThreads(1); W,H,FPS,NF=1080,1920,30,1385
F=lambda w,s:ImageFont.truetype(f"fonts/TheYearofTheCamel-{w}.otf",s)
GOLD=(76,184,240) # bgr
ease=lambda x:(lambda x:1-(1-x)**3)(min(1,max(0,x)))
io=lambda x:(lambda x:x*x*(3-2*x))(min(1,max(0,x)))
def rd(p): return cv2.imread(p)
_c={}
def memo(k,f):
    if k not in _c: _c[k]=f()
    return _c[k]
yy,xx=np.mgrid[0:H,0:W].astype(np.float32)
VIG=np.clip(1-.42*(((xx-W/2)/(W*.75))**2+((yy-H/2)/(H*.62))**2)**1.3,.35,1)[...,None]
BOT=(1-.55*np.clip((yy-1180)/500,0,1)**1.4)[...,None]
TOPG=(1-.5*np.clip((420-yy)/420,0,1))[...,None]
rng=np.random.default_rng(1); GR=[cv2.GaussianBlur(rng.normal(0,1,(H,W)).astype(np.float32),(0,0),.8)[...,None]*7 for _ in range(6)]
def sat(i,s): g=i@np.array([.114,.587,.299],np.float32); return g[...,None]+(i-g[...,None])*s
def grade(i,s=.82,c=1.08):
    i=sat(i,s); x=np.clip(i/255,0,1); x=np.clip((x-.45)*c+.43,0,1); l=x.mean(2,keepdims=True)
    x=x+(1-l)**3*np.array([.030,.010,-.004],np.float32); return x*255
def aff(im,cx,cy,z,ox=W/2,oy=H/2,border=cv2.BORDER_REFLECT):
    M=np.float32([[z,0,ox-cx*z],[0,z,oy-cy*z]]); return cv2.warpAffine(im,M,(W,H),flags=cv2.INTER_CUBIC if z>1 else cv2.INTER_AREA,borderMode=border)
def srcimg(p,tall):  # hi-res working copy, lanczos + mild sharpen (no synthesis)
    def f():
        i=rd(p); k=tall/i.shape[0]; i=cv2.resize(i,None,fx=k,fy=k,interpolation=cv2.INTER_LANCZOS4) if k>1 else i
        b=cv2.GaussianBlur(i,(0,0),2.2); return cv2.addWeighted(i,1.45,b,-.45,0)
    return memo((p,tall),f)
def full(p,t,d,x0,x1,z0=1.02,z1=1.1,y=.5,**g):
    i=srcimg(p,1920); h,w=i.shape[:2]; k=t/d; z=z0+(z1-z0)*k; hw=W/2/z; cx=np.clip((x0+(x1-x0)*io(k))*w,hw,w-hw); cy=np.clip(y*h,H/2/z,h-H/2/z)
    return grade(aff(i,cx,cy,z).astype(np.float32),**g)
def band(p,t,d,tall,x0,x1,z0=1.0,z1=1.06,cyo=.46,**g):  # wide photo: feathered band over its own blurred extension
    i=srcimg(p,tall); h,w=i.shape[:2]; k=t/d; z=z0+(z1-z0)*k; hw=W/2/z; cx=np.clip((x0+(x1-x0)*io(k))*w,hw,w-hw)
    oy=H*cyo; fg=aff(i,cx,h/2,z,oy=oy).astype(np.float32)
    def bg():
        s=cv2.resize(rd(p),(270,480),interpolation=cv2.INTER_AREA); return cv2.resize(cv2.GaussianBlur(s,(0,0),16),(W,H)).astype(np.float32)*.38
    B=memo(("bg",p),bg); half=h*z/2; m=np.clip((half-np.abs(yy-oy))/90,0,1)[...,None]; m=m*m*(3-2*m)
    return grade(fg*m+B*(1-m),**g)
def parallax(i,D,cx,cy,z,ox,oy,ax,ay,border=cv2.BORDER_REFLECT):
    mx=((xx-ox)/z+cx).astype(np.float32); my=((yy-oy)/z+cy).astype(np.float32); d=cv2.remap(D,mx,my,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)-.45
    return cv2.remap(i,(mx+ax*d).astype(np.float32),(my+ay*d).astype(np.float32),cv2.INTER_CUBIC,borderMode=border)
def depth(n,shape): return memo(("d",n),lambda:cv2.GaussianBlur(cv2.resize(cv2.imread(f"up/{n}_d.png",0),shape[1::-1]).astype(np.float32)/255,(0,0),shape[1]/160))
# ---------- text
def txt(s,font,fill=(255,255,255),pad=30,stroke=0):
    def f():
        fo=F(*font); b=fo.getbbox(s,direction="rtl",language="ar",anchor="rs"); w=int(b[2]-b[0])+2*pad; asc=int(font[1]*1.25)+pad; h=asc+int(font[1]*.6)+pad
        im=Image.new("L",(w,h)); ImageDraw.Draw(im).text((w-pad-b[2],asc),s,font=fo,fill=255,direction="rtl",language="ar",anchor="rs",stroke_width=stroke); return np.asarray(im,np.float32)/255,asc,pad
    return memo((s,font,stroke),f)
def over(fr,a,x,y,col,op=1):
    x,y=int(round(x)),int(round(y)); h,w=a.shape; X0,Y0,X1,Y1=max(x,0),max(y,0),min(x+w,W),min(y+h,H)
    if X1<=X0 or Y1<=Y0 or op<=0: return
    m=a[Y0-y:Y1-y,X0-x:X1-x,None]*op; r=fr[Y0:Y1,X0:X1]; r[:]=r*(1-m)+np.array(col,np.float32)*m
def drop(fr,a,x,y,dx,dy,bl,op):   # true drop shadow: tight dark offset copy + softer falloff
    def f():
        p=cv2.copyMakeBorder(a,40,40,40,40,cv2.BORDER_CONSTANT); return np.clip(cv2.GaussianBlur(p,(0,0),bl)*1.35+cv2.GaussianBlur(p,(0,0),bl*3.2)*.8,0,1)
    over(fr,(f() if a.shape[0]>300 else memo(("ds",id(a),bl),f)),x-40+dx,y-40+dy,(0,0,0),op)
SUBY=1470
def subs(fr,T):
    for pi,p in enumerate(P):
        nx=P[pi+1][0][0] if pi+1<len(P) else END; end=min(nx,p[-1][0]+1.0)
        if p[0][0]<=T+1/60<end:
            size=94
            def lay(sz):
                ws=[txt(w.lstrip("*"),("ExtraBold" if w[0]=="*" else "Bold",sz)) for _,w in p]; return ws,[a.shape[1]-2*pd for a,_,pd in ws]
            ws,wd=lay(size); gap=22; tot=sum(wd)+gap*(len(wd)-1)
            if tot>880: size=int(size*880/tot); ws,wd=lay(size); tot=sum(wd)+gap*(len(wd)-1)
            fo=1-io((T-(end-.08))/.08) if end<nx-.01 else 1
            x=W/2+tot/2; vis=[t<=T+1/60 for t,_ in p]
            sh=memo(("sh",pi,sum(vis),size),lambda:shadow(p,ws,wd,gap,tot,vis))
            fr*=1-sh[...,None]*.55*fo
            for (t0,w),(a,asc,pd),wi in zip(p,ws,wd):
                if t0<=T+1/60:
                    e=ease((T-t0+2/30)/.12); drop(fr,a,x-wi-pd,SUBY-asc+(1-e)*16,6,8,3.2,.95*e*fo); over(fr,a,x-wi-pd,SUBY-asc+(1-e)*16,GOLD if w[0]=="*" else (255,255,255),e*fo)
                x-=wi+gap
            return
def shadow(p,ws,wd,gap,tot,vis):
    c=np.zeros((H,W),np.float32); x=W/2+tot/2
    for (a,asc,pd),wi,v in zip(ws,wd,vis):
        if v:
            x0,y0=int(x-wi-pd),SUBY-asc; xs=max(0,x0); q=a[:, xs-x0:][:, :W-xs]; c[y0:y0+a.shape[0],xs:xs+q.shape[1]]=np.maximum(c[y0:y0+a.shape[0],xs:xs+q.shape[1]],q)
        x-=wi+gap
    r=c[SUBY-220:SUBY+180]; r[:]=np.clip(cv2.GaussianBlur(r,(0,0),20)*1.7+cv2.GaussianBlur(r,(0,0),5)*1.1,0,1); return c
def tag(fr,t,d,lines,y=250):
    e=ease((t-.1)/.35)*(1-io((t-d+.15)/.15)); 
    if e<=0: return
    x=W-70; n=len(lines); cv2.rectangle(fr,(x+14,y-44),(x+18,int(y-44+(46*n+8)*e)),tuple(float(v) for v in GOLD),-1)
    for i,(s,sz,w) in enumerate(lines):
        a,asc,pd=txt(s,(w,sz)); xx0=x-a.shape[1]+pd+(1-e)*24; b=memo(("tb",s,sz),lambda:cv2.GaussianBlur(a,(0,0),7)); over(fr,np.clip(b*1.5,0,1),xx0,y+i*46-asc,(0,0,0),e*.75); drop(fr,a,xx0,y+i*46-asc,3,4,1.8,.95*e); over(fr,a,xx0,y+i*46-asc,(240,240,240) if i==0 else (200,205,210),e)
# ---------- scenes
def narr(fr,t,T,n):
    i=cv2.resize(fr,(W,H),interpolation=cv2.INTER_LANCZOS4); i=cv2.addWeighted(i,1.3,cv2.GaussianBlur(i,(0,0),1.6),-.3,0).astype(np.float32)
    o=sat(i,.94); o=np.clip((o/255-.5)*1.05+.485,0,1)*255; o*=.35+.65*np.clip(VIG*1.12,0,1)
    if 5.53<=T<8.5:
        m=cv2.imread(f"mat/{n:05d}.png",0); m=cv2.resize(m,(W,H),interpolation=cv2.INTER_CUBIC).astype(np.float32)[...,None]/255
        e=ease((T-7.10)/.35); dk=io((T-5.6)/.8)
        bgd=o*(1-.5*dk)
        if e>0:
            a,asc,pd=memo("y12",lambda:lat("2012",470)); z=1.12-.12*e+.02*(T-7.1); q=cv2.resize(a,None,fx=z,fy=z); g=memo(("y12g",),lambda:cv2.GaussianBlur(a,(0,0),30)); g=cv2.resize(g,None,fx=z,fy=z)
            over(bgd,g,W/2-q.shape[1]/2,500-q.shape[0]/2,(0,0,0),e*.5); drop(bgd,q.copy() if 0 else a if z==1 else q,W/2-q.shape[1]/2,500-q.shape[0]/2,12,16,9,.9*e); over(bgd,q,W/2-q.shape[1]/2,500-q.shape[0]/2,(235,240,245),e*.96)
        o=bgd*(1-m)+o*m
    if 38.6<=T<41.45:
        for nm,x0,t0,hh in (("faisaly",300,38.72,250),("wehdat",780,39.0,250)):
            e=ease((T-t0)/.4)*(1-io((T-41.2)/.2))
            if e>0: crest(o,nm,x0,330+(1-e)*30,hh,e)
    return o
def lat(s,sz):
    fo=F("ExtraBold",sz); b=fo.getbbox(s); im=Image.new("L",(b[2]-b[0]+80,b[3]-b[1]+80)); ImageDraw.Draw(im).text((40-b[0],40-b[1]),s,font=fo,fill=255); return np.asarray(im,np.float32)/255,0,0
def crest(fr,nm,cx,cy,hh,op):
    def f():
        i=cv2.imread(f"up/{nm}.png",-1); k=hh/i.shape[0]; i=i.astype(np.float32); a=i[...,3:]/255; i=np.dstack([i[...,:3]*a,a]); return cv2.resize(i,None,fx=k,fy=k,interpolation=cv2.INTER_AREA)
    i=memo(("cr",nm,hh),f); h,w=i.shape[:2]; x,y=int(cx-w/2),int(cy-h/2)
    gl=memo(("gl",nm,hh),lambda:cv2.GaussianBlur(cv2.copyMakeBorder(i[...,3],60,60,60,60,cv2.BORDER_CONSTANT),(0,0),18)); over(fr,np.clip(gl*1.3,0,1),x-60,y-60,(0,0,0),.55*op)
    r=fr[y:y+h,x:x+w]; r[:]=r*(1-i[...,3:]*op)+i[...,:3]*op
def crests(t,d):
    z=1.04+.05*t/d; s=io(t/.35)
    A=grade(aff(srcimg("arc/gh_8bd26336-6.jpg",1500),1100,330,z*1.25,W*.5,520).astype(np.float32),s=.75); B=grade(aff(srcimg("arc/k4.jpg",1500),330,560,z*1.5,W*.42,1400).astype(np.float32),s=.75)
    ln=960+(xx-W/2)*-.32; k=(yy-ln); m=np.clip(k/2+.5,0,1)[...,None]
    o=A*(1-m)*np.array([1.05,.8,.62],np.float32)*.62+B*m*np.array([.62,.85,.62],np.float32)*.62
    o+=np.clip(1-np.abs(k)/4,0,1)[...,None]*np.array(GOLD,np.float32)*.9
    for nm,t0,cx,cy,hh in (("faisaly",.30,W/2,560,470),("wehdat",.78,W/2,1150,440)):
        e=ease((t-t0)/.35)
        if e>0: crest(o,nm,cx+(1-e)*(60 if nm=="faisaly" else -60),cy,hh,e)
    return o
def wire(t,d):   # true 3-D bowl modelled on Amman Intl. Stadium's oval, perspective camera orbit
    S=np.zeros((H,W,3),np.float32); k=t/d; az=-.9+.75*io(k); el=.62-.16*k; R=11.5-3.2*io(k); 
    cam=np.array([R*math.cos(el)*math.cos(az),R*math.cos(el)*math.sin(az),R*math.sin(el)]); fw=-cam/np.linalg.norm(cam); rt=np.cross(fw,[0,0,1.]); rt/=np.linalg.norm(rt); up=np.cross(rt,fw)
    def pr(p):
        q=p-cam; z=q@fw; return np.stack([W/2+1500*(q@rt)/z,880-1500*(q@up)/z],1),z
    th=np.linspace(0,2*np.pi,121); grow=io(t/1.1); L=np.zeros((H,W),np.float32); GL=np.zeros((H,W),np.float32)
    def ln(p,c,w,buf=L):
        q,_=pr(p); cv2.polylines(buf,[np.round(q*8).astype(np.int32)],False,c,w,cv2.LINE_AA,3)
    n=int(121*grow)+1
    for j in range(13):
        s=j/12; ln(np.stack([(2.5+s*1.1)*np.cos(th),(1.75+s*1.0)*np.sin(th),s*.62*(1+.35*np.exp(-((th-np.pi*1.5)/.7)**2))*grow],1)[:n],.32+.4*(j in(0,12)),2 if j in(0,12) else 1)
    for a in th[:n:4]:
        ht=.62*(1+.35*math.exp(-((a-np.pi*1.5)/.7)**2)); ln(np.array([[2.5*math.cos(a),1.75*math.sin(a),0],[3.6*math.cos(a),2.75*math.sin(a),ht*grow]]),.4,1)
    for u in((-1.55,-1,1.55,-1),(1.55,-1,1.55,1),(1.55,1,-1.55,1),(-1.55,1,-1.55,-1),(0,-1,0,1)): ln(np.array([[u[0],u[1],0],[u[2],u[3],0.]]),.55*grow,2)
    ln(np.stack([.4*np.cos(th),.4*np.sin(th),0*th],1),.5*grow,2)
    glow=cv2.GaussianBlur(L,(0,0),9)*1.6; S+=(L[...,None]*np.array([235,205,170],np.float32)+glow[...,None]*np.array([150,90,40],np.float32))
    e=ease((T0:=t-1.40)/.55)  # "3D" extruded, rises from the pitch on the word
    if e>0:
        a=memo("3d",lambda:lat("3D",420)[0]); h,w=a.shape; asp=w/h; sz=1.95; ang=az+np.pi/2+.35-.35*io(T0/1.1); dx=np.array([math.cos(ang),math.sin(ang),0]); dn=np.array([-math.sin(ang),math.cos(ang),0]); 
        if dn@cam>0: dn=-dn
        nL=22
        for l in range(nL):
            off=dn*(.42*(1-l/(nL-1))); base=np.array([0,0,-1.5*(1-e)+.05])
            c=np.array([base+off-dx*sz*asp/2+[0,0,sz],base+off+dx*sz*asp/2+[0,0,sz],base+off+dx*sz*asp/2,base+off-dx*sz*asp/2]); q,_=pr(c)
            M=cv2.getPerspectiveTransform(np.float32([[0,0],[w,0],[w,h],[0,h]]),q.astype(np.float32)); m=cv2.warpPerspective(a,M,(W,H),flags=cv2.INTER_AREA)[...,None]*e
            col=np.array([70,150,205],np.float32)*(.25+.35*l/nL) if l<nL-1 else np.array([150,215,250],np.float32); S=S*(1-m)+col*m
    S+=np.array([26,15,9],np.float32)*VIG; return S*(1-io((t-d+.32)/.3))
def tifo(t,d):
    p="w/tifo.jpg"; i=memo("tf",lambda:(lambda a:cv2.addWeighted(a,1.35,cv2.GaussianBlur(a,(0,0),2.4),-.35,0))(cv2.resize(rd(p),None,fx=3,fy=3,interpolation=cv2.INTER_LANCZOS4))); h,w=i.shape[:2]; D=depth("tifo",i.shape)
    k=io(t/d); kk=ease(t/1.0); push=io((t-1.55)/2.6)
    z=(W/w)*(1.16-.10*kk+.62*push); cx=w*(.5-.018*push); cy=h*(.5-.03*push); oy=860
    ax=30*(k-.5)*2; ay=-14*(k-.5)
    fg=parallax(i,D,cx,cy,z,W/2,oy,ax,ay).astype(np.float32)      # colours untouched
    bg=memo("tfb",lambda:cv2.resize(cv2.GaussianBlur(cv2.resize(rd(p)[:, 120:560],(270,480)),(0,0),14),(W,H)).astype(np.float32)*.20)
    top,bot=oy-cy*z,oy+(h-cy)*z; m=np.clip(np.minimum(yy-top,bot-yy)/26,0,1)[...,None]
    o=fg*m+bg*VIG*(1-m); o=o+max(0,1-t/.22)**2*np.array([120,130,140],np.float32); return o
def stad(t,d):
    i=memo("st",lambda:rd("up/stadium.png")); h,w=i.shape[:2]; D=depth("stadium",i.shape); k=t/d; z=1.0+.16*io(k); cx=w*(.50+.01*k); cy=h*.485; cy=np.clip(cy,H/2/z,h-H/2/z)
    return grade(parallax(i,D,cx,cy,z,W/2,H/2,26*(k-.5),40*(k-.5)).astype(np.float32),s=.95,c=1.05)
def scene(n,fr):
    T=n/FPS; ci=max(j for j,(c,_) in enumerate(CUTS) if round(c*30)<=n); c,nm=CUTS[ci]; e=CUTS[ci+1][0] if ci+1<len(CUTS) else END; t=T-round(c*30)/30; d=e-c
    return draw(nm,t,d,T,n,fr),nm,t,d,ci
AJ="عبر الجزيرة نت — مواقع التواصل"; GH="تصوير: أمجد الطويل — الغد"
TAGS={"aerial":[("ستاد عمّان الدولي",38,"Bold"),("الثمانينات — Freedom's Falcon / CC BY-SA 2.5",30,"Medium")],"night":[("من مدرجات الملاعب الأردنية",38,"Bold"),(AJ,30,"Medium")],"flare":[("قمة الفيصلي والوحدات 2022",38,"Bold"),(GH,30,"Medium")],
"d9e1":[("تيفو لألتراس الفيصلي",38,"Bold"),(AJ,30,"Medium")],"staad":[("ستاد عمّان الدولي",38,"Bold"),("تصوير: Rami Tarawneh / CC BY-SA 4.0",30,"Medium")],"duel":[("قمة الفيصلي والوحدات 2022",38,"Bold"),(GH,30,"Medium")],
"k1":[("تيفو في الملاعب الأردنية",38,"Bold"),("المصدر: كووورة",30,"Medium")],"f995":[("جماهير الفيصلي",38,"Bold"),("تصوير: أحمد أبو دلو — عبر الجزيرة نت",30,"Medium")],"spidey":[("تيفو سبايدرمان — جماهير الوحدات",38,"Bold"),("المصدر: صحيفة الغد، 2018",30,"Medium")],
"tifo":[("بحسب تقرير الجزيرة نت",40,"Bold"),("14 كانون الأول 2019",30,"Medium")],"derby":[("قمة الفيصلي والوحدات 2022",38,"Bold"),(GH,30,"Medium")],"stadium":[("ستاد عمّان الدولي",42,"Bold")]}
def draw(nm,t,d,T,n,fr):
    if nm=="N": return narr(fr,t,T,n)
    if nm=="aerial": return full("arc/c_aerial80.jpg",t,d,.42,.52,1.0,1.14,s=.7)
    if nm=="night": return full("arc/aj_6973.jpg",t,d,.50,.30,1.0,1.06,s=.9)
    if nm=="flare": return full("arc/gh_c3630d8b-8.jpg",t,d,.52,.60,1.16,1.0,s=.95)
    if nm=="d9e1": return band("arc/aj_d9e1.jpg",t,d,1180,.42,.66)
    if nm=="staad": return full("arc/c_staad.jpg",t,d,.70,.80,1.0,1.05,s=.75,c=1.15)
    if nm=="duel": return band("arc/gh_8bd26336-2.jpg",t,d,1240,.50,.56,1.0,1.08,s=.92)
    if nm=="crests": return crests(t,d)
    if nm=="k1": return band("arc/k1.jpg",t,d,1130,.25,.72,s=.92)
    if nm=="f995": return band("arc/aj_f995.jpg",t,d,1260,.60,.38,cyo=.515,s=.88)
    if nm=="spidey": return band("arc/k4.jpg",t,d,1150,.22,.62,s=.9)
    if nm=="wire": return wire(t,d)
    if nm=="black": return np.zeros((H,W,3),np.float32)
    if nm=="tifo": return tifo(t,d)
    if nm=="derby": return band("arc/gh_8bd26336-4.jpg",t,d,1130,.50,.54,1.0,1.07,s=.94)
    if nm=="stadium": return stad(t,d)
def frame(n,fr):
    T=n/FPS; o,nm,t,d,ci=scene(n,fr); o=o.astype(np.float32).copy()
    if ci>0 and t<.2 and nm not in("tifo","black","wire") and CUTS[ci-1][1]!="black":   # short dissolve + push blur
        pc,pn=CUTS[ci-1]; pd=round(CUTS[ci][0]*30)/30-round(pc*30)/30; q=draw(pn,pd+t,pd+.25,T,n,fr); k=io((t+1/30)/.2); o=q*(1-k)+o*k
    if nm!="N":
        if nm not in("tifo","wire"): o*=VIG
        o*=(BOT*TOPG) if nm not in("tifo",) else 1
    if nm!="N" and nm!="black": o+=GR[n%6]*(1 if nm!="tifo" else .5)
    if nm in TAGS: tag(o,t,d,TAGS[nm])
    if nm!="black": subs(o,T)
    if T<.25: o*=.25+.75*io((T+.03)/.25)
    if T>END-.45: o*=1-io((T-END+.45)/.42)
    return np.clip(o,0,255).astype(np.uint8)
def rdr(a,b):
    p=subprocess.Popen(["ffmpeg","-v","error","-ss",f"{max(0,a/FPS-1e-4):.5f}","-i","w/src.mp4","-frames:v",str(b-a),"-f","rawvideo","-pix_fmt","bgr24","-"],stdout=subprocess.PIPE)
    for n in range(a,b):
        q=p.stdout.read(720*1280*3); 
        if len(q)==720*1280*3: L=np.frombuffer(q,np.uint8).reshape(1280,720,3)
        yield n,L
if __name__=="__main__":
    if sys.argv[1]=="still":
        for n in map(int,sys.argv[2].split(",")):
            for m,f in rdr(n,n+1): cv2.imwrite(f"st/{n:04d}.jpg",cv2.resize(frame(n,f),None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA))
    else:
        a,b,out=int(sys.argv[2]),int(sys.argv[3]),sys.argv[4]
        e=subprocess.Popen(f"ffmpeg -v error -y -f rawvideo -pix_fmt bgr24 -s {W}x{H} -r 30 -i - -vf scale=out_color_matrix=bt709:out_range=tv,format=yuv420p -c:v libx264 -preset veryfast -crf 10 -colorspace bt709 -color_primaries bt709 -color_trc bt709 {out}".split(),stdin=subprocess.PIPE)
        for n,f in rdr(a,b): e.stdin.write(frame(n,f).tobytes())
        e.stdin.close(); print(out,e.wait())
