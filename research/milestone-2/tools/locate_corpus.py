"""Find the PDF page of every verbatim quotation in corpus_quotes.yaml.

Usage: python3 -I tools/locate_corpus.py   (run from research/milestone-2)

For each entry the script searches the pdftotext output of the named source
(whitespace-insensitive, exact characters otherwise) and prints the 1-based PDF
page index, or FAIL. A FAIL means the quotation as typed does not occur in the
extracted text and must be corrected before use. Requires PyYAML (installed).
"""
import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent

def norm_rx(q: str) -> re.Pattern:
    words = q.split()
    return re.compile(r"\s+".join(re.escape(w) for w in words))

def main() -> int:
    entries = yaml.safe_load((ROOT / "corpus_quotes.yaml").read_text())
    bad = 0
    for e in entries:
        txt = ROOT / "sources" / e["text_file"]
        if not txt.exists():
            print(f"{e['id']}: SOURCE MISSING {txt}")
            bad += 1
            continue
        pages = txt.read_text(errors="replace").split("\f")
        rx = norm_rx(e["quote"])
        hits = [i for i, p in enumerate(pages, 1) if rx.search(p)]
        if not hits:
            # quotations that cross a page break: search the joined text
            joined = " ".join(pages)
            hits = ["(crosses page break)"] if rx.search(joined) else []
        status = f"pdf_page={hits}" if hits else "FAIL"
        bad += 0 if hits else 1
        print(f"{e['id']}: {status}")
    print(f"--- {len(entries)} quotations, {bad} failed")
    return 1 if bad else 0

if __name__ == "__main__":
    sys.exit(main())
