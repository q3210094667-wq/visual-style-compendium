# -*- coding: utf-8 -*-
"""由释文数据直接生成 EPUB3 流式电子书（不复用 docx 的固定版式）。

输出：画册_画风图鉴.epub
中间目录：_epub_build/
"""
import glob
import html
import importlib.util
import io
import os
import re
import shutil
import unicodedata
import uuid
import zipfile

from docx import Document
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.path.join(HERE, '_epub_build')
OEBPS = os.path.join(BUILD, 'OEBPS')
TEXT = os.path.join(OEBPS, 'text')
IMGD = os.path.join(OEBPS, 'images')
OUT = os.path.join(HERE, '画册_画风图鉴.epub')
MAXW = 640
QUAL = 56

TITLE = '画风图鉴：847 种画风的编年体教学与生图参考'
AUTHOR = '本书编写组'
LANG = 'zh-CN'
UID = 'urn:uuid:%s' % uuid.uuid5(uuid.NAMESPACE_URL, 'huafeng-tujian-847')

# ---------- 数据 ----------
spec = importlib.util.spec_from_file_location('paitu', os.path.join(HERE, '排图文版.py'))
P = importlib.util.module_from_spec(spec)
spec.loader.exec_module(P)

items = P.load_items()
texts = P.load_texts()
notes = P.load_note()
GROUPS = P.GROUPS


def load_mod(name):
    sp = importlib.util.spec_from_file_location(name, os.path.join(HERE, name + '.py'))
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


READER = load_mod('_reader')
REFS = load_mod('_refs')

gfiles = {g[0]: 'g%02d.xhtml' % (i + 1) for i, g in enumerate(GROUPS)}
gfiles_nospace = {g[0].replace(' ', ''): gfiles[g[0]] for g in GROUPS}
nofile = {}
for gi, (gname, lo, hi) in enumerate(GROUPS, 1):
    for it in items:
        if it['grp'] == gname.replace(' ', ''):
            nofile[it['no']] = 'g%02d.xhtml' % gi


def esc(s):
    return html.escape(s, quote=False)


def attr(s):
    return html.escape(s, quote=True)


def page(title, body, depth=1, cls=''):
    up = '../' if depth else ''
    return ('<?xml version="1.0" encoding="utf-8"?>\n<!DOCTYPE html>\n'
            '<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" '
            'xml:lang="%s" lang="%s">\n<head>\n<meta charset="utf-8"/>\n<title>%s</title>\n'
            '<link rel="stylesheet" type="text/css" href="%sstyles.css"/>\n</head>\n'
            '<body%s>\n%s\n</body>\n</html>\n') % (LANG, LANG, esc(title), up,
                                                   (' class="%s"' % cls) if cls else '', body)


def see_html(see, cur_file):
    """参见字段转内部链接。"""
    out = []
    for seg in [s.strip() for s in see.split('·') if s.strip()]:
        m = re.match(r'^(\d{3})\s*(.*)$', seg)
        if m and m.group(1) in nofile:
            f = nofile[m.group(1)]
            href = ('#e%s' % m.group(1)) if f == cur_file else ('%s#e%s' % (f, m.group(1)))
            out.append('<a href="%s">%s %s</a>' % (attr(href), m.group(1), esc(m.group(2))))
        else:
            out.append(esc(seg))
    return ' · '.join(out)


# ---------- 图片 ----------
def prep_images():
    if os.path.isdir(IMGD):
        shutil.rmtree(IMGD)
    os.makedirs(IMGD)
    total = 0
    for it in items:
        src = P.imgpath(it['no'], it['cn'])
        if not os.path.exists(src):
            print('缺图', it['no'])
            continue
        im = Image.open(src).convert('RGB')
        if im.width > MAXW:
            im = im.resize((MAXW, round(im.height * MAXW / im.width)), Image.LANCZOS)
        dst = os.path.join(IMGD, '%s.jpg' % it['no'])
        im.save(dst, 'JPEG', quality=QUAL, optimize=True, progressive=True)
        total += os.path.getsize(dst)
    print('图片 %d 张，共 %.1f MB' % (len(os.listdir(IMGD)), total / 1048576))


# ---------- 前置文字（取自成书 docx，保证与纸面一致） ----------
def front_texts():
    doc = Document(os.path.join(HERE, '画册_画风图鉴_编年体.docx'))
    paras = [p.text.strip() for p in doc.paragraphs]
    idx = {}
    for i, t in enumerate(paras):
        n = t.replace('　', '').replace(' ', '')
        for key, lab in (('cip', '图书在版编目（CIP）数据'), ('ai', '人工智能生成内容声明'),
                         ('guide', '导读'), ('notes', '编例'), ('toc', '目录')):
            if key not in idx and n == lab.replace(' ', ''):
                idx[key] = i
    order = sorted(idx.items(), key=lambda kv: kv[1])
    blocks = {}
    for k, (key, start) in enumerate(order):
        end = order[k + 1][1] if k + 1 < len(order) else len(paras)
        blocks[key] = [t for t in paras[start + 1:end] if t]
    return blocks


# ---------- 各页 ----------
def build_cover():
    b = ('<div class="cover"><img src="images/cover.jpg" alt="%s"/></div>' % attr(TITLE))
    return page('封面', b, depth=0)


def build_cip(lines):
    body = ['<h1>版权信息</h1>']
    for t in lines:
        if '\t' in t:
            k, v = t.split('\t', 1)
            body.append('<p class="pubrow"><span class="k">%s</span><span class="v">%s</span></p>'
                        % (esc(k.strip()), esc(v.strip())))
        elif t.startswith('（') and t.endswith('）'):
            body.append('<p class="tiny">%s</p>' % esc(t))
        elif t.startswith('版权所有'):
            body.append('<p class="rights">%s</p>' % esc(t))
        else:
            body.append('<p class="ciptext">%s</p>' % esc(t))
    return page('版权信息', '\n'.join(body))


def build_ai(lines):
    body = ['<h1>人工智能生成内容声明</h1>']
    for t in lines:
        body.append('<p class="decl">%s</p>' % esc(t))
    return page('人工智能生成内容声明', '\n'.join(body))


def build_guide(lines):
    body = ['<h1>导读</h1>', '<p class="sub">怎样用这本书　四种读法　图与文的限度</p>']
    for t in lines:
        body.append('<p>%s</p>' % esc(t))
    return page('导读', '\n'.join(body))


def build_notes(lines):
    body = ['<h1>编例</h1>']
    for t in lines:
        body.append('<p>%s</p>' % esc(t))
    return page('编例', '\n'.join(body))


def build_toc():
    body = ['<h1>目　录</h1>', '<p class="sub">名称可点击　不含页码（电子版按链接定位）</p>', '<ul class="toclist">']
    body.append('<li><a href="guide.xhtml">导读（怎样用这本书）</a></li>')
    body.append('<li><a href="notes.xhtml">编例</a></li>')
    body.append('<li><a href="chron.xhtml">总年表（全景对照）</a></li>')
    for gi, (gname, lo, hi) in enumerate(GROUPS, 1):
        body.append('<li><a href="g%02d.xhtml">%s</a><span class="cnt">%d 条</span></li>'
                    % (gi, esc(gname), hi - lo + 1))
    body.append('<li><a href="stories.xhtml">趣味历史小故事（二十四则）</a></li>')
    body.append('<li><a href="idxno.xhtml">条目索引（按序号）</a></li>')
    body.append('<li><a href="idxen.xhtml">西文索引（按英文名）</a></li>')
    body.append('<li><a href="refs.xhtml">参考文献与延伸阅读</a></li>')
    body.append('<li><a href="cip.xhtml">版权信息</a></li>')
    body.append('</ul>')
    return page('目录', '\n'.join(body))


def build_chron():
    body = ['<h1>总年表</h1>',
            '<p class="intro">取全书 847 条各自三节点（起源／代表遗存或首展／定名或余绪），按年代归段，段内以年排序；'
            '仅标“延续、兴盛、鼎盛、主流、式微、转向、衰退、转型”而无具体事象的节点不入表。年代原文照录，'
            '不作换算；同一事象在不同条目出现者分别列出。点条目名可跳至该条。</p>']
    for name, rows in P.chron_rows(items, texts):
        body.append('<h2 class="bucket">%s<span class="cnt">%d 条</span></h2>' % (esc(name), len(rows)))
        for y, yr, ev, no, cn in rows:
            f = nofile.get(no, '')
            href = ('%s#e%s' % (f, no)) if f else '#'
            body.append('<p class="crow"><span class="cy">%s</span>　<span class="ce">%s</span>　'
                        '<a class="cl" href="%s">%s %s</a></p>' % (esc(yr), esc(ev), attr(href), no, esc(cn)))
    return page('总年表', '\n'.join(body))


def build_group(gi, gname, gitems):
    f = 'g%02d.xhtml' % gi
    body = ['<h1>%s</h1>' % esc(gname),
            '<p class="sub">第 %d 组　%d 条</p>' % (gi, len(gitems))]
    note = notes.get(gname.replace(' ', ''), '')
    if note:
        for para in note.split('\n'):
            if para.strip():
                body.append('<p class="gintro">%s</p>' % esc(para.strip()))
    body.append('<h2 class="plain">本篇条目</h2>')
    body.append('<ul class="entrylist">')
    for it in gitems:
        body.append('<li><a href="#e%s">%s　%s</a></li>' % (it['no'], it['no'], esc(it['cn'])))
    body.append('</ul>')

    for it in gitems:
        tx = texts[it['no']]
        body.append('<section class="entry" id="e%s">' % it['no'])
        body.append('<h2 class="en"><span class="no">%s</span> %s</h2>' % (it['no'], esc(it['cn'])))
        body.append('<p class="enname">%s</p>' % esc(it['en']))
        body.append('<figure><img src="../images/%s.jpg" alt="%s 示意图"/>'
                    '<figcaption>AI 生成示意图 · %s · 24 步 · 1216×832</figcaption></figure>'
                    % (it['no'], attr(it['cn']), esc(tx['base'])))
        body.append('<div class="axis">')
        for yk, ek in (('ay', 'ae'), ('by', 'be'), ('cy', 'ce')):
            body.append('<p class="ax"><strong>%s</strong>　%s</p>' % (esc(tx[yk]), esc(tx[ek])))
        body.append('</div>')
        for tag, key in (('起源', 'origin'), ('技法', 'craft'), ('故事', 'story'), ('历史', 'history')):
            body.append('<p class="seg"><strong>%s</strong>　%s</p>' % (tag, esc(tx[key])))
        body.append('<div class="prompt"><p class="plabel">画风提示词（%s · %s）</p>'
                    '<p class="pen">%s</p></div>' % (esc(tx['base']), esc(tx['carrier']), esc(tx['prompt'])))
        body.append('<p class="see">参见　%s</p>' % see_html(tx['see'], f))
        body.append('</section>')
    return page(gname, '\n'.join(body))


def build_stories():
    body = ['<h1>趣味历史小故事</h1>',
            '<p class="sub">画风背后的二十四则　不作史论，只作读图之外的闲读</p>',
            '<p class="intro">下列二十四则，取本册条目所涉的人、物与场合，按年代先后编次。所记年代、人物与事件与对应条目释文一致；'
            '传闻性质的说法（如达达得名的“插刀入词典”）已用“据说”标出，不作定论。每则末尾给出可对读的组别。</p>']
    n = 0
    for sub, lst in READER.STORY_GROUPS:
        body.append('<h2 class="bucket">%s</h2>' % esc(sub))
        for title, txt, gi in lst:
            n += 1
            body.append('<section class="story"><h3><span class="no">%02d</span> %s</h3>' % (n, esc(title)))
            body.append('<p>%s</p>' % esc(txt))
            if gi:
                gname = GROUPS[gi - 1][0]
                body.append('<p class="see">参见　第 %d 组　<a href="g%02d.xhtml">%s</a></p>'
                            % (gi, gi, esc(gname)))
            body.append('</section>')
    body.append('<p class="tiny">以上诸则只取与画风相关的一端，不作人物评传，也不替代专门艺术史叙述；'
                '欲知其详，见书末参考文献。</p>')
    return page('趣味历史小故事', '\n'.join(body))


def build_idxno():
    body = ['<h1>条目索引</h1>', '<p class="sub">按序号排列　点名称跳至该条</p>', '<ul class="idx">']
    for it in items:
        if it['no'] not in texts:
            continue
        f = nofile[it['no']]
        body.append('<li><a href="%s#e%s">%s %s</a></li>' % (f, it['no'], it['no'], esc(it['cn'])))
    body.append('</ul>')
    return page('条目索引', '\n'.join(body))


def build_idxen():
    rows = sorted(((texts[it['no']]['en'], it['no'], texts[it['no']]['cn'])
                   for it in items if it['no'] in texts), key=lambda x: x[0].lower())
    body = ['<h1>西文索引</h1>', '<p class="sub">按英文名首字母排列　点名称跳至该条</p>', '<ul class="idx">']
    for en, no, cn in rows:
        body.append('<li><a href="%s#e%s">%s %s</a></li>' % (nofile[no], no, esc(en), esc(cn)))
    body.append('</ul>')
    return page('西文索引', '\n'.join(body))


def build_refs():
    body = ['<h1>参考文献与延伸阅读</h1>', '<p class="sub">十七组各五至八种　附年表依据</p>']
    for t in REFS.NOTE:
        body.append('<p class="tiny">%s</p>' % esc(t))
    for gi, (gname, lo, hi) in enumerate(GROUPS, 1):
        body.append('<h2 class="refg"><a href="g%02d.xhtml">%s</a><span class="cnt">第 %d–%d 条</span></h2>'
                    % (gi, esc(gname), lo, hi))
        body.append('<ol class="reflist">')
        for s in REFS.REFS.get(gname, []):
            body.append('<li>%s</li>' % esc(s))
        body.append('</ol>')
    body.append('<h2 class="refg">年表依据</h2>')
    body.append('<p class="tiny">总年表与各条年代轴的系年，取以下工具书与年表；遇诸家不合者，从通行之说，'
                '并在条目内标“约”或“一说”。</p>')
    body.append('<ol class="reflist">')
    for s in REFS.CHRON:
        body.append('<li>%s</li>' % esc(s))
    body.append('</ol>')
    return page('参考文献与延伸阅读', '\n'.join(body))


CSS = '''@charset "utf-8";
body { font-family: "Songti SC", "Source Han Serif SC", "Noto Serif CJK SC", serif;
  line-height: 1.75; margin: 0 4%; color: #1E1E1E; font-size: 1em; }
h1 { font-size: 1.55em; color: #6D282A; text-align: center; margin: 1.6em 0 .5em;
  font-weight: bold; letter-spacing: .08em; }
h2 { font-size: 1.18em; color: #6D282A; margin: 1.4em 0 .4em; }
h3 { font-size: 1.02em; margin: 1em 0 .3em; }
p { margin: .55em 0; text-align: justify; text-indent: 2em; }
p.sub { text-align: center; color: #8A8A8A; font-size: .82em; text-indent: 0; margin-bottom: 1.2em; }
p.intro, p.gintro, p.tiny, p.rights, p.decl, p.ciptext { text-indent: 2em; }
p.tiny { font-size: .82em; color: #555; }
p.rights { text-align: center; font-weight: bold; margin-top: 2em; text-indent: 0; }
p.decl { text-indent: 2em; font-size: .95em; }
p.ciptext { text-align: center; text-indent: 0; font-size: .9em; margin: .3em 0; }
p.pubrow { text-indent: 0; margin: .35em 0 .35em 1.2em; }
p.pubrow .k { display: inline-block; width: 5em; font-weight: bold; }
.cover { margin: 0; padding: 0; text-align: center; }
.cover img { max-width: 100%; max-height: 100%; }
figure { margin: 1em 0 .8em; text-align: center; }
figure img { max-width: 100%; height: auto; }
figcaption { font-size: .72em; color: #8A8A8A; margin-top: .4em; text-align: center; }
.entry { border-top: 1px solid #C6B4B4; padding-top: .8em; margin-top: 2em; }
h2.en { margin-top: .2em; }
h2 .no, h3 .no { color: #8A8A8A; font-size: .72em; font-weight: normal; margin-right: .4em; }
p.enname { font-size: .84em; color: #555; font-style: italic; text-indent: 0; margin: 0 0 .3em; }
div.axis { margin: .2em 0 .9em; padding: .4em 0 .3em .8em; border-left: 3px solid #C6B4B4; font-size: .86em; }
p.ax { text-indent: 0; margin: .15em 0; color: #555; }
p.ax strong { color: #6D282A; margin-right: .3em; }
p.seg { text-indent: 2em; margin: .6em 0; }
p.seg strong { color: #6D282A; }
.prompt { background: #F7F4F2; border-left: 3px solid #C6B4B4; padding: .6em .8em; margin: .9em 0; }
.plabel { text-indent: 0; font-size: .8em; color: #6D282A; margin: 0 0 .3em; }
.pen { text-indent: 0; font-family: Georgia, "Times New Roman", serif; font-size: .85em; color: #333; margin: 0; }
p.see { text-indent: 0; font-size: .84em; color: #555; margin: .6em 0 1.6em; }
p.see a, a { color: #6D282A; text-decoration: none; }
ul.toclist { list-style: none; padding: 0; margin: 1em 0; }
ul.toclist li { margin: .45em 0; font-size: .96em; }
ul.toclist li .cnt, h2 .cnt { color: #8A8A8A; font-size: .78em; margin-left: .6em; font-weight: normal; }
ul.entrylist { list-style: none; padding: 0; margin: .4em 0 1.4em; }
ul.entrylist li { margin: .2em 0; font-size: .9em; }
h2.plain { font-size: 1em; color: #555; margin-top: 1.4em; }
h2.bucket { border-top: 1px solid #C6B4B4; padding-top: .6em; }
p.crow { text-indent: 0; font-size: .84em; margin: .18em 0; }
p.crow .cy { color: #6D282A; font-weight: bold; }
p.crow .ce { color: #333; }
p.crow .cl { color: #6D282A; }
ul.idx { list-style: none; padding: 0; column-count: 3; column-gap: 1.4em; font-size: .82em; }
ul.idx li { margin: .1em 0; break-inside: avoid; }
@media (max-width: 480px) { ul.idx { column-count: 2; } }
ol.reflist { padding-left: 1.4em; font-size: .86em; }
ol.reflist li { margin: .25em 0; text-align: justify; }
h2.refg { margin-top: 1.4em; font-size: 1.02em; }
section.story { margin: 1.2em 0; }
section.story p { font-size: .95em; }
'''

NAV = '''<?xml version="1.0" encoding="utf-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" xml:lang="%(lang)s" lang="%(lang)s">
<head><meta charset="utf-8"/><title>目录</title><link rel="stylesheet" type="text/css" href="styles.css"/></head>
<body>
<nav epub:type="toc" id="toc">
<h1>目录</h1>
<ol>
<li><a href="text/guide.xhtml">导读（怎样用这本书）</a></li>
<li><a href="text/notes.xhtml">编例</a></li>
<li><a href="text/chron.xhtml">总年表（全景对照）</a></li>
%(groups)s
<li><a href="text/stories.xhtml">趣味历史小故事（二十四则）</a></li>
<li><a href="text/idxno.xhtml">条目索引（按序号）</a></li>
<li><a href="text/idxen.xhtml">西文索引（按英文名）</a></li>
<li><a href="text/refs.xhtml">参考文献与延伸阅读</a></li>
<li><a href="text/ai.xhtml">人工智能生成内容声明</a></li>
<li><a href="text/cip.xhtml">版权信息</a></li>
</ol>
</nav>
<nav epub:type="landmarks" hidden="hidden">
<ol>
<li><a epub:type="cover" href="cover.xhtml">封面</a></li>
<li><a epub:type="toc" href="nav.xhtml">目录</a></li>
<li><a epub:type="bodymatter" href="text/guide.xhtml">正文</a></li>
</ol>
</nav>
</body>
</html>
'''


def main():
    if os.path.isdir(BUILD):
        shutil.rmtree(BUILD)
    os.makedirs(TEXT)
    os.makedirs(os.path.join(BUILD, 'META-INF'))

    prep_images()
    # 封面（3:4）
    cover_src = os.path.join(HERE, 'cover', '封面_终版_3x4.jpg')
    if not os.path.exists(cover_src):
        cover_src = os.path.join(HERE, '封面_3x4.jpg')
    if not os.path.exists(cover_src):
        cover_src = os.path.join(HERE, '封面_电子书.jpg')
    im = Image.open(cover_src).convert('RGB')
    im.save(os.path.join(IMGD, 'cover.jpg'), 'JPEG', quality=88, optimize=True)

    front = front_texts()
    files = []

    def wf(name, content):
        p = os.path.join(OEBPS, name)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with io.open(p, 'w', encoding='utf-8', newline='\n') as f:
            f.write(content)
        files.append(name)

    wf('text/cip.xhtml', build_cip(front.get('cip', [])))
    wf('text/ai.xhtml', build_ai(front.get('ai', [])))
    wf('text/guide.xhtml', build_guide(front.get('guide', [])))
    wf('text/notes.xhtml', build_notes(front.get('notes', [])))
    wf('text/toc.xhtml', build_toc())
    wf('text/chron.xhtml', build_chron())
    for gi, (gname, lo, hi) in enumerate(GROUPS, 1):
        gitems = [it for it in items if it['grp'] == gname.replace(' ', '') and it['no'] in texts]
        wf('text/g%02d.xhtml' % gi, build_group(gi, gname, gitems))
    wf('text/stories.xhtml', build_stories())
    wf('text/idxno.xhtml', build_idxno())
    wf('text/idxen.xhtml', build_idxen())
    wf('text/refs.xhtml', build_refs())

    # 封面页
    wf('cover.xhtml', build_cover())
    with io.open(os.path.join(OEBPS, 'styles.css'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(CSS)
    files.append('styles.css')

    groups_nav = '\n'.join('<li><a href="text/g%02d.xhtml">%s</a></li>' % (i + 1, esc(g[0]))
                           for i, g in enumerate(GROUPS))
    with io.open(os.path.join(OEBPS, 'nav.xhtml'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(NAV % {'lang': LANG, 'groups': groups_nav})
    files.append('nav.xhtml')

    # toc.ncx（兼容旧阅读器）
    seq = [('cover.xhtml', '封面'), ('text/guide.xhtml', '导读'), ('text/notes.xhtml', '编例'),
           ('text/chron.xhtml', '总年表')]
    seq += [('text/g%02d.xhtml' % (i + 1), g[0]) for i, g in enumerate(GROUPS)]
    seq += [('text/stories.xhtml', '趣味历史小故事'), ('text/idxno.xhtml', '条目索引'),
            ('text/idxen.xhtml', '西文索引'), ('text/refs.xhtml', '参考文献'),
            ('text/ai.xhtml', 'AI 生成声明'), ('text/cip.xhtml', '版权信息')]
    points = ['<navPoint id="np%d" playOrder="%d"><navLabel><text>%s</text></navLabel>'
              '<content src="%s"/></navPoint>' % (i, i, esc(t), href)
              for i, (href, t) in enumerate(seq, 1)]
    ncx = ('<?xml version="1.0" encoding="utf-8"?>\n'
           '<ncx xmlns="http://www.daisy.org/z3986/2005/ncx/" version="2005-1" xml:lang="%s">\n'
           '<head><meta name="dtb:uid" content="%s"/><meta name="dtb:depth" content="1"/>'
           '<meta name="dtb:totalPageCount" content="0"/><meta name="dtb:maxPageNumber" content="0"/></head>\n'
           '<docTitle><text>%s</text></docTitle>\n<navMap>\n%s\n</navMap>\n</ncx>\n') % (
        LANG, UID, esc(TITLE), '\n'.join(points))
    with io.open(os.path.join(OEBPS, 'toc.ncx'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(ncx)
    files.append('toc.ncx')

    # OPF
    imgs = sorted(os.listdir(IMGD))
    manifest = ['<item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>',
                '<item id="ncx" href="toc.ncx" media-type="application/x-dtbncx+xml"/>',
                '<item id="css" href="styles.css" media-type="text/css"/>',
                '<item id="cover-img" href="images/cover.jpg" media-type="image/jpeg" properties="cover-image"/>']
    spine = ['<itemref idref="coverpage"/>']
    for i, f in enumerate(sorted(files), 1):
        if f.endswith('.xhtml') and f not in ('nav.xhtml',):
            fid = 'coverpage' if f == 'cover.xhtml' else 'x%d' % i
            manifest.append('<item id="%s" href="%s" media-type="application/xhtml+xml"/>' % (fid, f))
            if f != 'cover.xhtml':
                spine.append('<itemref idref="%s"/>' % fid)
    for j, im in enumerate(imgs, 1):
        if im == 'cover.jpg':
            continue
        manifest.append('<item id="i%d" href="images/%s" media-type="image/jpeg"/>' % (j, im))
    opf = ('<?xml version="1.0" encoding="utf-8"?>\n'
           '<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="bookid" '
           'xml:lang="%s">\n<metadata xmlns:dc="http://purl.org/dc/elements/1.1/">\n'
           '<dc:identifier id="bookid">%s</dc:identifier>\n'
           '<dc:title>%s</dc:title>\n<dc:creator>%s</dc:creator>\n<dc:language>%s</dc:language>\n'
           '<dc:description>绘画史教学图册。847 幅图版均为生成式人工智能（Stable Diffusion XL 族，24 步，'
           '1216×832）按提示词生成的示意图，非原作复制。</dc:description>\n'
           '<dc:subject>画风</dc:subject><dc:subject>绘画史</dc:subject><dc:subject>AI 生成图像</dc:subject>'
           '<dc:subject>提示词</dc:subject>\n'
           '<meta property="dcterms:modified">%s</meta>\n'
           '<meta name="cover" content="cover-img"/>\n'
           '<meta name="ai-generated" content="images: Stable Diffusion XL family; steps 24; 1216x832"/>\n'
           '</metadata>\n<manifest>\n%s\n</manifest>\n<spine toc="ncx">\n%s\n</spine>\n</package>\n') % (
        LANG, UID, esc(TITLE), esc(AUTHOR), LANG, '2026-12-20T12:00:00Z',
        '\n'.join(manifest), '\n'.join(spine))
    with io.open(os.path.join(OEBPS, 'content.opf'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(opf)

    with io.open(os.path.join(BUILD, 'META-INF', 'container.xml'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('<?xml version="1.0" encoding="utf-8"?>\n<container version="1.0" '
                'xmlns="urn:oasis:names:tc:opendocument:xmlns:container">\n'
                '<rootfiles>\n<rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/>\n'
                '</rootfiles>\n</container>\n')

    # 打包
    if os.path.exists(OUT):
        os.remove(OUT)
    z = zipfile.ZipFile(OUT, 'w')
    z.writestr('mimetype', 'application/epub+zip', compress_type=zipfile.ZIP_STORED)
    for root, dirs, fs in os.walk(BUILD):
        for f in sorted(fs):
            p = os.path.join(root, f)
            rel = os.path.relpath(p, BUILD).replace('\\', '/')
            if rel == 'mimetype':
                continue
            z.write(p, rel, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    z.close()
    print('done', OUT, '%.1f MB' % (os.path.getsize(OUT) / 1048576))


if __name__ == '__main__':
    main()



