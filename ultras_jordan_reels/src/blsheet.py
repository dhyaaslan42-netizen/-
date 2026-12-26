from PIL import Image
import sys
W=Image.new("RGB",(2160,1100),(60,30,60));x=0;y=0
for n in sys.argv[1:]:
  try:a=Image.open(f"bl/{n}.png").convert("RGBA")
  except Exception as e:print(e);continue
  a.thumbnail((360,540))
  if x+360>2160:x=0;y+=550
  W.paste(a,(x,y),a);x+=360
W.save("prev/bl.png")
