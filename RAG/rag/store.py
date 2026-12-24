"""Embeddings and the FAISS vector store."""

import json
from dataclasses import asdict
from pathlib import Path

import faiss
import numpy as np

from .chunking import Chunk

ROOT = Path(__file__).resolve().parent.parent
EMBEDDING_MODEL = "BAAI/bge-small-en-v1.5"


class Embedder:
    """Local embedding model. Downloaded once, then runs without network or key."""

    def __init__(self):
        from fastembed import TextEmbedding

        self.model = TextEmbedding(EMBEDDING_MODEL, cache_dir=str(ROOT / ".cache"))

    def passages(self, texts: list[str]) -> np.ndarray:
        return _normalised(list(self.model.passage_embed(texts)))

    def query(self, text: str) -> np.ndarray:
        return _normalised(list(self.model.query_embed(text)))


def _normalised(vectors: list) -> np.ndarray:
    # Unit-length vectors make FAISS inner product equal to cosine similarity.
    array = np.array(vectors, dtype="float32")
    faiss.normalize_L2(array)
    return array


class VectorStore:
    def __init__(self, index, chunks: list[Chunk], embedder):
        self.index, self.chunks, self.embedder = index, chunks, embedder

    @classmethod
    def build(cls, chunks: list[Chunk], embedder) -> "VectorStore":
        if not chunks:
            raise ValueError("No text found in the documents.")
        vectors = embedder.passages([c.text for c in chunks])
        index = faiss.IndexFlatIP(vectors.shape[1])
        index.add(vectors)
        return cls(index, chunks, embedder)

    def save(self, folder: Path) -> None:
        folder.mkdir(parents=True, exist_ok=True)
        faiss.write_index(self.index, str(folder / "faiss.index"))
        (folder / "chunks.json").write_text(json.dumps([asdict(c) for c in self.chunks]))

    @classmethod
    def load(cls, folder: Path, embedder) -> "VectorStore":
        if not (folder / "faiss.index").exists():
            raise FileNotFoundError("No index found. Run: python cli.py build")
        chunks = [Chunk(**c) for c in json.loads((folder / "chunks.json").read_text())]
        return cls(faiss.read_index(str(folder / "faiss.index")), chunks, embedder)

    def search(self, question: str, k: int) -> list[tuple[Chunk, float]]:
        scores, ids = self.index.search(self.embedder.query(question), k)
        # FAISS returns id -1 when the index holds fewer than k vectors.
        return [(self.chunks[i], float(s)) for i, s in zip(ids[0], scores[0]) if i >= 0]
