"""Animated Kazakh text layer for the Spain documentary (transparent, 1920x1080, 30 fps) -> ../build/overlay.mov
Times follow ../build/voice.json. Palette: navy #0B1A33, black #05070D, white #F2F4F8, red #C8102E. Type: Inter Display."""
import json, subprocess
from PIL import Image, ImageDraw, ImageFont

import os, sys
W, H, FPS = 1920, 1080, 30                       # layout is in 1080p units ...
K = int(os.environ.get('SCALE', '1'))            # ... drawn K times larger (SCALE=2 -> 3840x2160)
OUT = '../build/overlay.mov' if K == 1 else f'../build/overlay_{K}x.mov'
WHITE, RED, NAVY = (242, 244, 248), (200, 16, 46), (11, 26, 51)
F = '/usr/share/fonts/opentype/inter/InterDisplay-{}.otf'
font = lambda w, s: ImageFont.truetype(F.format(w), s * K)
T = json.load(open('../build/voice.json')); TOTAL = T['total']; seg = {s['seg']: s for s in T['segments']}
S = lambda n: seg[n]['start']

class SDraw:   # ImageDraw that takes 1080p coordinates and draws on the K-times canvas
    def __init__(self, im): self.d = ImageDraw.Draw(im)
    def _p(self, v): return [x * K for x in v] if not isinstance(v[0], (list, tuple)) else [(x * K, y * K) for x, y in v]
    def text(self, xy, *a, **k): self.d.text(self._p(xy), *a, **k)
    def rectangle(self, b, **k): self.d.rectangle(self._p(b), **k)
    def ellipse(self, b, **k): self.d.ellipse(self._p(b), **k)
    def line(self, pts, width=1, **k): self.d.line(self._p(pts), width=width * K, **k)
    def textlength(self, s, font): return self.d.textlength(s, font=font) / K

def ease(x): x = max(0, min(1, x)); return 1 - (1 - x) ** 3

# Each item: (t_in, t_out, kind, args). Alpha fades 0.35 s in / 0.3 s out, text rises 24 px while fading in.
ITEMS = [
    (S(1) + 2.6, S(2) - 0.35, 'title', ('ИСПАНИЯ', 'Еуропаның оңтүстік-батысы')),
    (S(2) + 0.3, S(2) + 2.5, 'lower', ('Корольдік сарай', 'Мадрид')),
    (S(2) + 2.9, S(3) - 0.35, 'lower', ('Депутаттар конгресі', 'Испания парламенті')),
    (S(3) + 0.5, S(4) - 2.25, 'big', ('1939 — 1975', 'Франко диктатурасы')),
    (S(4) + 0.1, S(5) - 0.35, 'timeline', None),
    (S(5) + 0.4, S(6) - 0.35, 'title', ('ПАРЛАМЕНТТІК МОНАРХИЯ', 'Мемлекет басшысы — Король Фелипе VI')),
    (S(6) + 0.2, S(7) - 0.35, 'branches', None),
    (S(7) + 0.2, S(7) + 3.0, 'side', ('17', 'автономиялық', 'қоғамдастық')),
    (S(7) + 3.3, S(7) + 4.6, 'lower', ('Азаматтық қоғам', '')),
    (S(7) + 4.9, S(8) - 0.3, 'lower', ('Еркін баспасөз', '')),
    (S(8) + 2.2, TOTAL - 1.0, 'final', ('ИСПАНИЯ', 'Диктатурадан — демократияға')),
]

def text_c(d, xy, s, f, fill, anchor='mm'):
    d.text(xy, s, font=f, fill=fill, anchor=anchor)

def draw(img, t, t0, t1, kind, args):
    a = min(ease((t - t0) / 0.35), ease((t1 - t) / 0.3)); rise = int(24 * (1 - ease((t - t0) / 0.5)))
    if a <= 0: return
    lay = Image.new('RGBA', (W * K, H * K), (0, 0, 0, 0)); d = SDraw(lay)
    if kind in ('title', 'final'):
        big = font('Black', 120 if len(args[0]) < 12 else 84)
        if kind == 'final':   # navy plate behind the closing title
            d.rectangle([0, 0, W, H], fill=NAVY + (int(200 * ease((t - t0) / 0.8)),))
        text_c(d, (W // 2, H // 2 - 30 + rise), args[0], big, WHITE)
        bw = d.textlength(args[0], font=big); x = W // 2 - bw // 2
        d.rectangle([x, H // 2 + 52 + rise, x + int(bw * ease((t - t0) / 0.8)), H // 2 + 60 + rise], fill=RED)
        text_c(d, (W // 2, H // 2 + 115 + rise), args[1], font('Medium', 46), WHITE)
    elif kind == 'lower':
        x, y = 120, H - 210 + rise
        d.rectangle([x, y, x + 10, y + (110 if args[1] else 70)], fill=RED)
        d.text((x + 36, y - 6), args[0], font=font('Bold', 64), fill=WHITE)
        if args[1]: d.text((x + 38, y + 70), args[1], font=font('Regular', 36), fill=WHITE)
    elif kind == 'big':
        text_c(d, (W // 2, H // 2 - 40 + rise), args[0], font('Black', 220 if len(args[0]) < 4 else 170), WHITE)
        text_c(d, (W // 2, H // 2 + 110 + rise), args[1], font('Medium', 52), WHITE)
        d.rectangle([W // 2 - 60, H // 2 + 170 + rise, W // 2 + 60, H // 2 + 176 + rise], fill=RED)
    elif kind == 'side':   # right-hand column over the sea, so the map stays readable
        x = int(W * 0.85)
        text_c(d, (x, H // 2 - 70 + rise), args[0], font('Black', 220), WHITE)
        text_c(d, (x, H // 2 + 80 + rise), args[1], font('SemiBold', 48), WHITE)
        text_c(d, (x, H // 2 + 138 + rise), args[2], font('SemiBold', 48), WHITE)
        d.rectangle([x - 60, H // 2 + 190 + rise, x + 60, H // 2 + 196 + rise], fill=RED)
    elif kind == 'timeline':
        y = H - 260; x0, x1 = 260, W - 260
        prog = ease((t - t0) / 1.2)
        d.line([x0, y, x0 + (x1 - x0) * prog, y], fill=WHITE + (200,), width=4)
        steps = [(0.0, '1975', 'Диктатураның соңы'), (2.4, '1978', 'Жаңа Конституция'), (4.6, '', 'Демократияға көшу')]
        for k, (dt, yr, lab) in enumerate(steps):
            sa = ease((t - t0 - dt) / 0.3)
            if sa <= 0: continue
            cx = x0 + (x1 - x0) * k / 2; pop = 1 + 0.6 * max(0, 1 - (t - t0 - dt) / 0.25)   # impact pop on the date
            r = int(18 * pop); col = RED if yr else WHITE
            d.ellipse([cx - r, y - r, cx + r, y + r], fill=col + (int(255 * sa),))
            if yr: text_c(d, (cx, y - 80), yr, font('Black', int(96 * min(pop, 1.2))), WHITE + (int(255 * sa),))
            text_c(d, (cx, y + 64), lab, font('SemiBold', 40), WHITE + (int(255 * sa),))
    elif kind == 'branches':
        labs = [('ЗАҢ ШЫҒАРУШЫ', 'Генералдық кортестер'), ('АТҚАРУШЫ', 'Үкімет'), ('СОТ', 'Тәуелсіз соттар')]
        for k, (h, s) in enumerate(labs):
            sa = ease((t - t0 - 0.2 - k * 1.6) / 0.35)
            if sa <= 0: continue
            cx = W * (k + 0.5) / 3; y = H - 190 + int(20 * (1 - sa))
            d.rectangle([cx - 40, y - 70, cx + 40, y - 64], fill=RED + (int(255 * sa),))
            text_c(d, (cx, y - 20), h, font('Black', 54), WHITE + (int(255 * sa),))
            text_c(d, (cx, y + 40), s, font('Medium', 38), WHITE + (int(255 * sa),))
    # soft shadow for legibility, then fade
    sh = lay.split()[3].point(lambda v: v * 0.55)
    from PIL import ImageFilter
    shadow = Image.new('RGBA', (W * K, H * K), (5, 7, 13, 0)); shadow.putalpha(sh.filter(ImageFilter.GaussianBlur(10 * K)))
    if kind == 'final': shadow = Image.new('RGBA', (W * K, H * K), (0, 0, 0, 0))
    for L in (shadow, lay):
        if a < 1: L.putalpha(L.split()[3].point(lambda v: int(v * a)))
        img.alpha_composite(L)

n = int(TOTAL * FPS)
p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', f'{W * K}x{H * K}', '-r', str(FPS), '-i', '-',
                      '-c:v', 'qtrle', OUT], stdin=subprocess.PIPE)
blank = Image.new('RGBA', (W * K, H * K), (0, 0, 0, 0)).tobytes()
for i in range(n):
    t = i / FPS; live = [it for it in ITEMS if it[0] <= t <= it[1]]
    if not live: p.stdin.write(blank); continue
    img = Image.new('RGBA', (W * K, H * K), (0, 0, 0, 0))
    for it in live: draw(img, t, *it)
    p.stdin.write(img.tobytes())
p.stdin.close(); p.wait(); print('overlay', n, 'frames')
