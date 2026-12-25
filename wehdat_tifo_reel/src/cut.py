import numpy as np,cv2,onnxruntime as ort,sys
A=np.load('a.npy',mmap_mode='r'); i=int(sys.argv[1]); im=np.ascontiguousarray(A[i])[280:1280]   # crop keeps head+body large for the matte
s=ort.InferenceSession('../tools/bn.onnx',providers=['CPUExecutionProvider']); x=cv2.resize(im,(1024,1024),interpolation=cv2.INTER_CUBIC).astype('f4')/255
x=((x-[.485,.456,.406])/[.229,.224,.225]).astype('f4').transpose(2,0,1)[None]
o=s.run(None,{s.get_inputs()[0].name:x})[-1][0,0]; o=1/(1+np.exp(-o)) if o.min()<-.01 or o.max()>1.01 else o
a=cv2.resize(o,(720,1000),interpolation=cv2.INTER_LINEAR); np.save('cut_a.npy',a); np.save('cut_im.npy',im)
p=im*a[...,None]+np.array([120,130,120])*(1-a[...,None]); cv2.imwrite('cut.jpg',p[...,::-1])
