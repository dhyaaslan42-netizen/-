import sys,importlib,subprocess,numpy as np,os
v=sys.argv[1];a,z=int(sys.argv[2]),int(sys.argv[3]);M=importlib.import_module(f"v{v}")
p=subprocess.Popen(f"ffmpeg -v error -y -f rawvideo -pix_fmt bgr24 -s 1080x1920 -r 30 -i - -vf scale=out_color_matrix=bt709:out_range=tv -c:v libx264 -preset veryfast -crf 10 -pix_fmt yuv420p -threads 1 part_{v}_{a:05d}.mp4",shell=True,stdin=subprocess.PIPE)
for n in range(a,min(z,M.C.n)): p.stdin.write(np.ascontiguousarray(M.frame(n)).tobytes())
p.stdin.close();sys.exit(p.wait())
