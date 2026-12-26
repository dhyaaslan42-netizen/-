import cv2,numpy as np
def up(a,k): return cv2.resize(a,None,fx=k,fy=k,interpolation=cv2.INTER_LANCZOS4)
def fill_mask(a,seeds,tol):
  m=np.zeros((a.shape[0]+2,a.shape[1]+2),np.uint8)
  for s in seeds: cv2.floodFill(a.copy(),m,s,0,(tol,)*3,(tol,)*3,4|(255<<8)|cv2.FLOODFILL_MASK_ONLY)
  return 255-m[1:-1,1:-1]
a=up(cv2.imread("th/bOQ73BwcxWQ.hq1.jpg"),3)
b=a[6:,110:1310]; s=[(15,20),(1150,20),(15,1000),(1180,900)]
m=fill_mask(b.copy(),s,6)
n,l,st,_=cv2.connectedComponentsWithStats(m); m=(l==1+np.argmax(st[1:,4])).astype(np.uint8)*255
m=cv2.GaussianBlur(cv2.erode(m,np.ones((5,5))),(0,0),1.5)
cv2.imwrite("as/L_greens.png",np.dstack([b,m]))
a=cv2.imread("as/VigGs8zwyq0.hq1.png"); print(a.shape)
a=up(cv2.imread("th/VigGs8zwyq0.hq1.jpg"),3); c=a[330:740,60:760]
m=np.clip((c.max(2).astype(float)-20)*3,0,255)
cv2.imwrite("as/L_ugk.png",np.dstack([c,m.astype(np.uint8)]))
a=up(cv2.imread("th/oM2P6Dr0Esw.hqdefault.jpg"),4); 
c=a[330:960,640:1230]; cv2.imwrite("prev/uf.png",c)
w=np.zeros((1000,2000,3),np.uint8)+60
def put(p,x):
  i=cv2.imread(p,-1);k=500/max(i.shape[:2]);i=cv2.resize(i,None,fx=k,fy=k);h,ww=i.shape[:2]
  al=i[...,3:]/255. if i.shape[2]==4 else 1; w[0:h,x:x+ww]=i[...,:3]*al+w[0:h,x:x+ww]*(1-al)
put("as/L_greens.png",0);put("as/L_ugk.png",520);put("prev/uf.png",1040)
import glob
for k,p in enumerate(sorted(glob.glob("/root/.claude/uploads/*/*.png"))):
  i=cv2.imread(p,-1); cv2.imwrite(f"as/L_{'faisaly' if 'a6c5' in p else 'wehdat'}.png",i)
put("as/L_faisaly.png",1500); w=w[:560]; cv2.imwrite("prev/l2.png",w)
