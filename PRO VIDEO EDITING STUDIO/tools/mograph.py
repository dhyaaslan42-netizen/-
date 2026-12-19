#!/usr/bin/env python3
"""Motion-graphics engine — parametric, editable templates (Arabic RTL-safe via Pillow + libraqm).

Every template is a class driven by a params dict (text, colours, fonts, position, timing),
so the SAME JSON block can be:
  1) composited inside a studio render (tools/studio.py), or
  2) exported as an ALPHA clip (.mov, QuickTime Animation/qtrle, RGBA) for Premiere / Resolve / FCP / CapCut:
     python3 tools/mograph.py render 10_MOTION_GRAPHICS/templates/lower_third.json out.mov
     python3 tools/mograph.py preview lower_third --text "كريم بنزيمة" --sub "مهاجم ريال مدريد" out.mp4
     python3 tools/mograph.py list

Arabic rules enforced here: text is shaped by libraqm (HarfBuzz + FriBiDi) -> letters stay joined,
word order stays correct, direction='rtl' alignment is right-anchored, numbers keep LTR order.
"""
import argparse, json, math, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, features

STUDIO = Path(__file__).resolve().parent.parent
FONTS = STUDIO / "06_FONTS"
assert features.check("raqm"), "Pillow must be built with libraqm for Arabic shaping"

# --------------------------------------------------------------------------- fonts
FONT_ALIASES = {
    # role-based aliases (see 06_FONTS/FONT_GUIDE.md)
    "ar_shock": ("arabic/alexandria/Alexandria-Variable.ttf", "Black"),
    "ar_headline": ("arabic/cairo/Cairo-Variable.ttf", "Black"),
    "ar_cinematic": ("arabic/reemkufi/ReemKufi-Variable.ttf", "Bold"),
    "ar_body": ("arabic/ibmplexsansarabic/IBMPlexSansArabic-SemiBold.ttf", None),
    "ar_caption": ("arabic/tajawal/Tajawal-ExtraBold.ttf", None),
    "ar_label": ("arabic/readexpro/ReadexPro-Variable.ttf", "Medium"),
    "ar_numbers": ("arabic/changa/Changa-Variable.ttf", "ExtraBold"),
    "ar_historic": ("arabic/amiri/Amiri-Bold.ttf", None),
    "en_shock": ("english/anton/Anton-Regular.ttf", None),
    "en_headline": ("english/bebasneue/BebasNeue-Regular.ttf", None),
    "en_cinematic": ("english/cinzel/Cinzel-Variable.ttf", "Bold"),
    "en_body": ("english/inter/Inter-Variable.ttf", "SemiBold"),
    "en_caption": ("english/montserrat/Montserrat-Variable.ttf", "ExtraBold"),
    "en_label": ("english/robotocondensed/RobotoCondensed-Variable.ttf", "Bold"),
    "en_numbers": ("english/oswald/Oswald-Variable.ttf", "Bold"),
    "en_editorial": ("english/playfairdisplay/PlayfairDisplay-Variable.ttf", "Bold"),
}
_font_cache = {}


def is_arabic(s): return any("\u0600" <= ch <= "\u06FF" or "\u0750" <= ch <= "\u077F" or "\uFB50" <= ch <= "\uFEFF" for ch in s)


def font(role_or_path, size, weight=None):
    key = (role_or_path, int(size), weight)
    if key in _font_cache: return _font_cache[key]
    path, w = FONT_ALIASES.get(role_or_path, (role_or_path, weight))
    w = weight or w
    p = Path(path); p = p if p.is_absolute() else FONTS / p
    f = ImageFont.truetype(str(p), int(size), layout_engine=ImageFont.Layout.RAQM)
    if w:
        try: f.set_variation_by_name(w)
        except Exception: pass
    _font_cache[key] = f
    return f


def auto_role(text, role):
    """'headline' -> ar_headline / en_headline depending on script"""
    if role in FONT_ALIASES or role.endswith(".ttf"): return role
    return ("ar_" if is_arabic(text) else "en_") + role


def text_kwargs(text):
    return {"direction": "rtl", "language": "ar"} if is_arabic(text) else {"direction": "ltr", "language": "en"}


def text_sprite(text, role, size, fill=(255, 255, 255, 255), stroke=0, stroke_fill=(0, 0, 0, 255),
                shadow=0.0, max_width=None, align=None, line_spacing=1.15):
    """Render (multi-line, auto-wrapped) text to a tight RGBA sprite. Arabic shaped & right-aligned."""
    f = font(auto_role(text, role), size)
    kw = text_kwargs(text)
    lines = []
    for para in str(text).split("\n"):
        words = para.split(" ")
        cur = ""
        for w_ in words:
            trial = (cur + " " + w_).strip()
            if max_width and cur and f.getlength(trial, **kw) > max_width:
                lines.append(cur); cur = w_
            else:
                cur = trial
        lines.append(cur)
    asc, desc = f.getmetrics()
    lh = int((asc + desc) * line_spacing)
    widths = [int(f.getlength(l, **kw)) for l in lines]
    W = max(widths + [1]) + 2 * stroke + 40
    H = lh * len(lines) + 2 * stroke + 40
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    align = align or ("right" if kw["direction"] == "rtl" else "left")
    for i, (l, lw) in enumerate(zip(lines, widths)):
        x = {"left": 20 + stroke, "right": W - 20 - stroke - lw, "center": (W - lw) // 2}[align]
        d.text((x, 20 + stroke + i * lh), l, font=f, fill=fill, stroke_width=stroke, stroke_fill=stroke_fill, **kw)
    if shadow:
        a = im.getchannel("A").filter(ImageFilter.GaussianBlur(size * 0.08))
        sh = Image.new("RGBA", im.size, (0, 0, 0, 0)); sh.putalpha(a.point(lambda v: int(v * shadow)))
        out = Image.new("RGBA", im.size, (0, 0, 0, 0))
        out.alpha_composite(sh, (int(size * 0.03), int(size * 0.05))); out.alpha_composite(im)
        im = out
    bb = im.getbbox() or (0, 0, 1, 1)
    return im.crop(bb)


def hexc(c, a=255):
    if isinstance(c, (list, tuple)): return tuple(c) + ((a,) if len(c) == 3 else ())
    c = c.lstrip("#"); return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4)) + (a,)


# --------------------------------------------------------------------------- easing
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def ease_out_cubic(x): x = clamp(x); return 1 - (1 - x) ** 3
def ease_in_out(x): x = clamp(x); return 3 * x * x - 2 * x * x * x
def ease_out_back(x, s=1.70158): x = clamp(x) - 1; return 1 + x * x * ((s + 1) * x + s)
def ease_out_expo(x): x = clamp(x); return 1 if x >= 1 else 1 - 2 ** (-10 * x)


def with_alpha(im, a):
    if a >= 0.999: return im
    if a <= 0.001: return None
    im = im.copy(); im.putalpha(im.getchannel("A").point(lambda v: int(v * a))); return im


def scaled(im, s):
    if abs(s - 1) < 1e-3: return im
    w, h = max(1, int(im.width * s)), max(1, int(im.height * s))
    return im.resize((w, h), Image.BICUBIC)


# --------------------------------------------------------------------------- base
class Template:
    """params: start, dur (s); anchor position x,y in 0..1 of canvas; plus template-specific keys."""
    defaults = {}
    name = "base"

    def __init__(self, W, H, **p):
        self.W, self.H = W, H
        self.p = {**{"start": 0.0, "dur": 3.0, "in": 0.45, "out": 0.35}, **self.defaults, **p}
        self.u = min(W, H) / 1080.0  # unit scale (designed at 1080 short side)
        self.setup()

    def setup(self): pass

    def active(self, t): return self.p["start"] <= t < self.p["start"] + self.p["dur"]

    def envelope(self, lt):
        p = self.p
        return min(ease_out_cubic(lt / p["in"]) if p["in"] > 0 else 1,
                   ease_in_out((p["dur"] - lt) / p["out"]) if p["out"] > 0 else 1)

    def draw(self, canvas, lt): raise NotImplementedError

    def frame(self, t):
        if not self.active(t): return None
        cv = Image.new("RGBA", (self.W, self.H), (0, 0, 0, 0))
        self.draw(cv, t - self.p["start"])
        return cv

    def paste(self, cv, im, x, y, anchor="c", alpha=1.0):
        im = with_alpha(im, alpha)
        if im is None: return
        ax = {"l": 0, "c": 0.5, "r": 1}[anchor[0] if anchor[0] in "lcr" else "c"]
        cv.alpha_composite(im, (int(x - im.width * ax), int(y - im.height / 2)))


# --------------------------------------------------------------------------- templates
class Headline(Template):
    """Shock / cinematic headline: scale-pop + optional highlight word in accent colour + underline bar."""
    name = "headline"
    defaults = {"text": "HEADLINE", "highlight": "", "role": "shock", "size": 120, "color": "#FFFFFF",
                "accent": "#E50914", "x": 0.5, "y": 0.42, "max_width": 0.86, "bar": True, "style": "pop"}

    def setup(self):
        p = self.p; s = p["size"] * self.u
        self.spr = text_sprite(p["text"], p["role"], s, hexc(p["color"]), stroke=int(s * 0.04), shadow=0.8,
                               max_width=p["max_width"] * self.W, align="center")
        hs = s * (1.05 if len(p["highlight"]) <= 14 else 0.72)  # long highlight lines are set smaller
        self.hl = text_sprite(p["highlight"], p["role"], hs, hexc(p["accent"]), stroke=int(s * 0.04), shadow=0.8,
                              max_width=p["max_width"] * self.W, align="center") if p["highlight"] else None

    def draw(self, cv, lt):
        p = self.p; e = self.envelope(lt)
        x, y = p["x"] * self.W, p["y"] * self.H
        k = ease_out_back(lt / p["in"]) if p["style"] == "pop" else 1
        s = 0.75 + 0.25 * k if lt < p["in"] else 1 + 0.02 * (lt - p["in"]) / max(p["dur"], 1)  # slow push
        spr = scaled(self.spr, s)
        dy = 0 if p["style"] == "pop" else (1 - ease_out_cubic(lt / p["in"])) * 60 * self.u
        self.paste(cv, spr, x, y + dy, alpha=e)
        yy = y + spr.height / 2 + 10 * self.u
        if self.hl is not None:
            k2 = ease_out_back((lt - p["in"] * 0.8) / p["in"])
            if k2 > 0:
                h = scaled(self.hl, 0.6 + 0.4 * k2)
                self.paste(cv, h, x, yy + h.height / 2, alpha=e * clamp(k2 * 2)); yy += h.height + 6 * self.u
        if p["bar"]:
            bw = spr.width * 0.5 * ease_out_expo((lt - 0.15) / 0.6)
            if bw > 2:
                d = ImageDraw.Draw(cv); a = int(255 * e)
                d.rectangle([x - bw / 2, yy + 8 * self.u, x + bw / 2, yy + 8 * self.u + 9 * self.u], fill=hexc(p["accent"], a))


class LowerThird(Template):
    """Name + role lower third: accent bar wipes in, name slides, role fades. RTL mirrors automatically."""
    name = "lower_third"
    defaults = {"text": "NAME", "sub": "Role / Title", "accent": "#E50914", "color": "#FFFFFF", "box": "#0B0B0B",
                "box_opacity": 0.72, "size": 62, "y": 0.74, "margin": 0.07, "dur": 4.0}

    def setup(self):
        p = self.p; s = p["size"] * self.u
        self.rtl = is_arabic(p["text"])
        self.name_s = text_sprite(p["text"], "headline", s, hexc(p["color"]))
        self.sub_s = text_sprite(p["sub"], "body", s * 0.52, hexc(p["color"], 225)) if p["sub"] else None

    def draw(self, cv, lt):
        p = self.p; e = self.envelope(lt); u = self.u
        pad = 26 * u
        w = max(self.name_s.width, self.sub_s.width if self.sub_s else 0) + pad * 2
        h = self.name_s.height + (self.sub_s.height + 8 * u if self.sub_s else 0) + pad * 1.4
        y0 = p["y"] * self.H - h / 2
        m = p["margin"] * self.W
        grow = ease_out_expo(lt / 0.5)
        bw = w * grow
        x0 = self.W - m - bw if self.rtl else m
        d = ImageDraw.Draw(cv)
        d.rectangle([x0, y0, x0 + bw, y0 + h], fill=hexc(p["box"], int(255 * p["box_opacity"] * e)))
        ax = self.W - m if self.rtl else m
        d.rectangle([ax - (10 * u if self.rtl else 0), y0, ax + (0 if self.rtl else 10 * u), y0 + h * ease_out_expo(lt / 0.35)],
                    fill=hexc(p["accent"], int(255 * e)))
        k = ease_out_cubic((lt - 0.15) / 0.45)
        off = (1 - k) * 50 * u * (1 if self.rtl else -1)
        nx = (self.W - m - pad + off) if self.rtl else (m + pad + off)
        self.paste(cv, self.name_s, nx, y0 + pad * 0.7 + self.name_s.height / 2, "r" if self.rtl else "l", e * k)
        if self.sub_s is not None:
            k2 = ease_out_cubic((lt - 0.35) / 0.45)
            self.paste(cv, self.sub_s, nx, y0 + pad * 0.7 + self.name_s.height + 8 * u + self.sub_s.height / 2,
                       "r" if self.rtl else "l", e * k2)


class NameTitle(LowerThird):
    """Large centred-height name title (same animation as lower_third, no box)."""
    name = "name_title"
    defaults = {**LowerThird.defaults, "y": 0.5, "size": 80, "box_opacity": 0.0}


class DateStamp(Template):
    """Typewriter date / time-stamp with blinking cursor + thin rule. e.g. '24 NOV 1971' or '٢٤ نوفمبر ١٩٧١'."""
    name = "date"
    defaults = {"text": "24 NOVEMBER 1971", "role": "label", "size": 54, "color": "#F2E6C9", "accent": "#E50914",
                "x": 0.5, "y": 0.2, "cps": 18, "dur": 3.5}

    def setup(self):
        p = self.p; s = p["size"] * self.u
        self.full = text_sprite(p["text"], p["role"], s, hexc(p["color"]), shadow=0.7)
        self.rtl = is_arabic(p["text"])
        self.n = len(p["text"])

    def draw(self, cv, lt):
        p = self.p; e = self.envelope(lt) if lt > p["dur"] - p["out"] else 1
        k = clamp(lt * p["cps"] / self.n)
        w = max(1, int(self.full.width * k))
        part = self.full.crop((self.full.width - w, 0, self.full.width, self.full.height)) if self.rtl else self.full.crop((0, 0, w, self.full.height))
        x = p["x"] * self.W - self.full.width / 2; y = p["y"] * self.H
        if self.rtl: x += self.full.width - w
        self.paste(cv, part, x, y, "l", e)
        d = ImageDraw.Draw(cv); u = self.u
        if int(lt * 2.5) % 2 == 0 and k < 1 or k < 1:
            cx = x + (0 if self.rtl else w) + (-8 * u if self.rtl else 4 * u)
            d.rectangle([cx, y - self.full.height * 0.4, cx + 5 * u, y + self.full.height * 0.4], fill=hexc(p["accent"], int(255 * e)))
        rw = self.full.width * ease_out_expo((lt - 0.1) / 0.8)
        d.rectangle([p["x"] * self.W - rw / 2, y + self.full.height * 0.62, p["x"] * self.W + rw / 2, y + self.full.height * 0.62 + 3 * u],
                    fill=hexc(p["color"], int(180 * e)))


class LocationTitle(Template):
    """Map-pin icon drops, place name slides in, coordinates type on."""
    name = "location"
    defaults = {"text": "PORTLAND, OREGON", "sub": "45.52° N, 122.68° W", "size": 64, "color": "#FFFFFF",
                "accent": "#E50914", "x": 0.5, "y": 0.8, "dur": 4.0}

    def setup(self):
        p = self.p; s = p["size"] * self.u
        self.t1 = text_sprite(p["text"], "headline", s, hexc(p["color"]), shadow=0.8)
        self.t2 = text_sprite(p["sub"], "label", s * 0.45, hexc(p["color"], 210), shadow=0.6) if p["sub"] else None

    def pin(self, size, col):
        im = Image.new("RGBA", (int(size), int(size * 1.4)), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        r = size / 2
        d.ellipse([0, 0, size, size], fill=col)
        d.polygon([(size * 0.12, r * 1.35), (size * 0.88, r * 1.35), (r, size * 1.38)], fill=col)
        d.ellipse([r - size * 0.17, r - size * 0.17, r + size * 0.17, r + size * 0.17], fill=(0, 0, 0, 0))
        return im

    def draw(self, cv, lt):
        p = self.p; e = self.envelope(lt); u = self.u
        x, y = p["x"] * self.W, p["y"] * self.H
        k = ease_out_back(lt / 0.5)
        pin = self.pin(54 * u, hexc(p["accent"]))
        self.paste(cv, pin, x, y - self.t1.height - 30 * u - (1 - k) * 80 * u, alpha=e * clamp(k * 2))
        k1 = ease_out_cubic((lt - 0.2) / 0.5)
        self.paste(cv, self.t1, x, y + (1 - k1) * 30 * u, alpha=e * k1)
        if self.t2 is not None:
            n = len(p["sub"]); c = clamp((lt - 0.6) * 22 / max(n, 1))
            w = max(1, int(self.t2.width * c))
            self.paste(cv, self.t2.crop((0, 0, w, self.t2.height)), x - self.t2.width / 2, y + self.t1.height * 0.7 + 10 * u, "l", e)


class StatCounter(Template):
    """Animated number counter (statistics): counts from 0 to value; prefix/suffix; label below."""
    name = "stat"
    defaults = {"value": 100, "decimals": 0, "prefix": "", "suffix": "", "label": "GOALS", "size": 170,
                "color": "#FFFFFF", "accent": "#E50914", "x": 0.5, "y": 0.45, "count_dur": 1.6, "arabic_digits": False}

    def setup(self):
        p = self.p
        self.lab = text_sprite(p["label"], "label", p["size"] * 0.28 * self.u, hexc(p["color"], 230), shadow=0.6) if p["label"] else None

    def fmt(self, v):
        p = self.p
        s = f"{v:,.{p['decimals']}f}"
        if p["arabic_digits"]: s = s.translate(str.maketrans("0123456789,.", "٠١٢٣٤٥٦٧٨٩٬٫"))
        return f"{p['prefix']}{s}{p['suffix']}"

    def draw(self, cv, lt):
        p = self.p; e = self.envelope(lt); u = self.u
        v = p["value"] * ease_out_expo(lt / p["count_dur"])
        role = "ar_numbers" if p["arabic_digits"] else "en_numbers"
        num = text_sprite(self.fmt(v), role, p["size"] * u, hexc(p["accent"]), shadow=0.8)
        k = ease_out_back(lt / p["in"])
        self.paste(cv, scaled(num, 0.8 + 0.2 * k), p["x"] * self.W, p["y"] * self.H, alpha=e)
        if self.lab is not None:
            self.paste(cv, self.lab, p["x"] * self.W, p["y"] * self.H + num.height * 0.62 + 10 * u,
                       alpha=e * ease_out_cubic((lt - 0.3) / 0.4))


class DocLabel(Template):
    """Small boxed documentary tag: 'ARCHIVE FOOTAGE', 'RECONSTRUCTION', 'صورة أرشيفية', 'FBI FILE #...'"""
    name = "label"
    defaults = {"text": "ARCHIVE FOOTAGE", "size": 34, "color": "#111111", "box": "#F2E6C9", "x": 0.06, "y": 0.08,
                "anchor": "auto", "dot": True, "accent": "#E50914", "dur": 3.0}

    def setup(self):
        p = self.p
        self.t = text_sprite(p["text"], "label", p["size"] * self.u, hexc(p["color"]))
        self.rtl = is_arabic(p["text"])

    def draw(self, cv, lt):
        p = self.p; e = self.envelope(lt); u = self.u
        pad = 16 * u; dot = (22 * u if p["dot"] else 0)
        w = self.t.width + pad * 2 + dot; h = self.t.height + pad
        rtl = self.rtl if p["anchor"] == "auto" else p["anchor"] == "r"
        x0 = (self.W - p["x"] * self.W - w) if rtl else p["x"] * self.W
        y0 = p["y"] * self.H
        ww = w * ease_out_expo(lt / 0.4)
        d = ImageDraw.Draw(cv)
        d.rectangle([x0 + (w - ww if rtl else 0), y0, x0 + (w if rtl else ww), y0 + h], fill=hexc(p["box"], int(240 * e)))
        if ww >= w * 0.95:
            if p["dot"] and int(lt * 2) % 2 == 0:
                cx = x0 + w - pad - 6 * u if rtl else x0 + pad + 6 * u
                d.ellipse([cx - 6 * u, y0 + h / 2 - 6 * u, cx + 6 * u, y0 + h / 2 + 6 * u], fill=hexc(p["accent"], int(255 * e)))
            tx = x0 + w - pad - dot if rtl else x0 + pad + dot
            self.paste(cv, self.t, tx, y0 + h / 2, "r" if rtl else "l", e)


class Timeline(Template):
    """Horizontal timeline: line draws, then events (year + caption) pop in one after another."""
    name = "timeline"
    defaults = {"events": [["1969", "Event A"], ["1971", "Event B"], ["1980", "Event C"]], "y": 0.5,
                "color": "#FFFFFF", "accent": "#E50914", "size": 56, "dur": 6.0, "margin": 0.1}

    def setup(self):
        p = self.p; s = p["size"] * self.u
        self.years = [text_sprite(str(a), "numbers", s, hexc(p["accent"]), shadow=0.7) for a, _ in p["events"]]
        self.caps = [text_sprite(b, "body", s * 0.5, hexc(p["color"]), shadow=0.7, max_width=self.W * 0.8 / len(p["events"]), align="center") for _, b in p["events"]]
        self.rtl = any(is_arabic(b) for _, b in p["events"])

    def draw(self, cv, lt):
        p = self.p; e = self.envelope(lt); u = self.u
        n = len(p["events"]); m = p["margin"] * self.W; y = p["y"] * self.H
        L = (self.W - 2 * m) * ease_in_out(lt / 1.0)
        d = ImageDraw.Draw(cv)
        if self.rtl: d.rectangle([self.W - m - L, y - 2 * u, self.W - m, y + 2 * u], fill=hexc(p["color"], int(200 * e)))
        else: d.rectangle([m, y - 2 * u, m + L, y + 2 * u], fill=hexc(p["color"], int(200 * e)))
        span = max(0.1, p["dur"] - 1.6)
        for i in range(n):
            frac = (i + 0.5) / n
            x = self.W - m - frac * (self.W - 2 * m) if self.rtl else m + frac * (self.W - 2 * m)
            t0 = 0.6 + i * span / n
            k = ease_out_back((lt - t0) / 0.45)
            if k <= 0: continue
            r = 13 * u * k
            d.ellipse([x - r, y - r, x + r, y + r], fill=hexc(p["accent"], int(255 * e)))
            up = (i % 2 == 0)
            yy = y - 30 * u - self.years[i].height / 2 if up else y + 30 * u + self.years[i].height / 2
            self.paste(cv, scaled(self.years[i], 0.7 + 0.3 * k), x, yy, alpha=e * clamp(k))
            yc = yy - (self.years[i].height / 2 + self.caps[i].height / 2 + 6 * u) if up else yy + self.years[i].height / 2 + self.caps[i].height / 2 + 6 * u
            self.paste(cv, self.caps[i], x, yc, alpha=e * ease_out_cubic((lt - t0 - 0.2) / 0.4))


class MapRoute(Template):
    """Animated map: optional map image (cover-fit), pins pop, route line draws between points.
    points: [[x,y,label], ...] in 0..1 of the canvas."""
    name = "map_route"
    defaults = {"map": "", "points": [[0.3, 0.35, "A"], [0.7, 0.6, "B"]], "accent": "#E50914", "color": "#FFFFFF",
                "size": 40, "line": 7, "dur": 5.0, "darken": 0.25, "dashed": True}

    def setup(self):
        p = self.p
        self.bg = None
        if p["map"]:
            mp = Path(p["map"]); mp = mp if mp.is_absolute() else STUDIO / mp
            im = Image.open(mp).convert("RGBA")
            s = max(self.W / im.width, self.H / im.height) * 1.08
            im = im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)
            self.bg = im
        self.labels = [text_sprite(str(l), "label", p["size"] * self.u, hexc(p["color"]), stroke=int(3 * self.u), stroke_fill=(0, 0, 0, 255)) for *_, l in p["points"]]

    def draw(self, cv, lt):
        p = self.p; e = self.envelope(lt); u = self.u
        if self.bg is not None:
            z = 1 + 0.06 * ease_in_out(lt / p["dur"])
            bg = scaled(self.bg, z)
            cv.alpha_composite(with_alpha(bg, e) or bg, (int((self.W - bg.width) / 2), int((self.H - bg.height) / 2)))
            if p["darken"]:
                ImageDraw.Draw(cv).rectangle([0, 0, self.W, self.H], fill=(0, 0, 0, int(255 * p["darken"] * e)))
        d = ImageDraw.Draw(cv)
        pts = [(x * self.W, y * self.H) for x, y, *_ in p["points"]]
        segs = len(pts) - 1; draw_t = max(0.1, p["dur"] - 1.5)
        for i in range(segs):
            k = ease_in_out((lt - 0.5 - i * draw_t / segs) / (draw_t / segs))
            if k <= 0: continue
            (x0, y0), (x1, y1) = pts[i], pts[i + 1]
            # gentle arc
            mx, my = (x0 + x1) / 2, (y0 + y1) / 2 - 0.12 * math.hypot(x1 - x0, y1 - y0)
            N = 60; pp = []
            for j in range(int(N * k) + 1):
                s = j / N; pp.append(((1 - s) ** 2 * x0 + 2 * (1 - s) * s * mx + s * s * x1, (1 - s) ** 2 * y0 + 2 * (1 - s) * s * my + s * s * y1))
            col = hexc(p["accent"], int(255 * e))
            if p["dashed"]:
                for j in range(0, len(pp) - 1, 2): d.line([pp[j], pp[j + 1]], fill=col, width=int(p["line"] * u))
            else:
                d.line(pp, fill=col, width=int(p["line"] * u), joint="curve")
        for i, ((x, y), lab) in enumerate(zip(pts, self.labels)):
            t0 = 0.2 + i * draw_t / max(segs, 1)
            k = ease_out_back((lt - t0) / 0.4)
            if k <= 0: continue
            r = 16 * u * k
            d.ellipse([x - r * 1.8, y - r * 1.8, x + r * 1.8, y + r * 1.8], outline=hexc(p["accent"], int(160 * e)), width=int(3 * u))
            d.ellipse([x - r, y - r, x + r, y + r], fill=hexc(p["accent"], int(255 * e)))
            self.paste(cv, lab, x, y - 30 * u - lab.height / 2, alpha=e * clamp(k))


class PhotoReveal(Template):
    """Archive photo drops in with paper frame, shadow and slight rotation, then slow push-in."""
    name = "photo_reveal"
    defaults = {"src": "", "caption": "", "x": 0.5, "y": 0.45, "width": 0.78, "rotate": -3.0, "dur": 4.0,
                "frame": "#F2ECDE", "sepia": False}

    def setup(self):
        p = self.p; u = self.u
        sp = Path(p["src"]); sp = sp if sp.is_absolute() else STUDIO / sp
        im = Image.open(sp).convert("RGB")
        if p["sepia"]:
            g = np.asarray(im.convert("L"), dtype=float)[..., None] / 255
            im = Image.fromarray(np.clip(g * np.array([1.07, 0.97, 0.78]) * 255, 0, 255).astype(np.uint8))
        tw = int(p["width"] * self.W); im = im.resize((tw, int(im.height * tw / im.width)), Image.LANCZOS)
        b = int(tw * 0.035); cap_h = int(b * 3.2) if p["caption"] else b
        card = Image.new("RGBA", (tw + 2 * b, im.height + b + cap_h), hexc(p["frame"]))
        card.paste(im, (b, b))
        if p["caption"]:
            c = text_sprite(p["caption"], "ar_historic" if is_arabic(p["caption"]) else "en_editorial", cap_h * 0.42, (40, 35, 30, 255))
            card.alpha_composite(c, ((card.width - c.width) // 2, im.height + b + (cap_h - c.height) // 2))
        pad = 60
        sh = Image.new("RGBA", (card.width + pad * 2, card.height + pad * 2), (0, 0, 0, 0))
        ImageDraw.Draw(sh).rectangle([pad + 12, pad + 20, pad + card.width + 12, pad + card.height + 20], fill=(0, 0, 0, 170))
        sh = sh.filter(ImageFilter.GaussianBlur(22)); sh.alpha_composite(card, (pad, pad))
        self.card = sh

    def draw(self, cv, lt):
        p = self.p; e = self.envelope(lt)
        k = ease_out_back(lt / 0.6, 1.2)
        s = (1.25 - 0.25 * k) * (1 + 0.04 * lt / p["dur"])
        rot = p["rotate"] * (0.3 + 0.7 * k) + (1 - k) * 8
        im = scaled(self.card, s).rotate(rot, Image.BICUBIC, expand=True)
        self.paste(cv, im, p["x"] * self.W, p["y"] * self.H, alpha=e * clamp(k * 1.5))


class Newspaper(Template):
    """Newspaper clipping spins/zooms in (classic documentary). Generated masthead + headline + body lines."""
    name = "newspaper"
    defaults = {"masthead": "THE DAILY CHRONICLE", "date": "NOVEMBER 25, 1971", "headline": "HIJACKER JUMPS WITH $200,000",
                "image": "", "x": 0.5, "y": 0.47, "width": 0.84, "dur": 4.0, "spin": 540}

    def setup(self):
        p = self.p; W = int(p["width"] * self.W); u = W / 900
        paper = Image.new("RGBA", (W, int(W * 1.25)), (236, 229, 211, 255)); d = ImageDraw.Draw(paper)
        noise = (np.random.default_rng(3).normal(0, 7, (paper.height, paper.width))).clip(-20, 20)
        arr = np.asarray(paper).astype(float); arr[..., :3] += noise[..., None]; paper = Image.fromarray(arr.clip(0, 255).astype(np.uint8))
        d = ImageDraw.Draw(paper); ink = (25, 22, 20, 255); y = int(30 * u)
        ar = is_arabic(p["headline"])
        m = text_sprite(p["masthead"], "ar_historic" if is_arabic(p["masthead"]) else "en_editorial", 70 * u, ink, align="center")
        paper.alpha_composite(m, ((W - m.width) // 2, y)); y += m.height + int(8 * u)
        d.line([(30 * u, y), (W - 30 * u, y)], fill=ink, width=int(3 * u)); y += int(8 * u)
        ds = text_sprite(p["date"], "en_label", 24 * u, ink, align="center"); paper.alpha_composite(ds, ((W - ds.width) // 2, y)); y += ds.height + int(6 * u)
        d.line([(30 * u, y), (W - 30 * u, y)], fill=ink, width=int(2 * u)); y += int(18 * u)
        h = text_sprite(p["headline"], "ar_headline" if ar else "en_shock", 78 * u, ink, max_width=W - 80 * u, align="center")
        paper.alpha_composite(h, ((W - h.width) // 2, y)); y += h.height + int(18 * u)
        if p["image"]:
            ip = Path(p["image"]); ip = ip if ip.is_absolute() else STUDIO / ip
            im = Image.open(ip).convert("L").convert("RGBA"); iw = int(W * 0.5)
            im = im.resize((iw, int(im.height * iw / im.width)))
            paper.alpha_composite(im, (int(40 * u), y))
            x_text = int(40 * u) + iw + int(20 * u)
        else:
            x_text = int(40 * u)
        r = np.random.default_rng(5)
        for yy in range(y, paper.height - int(40 * u), int(17 * u)):  # fake body copy
            x = x_text if yy < y + (im.height if p["image"] else 0) else int(40 * u)
            d.rectangle([x, yy, W - 40 * u - r.uniform(0, 60) * u, yy + 7 * u], fill=(70, 65, 60, 200))
        self.paper = paper

    def draw(self, cv, lt):
        p = self.p; e = self.envelope(lt)
        k = ease_out_cubic(lt / 0.9)
        s = 0.05 + 0.95 * k + 0.05 * lt / p["dur"]
        im = scaled(self.paper, s).rotate((1 - k) * p["spin"] - 2, Image.BICUBIC, expand=True)
        self.paste(cv, im, p["x"] * self.W, p["y"] * self.H, alpha=e)


class FilmCountdown(Template):
    """Academy-leader style countdown (3..1) with sweep and circles."""
    name = "countdown"
    defaults = {"from": 3, "dur": 3.0, "in": 0.0, "out": 0.0, "color": "#EDE6D6"}

    def draw(self, cv, lt):
        p = self.p; u = self.u; W, H = self.W, self.H
        n = p["from"] - int(lt); frac = lt % 1
        d = ImageDraw.Draw(cv)
        d.rectangle([0, 0, W, H], fill=(60, 58, 55, 255))
        cx, cy, R = W / 2, H / 2, min(W, H) * 0.38
        d.pieslice([cx - R * 1.6, cy - R * 1.6, cx + R * 1.6, cy + R * 1.6], -90, -90 + 360 * frac, fill=(105, 100, 95, 255))
        for rr in (R, R * 0.85):
            d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=hexc(p["color"]), width=int(6 * u))
        d.line([(0, cy), (W, cy)], fill=hexc(p["color"]), width=int(3 * u)); d.line([(cx, 0), (cx, H)], fill=hexc(p["color"]), width=int(3 * u))
        num = text_sprite(str(max(n, 1)), "en_numbers", R * 1.2, hexc(p["color"]))
        self.paste(cv, num, cx, cy)


class SocialCTA(Template):
    """Subscribe / Follow / Like / Share / Save pills pop in sequence (+ click ripple on the first)."""
    name = "cta"
    defaults = {"buttons": ["SUBSCRIBE"], "colors": ["#E50914"], "y": 0.82, "size": 46, "dur": 3.0, "text_color": "#FFFFFF"}

    def setup(self):
        p = self.p
        self.spr = []
        for i, b in enumerate(p["buttons"]):
            t = text_sprite(b, "headline", p["size"] * self.u, hexc(p["text_color"]))
            pad = int(28 * self.u)
            pill = Image.new("RGBA", (t.width + pad * 2, t.height + pad), (0, 0, 0, 0))
            col = hexc(p["colors"][i % len(p["colors"])])
            ImageDraw.Draw(pill).rounded_rectangle([0, 0, pill.width - 1, pill.height - 1], radius=pill.height // 2, fill=col)
            pill.alpha_composite(t, (pad, pad // 2))
            self.spr.append(pill)

    def draw(self, cv, lt):
        p = self.p; e = self.envelope(lt); u = self.u
        gap = 24 * u; total = sum(s.width for s in self.spr) + gap * (len(self.spr) - 1)
        x = (self.W - total) / 2; y = p["y"] * self.H
        order = list(enumerate(self.spr))
        if any(is_arabic(b) for b in p["buttons"]): order = order[::-1]  # RTL: first button on the right
        for i, s in order:
            k = ease_out_back((lt - i * 0.25) / 0.45, 2.2)
            if k > 0:
                self.paste(cv, scaled(s, max(0.01, k)), x + s.width / 2, y, alpha=e * clamp(k * 2))
            if i == 0 and 0.9 < lt < 1.6:  # click ripple
                rr = (lt - 0.9) / 0.7; R = 20 * u + 70 * u * rr
                ImageDraw.Draw(cv).ellipse([x + s.width * 0.8 - R, y - R, x + s.width * 0.8 + R, y + R],
                                           outline=(255, 255, 255, int(200 * (1 - rr) * e)), width=int(4 * u))
            x += s.width + gap


class Captions(Template):
    """Word-by-word social captions. words: [[text, start, end], ...] (absolute seconds, from a transcript/SRT).
    Shows chunks of up to `max_words`; the active word is highlighted (colour + slight pop)."""
    name = "captions"
    defaults = {"words": [], "max_words": 4, "size": 72, "color": "#FFFFFF", "highlight": "#FFD400",
                "y": 0.70, "stroke": 6, "box": "", "in": 0.0, "out": 0.0, "upper": True}

    def setup(self):
        p = self.p
        ws = p["words"]; self.chunks = []
        cur = []
        for w in ws:
            cur.append(w)
            if len(cur) >= p["max_words"] or w[0].rstrip().endswith((".", "!", "?", "،", "؟", ",")):
                self.chunks.append(cur); cur = []
        if cur: self.chunks.append(cur)
        if ws:
            self.p["start"] = ws[0][1]; self.p["dur"] = ws[-1][2] - ws[0][1] + 0.3

    def draw(self, cv, lt):
        p = self.p; t = lt + p["start"]; u = self.u
        chunk = next((c for c in self.chunks if c[0][1] <= t < c[-1][2] + 0.15), None)
        if not chunk: return
        rtl = any(is_arabic(w[0]) for w in chunk)
        role = "caption"
        sprites = []
        for w, a, b in chunk:
            txt = w.upper() if p["upper"] and not rtl else w
            active = a <= t < b
            s = text_sprite(txt, role, p["size"] * u, hexc(p["highlight"] if active else p["color"]),
                            stroke=int(p["stroke"] * u), stroke_fill=(0, 0, 0, 255), shadow=0.6)
            if active: s = scaled(s, 1 + 0.08 * (1 - ease_out_cubic((t - a) / 0.12)))
            sprites.append(s)
        gap = 14 * u
        # wrap into lines that fit 88% width; RTL lays words right->left
        lines, cur, cw = [], [], 0
        for s in sprites:
            if cur and cw + s.width + gap > self.W * 0.88:
                lines.append(cur); cur, cw = [], 0
            cur.append(s); cw += s.width + gap
        lines.append(cur)
        lh = max(s.height for s in sprites) * 0.92
        y = p["y"] * self.H - (len(lines) - 1) * lh / 2
        for ln in lines:
            tw = sum(s.width for s in ln) + gap * (len(ln) - 1)
            x = (self.W + tw) / 2 if rtl else (self.W - tw) / 2
            for s in ln:
                if rtl:
                    self.paste(cv, s, x, y, "r"); x -= s.width + gap
                else:
                    self.paste(cv, s, x, y, "l"); x += s.width + gap
            y += lh


TEMPLATES = {c.name: c for c in [Headline, LowerThird, NameTitle, DateStamp, LocationTitle, StatCounter, DocLabel,
                                 Timeline, MapRoute, PhotoReveal, Newspaper, FilmCountdown, SocialCTA, Captions]}


def make(spec, W, H):
    spec = dict(spec); name = spec.pop("template")
    return TEMPLATES[name](W, H, **spec)


def composite(base_rgb, layer):
    """alpha-composite PIL RGBA layer onto numpy uint8 RGB frame (in place, bbox-limited)."""
    bb = layer.getbbox()
    if not bb: return base_rgb
    x0, y0, x1, y1 = bb
    L = np.asarray(layer.crop(bb), dtype=np.float32)
    a = L[..., 3:4] / 255.0
    roi = base_rgb[y0:y1, x0:x1].astype(np.float32)
    base_rgb[y0:y1, x0:x1] = (L[..., :3] * a + roi * (1 - a)).astype(np.uint8)
    return base_rgb


def render_alpha(specs, W, H, fps, out, dur=None, bg=None):
    """Render template(s) to an alpha .mov (qtrle) or, if bg given / .mp4 requested, onto a background."""
    objs = [make(s, W, H) for s in specs]
    dur = dur or max(o.p["start"] + o.p["dur"] for o in objs)
    n = int(round(dur * fps))
    alpha = str(out).endswith(".mov") and bg is None
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba" if alpha else "rgb24", "-s", f"{W}x{H}",
           "-r", str(fps), "-i", "-"]
    cmd += (["-c:v", "qtrle"] if alpha else ["-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart"]) + [str(out)]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    bgimg = None
    if bg is not None:
        bgimg = np.asarray(Image.open(bg).convert("RGB").resize((W, H))) if isinstance(bg, (str, Path)) else bg
    for i in range(n):
        t = i / fps
        if alpha:
            cv = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            for o in objs:
                l = o.frame(t)
                if l: cv.alpha_composite(l)
            pr.stdin.write(cv.tobytes())
        else:
            fr = (bgimg.copy() if bgimg is not None else np.full((H, W, 3), 18, np.uint8))
            for o in objs:
                l = o.frame(t)
                if l: composite(fr, l)
            pr.stdin.write(fr.tobytes())
    pr.stdin.close(); pr.wait()
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    sp.add_parser("list")
    r = sp.add_parser("render", help="render a JSON template file (object or list) to .mov (alpha) or .mp4")
    r.add_argument("json"); r.add_argument("out"); r.add_argument("--size", default="1080x1920"); r.add_argument("--fps", type=int, default=30)
    r.add_argument("--bg", help="background image for an mp4 preview")
    pv = sp.add_parser("preview", help="quick preview: template name + --text/--sub")
    pv.add_argument("template"); pv.add_argument("out"); pv.add_argument("--text"); pv.add_argument("--sub")
    pv.add_argument("--size", default="1080x1920"); pv.add_argument("--fps", type=int, default=30); pv.add_argument("--bg")
    a = ap.parse_args()
    if a.cmd == "list":
        for k, c in TEMPLATES.items():
            print(f"{k:14s} {((c.__doc__ or '-').strip().splitlines() or ['-'])[0]}")
        return
    W, H = map(int, a.size.split("x"))
    if a.cmd == "render":
        spec = json.load(open(a.json, encoding="utf-8")); specs = spec if isinstance(spec, list) else [spec]
    else:
        s = {"template": a.template}
        if a.text: s["text"] = a.text
        if a.sub: s["sub"] = a.sub
        specs = [s]
    render_alpha(specs, W, H, a.fps, a.out, bg=a.bg)
    print("wrote", a.out)


if __name__ == "__main__":
    main()
