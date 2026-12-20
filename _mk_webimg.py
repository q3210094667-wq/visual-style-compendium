# -*- coding: utf-8 -*-
"""生成网页／邮件用的低分辨率图组与封面（版式不动，仅换像素）。"""
import os

from PIL import Image

SRC = 'plates'
DST = 'plates_web'
os.makedirs(DST, exist_ok=True)
n = 0
for f in sorted(os.listdir(SRC)):
    if not f.lower().endswith(('.jpg', '.png')):
        continue
    im = Image.open(os.path.join(SRC, f)).convert('RGB')
    w, h = im.size
    if w > 420:
        im = im.resize((420, round(h * 420 / w)), Image.LANCZOS)
    im.save(os.path.join(DST, os.path.splitext(f)[0] + '.jpg'), 'JPEG',
            quality=62, optimize=True, subsampling=1)
    n += 1
print('图版', n)

c = Image.open('cover/封面_终版_A4.jpg').convert('RGB')
c = c.resize((1240, round(c.size[1] * 1240 / c.size[0])), Image.LANCZOS)
c.save('cover/封面_网页版_A4.jpg', 'JPEG', quality=74, optimize=True, subsampling=1)
print('封面', c.size, round(os.path.getsize('封面_网页版_A4.jpg') / 1024), 'KB')
