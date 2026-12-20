# -*- coding: utf-8 -*-
"""给成书 PDF 加两级书签大纲：总年表、组 → 条目、两套索引。页码读 页码.json。"""
import io, json, os
import pymupdf

HERE = os.path.dirname(os.path.abspath(__file__))
PDF = os.environ.get('BOOK_PDF') or os.path.join(HERE, '画册_画风图鉴_编年体.pdf')
GROUPS = [
    '史前与古代', '中世纪至18世纪欧洲', '19 世纪',
    '现代主义 1900–1945', '战后 1945–1980', '当代 1980 至今',
    '中国', '日本', '亚洲其他、中东、非洲、拉美、大洋洲',
    '动画与漫画', '三维与游戏', '设计与印刷',
    '摄影', '电影', '网络美学与亚文化',
    '手绘媒材与工艺', '实验与抽象',
]

data = json.load(io.open(os.path.join(HERE, '页码.json'), encoding='utf-8'))
gp, ep, ix = data['groups'], data['entries'], data['index']

rows = []
for line in io.open(os.path.join(HERE, '_条目清单.tsv'), encoding='utf-8'):
    if line.strip():
        a = line.rstrip('\n').split('\t')
        rows.append((a[0], a[1].replace(' ', ''), a[2]))

items = []
if 'guide' in ix:
    items.append([1, '导读', ix['guide']])
if 'chron' in ix:
    items.append([1, '总年表', ix['chron']])
for g in GROUPS:
    if g not in gp:
        continue
    items.append([1, g, gp[g]])
    for no, gk, cn in rows:
        if gk == g.replace(' ', '') and no in ep:
            items.append([2, '%s %s' % (no, cn), ep[no]])

for label, key in (('趣味历史小故事', 'tales'),
                   ('条目索引（按序号）', 'idx1'), ('西文索引（按英文名）', 'idx2'),
                   ('参考文献与延伸阅读', 'refs')):
    if key in ix:
        items.append([1, label, ix[key]])

doc = pymupdf.open(PDF)
doc.set_toc(items)
doc.save(PDF, incremental=True, encryption=pymupdf.PDF_ENCRYPT_KEEP)
print('outline', len(items), 'entries; pages', doc.page_count)
