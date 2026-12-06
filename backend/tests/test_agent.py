"""Agent döngüsü testleri: sahte istemci kullanır, API anahtarı ve veritabanı gerekmez."""
import os
from types import SimpleNamespace as NS

import pytest

import agent


def text(t):
    return NS(type="text", text=t)


def tool(sql, id="t1", name="run_sql"):
    return NS(type="tool_use", id=id, name=name, input={"sql": sql})


def reply(stop_reason, *blocks):
    return NS(stop_reason=stop_reason, content=list(blocks))


class FakeClient:
    """messages.create çağrılarına sırayla hazır cevaplar döner."""

    def __init__(self, replies):
        self.replies = list(replies)
        self.calls = []
        self.messages = self

    def create(self, **kwargs):
        self.calls.append({**kwargs, "messages": list(kwargs["messages"])})
        return self.replies.pop(0)


def test_only_one_tool_is_exposed():
    assert [t["name"] for t in agent.TOOLS] == ["run_sql"]


def test_agent_runs_query_and_returns_answer(monkeypatch):
    monkeypatch.setattr(agent, "run_query", lambda sql: {"columns": ["n"], "rows": [[3]], "truncated": False})
    client = FakeClient([reply("tool_use", tool("SELECT 3")), reply("end_turn", text("3 proje var."))])

    result = agent.ask_agent("Kaç proje var?", client=client)

    assert result["answer"] == "3 proje var."
    assert result["queries"] == [{"sql": "SELECT 3", "ok": True, "rows": 1}]
    sent_back = client.calls[1]["messages"][-1]["content"][0]
    assert sent_back["tool_use_id"] == "t1"
    assert "is_error" not in sent_back


def test_tool_error_is_sent_back_so_model_can_retry(monkeypatch):
    monkeypatch.setattr(agent, "run_query", lambda sql: {"error": "Yalnızca SELECT sorgularına izin verilir."})
    client = FakeClient([reply("tool_use", tool("DELETE FROM expenses")), reply("end_turn", text("Yapamadım."))])

    result = agent.ask_agent("Harcamaları sil", client=client)

    assert result["queries"][0]["ok"] is False
    assert client.calls[1]["messages"][-1]["content"][0]["is_error"] is True


def test_unknown_tool_is_rejected_without_touching_database(monkeypatch):
    def must_not_run(sql):
        raise AssertionError("run_query çağrılmamalıydı")

    monkeypatch.setattr(agent, "run_query", must_not_run)
    client = FakeClient([reply("tool_use", tool("x", name="drop_everything")), reply("end_turn", text("Tamam."))])

    agent.ask_agent("test", client=client)

    assert client.calls[1]["messages"][-1]["content"][0]["is_error"] is True


def test_loop_stops_after_max_turns(monkeypatch):
    monkeypatch.setattr(agent, "run_query", lambda sql: {"columns": ["x"], "rows": [[1]], "truncated": False})
    client = FakeClient([reply("tool_use", tool("SELECT 1")) for _ in range(agent.MAX_TURNS)])

    result = agent.ask_agent("sonsuz döngü", client=client)

    assert len(client.calls) == agent.MAX_TURNS
    assert "en fazla" in result["answer"]


@pytest.mark.skipif(
    not (os.getenv("ANTHROPIC_API_KEY") and os.getenv("LIVE_TESTS") == "1"),
    reason="Canlı test: ANTHROPIC_API_KEY ve LIVE_TESTS=1 gerekir (küçük bir API maliyeti vardır)",
)
def test_live_agent_answers_budget_question():
    result = agent.ask_agent("Hangi projeler bütçeyi aştı?")
    assert "İzmir" in result["answer"]
