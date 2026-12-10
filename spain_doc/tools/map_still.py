"""Accurate keyframe for the 17-communities shot: Spain's autonomous communities from GeoJSON, drawn as a
glowing 3D-ish map (navy/black/white, red accent). Ceuta and Melilla dimmed. Canary Islands in an inset.
Writes ../build/ai/map17_key.png (the image-to-video model then only moves the camera / adds light)."""
import json, math, os
from PIL import Image, ImageDraw, ImageFilter

W, H = 1920, 1080
NAVY, BLACK, WHITE, RED = (11, 26, 51), (5, 7, 13), (242, 244, 248), (200, 16, 46)
geo = json.load(open('../assets/geo/spain_communities.geojson'))
world = json.load(open('../assets/geo/countries50.geojson'))

def polys(g):
    return g['coordinates'] if g['type'] == 'MultiPolygon' else [g['coordinates']]

def proj(lon, lat, box, rect):   # equirectangular with cos(lat) correction, fitted into rect
    x0, y0, x1, y1 = box; rx, ry, rw, rh = rect
    k = math.cos(math.radians((y0 + y1) / 2))
    sx = rw / ((x1 - x0) * k); sy = rh / (y1 - y0); s = min(sx, sy)
    ox = rx + (rw - (x1 - x0) * k * s) / 2; oy = ry + (rh - (y1 - y0) * s) / 2
    return ox + (lon - x0) * k * s, oy + (y1 - lat) * s

img = Image.new('RGB', (W, H), BLACK)
# radial navy background
bg = Image.new('L', (W, H), 0); d = ImageDraw.Draw(bg)
for r in range(900, 0, -12): d.ellipse([W/2 - r*1.3, H/2 - r, W/2 + r*1.3, H/2 + r], fill=int(255 * (1 - r / 900) ** 0.6))
img = Image.composite(Image.new('RGB', (W, H), NAVY), img, bg)

MAIN = (-9.6, 35.0, 4.6, 44.2); MRECT = (260, 110, 1400, 860)
CAN = (-18.3, 27.5, -13.3, 29.5); CRECT = (180, 830, 420, 170)

def draw_layer(box, rect, which, fill, outline, width, glow=False):
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); dd = ImageDraw.Draw(lay)
    for f in which:
        for p in polys(f['geometry']):
            pts = [proj(x, y, box, rect) for x, y in p[0]]
            if len(pts) > 2: dd.polygon(pts, fill=fill(f), outline=outline, width=width)
    if glow: lay = lay.filter(ImageFilter.GaussianBlur(18))
    return lay

# neighbouring land (Portugal, France, Morocco...) in dark navy for context
near = [f for f in world['features'] if f['properties']['ADMIN'] in ('Portugal', 'France', 'Morocco', 'Andorra', 'Algeria')]
img.paste(draw_layer(MAIN, MRECT, near, lambda f: (20, 40, 72, 255), (40, 64, 104, 255), 2), (0, 0),
          draw_layer(MAIN, MRECT, near, lambda f: (20, 40, 72, 255), (40, 64, 104, 255), 2))
dim = lambda f: (90, 30, 40, 255) if f['properties']['name'] in ('Ceuta', 'Melilla') else RED + (255,)
main = [f for f in geo['features'] if f['properties']['name'] != 'Canarias']
can = [f for f in geo['features'] if f['properties']['name'] == 'Canarias']
# extrusion shadow (3D feel): offset dark copies
for dy in range(14, 0, -2):
    sh = draw_layer(MAIN, (MRECT[0], MRECT[1] + dy, MRECT[2], MRECT[3]), main, lambda f: (60, 4, 14, 255), None, 0)
    img.paste(sh, (0, 0), sh)
for layer in (draw_layer(MAIN, MRECT, main, dim, None, 0, glow=True),
              draw_layer(MAIN, MRECT, main, dim, WHITE + (255,), 3)):
    img.paste(layer, (0, 0), layer)
# Canary Islands inset
d = ImageDraw.Draw(img); x, y, w, h = CRECT
d.rectangle([x - 20, y - 20, x + w + 20, y + h + 20], outline=(60, 84, 124), width=2)
for layer in (draw_layer(CAN, CRECT, can, dim, None, 0, glow=True), draw_layer(CAN, CRECT, can, dim, WHITE + (255,), 3)):
    img.paste(layer, (0, 0), layer)
os.makedirs('../build/ai', exist_ok=True)
img.save('../build/ai/map17_key.png'); print('ok')
