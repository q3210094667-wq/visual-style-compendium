# Contributing

Thanks for helping make this book more accurate. Four kinds of contribution are welcome, in order of priority: **errata**, **plates**, **new entries**, and **terminology / house-style** discussions.

中文: [CONTRIBUTING.md](CONTRIBUTING.md)

---

## 1. Errata (most needed)

Open an issue using the **Errata** template. One issue per problem, and please fill in every field you can:

| Field | Meaning |
| --- | --- |
| Entry | e.g. `#0432`, or group plus the Chinese title |
| Location | Origins / Technique / Story / History / timeline / cross-reference / caption / index |
| Current text | Quote the wording in the book so it can be located |
| Proposed text | What you believe is correct |
| Source | At least one verifiable source: print (author, title, edition, page) or an institutional page link. **Changes based on memory alone are not accepted** |
| Confidence | Certain / contested in the literature / merely suspected |

For dating, attribution and titles of works we do not chase a single verdict: an acceptable fix is to hedge the sentence ("约" = circa, "一说" = one account holds, "多数学者认为" = most scholars hold). Such edits still need a source.

## 2. Plates

Every plate is an AI-generated illustration. Scans, photographs of artworks, screenshots of others' work, and image-to-image derivatives of living artists' work are **not** accepted.

A plate submission should include:

1. The file: layout version `760 × 520` JPEG in `plates/`; original at `1216 × 832` PNG preferred;
2. Generation parameters: base model filename, steps, sampler, scheduler, CFG, seed, full prompt and negative prompt (same fields as `提示词与参数.tsv`);
3. One sentence on why it is better than the current plate (closer to the style's typical carrier, avoids which misreading).

Plates are judged in this order: **style recognisability** → **correct carrier** (a cave painting must not look like oil on canvas) → **no anatomical or perspective failures** → **no garbled text** → **no recognisable real faces**.

## 3. New entries

A new entry requires four coordinated edits:

1. Append a row to `释文_XX.tsv` (18 tab-separated fields, no tabs or newlines inside a field, UTF-8 without BOM);
2. Update number and titles in `_条目清单.tsv`;
3. Add the prompt and parameters to `提示词与参数.tsv`;
4. Place the plate in `plates/`.

Numbers stay contiguous — inserting an entry renumbers everything after it; the two-pass build (`_loc2.py` plus a re-run of `排图文版.py`) realigns TOC and index automatically.

Acceptance rule: the style must have a **verifiable name or recognised designation** (literature, exhibition, or a settled art-historical grouping), and must be distinguishable from existing entries. Regional variants of an existing style belong in its cross-references, not as separate entries.

## 4. Terminology and house style

Inconsistent Chinese renderings, drifting terminology, punctuation and numeral style can go straight to a PR without an issue first. The title index at the back of the book is the current glossary — update it in the same PR.

## Conventions

- Branches: `fix/<entry>-<slug>`, `feat/<entry>-<slug>`, `docs/<slug>`;
- Commit subject in Chinese or English, ≤ 72 characters, saying what changed and why; factual fixes cite a source;
- One concern per PR — do not mix errata with layout tweaks;
- In the PR description, show before/after: quoted blocks for text, a two-column table for images.

## Local checks

After editing any TSV, run both:

```powershell
python 排图文版.py      # does it still typeset?
python 生成EPUB.py      # does the EPUB still build?
```

`plates/` is stored with Git LFS:

```powershell
git lfs install
git clone https://github.com/q3210094667-wq/visual-style-compendium.git
```

If you only need the text:

```powershell
GIT_LFS_SKIP_SMUDGE=1 git clone https://github.com/q3210094667-wq/visual-style-compendium.git
```

## Licence

By submitting you agree that text and plate contributions are licensed under **CC BY-NC-SA 4.0** and script contributions under **MIT**. Do not submit material you have no right to license.
