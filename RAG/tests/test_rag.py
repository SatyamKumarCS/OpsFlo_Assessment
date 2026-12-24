"""Offline tests: a fake embedder and a fake LLM, so no key or model download."""

import json
from types import SimpleNamespace

import numpy as np
import pytest

from rag.assistant import NO_ANSWER, Assistant, without_citations
from rag.chunking import Chunk, clean, load_chunks, split_text
from rag.store import VectorStore

WORDS = ["pump", "motor", "lockout"]


class FakeEmbedder:
    """One dimension per keyword, plus one for text with none of them."""

    def passages(self, texts):
        rows = []
        for text in texts:
            v = [float(w in text.lower()) for w in WORDS]
            v.append(0.0 if any(v) else 1.0)
            rows.append(np.array(v) / np.linalg.norm(v))
        return np.array(rows, dtype="float32")

    def query(self, text):
        return self.passages([text])


class FakeLLM:
    def __init__(self):
        self.calls = []
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self.create))

    def create(self, **kwargs):
        self.calls.append(kwargs)
        message = SimpleNamespace(content="Check the pump seals 【1】.")
        return SimpleNamespace(choices=[SimpleNamespace(message=message)])


def test_shown_answer_has_no_citation_marks():
    assert without_citations("Check seals [1][2]. Grease it [3].") == "Check seals. Grease it."


@pytest.fixture
def store():
    chunks = [Chunk("a.pdf", 1, "Pump seals need checks."), Chunk("b.pdf", 2, "Motor cooling.")]
    return VectorStore.build(chunks, FakeEmbedder())


@pytest.fixture
def assistant(store, tmp_path):
    return Assistant(store, FakeLLM(), "fake-model", tmp_path / "log.jsonl")


def test_split_respects_size_and_overlaps():
    text = " ".join(f"Sentence number {i} is here." for i in range(40))
    chunks = split_text(text, size=120, overlap=40)
    assert all(len(c) <= 120 for c in chunks)
    assert chunks[1].startswith(chunks[0].rsplit(". ", 1)[-1])
    assert all(f"number {i} " in " ".join(chunks) for i in range(40))


def test_split_cuts_oversized_sentence():
    assert [len(c) for c in split_text("x" * 250, size=100, overlap=10)] == [100, 100, 50]


def test_clean_removes_headers_and_rejoins_words():
    assert clean("O&M Best Practices Guide, Release 3.0 9.4\nlubri-\ncation") == "lubrication"


def test_load_chunks_reads_text_files(tmp_path):
    (tmp_path / "note.md").write_text("Grease the bearing every month. " * 5)
    (tmp_path / "ignore.csv").write_text("a,b")
    assert {c.source for c in load_chunks(tmp_path)} == {"note.md"}


def test_save_and_load(store, tmp_path):
    store.save(tmp_path)
    loaded = VectorStore.load(tmp_path, FakeEmbedder())
    assert loaded.search("pump", 5)[0][0] == store.chunks[0]
    assert len(loaded.search("pump", 5)) == 2


def test_load_without_index(tmp_path):
    with pytest.raises(FileNotFoundError):
        VectorStore.load(tmp_path, FakeEmbedder())


def test_answer_uses_only_relevant_chunks_and_logs(assistant):
    result = assistant.ask("pump leaking")
    assert [c["source"] for c in result["chunks"]] == ["a.pdf"]
    prompt = assistant.client.calls[0]["messages"][1]["content"]
    assert result["answer"] == "Check the pump seals [1]."
    assert "Pump seals need checks." in prompt and "Motor cooling." not in prompt
    logged = json.loads(assistant.log_path.read_text())
    assert logged["chunks"] == result["chunks"] and logged["answer"] == result["answer"]


def test_unrelated_question_never_reaches_llm(assistant):
    result = assistant.ask("chocolate cake recipe")
    assert result["answer"] == NO_ANSWER and result["chunks"] == []
    assert assistant.client.calls == []


@pytest.mark.parametrize("question", ["   ", "pump " * 500])
def test_rejects_bad_questions(assistant, question):
    with pytest.raises(ValueError):
        assistant.ask(question)
