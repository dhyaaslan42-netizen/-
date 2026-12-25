# decode footage to 1080x1920 raw arrays (voice clip untouched except scaling)
import subprocess
for i,o in(('../src/a.mp4','a.npy'),('../src/b.mov','b.npy')):
    import numpy as np
    p=subprocess.run(['ffmpeg','-v','error','-i',i,'-vf','fps=30','-pix_fmt','rgb24','-f','rawvideo','-'],capture_output=True).stdout
    np.save(o,np.frombuffer(p,'u1').reshape(-1,1280,720,3)); print(o,len(p)//(1280*720*3))
