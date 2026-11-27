import onnxruntime as ort, numpy as np, cv2, subprocess, sys
S=sys.argv[1]; F=sys.argv[2]
so=ort.SessionOptions(); so.intra_op_num_threads=4
s=ort.InferenceSession(S+'/models/onnx/model.onnx',so,providers=['CPUExecutionProvider'])
p=subprocess.Popen(['ffmpeg','-v','error','-i',F,'-vf','scale=384:672','-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE)
i=0; prev=None
while True:
    b=p.stdout.read(384*672*3)
    if len(b)<384*672*3: break
    x=np.frombuffer(b,np.uint8).reshape(672,384,3).astype(np.float32)/255
    x=((x-0.5)/0.5).transpose(2,0,1)[None]
    m=s.run(None,{'input':x})[0][0,0]
    if prev is not None: m=0.6*m+0.4*prev   # temporal smoothing
    prev=m
    cv2.imwrite(f'{S}/mattes/{i:05d}.png',(np.clip(m,0,1)*255).astype(np.uint8)); i+=1
print('done',i)
