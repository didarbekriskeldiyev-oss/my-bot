"""python render.py K N -> build/part_K.mp4 (frames of the K-th of N pieces)   |   python render.py still t1 t2 ... -> build/sheet/still.jpg"""
import json, subprocess, sys, functools, numpy as np, skia, cv2
import plan, cards
from fx import *
from seg import BEHIND
import os; S = float(os.environ.get('SCALE', 4 / 3)); SW, SH = int(W * S), int(H * S)      # 4/3 -> 1440x2560
FPS = 30; T = plan.timeline(); END = T[-1][1]; NUMS = plan.numbers(); rows = plan.rows
SUB = [(r['start'], layout(r['ru'], r['start'], r['end'], plan.warp(i))) for i, r in enumerate(rows)]
TITLE = next(x for x in T if x[3] == '6064' and x[4] == 8); INTRO = next(x for x in T if x[3] == '6065' and x[4] == 8)
SM = skia.SamplingOptions(skia.CubicResampler.Mitchell())
PAPER = {'6120': (490, 1600, 1080, 1920), '6119': (440, 1330, 1040, 1480), '6076': (0, 1150, 700, 1560)}      # sheets with visitors' names: soft blur
def open_video(s, t0, n):
    f = plan.src(s); hdr = subprocess.check_output(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=color_transfer,bit_rate', '-of', 'csv=p=0', f], text=True); br = max([int(x) for x in hdr.replace('\n', ',').split(',') if x.isdigit()] or [0])
    clean = 'deblock=filter=strong:block=8:alpha=.10:beta=.06:gamma=.05:delta=.05,hqdn3d=1.6:1.6:4:4,' if 0 < br < 4e6 else ''; sharp = 'unsharp=7:7:.7:5:5:0,cas=0.35' if clean else 'unsharp=5:5:.45:5:5:0'      # clips squeezed by messengers get cleaned first
    pre = 'fps=30,' + clean + ('zscale=t=linear:npl=200,format=gbrpf32le,zscale=p=bt709,tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=tv,format=yuv420p,' if 'arib' in hdr else '')
    vf = f"{pre}split[a][b];[a]scale=270:480:force_original_aspect_ratio=increase,crop=270:480,gblur=16,eq=brightness=-0.12,scale={SW}:{SH}[g];[b]scale={SW}:{SH}:force_original_aspect_ratio=decrease:force_divisible_by=2:flags=lanczos+accurate_rnd+full_chroma_int,{sharp}[v];[g][v]overlay=(W-w)/2:(H-h)/2,format=rgba"
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-ss', str(t0), '-i', f, '-filter_complex', vf, '-frames:v', str(n + 2), '-f', 'rawvideo', '-pix_fmt', 'rgba', '-'], stdout=subprocess.PIPE, bufsize=SW * SH * 4)
    last = None
    try:
        while True:
            b = p.stdout.read(SW * SH * 4)
            if len(b) == SW * SH * 4: last = np.frombuffer(b, np.uint8).reshape(SH, SW, 4)
            elif last is None: raise RuntimeError(f'no frames {s}')
            yield last
    finally: p.kill(); p.wait()
@functools.lru_cache(8)
def photo(n):
    from PIL import Image, ImageOps
    i = ImageOps.exif_transpose(Image.open(plan.R / f'footage/p/{n}.jpg')).convert('RGBA'); i.thumbnail((2600, 2600), Image.LANCZOS); return np.array(i)
@functools.lru_cache(4)
def photo_bg(n): a = cv2.resize(photo(n), (68, 120), interpolation=cv2.INTER_AREA); a = cv2.GaussianBlur(a, (0, 0), 7); a = (a * [.55, .55, .55, 1]).astype(np.uint8); return skia.Image.fromarray(a, colorType=skia.kRGBA_8888_ColorType)
@functools.lru_cache(8)
def photo_im(n): return skia.Image.fromarray(photo(n), colorType=skia.kRGBA_8888_ColorType)
def cells(names):
    ar = [photo_im(n).width() / photo_im(n).height() for n in names]; k = len(names); g = 16
    if k == 1: w = min(1044, 1500 * ar[0]); return [(W / 2, 900, w, w / ar[0])]
    if k == 2 and ar[0] > 1: hs = [min(1010 / a, 745) for a in ar]; y = 900 - (sum(hs) + g) / 2; return [(W / 2, y + hs[0] / 2, hs[0] * ar[0], hs[0]), (W / 2, y + hs[0] + g + hs[1] / 2, hs[1] * ar[1], hs[1])]
    w = 522; col = [W / 2 - w / 2 - g / 2, W / 2 + w / 2 + g / 2]; hh = max(w / a for a in ar); nr = -(-k // 2); y0 = 900 - (nr * hh + (nr - 1) * g) / 2
    return [(W / 2 if k % 2 and i == k - 1 else col[i % 2], y0 + (i // 2) * (hh + g) + hh / 2, w, w / ar[i]) for i in range(k)]
def photos(c, names, t, d):
    c.drawImageRect(photo_bg(names[0]), skia.Rect(0, 0, W, H), SM); ce = cells(names); st = min(.1, .35 / len(names))
    for i, (n, (x, y, w, h)) in enumerate(zip(names, ce)):
        k = back((t - i * st + .1) / .32, 1.1)
        if t - i * st + .1 <= 0: continue
        s = (.8 + .2 * k) * (.965 + .035 * clamp(t / d)); c.save(); c.translate(x + (1 - k) * (260 if i % 2 else -260), y); c.rotate((1 - k) * (7 if i % 2 else -7)); c.scale(s, s); r = skia.Rect.MakeLTRB(-w / 2, -h / 2, w / 2, h / 2)
        c.drawRoundRect(r.makeOffset(0, 12), 16, 16, paint(.5 * clamp(k), 0, MaskFilter=blur(16))); c.clipRRect(skia.RRect.MakeRectXY(r, 14, 14), True); c.drawImageRect(photo_im(n), r, skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear), paint(clamp(k * 1.5))); c.restore()
MASK = {}
def mask(s, i):
    if s not in MASK: MASK[s] = np.load(plan.R / f'build/seg/{s}.npz')['m']
    M = MASK[s]; m = M[min(i // 2, len(M) - 1)]; a = np.zeros((320, 320, 4), np.uint8); a[..., 3] = m; return skia.Image.fromarray(a, colorType=skia.kRGBA_8888_ColorType)
def suby(s, t0):      # Instagram covers the bottom quarter (name, caption) and the right edge (buttons): text stays above y=1450; higher still where the clip has its own text there
    return 1060 if s == '0116' else 1190 if s in ('6185', '6079', '6180') or s == '6173' and t0 > 22 else 1340
def frames(f0, f1):
    sf = skia.Surface(SW, SH); c = sf.getCanvas()
    for a, b, k, s, t0 in T:
        if b <= f0 or a >= f1: continue
        lo, hi = max(a, f0), min(b, f1); v = open_video(s, t0 + (lo - a) / FPS, hi - lo) if k == 'V' else None
        for f in range(lo, hi):
            t = (f - a) / FPS; d = (b - a) / FPS; now = f / FPS; c.restoreToCount(1); c.resetMatrix(); c.scale(S, S)
            if k == 'V':
                im = skia.Image.fromarray(next(v), colorType=skia.kRGBA_8888_ColorType)
                if s in PAPER:
                    x0, y0, x1, y1 = (int(v_ * S) for v_ in PAPER[s]); q = np.array(im.toarray(colorType=skia.kRGBA_8888_ColorType)); y1 = min(y1, SH); q[y0:y1, x0:x1] = cv2.GaussianBlur(q[y0:y1, x0:x1], (0, 0), 7 * S); im = skia.Image.fromarray(q, colorType=skia.kRGBA_8888_ColorType)
                z = 1 + .06 * (1 - eo(t / .28)); c.save(); c.translate(W / 2, H / 2); c.scale(z, z); c.translate(-W / 2, -H / 2); c.drawImageRect(im, skia.Rect(0, 0, W, H), SM if z > 1.0005 else skia.SamplingOptions()); c.restore()
                c.drawRect(skia.Rect(0, 1000, W, H), skia.Paint(Shader=skia.GradientShader.MakeLinear([(0, 1000), (0, 1300)], [0, skia.Color(0, 0, 0, 105)])))
            elif k == 'P': photos(c, s.split(), t, d); c.drawRect(skia.Rect(0, 1080, W, H), skia.Paint(Shader=skia.GradientShader.MakeLinear([(0, 1080), (0, 1300)], [0, skia.Color(0, 0, 0, 85)])))
            else: cards.card(s, c, t, d)
            if k != 'C':
                if t < .3 and a // 7 % 3 == 0: glints(c, 0, 250, W, 1300, t, a, 7, .3, .8)          # small flash of squares on some cuts
                for i, (tn, tag, bigs, lab, dn) in enumerate(NUMS):
                    u = now - tn
                    if 0 <= u < dn:
                        beh = any(s == x and t0 == y for x, y in BEHIND)
                        if beh: c.saveLayer(None, None)
                        c.drawRect(skia.Rect(0, 0, W, 800), skia.Paint(Shader=skia.GradientShader.MakeLinear([(0, 0), (0, 800)], [skia.Color(20, 6, 0, int(130 * clamp(u / .3) * clamp((dn - u) / .3))), 0])))
                        number(c, u, tag, bigs, lab, dn, i + 1, 270, 1 if beh else 3)
                        if beh: c.drawImageRect(mask(s, f - a), skia.Rect(0, 0, W, H), SM, skia.Paint(BlendMode=skia.BlendMode.kDstOut)); c.restore(); number(c, u, tag, bigs, lab, dn, i + 1, 270, 2)
                if s == '6064' and t0 == 8:
                    c.drawRect(skia.Rect(0, 0, W, 1000), skia.Paint(Shader=skia.GradientShader.MakeLinear([(0, 0), (0, 1000)], [skia.Color(0, 20, 50, 110), 0]))); halftone(c, W / 2, 560, t / .8, 0xFFC21E)
                    big(c, 'ӘУЕЗОВ', W / 2, 560, 380, t - .05, 9, 980, out=False); big(c, 'АУДАНЫ', W / 2, 790, 250, t - .3, 9, out=False, seed=2); big(c, '2026', W / 2, 1120, 360, t - .6, 9, out=False, seed=3); pill(c, 'жыл қорытындысы', W / 2, 1200, t - .9, 9, 46)
                if s == '6065' and t0 == 8:
                    for i, x in enumerate(('Бір жыл.', 'Мыңдаған өзгеріс.', 'Ортақ нәтиже.')): letters(c, x, W / 2, 380 + i * 92, font('bold', 68), t - .2 - i * .6, clamp((d - t) / .2), wave=6)
            if k != 'C' or s in ('retail', 'build', 'three', 'hectare', 'clinic', 'hospital', 'access', 'social', 'centres', 'trade'):
                for st, sc in SUB: subtitle(c, now, sc, suby(s, t0))
            yield f, sf
        if v: v.close()
if __name__ == '__main__':
    if sys.argv[1] == 'still':
        o = []
        for x in sys.argv[2:]:
            f = int(float(x) * FPS); _, sf = next(frames(f, f + 1)); a = sf.makeImageSnapshot().toarray(colorType=skia.kBGRA_8888_ColorType)[..., :3]; a = cv2.resize(a, (360, 640), interpolation=cv2.INTER_AREA); cv2.putText(a, x, (6, 24), 0, .7, (255, 255, 0), 2); o.append(a)
        o += [o[0] * 0] * (-len(o) % 6); cv2.imwrite(str(plan.R / 'build/sheet/still.jpg'), np.vstack([np.hstack(o[i:i + 6]) for i in range(0, len(o), 6)]))
    else:
        K, N = map(int, sys.argv[1:3]); f0, f1 = (int(sys.argv[3]), min(int(sys.argv[4]), END)) if len(sys.argv) > 4 else (END * K // N, END * (K + 1) // N)      # K N [first last]: only these frames
        p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', f'{SW}x{SH}', '-r', '30', '-i', '-', '-vf', 'scale=out_color_matrix=bt709:out_range=tv', '-c:v', 'libx264', '-preset', 'fast', '-crf', '19', '-maxrate', '8500k', '-bufsize', '17M', '-g', '60', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-threads', '2', plan.R / f'build/hq_{K:02}.mp4'], stdin=subprocess.PIPE)
        for f, sf in frames(f0, f1):
            p.stdin.write(sf.toarray(colorType=skia.kRGBA_8888_ColorType).tobytes())
            if f % 60 == 0: print(f - f0, '/', f1 - f0, flush=True)
        p.stdin.close(); sys.exit(p.wait())
