"""Full-screen animated cards."""
import math, numpy as np, skia
from fx import *
from fx import big as _bigf
import plan
PALE = (0xFFFFFFFF, 0xFFFFF6DC, 0xFFFFD98A)
def big(*a, **k): return _bigf(*a, **{'cols': PALE, 'glow': 0, **k})      # light letters: gold would sink in the orange silk
def orbit(c, cx, cy, rs, t, a=1.):
    for i, r in enumerate(rs):
        k = eo((t - i * .1) / .5); p = paint(a * .55 * k, 0xFFFFFF, Style=skia.Paint.kStroke_Style, StrokeWidth=2.5)
        c.save(); c.rotate(-90 + 40 * t * (1 if i % 2 else -1), cx, cy); c.drawArc(skia.Rect.MakeLTRB(cx - r, cy - r, cx + r, cy + r), 0, 360 * k, False, p); c.restore()
def hand(c, x, y, s=130):
    c.save(); im = icon('hand-pointing'); r = skia.Rect.MakeXYWH(x - s * .42, y - s * .08, s, s); so = skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear)
    for dx, dy in ((-4, 0), (4, 0), (0, -4), (0, 4), (0, 9)): c.drawImageRect(im, r.makeOffset(dx, dy), so, skia.Paint(ColorFilter=skia.ColorFilters.Blend(0xFF1A0A05, skia.BlendMode.kSrcIn)))
    c.drawImageRect(im, r, so); c.restore()
def tile(c, t, first, ico, title, sub, swap=.62, hue=0, cy=820, dur=9, click=True):
    """number flies up on glass, a hand taps it, dots burst, the icon appears"""
    fl = clamp(1 - abs(t - swap - .05) / .22) ** 2; silk(c, t, hue, fl); k = eo(t / .45); y = cy + 700 * (1 - k); rot = 42 * (1 - k)
    pr = 1 - .07 * clamp(1 - abs(t - swap) / .12) + .05 * eo((t - swap) / .4) * (t > swap); s = 430 * pr * (.6 + .4 * k)
    halftone(c, W / 2, cy, (t - swap) / .75, 0xFFFFFF, 1300)
    glass(c, W / 2, y, s, rot)
    c.save(); c.translate(W / 2, y); c.rotate(rot)
    if t < swap: silver(c, first, 0, 0, 270 * (.6 + .4 * k)) if len(first) < 3 else draw_icon(c, first, 0, 0, 250 * (.6 + .4 * k))
    else: q = back((t - swap) / .35); draw_icon(c, ico, 0, 0, 250 * q)
    c.restore()
    if click:
        h = eo((t - .2) / (swap - .22)); g = eo((t - swap - .15) / .4); hx, hy = W / 2 + 40 + 420 * (1 - h) + 160 * g, y + 40 + 760 * (1 - h) + 1300 * g ** 2
        if t > .2: hand(c, hx, hy)
    letters(c, title, W / 2, cy + 370, font('bold', 64), t - .3, wave=9, shadow=False)
    letters(c, sub, W / 2, cy + 440, font('txt', 38), t - .5, a=.85, shadow=False, dur=.015)
CH = {1: ('factory', 'Экономикалық даму', 'Экономика'), 2: ('park', 'Жаңарған қоғамдық кеңістіктер', 'Общественные пространства'), 3: ('house-line', 'Жайлы аула – жайлы өмір', 'Комфортные дворы'),
      4: ('wrench', 'Инженерлік инфрақұрылым', 'Инженерная инфраструктура'), 5: ('leaf', 'Таза әрі жасыл аудан', 'Чистый и зелёный район'), 6: ('graduation-cap', 'Білім және денсаулық', 'Образование и здоровье'),
      7: ('hand-heart', 'Әлеуметтік қолдау', 'Социальная поддержка'), 8: ('soccer-ball', 'Мәдениет, спорт және жастар', 'Культура, спорт и молодёжь'), 9: ('chats-circle', 'Тұрғындармен ашық диалог', 'Открытый диалог с жителями')}
def alarm(c, t, d):
    silk(c, t, .3); sw = 1.45; k = eo(t / .4); sh = 7 * math.sin(t * 60) * (.25 < t < sw) * (math.sin(t * 9) > -.3); cy = 800
    halftone(c, W / 2, cy, (t - sw) / .8, 0xFFFFFF, 1400)
    if t > .2: orbit(c, W / 2, cy, (300, 370, 440), t - .2, .8)
    glass(c, W / 2, cy + 500 * (1 - k), 460 * (.6 + .4 * k), sh)
    c.save(); c.translate(W / 2, cy + 500 * (1 - k)); c.rotate(sh); draw_icon(c, 'alarm' if t < sw else 'sun-horizon', 0, 0, 270 * (back((t - sw) / .35) if t > sw else k)); c.restore()
    big(c, '07:00', W / 2, cy + 640, 230, t - .3, 9, out=False)
    h = eo((t - .9) / .5); g = eo((t - sw - .2) / .5)
    if t > .9: hand(c, W / 2 + 40 + 420 * (1 - h) + 160 * g, cy + 40 + 760 * (1 - h) + 1300 * g ** 2)
def stat(c, t, d, ico, tag, num, lab, hue, chart=None):
    silk(c, t, hue); cy = 560; k = eo(t / .45); orbit(c, W / 2, cy, (260, 330, 400), t - .1, .7); glass(c, W / 2, cy + 500 * (1 - k), 360 * (.6 + .4 * k), 30 * (1 - k)); draw_icon(c, ico, W / 2, cy + 500 * (1 - k), 210 * k)
    halftone(c, W / 2, cy, (t - .45) / .8, 0xFFFFFF)
    pill(c, tag, W / 2, 925, t - .3, 9, 40); big(c, num, W / 2, 1230, 330, t - .4, 9, out=False); letters(c, lab, W / 2, 1310, font('bold', 60), t - .7, shadow=False)
def retail(c, t, d): stat(c, t, d, 'shopping-cart', 'бөлшек сауда', '1,1', 'трлн теңге', .6)
def build(c, t, d):
    silk(c, t, 1.1); base = 1000; K = plan.KEY['build']
    for i, h in enumerate((150, 230, 300, 400, 520)):      # growing blocks of flats
        k = back((t - .15 - i * .13) / .5, 1.2); x = 150 + i * 160; hh = h * k
        if k > 0:
            c.save(); c.clipRect(skia.Rect(0, 0, W, base)); glass(c, x + 70, base - hh / 2 + 10, 136, h=max(20, hh + 20), rad=.16)
            for r in range(int(hh // 62)):
                for q in range(2): c.drawRoundRect(skia.Rect.MakeXYWH(x + 28 + q * 50, base - 58 - r * 62, 32, 36), 6, 6, paint(.9 if (r * 3 + q + i) % 4 else .35, 0xFFF3C8))
            c.restore()
    k = eo((t - .9) / .8)
    if k > 0:
        p = skia.Path(); pts = [(180, 830), (380, 740), (540, 660), (700, 560), (890, 400)]; p.moveTo(*pts[0]); [p.lineTo(*q) for q in pts[1:]]
        pe = skia.DashPathEffect.Make([1000 * k, 2000], 0); c.drawPath(p, paint(1, 0xFFFFFF, Style=skia.Paint.kStroke_Style, StrokeWidth=9, StrokeCap=skia.Paint.kRound_Cap, StrokeJoin=skia.Paint.kRound_Join, PathEffect=pe))
    pill(c, 'құрылыс жұмыстары', W / 2, 1052, t - .3, 9, 40)
    if t < K: big(c, '88,8', W / 2, 1322, 290, t - .4, K - .4); letters(c, 'млрд теңге', W / 2, 1385, font('bold', 58), t - .6, clamp((K - .05 - t) / .2), shadow=False)
    else: big(c, '+18,8 %', W / 2, 1322, 290, t - K, 9, out=False, seed=4); letters(c, 'нақты өсім', W / 2, 1385, font('bold', 58), t - K - .2, shadow=False); halftone(c, W / 2, 1200, (t - K) / .8, 0xFFFFFF)
def rowsx(c, t, items, y0, dy=230, gap=.35):
    for i, (ico, a, b) in enumerate(items):
        q = t - i * gap; k = eo(q / .4); y = y0 + i * dy
        if q <= 0: continue
        x = W / 2 + 500 * (1 - k); glass(c, x, y, 900, a=k, h=190, rad=.25); draw_icon(c, ico, x - 350, y, 120 * k, k)
        f = font('big', 104); c.drawString(b, x - 260, y + 18, f, paint(k)); c.drawString(a, x - 256, y + 70, font('bold', 37), paint(.95 * k))
def three(c, t, d):
    silk(c, t, 1.7); halftone(c, W / 2, 700, t / .8, 0xFFFFFF); letters(c, 'Абаттандырылған аумақ', W / 2, 430, font('bold', 60), t - .05, wave=6, shadow=False)
    rowsx(c, t - .15, [('map-pin', 'Мамыр-3, Мамыр-4', '3,6 га'), ('map-pin', '7-шағынаудан', '5,1 га'), ('map-pin', 'Ақсай-4', '3,3 га')], 600)
def hectare(c, t, d):
    silk(c, t, 2.2); cy = 760; orbit(c, W / 2, cy, (330, 420, 510), t, .7); halftone(c, W / 2, cy, (t - .1) / .8, 0xFFFFFF)
    pill(c, '3 ірі жоба', W / 2, cy - 290, t - .05, 9, 50); big(c, '12', W / 2, cy + 150, 520, t - .1, 9, out=False); letters(c, 'гектар', W / 2, cy + 240, font('bold', 76), t - .4, shadow=False)
    big(c, '50 000+', W / 2, 1310, 220, t - 1.0, 9, out=False, seed=7); letters(c, 'тұрғын', W / 2, 1390, font('bold', 60), t - 1.3, shadow=False)
def line_building(c, x, y, w, floors, cols, k, cross=True):
    """a building that draws itself, white lines on silk"""
    fh = 96; p = paint(.95, 0xFFFFFF, Style=skia.Paint.kStroke_Style, StrokeWidth=5, StrokeCap=skia.Paint.kRound_Cap); n = floors * cols
    for f in range(floors):
        q = eo(k * (floors + 1) - f)
        if q <= 0: continue
        yy = y - (f + 1) * fh; c.drawRect(skia.Rect.MakeXYWH(x, yy + fh * (1 - q), w, fh * q), paint(.16 * q)); c.drawRect(skia.Rect.MakeXYWH(x + w / 2 * (1 - q), yy, w * q, fh), p)
        cw = w / cols
        for j in range(cols):
            z = back(k * (floors + 1) - f - .3 - j * .05); g = .85 if (f * 5 + j * 3) % 4 else .4
            if z > 0 and not (f == 0 and j == cols // 2): c.drawRoundRect(skia.Rect.MakeXYWH(x + j * cw + cw / 2 - 24 * z, yy + fh / 2 - 27 * z, 48 * z, 54 * z), 7, 7, paint(g, 0xFFF3C8))
        if f == 0: c.drawRect(skia.Rect.MakeXYWH(x + cw * (cols // 2) + 12, y - 74, cw - 24, 74), p)
def clinic(c, t, d):
    silk(c, t, 2.9); halftone(c, W / 2, 760, (t - .1) / .9, 0xFFFFFF); k = clamp(t / 1.9); line_building(c, 190, 1060, 700, 4, 6, k); c.drawLine(100, 1060, 980, 1060, paint(.9, StrokeWidth=5))
    q = back((t - 1.6) / .5)
    if q > 0: glass(c, W / 2, 560, 200 * q, 0); draw_icon(c, 'first-aid', W / 2, 560, 130 * q)
    x = 190 + 700 * (.5 + .5 * math.sin(t * 1.3)); m = clamp((t - 2) / .4)          # paint roller goes along the wall
    if m > 0: draw_icon(c, 'paint-roller', x, 780 + 70 * math.sin(t * 5), 130, m, (G0, G1, G2)[:1] * 3)
    pill(c, 'күрделі жөндеу', W / 2, 1112, t - .5, 9, 42); big(c, '№16', W / 2, 1345, 250, t - .7, 9, out=False); letters(c, 'қалалық емхана', W / 2, 1405, font('bold', 60), t - 1.0, shadow=False)
def hospital(c, t, d):
    silk(c, t, 3.6); halftone(c, W / 2, 760, t / .9, 0xFFFFFF); k = clamp((t + .6) / (d - .3)); K = plan.KEY['hospital']; line_building(c, 150, 1060, 560, 5, 5, k); c.drawLine(80, 1060, 1000, 1060, paint(.9, StrokeWidth=5))
    p = paint(.95, StrokeWidth=7, StrokeCap=skia.Paint.kRound_Cap); z = eo(t / .7); X, T = 850, 420; c.drawLine(X, 1060, X, 1060 - (1060 - T) * z, p); c.drawLine(X + 44, 1060, X + 44, 1060 - (1060 - T) * z, p)
    for i in range(int(12 * z)): y = 1060 - i * 53; c.drawLine(X, y, X + 44, y - 53, paint(.7, StrokeWidth=4)); 
    if z > .95:
        a = eo((t - .7) / .6); c.drawLine(X + 22 - 640 * a, T, X + 22 + 120 * a, T, p); c.drawLine(X + 22, T - 70, X + 22 - 560 * a, T, paint(.7, StrokeWidth=4)); c.drawLine(X + 22, T - 70, X + 22 + 110 * a, T, paint(.7, StrokeWidth=4))
        u = .5 + .5 * math.sin(t * 1.5); hx = X - 120 - 440 * u; fl = clamp(k * 6, 0, 5); hy = min(1060 - fl * 96 - 90, T + 90 + 130 * (.5 + .5 * math.cos(t * 2.1))); c.drawLine(hx, T, hx, hy, paint(.9, StrokeWidth=4)); c.drawRoundRect(skia.Rect.MakeXYWH(hx - 55, hy, 110, 34), 6, 6, paint(1, 0xFFE04A))
    if t < K: pill(c, '№2 балалар клиникалық ауруханасы', W / 2, 1125, t - .3, 2.9, 38); big(c, 'ЖАҢА ҒИМАРАТ', W / 2, 1320, 210, t - .5, 2.7)
    else: pill(c, 'жаңа ғимарат', W / 2, 1108, t - K, 9, 42); big(c, '67', W / 2, 1350, 280, t - K, 9, out=False, seed=9); letters(c, 'төсек-орын', W / 2, 1420, font('bold', 60), t - K - .3, shadow=False); halftone(c, W / 2, 1230, (t - K) / .8, 0xFFFFFF)
def trade(c, t, d): silk(c, t, 5.2); cy = 700; k = eo(t / .45); orbit(c, W / 2, cy, (300, 370, 440), t - .1, .7); halftone(c, W / 2, cy, (t - .7) / .8, 0xFFFFFF); glass(c, W / 2, cy + 500 * (1 - k), 430 * (.6 + .4 * k), 30 * (1 - k)); draw_icon(c, 'storefront', W / 2, cy + 500 * (1 - k), 230 * k); q = back((t - .7) / .35); p = paint(1, 0xFFE02A12, Style=skia.Paint.kStroke_Style, StrokeWidth=26, StrokeCap=skia.Paint.kRound_Cap); z = 185 * q; q > 0 and (c.drawCircle(W / 2, cy, z, p), c.drawLine(W / 2 - z * .7, cy - z * .7, W / 2 + z * .7, cy + z * .7, p)); letters(c, 'Заңсыз сауда', W / 2, 1110, font('bold', 76), t - .2, wave=8, shadow=False); letters(c, 'орындарын жою', W / 2, 1200, font('bold', 76), t - .5, wave=8, shadow=False)
def access(c, t, d): stat(c, t, d, 'wheelchair-motion', 'кедергісіз орта', '307', 'нысан бейімделді', 4.2)
def social(c, t, d):
    silk(c, t, 4.9); halftone(c, W / 2, 700, t / .8, 0xFFFFFF)
    rowsx(c, t - .1, [('coins', 'атаулы көмек', '154,1 млн ₸'.replace(' ₸', ' теңге')), ('wheelchair', 'оңалту құралдары берілді', '3 046 адам'), ('heartbeat', 'санаторийлік ем', '1 918 адам')], 560, gap=.5)
def centres(c, t, d):
    silk(c, t, 5.5); cy = 760; orbit(c, W / 2, cy, (250, 340, 430), t, .8); halftone(c, W / 2, cy, t / .8, 0xFFFFFF); big(c, '15', W / 2, cy + 130, 380, t - .05, 9, out=False)
    for i, n in enumerate(('palette', 'guitar', 'robot', 'camera', 'music-notes', 'barbell', 'game-controller', 'book-open')):
        k = back((t - .5 - i * .12) / .3); an = math.radians(i * 45 - 90 + t * 9); r = 430 if i % 2 else 340
        if k > 0: x, y = W / 2 + r * math.cos(an), cy + r * math.sin(an); c.drawCircle(x, y, 62 * k, paint(1)); draw_icon(c, n, x, y, 76 * k, 1, (0xFFF9A816, 0xFFF08A1C, 0xFFE8531B))
    letters(c, 'бос уақыт орталығы', W / 2, 1330, font('bold', 68), t - .4, wave=8, shadow=False); letters(c, 'досуговых центров', W / 2, 1400, font('txt', 40), t - .7, .85, shadow=False)
_e = {}
def emblem():
    if not _e:
        a = skia.Image.open(str(R / 'build/emblem_raw.png')).convert(colorType=skia.kRGBA_8888_ColorType, alphaType=skia.kUnpremul_AlphaType).toarray(colorType=skia.kRGBA_8888_ColorType); m = a[..., :3].max(-1) > 60
        ys, xs = np.where(m); a = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1].copy(); _e['i'] = skia.Image.fromarray(a, colorType=skia.kRGBA_8888_ColorType)
    return _e['i']
def final(c, t, d):
    silk(c, t, 6.3); cy = 520; k = back(t / .6, 1.2); halftone(c, W / 2, cy, (t - .1) / .9, 0xFFFFFF, 1400); orbit(c, W / 2, cy, (300, 370, 440), t, .7); s = 230 * k
    if s > 1:
        c.drawCircle(W / 2, cy + 20, s, paint(.35, 0x4A1200, MaskFilter=blur(30))); c.save(); c.clipPath(skia.Path.Circle(W / 2, cy, s), True) if hasattr(skia.Path, 'Circle') else c.clipRRect(skia.RRect.MakeOval(skia.Rect.MakeLTRB(W / 2 - s, cy - s, W / 2 + s, cy + s)), True)
        c.drawImageRect(emblem(), skia.Rect.MakeLTRB(W / 2 - s, cy - s, W / 2 + s, cy + s), skia.SamplingOptions(skia.CubicResampler.Mitchell())); c.restore()
    letters(c, 'РАҚМЕТ, 2026!', W / 2, 1010, font('bold', 72), t - .4, wave=8, shadow=False); K = plan.KEY['final']
    big(c, 'ҚОШ КЕЛДІҢ,', W / 2, 1190, 210, t - K, 99, out=False); big(c, '2027!', W / 2, 1410, 280, t - K - .7, 99, out=False, seed=5); halftone(c, W / 2, 1250, (t - K - .6) / .9, 0xFFFFFF)
    letters(c, 'Алматы қаласы Әуезов ауданы', W / 2, 1520, font('txt', 40), t - K - 1.8, shadow=False, dur=.015); letters(c, 'әкімінің аппараты', W / 2, 1572, font('txt', 40), t - K - 1.7, shadow=False, dur=.015)
def law(c, t, d): tile(c, t, 'shield-check', 'scales', 'Заң мен тәртіп', 'Қауіпсіз Қазақстан үшін!', hue=7)
LIFT = {'on': 0}; _silk = silk
def silk(c, *a):      # background fills the frame, everything drawn after it is lifted so that subtitles fit below and above Instagram's buttons
    _silk(c, *a); k = LIFT['on']
    if k: c.translate(W / 2 * (1 - k), -30); c.scale(k, k)
def card(name, c, t, d):
    c.save(); LIFT['on'] = 0 if name[:2] == 'ch' or name == 'law' else .88 if name in ('final', 'alarm') else .84
    if name[:2] == 'ch': n = int(name[2:]); tile(c, t * 1.3, str(n), *CH[n], hue=n * .7)
    elif name == 'law': law(c, t * 1.3, d)
    else: globals()[name](c, t, d)
    c.restore()
