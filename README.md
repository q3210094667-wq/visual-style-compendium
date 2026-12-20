# 画风图鉴 · A Compendium of Visual Styles

**847 种画风，每条一图、四段释文、一条英文提示词；按画风流变编为十七组。**

[English](README.en.md) · [版本记录](CHANGELOG.md) · [引用](CITATION.cff) · [勘误](勘误模板.md)

[![License: CC BY-NC-SA 4.0](https://img.shields.io/badge/content-CC%20BY--NC--SA%204.0-6D282A)](LICENSE.md)
[![License: MIT](https://img.shields.io/badge/code-MIT-1E1E1E)](LICENSE.md)
[![Release](https://img.shields.io/badge/release-v1.0-6D282A)](../../releases)

---

## 这本书是什么

《画风图鉴》是一部面向**美术史教学**与**AI 生图风格参考**的画风编年体图册。全书以「画风」而非年份为单元排序：从旧石器洞穴壁画到 2020 年代的生成式视觉，十七组各自成章，组内条目按年代先后排列。

每条给出：

- **年代轴** 三个节点（起、盛、变），一行一事；
- **释文四段** 起源（它从哪来）、技法（怎么画）、故事（谁在什么时候把它定名）、历史（它留下了什么）；
- **图版一幅** 按该条提示词生成的示意图，图注标明底模、步数、成图尺寸；
- **画风提示词** 可直接复用的英文提示词，附底模与载体；
- **参见** 二至三条横向关联。

书末另有：二十四则画风背后的故事、总年表（跨组全景对照）、画风名索引、年代—地域索引、参考文献与延伸阅读（十七组各五至八种，另附十一个可核馆藏入口）。

## 成品与下载

| Release 附件 | 说明 | 体积 |
| --- | --- | --- |
| `vsc-v1.0-A4.pdf` | A4 定版，380 页，870 条书签、4,346 条内部链接 | 86 MB |
| `vsc-v1.0-A4-lite.pdf` | 同版式轻量版（图版 420 px），页码与书签一致 | 31 MB |
| `vsc-v1.0.epub` | EPUB 3 流式，847 图内嵌，适配手机与阅读器 | 39 MB |
| `vsc-v1.0-source.docx` | 排版源档（Word，可继续编辑） | 92 MB |
| `vsc-v1.0-source-lite.docx` | 轻量源档 | 24 MB |
| `vsc-v1.0-plates-1216x832.zip` | 847 幅图版原图（1216 × 832 PNG） | 1.38 GB |

以上二进制均以 **Release 附件**发布，不放在 Git 历史里——克隆仓库只需拿到源码与排版底图。

## 仓库结构

```
├─ 释文_01..11.tsv          条目数据源（18 字段，UTF-8；第 6、10 组另拆 06b / 10a / 10b）
├─ _条目清单.tsv             847 条序号、组别、中英文名
├─ 页码.json                上次排版的页码基准（重排后由 _loc2.py 覆盖）
├─ 提示词与参数.tsv          847 条提示词、负向词、底模、采样参数
├─ 提示词与参数_说明.md      字段说明与复现口径
├─ plates/                 排版用图 760×520（872 张，Git LFS）
├─ cover/                  封面各比例（A4 / 3:4 / 2:3 / 1:1）
├─ 排图文版.py               TSV → docx 排版主脚本（A4 版式、目录、索引、年表、声明页）
├─ _loc2.py                 从导出的 PDF 读页码，回写 页码.json
├─ _toc_pdf.py              给 PDF 挂两级书签大纲
├─ _meta_cover.py           写文档元数据（含 AI 生成标识）、导出电子书封面
├─ 生成EPUB.py              docx + TSV → EPUB 3
├─ 生成_提示词参数包.py      生成 提示词与参数.tsv
├─ _mk_webimg.py            生成轻量版所需的低分辨率图组
├─ 风格词典.py / 题材表.py / 风格增强.py   提示词构造与条目题材
├─ 跑图守护.py / 批量出图_画风.py          本地批量出图（需自备 ComfyUI）
├─ README.md / README.en.md 中文 / 英文说明
├─ LICENSE.md               内容 CC BY-NC-SA 4.0 + 代码 MIT
├─ CHANGELOG.md             版本记录
├─ CITATION.cff             引用信息
├─ 制作规范.md               编书与出图规范、构建流程、质检清单、踩坑记录
└─ 勘误模板.md               提交勘误所需字段
```

## 从源码重建

环境：Windows + Microsoft Word（导出 PDF 依赖 Word COM）、Python 3.11+，依赖 `python-docx`、`pymupdf`、`Pillow`、`fontTools`。

```powershell
pip install python-docx pymupdf pillow fonttools

# 1) 排版（输出 docx）
python 排图文版.py

# 2) 导出 PDF（Word）
$w = New-Object -ComObject Word.Application
$w.Visible = $false
$d = $w.Documents.Open("$PWD\画册_画风图鉴_编年体.docx", $false, $true)
$d.ExportAsFixedFormat("$PWD\画册_画风图鉴_编年体.pdf", 17)
$d.Close($false); $w.Quit()

# 3) 回写页码 → 重排 → 再导出（两遍闭环，保证目录与索引页码准确）
python _loc2.py
python 排图文版.py

# 4) 挂书签、写元数据
python _toc_pdf.py
python _meta_cover.py

# 5) EPUB
python 生成EPUB.py
```

脚本支持环境变量覆盖路径：`BOOK_IMG`（图版目录）、`BOOK_OUT`（docx 输出）、`BOOK_COVER`（封面）、`BOOK_PDF` / `BOOK_DOCX`（后处理目标）。

## 字体

正文**思源宋体 CN**、标题**思源黑体 CN**、条目英文名**霞鹜文楷 CN**，提示词与拉丁扩展字符用 **Noto Serif**，均为 SIL Open Font License 1.1。

一处需要说明：Word 导出 PDF 时，目录与索引的制表位前导点由 Word 强制使用其内置 Times New Roman（只含句点一个字形，嵌入位 `fsType=8`，允许文档嵌入，不构成字体分发）。全书已核对无中易宋体、黑体、楷体残存，亦无其他商业字体。

## 关于图版

847 幅图版全部由本地部署的生成式模型产出，**非原作复制、非扫描件**，图注统一标注「AI 生成示意图」。底模三种：SDXL Base 1.0（绘画史、图案与工艺）、Illustrious-XL v2.0（动画与漫画）、RealVisXL V5.0（摄影、电影与写实 CGI）；统一 24 步、dpmpp_2m · karras、cfg 7.0、1216 × 832。生成过程未使用任何在世艺术家的作品图作参考图，未做图生图迁移。

图版用途限于教学辨识与提示词写作参考：它呈现的是模型对该画风的归纳，不是任何具体原作的复制，也不表示所绘人物、器物、建筑与场景真实存在。

## 许可

| 对象 | 许可 |
| --- | --- |
| 文字、图版、版式、PDF / EPUB 成品 | [CC BY-NC-SA 4.0](LICENSE.md)（署名—非商业性使用—相同方式共享） |
| 排版、生图与校验脚本 | [MIT](LICENSE.md) |

转载、节选、课堂使用请保留署名与仓库地址；商业使用需另行取得许可。

## 引用

```bibtex
@book{visualstylecompendium2026,
  title     = {画风图鉴：847 种画风的编年体教学与生图参考},
  author    = {{本书编写组}},
  year      = {2026},
  version   = {1.0},
  note      = {\url{https://github.com/q3210094667-wq/visual-style-compendium}}
}
```

详见 [CITATION.cff](CITATION.cff)。

## 参与

勘误、补图、译名讨论都欢迎。提交前请看 [CONTRIBUTING.md](CONTRIBUTING.md)；报错请用[勘误模板](勘误模板.md)的字段，一类问题一条，附可核依据。

## 已知限度

- 年代、作者、断代存在学界争议处，释文以「约」「一说」标注，不作定论；图版不能用于鉴定、文物研究或临摹比对。
- 生成种子未逐条存档，同参数不能逐像素复现；复现口径见 `提示词与参数_说明.md`。
- 释文初稿由生成式模型依条目资料撰写，逐条人工校订（年代、人名、作品名、术语复核，未核实者标「约」「一说」或删去），文责由编写组承担。
