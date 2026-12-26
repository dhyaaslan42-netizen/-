import sys,importlib,cv2,numpy as np
from multiprocessing import Pool
v=sys.argv[1]; M=importlib.import_module(v)
def g(t):
  F=M.frame(int(t*30)); F=F.copy(); cv2.putText(F,f"{t:.2f}",(20,70),0,2,(0,255,255),4); return cv2.resize(F,(270,480),interpolation=cv2.INTER_AREA)
if __name__=="__main__":
  S=M.SC; ts=[]
  for k,s in enumerate(S):
    e=S[k+1][0] if k+1<len(S) else M.C.dur
    if s[1] is M.head and k%3: continue
    ts.append(s[0]+(e-s[0])*.72)
  if len(sys.argv)>2: ts=[float(x) for x in sys.argv[2:]]
  with Pool(4) as p: I=p.map(g,ts)
  c=8; I+=[np.zeros_like(I[0])]*(-len(I)%c); cv2.imwrite(f"prev/{v}.jpg",np.vstack([np.hstack(I[i:i+c]) for i in range(0,len(I),c)]))
