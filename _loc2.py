# -*- coding: utf-8 -*-
"""按字号定位：26pt 组扉页标题、12.9pt 条目中文名，写 页码.json。"""
import io, json, os, re
import pymupdf

HERE = os.path.dirname(os.path.abspath(__file__))
PDF = os.path.join(HERE, '画册_画风图鉴_编年体.pdf')
GROUPS = [
    '史前与古代', '中世纪至18世纪欧洲', '19 世纪',
    '现代主义 1900–1945', '战后 1945–1980', '当代 1980 至今',
    '中国', '日本', '亚洲其他、中东、非洲、拉美、大洋洲',
    '动画与漫画', '三维与游戏', '设计与印刷',
    '摄影', '电影', '网络美学与亚文化',
    '手绘媒材与工艺', '实验与抽象',
]


def norm(s):
    s = s.replace('\u2013', '-').replace('\u2014', '-').replace('\u2212', '-')
    return re.sub(r'\s+', '', s)


names = {}
for line in io.open(os.path.join(HERE, '_条目清单.tsv'), encoding='utf-8'):
    if line.strip():
        a = line.rstrip('\n').split('\t')
        names[a[2].strip()] = a[0]

gnorm = {norm(g): g for g in GROUPS}
doc = pymupdf.open(PDF)
groups, entries, index = {}, {}, {}
for i, page in enumerate(doc, 1):
    for b in page.get_text('dict')['blocks']:
        for l in b.get('lines', []):
            big = [s for s in l['spans'] if s['size'] > 24]
            title = ''.join(s['text'] for s in l['spans']).strip()
            if big:
                n = norm(title)
                for key, g in gnorm.items():
                    if g not in groups and (key in n or n in key):
                        groups[g] = i
            for s in l['spans']:
                if 12.4 <= s['size'] <= 13.2:
                    t = s['text'].strip()
                    if t in names and names[t] not in entries:
                        entries[names[t]] = i
                if 8.3 <= s['size'] <= 8.7 and re.fullmatch(r'\d{3}', s['text'].strip()):
                    no = s['text'].strip()
                    if no not in entries:
                        entries[no] = i
    lines = [x.strip() for x in page.get_text().split('\n')]
    if 'chron' not in index and any(s['size'] > 19 and '总' in s['text'].replace(' ', '')
                                    for b in page.get_text('dict')['blocks']
                                    for l in b.get('lines', []) for s in l['spans']):
        index['chron'] = i
    if 'idx1' not in index and '条目索引' in lines:
        index['idx1'] = i
    if 'idx2' not in index and '西文索引' in lines:
        index['idx2'] = i
    if 'refs' not in index and any(s['size'] > 16 and '参考文献' in s['text']
                                   for b in page.get_text('dict')['blocks']
                                   for l in b.get('lines', []) for s in l['spans']):
        index['refs'] = i
    if 'guide' not in index and any(s['size'] > 16 and '导' in s['text'].replace(' ', '')
                                    for b in page.get_text('dict')['blocks']
                                    for l in b.get('lines', []) for s in l['spans']):
        index['guide'] = i
    if 'tales' not in index and any(s['size'] > 16 and '趣味历史' in s['text']
                                    for b in page.get_text('dict')['blocks']
                                    for l in b.get('lines', []) for s in l['spans']):
        index['tales'] = i

missing_g = [g for g in GROUPS if g not in groups]
missing_e = ['%03d' % n for n in range(1, 848) if '%03d' % n not in entries]
print('组', len(groups), '条', len(entries), '索引', index)
print('缺组', missing_g)
print('缺条', len(missing_e), missing_e[:10])
io.open(os.path.join(HERE, '页码.json'), 'w', encoding='utf-8').write(
    json.dumps({'groups': groups, 'entries': entries, 'index': index}, ensure_ascii=False, indent=1))
print('ok')
