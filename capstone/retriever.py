"""Keyword-overlap retriever over the Markdown files in docs/."""

import re
from dataclasses import dataclass
from pathlib import Path

DOCS_DIR = Path(__file__).parent / "docs"
TOP_K = 3

STOPWORDS = frozenset(
    "a an and are as at be but by can do does for from how i if in is it my of on "
    "or our so that the their this to was we what when where which who will with you your".split()
)

_H2 = re.compile(r"^##\s+(.*?)\s*#*\s*$")
_FENCE = re.compile(r"^\s*(```|~~~)")
_TOKEN = re.compile(r"[a-z0-9]+")


@dataclass(frozen=True)
class Chunk:
    file: str
    heading: str
    text: str

    @property
    def source_id(self) -> str:
        return f"{self.file}#{self.heading}"


def tokenize(text: str) -> set[str]:
    return {t for t in _TOKEN.findall(text.lower()) if t not in STOPWORDS}


def split_markdown(file_name: str, content: str) -> list[Chunk]:
    """Split on `##` headings; `##` lines inside code fences are ignored."""
    chunks: list[Chunk] = []
    heading = "(intro)"
    lines: list[str] = []
    in_fence = False

    def flush() -> None:
        body = "\n".join(lines).strip()
        if body:
            chunks.append(Chunk(file_name, heading, body))

    for line in content.splitlines():
        if _FENCE.match(line):
            in_fence = not in_fence
        match = None if in_fence else _H2.match(line)
        if match:
            flush()
            heading, lines = match.group(1), []
        else:
            lines.append(line)
    flush()
    return chunks


def load_chunks(docs_dir: Path = DOCS_DIR) -> list[Chunk]:
    chunks: list[Chunk] = []
    for path in sorted(Path(docs_dir).glob("*.md")):
        chunks.extend(split_markdown(path.name, path.read_text(encoding="utf-8")))
    return chunks


def retrieve(
    question: str,
    k: int = TOP_K,
    chunks: list[Chunk] | None = None,
) -> list[dict]:
    """Return the top-k chunks by keyword overlap, best first.

    Each result: {"source_id", "file", "heading", "text", "score"}.
    Chunks with no overlap are never returned.
    """
    if chunks is None:
        chunks = load_chunks()
    query = tokenize(question)
    if not query:
        return []

    scored = []
    for chunk in chunks:
        # Heading words count too, so they are matched alongside the body.
        score = len(query & tokenize(f"{chunk.heading} {chunk.text}"))
        if score:
            scored.append((score, chunk))

    # sorted() is stable, so ties keep file/document order.
    scored.sort(key=lambda s: s[0], reverse=True)
    return [
        {
            "source_id": c.source_id,
            "file": c.file,
            "heading": c.heading,
            "text": c.text,
            "score": s,
        }
        for s, c in scored[:k]
    ]


if __name__ == "__main__":
    import sys

    q = " ".join(sys.argv[1:]) or "How much does a second checked bag cost?"
    for hit in retrieve(q):
        print(f"[{hit['score']}] {hit['source_id']}\n{hit['text'][:200]}\n")
