"""Locate a passage in a pdftotext output and report its PDF page.

Usage: python3 -I find_passage.py TEXTFILE REGEX [CONTEXT_CHARS]

The text file must come from `pdftotext` (default or -layout mode), which
separates pages with form feeds (\f). The reported page is the 1-based PDF
page index, NOT the printed page number; corpus entries record both.
Whitespace in the regex matches any run of whitespace, so a quotation
that wraps across lines or hyphen-free line breaks is still found.
"""
import re
import sys

def main() -> None:
    path, pattern = sys.argv[1], sys.argv[2]
    ctx = int(sys.argv[3]) if len(sys.argv) > 3 else 300
    text = open(path, encoding="utf-8", errors="replace").read()
    pages = text.split("\f")
    rx = re.compile(r"\s+".join(map(re.escape, pattern.split())), re.I) \
        if not pattern.startswith("re:") else re.compile(pattern[3:], re.I | re.S)
    hits = 0
    for i, page in enumerate(pages, start=1):
        for m in rx.finditer(page):
            hits += 1
            a, b = max(0, m.start() - ctx), min(len(page), m.end() + ctx)
            print(f"=== pdf_page={i} match={m.group(0)!r}")
            print(page[a:b])
    print(f"--- {hits} match(es)")
    sys.exit(0 if hits else 1)

if __name__ == "__main__":
    main()
