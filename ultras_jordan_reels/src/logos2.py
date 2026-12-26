import cv2,numpy as np
def up(a,k): return cv2.resize(a,None,fx=k,fy=k,interpolation=cv2.INTER_LANCZOS4)
def ell(m,): return cv2.GaussianBlur(m,(0,0),1.5)
a=cv2.imread("th/bOQ73BwcxWQ.hq1.jpg")[2:]; a=up(a,3); H,W=a.shape[:2]
nw=(a.min(2)<215).astype(np.uint8)
nw=cv2.morphologyEx(nw,cv2.MORPH_CLOSE,np.ones((9,9)))
# keep only region: fill holes from outside
ff=np.zeros((H+2,W+2),np.uint8); t=nw.copy()
for s in [(110,10),(1180,10),(110,700),(1180,500),(110,1050),(1195,1000)]:
  if t[s[1],s[0]]==0: cv2.floodFill(t,ff,s,2)
m=(t!=2).astype(np.uint8); m[:,:105]=0; m[:,1325:]=0
n,l,st,_=cv2.connectedComponentsWithStats(m); m=(l==1+np.argmax(st[1:,4])).astype(np.uint8)*255
# drop overlay-text overhang outside ring
yy,xx=np.mgrid[:H,:W]; 
ys,xs=np.where(m>0); print(xs.min(),xs.max(),ys.min(),ys.max())
m=ell(cv2.erode(m,np.ones((5,5))))
cv2.imwrite("as/L_greens.png",np.dstack([a,m])[:,150:1330])
a=up(cv2.imread("th/VigGs8zwyq0.hq1.jpg"),3); c=a[270:880,30:740]
b=(c.max(2)>45).astype(np.uint8); b=cv2.morphologyEx(b,cv2.MORPH_CLOSE,cv2.getStructuringElement(2,(61,61)))
n,l,st,_=cv2.connectedComponentsWithStats(b); b=(l==1+np.argmax(st[1:,4])).astype(np.uint8)*255
cs,_=cv2.findContours(b,0,2); cv2.drawContours(b,cs,-1,255,-1)
cv2.imwrite("as/L_ugk.png",np.dstack([c,ell(b)]))
a=up(cv2.imread("th/oM2P6Dr0Esw.hqdefault.jpg"),4); c=a[330:1040,640:1230]
hsv=cv2.cvtColor(c,cv2.COLOR_BGR2HSV); f=c.astype(int)
red=((f[...,2]-f[...,1]>45)&(f[...,1]<90))|(c.max(2)<70)
m=(~red).astype(np.uint8); m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,cv2.getStructuringElement(2,(41,41)))
n,l,st,_=cv2.connectedComponentsWithStats(m); m=(l==1+np.argmax(st[1:,4])).astype(np.uint8)
cs,_=cv2.findContours(m,0,2); m[:]=0; cv2.drawContours(m,cs,-1,1,-1); m=cv2.morphologyEx(m,cv2.MORPH_OPEN,np.ones((9,9)))*255
cv2.imwrite("as/L_uf.png",np.dstack([c,ell(m.astype(np.uint8))]))
w=np.full((620,2000,3),(70,90,60),np.uint8)
def put(p,x):
  i=cv2.imread(p,-1);k=600/max(i.shape[:2]);i=cv2.resize(i,None,fx=k,fy=k);h,ww=i.shape[:2]
  al=i[...,3:]/255.; w[0:h,x:x+ww]=i[...,:3]*al+w[0:h,x:x+ww]*(1-al)
put("as/L_greens.png",0);put("as/L_ugk.png",620);put("as/L_uf.png",1240)
cv2.imwrite("prev/l2.png",w)
