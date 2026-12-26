import subprocess,numpy as np,os,json
for n,p in(("c","in/c.mp4"),("a","in/a.mov"),("b","in/b.mov")):
  vf="fps=30,scale=720:1280:flags=lanczos:force_original_aspect_ratio=increase,crop=720:1280,setsar=1" 
  subprocess.run(f"ffmpeg -v error -y -i {p} -vf '{vf}' -an -pix_fmt bgr24 -f rawvideo mm_{n}.raw",shell=True)
  print(n,os.path.getsize(f"mm_{n}.raw")/(720*1280*3))
