"""Usage:
  python cli.py build                                  # chunk, embed and index documents/
  python cli.py "How often should motors be checked?"  # ask a question
"""

import sys

from dotenv import load_dotenv
from openai import OpenAIError

from rag.assistant import INDEX_DIR, Assistant, without_citations
from rag.chunking import load_chunks
from rag.store import ROOT, Embedder, VectorStore


def build() -> None:
    chunks = load_chunks(ROOT / "documents")
    VectorStore.build(chunks, Embedder()).save(INDEX_DIR)
    print(f"Indexed {len(chunks)} chunks from {len({c.source for c in chunks})} documents.")


def main() -> int:
    load_dotenv(ROOT / ".env")
    text = " ".join(sys.argv[1:])
    if not text:
        print(__doc__, file=sys.stderr)
        return 2
    try:
        if text == "build":
            build()
            return 0
        result = Assistant.from_env().ask(text)
    except (ValueError, FileNotFoundError, OpenAIError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1

    print(without_citations(result["answer"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
