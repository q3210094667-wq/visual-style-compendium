# -*- coding: utf-8 -*-
"""画册·编年体图文版（单册）排版：封面／编例／目录／总年表／组扉页／条目图版。

用法：
  python 排图文版.py            # 出 docx（目录页码读 页码.json，缺则标 —）
输出：画册_画风图鉴_编年体.docx
"""
import glob, importlib.util, io, json, os, re

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

HERE = os.path.dirname(os.path.abspath(__file__))
IMG = os.environ.get('BOOK_IMG') or os.path.join(HERE, 'plates')
OUT = os.environ.get('BOOK_OUT') or os.path.join(HERE, '画册_画风图鉴_编年体.docx')
PAGEMAP = os.path.join(HERE, '页码.json')

WINE = RGBColor(0x6D, 0x28, 0x2A)
INK = RGBColor(0x1E, 0x1E, 0x1E)
GREY = RGBColor(0x55, 0x55, 0x55)
LGREY = RGBColor(0x8A, 0x8A, 0x8A)
RULE = 'C6B4B4'

GROUPS = [
    ('史前与古代', 1, 33), ('中世纪至18世纪欧洲', 34, 63), ('19 世纪', 64, 103),
    ('现代主义 1900–1945', 104, 157), ('战后 1945–1980', 158, 217), ('当代 1980 至今', 218, 271),
    ('中国', 272, 333), ('日本', 334, 378), ('亚洲其他、中东、非洲、拉美、大洋洲', 379, 427),
    ('动画与漫画', 428, 485), ('三维与游戏', 486, 529), ('设计与印刷', 530, 599),
    ('摄影', 600, 650), ('电影', 651, 691), ('网络美学与亚文化', 692, 763),
    ('手绘媒材与工艺', 764, 817), ('实验与抽象', 818, 847),
]


def load_note():
    p = os.path.join(HERE, '排图鉴_画风册.py')
    try:
        spec = importlib.util.spec_from_file_location('paitu', p)
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        return {k.replace(' ', ''): v for k, v in m.GROUP_NOTE.items()}
    except Exception as e:
        print('note load failed:', e)
        return {}


def load_items():
    """条目清单：序号／组／中英名。"""
    rows = []
    with io.open(os.path.join(HERE, '_条目清单.tsv'), encoding='utf-8') as f:
        for line in f:
            if not line.strip():
                continue
            a = line.rstrip('\n').split('\t')
            rows.append(dict(no=a[0], grp=a[1].replace(' ', ''), cn=a[2], en=a[3]))
    return rows


FIELDS = ('no grp cn en ay ae by be cy ce origin craft story history prompt base carrier see').split()


def load_texts():
    texts = {}
    for p in sorted(glob.glob(os.path.join(HERE, '释文_*.tsv'))):
        with io.open(p, encoding='utf-8') as f:
            for line in f:
                if not line.strip():
                    continue
                a = line.rstrip('\n').split('\t')
                if len(a) < 18:
                    print('字段不足，跳过', a[0], len(a))
                    continue
                texts[a[0]] = dict(zip(FIELDS, a))
    return texts


def imgpath(no, cn):
    p = os.path.join(IMG, '%s.jpg' % no)
    if os.path.exists(p):
        return p
    q = os.path.join(IMG, '%s_%s.png' % (no, re.sub(r'[\\/:]', '_', cn)))
    if os.path.exists(q):
        return q
    return os.path.join(HERE, '画风成图', '%s_%s.png' % (no, re.sub(r'[\\/:]', '_', cn)))


def set_font(run, name='思源宋体 CN', size=9, bold=False, color=None):
    run.font.name = name
    run.font.size = Pt(size)
    run.font.bold = bold
    if color is not None:
        run.font.color.rgb = color
    run._element.rPr.rFonts.set(qn('w:eastAsia'), name)


def no_borders(tbl):
    tblPr = tbl._tbl.tblPr
    b = OxmlElement('w:tblBorders')
    for edge in ('top', 'left', 'bottom', 'right', 'insideH', 'insideV'):
        el = OxmlElement('w:%s' % edge)
        el.set(qn('w:val'), 'none')
        b.append(el)
    tblPr.append(b)


def fixed(tbl, widths):
    tbl.autofit = False
    tblPr = tbl._tbl.tblPr
    lay = OxmlElement('w:tblLayout')
    lay.set(qn('w:type'), 'fixed')
    tblPr.append(lay)
    tw = OxmlElement('w:tblW')
    tw.set(qn('w:type'), 'dxa')
    tw.set(qn('w:w'), str(sum(int(w.twips) for w in widths)))
    tblPr.append(tw)
    mar = OxmlElement('w:tblCellMar')
    for side in ('left', 'right'):
        el = OxmlElement('w:%s' % side)
        el.set(qn('w:w'), '0')
        el.set(qn('w:type'), 'dxa')
        mar.append(el)
    tblPr.append(mar)
    for gc, w in zip(tbl._tbl.tblGrid.findall(qn('w:gridCol')), widths):
        gc.set(qn('w:w'), str(int(w.twips)))
    for row in tbl.rows:
        for c, w in zip(row.cells, widths):
            c.width = w


def left_bar(p, color=RULE):
    pPr = p._p.get_or_add_pPr()
    b = OxmlElement('w:pBdr')
    el = OxmlElement('w:left')
    el.set(qn('w:val'), 'single')
    el.set(qn('w:sz'), '6')
    el.set(qn('w:space'), '6')
    el.set(qn('w:color'), color)
    b.append(el)
    pPr.append(b)


_BM = [9000]


def bm_id():
    _BM[0] += 1
    return str(_BM[0])


def bookmark(p, name):
    """在段落内加书签（Word 内部跳转的锚点）。"""
    i = bm_id()
    s = OxmlElement('w:bookmarkStart')
    s.set(qn('w:id'), i)
    s.set(qn('w:name'), name)
    e = OxmlElement('w:bookmarkEnd')
    e.set(qn('w:id'), i)
    p._p.insert(1 if p._p.pPr is not None else 0, s)
    p._p.append(e)


def _run(text, font='思源宋体 CN', size=9, bold=False, color=INK):
    r = OxmlElement('w:r')
    rPr = OxmlElement('w:rPr')
    rf = OxmlElement('w:rFonts')
    rf.set(qn('w:ascii'), font)
    rf.set(qn('w:hAnsi'), font)
    rf.set(qn('w:eastAsia'), font)
    rPr.append(rf)
    if bold:
        rPr.append(OxmlElement('w:b'))
    c = OxmlElement('w:color')
    c.set(qn('w:val'), str(color))
    rPr.append(c)
    s = OxmlElement('w:sz')
    s.set(qn('w:val'), str(int(round(size * 2))))
    rPr.append(s)
    sc = OxmlElement('w:szCs')
    sc.set(qn('w:val'), str(int(round(size * 2))))
    rPr.append(sc)
    r.append(rPr)
    if text is None:
        r.append(OxmlElement('w:tab'))
    elif text:
        t = OxmlElement('w:t')
        t.text = text
        t.set(qn('xml:space'), 'preserve')
        r.append(t)
    return r


def elink(p, url, runs):
    """把 run 包进外部超链接（PDF／EPUB 中可点击打开）。"""
    from docx.opc.constants import RELATIONSHIP_TYPE as RT
    hl = OxmlElement('w:hyperlink')
    rid = p.part.relate_to(url, RT.HYPERLINK, is_external=True)
    hl.set(qn('r:id'), rid)
    hl.set(qn('w:history'), '1')
    for item in runs:
        hl.append(_run(*item))
    p._p.append(hl)


def link(p, anchor, runs):
    """把一个或多个 run 包进内部超链接，anchor 指向书签名。"""
    hl = OxmlElement('w:hyperlink')
    hl.set(qn('w:anchor'), anchor)
    hl.set(qn('w:history'), '1')
    for item in runs:
        hl.append(_run(*item))
    p._p.append(hl)


def dots(p, pos=9250):
    pPr = p._p.get_or_add_pPr()
    tabs = OxmlElement('w:tabs')
    tab = OxmlElement('w:tab')
    tab.set(qn('w:val'), 'right')
    tab.set(qn('w:leader'), 'dot')
    tab.set(qn('w:pos'), str(pos))
    tabs.append(tab)
    pPr.append(tabs)
    # 段落标记字体决定制表位前导点的字形；w:rPr 必须是 pPr 的最后一个子元素，否则 Word 忽略
    mrPr = pPr.find(qn('w:rPr'))
    if mrPr is not None:
        pPr.remove(mrPr)
    mrPr = OxmlElement('w:rPr')
    rf = OxmlElement('w:rFonts')
    for a in ('w:ascii', 'w:hAnsi', 'w:eastAsia', 'w:cs'):
        rf.set(qn(a), '思源宋体 CN')
    mrPr.append(rf)
    pPr.append(mrPr)



def para(doc, text='', name='思源宋体 CN', size=10, bold=False, color=INK, align=WD_ALIGN_PARAGRAPH.JUSTIFY,
         before=0, after=4, line=1.5, indent=0.0):
    p = doc.add_paragraph()
    p.alignment = align
    p.paragraph_format.space_before = Pt(before)
    p.paragraph_format.space_after = Pt(after)
    p.paragraph_format.line_spacing = Pt(size * 1.14 * line)
    if indent:
        p.paragraph_format.first_line_indent = Cm(indent)
    if text:
        set_font(p.add_run(text), name, size, bold, color)
    return p


def entry(doc, it, tx, first=False, newpage=False):
    ph = doc.add_paragraph()
    ph.paragraph_format.space_before = Pt(0 if first else 10)
    ph.paragraph_format.space_after = Pt(3)
    ph.paragraph_format.keep_with_next = True
    ph.paragraph_format.line_spacing = Pt(17)
    if newpage:
        ph.paragraph_format.page_break_before = True
    if not first:
        pPr = ph._p.get_or_add_pPr()
        b = OxmlElement('w:pBdr')
        top = OxmlElement('w:top')
        top.set(qn('w:val'), 'single')
        top.set(qn('w:sz'), '4')
        top.set(qn('w:space'), '6')
        top.set(qn('w:color'), RULE)
        b.append(top)
        pPr.append(b)
    set_font(ph.add_run(it['no'] + '　'), '思源宋体 CN', 8.5, False, LGREY)
    set_font(ph.add_run(it['cn']), '思源黑体 CN', 13, True, WINE)
    set_font(ph.add_run('　' + it['en']), '霞鹜文楷 CN', 8, False, GREY)
    bookmark(ph, 'e' + it['no'])

    tbl = doc.add_table(rows=1, cols=2)
    tbl.alignment = WD_TABLE_ALIGNMENT.LEFT
    fixed(tbl, [Cm(6.4), Cm(10.6)])
    no_borders(tbl)
    tbl.rows[0]._tr.get_or_add_trPr().append(OxmlElement('w:cantSplit'))

    lc, rc = tbl.cell(0, 0), tbl.cell(0, 1)
    p = lc.paragraphs[0]
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(2)
    src = imgpath(it['no'], it['cn'])
    if os.path.exists(src):
        p.add_run().add_picture(src, width=Cm(5.9))
    cap = lc.add_paragraph()
    cap.paragraph_format.space_after = Pt(0)
    cap.paragraph_format.line_spacing = Pt(9.6)
    set_font(cap.add_run('AI 生成示意图 · %s · 24 步 · 1216×832' % tx['base']), '思源宋体 CN', 6.5, False, LGREY)

    for k, (yr, ev) in enumerate(((tx['ay'], tx['ae']), (tx['by'], tx['be']), (tx['cy'], tx['ce']))):
        pa = rc.paragraphs[0] if k == 0 else rc.add_paragraph()
        pa.paragraph_format.space_before = Pt(2 if k == 0 else 0)
        pa.paragraph_format.space_after = Pt(0)
        pa.paragraph_format.left_indent = Cm(0.05)
        pa.paragraph_format.line_spacing = Pt(10.6)
        left_bar(pa)
        set_font(pa.add_run(' ' + yr + '　'), '思源黑体 CN', 8, True, WINE)
        set_font(pa.add_run(ev), '思源宋体 CN', 7.5, False, GREY)

    for tag, key in (('起源　', 'origin'), ('技法　', 'craft'), ('故事　', 'story'), ('历史　', 'history')):
        p = rc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.space_before = Pt(3)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = Pt(8.1 * 1.12 * 1.24)
        set_font(p.add_run(tag), '思源黑体 CN', 8.1, True, WINE)
        set_font(p.add_run(tx[key]), '思源宋体 CN', 8.1, False, INK)

    pp = rc.add_paragraph()
    pp.paragraph_format.space_before = Pt(5)
    pp.paragraph_format.space_after = Pt(0)
    pp.paragraph_format.line_spacing = Pt(11.2)
    set_font(pp.add_run('画风提示词　'), '思源黑体 CN', 8.4, True, WINE)
    set_font(pp.add_run('（%s · %s）' % (tx['base'], tx['carrier'])), '思源宋体 CN', 7.0, False, GREY)
    pq = rc.add_paragraph()
    pq.paragraph_format.space_before = Pt(1)
    pq.paragraph_format.space_after = Pt(0)
    pq.paragraph_format.line_spacing = Pt(7.5 * 1.14 * 1.12)
    pq.paragraph_format.left_indent = Cm(0.1)
    set_font(pq.add_run(tx['prompt']), 'Noto Serif', 7.5, False, RGBColor(0x33, 0x33, 0x33))

    ps = rc.add_paragraph()
    ps.paragraph_format.space_before = Pt(4)
    ps.paragraph_format.space_after = Pt(0)
    ps.paragraph_format.line_spacing = Pt(10.4)
    set_font(ps.add_run('参见　'), '思源黑体 CN', 7.5, True, GREY)
    set_font(ps.add_run(tx['see']), '思源宋体 CN', 7.5, False, GREY)


def divider(doc, gname, items, note, bname=None, page_blank=False):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(30)
    p.paragraph_format.page_break_before = True
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_font(p.add_run(gname), '思源黑体 CN', 26, True, WINE)
    if bname:
        bookmark(p, bname)
    para(doc, '共 %d 条' % len(items),
         '霞鹜文楷 CN', 12, False, GREY, WD_ALIGN_PARAGRAPH.CENTER, before=6, after=16)
    if note:
        pn = doc.add_paragraph()
        pn.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        pn.paragraph_format.left_indent = Cm(1.4)
        pn.paragraph_format.right_indent = Cm(1.4)
        pn.paragraph_format.line_spacing = Pt(10 * 1.14 * 1.45)
        set_font(pn.add_run(note), '思源宋体 CN', 10, False, GREY)

    ncol = 3 if len(items) <= 33 else (4 if len(items) <= 57 else 5)
    ph = doc.add_paragraph()
    ph.paragraph_format.space_before = Pt(12)
    ph.paragraph_format.space_after = Pt(2)
    set_font(ph.add_run('本组条目'), '思源黑体 CN', 9, True, WINE)
    nt = doc.add_table(rows=0, cols=ncol)
    nt.alignment = WD_TABLE_ALIGNMENT.CENTER
    nt.autofit = False
    nr = (len(items) + ncol - 1) // ncol
    for r in range(nr):
        row = nt.add_row()
        for c in range(ncol):
            k = c * nr + r
            cell = row.cells[c]
            cell.width = Cm(16.4 / ncol)
            pc = cell.paragraphs[0]
            pc.paragraph_format.space_after = Pt(1)
            pc.paragraph_format.line_spacing = Pt(8.2 * 1.14)
            if k < len(items):
                it = items[k]
                link(pc, 'e' + it['no'],
                     [(it['no'] + ' ', '思源宋体 CN', 7.5, False, GREY),
                      (it['cn'], '思源宋体 CN', 8.5, False, INK)])

    i0, cn0 = items[0]['no'], items[0]['cn']
    wp = imgpath(i0, cn0)
    if os.path.exists(wp):
        pi = doc.add_paragraph()
        pi.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pi.paragraph_format.space_before = Pt(10)
        pi.add_run().add_picture(wp, width=Cm(8.8))
        pc = doc.add_paragraph()
        pc.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pc.paragraph_format.space_before = Pt(3)
        set_font(pc.add_run('图版样张　%s　%s' % (i0, cn0)), '霞鹜文楷 CN', 8, False, GREY)


BUCKETS = [
    ('史前　前 40000—前 10000', -50000, -10000),
    ('前 10000—前 3000　新石器与早期青铜', -10000, -3000),
    ('前 3000—前 500　古文明', -3000, -500),
    ('前 500—公元 1　古典', -500, 1),
    ('1—500　罗马晚期与佛教东传', 1, 500),
    ('500—1000　中世纪早期', 500, 1000),
    ('1000—1400　中世纪盛期与哥特', 1000, 1400),
    ('1400—1600　文艺复兴与近代早期', 1400, 1600),
    ('1600—1750　巴洛克与启蒙', 1600, 1750),
    ('1750—1800　新古典与前工业', 1750, 1800),
    ('1800—1850　浪漫主义与印刷扩张', 1800, 1850),
    ('1850—1900　写实、印象与工艺美术', 1850, 1900),
    ('1900—1945　现代主义', 1900, 1945),
    ('1945—1980　战后', 1945, 1980),
    ('1980—2000　当代与数字转向', 1980, 2000),
    ('2000 至今　网络、游戏与生成', 2000, 2100),
]


def parse_year(s):
    """把年代串折成可排序的整数年；无法解析返回 None。"""
    t = s.replace('约', '').replace('约', '').replace(' ', '')
    m = re.search(r'\d+', t)
    if not m:
        return None
    y = int(m.group(0))
    if '前' in t[:m.start() + 1]:
        y = -y
    if '世纪' in t:
        y = (y - 1) * 100 + 1 if y > 0 else -((y - 1) * 100 + 100)
    return y


STOP = {'延续', '兴盛', '鼎盛', '主流', '式微', '转向', '衰退', '转型'}


def chron_rows(items, texts):
    """取每条三节点，按年代分段。返回 [(段名, [(年, 事, 序号+名)])]。"""
    buckets = {b[0]: [] for b in BUCKETS}
    undated = []
    for it in items:
        tx = texts.get(it['no'])
        if not tx:
            continue
        for yk, ek in (('ay', 'ae'), ('by', 'be'), ('cy', 'ce')):
            ev = tx[ek].strip()
            yr = tx[yk].strip()
            if not ev or ev in STOP:
                continue
            y = parse_year(yr)
            row = (y if y is not None else 99999, yr, ev, it['no'], it['cn'])
            if y is None:
                undated.append(row)
                continue
            for name, lo, hi in BUCKETS:
                if lo <= y < hi:
                    buckets[name].append(row)
                    break
            else:
                undated.append(row)
    out = []
    for name, lo, hi in BUCKETS:
        rows = sorted(buckets[name], key=lambda r: (r[0], r[3]))
        if rows:
            out.append((name, rows))
    if undated:
        out.append(('年代未定或跨代', sorted(undated, key=lambda r: r[3])))
    return out


def full_bleed_cover(doc, path, w_cm=21.0, h_cm=29.7):
    """整页铺满：图片浮动锚定在页面左上角、衬于文字下方（需零页边距的独立节）。"""
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_before, pf.space_after = Pt(0), Pt(0)
    pf.line_spacing = 1
    run = p.add_run()
    run.add_picture(path, width=Cm(w_cm), height=Cm(h_cm))

    drawing = run._element.find(qn('w:drawing'))
    inline = drawing.find(qn('wp:inline'))
    extent = inline.find(qn('wp:extent'))
    effect = inline.find(qn('wp:effectExtent'))
    docPr = inline.find(qn('wp:docPr'))
    graphic = inline.find(qn('a:graphic'))

    anchor = OxmlElement('wp:anchor')
    for k, v in (('distT', '0'), ('distB', '0'), ('distL', '0'), ('distR', '0'),
                 ('simplePos', '0'), ('relativeHeight', '1'), ('behindDoc', '1'),
                 ('locked', '0'), ('layoutInCell', '1'), ('allowOverlap', '1')):
        anchor.set(k, v)
    sp = OxmlElement('wp:simplePos')
    sp.set('x', '0')
    sp.set('y', '0')
    anchor.append(sp)
    for tag, rel in (('wp:positionH', 'page'), ('wp:positionV', 'page')):
        node = OxmlElement(tag)
        node.set('relativeFrom', rel)
        off = OxmlElement('wp:posOffset')
        off.text = '0'
        node.append(off)
        anchor.append(node)
    anchor.append(extent)
    if effect is not None:
        anchor.append(effect)
    anchor.append(OxmlElement('wp:wrapNone'))
    anchor.append(docPr)
    anchor.append(graphic)

    drawing.remove(inline)
    drawing.append(anchor)


def chron_section(doc, items, texts):
    p = doc.add_paragraph()
    p.paragraph_format.page_break_before = True
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(6)
    set_font(p.add_run('总　年　表'), '思源黑体 CN', 22, True, WINE)
    bookmark(p, 'chron')
    para(doc, '取全书 847 条各自三节点（起源／代表遗存或首展／定名或余绪），按年代归段，段内以年排序；'
              '仅标“延续、兴盛、鼎盛、主流、式微、转向、衰退、转型”而无具体事象的节点不入表。'
              '年代原文照录，不作换算；同一事象在不同条目出现者分别列出，便于沿线回查。',
         '思源宋体 CN', 8.5, False, GREY, WD_ALIGN_PARAGRAPH.JUSTIFY, before=2, after=8, line=1.4,
         indent=0)
    for name, rows in chron_rows(items, texts):
        hp = doc.add_paragraph()
        hp.paragraph_format.space_before = Pt(13)
        hp.paragraph_format.space_after = Pt(3)
        hp.paragraph_format.keep_with_next = True
        pPr = hp._p.get_or_add_pPr()
        b = OxmlElement('w:pBdr')
        top = OxmlElement('w:top')
        top.set(qn('w:val'), 'single')
        top.set(qn('w:sz'), '4')
        top.set(qn('w:space'), '6')
        top.set(qn('w:color'), RULE)
        b.append(top)
        pPr.append(b)
        set_font(hp.add_run(name), '思源黑体 CN', 9.5, True, WINE)
        set_font(hp.add_run('　%d 条' % len(rows)), '思源宋体 CN', 7.5, False, LGREY)
        half = (len(rows) + 1) // 2
        tbl = doc.add_table(rows=0, cols=2)
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        no_borders(tbl)
        fixed(tbl, [Cm(8.2), Cm(8.2)])
        for r in range(half):
            row = tbl.add_row()
            row._tr.get_or_add_trPr().append(OxmlElement('w:cantSplit'))
            for c in range(2):
                k = c * half + r
                cell = row.cells[c]
                pc = cell.paragraphs[0]
                pc.paragraph_format.space_after = Pt(1.4)
                pc.paragraph_format.line_spacing = Pt(8.2 * 1.14 * 1.12)
                if k >= len(rows):
                    continue
                y, yr, ev, no, cn = rows[k]
                set_font(pc.add_run(yr + '　'), '思源宋体 CN', 7.0, True, WINE)
                set_font(pc.add_run(ev + '　'), '思源宋体 CN', 7.0, False, INK)
                set_font(pc.add_run('%s %s' % (no, cn)), '思源宋体 CN', 6.3, False, LGREY)


def index_table(doc, rows, cols=3, size=8, cellw=5.45, tabpos=3000):
    """rows: [(显示名, 书签, 页码)]，按列优先填三栏索引表。"""
    nr = (len(rows) + cols - 1) // cols
    tbl = doc.add_table(rows=0, cols=cols)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    no_borders(tbl)
    for r in range(nr):
        row = tbl.add_row()
        for c in range(cols):
            k = c * nr + r
            cell = row.cells[c]
            cell.width = Cm(cellw)
            pc = cell.paragraphs[0]
            pc.paragraph_format.space_after = Pt(1.2)
            pc.paragraph_format.line_spacing = Pt(8.2 * 1.14)
            if k >= len(rows):
                continue
            label, anchor, pg = rows[k]
            dots(pc, tabpos)
            link(pc, anchor, [(label, '思源宋体 CN', size, False, INK)])
            link(pc, anchor, [(None, '思源宋体 CN', size), (str(pg), '思源宋体 CN', size, False, GREY)])


def copyright_page(doc):
    """版本与版权页：开源发布信息（替代 CIP／ISBN 体例）。"""
    for _ in range(2):
        para(doc, '', after=0)
    para(doc, '版本与版权', '思源黑体 CN', 16, True, WINE, WD_ALIGN_PARAGRAPH.CENTER, after=4)
    para(doc, 'Version and Rights', '思源宋体 CN', 8.5, False, GREY, WD_ALIGN_PARAGRAPH.CENTER, after=20)
    para(doc, '画风图鉴：847 种画风的编年体教学与生图参考', '思源宋体 CN', 10.5, True, INK,
         WD_ALIGN_PARAGRAPH.CENTER, after=2)
    para(doc, '／本书编写组　编', '思源宋体 CN', 9.5, False, INK, WD_ALIGN_PARAGRAPH.CENTER, after=22)

    rows = [
        ('版　　本', 'v1.0　2026 年 12 月 20 日'),
        ('开　　本', '210 mm × 297 mm（A4，十六开）'),
        ('篇　　幅', '十七组 · 847 条 · 图版 847 幅 · 正文约 230 千字'),
        ('发布文件', 'PDF（A4 定版）／EPUB 3（流式）／docx（排版源档）'),
        ('内容许可', 'CC BY-NC-SA 4.0（署名—非商业性使用—相同方式共享）'),
        ('代码许可', 'MIT（排版、生图与校验脚本）'),
        ('图版性质', 'AI 生成示意图，非原作复制，详见生成内容声明'),
        ('引用格式', '本书编写组：《画风图鉴》v1.0，2026 年，第 __ 条。'),
        ('勘误渠道', '项目仓库 Issues：注明序号、问题类型与证据'),
    ]
    for k, v in rows:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.left_indent = Cm(2.2)
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(5)
        p.paragraph_format.line_spacing = Pt(9 * 1.14 * 1.4)
        p.paragraph_format.tab_stops.add_tab_stop(Cm(3.4), WD_TAB_ALIGNMENT.LEFT)
        set_font(p.add_run(k), '思源黑体 CN', 9, False, INK)
        set_font(p.add_run('\t' + v), '思源宋体 CN', 9, False, INK)

    para(doc, '', after=8)
    para(doc, '权利说明', '思源黑体 CN', 9, True, INK, WD_ALIGN_PARAGRAPH.LEFT, after=3)
    para(doc, '本册的文字、条目编排、年代轴、索引、总年表、提示词与封面设计，由本书编写组撰写与整理，'
              '按 CC BY-NC-SA 4.0 授权：可自由复制、转载、改编用于教学与研究，须署名、注明版本与出处、'
              '标明是否修改，并以相同许可共享；不得用于商业转售或付费课程。AI 生成图版不主张排他权利，'
              '仅就选取、编排与图注主张署名。书中提及的作品名、流派名、机构名与商标，权利归各自权利人，'
              '此处仅作说明与评论之用。',
         '思源宋体 CN', 8.6, False, INK, WD_ALIGN_PARAGRAPH.JUSTIFY, after=6, line=1.5, indent=0.6)
    para(doc, '使用限度', '思源黑体 CN', 9, True, INK, WD_ALIGN_PARAGRAPH.LEFT, after=3)
    para(doc, '年代、作者与收藏地已尽力核对，仍可能有误；图版为模型对该画风通行特征的归纳，不作断代、'
              '鉴定、估值或司法举证的依据。引用请以书末参考文献与检索入口覆核。',
         '思源宋体 CN', 8.6, False, INK, WD_ALIGN_PARAGRAPH.JUSTIFY, after=14, line=1.5, indent=0.6)
    para(doc, '本册为开源学习资料，欢迎勘误、改编与再分发。', '思源宋体 CN', 9, True, INK,
         WD_ALIGN_PARAGRAPH.CENTER, after=0)
    doc.add_page_break()


def ai_page(doc):
    """人工智能生成内容声明页。"""
    for _ in range(2):
        para(doc, '', after=0)
    para(doc, '人工智能生成内容声明', '思源黑体 CN', 16, True, WINE, WD_ALIGN_PARAGRAPH.CENTER, after=16)
    body = [
        '一、生成方式。本册 847 幅图版均由本地部署的生成式人工智能模型产出，未使用任何在世艺术家的作品图作为参考图，未做图生图迁移。所用底模为 Stable Diffusion XL 族三种：绘画史、图案与工艺用 SDXL Base 1.0，动画与漫画用 Illustrious-XL v2.0，摄影、电影与写实 CGI 用 RealVisXL V5.0；统一 24 步采样、dpmpp_2m·karras、cfg 7.0，成图 1216×832 像素。每幅图版依该条释文所附英文提示词单独生成，未经拼贴或局部改写。',
        '二、标识。每幅图版下方图注均标“AI 生成示意图”，并注底模与出图参数，属显式标识；文档与 PDF 文件的属性信息保留底模、采样步数、成图尺寸等参数，属隐式标识。二者并用，依《人工智能生成合成内容标识办法》（2025 年 9 月 1 日施行）关于显式标识与隐式标识的要求执行。847 条完整提示词另以随书文件（`提示词与参数.tsv`）全量公开，可逐条对应复现。',
        '三、性质与限度。图版为“风格示意”，用途限于教学辨认与提示词写作参考：它呈现的是模型对该画风通行特征的归纳，不是任何一件具体原作的复制，也不表示所绘人物、器物、建筑与场景真实存在。图版不得用作考古断代、文物鉴定、收藏交易或司法举证的依据。',
        '四、文字与图像的分工。画风的历史、技法与代表作信息以释文为准，释文只写可核事实；图版只承担“看上去是什么样”的直观辨认，二者不可互相替代。凡模型未能稳定呈现的特征（如汉字书法、精确纹样、特定器物形制），释文另有说明，图版不作凭证。',
        '五、权利与勘误。图版由本书编写组生成并整理，提示词文本为本册原创；书中提及的作品名、流派名、机构名与商标，权利归各自权利人，此处仅作说明与评论之用。如发现图版与释文所述风格不符，或图内出现文字、印章、商标等不应有的元素，请依版本页所载勘误渠道反馈，再版订正。',
        '六、文字的生成与校订。释文初稿由生成式模型依条目资料撰写，逐条经人工校订：年代、人名、作品名、术语按参考书目与馆藏著录复核，未能核实者标“约”“一说”或删去，不以推测充事实。文中残留的模型痕迹（如过度对仗、并列句堆叠）已在定稿时改写。文责由本书编写组承担。',
    ]
    for t in body:
        para(doc, t, '思源宋体 CN', 9.5, False, INK, WD_ALIGN_PARAGRAPH.JUSTIFY, after=8, line=1.65, indent=0.74)
    doc.add_page_break()


def refs_section(doc):
    """书末：参考文献与延伸阅读（十七组各 5–8 种）＋年表依据。"""
    spec = importlib.util.spec_from_file_location('_refs', os.path.join(HERE, '_refs.py'))
    _refs = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(_refs)
    doc.add_page_break()
    p = para(doc, '参考文献与延伸阅读', '思源黑体 CN', 18, True, WINE, WD_ALIGN_PARAGRAPH.CENTER, after=4)
    bookmark(p, 'refs')
    para(doc, '十七组各五至八种　附年表依据', '思源宋体 CN', 8.5, False, GREY, WD_ALIGN_PARAGRAPH.CENTER, after=12)
    for t in _refs.NOTE:
        para(doc, t, '思源宋体 CN', 8.8, False, INK, WD_ALIGN_PARAGRAPH.JUSTIFY, after=4, line=1.45, indent=0.6)
    para(doc, '', after=4)

    # 在线检索入口：杜撰书目不如给可查的门
    para(doc, '常用检索入口（非逐条引用，供覆核与看图）', '思源黑体 CN', 10, True, WINE,
         WD_ALIGN_PARAGRAPH.LEFT, after=3)
    ENTRIES = [
        ('大都会艺术博物馆　Heilbrunn 艺术史年表', 'https://www.metmuseum.org/toah/'),
        ('现代艺术博物馆（MoMA）馆藏', 'https://www.moma.org/collection/'),
        ('泰特美术馆（Tate）', 'https://www.tate.org.uk/art'),
        ('卢浮宫馆藏数据库', 'https://collections.louvre.fr/'),
        ('大英博物馆藏品检索', 'https://www.britishmuseum.org/collection'),
        ('东京国立博物馆', 'https://www.tnm.jp/'),
        ('故宫博物院', 'https://www.dpm.org.cn/'),
        ('中国国家博物馆', 'https://www.chnmuseum.cn/'),
        ('敦煌研究院·数字敦煌', 'https://www.e-dunhuang.com/'),
        ('盖蒂研究所艺术与建筑术语库（AAT）', 'https://www.getty.edu/research/tools/vocabularies/aat/'),
        ('Google 艺术与文化', 'https://artsandculture.google.com/'),
    ]
    for name, url in ENTRIES:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.left_indent = Cm(0.62)
        p.paragraph_format.first_line_indent = Cm(-0.62)
        p.paragraph_format.space_after = Pt(1.5)
        p.paragraph_format.line_spacing = Pt(8.2 * 1.14 * 1.3)
        set_font(p.add_run(name + '　'), '思源宋体 CN', 8.2, False, INK)
        elink(p, url, [(None, '思源宋体 CN', 8.2), (url, '思源宋体 CN', 8.2, False, GREY)])
    para(doc, '', after=6)
    for gi, (gname, lo, hi) in enumerate(GROUPS, 1):
        hp = doc.add_paragraph()
        hp.paragraph_format.space_before = Pt(9)
        hp.paragraph_format.space_after = Pt(2)
        hp.paragraph_format.keep_with_next = True
        link(hp, 'g%02d' % gi,
             [(gname, '思源黑体 CN', 10.5, True, WINE),
              ('　第 %d–%d 条' % (lo, hi), '思源宋体 CN', 8, False, GREY)])
        for k, s in enumerate(_refs.REFS.get(gname, []), 1):
            rp = doc.add_paragraph()
            rp.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            rp.paragraph_format.left_indent = Cm(0.62)
            rp.paragraph_format.first_line_indent = Cm(-0.62)
            rp.paragraph_format.space_before = Pt(0)
            rp.paragraph_format.space_after = Pt(2)
            rp.paragraph_format.line_spacing = Pt(8.2 * 1.14 * 1.3)
            set_font(rp.add_run('%d　' % k), '思源宋体 CN', 8.2, False, LGREY)
            set_font(rp.add_run(s), '思源宋体 CN', 8.6, False, INK)

    para(doc, '', after=8)
    hp = doc.add_paragraph()
    hp.paragraph_format.space_before = Pt(10)
    hp.paragraph_format.space_after = Pt(4)
    hp.paragraph_format.keep_with_next = True
    set_font(hp.add_run('年表依据'), '思源黑体 CN', 11.5, True, WINE)
    para(doc, '总年表与各条年代轴的系年，取以下工具书与年表；遇诸家不合者，从通行之说，并在条目内标“约”或“一说”。',
         '思源宋体 CN', 8.8, False, INK, WD_ALIGN_PARAGRAPH.JUSTIFY, after=5, line=1.45, indent=0.6)
    for k, s in enumerate(_refs.CHRON, 1):
        rp = doc.add_paragraph()
        rp.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        rp.paragraph_format.left_indent = Cm(0.62)
        rp.paragraph_format.first_line_indent = Cm(-0.62)
        rp.paragraph_format.space_before = Pt(0)
        rp.paragraph_format.space_after = Pt(2)
        rp.paragraph_format.line_spacing = Pt(8.2 * 1.14 * 1.3)
        set_font(rp.add_run('%d　' % k), '思源宋体 CN', 8.2, False, LGREY)
        set_font(rp.add_run(s), '思源宋体 CN', 8.6, False, INK)
    para(doc, '', after=6)
    para(doc, '以上书目只列通行版本，不作引文页码；正文叙述所据的一手材料（作品、图录、档案、馆藏著录）随条目见于年代轴与释文，不再逐一开列。',
         '思源宋体 CN', 8.4, False, GREY, WD_ALIGN_PARAGRAPH.JUSTIFY, after=0, line=1.4, indent=0.6)


def daodu_section(doc):
    """卷首导读：四种读法、图与释文的限度。"""
    spec = importlib.util.spec_from_file_location('_reader', os.path.join(HERE, '_reader.py'))
    R = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(R)
    p = para(doc, '导　读', '思源黑体 CN', 18, True, WINE, WD_ALIGN_PARAGRAPH.CENTER, after=4)
    bookmark(p, 'guide')
    para(doc, '怎样用这本书　四种读法　图与文的限度', '思源宋体 CN', 8.5, False, GREY, WD_ALIGN_PARAGRAPH.CENTER, after=14)
    for t in R.DAODU:
        para(doc, t, '思源宋体 CN', 9.6, False, INK, WD_ALIGN_PARAGRAPH.JUSTIFY, after=7, line=1.62, indent=0.74)
    doc.add_page_break()


def stories_section(doc):
    """卷末：画风背后的二十四则。"""
    spec = importlib.util.spec_from_file_location('_reader', os.path.join(HERE, '_reader.py'))
    R = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(R)
    doc.add_page_break()
    p = para(doc, '趣味历史小故事', '思源黑体 CN', 18, True, WINE, WD_ALIGN_PARAGRAPH.CENTER, after=4)
    bookmark(p, 'tales')
    para(doc, '画风背后的二十四则　不作史论，只作读图之外的闲读', '思源宋体 CN', 8.5, False, GREY,
         WD_ALIGN_PARAGRAPH.CENTER, after=12)
    para(doc, '下列二十四则，取本册条目所涉的人、物与场合，按年代先后编次。所记年代、人物与事件与对应条目释文一致；'
              '传闻性质的说法（如达达得名的“插刀入词典”）已用“据说”标出，不作定论。每则末尾注出可对读的组别，'
              '组名可点击跳转。',
         '思源宋体 CN', 9, False, INK, WD_ALIGN_PARAGRAPH.JUSTIFY, after=8, line=1.5, indent=0.7)

    n = 0
    gname_of = {i + 1: g[0] for i, g in enumerate(GROUPS)}
    for sub, items in R.STORY_GROUPS:
        hp = doc.add_paragraph()
        hp.paragraph_format.space_before = Pt(12)
        hp.paragraph_format.space_after = Pt(4)
        hp.paragraph_format.keep_with_next = True
        set_font(hp.add_run(sub), '思源黑体 CN', 11.5, True, WINE)
        for title, body, gi in items:
            n += 1
            tp = doc.add_paragraph()
            tp.paragraph_format.space_before = Pt(5)
            tp.paragraph_format.space_after = Pt(2)
            tp.paragraph_format.keep_with_next = True
            set_font(tp.add_run('%02d　' % n), '思源宋体 CN', 8.6, False, LGREY)
            set_font(tp.add_run(title), '思源黑体 CN', 10.5, True, INK)
            para(doc, body, '思源宋体 CN', 9.2, False, INK, WD_ALIGN_PARAGRAPH.JUSTIFY, after=1, line=1.55, indent=0.62)
            if gi:
                rp = doc.add_paragraph()
                rp.paragraph_format.space_before = Pt(0)
                rp.paragraph_format.space_after = Pt(4)
                rp.paragraph_format.left_indent = Cm(0.62)
                set_font(rp.add_run('参见　第 %d 组　' % gi), '思源宋体 CN', 8, False, LGREY)
                link(rp, 'g%02d' % gi, [(gname_of.get(gi, ''), '思源宋体 CN', 8, False, WINE)])
    para(doc, '', after=4)
    para(doc, '以上诸则只取与画风相关的一端，不作人物评传，也不替代专门的艺术史叙述；欲知其详，见书末参考文献。',
         '思源宋体 CN', 8.4, False, GREY, WD_ALIGN_PARAGRAPH.JUSTIFY, after=0, line=1.4, indent=0.6)


def fix_latin_runs(doc):
    """含拉丁扩展字符（Dvořák、Władysław、Klič 等）的 run 改用 Noto Serif，
    避免思源中文字族缺字导致 PDF 回退到 Arial／Times 等商业字体。"""
    import re as _re
    pat = _re.compile(r'[\u0100-\u024f]')

    def fix_para(p):
        for r in p.runs:
            t = r.text or ''
            if not pat.search(t):
                continue
            rPr = r._r.get_or_add_rPr()
            rf = rPr.find(qn('w:rFonts'))
            if rf is None:
                rf = OxmlElement('w:rFonts')
                rPr.insert(0, rf)
            rf.set(qn('w:ascii'), 'Noto Serif')
            rf.set(qn('w:hAnsi'), 'Noto Serif')

    for p in doc.paragraphs:
        fix_para(p)
    for t in doc.tables:
        for row in t.rows:
            for c in row.cells:
                for p in c.paragraphs:
                    fix_para(p)


def main():
    items = load_items()
    texts = load_texts()
    notes = load_note()
    pm, emap, imap = {}, {}, {}
    if os.path.exists(PAGEMAP):
        raw = json.load(open(PAGEMAP, encoding='utf-8'))
        if 'groups' in raw:
            pm = raw.get('groups', {})
            emap = raw.get('entries', {})
            imap = raw.get('index', {})
        else:
            pm = raw

    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21), Cm(29.7)
    sec.top_margin = sec.bottom_margin = Cm(0)
    sec.left_margin = sec.right_margin = Cm(0)
    sec.header_distance = Cm(0)
    sec.footer_distance = Cm(0)
    sec.different_first_page_header_footer = True
    st = doc.styles['Normal']
    st.font.name = '思源宋体 CN'
    st.font.size = Pt(9)
    st.element.rPr.rFonts.set(qn('w:eastAsia'), '思源宋体 CN')

    hp = sec.header.paragraphs[0]
    hp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_font(hp.add_run('画风图鉴 · 编年体教学与生图参考'), '思源宋体 CN', 8, False, LGREY)
    fp = sec.footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = fp.add_run()
    fld = OxmlElement('w:fldSimple')
    fld.set(qn('w:instr'), 'PAGE')
    r._element.addnext(fld)
    set_font(r, '思源宋体 CN', 8, False, LGREY)

    done = [it for it in items if it['no'] in texts]
    done_groups = {it['grp'] for it in done}

    # 封面：整页全幅图（独立节、零页边距、不排文字、不带页眉页码）
    full_bleed_cover(doc, os.environ.get('BOOK_COVER') or os.path.join(HERE, 'cover', '封面_终版_A4.jpg'))

    # 正文节：恢复 A4 版心与页眉页码
    body = doc.add_section(WD_SECTION.NEW_PAGE)
    body.page_width, body.page_height = Cm(21), Cm(29.7)
    body.top_margin, body.bottom_margin = Cm(1.9), Cm(1.8)
    body.left_margin, body.right_margin = Cm(2.0), Cm(2.0)
    body.different_first_page_header_footer = False
    body.header.is_linked_to_previous = False
    body.footer.is_linked_to_previous = False
    hp = body.header.paragraphs[0]
    hp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_font(hp.add_run('画风图鉴 · 编年体教学与生图参考'), '思源宋体 CN', 8, False, LGREY)
    fp = body.footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = fp.add_run()
    fld = OxmlElement('w:fldSimple')
    fld.set(qn('w:instr'), 'PAGE')
    r._element.addnext(fld)
    set_font(r, '思源宋体 CN', 8, False, LGREY)

    # 版权页、AI 生成声明页
    copyright_page(doc)
    ai_page(doc)

    # 导读
    daodu_section(doc)

    # 编例
    para(doc, '编　例', '思源黑体 CN', 18, True, WINE, WD_ALIGN_PARAGRAPH.CENTER, after=14)
    notes_list = [
        '一、本册收《画风与动作全集》画风部分全部 847 条，按原书十七组编排，条目序号与原书一致，便于对读。',
        '二、全书不按年份切页，而按画风流变的先后排列：史前、古代、中世纪、19 世纪、现代主义、战后、当代、中国、日本、亚洲其他、动画漫画、三维游戏、设计印刷、摄影、电影、网络亚文化、手绘媒材、实验抽象。单条内部再按年代展开。',
        '三、每条一图，条目上方依次为序号、中文名、英文名；图右为年代轴与四段释文。年代轴取三节点——起源、代表遗存或首展、定名或余绪，左侧竖线相连，供快速定位。',
        '四、释文分四段：起源（时间、地域、得名与技术条件）、技法（材料、笔触、色域、载体）、故事（人物、代表作、转折事件）、历史（流变、影响、今日位置）。只写可核事实，年代不确定处标“约”或“一说”。',
        '五、每条末尾给出画风提示词，供 AI 生图直接取用。结构为风格短语、典型母题、材料笔触、光线色域与时代限定；括注底模与载体类型，与本册成图参数一致。',
        '六、图版均为本地模型生成：绘画史、图案与工艺用 SDXL Base，动画漫画用 Illustrious-XL，摄影、电影与写实 CGI 用 RealVisXL；统一 24 步、dpmpp_2m·karras、cfg 7.0、1216×832。',
        '七、负面词分三组，随底模取用——通用：blurry, low quality, watermark, text, deformed；绘画类：photo, photorealistic, 3d render, line drawing, blueprint, blank page；摄影类：illustration, painting, cartoon, oversaturated。',
        '八、图版用于教学辨识与生图参考，不作艺术原作复制；同一画派在不同地域、年代的实际面貌差异，请以原书条目释文与专门研究为准。',
        '九、全书十七组一次排定：封面、编例、目录、十七篇组扉页与图版依序连贯。组扉页前置该组说明、条目一览与图版样张，组内条目按序号每面两条。',
        '十、释文详略依材料而定。前八组（史前至日本）传世作品与文献较完整，逐条详释；第九组以后多属近现代行业门类、地域流派与网络风格，可核材料零散，取条目式简释，只列时间、地域、材料与可查事件，不作推演。',
        '十一、目录之后为总年表：取每条三节点按年代归段，段内以年排序，供跨组对照；无具体事象的“延续、兴盛”类节点不入表。目录、组扉页条目表与书末两套索引（按序号、按英文名）均设为可点击跳转，指向具体图版；PDF 另附两级书签大纲，可逐组逐条翻检。',
        '十二、书目与版本：书末另附参考文献与延伸阅读，按十七组各举五至八种通行著作，并单列总年表的系年依据与常用在线检索入口；正文不逐句加注，凡年代、作者、收藏地均可于所列书目覆核。版本页与人工智能生成内容声明页置于封面之后，图版图注统一标“AI 生成示意图”。',
        '十三、卷首导读讲四种读法（按流变、按年表、按图找词、按索引）与图版限度；图版之后、索引之前附“画风背后的二十四则”，取条目所涉人物与场合，作闲读，不作史论。故事与释文同源，年代、人物不一致处，以释文为准。',
        '十四、本册以开源学习资料形式发布：文字与编排按 CC BY-NC-SA 4.0 授权，排版与生图脚本按 MIT 授权；847 条提示词、底模分工、采样参数与负面词另以随书文件公开，供复现、教学改编与二次开发。条目一律以描述性名称立目，凡涉及在世人物或工作室者（如第 360、361、490、676、678、679 条），释文记其源流与代表作品，条目不以其姓名命名。',
    ]
    for t in notes_list:
        para(doc, t, '思源宋体 CN', 9.5, False, INK, WD_ALIGN_PARAGRAPH.JUSTIFY, after=5, line=1.42, indent=0.74)
    doc.add_page_break()

    # 目录（点击组名或页码即跳至该组扉页）
    para(doc, '目　录', '思源黑体 CN', 18, True, WINE, WD_ALIGN_PARAGRAPH.CENTER, after=6)
    para(doc, '组名与页码均可点击跳转', '思源宋体 CN', 8.5, False, GREY, WD_ALIGN_PARAGRAPH.CENTER, after=12)

    def trow(label, anchor, extra='', page=None):
        tp = doc.add_paragraph()
        tp.paragraph_format.space_before = Pt(6)
        tp.paragraph_format.space_after = Pt(6)
        tp.paragraph_format.line_spacing = Pt(10.5 * 1.14 * 1.2)
        dots(tp)
        runs = [(label, '思源黑体 CN', 10.5, False, INK)]
        if extra:
            runs.append((extra, '思源宋体 CN', 9, False, GREY))
        runs.append((None, '思源宋体 CN', 9))
        runs.append((str(page if page is not None else imap.get(anchor, '—')), '思源宋体 CN', 10.5, True, INK))
        link(tp, anchor, runs)

    trow('导读（怎样用这本书）', 'guide')
    for gi, (gname, lo, hi) in enumerate(GROUPS, 1):
        tp = doc.add_paragraph()
        tp.paragraph_format.space_before = Pt(6)
        tp.paragraph_format.space_after = Pt(6)
        tp.paragraph_format.line_spacing = Pt(10.5 * 1.14 * 1.2)
        dots(tp)
        pg = pm.get(gname, '—')
        link(tp, 'g%02d' % gi,
             [(gname, '思源黑体 CN', 10.5, False, INK),
              ('　%d 条' % (hi - lo + 1), '思源宋体 CN', 9, False, GREY),
              (None, '思源宋体 CN', 9),
              (str(pg), '思源宋体 CN', 10.5, True, INK)])
    for label, anchor in (('总年表（全景对照）', 'chron'),
                          ('趣味历史小故事（二十四则）', 'tales'),
                          ('条目索引（按序号）', 'idx1'), ('西文索引（按英文名）', 'idx2'),
                          ('参考文献与延伸阅读', 'refs')):
        trow(label, anchor)
    para(doc, '', after=18)
    para(doc, '注：页码为组扉页、总年表、故事、索引与参考文献首页所在页；条目索引另给每条页码。', '思源宋体 CN', 8.5, False, GREY,
         WD_ALIGN_PARAGRAPH.CENTER, after=0, line=1.2)
    doc.add_page_break()

    # 正文：按组
    chron_section(doc, items, texts)

    for gi, (gname, lo, hi) in enumerate(GROUPS, 1):
        gkey = gname.replace(' ', '')
        gitems = [it for it in items if it['grp'] == gkey and it['no'] in texts]
        if not gitems:
            continue
        divider(doc, gname, gitems, notes.get(gkey, ''), bname='g%02d' % gi)
        doc.add_page_break()
        for k, it in enumerate(gitems):
            entry(doc, it, texts[it['no']], first=(k == 0))

    # 趣味历史小故事
    stories_section(doc)

    # 条目索引：按序号
    doc.add_page_break()
    p = para(doc, '条目索引', '思源黑体 CN', 18, True, WINE, WD_ALIGN_PARAGRAPH.CENTER, after=4)
    bookmark(p, 'idx1')
    para(doc, '按序号排列　名称可点击　右为条目所在页', '思源宋体 CN', 8.5, False, GREY,
         WD_ALIGN_PARAGRAPH.CENTER, after=10)
    rows = [(it['no'] + ' ' + it['cn'], 'e' + it['no'], emap.get(it['no'], '—'))
            for it in items if it['no'] in texts]
    index_table(doc, rows)

    # 西文索引：按英文名首字母
    doc.add_page_break()
    p = para(doc, '西文索引', '思源黑体 CN', 18, True, WINE, WD_ALIGN_PARAGRAPH.CENTER, after=4)
    bookmark(p, 'idx2')
    para(doc, '按英文名排列　名称可点击　右为条目所在页', '思源宋体 CN', 8.5, False, GREY,
         WD_ALIGN_PARAGRAPH.CENTER, after=10)
    erows = sorted(((texts[it['no']]['en'], it['no']) for it in items if it['no'] in texts),
                   key=lambda x: x[0].lower())
    index_table(doc, [(en + ' ' + texts[no]['cn'], 'e' + no, emap.get(no, '—')) for en, no in erows],
                size=7.4, tabpos=2900)

    # 参考文献与延伸阅读
    refs_section(doc)

    fix_latin_runs(doc)
    doc.save(OUT)
    print('done', OUT, '%.1f MB' % (os.path.getsize(OUT) / 1048576), '条数', len(done))


if __name__ == '__main__':
    main()




