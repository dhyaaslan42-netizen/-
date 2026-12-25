import onnxruntime as ort,numpy as np,cv2,subprocess
so=ort.SessionOptions(); so.intra_op_num_threads=2
s=ort.InferenceSession("m/modnet.onnx",so,providers=["CPUExecutionProvider"])
# frames 160..262 (year title) 
a,b=160,262
p=subprocess.run(f"ffmpeg -v error -i w/src.mp4 -vf select='between(n\\,{a}\\,{b})',scale=576:1024 -vsync 0 -f rawvideo -pix_fmt rgb24 -",shell=True,capture_output=True).stdout
X=np.frombuffer(p,np.uint8).reshape(-1,1024,576,3); prev=None
for i,f in enumerate(X):
    x=((f.astype("f4")/255-.5)/.5).transpose(2,0,1)[None]; m=s.run(None,{"input":x})[0][0,0]
    prev=m if prev is None else .7*m+.3*prev
    cv2.imwrite(f"mat/{a+i:05d}.png",(np.clip(prev,0,1)*255).astype(np.uint8))
print(len(X))
