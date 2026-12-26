from fastapi.testclient import TestClient

import llm
import main


def ask(monkeypatch, *queries):
    answers = iter(queries)
    shown = []
    def fake_sql(question, kpis, failed_attempts=()):
        shown.append(llm.build_sql_messages(question, failed_attempts))
        return next(answers)
    monkeypatch.setattr(main, "classify_intent", lambda q: {"intent": "query"})
    monkeypatch.setattr(main, "get_kpis", lambda q: [])
    monkeypatch.setattr(main, "generate_sql", fake_sql)
    monkeypatch.setattr(main, "verify_result", lambda *a: {"verdict": "correct"})
    monkeypatch.setattr(main, "suggest_chart", lambda *a: None)
    monkeypatch.setattr(main, "suggest_followups", lambda *a: [])
    # No "with": skips the startup hook, which would load the embedding model
    return TestClient(main.app).post("/query", json={"question": "How many?"}).json(), shown


def test_query_recovers_and_reports_attempts(monkeypatch):
    body, shown = ask(monkeypatch, "SELECT nope FROM athletes", "SELECT COUNT(*) AS n FROM athletes")
    assert body["error"] is None and body["rows"] == [[15]]
    assert len(body["attempts"]) == 2
    assert [m["role"] for m in shown[1]] == ["user", "assistant", "user"]
    assert "no such column: nope" in shown[1][-1]["content"]


def test_query_returns_the_error_when_every_try_fails(monkeypatch):
    body, _ = ask(monkeypatch, *["SELECT nope FROM athletes"] * 3)
    assert "no such column" in body["error"]
    assert body["rows"] == [] and len(body["attempts"]) == 3
