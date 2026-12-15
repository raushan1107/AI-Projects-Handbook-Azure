"""
check_site.py - catch broken pages before they go live.

Run from the handbook root, after sync_code.py:

    python tools/check_site.py

It checks every HTML page outside code/ for:
  - links to .html files that don't exist, and #anchors that don't exist
  - architecture diagrams whose steps light up an id that isn't in the SVG
  - unbalanced container tags (div, ol, ul, table, details, figure, pre)
It prints each problem and ends with "problems: N". Aim for 0.
"""

import json
import re
import sys
from pathlib import Path

ROOT = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent


def main() -> int:
    bad = 0
    for page in sorted(ROOT.rglob("*.html")):
        if page.relative_to(ROOT).parts[0] == "code":
            continue
        name = page.relative_to(ROOT)
        text = page.read_text(encoding="utf-8")
        ids = set(re.findall(r'id="([^"]+)"', text))

        for href, anchor in re.findall(r'href="([^"#:]+\.html)(#[^"]*)?"', text):
            target = (page.parent / href).resolve()
            if not target.exists():
                print("BROKEN", name, href)
                bad += 1
            elif anchor and f'id="{anchor[1:]}"' not in target.read_text(encoding="utf-8"):
                print("BAD ANCHOR", name, href + anchor)
                bad += 1
        for anchor in re.findall(r'href="#([^"]+)"', text):
            if anchor not in ids:
                print("BAD LOCAL ANCHOR", name, anchor)
                bad += 1

        for block in re.findall(r'<script type="application/json" class="arch-steps">(.*?)</script>', text, re.S):
            for step in json.loads(block):
                for node in step["on"]:
                    if node not in ids:
                        print("ARCH id missing", name, node)
                        bad += 1

        for tag in ["div", "ol", "ul", "table", "details", "figure", "pre"]:
            opened = len(re.findall(f"<{tag}[ >]", text))
            closed = len(re.findall(f"</{tag}>", text))
            if opened != closed:
                print("UNBALANCED", name, tag, opened, closed)
                bad += 1

    print("problems:", bad)
    return bad


if __name__ == "__main__":
    sys.exit(1 if main() else 0)
