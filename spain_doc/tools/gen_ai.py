"""AI-generated clips for the Spain documentary (fal.ai, paid).
For each scene in ../scenes.json: keyframe by an image model (or a given key_image), then image-to-video.
Results: ../build/ai/<id>.png and <id>.mp4. Finished files are skipped, so a failed run can be restarted.
Usage: python gen_ai.py [--images-only] [--only s01_earth,s02_palace]"""
import argparse, json, os, pathlib, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
os.environ.setdefault('FAL_KEY', 'proxy-injected')     # the network proxy adds the real key
import fal_client

IMAGE_MODEL = os.environ.get('IMAGE_MODEL', 'fal-ai/flux-pro/v1.1-ultra')
VIDEO_MODEL = os.environ.get('VIDEO_MODEL', 'fal-ai/kling-video/v2.5-turbo/pro/image-to-video')
ROOT = pathlib.Path(__file__).resolve().parent.parent
ap = argparse.ArgumentParser(); ap.add_argument('--images-only', action='store_true'); ap.add_argument('--only', default='')
a = ap.parse_args()
cfg = json.load(open(ROOT / 'scenes.json'))
out = ROOT / 'build/ai'; out.mkdir(parents=True, exist_ok=True)
scenes = [s for s in cfg['scenes'] if not a.only or s['id'] in a.only.split(',')]

def run(s):
    png, mp4, u = out / f"{s['id']}.png", out / f"{s['id']}.mp4", out / f"{s['id']}.url"
    try:
        if 'key_image' in s and not png.exists():
            png.write_bytes((ROOT / s['key_image']).read_bytes())
        if not png.exists() and u.exists() and 'fal.media' in u.read_text():
            urllib.request.urlretrieve(u.read_text().strip(), png)
        if not png.exists():
            r = fal_client.subscribe(IMAGE_MODEL, arguments={'prompt': cfg['style'] + ' ' + s['image_prompt'], 'aspect_ratio': '16:9',
                                     'num_images': 1, 'output_format': 'png', 'safety_tolerance': '2'})
            u.write_text(r['images'][0]['url']); urllib.request.urlretrieve(r['images'][0]['url'], png); print('image', png.name, flush=True)
        if a.images_only or mp4.exists(): return
        if u.exists(): url = u.read_text().strip()
        else:   # local keyframe: send inline as a JPEG data URI (no upload host needed)
            import base64, io
            from PIL import Image
            buf = io.BytesIO(); Image.open(png).convert('RGB').save(buf, 'JPEG', quality=92)
            url = 'data:image/jpeg;base64,' + base64.b64encode(buf.getvalue()).decode()
        if not url.startswith('data:'): u.write_text(url)
        r = fal_client.subscribe(VIDEO_MODEL, arguments={'prompt': s['motion'] + ' ' + cfg['motion_style'], 'image_url': url,
                                 'duration': str(s.get('seconds', 5)), 'negative_prompt': cfg['negative']})
        urllib.request.urlretrieve(r['video']['url'], mp4); print('video', mp4.name, flush=True)
    except Exception as e:
        print('FAILED', s['id'], repr(e)[:300], flush=True)

with ThreadPoolExecutor(4) as ex: list(ex.map(run, scenes))
print('done')
