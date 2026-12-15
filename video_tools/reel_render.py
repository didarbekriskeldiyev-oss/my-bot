#!/usr/bin/env python3
"""Reel renderer: b-roll + voice-over + animated captions.

Mixes the three reference styles (see STYLE_ANALYSIS.md):
  * gold glow headlines, glass icons 1-2-3, cursor + halftone (ref 1)
  * condensed caps, blur-in, blue pills (ref 2)
  * white minimal scenes, typewriter, script words, tile grid, video->card (ref 3)

Usage:
  VT_ROOT=/path/to/work python3 reel_render.py still 3.0 12.4 ...   # preview PNGs
  VT_ROOT=/path/to/work python3 reel_render.py render [workers]      # full video
VT_ROOT must contain br/<clip>.mp4 (1080x1920, 30fps), photos/*.jpg, fonts/*.ttf,
voice.m4a and tiles/ (created automatically).
"""
import json
import math
import os
import random
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

ROOT = os.environ["VT_ROOT"]
BR, FD, PH = f"{ROOT}/br", f"{ROOT}/fonts", f"{ROOT}/photos"
W, H, FPS = 1080, 1920, 30
DUR_OLD = 74.04
DUR = DUR_OLD
N = int(math.ceil(DUR * FPS))

WHITE = (255, 255, 255)
DARK = (22, 22, 24)
BLUE = (30, 136, 229)
SKY = (42, 168, 242)
LIGHT_SKY = (120, 205, 255)
GOLD = ((255, 226, 89), (255, 122, 0))

F_BIG = "Oswald-Bold.ttf"
F_SMALL = "Montserrat-ExtraBold.ttf"
F_PILL = "Montserrat-Bold.ttf"
F_SCRIPT = "Playfair-BoldItalic.ttf"
F_HEAVY = "Inter-Black.ttf"
F_MED = "Inter-Medium.ttf"

# --------------------------------------------------------------------------
# Timeline
# --------------------------------------------------------------------------
# kind: clip(src, inp, z0, z1, fx) | photo(src, mode) | g1/g2/g3/g4 graphics
SHOTS = [
    (0.00, 2.05, "clip", dict(src="2034n", inp=0.3, z=(1.00, 1.07), fx="punch")),
    (2.05, 4.45, "clip", dict(src="1983s", inp=0.0, z=(1.00, 1.04))),  # 1983 slowed, no head nod
    (4.45, 6.30, "clip", dict(src="1946", inp=1.0, z=(1.00, 1.07), fx="shift")),
    (6.30, 8.40, "photo", dict(src="m7701", mode="pan", dir=1)),
    (8.40, 10.10, "clip", dict(src="1966", inp=2.0, z=(1.02, 1.08), fx="punch")),
    (10.10, 11.76, "clip", dict(src="2044", inp=0.5, z=(1.04, 1.12), fx="punch")),
    (11.76, 13.30, "g1", dict(src="1223", inp=0.5)),
    (13.30, 14.90, "clip", dict(src="2047", inp=0.5, z=(1.00, 1.06), fx="punch")),
    (14.90, 16.80, "clip", dict(src="2039", inp=1.0, z=(1.02, 1.08), fx="shift")),
    (16.80, 18.80, "photo", dict(src="m7719", mode="pan", dir=-1, cx=0.55, span=0.35)),
    (18.80, 20.45, "clip", dict(src="1944", inp=2.0, z=(1.00, 1.06), fx="shift")),
    (20.45, 22.35, "clip", dict(src="1968", inp=0.5, z=(1.02, 1.08), fx="punch")),
    (22.35, 24.36, "clip", dict(src="2040", inp=1.5, z=(1.00, 1.06), fx="punch")),
    (24.36, 26.30, "clip", dict(src="1945", inp=1.0, z=(1.00, 1.06), fx="punch")),
    (26.30, 27.65, "photo", dict(src="m7710", mode="pan", dir=1, cx=0.49, span=0.12)),
    (27.65, 34.40, "g2", dict(trans="circle")),
    (34.40, 36.38, "clip", dict(src="1955", inp=2.0, z=(1.00, 1.07), fx="punch")),
    (36.38, 37.90, "photo", dict(src="m7707", mode="pan", dir=1, cx=0.45, span=0.35)),
    (37.90, 40.30, "clip", dict(src="1953", inp=1.0, z=(1.00, 1.06), fx="punch")),
    (40.30, 42.55, "photo", dict(src="pinkflowers")),
    (42.55, 45.40, "clip", dict(src="1950", inp=1.0, z=(1.00, 1.06), fx="punch")),
    (45.40, 47.30, "photo", dict(src="tree", mode="polaroid")),
    (47.30, 48.95, "clip", dict(src="1969", inp=1.0, z=(1.02, 1.08), fx="punch")),
    (48.95, 51.50, "photo", dict(src="whiteflowers", mode="pan", dir=-1, cx=0.5, span=0.45)),
    (51.50, 58.16, "g3", dict()),
    (58.16, 59.35, "clip", dict(src="1972", inp=0.8, z=(1.00, 1.06), fx="punch")),
    (59.35, 61.15, "clip", dict(src="2032", inp=0.5, z=(1.00, 1.06), fx="shift")),
    (61.15, 63.10, "clip", dict(src="1963", inp=3.0, z=(1.02, 1.09), fx="punch")),
    (63.10, 64.95, "photo", dict(src="big", mode="pan", dir=1)),
    (64.95, 66.45, "photo", dict(src="team1")),
    (66.45, 68.45, "clip", dict(src="1971", inp=0.2, z=(1.02, 1.08), fx="punch")),
    (68.45, DUR, "g4", dict(src="1975", inp=0.3)),
]

# style: white | gold | dark ; anim of the big line: letters | blur | slide
CAPTIONS = [
    dict(t=(0.00, 2.05), small="Мен —", big="ДЖЕТЫБАЕВА", after="Лязат Нұржігітқызы", script=True, anim="blur"),
    dict(t=(2.05, 4.45), pill="Әуезов ауданы әкімі", big="АППАРАТ БАСШЫСЫ", style="gold", anim="letters", decor=True),
    dict(t=(4.45, 6.30), icon="check", small="әдеп жөніндегі", big="УӘКІЛМІН", anim="slide"),
    dict(t=(6.40, 8.40), small="ұжымның", big="СЕНІМІНЕ", after="ие болу", anim="letters"),
    dict(t=(8.40, 10.10), small="әріптестерге", big="ҚОЛДАУ", after="көрсету", script=True, anim="blur"),
    dict(t=(10.10, 11.76), small="мен үшін үлкен", big="МӘРТЕБЕ", style="gold", anim="letters", decor=True),
    dict(t=(11.76, 13.30), small="менің", big="мақсатым", style="dark", anim="slide", y=300),
    dict(t=(13.30, 14.90), small="әрбір", big="ҚЫЗМЕТКЕР", anim="blur"),
    dict(t=(14.90, 16.80), small="өз қабілетін", big="ТОЛЫҚ АШАТЫН", anim="letters"),
    dict(t=(16.80, 18.80), small="жұмысқа", big="ЫНТАМЕН", after="келетін", script=True, style="gold", anim="slide"),
    dict(t=(18.80, 20.45), small="және өзін", big="ОРТАҚ ІСТІҢ", anim="blur"),
    dict(t=(20.45, 22.35), small="маңызды", big="БӨЛІГІ", after="ретінде", anim="letters"),
    dict(t=(22.35, 24.36), small="сезінетін", big="ОРТА", after="қалыптастыру", script=True, style="gold", anim="blur", decor=True),
    dict(t=(24.36, 26.30), small="өйткені ұжымдағы", big="ӨЗАРА СЕНІМ", anim="letters"),
    dict(t=(26.30, 27.65), pill="мен", big="СЫЙЛАСТЫҚ", anim="slide"),
    dict(t=(27.65, 28.45), big="ҚЫЗМЕТКЕРЛЕРДІҢ", anim="letters", y=820, nograd=True),
    dict(t=(34.40, 36.38), small="тікелей", big="ӘСЕР ЕТЕДІ", style="gold", anim="blur", decor=True),
    dict(t=(36.38, 37.90), small="мен бұл", big="БАҒЫТТА", anim="slide"),
    dict(t=(37.90, 40.30), small="ресми кездесулермен ғана", big="ШЕКТЕЛМЕЙ", anim="letters"),
    dict(t=(40.30, 42.55), small="әріптестермен", big="АШЫҚ ПІКІР", after="алмасуға", script=True, anim="blur"),
    dict(t=(42.55, 45.40), small="олардың", big="ҰСЫНЫСТАРЫН", after="тыңдауға", anim="slide"),
    dict(t=(45.40, 47.30), small="ұжымдық", big="МӘДЕНИЕТТІ", after="дамытуға", script=True, style="gold", anim="letters"),
    dict(t=(47.30, 48.95), small="ерекше", big="КӨҢІЛ БӨЛЕМІН", anim="blur"),
    dict(t=(49.00, 51.50), small="мен үшін", big="МЫҚТЫ ҰЖЫМ", style="gold", anim="letters", decor=True),
    dict(t=(51.50, 52.85), small="бір", big="мақсатты", after="көздейтін,", script=True, style="dark", anim="slide", y=210),
    dict(t=(52.85, 54.50), small="бір-бірін", big="қолдайтын", style="dark", anim="slide", y=210),
    dict(t=(54.50, 57.40), small="ортақ нәтижеге", big="бірге", after="қол жеткізетін", script=True, style="dark", anim="slide", y=210),
    dict(t=(57.40, 58.16), big="адамдар.", style="dark", anim="slide", y=300),
    dict(t=(58.16, 59.35), small="мен үшін", big="ҰЖЫМДАҒЫ", anim="blur"),
    dict(t=(59.35, 61.15), small="әрбір", big="АДАМНЫҢ", anim="letters"),
    dict(t=(61.15, 63.10), small="еңбегі мен орны", big="ЕРЕКШЕ", style="gold", anim="letters", decor=True),
    dict(t=(63.10, 64.95), small="себебі бізді", big="БІРІКТІРЕТІН", anim="blur"),
    dict(t=(64.95, 66.45), pill="ортақ", big="ҚҰНДЫЛЫҚ", anim="slide"),
    dict(t=(66.45, 68.45), pill="ортақ", big="ЖАУАПКЕРШІЛІК", after="бар", script=True, anim="letters"),
    dict(t=(68.45, DUR), small="ол —", big="ел игілігі", after="жолында абыроймен қызмет ету.", style="dark",
         anim="slide", y=200, big_at=69.05, after_at=70.45, after_dur=2.5, hold=True),
]

G2_ITEMS = [  # (start, number, symbol, label)
    (28.45, "1", "growth", "кәсіби даму"),
    (29.60, "2", "bars", "еңбек өнімділігі"),
    (31.85, "3", "check", "жұмыс тиімділігі"),
]

# grid of the g3 shot: every tile is a different meeting shot. Office shots (A) sit on the
# "even" cells of a checkerboard, small-room shots (B) on the odd ones, so look-alikes never touch.
TILE_COLS, TILE_ROWS, TILE_W, TILE_H = 5, 6, 150, 196
_TA = [("1943", 0.7), ("1953", 2), ("1966", 3), ("1945", 3), ("1968", 1), ("1950", 3), ("1944", 5), ("1965", 2),
       ("1954", 1), ("1946", 2), ("1955", 5), ("1951", 1)]
_TB = [("2030", 1.5), ("photo:m7707", 0), ("2034", 1.5), ("photo:m7710", 0), ("2029", 1), ("photo:m7719", 0),
       ("2032", 1.5)]
_TC = [("2044", 1.5), ("1983", 2), ("2047", 2), ("2035", 1.5), ("1223", 1.5), ("photo:m7701", 0), ("2048", 2),
       ("2040", 2), ("2041", 1), ("2037", 1), ("2039", 2)]


def _tile_layout():
    a, b, c, out = list(_TA), list(_TB), list(_TC), []
    for r in range(TILE_ROWS):
        for k in range(TILE_COLS):
            if (r + k) % 2 == 0:
                out.append(a.pop(0) if a else c.pop(0))
            else:
                out.append(b.pop(0) if b and (r * TILE_COLS + k) % 4 != 3 else (c.pop(0) if c else b.pop(0)))
    assert not a and not b and not c and len(set(out)) == len(out)
    return out


TILE_SOURCES = _tile_layout()
LANDSCAPE = {"2029", "2030", "2032", "2034"}  # landscape clips placed over a blurred background

# --------------------------------------------------------------------------
# time map (voice with shortened pauses) -> move everything to the new timing
# --------------------------------------------------------------------------
VOICE = f"{ROOT}/voice.m4a"
_TMAP = None
if os.path.exists(f"{ROOT}/timemap.json"):
    _TMAP = np.array(json.load(open(f"{ROOT}/timemap.json")))
    VOICE = f"{ROOT}/voice_tight.wav"


def TM(t):
    if _TMAP is None:
        return t
    return float(np.interp(t, _TMAP[:, 0], _TMAP[:, 1]))


if _TMAP is not None:
    DUR = round(TM(DUR_OLD) + 0.1, 2)
    N = int(math.ceil(DUR * FPS))
    SHOTS = [(TM(a), DUR if b >= DUR_OLD else TM(b), k, o) for a, b, k, o in SHOTS]
    for c in CAPTIONS:
        a, b = c["t"]
        if "after_at" in c and "after_dur" in c:
            c["after_dur"] = TM(c["after_at"] + c["after_dur"]) - TM(c["after_at"])
        c["t"] = (TM(a), DUR if b >= DUR_OLD else TM(b))
        for k in ("big_at", "after_at"):
            if k in c:
                c[k] = TM(c[k])
    G2_ITEMS = [(TM(ts), n, sym, lab) for ts, n, sym, lab in G2_ITEMS]

# --------------------------------------------------------------------------
# helpers
# --------------------------------------------------------------------------


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def eo(x):
    x = clamp(x)
    return 1 - (1 - x) ** 3


def eio(x):
    x = clamp(x)
    return 4 * x ** 3 if x < 0.5 else 1 - (-2 * x + 2) ** 3 / 2


def eback(x, s=1.7):
    x = clamp(x)
    return 1 + (s + 1) * (x - 1) ** 3 + s * (x - 1) ** 2


_fc = {}


def font(name, size):
    k = (name, size)
    if k not in _fc:
        _fc[k] = ImageFont.truetype(f"{FD}/{name}", size)
    return _fc[k]


def colorize(mask, color):
    im = Image.new("RGBA", mask.size, color + (255,))
    im.putalpha(mask)
    return im


def gradient_fill(mask, c1, c2, pad):
    w, h = mask.size
    g = np.clip((np.arange(h) - pad) / max(1, h - 2 * pad), 0, 1)[:, None]
    arr = np.zeros((h, w, 4), np.uint8)
    for i in range(3):
        arr[..., i] = (c1[i] * (1 - g) + c2[i] * g).astype(np.uint8)
    arr[..., 3] = np.array(mask)
    return Image.fromarray(arr, "RGBA")


def scale_alpha(img, a):
    if a >= 0.999:
        return img
    img = img.copy()
    img.putalpha(img.getchannel("A").point(lambda v: int(v * a)))
    return img


def paste(frame, img, x, y, alpha=1.0):
    if alpha <= 0.003 or img is None:
        return
    img = scale_alpha(img, alpha)
    frame.paste(img, (int(round(x)), int(round(y))), img)


def scaled(img, s):
    if abs(s - 1) < 0.004:
        return img
    w, h = img.size
    return img.resize((max(1, int(w * s)), max(1, int(h * s))), Image.BILINEAR)


def render_text(text, fnt, fill=WHITE, grad=None, shadow=None, glow=None, dot=None, pad=40, ref=None):
    """Returns (RGBA image, x positions of each char boundary)."""
    rl, rt, _, rb = fnt.getbbox(ref or text)
    l, _, r, _ = fnt.getbbox(text) if text.strip() else (0, 0, 1, 0)
    l = min(l, rl)
    w, h = max(1, r - l) + 2 * pad, rb - rt + 2 * pad
    ox, oy = pad - l, pad - rt
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).text((ox, oy), text, font=fnt, fill=255)
    fillim = gradient_fill(m, *grad, pad) if grad else colorize(m, fill)
    if dot and text.endswith("."):
        dm = Image.new("L", (w, h), 0)
        ImageDraw.Draw(dm).text((ox + fnt.getlength(text[:-1]), oy), ".", font=fnt, fill=255)
        fillim = Image.alpha_composite(fillim, colorize(dm, dot))
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    if glow:
        col, rad, k = glow
        gm = m.filter(ImageFilter.GaussianBlur(rad)).point(lambda v: min(255, int(v * k)))
        out = Image.alpha_composite(out, colorize(gm, col))
    if shadow:
        rad, a, dy = shadow
        sm = m.filter(ImageFilter.GaussianBlur(rad)).point(lambda v: int(v * a))
        sh = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        sh.paste(colorize(sm, (0, 0, 0)), (0, dy))
        out = Image.alpha_composite(out, sh)
    out = Image.alpha_composite(out, fillim)
    xs = [ox + fnt.getlength(text[:i]) for i in range(len(text) + 1)]
    return out, xs


def fit_font(name, text, size, maxw):
    while size > 40:
        l, _, r, _ = font(name, size).getbbox(text)
        if r - l <= maxw:
            break
        size -= 4
    return font(name, size)


_masks = {}


def rmask(w, h, r):
    k = (w, h, r)
    if k not in _masks:
        if len(_masks) > 64:
            _masks.clear()
        m = Image.new("L", (w, h), 0)
        ImageDraw.Draw(m).rounded_rectangle((0, 0, w - 1, h - 1), radius=r, fill=255)
        _masks[k] = m
    return _masks[k]


def soft_shadow(w, h, r, blur=30, a=90, color=(0, 0, 0)):
    m = Image.new("L", (w + 4 * blur, h + 4 * blur), 0)
    ImageDraw.Draw(m).rounded_rectangle((2 * blur, 2 * blur, 2 * blur + w, 2 * blur + h), radius=r, fill=a)
    return colorize(m.filter(ImageFilter.GaussianBlur(blur)), color), 2 * blur


# --------------------------------------------------------------------------
# static assets (built lazily per process)
# --------------------------------------------------------------------------
_assets = {}


def asset(key, fn):
    if key not in _assets:
        _assets[key] = fn()
    return _assets[key]


def top_gradient():
    a = np.zeros((H, W), np.float32)
    y = np.arange(H)[:, None]
    a[:] = np.clip(1 - y / 1050.0, 0, 1) ** 1.6 * 0.62
    m = Image.fromarray((a * 255).astype(np.uint8), "L")
    return colorize(m, (0, 0, 0))


def white_bg():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    img = np.ones((H, W, 3), np.float32) * np.array([246, 247, 249], np.float32)
    for cx, cy, rad, k in [(W * 0.95, H * 0.97, 520, 0.55), (W * 0.02, H * 0.0, 420, 0.35)]:
        d = np.exp(-(((xx - cx) ** 2 + (yy - cy) ** 2) / (2 * rad ** 2)))[..., None] * k
        img = img * (1 - d) + np.array([150, 205, 250], np.float32) * d
    return Image.fromarray(img.clip(0, 255).astype(np.uint8), "RGB")


def plus_shape(size=90, cross=False):
    s = size * 3
    m = Image.new("L", (s, s), 0)
    d = ImageDraw.Draw(m)
    t = s // 5
    d.rounded_rectangle((s // 2 - t // 2, s // 8, s // 2 + t // 2, s - s // 8), radius=t // 2, fill=255)
    d.rounded_rectangle((s // 8, s // 2 - t // 2, s - s // 8, s // 2 + t // 2), radius=t // 2, fill=255)
    if cross:
        m = m.rotate(45, resample=Image.BICUBIC)
    m = m.resize((size, size), Image.LANCZOS)
    pad = 20
    big = Image.new("L", (size + 2 * pad, size + 2 * pad), 0)
    big.paste(m, (pad, pad))
    img = gradient_fill(big, *GOLD, pad)
    glow = colorize(big.filter(ImageFilter.GaussianBlur(10)), (255, 140, 0))
    return Image.alpha_composite(glow, img)


def check_icon(size=128):
    pad = 30
    im = Image.new("RGBA", (size + 2 * pad, size + 2 * pad), (0, 0, 0, 0))
    sh, off = soft_shadow(size, size, size // 4, blur=12, a=70)
    im.paste(sh, (pad - off, pad - off + 6), sh)
    body = Image.new("RGBA", (size, size), (255, 255, 255, 235))
    im.paste(body, (pad, pad), rmask(size, size, size // 4))
    d = ImageDraw.Draw(im)
    c = pad + size // 2
    r = size * 0.28
    d.ellipse((c - r, c - r, c + r, c + r), fill=BLUE + (255,))
    d.line([(c - r * 0.45, c + r * 0.02), (c - r * 0.1, c + r * 0.35), (c + r * 0.5, c - r * 0.3)],
           fill=WHITE + (255,), width=max(3, size // 18), joint="curve")
    return im


def pill_img(text, fill=BLUE, size=46):
    f = font(F_PILL, size)
    l, t, r, b = f.getbbox(text)
    px, py = 28, 14
    w, h = r - l + 2 * px, b - t + 2 * py
    pad = 24
    im = Image.new("RGBA", (w + 2 * pad, h + 2 * pad), (0, 0, 0, 0))
    sh, off = soft_shadow(w, h, h // 2, blur=10, a=80)
    im.paste(sh, (pad - off, pad - off + 4), sh)
    body = Image.new("RGBA", (w, h), fill + (255,))
    im.paste(body, (pad, pad), rmask(w, h, h // 2))
    ImageDraw.Draw(im).text((pad + px - l, pad + py - t), text, font=f, fill=WHITE + (255,))
    return im


# --------------------------------------------------------------------------
# caption elements
# --------------------------------------------------------------------------


class El:
    def __init__(self, img, x, y, t0, anim, dur, xs=None, maker=None, text=None, pad=40, color=WHITE):
        self.img, self.x, self.y, self.t0, self.anim, self.dur = img, x, y, t0, anim, dur
        self.xs, self.maker, self.text, self.pad, self.color = xs, maker, text, pad, color
        self.cache = {}

    def draw(self, fr, t, a_out=1.0, dy_out=0.0):
        lt = t - self.t0
        if lt < 0 or a_out <= 0:
            return
        p = clamp(lt / self.dur) if self.dur > 0 else 1.0
        x, y = self.x, self.y + dy_out
        img = self.img
        an = self.anim
        if an == "fade":
            paste(fr, img, x, y + (1 - eo(p)) * 26, eo(p) * a_out)
        elif an == "pop":
            s = 0.4 + 0.6 * eback(p)
            im = scaled(img, s)
            paste(fr, im, x + (img.width - im.width) / 2, y + (img.height - im.height) / 2, clamp(p * 3) * a_out)
        elif an == "blur":
            e = eo(p)
            im = img
            r = (1 - e) * 18
            if r > 0.4:
                im = im.filter(ImageFilter.GaussianBlur(r))
            im = scaled(im, 1.14 - 0.14 * e)
            paste(fr, im, x + (img.width - im.width) / 2, y + (img.height - im.height) / 2, e * a_out)
        elif an == "slide":
            e = eo(p)
            im = img
            if e < 0.97:
                im = im.filter(ImageFilter.BoxBlur((1 - e) * 10))
            paste(fr, im, x + (1 - e) * 240, y, clamp(p * 2.2) * a_out)
        elif an == "letters":
            n = len(self.text)
            stag = min(0.045, 0.45 / max(1, n))
            for i, ch in enumerate(self.text):
                if ch == " ":
                    continue
                pi = clamp((lt - i * stag) / 0.24)
                if pi <= 0:
                    continue
                x0 = 0 if i == 0 else int(self.xs[i])
                x1 = img.width if i == n - 1 else int(self.xs[i + 1])
                sl = img.crop((x0, 0, x1, img.height))
                paste(fr, sl, x + x0, y + (1 - eo(pi)) * 46, eo(pi) * a_out)
        elif an == "type":
            k = int(round(p * len(self.text)))
            pref = self.text[:k]
            if pref not in self.cache:
                self.cache[pref] = self.maker(pref) if pref else None
            paste(fr, self.cache[pref], x, y, a_out)
            if lt < self.dur + 0.5 and int(lt * 4) % 2 == 0 or p < 1:
                f = self.maker.font
                cx = x + self.pad - f.getbbox(self.text)[0] + f.getlength(pref) + 6
                d = ImageDraw.Draw(fr)
                d.rectangle((cx, y + self.pad - 4, cx + 4, y + self.img.height - self.pad + 4), fill=SKY)
        elif an == "wipe":
            e = eo(p)
            if e >= 0.999:
                paste(fr, img, x, y, a_out)
                return
            w = img.width
            cut = e * (w + 60)
            ramp = np.clip((cut - np.arange(w)) / 60.0, 0, 1)
            a = (np.array(img.getchannel("A"), np.float32) * ramp[None, :]).astype(np.uint8)
            im = img.copy()
            im.putalpha(Image.fromarray(a, "L"))
            paste(fr, im, x, y, a_out)


class TextMaker:
    def __init__(self, fnt, ref, **kw):
        self.font, self.ref, self.kw = fnt, ref, kw

    def __call__(self, s):
        return render_text(s, self.font, ref=self.ref, **self.kw)[0]


def build_caption(c):
    style = c.get("style", "white")
    t0, t1 = c["t"]
    dark = style == "dark"
    rows = []  # (img, anim, start, dur, extra)
    if c.get("icon"):
        rows.append((check_icon(), "pop", t0, 0.35, {}, 30))
    if c.get("pill"):
        rows.append((pill_img(c["pill"], fill=BLUE), "pop", t0, 0.3, {}, 24))
    if c.get("small"):
        txt = c["small"]
        if dark:
            mk = TextMaker(font(F_MED, 62), txt, fill=DARK, pad=40)
            img = mk(txt)
            dur = clamp(len(txt) * 0.04, 0.2, 0.6)
            rows.append((img, "type", t0, dur, dict(maker=mk, text=txt, color=DARK), 40))
        else:
            img, _ = render_text(txt, font(F_SMALL, 58), fill=WHITE, shadow=(8, 0.65, 3))
            rows.append((img, "fade", t0, 0.3, {}, 40))
    big = c["big"]
    big_at = c.get("big_at", t0 + (0.1 if c.get("small") or c.get("pill") else 0))
    if dark:
        f = fit_font(F_HEAVY, big, 200, 960)
        img, xs = render_text(big, f, fill=DARK, dot=SKY)
    elif style == "gold":
        f = fit_font(F_BIG, big, 190, 960)
        img, xs = render_text(big, f, grad=GOLD, glow=((255, 110, 0), 22, 1.5), shadow=(12, 0.5, 5), pad=50)
    else:
        f = fit_font(F_BIG, big, 180, 960)
        img, xs = render_text(big, f, fill=WHITE, shadow=(14, 0.6, 5), pad=50)
    an = c.get("anim", "blur")
    bdur = {"letters": 0.24 + min(0.045, 0.45 / len(big)) * len(big), "blur": 0.35, "slide": 0.32}[an]
    pad_big = 40 if dark else 50
    rows.append((img, an, big_at, bdur, dict(xs=xs, text=big), pad_big))
    if c.get("after"):
        txt = c["after"]
        at = c.get("after_at", big_at + 0.3)
        if dark and not c.get("script"):
            mk = TextMaker(font(F_MED, 62), txt, fill=DARK, dot=SKY, pad=40)
            img = mk(txt)
            rows.append((img, "type", at, c.get("after_dur", 0.5), dict(maker=mk, text=txt, color=DARK), 40))
        elif c.get("script"):
            col = SKY if dark else LIGHT_SKY
            img, _ = render_text(txt, font(F_SCRIPT, 82), fill=col, shadow=None if dark else (8, 0.85, 3))
            rows.append((img, "wipe", at, 0.45, {}, 40))
        else:
            img, _ = render_text(txt, font(F_SMALL, 58), fill=WHITE, shadow=(8, 0.65, 3))
            rows.append((img, "fade", at, 0.3, {}, 40))
    # layout: stack, centred
    y = c.get("y", 250)
    els, big_box = [], None
    for img, an, st, dur, extra, pad in rows:
        ch = img.height - 2 * pad
        x = (W - img.width) / 2
        el = El(img, x, y - pad, st, an, dur, pad=pad, **extra)
        els.append(el)
        if extra.get("xs") is not None:
            big_box = (x + pad, y, x + img.width - pad, y + ch)
        y += ch + 16
    decor = []
    if c.get("decor") and big_box:
        x0, y0, x1, y1 = big_box
        decor = [(asset("plus", plus_shape), x0 - 120, y0 - 70, big_at + 0.25, -60),
                 (asset("cross", lambda: plus_shape(70, True)), x1 + 10, y1 - 10, big_at + 0.35, 60)]
    return dict(els=els, decor=decor, t0=t0, t1=t1, hold=c.get("hold", False),
                grad=not dark and not c.get("nograd"))


_caps = {}


def draw_caption(fr, i, t):
    c = CAPTIONS[i]
    if i not in _caps:
        _caps[i] = build_caption(c)
    cap = _caps[i]
    a_out, dy = 1.0, 0.0
    if not cap["hold"]:
        q = clamp((cap["t1"] - t) / 0.14)
        a_out, dy = q, -(1 - q) * 14
    for el in cap["els"]:
        el.draw(fr, t, a_out, dy)
    for img, x, y, st, rot in cap["decor"]:
        p = clamp((t - st) / 0.35)
        if p <= 0:
            continue
        im = scaled(img, 0.3 + 0.7 * eback(p)).rotate(rot * (1 - eo(p)), resample=Image.BICUBIC, expand=True)
        bob = math.sin((t - st) * 3) * 6
        paste(fr, im, max(8, x - im.width / 2 + img.width / 2), y - im.height / 2 + img.height / 2 + bob + dy,
              clamp(p * 3) * a_out)


# --------------------------------------------------------------------------
# sources
# --------------------------------------------------------------------------


def probe_frames(name):
    d = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                       "-of", "csv=p=0", f"{BR}/{name}.mp4"]).decode().strip())
    return int(d * FPS) - 2


class Reader:
    def __init__(self, name):
        self.name, self.p, self.next, self.last = name, None, None, None
        self.nf = probe_frames(name)

    def open(self, fi):
        if self.p:
            self.p.kill()
        self.p = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-ss", f"{fi / FPS:.4f}", "-i",
                                   f"{BR}/{self.name}.mp4", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                                  stdout=subprocess.PIPE)
        self.next = fi

    def get(self, t):
        fi = min(int(round(t * FPS)), self.nf)
        if self.p is None or fi < self.next or fi > self.next + 45:
            self.open(fi)
        while self.next <= fi:
            buf = self.p.stdout.read(W * H * 3)
            if len(buf) < W * H * 3:
                if self.last is None:
                    self.open(max(0, fi - 10))
                    continue
                self.next = fi + 1
                break
            self.last = buf
            self.next += 1
        return Image.frombytes("RGB", (W, H), self.last)


_readers = {}


def clip_frame(name, t):
    if name not in _readers:
        _readers[name] = Reader(name)
    return _readers[name].get(t)


def zoom(img, z, cx=0.5, cy=0.5, dx=0.0):
    if abs(z - 1) < 1e-3 and abs(dx) < 0.5:
        return img
    w, h = W / z, H / z
    x0 = clamp(cx * W - w / 2 + dx, 0, W - w)
    y0 = clamp(cy * H - h / 2, 0, H - h)
    return img.resize((W, H), Image.BILINEAR, box=(x0, y0, x0 + w, y0 + h))


def _load_photo(name):
    return asset(("src", name), lambda: ImageOps.exif_transpose(Image.open(f"{PH}/{name}.jpg")).convert("RGB"))


def _blur_bg(src, dark=0.45):
    sw, sh = src.size
    s = max(W / sw, H / sh)
    im = src.resize((int(sw * s) + 1, int(sh * s) + 1), Image.BILINEAR)
    im = im.crop(((im.width - W) // 2, (im.height - H) // 2, (im.width - W) // 2 + W, (im.height - H) // 2 + H))
    im = im.resize((W // 8, H // 8), Image.BILINEAR).filter(ImageFilter.GaussianBlur(6)).resize((W, H), Image.BICUBIC)
    return Image.blend(im, Image.new("RGB", (W, H), (0, 0, 0)), dark)


def framed_card(src, width, border=14, bottom=None, radius=28):
    """Photo inside a white frame (rounded card, or polaroid when bottom is set)."""
    sw, sh = src.size
    iw = width - 2 * border
    ih = int(sh * iw / sw)
    bottom = border if bottom is None else bottom
    w, h = width, ih + border + bottom
    card = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    card.paste(Image.new("RGBA", (w, h), (252, 252, 250, 255)), (0, 0), rmask(w, h, radius))
    photo = src.resize((iw, ih), Image.LANCZOS)
    card.paste(photo, (border, border), rmask(iw, ih, max(4, radius - border)))
    pad = 60
    out = Image.new("RGBA", (w + 2 * pad, h + 2 * pad), (0, 0, 0, 0))
    sh_img, off = soft_shadow(w, h, radius, blur=26, a=150)
    out.paste(sh_img, (pad - off, pad - off + 22), sh_img)
    out.paste(card, (pad, pad), card)
    return out


def photo_frame(o, lt, ln):
    mode = o.get("mode", "card")
    if mode == "pan":
        # full-bleed: photo scaled to screen height, slow pan across the group
        src = _load_photo(o["src"])
        sw, sh = src.size
        k = asset(("panimg", o["src"]), lambda: src.resize((int(sw * H * 1.04 / sh), int(H * 1.04)), Image.LANCZOS))
        p = eio(lt / ln)
        d = o.get("dir", 1)
        if "cx" in o:
            span = W * o.get("span", 0.2)
            x0 = k.width * o["cx"] - W / 2 - span / 2 * d + span * p * d
        else:
            span = (k.width - W) * 0.75
            x0 = (k.width - W) / 2 - span / 2 * d + span * p * d
        z = 1.0 + 0.10 * (1 - eo(lt / 0.3))
        w, h = W / z, H / z
        x0 = clamp(x0 + (W - w) / 2, 0, k.width - w)
        y0 = (k.height - h) / 2
        return k.resize((W, H), Image.BILINEAR, box=(x0, y0, x0 + w, y0 + h))
    if mode == "polaroid":
        src = _load_photo(o["src"])
        fr = asset(("bg", o["src"]), lambda: _blur_bg(src)).copy()
        card = asset(("pol", o["src"]), lambda: framed_card(src, 760, border=28, bottom=120, radius=10))
        e = eo(lt / 0.45)
        rot = -14 + 10 * e + 1.5 * clamp(lt / ln)
        im = scaled(card, 1.12 - 0.12 * e + 0.03 * lt / ln).rotate(rot, resample=Image.BICUBIC, expand=True)
        paste(fr, im, W / 2 - im.width / 2, 1130 - im.height / 2 - (1 - e) * 500, clamp(e * 2))
        return fr
    if mode == "fan":
        names = o["srcs"]  # left, right, centre(front)
        srcs = [_load_photo(n) for n in names]
        fr = asset(("bg", names[2]), lambda: _blur_bg(srcs[2], 0.5)).copy()
        slots = [(-215, -11, 0.00), (215, 11, 0.10), (0, 0, 0.22)]
        for (dx, ang, st), n, src in zip(slots, names, srcs):
            card = asset(("fan", n), lambda: framed_card(src, 700))
            e = eo((lt - st) / 0.42)
            if e <= 0:
                continue
            breath = 0.02 * math.sin(lt * 2.2 + dx)
            im = scaled(card, 0.92 + 0.08 * e + breath)
            im = im.rotate(ang * e + (0 if dx == 0 else -ang * 0.4 * (1 - e)), resample=Image.BICUBIC, expand=True)
            x = W / 2 + dx * e - im.width / 2
            y = 1170 + (1 - e) * 700 + abs(dx) * 0.12 - im.height / 2
            paste(fr, im, x, y, clamp(e * 2))
        return fr
    # default: single framed card over blurred background
    src = _load_photo(o["src"])
    fr = asset(("bg", o["src"]), lambda: _blur_bg(src)).copy()
    card = asset(("card", o["src"]), lambda: framed_card(src, 980))
    e = eo(lt / 0.35)
    im = scaled(card, (0.85 + 0.15 * e) * (1 + 0.05 * lt / ln))
    paste(fr, im, W / 2 - im.width / 2, 1180 + (1 - e) * 120 - im.height / 2, clamp(e * 1.5))
    return fr


def card_on(fr, src, rect, radius, focus_y=0.42, shadow_a=0.0):
    x0, y0, x1, y1 = [int(round(v)) for v in rect]
    w, h = x1 - x0, y1 - y0
    s = max(w / W, h / H)
    cw, ch = w / s, h / s
    bx = clamp(W / 2 - cw / 2, 0, W - cw)
    by = clamp(focus_y * H - ch / 2, 0, H - ch)
    im = src.resize((w, h), Image.BILINEAR, box=(bx, by, bx + cw, by + ch))
    if shadow_a > 0.01:
        sh, off = asset(("shadow", w, h, radius), lambda: soft_shadow(w, h, radius, blur=30, a=110))
        paste(fr, sh, x0 - off, y0 - off + 20, shadow_a)
    if radius > 1:
        fr.paste(im, (x0, y0), rmask(w, h, int(radius)))
    else:
        fr.paste(im, (x0, y0))


def lerp_rect(a, b, p):
    return [a[i] + (b[i] - a[i]) * p for i in range(4)]


# --------------------------------------------------------------------------
# graphic scenes
# --------------------------------------------------------------------------


def g1_frame(o, t, t0, t1):
    lt = t - t0
    fr = asset("white", white_bg).copy()
    src = clip_frame(o["src"], o["inp"] + lt)
    p = eio(lt / 0.5)
    rect = lerp_rect((0, 0, W, H), (70, 800, 1010, 1440), p)
    card_on(fr, src, rect, 48 * p, focus_y=0.40, shadow_a=p)
    return fr


def liquid_bg(t):
    h, w = 192, 108
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    x /= w
    y /= h
    f = (np.sin(2.4 * x * 3.1 + 1.5 * np.sin(1.9 * y * 3.1 + 0.7 * t)) +
         0.8 * np.sin(3.3 * y * 3.1 - 1.1 * x * 3.1 + 0.5 * t) +
         0.5 * np.sin(5.0 * (x + y) + 0.9 * t))
    f = (f - f.min()) / (f.max() - f.min() + 1e-6)
    stops = np.array([[200, 60, 8], [255, 110, 10], [255, 160, 40], [255, 205, 110]], np.float32)
    idx = f * (len(stops) - 1)
    i0 = np.clip(idx.astype(int), 0, len(stops) - 2)
    fr = (idx - i0)[..., None]
    col = stops[i0] * (1 - fr) + stops[i0 + 1] * fr
    vig = (1 - 0.35 * (((x - 0.5) ** 2 + (y - 0.5) ** 2) * 2.2))[..., None]
    col = np.clip(col * vig, 0, 255).astype(np.uint8)
    return Image.fromarray(col, "RGB").resize((W, H), Image.BICUBIC)


def glass_icon(content):
    size = 340
    pad = 60
    im = Image.new("RGBA", (size + 2 * pad, size + 2 * pad), (0, 0, 0, 0))
    sh, off = soft_shadow(size, size, 92, blur=26, a=90, color=(130, 40, 0))
    im.paste(sh, (pad - off, pad - off + 18), sh)
    g = np.zeros((size, size, 4), np.uint8)
    g[..., :3] = 255
    g[..., 3] = np.linspace(120, 45, size)[:, None].astype(np.uint8)
    body = Image.fromarray(g, "RGBA")
    m = rmask(size, size, 92)
    layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
    layer.paste(body, (pad, pad), m)
    im = Image.alpha_composite(im, layer)
    ImageDraw.Draw(im).rounded_rectangle((pad, pad, pad + size - 1, pad + size - 1), radius=92,
                                         outline=(255, 255, 255, 200), width=3)
    if content is not None:
        im.paste(content, (pad + (size - content.width) // 2, pad + (size - content.height) // 2), content)
    return im


def icon_number(n):
    img, _ = render_text(n, font(F_MED, 210), grad=((255, 255, 255), (205, 210, 220)), shadow=(6, 0.25, 3), pad=20)
    return img


def icon_symbol(kind):
    s = 220
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    col = (250, 250, 252, 255)
    wdt = 20
    if kind == "growth":
        d.line([(25, 175), (85, 115), (125, 145), (190, 65)], fill=col, width=wdt, joint="curve")
        d.line([(140, 62), (192, 62), (192, 114)], fill=col, width=wdt, joint="curve")
    elif kind == "bars":
        for i, hh in enumerate([70, 120, 175]):
            x = 30 + i * 62
            d.rounded_rectangle((x, 200 - hh, x + 40, 200), radius=12, fill=col)
    else:
        d.ellipse((20, 20, 200, 200), outline=col, width=wdt)
        d.line([(65, 112), (98, 145), (158, 80)], fill=col, width=wdt, joint="curve")
    sh = colorize(im.getchannel("A").filter(ImageFilter.GaussianBlur(6)).point(lambda v: v // 4), (120, 40, 0))
    out = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    out.paste(sh, (0, 4), sh)
    return Image.alpha_composite(out, im)


def cursor_img():
    s = 3
    pts = [(0, 0), (0, 62), (16, 48), (28, 74), (40, 69), (28, 43), (48, 43)]
    pts = [(x * s + 12, y * s + 12) for x, y in pts]
    im = Image.new("RGBA", (180, 260), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.polygon(pts, fill=(255, 255, 255, 255), outline=(15, 15, 15, 255), width=8)
    im = im.resize((90, 130), Image.LANCZOS)
    sh = colorize(im.getchannel("A").filter(ImageFilter.GaussianBlur(4)).point(lambda v: v // 3), (0, 0, 0))
    out = Image.new("RGBA", im.size, (0, 0, 0, 0))
    out.paste(sh, (3, 5), sh)
    return Image.alpha_composite(out, im)


def halftone_ring(fr, cx, cy, R, width, color, spacing=26, maxr=8.0):
    x = np.arange((cx - R - width) // spacing * spacing, cx + R + width, spacing)
    y = np.arange((cy - R - width) // spacing * spacing, cy + R + width, spacing)
    xx, yy = np.meshgrid(x, y)
    d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
    k = 1 - np.abs(d - R) / width
    sel = (k > 0) & (xx > -10) & (xx < W + 10) & (yy > -10) & (yy < H + 10)
    dr = ImageDraw.Draw(fr)
    for px, py, kk in zip(xx[sel], yy[sel], k[sel]):
        r = maxr * kk
        if r > 0.8:
            dr.ellipse((px - r, py - r, px + r, py + r), fill=color)


def g2_frame(o, t, t0, t1):
    fr = liquid_bg(t)
    cx, cy = W / 2, 900
    for i, (ts, num, sym, label) in enumerate(G2_ITEMS):
        te = G2_ITEMS[i + 1][0] if i + 1 < len(G2_ITEMS) else t1 + 1
        if t < ts or t > te:
            continue
        lt = t - ts
        click = 0.42
        # icon
        a_icon = asset(("gi", num), lambda: glass_icon(icon_number(num)))
        b_icon = asset(("gs", sym), lambda: glass_icon(icon_symbol(sym)))
        p = clamp(lt / 0.38)
        s = 0.55 + 0.45 * eback(p)
        s *= 1 - 0.07 * math.sin(math.pi * clamp((lt - click) / 0.2))
        ex = clamp((t - (te - 0.15)) / 0.15)
        s *= 1 + 0.15 * ex
        alpha = clamp(p * 3) * (1 - ex)
        rot = -14 * (1 - eo(p))
        xf = clamp((lt - click) / 0.15)
        for img, a in ((a_icon, 1 - xf), (b_icon, xf)):
            if a <= 0:
                continue
            im = scaled(img, s)
            if abs(rot) > 0.3:
                im = im.rotate(rot, resample=Image.BICUBIC, expand=True)
            paste(fr, im, cx - im.width / 2, cy - im.height / 2, alpha * a)
        # halftone ripple
        rp = (lt - click) / 0.6
        if 0 < rp < 1:
            halftone_ring(fr, cx, cy, 200 + 520 * eo(rp), 90 * (1 - rp) + 20, (255, 236, 210))
        # cursor
        cp = eio((lt - 0.05) / 0.37)
        ca = clamp(lt / 0.1) * (1 - clamp((lt - 0.9) / 0.2))
        if ca > 0:
            cur = asset("cursor", cursor_img)
            px = W * 0.88 + (cx + 40 - W * 0.88) * cp
            py = H * 0.80 + (cy + 50 - H * 0.80) * cp
            press = 0.88 if 0 < lt - click < 0.12 else 1.0
            paste(fr, scaled(cur, press), px, py, ca)
        # label (typewriter)
        if lt > click:
            lab = asset(("lab", label), lambda: TextMaker(font(F_MED, 64), label, fill=WHITE, shadow=(8, 0.35, 3)))
            k = int(round(clamp((lt - click) / 0.4) * len(label)))
            pref = label[:k]
            if pref:
                im = asset(("labp", label, pref), lambda: lab(pref))
                full_w = asset(("labw", label), lambda: lab(label).width)
                paste(fr, im, cx - full_w / 2, cy + 215, 1 - ex)
        # step counter pill
        pill_txt = asset(("stepd", num), lambda: _dark_pill(f"{num} / 3"))
        paste(fr, pill_txt, cx - pill_txt.width / 2, 560, clamp(p * 2) * (1 - ex))
    return fr


def _dark_pill(text):
    f = font(F_PILL, 38)
    l, t, r, b = f.getbbox(text)
    px, py, pad = 24, 12, 20
    w, h = r - l + 2 * px, b - t + 2 * py
    im = Image.new("RGBA", (w + 2 * pad, h + 2 * pad), (0, 0, 0, 0))
    body = Image.new("RGBA", (w, h), (255, 255, 255, 70))
    im.paste(body, (pad, pad), rmask(w, h, h // 2))
    ImageDraw.Draw(im).rounded_rectangle((pad, pad, pad + w - 1, pad + h - 1), radius=h // 2,
                                         outline=(255, 255, 255, 190), width=2)
    ImageDraw.Draw(im).text((pad + px - l, pad + py - t), text, font=f, fill=(255, 255, 255, 255))
    return im


def tile_images():
    os.makedirs(f"{ROOT}/tiles", exist_ok=True)
    tw, th = TILE_W, TILE_H
    out = []
    for name, ts in TILE_SOURCES:
        fn = f"{ROOT}/tiles/{name.replace(':', '_')}.png"
        if not os.path.exists(fn):
            if name.startswith("photo:"):
                src = ImageOps.exif_transpose(Image.open(f"{PH}/{name[6:]}.jpg")).convert("RGB")
            else:
                raw = subprocess.check_output(["ffmpeg", "-loglevel", "error", "-ss", str(ts), "-i",
                                               f"{BR}/{name}.mp4", "-frames:v", "1", "-f", "rawvideo",
                                               "-pix_fmt", "rgb24", "-"])
                src = Image.frombytes("RGB", (W, H), raw)
                if name in LANDSCAPE:
                    src = src.crop((0, 1040 - 304, W, 1040 + 304))
            sw, sh = src.size
            s = max(tw * 2 / sw, th * 2 / sh)
            im = src.resize((int(sw * s) + 1, int(sh * s) + 1), Image.LANCZOS)
            top = int((im.height - th * 2) * 0.3)
            im = im.crop(((im.width - tw * 2) // 2, top, (im.width - tw * 2) // 2 + tw * 2, top + th * 2))
            im = im.resize((tw, th), Image.LANCZOS)
            im.save(fn)
        im = Image.open(fn).convert("RGBA")
        im.putalpha(rmask(tw, th, 16))
        out.append(im)
    return out


def g3_frame(o, t, t0, t1):
    fr = asset("white", white_bg).copy()
    tiles = asset("tiles", tile_images)
    cols, rows, tw, th, gap = TILE_COLS, TILE_ROWS, TILE_W, TILE_H, 14
    gx0 = (W - (cols * tw + (cols - 1) * gap)) / 2
    gy0 = 600
    cells = [(r, c) for r in range(rows) for c in range(cols)]
    cr, cc = (rows - 1) / 2, (cols - 1) / 2
    cells.sort(key=lambda rc: ((rc[0] - cr) * 1.4) ** 2 + (rc[1] - cc) ** 2)
    order = list(range(len(cells)))
    tile_idx = [r * cols + c for r, c in cells]  # one fixed, unique tile per cell
    lt = t - t0
    zoom_all = 1.0 + 0.04 * clamp(lt / (t1 - t0))
    for k in order:
        r, c = cells[k]
        st = 0.2 + k * 0.14
        p = clamp((lt - st) / 0.28)
        if p <= 0:
            continue
        s = (0.3 + 0.7 * eback(p)) * zoom_all
        im = scaled(tiles[tile_idx[k]], s)
        x = gx0 + c * (tw + gap) + tw / 2
        y = gy0 + r * (th + gap) + th / 2
        x = W / 2 + (x - W / 2) * zoom_all
        y = (gy0 + rows * (th + gap) / 2) + (y - (gy0 + rows * (th + gap) / 2)) * zoom_all
        paste(fr, im, x - im.width / 2, y - im.height / 2, clamp(p * 2.5))
    return fr


def g4_frame(o, t, t0, t1):
    lt = t - t0
    fr = asset("white", white_bg).copy()
    src = clip_frame(o["src"], o["inp"] + lt)
    p = eio(lt / 0.55)
    rect = lerp_rect((0, 0, W, H), (170, 830, 910, 1760), p)
    card_on(fr, src, rect, 52 * p, focus_y=0.45, shadow_a=p)
    return fr


# --------------------------------------------------------------------------
# frame assembly
# --------------------------------------------------------------------------


def shot_index(t):
    for i, (a, b, _, _) in enumerate(SHOTS):
        if a <= t < b:
            return i
    return len(SHOTS) - 1


def shot_frame(i, t):
    t0, t1, kind, o = SHOTS[i]
    lt = t - t0
    ln = t1 - t0
    if kind == "clip":
        img = clip_frame(o["src"], o["inp"] + lt)
        z0, z1 = o.get("z", (1, 1))
        z = z0 + (z1 - z0) * clamp(lt / ln)
        dx = 0.0
        if o.get("fx") == "punch":
            z *= 1 + 0.12 * (1 - eo(lt / 0.24))
        elif o.get("fx") == "shift":
            z *= 1.06
            dx = (1 - eo(lt / 0.3)) * 90
        return zoom(img, z, 0.5, 0.45, dx), True
    if kind == "photo":
        return photo_frame(o, lt, ln), True
    fn = {"g1": g1_frame, "g2": g2_frame, "g3": g3_frame, "g4": g4_frame}[kind]
    return fn(o, t, t0, t1), False


def render_frame(fi):
    t = fi / FPS
    i = shot_index(t)
    fr, needs_grad = shot_frame(i, t)
    t0, _, kind, o = SHOTS[i]
    if o.get("trans") == "circle" and t - t0 < 0.4 and i > 0:
        prev, _ = shot_frame(i - 1, t)
        p = eo((t - t0) / 0.4)
        R = p * 1150
        m = Image.new("L", (W, H), 0)
        ImageDraw.Draw(m).ellipse((W / 2 - R, 900 - R, W / 2 + R, 900 + R), fill=255)
        prev.paste(fr, (0, 0), m)
        halftone_ring(prev, W / 2, 900, R + 40, 70, (255, 200, 120))
        fr = prev
    active = [k for k, c in enumerate(CAPTIONS) if c["t"][0] <= t < c["t"][1]]
    if needs_grad and not any(CAPTIONS[k].get("nograd") for k in active):
        paste(fr, asset("topgrad", top_gradient), 0, 0)
    for k in active:
        draw_caption(fr, k, t)
    # final fade to white
    if t > DUR - 0.35:
        fr = Image.blend(fr, Image.new("RGB", (W, H), (255, 255, 255)), eo((t - (DUR - 0.35)) / 0.35))
    return fr


def work(args):
    a, b, idx = args
    out = f"{ROOT}/out/seg{idx:02d}.mp4"
    p = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                          "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium",
                          "-crf", "18", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    for fi in range(a, b):
        p.stdin.write(render_frame(fi).tobytes())
        if (fi - a) % 150 == 0:
            print(f"[w{idx}] {fi - a}/{b - a}", flush=True)
    p.stdin.close()
    p.wait()
    return out


def sfx_track(path):
    sr = 48000
    a = np.zeros(int(DUR * sr) + sr, np.float32)
    rng = np.random.default_rng(3)

    def whoosh(t, dur=0.45, gain=0.18):
        n = int(dur * sr)
        noise = rng.standard_normal(n).astype(np.float32)
        # simple one-pole low-pass with sweeping cutoff
        out = np.zeros(n, np.float32)
        y = 0.0
        for k in range(n):
            c = 0.02 + 0.25 * math.sin(math.pi * k / n)
            y += c * (noise[k] - y)
            out[k] = y
        env = np.sin(np.linspace(0, math.pi, n)) ** 2
        s = int(t * sr)
        a[s:s + n] += out * env * gain * 3

    def click(t, gain=0.25):
        n = int(0.03 * sr)
        tt = np.arange(n) / sr
        s = int(t * sr)
        a[s:s + n] += (np.sin(2 * math.pi * 1800 * tt) * np.exp(-tt * 180) * gain).astype(np.float32)

    for t in [TM(x) for x in (0.0, 11.76, 27.65, 51.5, 68.45)]:
        whoosh(max(0, t - 0.15), 0.55, 0.22)
    for c in CAPTIONS:
        if c.get("style") == "gold":
            whoosh(max(0, c["t"][0] - 0.05), 0.35, 0.10)
    for ts, *_ in G2_ITEMS:
        click(ts + 0.42)
    a = np.clip(a, -1, 1)
    import wave
    with wave.open(path, "w") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((a * 32767).astype(np.int16).tobytes())


def main():
    mode = sys.argv[1]
    if mode == "mux":
        mux()
        print("done", f"{ROOT}/out/final.mp4")
        return
    if mode == "still":
        os.makedirs(f"{ROOT}/stills", exist_ok=True)
        for s in sys.argv[2:]:
            t = float(s)
            render_frame(int(round(t * FPS))).save(f"{ROOT}/stills/t{t:06.2f}.jpg", quality=88)
        return
    workers = int(sys.argv[2]) if len(sys.argv) > 2 else 4
    tile_images()  # build cache once
    step = math.ceil(N / workers)
    jobs = [(k * step, min(N, (k + 1) * step), k) for k in range(workers)]
    from multiprocessing import Pool
    with Pool(workers) as pool:
        segs = pool.map(work, jobs)
    sfx_track(f"{ROOT}/out/sfx.wav")
    mux(segs)


def mux(segs=None):
    if segs is None:
        segs = [f"{ROOT}/out/seg{k:02d}.mp4" for k in range(4)]
    with open(f"{ROOT}/out/list.txt", "w") as f:
        for s in segs:
            f.write(f"file '{s}'\n")
    if not os.path.exists(f"{ROOT}/out/sfx.wav"):
        sfx_track(f"{ROOT}/out/sfx.wav")
    music = f"{ROOT}/music.wav"
    inputs = ["-i", VOICE, "-i", f"{ROOT}/out/sfx.wav"]
    fc = "[1:a]loudnorm=I=-13:TP=-1.2:LRA=7,aresample=48000,asplit=2[v][key];[2:a]volume=0.6[s];"
    if os.path.exists(music):
        inputs += ["-i", music]
        fc += ("[3:a]aresample=48000,volume=0.85[m0];"
               "[m0][key]sidechaincompress=threshold=0.06:ratio=2.5:attack=40:release=350:makeup=1[m];"
               "[v][s][m]amix=inputs=3:duration=first:normalize=0,alimiter=limit=0.8:level=false[a]")
    else:
        fc += "[key]anullsink;[v][s]amix=inputs=2:duration=first:normalize=0[a]"
    subprocess.check_call(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i",
                           f"{ROOT}/out/list.txt"] + inputs + ["-filter_complex", fc,
                           "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                           "-t", str(DUR), "-movflags", "+faststart", f"{ROOT}/out/final.mp4"])
    print("done", f"{ROOT}/out/final.mp4")


if __name__ == "__main__":
    main()
