import cv2,numpy as np,glob,os
from PIL import Image
def trim(p):
  a=cv2.imread(p); g=a.max(2); r=np.where(g.mean(1)>14)[0]; c=np.where(g.mean(0)>14)[0]
  if len(r)<20 or len(c)<20: return a
  m=3; return a[r[0]+m:r[-1]-m,c[0]+m:c[-1]-m]
for p in glob.glob("th/*.jpg"):
  n=os.path.basename(p)[:-4]; cv2.imwrite(f"as/{n}.png",trim(p))
# logos -> RGBA
def save(n,rgb,al): 
  o=np.dstack([rgb,(np.clip(al,0,1)*255).astype(np.uint8)]); cv2.imwrite(f"as/L_{n}.png",o)
a=cv2.imread("th/bOQ73BwcxWQ.hq1.jpg"); g=(255-a.min(2)); 
print("greens",a.shape)
m=(g>40).astype(np.uint8); m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((7,7))); 
