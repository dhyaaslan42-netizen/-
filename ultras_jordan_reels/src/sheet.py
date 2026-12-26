import sys,glob,os
from PIL import Image,ImageDraw
ids=sys.argv[2:];W=Image.new("RGB",(4*400,len(ids)*240),(20,20,20));d=ImageDraw.Draw(W)
for r,i in enumerate(ids):
  for c,q in enumerate(["hqdefault","hq1","hq2","hq3"]):
    p=f"th/{i}.{q}.jpg"
    if os.path.exists(p):
      a=Image.open(p).convert("RGB");a.thumbnail((400,240));W.paste(a,(c*400,r*240))
  mx=glob.glob(f"th/{i}.max*"); d.text((4,r*240+4),i+" mx%d"%len(mx),fill=(255,255,0),stroke_width=2,stroke_fill=0)
W.save(sys.argv[1])
