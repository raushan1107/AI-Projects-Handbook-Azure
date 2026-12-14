"""
chunking.py - split Markdown documents into search-sized pieces ("chunks").

Strategy: split by HEADING first (a section is usually one topic), then split
long sections by paragraph, with a small overlap so a sentence near a boundary
is never lost. Tables and lists stay whole because they contain no blank lines.
"""

import re
from pathlib import Path

MAX_CHARS = 1200      # about 250-300 tokens: big enough for context, small enough to be specific
OVERLAP_CHARS = 200   # repeat the last short paragraph at the start of the next chunk


def _sections(markdown: str) -> tuple[str, list[tuple[str, str]]]:
    """Return (document title, [(section heading, section text), ...])."""
    title, sections, heading, lines = "", [], "Introduction", []
    for line in markdown.splitlines():
        match = re.match(r"^(#{1,3})\s+(.*)", line)
        if match and match.group(1) == "#" and not title:
            title = match.group(2).strip()
        elif match:
            sections.append((heading, "\n".join(lines).strip()))
            heading, lines = match.group(2).strip(), []
        else:
            lines.append(line)
    sections.append((heading, "\n".join(lines).strip()))
    return title, [(h, t) for h, t in sections if t]


def _split_long(text: str) -> list[str]:
    """Pack paragraphs into pieces of at most MAX_CHARS, overlapping by one short paragraph."""
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    pieces, current = [], []
    for para in paragraphs:
        if current and len("\n\n".join(current + [para])) > MAX_CHARS:
            pieces.append("\n\n".join(current))
            # Overlap: carry the previous paragraph forward if it is short
            current = [current[-1]] if len(current[-1]) <= OVERLAP_CHARS else []
        current.append(para)
    if current:
        pieces.append("\n\n".join(current))
    return pieces


def chunk_document(path: Path) -> list[dict]:
    """One dict per chunk, ready to embed and upload."""
    title, sections = _sections(path.read_text(encoding="utf-8"))
    title = title or path.stem.replace("-", " ").title()
    chunks = []
    for heading, text in sections:
        for piece in _split_long(text):
            n = len(chunks)
            chunks.append({
                # Search keys may only use letters, digits, _, - and =
                "id": f"{re.sub(r'[^a-zA-Z0-9_-]', '-', path.stem)}-{n:03d}",
                "title": title,
                "section": heading,
                "source": path.name,
                "chunk": n,
                # Prefix each chunk with where it came from: "Fees ... > Refund policy".
                # This helps search ("refund" + "fees") and helps the model cite clearly.
                "content": f"{title} > {heading}\n\n{piece}",
            })
    return chunks


def chunk_folder(folder: Path) -> list[dict]:
    return [chunk for path in sorted(folder.glob("*.md")) for chunk in chunk_document(path)]


if __name__ == "__main__":
    # python chunking.py  -> see the chunks without calling Azure
    import sys
    sys.stdout.reconfigure(errors="replace")
    for c in chunk_folder(Path(__file__).parent / "data" / "docs"):
        print(f"{c['id']:<36} {len(c['content']):>5} chars  {c['section']}")
