# CV

Single-source CV. Content lives in [`cv.md`](cv.md); [`build.py`](build.py) renders it
to `cv.pdf` via headless Chrome. No third-party packages.

```sh
python3 build.py          # -> cv.html + cv.pdf
python3 build.py --html   # HTML only, for iterating on style.css
```

## Files

| File | Role |
|---|---|
| `cv.md` | **The source.** Edit this and nothing else for content changes. |
| `style.css` | Typography and page-break rules. |
| `build.py` | `cv.md` → `cv.html` → `cv.pdf`. |
| `cv.pdf` | Rendered output, committed so it's versioned and linkable. |
| `cv.html` | Intermediate, gitignored. |
| `Ben Williams CV Jan 2026.docx` | Original Word version, kept for reference. |
| `Ben Williams CV Jan 2026 (repaired).docx` | Pagination-repaired Word version. **Stale** — see below. |

## Source grammar

```
---
name: Ben Williams
tagline: ...
contact: ...
updated: August 2026
---

## Section Heading

left column :: right column
left column ::
  - sub item
  - sub item
> full-width note line
```

Inline: `**bold**`, `*italic*`, `[text](url)`. Blank lines are ignored.
Sections appear in the PDF in the order they appear in `cv.md`.

## Why not a Word table

The original was one 89-row Word table with `cantSplit="0"` on every row, meaning
each row was allowed to break across a page boundary — so an entry's date landed on
one page and its text on the next. There was no `keepNext` anywhere, so section
headings could orphan at page bottoms, and spacing came from blank spacer rows that
drifted as soon as pagination shifted.

Here, each entry is a CSS grid row with `break-inside: avoid`, and headings carry
`break-after: avoid`. The rules are in one marked block at the bottom of
`style.css`. Adding an entry cannot break the layout.

The left column is a **fixed** width (`--date-col`), because each `.entry` is its own
grid and so can't share a `max-content` column with its siblings. `build.py` warns if
you add a left-hand label too long to fit.

## Known issue

The two `.docx` files predate several rounds of content edits and no longer match
`cv.md`. Either regenerate them from `cv.md` or delete them — don't edit them by hand
and reintroduce two sources of truth.
