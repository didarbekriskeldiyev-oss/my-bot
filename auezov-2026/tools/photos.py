"""Names the uploaded photos: footage/p/<name>.jpg -> upload.  Then a labelled contact sheet."""
import pathlib, subprocess, sys
U = pathlib.Path('/root/.claude/uploads/51e111fd-fb1e-5646-a27e-8c56a45a23de'); P = pathlib.Path('footage/p'); P.mkdir(exist_ok=True)
M = '''1051 ccc9ad6e 1053 2e697ed0 1052 479584be 1055 62ceea19 1054 2357b076 1056 8aecbae3 1057 468807f0 1058 00ffac4d 1059 17fa4ce9 1062 2c0b1e8c 1060 49ffd4c6 1061 2277af5a 1066 7532dcde 1064 09d60319
1083 0031e939 1090 593062c6 1088 81992442 1091 4b724bde 1096 bad073c3 1098 60f29551 1100 177e32c1 1105 e3b5b5f8 1109 d18a9874 1111 bca06f40 1113 eb1b7cfa 1116 5ad02dbb 1119 54b5a267 1128 73e35b25 1126 49b887eb
1149 e5ee8c9c 1150 4d065800 1146 5ec62c12 1148 e8af55a1 1153 1eb0c97a 1154 fd869a73 1138 bf30e165 1137 e0bd0d44 1134 b697b468 1136 8ac5d688 1133 0b68fba6 1132 008c7763 1131 277688e6 1141 0bbd304a 1144 e8f608af 1142 35103ea9
r01 aa42a241 r02 479ca7a6 r03 d5c0e6ce r04 dc279b48 r05 4437cbf2 r06 f3bad32f r07 893a10ff r08 22fce8cd r09 03aaba45 r10 69613ab5 r11 47053fe0 r12 f97b2ba2 r13 37592d8a r14 54841789 r15 a0899d74 r16 fd87fd75
7581 009df165 7580 989a093d 7582 ac5a4dcc 7586 f40ee4b9 7589 cec4d569 7594 1f5d974c 7599 89ed0fea 7600 0a44d386 7602 8420e7e3 7604 1d4bce06 7609 ad541e5a 7613 ba213a89 7620 0ec6b2dc 7624 f129f0d2
1239 7e312baa 1259 7cbee03d 1260 c48e1efa 1261 95daddaa 1263 e17e0a56 1266 e4e093ea 1267 df2256b2'''.split()
names = M[::2]
for n, h in zip(names, M[1::2]):
    l = P / f'{n}.jpg'
    if not l.exists(): l.symlink_to(U / f'{h}-image.jpg')
print(len(names), 'photos')
if len(sys.argv) > 1:
    from PIL import Image, ImageDraw, ImageFont, ImageOps
    S = 300; sel = sys.argv[2:] or names; c = 6; W = Image.new('RGB', (S*c, S*(-(-len(sel)//c)))); d = ImageDraw.Draw(W); f = ImageFont.load_default(28)
    for i, n in enumerate(sel):
        im = ImageOps.exif_transpose(Image.open(P / f'{n}.jpg')).convert('RGB'); im.thumbnail((S-4, S-4)); x, y = i % c*S, i//c*S; W.paste(im, (x, y)); d.text((x+6, y+4), n, 'yellow', f, stroke_width=3, stroke_fill='black')
    W.save(sys.argv[1])
