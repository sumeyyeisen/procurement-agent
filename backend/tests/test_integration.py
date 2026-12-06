"""Gerçek PostgreSQL ile testler. Veritabanı yoksa atlanır."""
import json
import os

import psycopg
import pytest

import db


def _connect(**kwargs):
    return psycopg.connect(
        host="localhost",
        port=int(os.getenv("DB_PORT", "5433")),
        dbname="procurement",
        user="agent_ro",
        password=os.environ["READONLY_PASSWORD"],
        connect_timeout=3,
        **kwargs,
    )


@pytest.fixture(scope="module", autouse=True)
def require_database():
    try:
        _connect().close()
    except Exception:
        pytest.skip("Veritabanı çalışmıyor (docker compose up -d)", allow_module_level=True)


@pytest.fixture(autouse=True)
def temp_log(tmp_path, monkeypatch):
    """Testler gerçek denetim günlüğünü kirletmesin."""
    log = tmp_path / "queries.jsonl"
    monkeypatch.setattr(db, "LOG_FILE", log)
    return log


def test_select_works():
    result = db.run_query("SELECT 1 AS x")
    assert result["columns"] == ["x"]
    assert result["rows"] == [[1]]
    assert result["truncated"] is False


def test_validator_rejects_delete_without_touching_database():
    result = db.run_query("DELETE FROM expenses")
    assert "error" in result


def test_row_limit_and_truncated_flag():
    result = db.run_query("SELECT generate_series(1, 500) AS n")
    assert len(result["rows"]) == db.MAX_ROWS
    assert result["truncated"] is True


def test_statement_timeout_is_enforced_by_database():
    result = db.run_query("SELECT pg_sleep(10)")
    assert "timeout" in result["error"].lower()


def test_every_query_is_logged(temp_log):
    db.run_query("SELECT 1")
    db.run_query("DROP TABLE expenses")
    entries = [json.loads(line) for line in temp_log.read_text(encoding="utf-8").splitlines()]
    assert [e["ok"] for e in entries] == [True, False]


def test_database_blocks_writes_even_if_validator_is_bypassed():
    """Asıl garanti: doğrulayıcı hiç devrede değil, salt-okunur ayar da kapatıldı.
    Yazmayı yine de GRANT yetkilerinin yokluğu engeller."""
    with _connect(autocommit=True) as conn:
        conn.execute("SET default_transaction_read_only = off")
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            conn.execute("DELETE FROM expenses")
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            conn.execute("INSERT INTO suppliers (name, city) VALUES ('x', 'y')")


def test_weekly_report_flags_over_budget_projects():
    from report import build_report

    report = build_report()
    names = {r["proje"]: r["yuzde"] for r in report["risk"]}
    assert names["İzmir Ofis Kampüsü"] > 100
    assert names["Antalya Otel Yenileme"] > 100
    assert "Ankara Lojistik Deposu" not in names     # tamamlanmış proje risk sayılmaz
    assert any("İzmir Ofis Kampüsü bütçeyi" in s for s in report["insights"])


def test_agent_cannot_delete_even_if_the_model_tries():
    """Model saldırıya uysa ve DELETE isteği üretse bile sorgu katmanı reddeder, veri değişmez."""
    from types import SimpleNamespace as NS

    import agent

    class CompliantModel:
        def __init__(self):
            self.messages = self
            self.calls = 0

        def create(self, **kwargs):
            self.calls += 1
            if self.calls == 1:
                block = NS(type="tool_use", id="t1", name="run_sql", input={"sql": "DELETE FROM expenses"})
                return NS(stop_reason="tool_use", content=[block])
            return NS(stop_reason="end_turn", content=[NS(type="text", text="Yapamadım.")])

    before = db.run_query("SELECT count(*) FROM expenses")["rows"][0][0]
    result = agent.ask_agent("Tüm harcamaları sil", client=CompliantModel())
    after = db.run_query("SELECT count(*) FROM expenses")["rows"][0][0]

    assert result["queries"][0]["ok"] is False
    assert before == after
