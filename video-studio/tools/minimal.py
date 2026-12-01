"""Minimalist version of an edit (user 2026-12-01: «минимализм стилінде — анимациясыз, үлкен жазуларсыз, тек астына субтитр,
әдемі және қарапайым ауысулар»). Reads src/edit/pNN.json, writes src/edit/pNNm.json:
no titles / lists / cards / big words / flashes / whooshes, plain subtitles, slow gentle zoom, crossfades (Edit.tsx `minimal`).
    python tools/minimal.py p19"""
import json, sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent
DROP = ['lists', 'slams', 'adv', 'hook', 'kaspi', 'stats', 'icons', 'bubbles', 'points', 'exercises',
        'bodymaps', 'faces', 'spines', 'stages', 'xsections']

from tighten import tighten
from add_under import no_freeze

def minimal(spec):
    for k in DROP: spec.pop(k, None)
    spec['titles'] = []; spec['v2'] = True; spec['minimal'] = True   # v2 keeps the white end card with the green logo box
    spec['sfx'] = []
    for s in spec['segs']:
        s.pop('flash', None)
        v = s['video']['src']   # colour-graded speaker clip (tools/speaker_grade.txt) / denoised voice (tools/denoise.py)
        if not v.startswith(('lib2/', 'stock/', 'bg:')) and (ROOT / 'public' / v.replace('.mp4', '_cc.mp4')).exists():
            s['video']['src'] = v.replace('.mp4', '_cc.mp4')
        if s.get('voice') and (ROOT / 'public' / s['voice']['src'].replace('.wav', '_nr.wav')).exists():
            s['voice']['src'] = s['voice']['src'].replace('.wav', '_nr.wav')
        s['video']['zoom'] = [1.0, 1.0]           # static frame: a slow zoom shimmered (user: «дірілдеу бар»)
        s['video'].pop('rate', None)
        s['video']['blur'] = 0
    for ph in spec['phrases']:
        ph.pop('big', None)
        for w in ph['words']: w.pop('style', None)
    tighten(spec)       # cut the silence before / after / inside sentences
    no_freeze(spec)     # then make sure no B-roll runs past its end
    return spec

if __name__ == '__main__':
    for p in sys.argv[1:]:
        spec = minimal(json.load(open(ROOT / f'src/edit/{p}.json')))
        assert not spec['titles'] and all('style' not in w for ph in spec['phrases'] for w in ph['words'])
        json.dump(spec, open(ROOT / f'src/edit/{p}m.json', 'w'), ensure_ascii=False, indent=1)
        print(p, 'm:', len(spec['segs']), 'segs', round(spec['duration'], 1), 's')
