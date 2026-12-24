import cv2,numpy as np,onnxruntime as ort,sys
so=ort.SessionOptions(); so.intra_op_num_threads=2
s=ort.InferenceSession("m/sr4.onnx",so,providers=["CPUExecutionProvider"])
def up(im,t=192,p=12):
    h,w=im.shape[:2]; P=cv2.copyMakeBorder(im,p,p+t,p,p+t,cv2.BORDER_REFLECT); out=np.zeros((h*4,w*4,3),np.float32)
    for y in range(0,h,t):
        for x in range(0,w,t):
            q=P[y:y+t+2*p,x:x+t+2*p,::-1].astype(np.float32)/255
            o=s.run(None,{"input":q.transpose(2,0,1)[None].copy()})[0][0].transpose(1,2,0)[p*4:-p*4,p*4:-p*4,::-1]
            hh=min(t*4,h*4-y*4); ww=min(t*4,w*4-x*4); out[y*4:y*4+hh,x*4:x*4+ww]=o[:hh,:ww]
    return np.clip(out*255,0,255)
pass
pass
for n in ("faisaly","wehdat"):
    r=cv2.imread(f"w/{n}.png",-1)
    if r.shape[2]==4: a=r[...,3]; b=r[...,:3].astype(float)*(a[...,None]/255.)+255*(1-a[...,None]/255.); b=b.astype(np.uint8)
    else: b=r; a=np.full(r.shape[:2],255,np.uint8)
    print(n,r.shape,a.min(),a[0,0]); O=up(b); A=cv2.resize(a,None,fx=4,fy=4,interpolation=cv2.INTER_CUBIC)
    cv2.imwrite(f"up/{n}.png",np.dstack([O.astype(np.uint8),A]))
