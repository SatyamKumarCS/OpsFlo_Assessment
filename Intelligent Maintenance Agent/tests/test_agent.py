"""Tests use a scripted fake model, so they need no API key or network."""

import json
import sqlite3
from pathlib import Path

import pytest
from openai.types.chat import ChatCompletion, ChatCompletionMessage
from streamlit.testing.v1 import AppTest

from maintenance_agent import db
from maintenance_agent.agent import MAX_TURNS, AgentError, MaintenanceAgent

ROOT = Path(__file__).resolve().parents[1]
GOOD = {"category": "Mechanical", "priority": "Medium", "reasoning": "Bearing wear."}


def tool_call(name, args, call_id="call_1"):
    arguments = args if isinstance(args, str) else json.dumps(args)
    return {"id": call_id, "type": "function", "function": {"name": name, "arguments": arguments}}


def reply(*calls, content=None):
    message = ChatCompletionMessage(role="assistant", content=content, tool_calls=list(calls) or None)
    choice = {"index": 0, "finish_reason": "stop", "message": message}
    return ChatCompletion(id="x", object="chat.completion", created=0, model="fake", choices=[choice])


class FakeClient:
    def __init__(self, *replies):
        self.replies = list(replies)
        self.requests = []
        self.chat = self
        self.completions = self

    def create(self, **kwargs):
        self.requests.append(list(kwargs["messages"]))
        return self.replies.pop(0)


@pytest.fixture
def path(tmp_path):
    return str(tmp_path / "test.db")


def test_saves_and_returns_assessment(path):
    client = FakeClient(reply(tool_call("save_assessment", {**GOOD, "equipment_id": " p-101 "})))
    result = MaintenanceAgent(client, "fake", path).process("  P-101 is noisy  ")

    assert result["category"] == "Mechanical"
    assert result["priority"] == "Medium"
    assert result["equipment_id"] == "P-101"
    assert result["complaint"] == "P-101 is noisy"
    assert db.recent(path) == [result]


def test_history_is_given_to_the_model(path):
    db.save(path, complaint="old fault", equipment_id="P-101", category="Mechanical",
            priority="Low", reasoning="r", model="fake")
    client = FakeClient(
        reply(tool_call("lookup_history", {"equipment_id": "p-101"})),
        reply(tool_call("save_assessment", GOOD, "call_2")),
    )
    MaintenanceAgent(client, "fake", path).process("P-101 is noisy again")

    tool_message = client.requests[1][-1]
    assert tool_message["role"] == "tool"
    assert json.loads(tool_message["content"])["history"][0]["complaint"] == "old fault"


@pytest.mark.parametrize("bad", [
    {**GOOD, "category": "Plumbing"},
    {**GOOD, "priority": "Urgent"},
    {**GOOD, "reasoning": "  "},
    "not json",
    "[]",
])
def test_invalid_save_is_rejected_then_retried(path, bad):
    client = FakeClient(
        reply(tool_call("save_assessment", bad)),
        reply(tool_call("save_assessment", GOOD, "call_2")),
    )
    MaintenanceAgent(client, "fake", path).process("noisy pump")

    assert "error" in json.loads(client.requests[1][-1]["content"])
    assert len(db.recent(path)) == 1


def test_gives_up_without_saving(path):
    client = FakeClient(*[reply(content="It is mechanical.") for _ in range(MAX_TURNS)])
    with pytest.raises(AgentError):
        MaintenanceAgent(client, "fake", path).process("noisy pump")
    assert db.recent(path) == []


@pytest.mark.parametrize("complaint", ["   ", "x" * 2001])
def test_rejects_bad_input_before_calling_the_model(path, complaint):
    client = FakeClient()
    with pytest.raises(ValueError):
        MaintenanceAgent(client, "fake", path).process(complaint)
    assert client.requests == []


def test_database_rejects_values_outside_the_lists(path):
    with pytest.raises(sqlite3.IntegrityError):
        db.save(path, complaint="c", equipment_id=None, category="Other",
                priority="Low", reasoning="r", model="fake")


def test_app_reports_missing_configuration(path, monkeypatch):
    monkeypatch.setenv("DATABASE_PATH", path)
    for key in ("LLM_API_KEY", "LLM_BASE_URL", "LLM_MODEL"):
        monkeypatch.setenv(key, "")  # set, so a real .env cannot override it
    app = AppTest.from_file(str(ROOT / "app.py")).run()
    app.text_area[0].input("noisy pump")
    app.button[0].click().run()

    assert not app.exception
    assert "LLM_API_KEY" in app.error[0].value
