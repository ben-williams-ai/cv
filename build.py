#!/usr/bin/env python3
"""
Build cv.md -> cv.html -> cv.pdf

    python3 build.py            # writes cv.html and cv.pdf
    python3 build.py --html     # HTML only (fast, for iterating on style.css)

Source grammar (cv.md)
----------------------
    ---
    name: Ben Williams
    tagline: ...
    contact: ...
    summary: ...
    updated: August 2026
    ---

    ## Section Heading

    left column :: right column
    left column ::
      - sub item
      - sub item
    > full-width note line

Inline: **bold**, *italic*, [text](url). Blank lines are ignored.
Ordering of sections in the PDF is exactly their order in cv.md.

No third-party packages. PDF rendering uses headless Google Chrome.
"""

import html
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "cv.md")
CSS = os.path.join(HERE, "style.css")
OUT_HTML = os.path.join(HERE, "cv.html")
OUT_PDF = os.path.join(HERE, "cv.pdf")

CHROME_CANDIDATES = [
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
]


# --------------------------------------------------------------------- inline

def inline(text):
    """Convert the inline subset of Markdown to HTML, escaping everything else."""
    out = html.escape(text, quote=False)
    # [label](url) -- label may contain already-escaped entities
    out = re.sub(
        r"\[([^\]]+)\]\(([^)\s]+)\)",
        lambda m: '<a href="{}">{}</a>'.format(
            html.escape(html.unescape(m.group(2)), quote=True), m.group(1)
        ),
        out,
    )
    out = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", out)   # before *italic*
    out = re.sub(r"(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)", r"<em>\1</em>", out)
    return out


# ---------------------------------------------------------------------- parse

def parse(src):
    lines = src.splitlines()
    meta, i = {}, 0

    if lines and lines[0].strip() == "---":
        i = 1
        while i < len(lines) and lines[i].strip() != "---":
            if ":" in lines[i]:
                k, v = lines[i].split(":", 1)
                meta[k.strip()] = v.strip()
            i += 1
        i += 1

    sections = []
    current = None
    last_entry = None

    for raw in lines[i:]:
        line = raw.rstrip()
        stripped = line.strip()

        if not stripped:
            continue

        if stripped.startswith("## "):
            current = {"title": stripped[3:].strip(), "blocks": []}
            sections.append(current)
            last_entry = None
            continue

        if current is None:
            raise SystemExit("cv.md: content before the first '## Section' heading:\n  " + line)

        # sub-item of the previous entry
        if re.match(r"^\s+-\s+", raw):
            if last_entry is None:
                raise SystemExit("cv.md: sub-item with no preceding entry:\n  " + line)
            last_entry["items"].append(re.sub(r"^\s+-\s+", "", raw).strip())
            continue

        # full-width note
        if stripped.startswith("> "):
            current["blocks"].append({"kind": "note", "text": stripped[2:].strip()})
            last_entry = None
            continue

        if "::" not in stripped:
            raise SystemExit(
                "cv.md: line is neither a heading, a note, nor a 'left :: right' entry:\n  " + line
            )

        left, right = stripped.split("::", 1)
        last_entry = {
            "kind": "entry",
            "when": left.strip(),
            "what": right.strip(),
            "items": [],
        }
        current["blocks"].append(last_entry)

    if not sections:
        raise SystemExit("cv.md: no sections found.")
    return meta, sections


# ---------------------------------------------------------------------- render

DATELIKE = re.compile(r"^[\d/–—\-\s]*(Present)?$")


def is_datelike(label):
    """True for '2024', '10/2025 – 07/2026', '07/2026 – Present' and similar."""
    return bool(DATELIKE.match(label))


def render(meta, sections):
    p = ['<div class="masthead">']
    p.append("<h1>{}</h1>".format(inline(meta.get("name", ""))))
    if meta.get("tagline"):
        p.append('<div class="tagline">{}</div>'.format(inline(meta["tagline"])))
    if meta.get("contact"):
        p.append('<div class="contact">{}</div>'.format(inline(meta["contact"])))
    if meta.get("summary"):
        p.append('<div class="summary">{}</div>'.format(inline(meta["summary"])))
    p.append("</div>")

    for sec in sections:
        p.append("<section>")
        p.append("<h2>{}</h2>".format(inline(sec["title"])))
        for b in sec["blocks"]:
            if b["kind"] == "note":
                p.append('<p class="note">{}</p>'.format(inline(b["text"])))
                continue
            # a multi-item entry may split across pages; a single one may not
            cls = "entry splittable" if len(b["items"]) > 2 else "entry"
            p.append('<div class="{}">'.format(cls))
            # Date-like labels must never break ("10/2025 – 07/2026"); prose
            # labels are allowed to wrap inside the fixed-width column.
            when_cls = "when nowrap" if is_datelike(b["when"]) else "when"
            p.append('<div class="{}">{}</div>'.format(when_cls, inline(b["when"])))
            p.append('<div class="what">')
            if b["what"]:
                p.append(inline(b["what"]))
            if b["items"]:
                p.append("<ul>")
                for it in b["items"]:
                    p.append("<li>{}</li>".format(inline(it)))
                p.append("</ul>")
            p.append("</div></div>")
        p.append("</section>")

    with open(CSS, encoding="utf-8") as f:
        css = f.read()

    body = "\n".join(p)

    # A <thead> is repeated on every page by paged-media renderers and, unlike
    # a position:fixed element, it reserves real vertical space so it cannot
    # collide with content. This is a 1-column wrapper only -- entries inside
    # remain CSS grid, so per-entry break-inside:avoid still applies.
    if meta.get("updated"):
        body = (
            '<table class="page-frame"><thead><tr><td>'
            '<div class="running-header">Last updated {}</div>'
            "</td></tr></thead><tbody><tr><td>\n{}\n</td></tr></tbody></table>"
        ).format(inline(meta["updated"]), body)

    title = "{} — CV".format(meta.get("name", "CV"))
    return (
        "<!doctype html>\n<html lang=\"en\"><head>"
        '<meta charset="utf-8">'
        "<title>{}</title>"
        "<style>\n{}\n</style>"
        "</head><body>\n{}\n</body></html>\n"
    ).format(html.escape(title), css, body)


# ------------------------------------------------------------------------ pdf

def find_chrome():
    for c in CHROME_CANDIDATES:
        if os.path.exists(c):
            return c
    return None


def to_pdf(html_path, pdf_path):
    chrome = find_chrome()
    if not chrome:
        print("! No Chrome/Chromium/Edge/Brave found — skipping PDF.", file=sys.stderr)
        print("  HTML is written; open it and use Print → Save as PDF.", file=sys.stderr)
        return False
    cmd = [
        chrome,
        "--headless",
        "--disable-gpu",
        "--no-sandbox",
        "--no-pdf-header-footer",
        "--print-to-pdf-no-header",
        "--print-to-pdf=" + pdf_path,
        "file://" + html_path,
    ]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    if not os.path.exists(pdf_path) or os.path.getsize(pdf_path) == 0:
        print("! Chrome failed to produce a PDF:", file=sys.stderr)
        print(r.stderr[-2000:], file=sys.stderr)
        return False
    return True


def main():
    with open(SRC, encoding="utf-8") as f:
        meta, sections = parse(f.read())

    doc = render(meta, sections)
    with open(OUT_HTML, "w", encoding="utf-8") as f:
        f.write(doc)

    n_entries = sum(1 for s in sections for b in s["blocks"] if b["kind"] == "entry")
    n_links = doc.count("<a href=")
    print("cv.html  {} sections, {} entries, {} links".format(
        len(sections), n_entries, n_links))

    # The left column is a fixed width in style.css (--date-col). Prose labels
    # wrap, so only the non-wrapping date-like ones can spill into the gutter.
    # ~22 chars is what 38mm holds at 10.5pt Calibri.
    LEFT_MAX = 22
    long_labels = sorted(
        ((b["when"], s["title"]) for s in sections for b in s["blocks"]
         if b["kind"] == "entry"
         and is_datelike(b["when"]) and len(b["when"]) > LEFT_MAX),
        key=lambda t: -len(t[0]),
    )
    if long_labels:
        print("! Left-column labels longer than {} chars — widen --date-col "
              "in style.css or shorten these:".format(LEFT_MAX), file=sys.stderr)
        for lbl, sec in long_labels:
            print("    {:2d}  {!r}  ({})".format(len(lbl), lbl, sec), file=sys.stderr)

    if "--html" in sys.argv:
        return
    if to_pdf(OUT_HTML, OUT_PDF):
        print("cv.pdf   {:.0f} KB".format(os.path.getsize(OUT_PDF) / 1024))


if __name__ == "__main__":
    main()
