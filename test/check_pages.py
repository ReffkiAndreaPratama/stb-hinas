#!/usr/bin/env python3
"""Check that every local asset referenced by the HTML pages exists."""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAGES = ["dashboard/index.html", "remote/index.html", "launcher/index.html"]
REF = re.compile(r'(?:src|href)="([^"]+)"')
SKIP = ("http://", "https://", "#", "data:", "mailto:")


def main() -> int:
    errors = []
    for page in PAGES:
        html = (ROOT / page).read_text(encoding="utf-8")
        for ref in REF.findall(html):
            if ref.startswith(SKIP):
                continue
            target = (ROOT / page).parent / ref.split("?")[0]
            if not target.exists():
                errors.append(f"{page}: missing {ref}")
    if errors:
        print("\n".join(errors))
        return 1
    print(f"OK: all local assets referenced by {len(PAGES)} pages exist")
    return 0


if __name__ == "__main__":
    sys.exit(main())
