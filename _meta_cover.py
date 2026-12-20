# -*- coding: utf-8 -*-
"""补文档元数据（隐式 AI 标识）并导出电子书封面。"""
import os
import shutil

import pymupdf
from docx import Document

HERE = os.path.dirname(os.path.abspath(__file__))
DOCX = os.environ.get('BOOK_DOCX') or os.path.join(HERE, '画册_画风图鉴_编年体.docx')
PDF = os.environ.get('BOOK_PDF') or os.path.join(HERE, '画册_画风图鉴_编年体.pdf')

TITLE = '画风图鉴：847 种画风的编年体教学与生图参考'
AUTHOR = '本书编写组'
SUBJECT = ('绘画史教学图册。全书 847 幅图版均为生成式人工智能（Stable Diffusion XL 族，24 步，1216×832）'
           '按提示词生成的示意图，非原作复制；依《人工智能生成合成内容标识办法》作显式与隐式标识。')
KEYWORDS = '画风;绘画史;艺术流派;AI生成图像;Stable Diffusion XL;提示词;教学参考'

# 1 docx 核心属性
doc = Document(DOCX)
cp = doc.core_properties
cp.title = TITLE
cp.author = AUTHOR
cp.subject = SUBJECT
cp.keywords = KEYWORDS
cp.comments = SUBJECT
cp.category = '教学参考 / AI 生成图像'
doc.save(DOCX)
print('docx 属性已写入')

# 2 PDF 元数据
d = pymupdf.open(PDF)
d.set_metadata({
    'title': TITLE,
    'author': AUTHOR,
    'subject': SUBJECT,
    'keywords': KEYWORDS,
    'creator': AUTHOR,
    'producer': 'python-docx / WPS 文字 / PyMuPDF',
})
tmp = PDF + '.tmp'
d.save(tmp, garbage=3, deflate=True)
d.close()
shutil.move(tmp, PDF)
d = pymupdf.open(PDF)
print('pdf', d.page_count, 'toc', len(d.get_toc()), 'links', sum(len(p.get_links()) for p in d))
print({k: v for k, v in d.metadata.items() if v})

# 3 封面图
d[0].get_pixmap(dpi=200).save(os.path.join(HERE, '封面_电子书_200dpi.png'))
print('封面已导出', end=' ')
print(pymupdf.open(os.path.join(HERE, '封面_电子书_200dpi.png')))
