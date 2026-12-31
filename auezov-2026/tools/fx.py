"""Look of the graphics (learned from the reference reel): orange silk background, glass tiles, halftone rings, tall gold letters
that flare in one by one, pixel glints, word-by-word subtitles.  Everything is drawn with skia on a 1080x1920 canvas."""
import functools, math, pathlib, re
import numpy as np, skia
R = pathlib.Path(__file__).resolve().parent.parent; W, H = 1080, 1920
tf = lambda n: skia.Typeface.MakeFromFile(str(R / 'build/fonts' / n))
BIG, TXT, BOLD = tf('FiraSansExtraCondensed-wght-800.ttf'), tf('Geologica-500.ttf'), tf('Geologica-700.ttf')
G0, G1, G2 = 0xFFFFE04A, 0xFFF9A816, 0xFFE8531B
C4 = lambda c, a=1.: skia.Color4f(skia.Color(c >> 16 & 255, c >> 8 & 255, c & 255, int(255 * max(0, min(1, a)))))
clamp = lambda x, a=0., b=1.: max(a, min(b, x))
eo = lambda x: 1 - (1 - clamp(x)) ** 3                       # ease out
def back(x, s=1.6): x = clamp(x); return 1 + (s + 1) * (x - 1) ** 3 + s * (x - 1) ** 2   # with a small overshoot
def paint(a=1., color=0xFFFFFF, **k): p = skia.Paint(AntiAlias=True, **k); p.setColor4f(C4(color, a)); return p
def vgrad(y0, y1, cols=(G0, G1, G2), pos=None): return skia.GradientShader.MakeLinear([(0, y0), (0, y1)], list(cols), pos)
@functools.lru_cache(None)
def font(name, size): f = skia.Font({'big': BIG, 'txt': TXT, 'bold': BOLD}[name], size); f.setSubpixel(True); f.setEdging(skia.Font.Edging.kAntiAlias); return f
blur = lambda s: skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, s)

def bg_frame(t, hue=0):
    """moving orange silk, computed small and enlarged"""
    y, x = np.mgrid[0:160, 0:90] / 90.; t = t * .35 + hue * 3.1
    a = x * 1.5 + .55 * np.sin(1.7 * y + t) + .25 * np.sin(3.1 * x - 1.3 * y + t * 1.4)
    b = y * .9 - .5 * np.sin(2.1 * x + 1.2 + t * .8) + .2 * np.cos(2.7 * y - t)
    f1 = np.mod(a * .55 + b * .35, 1.); fold = np.where(f1 < .12, f1 / .12, 1 - (f1 - .12) / .88)
    v = np.clip(.18 + .62 * fold ** 1.5 + .22 * np.sin(b * 2.2 + t), 0, 1)
    v *= 1 - .45 * np.clip((np.hypot((x - .5) * 1.1, (y - .85) * .75) - .35), 0, 1)
    ks = [0, .3, .62, .86, 1]; col = np.array([[104, 34, 16], [208, 74, 20], [243, 108, 26], [248, 158, 18], [252, 196, 50]], float)
    im = np.stack([np.interp(v, ks, col[:, i]) for i in range(3)] + [np.full(v.shape, 255.)], -1).astype(np.uint8)
    return skia.Image.fromarray(im, colorType=skia.kRGBA_8888_ColorType)
def silk(c, t, hue=0, flash=0):
    c.drawImageRect(bg_frame(t, hue), skia.Rect(0, 0, W, H), skia.SamplingOptions(skia.CubicResampler.Mitchell()))
    if flash > 0: c.drawRect(skia.Rect(0, 0, W, H), paint(flash * .6, 0xFFCB2E))

def halftone(c, cx, cy, k, color=0xFFFFFF, rmax=1250, step=26, a=.9):
    """ring of dots running outwards, k 0..1"""
    if not 0 < k < 1: return
    r = 60 + rmax * eo(k) ; w = 90 + 170 * k
    ys, xs = np.mgrid[0:H + step:step, 0:W + step:step].astype(float); xs[1::2] += step / 2
    d = np.hypot(xs - cx, ys - cy); s = np.exp(-((d - r) / w * 1.6) ** 2) * step * .46 * (1 - k) ** .5
    for q in range(1, 7):                       # few radius classes, drawn as thick round points
        lo, hi = q * 2 - 1, q * 2 + 1; m = (s >= lo) & (s < hi)
        if m.any():
            pp = paint(a * (1 - k ** 3), color, StrokeWidth=q * 4., StrokeCap=skia.Paint.kRound_Cap, Style=skia.Paint.kStroke_Style)
            c.drawPoints(skia.Canvas.kPoints_PointMode, [skia.Point(float(u), float(v)) for u, v in zip(xs[m], ys[m])], pp)

@functools.lru_cache(None)
def icon(name, size=512):
    s = (R / f'node_modules/@phosphor-icons/core/assets/fill/{name}-fill.svg').read_text().replace('currentColor', '#fff').replace('<svg ', f'<svg width="{size}" height="{size}" ')
    if 'fill=' not in s.split('>')[0]: s = s.replace('<svg ', '<svg fill="#fff" ')
    raw = s.encode(); d = skia.SVGDOM.MakeFromStream(skia.MemoryStream(raw, True)); d.setContainerSize(skia.Size(size, size))
    f = skia.Surface(size, size); d.render(f.getCanvas()); return f.makeImageSnapshot()
def draw_icon(c, name, cx, cy, size, a=1., cols=(0xFFFFFFFF, 0xFFF2F1F5, 0xFFB9B4C2)):
    r = skia.Rect.MakeXYWH(cx - size / 2, cy - size / 2, size, size); c.saveLayer(r, paint(a)); c.drawImageRect(icon(name), r, skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear))
    c.drawRect(r, skia.Paint(Shader=vgrad(r.top(), r.bottom(), cols), BlendMode=skia.BlendMode.kSrcIn)); c.restore()

def glass(c, cx, cy, s, rot=0, a=1., rad=.24, h=None):
    h = h or s; c.save(); c.translate(cx, cy); c.rotate(rot); r = skia.Rect.MakeLTRB(-s / 2, -h / 2, s / 2, h / 2); q = min(s, h) * rad
    c.drawRoundRect(skia.Rect.MakeLTRB(-s / 2, -h / 2 + 18, s / 2, h / 2 + 26), q, q, paint(.22 * a, 0x5A1405, MaskFilter=blur(26)))
    c.drawRoundRect(r, q, q, paint(.16 * a, 0xFFFFFF))
    c.save(); c.clipRRect(skia.RRect.MakeRectXY(r, q, q), True)
    c.drawRoundRect(r, q, q, paint(.5 * a, 0xFFE9C8, Style=skia.Paint.kStroke_Style, StrokeWidth=34, MaskFilter=blur(20))); c.restore()
    p = paint(1, 0xFFFFFF, Style=skia.Paint.kStroke_Style, StrokeWidth=2.5); p.setShader(skia.GradientShader.MakeLinear([(-s / 2, -h / 2), (s / 2, h / 2)], [skia.Color(255, 255, 255, int(210 * a)), skia.Color(255, 255, 255, int(40 * a)), skia.Color(255, 255, 255, int(130 * a))]))
    c.drawRoundRect(r, q, q, p); c.restore()
def silver(c, s, cx, cy, size, a=1., name='txt'):
    f = font(name, size); w = f.measureText(s); p = paint(a); p.setShader(vgrad(cy - size * .4, cy + size * .4, (skia.Color(255, 255, 255, int(255 * a)), skia.Color(170, 162, 178, int(255 * a))))); c.drawString(s, cx - w / 2, cy + size * .36, f, p)

def letters(c, s, cx, y, f, t, a=1., color=0xFFFFFF, wave=0, dur=.03, shadow=True, maxw=960):
    """a line whose letters come in from the left, with a little wave"""
    if f.measureText(s) > maxw: f = skia.Font(f.getTypeface(), f.getSize() * maxw / f.measureText(s))
    x = cx - f.measureText(s) / 2
    for i, ch in enumerate(s):
        k = clamp((t - i * dur) / .18); w = f.measureText(ch)
        if k > 0 and ch != ' ':
            yy = y + 14 * (1 - eo(k)) + wave * math.sin(i * .55 - t * 14) * math.exp(-max(0, t - .3) * 4)
            if shadow: c.drawString(ch, x, yy + 3, f, paint(.45 * a * k, 0x2A0A00, MaskFilter=blur(6)))
            c.drawString(ch, x, yy, f, paint(a * k, color))
        x += w

def glints(c, x0, y0, x1, y1, t, seed, n=9, life=.55, a=1.):
    """little glowing squares that jump around the letters"""
    if not 0 <= t < life: return
    rng = np.random.default_rng(seed * 100 + int(t * 15)); k = 1 - t / life
    for _ in range(int(n * k) + 1):
        s = float(rng.choice([16, 26, 40])); x = float(rng.uniform(x0, x1)) // 20 * 20; y = float(rng.uniform(y0, y1)) // 20 * 20; r = skia.Rect.MakeXYWH(x, y, s, s)
        c.drawRect(r, paint(.55 * a * k, 0xFFC61A, MaskFilter=blur(22))); c.drawRect(r, paint(a * (.5 + .5 * k), 0xFFF23A))

def big(c, s, cx, base, size, t, dur, maxw=960, seed=1, out=True, glow=1., cols=(G0, G1, G2)):
    """tall gradient letters: flare white, then settle to gold-orange; a shine passes; they leave one by one.  Returns (left, right, top)"""
    f = font('big', size); w = f.measureText(s)
    if w > maxw: size = int(size * maxw / w); f = font('big', size); w = f.measureText(s)
    x = cx - w / 2; top = base - size * .72; L = w; n = len(s); r = skia.Rect(x - 140, top - 140, x + w + 140, base + 140)
    vis = min(eo(t / .5), clamp((dur - t) / .25) if out else 1)
    if glow: c.drawString(s, x, base, f, paint(.5 * vis * glow, 0xFF7A10, MaskFilter=blur(34))); c.drawString(s, x, base + 8, f, paint(.55 * vis, 0x3A1000, MaskFilter=blur(14)))
    for i, ch in enumerate(s):
        w1 = f.measureText(ch); q = clamp((t - i * .045) / .22); e = clamp((dur - (n - 1 - i) * .02 - t) / .16) if out else 1; k = q * e
        if k > 0 and ch != ' ':
            d = ch; yy = base + 40 * (1 - back(q)) - 26 * (1 - e)
            p = paint(k); p.setShader(vgrad(yy - size * .72, yy, tuple(skia.Color(cc >> 16 & 255, cc >> 8 & 255, cc & 255, int(255 * k)) for cc in cols))); c.drawString(d, x, yy, f, p)
            sh = math.exp(-((x + w1 / 2 - (cx - w / 2 - 80 + (t - .9) * 1100)) / 70) ** 2) if t > .8 else 0      # shine
            hot = max((1 - clamp((t - i * .045 - .12) / .28)) * .95, .75 * sh, .8 * (1 - e))
            if hot > .02: c.drawString(d, x, yy, f, paint(hot * k, 0xFFF6E0))
        x += w1
    if t < .6: glints(c, cx - w / 2 - 20, top - 20, cx - w / 2 + min(w, w * t / .35) + 20, base + 20, t, seed)
    return cx - w / 2, cx + w / 2, top

def pill(c, s, cx, cy, t, dur, size=34):
    f = font('bold', size); w = f.measureText(s) + 48; k = back(t / .3) * clamp((dur - t) / .18); h = size * 1.65
    if k <= 0: return
    c.save(); c.translate(cx, cy); c.scale(.6 + .4 * k, .6 + .4 * k); r = skia.Rect.MakeLTRB(-w / 2, -h / 2, w / 2, h / 2); a = clamp(k)
    c.drawRoundRect(r, h / 2, h / 2, paint(.45 * a, 0x2A0A00, MaskFilter=blur(12)))
    p = paint(a); p.setShader(skia.GradientShader.MakeLinear([(-w / 2, 0), (w / 2, 0)], [skia.Color(255, 222, 60, int(255 * a)), skia.Color(249, 150, 24, int(255 * a))])); c.drawRoundRect(r, h / 2, h / 2, p)
    c.drawString(s, -w / 2 + 24, size * .35, f, paint(a, 0x3A1200)); c.restore()

def number(c, t, tag, s, label, dur, seed, y=300, part=3):
    """tag + huge number + label, upper part of the frame"""
    size = 330 if len(s) <= 3 else 290; base = y + 300
    if part & 1: halftone(c, W / 2, base - 110, t / .7, 0xFFC21E, 900, a=.75); big(c, s, W / 2, base, size, t, dur, 900, seed)
    if not part & 2: return
    f = font('big', size); w = min(900, f.measureText(s)); r = W / 2 + w / 2; top = base - size * min(1, 900 / f.measureText(s)) * .72
    pill(c, tag, W / 2, top - 48, t, dur)
    a = clamp((dur - t) / .2); f = font('bold', 54); letters(c, label, W / 2, base + 74, f, t - .25, a)
    for i in range(3):              # three dots, like the reference
        k = clamp((t - .5 - i * .08) / .12) * clamp((1.9 + i * .08 - t) / .12) * a
        if k > 0: c.drawCircle(r - 14 - i * 26, top - 22 , 7, paint(k, 0xFFB01C))

# ---------- subtitles ----------
KEY = re.compile(r'\d|%')
def tokens(ru):
    """[(text, is_key)]: numbers with their unit neighbours and «names» are drawn big and gold"""
    out = []; q = False; prev = False
    for w in ru.split():
        if '«' in w: q = True
        k = q or bool(KEY.search(w)) or (prev and w.strip('.,') in ('тыс', 'млрд', 'трлн', 'км', 'га', '%', 'тысяч', 'тысячи', 'дворах', 'гектаров', '732', '200'))
        prev = k and not q
        if '»' in w: q = False
        out.append((w, k))
    return out
STEM = ('возможност', 'перемен', 'обновлен', 'итоги', 'предпринимател', 'производств', 'облик', 'двора', 'инфраструктур', 'чистый', 'зелён', 'будущее', 'поддержк', 'комфортн', 'безбарьерн', 'культурн', 'спортивн', 'мнени', 'предложени', 'труд', 'благодарим', 'цели', 'единство', 'светлым', 'общий', 'дом')
def layout(ru, t0, t1, warp=None):
    """split into screens of at most two or three short lines, each word with its own time"""
    tk = tokens(ru); mk = [k or any(w.lower().strip('«»,.!?–').startswith(s) for s in STEM) for w, k in tk]; F = {0: font('bold', 50), 1: font('big', 78)}
    n = sum(len(w) + 1 for w, _ in tk); t = t0; lines = [[]]; x = 0; sc = []
    wid = [F[int(m)].measureText(w) for (w, _), m in zip(tk, mk)]; tot = sum(wid) + 15 * len(wid); per = max(1, math.ceil(tot / 1500)); lim = tot / per; acc = 0; scr = [[[]]]; x = 0
    for (w, _), m, ww in zip(tk, mk, wid):
        if acc >= lim * len(scr) - 40 and len(scr) < per: scr.append([[]]); x = 0
        if x + ww > 800 and scr[-1][-1]: scr[-1].append([]); x = 0
        scr[-1][-1].append((w, m, ww, x, t)); x += ww + 15; acc += ww + 15; t += (t1 - t0) * (len(w) + 1) / n
    if warp: g = lambda t: warp[round(clamp((t - t0) / (t1 - t0)) * 200)]; scr = [[[(w, m, ww, x, g(t)) for w, m, ww, x, t in l] for l in s] for s in scr]
    st = [s[0][0][4] for s in scr] + [t1 + .25]
    return [(st[i], st[i + 1], s) for i, s in enumerate(scr)]
def subtitle(c, t, screens, y=1530):
    for a, b, lines in screens:
        if not a - .05 <= t < b: continue
        out = clamp((b - t) / .12); h = [92 if any(m for _, m, *_ in l) else 66 for l in lines]; yy = y - sum(h) / 2
        for l, hh in zip(lines, h):
            yy += hh; tw = l[-1][3] + l[-1][2]; x0 = W / 2 - tw / 2
            for w, m, ww, x, tt in l:
                k = clamp((t - tt + .1) / .2)
                if k <= 0: continue
                f = font('big', 78) if m else font('bold', 50); e = eo(k); px, py = x0 + x, yy - 14 + 22 * (1 - e); al = k * out
                c.drawString(w, px, py + 2, f, paint(.85 * al, 0x000000, MaskFilter=blur(9))); c.drawString(w, px, py + 3, f, paint(.6 * al, 0x000000, MaskFilter=blur(3)))
                if k < 1: c.drawString(w, px, py, f, paint((1 - k) * .7 * out, 0xFFD23A, MaskFilter=blur(10 * (1 - k) + 1)))
                p = paint(al)
                if m: p.setShader(vgrad(py - 56, py, tuple(skia.Color(cc >> 16 & 255, cc >> 8 & 255, cc & 255, int(255 * al)) for cc in (0xFFFFE65A, 0xFFFFBE2A, 0xFFF77A22))))
                c.drawString(w, px, py, f, p)
