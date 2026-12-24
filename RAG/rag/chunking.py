"""Load documents and split them into overlapping chunks."""

import re
from dataclasses import dataclass
from pathlib import Path

from pypdf import PdfReader

CHUNK_CHARS = 1000
OVERLAP_CHARS = 150

# Running headers and footers that repeat on every page of the FEMP guide.
_BOILERPLATE = re.compile(
    r"^(O&M Best Practices Guide, Release 3\.0.*|O&M Ideas for Major Equipment Types"
    r"|Predictive Maintenance Technologies|Types of Maintenance Programs)$"
)


@dataclass
class Chunk:
    source: str
    page: int
    text: str


def clean(text: str) -> str:
    lines = (" ".join(line.replace("\ufffd", "").split()) for line in text.splitlines())
    kept = " ".join(line for line in lines if line and not _BOILERPLATE.match(line))
    return re.sub(r"(\w)- (\w)", r"\1\2", kept)  # rejoin words hyphenated across lines


def split_text(text: str, size: int = CHUNK_CHARS, overlap: int = OVERLAP_CHARS) -> list[str]:
    """Pack whole sentences into chunks of at most `size` characters.

    Each chunk starts with the last sentences of the previous one (up to `overlap`
    characters). A sentence longer than `size` is cut into pieces.
    """
    units = []
    for sentence in re.split(r"(?<=[.!?:])\s+|\s+(?=•)", text.strip()):
        units += [sentence[i : i + size] for i in range(0, len(sentence), size)]

    chunks: list[str] = []
    current: list[str] = []
    for unit in units:
        if current and len(" ".join([*current, unit])) > size:
            chunks.append(" ".join(current))
            tail: list[str] = []
            for previous in reversed(current):
                if len(" ".join([previous, *tail])) > overlap:
                    break
                tail.insert(0, previous)
            current = tail if len(" ".join([*tail, unit])) <= size else []
        current.append(unit)
    if current:
        chunks.append(" ".join(current))
    return chunks


def read_pages(path: Path) -> list[tuple[int, str]]:
    if path.suffix.lower() == ".pdf":
        return [(n, page.extract_text() or "") for n, page in enumerate(PdfReader(path).pages, 1)]
    return [(1, path.read_text(encoding="utf-8"))]


def load_chunks(folder: Path) -> list[Chunk]:
    """Chunk every PDF, text and Markdown file. Chunks never cross a page boundary."""
    chunks = []
    for path in sorted(folder.iterdir()):
        if path.suffix.lower() not in {".pdf", ".txt", ".md"}:
            continue
        for page, text in read_pages(path):
            chunks += [
                Chunk(path.name, page, piece)
                for piece in split_text(clean(text))
                if len(piece) > 80  # skip page numbers and stray captions
            ]
    return chunks
