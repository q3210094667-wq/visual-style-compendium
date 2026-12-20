# A Compendium of Visual Styles · 画风图鉴

**847 visual styles — one plate, four essays and a ready-to-use English prompt each, arranged in seventeen chronological groups.**

[中文](README.md) · [Changelog](CHANGELOG.md) · [Citation](CITATION.cff) · [Errata](勘误模板.md)

[![License: CC BY-NC-SA 4.0](https://img.shields.io/badge/content-CC%20BY--NC--SA%204.0-6D282A)](LICENSE.md)
[![License: MIT](https://img.shields.io/badge/code-MIT-1E1E1E)](LICENSE.md)
[![Release](https://img.shields.io/badge/release-v1.0-6D282A)](../../releases)

---

## What this book is

A reference volume for **art-history teaching** and for **style prompting in generative image models**. The book is ordered by *style*, not by year: seventeen groups run from Upper Palaeolithic cave painting to the generative aesthetics of the 2020s, and within each group the entries follow chronology.

Every entry carries:

- **A three-stop timeline** — origin, peak, turn — one dated event per stop;
- **Four short essays** — Origins (where it came from), Technique (how it is made), Story (who named it, and when), History (what it left behind);
- **One plate** — an AI-generated figure made from that entry's prompt, captioned with base model, step count and resolution;
- **A prompt block** — the English prompt that reproduces the style, plus base model and carrier;
- **Cross-references** — two or three neighbouring entries.

The back matter adds twenty-four short stories behind specific styles, a master chronology for cross-group comparison, a title index, a period–region index, and a bibliography with five to eight standard works per group plus eleven verifiable museum portals.

## Downloads

| Release asset | Notes | Size |
| --- | --- | --- |
| `vsc-v1.0-A4.pdf` | A4 edition, 380 pp., 870 bookmarks, 4,346 internal links | 86 MB |
| `vsc-v1.0-A4-lite.pdf` | Same layout, plates downsampled to 420 px | 31 MB |
| `vsc-v1.0.epub` | EPUB 3 reflowable, 847 embedded plates | 39 MB |
| `vsc-v1.0-source.docx` | Word source file (editable) | 92 MB |
| `vsc-v1.0-source-lite.docx` | Light source file | 24 MB |
| `vsc-v1.0-plates-1216x832.zip` | 847 plates at 1216 × 832 PNG | 1.38 GB |

All binaries ship as **release assets**, not in Git history — cloning the repository gives you the sources and the layout plates only.

## Repository layout

```
├─ 释文_01..11.tsv          entry data (18 fields, UTF-8; groups 6 and 10 split into 06b / 10a / 10b)
├─ _条目清单.tsv             index of 847 entries: number, group, Chinese/English title
├─ 页码.json                page-number baseline from the last build (rewritten by _loc2.py)
├─ 提示词与参数.tsv          prompts, negative prompts, base model, sampling parameters
├─ 提示词与参数_说明.md      field reference and reproduction notes
├─ plates/                  layout plates 760×520 (872 files, Git LFS)
├─ cover/                   cover artwork in four aspect ratios
├─ 排图文版.py              main typesetting script: TSV → docx (A4, TOC, indexes, chronology, notices)
├─ _loc2.py                 reads page numbers from the exported PDF, writes 页码.json
├─ _toc_pdf.py              attaches the two-level PDF outline
├─ _meta_cover.py           writes document metadata (incl. AI disclosure), exports e-book cover
├─ 生成EPUB.py              docx + TSV → EPUB 3
├─ 生成_提示词参数包.py      builds 提示词与参数.tsv
├─ _mk_webimg.py            builds the low-resolution plate set for the light PDF
├─ 风格词典.py / 题材表.py / 风格增强.py   prompt construction and per-entry subjects
├─ 跑图守护.py / 批量出图_画风.py          batch image generation (bring your own ComfyUI)
├─ README.md / README.en.md Chinese / English documentation
├─ LICENSE.md               CC BY-NC-SA 4.0 for content, MIT for code
├─ 制作规范.md               production spec: layout, generation, QA, build order, pitfalls
└─ 勘误模板.md               errata submission template
```

## Building from source

Requirements: Windows with Microsoft Word (PDF export uses Word COM), Python 3.11+, and `python-docx`, `pymupdf`, `Pillow`, `fontTools`.

```powershell
pip install python-docx pymupdf pillow fonttools

# 1) typeset to docx
python 排图文版.py

# 2) export PDF with Word
$w = New-Object -ComObject Word.Application
$w.Visible = $false
$d = $w.Documents.Open("$PWD\画册_画风图鉴_编年体.docx", $false, $true)
$d.ExportAsFixedFormat("$PWD\画册_画风图鉴_编年体.pdf", 17)
$d.Close($false); $w.Quit()

# 3) read back page numbers, re-typeset, export again (two-pass loop keeps TOC and index pages exact)
python _loc2.py
python 排图文版.py

# 4) outline and metadata
python _toc_pdf.py
python _meta_cover.py

# 5) EPUB
python 生成EPUB.py
```

Paths can be overridden with environment variables: `BOOK_IMG`, `BOOK_OUT`, `BOOK_COVER`, `BOOK_PDF`, `BOOK_DOCX`.

## Typography and fonts

Body text is set in **Source Han Serif CN** (思源宋体), headings in **Source Han Sans CN** (思源黑体), entry title lines in **LXGW WenKai CN**, and prompts plus Latin Extended characters in **Noto Serif** — all under the SIL Open Font License 1.1.

One caveat, stated plainly: when Word exports a PDF it draws dot leaders for tab stops with its built-in Times New Roman, regardless of document fonts. In this book that leaves a Times New Roman subset containing the period glyph only; its embedding flag (`fsType=8`) permits document embedding and does not amount to redistributing the font. No other commercial typeface remains in the PDF; the Chinese fonts are entirely open-licensed.

## About the plates

All 847 plates are outputs of locally deployed generative models — **not reproductions, not scans** — and every caption reads "AI 生成示意图" (AI-generated illustration). Three base models were used: SDXL Base 1.0 (art history, pattern and craft), Illustrious-XL v2.0 (animation and comics), RealVisXL V5.0 (photography, film and photoreal CGI); all at 24 steps, dpmpp_2m · karras, cfg 7.0, 1216 × 832. No artwork by any living artist was used as a reference image, and no image-to-image transfer was performed.

Plates serve teaching recognition and prompt writing only: they show how a model generalises a style, not what any particular artwork looks like, and they are not evidence that the depicted people, objects, buildings or scenes exist.

## Licence

| Subject | Licence |
| --- | --- |
| Text, plates, layout, PDF and EPUB editions | [CC BY-NC-SA 4.0](LICENSE.md) |
| Typesetting, generation and validation scripts | [MIT](LICENSE.md) |

Attribution and a link back are required for reuse, including classroom use; commercial use needs separate permission.

## Citation

```bibtex
@book{visualstylecompendium2026,
  title     = {画风图鉴：847 种画风的编年体教学与生图参考},
  author    = {{本书编写组}},
  year      = {2026},
  version   = {1.0},
  note      = {\url{https://github.com/q3210094667-wq/visual-style-compendium}}
}
```

See [CITATION.cff](CITATION.cff).

## Contributing

Errata, additional plates and terminology discussions are welcome. Read [CONTRIBUTING.md](CONTRIBUTING.md) first; for factual errors use the fields in the [errata template](勘误模板.md) — one issue per submission, with a verifiable source.

## Known limits

- Where dating, attribution or periodisation is contested, the text hedges with "约" (circa) or "一说" (one account holds); plates must not be used for authentication, provenance or object research.
- Generation seeds were not archived per image, so identical parameters will not reproduce identical pixels; see `提示词与参数_说明.md` for the reproduction convention.
- Drafts of the essays were written by a generative model from entry-level sources and then edited entry by entry (dates, names, titles and terminology checked; unverified claims hedged or removed). Editorial responsibility rests with the compiling group.
