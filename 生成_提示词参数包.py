# -*- coding: utf-8 -*-
"""生成随书文件：提示词与参数.tsv（847 条）+ 说明。"""
import glob
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(HERE)
sys.path.insert(0, HERE)

import 风格词典 as SD  # noqa: E402

FIELDS = 18
CKPT = {
    'SDXL Base': ('sd_xl_base_1.0.safetensors', 'SDXL Base 1.0'),
    'Illustrious': ('Illustrious-XL-v2.0.safetensors', 'Illustrious-XL v2.0'),
    'RealVisXL': ('RealVisXL_V5.0_fp16.safetensors', 'RealVisXL V5.0'),
}
rows = []
for f in sorted(glob.glob('释文_*.tsv')):
    for ln in open(f, encoding='utf-8').read().split('\n'):
        if not ln.strip():
            continue
        c = ln.split('\t')
        if len(c) < FIELDS:
            continue
        rows.append(c)
rows.sort(key=lambda c: c[0])
print('条目', len(rows))

head = ['序号', '组', '中文名', '英文名', '起年', '起事', '止年', '止事',
        '底模文件', '底模标注', '步数', '采样器', '调度器', 'CFG', '种子', '尺寸',
        '提示词', '负向提示词', '图片文件', '载体／题材']
out = ['\t'.join(head)]
miss = 0
for c in rows:
    no, grp, cn, en = c[0], c[1], c[2], c[3]
    base = c[15]
    ckfile, cklabel = CKPT.get(base, (base, base))
    try:
        _p, neg, _ck = SD.build(cn, en, grp, int(no))
    except Exception as e:
        neg = '（未取到：%s）' % e
        miss += 1
    img = '画风成图\\%s_%s.png' % (no, cn)
    out.append('\t'.join([no, grp, cn, en, c[4], c[5], c[6], c[7],
                          ckfile, cklabel, '24', 'dpmpp_2m', 'karras', '7.0',
                          '随机（未存档）', '1216×832', c[14].replace('\t', ' '),
                          neg, img, c[16]]))
open('提示词与参数.tsv', 'w', encoding='utf-8-sig', newline='').write('\n'.join(out) + '\n')
print('写出 提示词与参数.tsv', len(out) - 1, '行；负向词缺', miss)
print('样例：', out[1][:160])
