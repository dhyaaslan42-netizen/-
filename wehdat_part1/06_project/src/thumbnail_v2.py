"""Reel cover v2 1080x1920: speaker frame (untouched, face clear of text) + title + 1970 -> today strip."""
import sys, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
ROOT = "/home/user/-/wehdat_part1"
W, H = 1080, 1920
FONT = f"{ROOT}/05_graphics/fonts/Cairo.ttf"
speaker, stands, out = sys.argv[1:4]

def cover(img, w, h, cx=0.5, cy=0.5):
    s = max(w / img.width, h / img.height)
    img = img.resize((round(img.width * s), round(img.height * s)), Image.LANCZOS)
    x = int((img.width - w) * cx); y = int((img.height - h) * cy)
    return img.crop((x, y, x + w, y + h))

f32 = lambda im: np.asarray(im.convert("RGB")).astype(np.float32) / 255
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)

sp = Image.open(speaker).convert("RGB")               # speaker: 1.25x punch-in for the cover, background untouched
Z = 1.25; cw, ch = W / Z, H / Z; x0 = (W - cw) / 2; y0 = 300 / Z * 1.0 + 60
sp = sp.resize((W, H), Image.LANCZOS, box=(x0, y0, x0 + cw, y0 + ch))
base = f32(sp)
# bottom strip: 1970 archive (B&W, left) | today's stands (colour, right)
SH = 500; Y0 = H - SH
ar = Image.open(f"{ROOT}/02_archival_photos/A1_unrwa_1970_wehdat_camp_GeorgeNehmeh.jpg").convert("L").convert("RGB")
ar = ar.resize((round(ar.width * 0.95), round(ar.height * 0.95)), Image.LANCZOS)
arc = Image.new("RGB", (W, SH)); arc.paste(ar.crop((330, 110, 330 + W, 110 + SH)), (0, 0))
a = np.clip((f32(arc) - 0.5) * 1.15 + 0.5, 0, 1) * np.array([1.0, 0.96, 0.88])
stI = Image.open(stands).convert("RGB").resize((W, round(1280 * W / 720)), Image.LANCZOS)
cyS = int(float(sys.argv[4]) * stI.height) if len(sys.argv) > 4 else 1000
st = f32(stI.crop((0, cyS - SH // 2, W, cyS + SH // 2)).filter(ImageFilter.UnsharpMask(2, 60, 2)))
st = np.clip((st - 0.5) * 1.1 + 0.5, 0, 1)
ly, lx = yy[Y0:] - Y0, xx[Y0:]
seam = W / 2 + (ly - SH / 2) * 0.35                   # diagonal seam
m = np.clip((lx - seam) / 6 + 0.5, 0, 1)[..., None]
strip = a * (1 - m) + st * m
canvas = base.copy()
fade = np.clip((yy - (Y0 - 40)) / 220, 0, 1)[..., None]
full_strip = np.zeros_like(base); full_strip[Y0:] = strip
canvas = canvas * (1 - fade) + full_strip * fade
# dark gradient behind the title (below the chin at ~y 960)
g = np.clip((yy - 840) / 200, 0, 1) * (1 - np.clip((yy - 1440) / 160, 0, 1) * 0.55)
canvas *= (1 - 0.82 * g)[..., None]
img = Image.fromarray((np.clip(canvas, 0, 1) * 255).astype(np.uint8)).convert("RGBA")
d = ImageDraw.Draw(img)
# red seam line
d.line([(seam[0, 0], Y0), (seam[-1, 0], H)], fill=(227, 28, 36, 255), width=8)

def font(size, wt):
    f = ImageFont.truetype(FONT, size, layout_engine=ImageFont.Layout.RAQM); f.set_variation_by_axes([wt]); return f

def text(img, txt, f, fill, cy, stroke=0, glow=None, cx=W / 2):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dl = ImageDraw.Draw(lay)
    bb = dl.textbbox((0, 0), txt, font=f, direction="rtl", stroke_width=stroke)
    x = cx - (bb[0] + bb[2]) / 2; y = cy - (bb[1] + bb[3]) / 2
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sh).text((x + 6, y + 10), txt, font=f, fill=(0, 0, 0, 210), direction="rtl", stroke_width=stroke)
    sh = sh.filter(ImageFilter.GaussianBlur(14))
    if glow:
        gl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(gl).text((x, y), txt, font=f, fill=glow, direction="rtl", stroke_width=stroke)
        sh = Image.alpha_composite(sh, gl.filter(ImageFilter.GaussianBlur(24)))
    dl.text((x, y), txt, font=f, fill=fill, direction="rtl", stroke_width=stroke, stroke_fill=(0, 0, 0))
    return Image.alpha_composite(img, Image.alpha_composite(sh, lay))

img = text(img, "الوحدات", font(230, 1000), (41, 199, 107, 255), 1035, 4, (0, 140, 70, 170))
img = text(img, "من وين بلّشت الحكاية؟", font(88, 900), (255, 255, 255, 255), 1210, 2)
# red badge
d = ImageDraw.Draw(img); f = font(60, 900)
bb = d.textbbox((0, 0), "الجزء 1", font=f, direction="rtl")
bw, bh = bb[2] - bb[0] + 70, 98; bx, by = (W - bw) // 2, 1285
d.rounded_rectangle([bx, by, bx + bw, by + bh], 18, fill=(227, 28, 36, 255))
d.text((W / 2 - (bb[0] + bb[2]) / 2, by + bh / 2 - (bb[1] + bb[3]) / 2), "الجزء 1", font=f, fill="white", direction="rtl")
img.convert("RGB").save(out, quality=95)
print("ok", out)
