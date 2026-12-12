"""Reel cover 1080x1920: 1970 archive (top, B&W) -> modern stands (bottom, colour)."""
import sys, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter
ROOT = "/home/user/-/wehdat_part1"
W, H = 1080, 1920
FONT = f"{ROOT}/05_graphics/fonts/Cairo.ttf"
frame = sys.argv[1]; out = sys.argv[2]

def cover(img, w, h, cx=0.5, cy=0.5):
    s = max(w / img.width, h / img.height)
    img = img.resize((round(img.width * s), round(img.height * s)), Image.LANCZOS)
    x = int((img.width - w) * cx); y = int((img.height - h) * cy)
    return img.crop((x, y, x + w, y + h))

# bottom: modern stands, full frame, warmed slightly
mod = cover(Image.open(frame).convert("RGB"), W, H, 0.5, 0.62)
mod = mod.filter(ImageFilter.UnsharpMask(2, 60, 2))
m = np.asarray(mod).astype(np.float32) / 255
m = np.clip((m - 0.5) * 1.12 + 0.5, 0, 1)                 # contrast
# top: archive in B&W with sepia lift
arc = Image.open(f"{ROOT}/02_archival_photos/A1_unrwa_1970_wehdat_camp_GeorgeNehmeh.jpg").convert("L")
arc = cover(arc.convert("RGB"), W, 860, 0.85, 0.5)
a = np.asarray(arc).astype(np.float32) / 255
a = np.clip((a - 0.5) * 1.15 + 0.5, 0, 1) * np.array([1.0, 0.96, 0.88])
canvas = m.copy()
# diagonal blend boundary
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
edge = 800 + (xx - W / 2) * -0.12
alpha = np.clip((edge - yy) / 90 + 0.5, 0, 1)[..., None]
top = np.zeros_like(m); top[:860] = a
canvas = canvas * (1 - alpha) + top * alpha
# vignette + central dark band for the title
d = np.sqrt(((xx - W/2) / W) ** 2 + ((yy - H/2) / H) ** 2)
canvas *= (1 - 0.55 * np.clip(d - 0.25, 0, 1) ** 1.3)[..., None]
band = np.exp(-((yy - 1010) / 260) ** 2)[..., None]
canvas *= 1 - 0.55 * band
img = Image.fromarray((np.clip(canvas, 0, 1) * 255).astype(np.uint8))

# red seam line along the boundary
dr = ImageDraw.Draw(img)
dr.line([(0, 800 + W/2*0.12), (W, 800 - W/2*0.12)], fill=(227, 28, 36), width=8)

def text_layer(txt, size, wt, fill, cx, cy, stroke=0, glow=None):
    f = ImageFont.truetype(FONT, size, layout_engine=ImageFont.Layout.RAQM)
    f.set_variation_by_axes([wt])
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    bb = d.textbbox((0, 0), txt, font=f, direction="rtl", stroke_width=stroke)
    x = cx - (bb[0] + bb[2]) / 2; y = cy - (bb[1] + bb[3]) / 2
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sh).text((x + 6, y + 10), txt, font=f, fill=(0, 0, 0, 200), direction="rtl", stroke_width=stroke)
    sh = sh.filter(ImageFilter.GaussianBlur(14))
    if glow:
        g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(g).text((x, y), txt, font=f, fill=glow, direction="rtl", stroke_width=stroke)
        sh = Image.alpha_composite(sh, g.filter(ImageFilter.GaussianBlur(22)))
    d.text((x, y), txt, font=f, fill=fill, direction="rtl", stroke_width=stroke, stroke_fill=(0, 0, 0))
    return Image.alpha_composite(sh, lay), bb

img = img.convert("RGBA")
for txt, size, wt, fill, cy, st, glow in [
    ("الوحدات", 250, 1000, (41, 199, 107, 255), 900, 4, (0, 140, 70, 170)),
    ("من وين بلّشت الحكاية؟", 92, 900, (255, 255, 255, 255), 1105, 2, None),
]:
    lay, _ = text_layer(txt, size, wt, fill, W / 2, cy, st, glow)
    img = Image.alpha_composite(img, lay)

# red badge "الجزء 1"
f = ImageFont.truetype(FONT, 64, layout_engine=ImageFont.Layout.RAQM); f.set_variation_by_axes([900])
d = ImageDraw.Draw(img)
bb = d.textbbox((0, 0), "الجزء 1", font=f, direction="rtl")
bw, bh = bb[2] - bb[0] + 70, 104
bx, by = (W - bw) // 2, 1215
d.rounded_rectangle([bx, by, bx + bw, by + bh], 18, fill=(227, 28, 36, 255))
d.text((W / 2 - (bb[0] + bb[2]) / 2, by + bh / 2 - (bb[1] + bb[3]) / 2), "الجزء 1", font=f, fill="white", direction="rtl")
img.convert("RGB").save(out, quality=95)
print("ok", out)
