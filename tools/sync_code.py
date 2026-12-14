"""
sync_code.py - copy the real, tested code from code/ into the handbook pages.

In any HTML page, write an empty marker pair inside a <code> element:

    <pre data-file="advisor.py"><code class="lang-py"><!--code:mini-01-course-advisor/advisor.py--><!--/code--></code></pre>

Then run (from the handbook root):

    python tools/sync_code.py

Everything between the markers is replaced with the HTML-escaped contents of
code/<path>. Run it after every change to a project's code, so the page and
the repository can never disagree.
"""

import html
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CODE = ROOT / "code"
MARKER = re.compile(r"(<!--code:(?P<path>[^>]+?)-->)(?P<body>.*?)(<!--/code-->)", re.S)


def sync(page: Path) -> int:
    text = page.read_text(encoding="utf-8")
    count = 0

    def replace(match: re.Match) -> str:
        nonlocal count
        source = CODE / match["path"].strip()
        if not source.is_file():
            sys.exit(f"{page.relative_to(ROOT)}: missing source file code/{match['path']}")
        count += 1
        body = html.escape(source.read_text(encoding="utf-8").rstrip("\n"), quote=False)
        return f"{match[1]}{body}{match[4]}"

    new_text = MARKER.sub(replace, text)
    if new_text != text:
        page.write_text(new_text, encoding="utf-8", newline="\n")
    return count


if __name__ == "__main__":
    total = 0
    for page in sorted(ROOT.rglob("*.html")):
        if "code" in page.relative_to(ROOT).parts[:1]:
            continue
        n = sync(page)
        if n:
            print(f"{page.relative_to(ROOT)}: {n} block(s) synced")
        total += n
    print(f"Done. {total} code block(s) synced.")
