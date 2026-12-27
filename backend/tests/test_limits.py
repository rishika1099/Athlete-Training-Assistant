from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

import limits
import main
from limits import DAY, RateLimiter, visitor_ip


@pytest.fixture
def clock():
    return SimpleNamespace(t=0.0)


def make(clock, per_minute=2, per_day=3, total=5):
    return RateLimiter(per_minute, per_day, total, now=lambda: clock.t)


def test_minute_limit_clears(clock):
    r = make(clock)
    assert r.check("a") is None and r.check("a") is None
    assert "wait a minute" in r.check("a")
    assert r.check("b") is None
    clock.t = 60
    assert r.check("a") is None


def test_visitor_day_limit_clears(clock):
    r = make(clock, per_minute=99)
    assert [r.check("a") for _ in range(3)] == [None] * 3
    assert "today's limit" in r.check("a")
    clock.t = DAY
    assert r.check("a") is None
    assert len(r.everyone) == 1 and list(r.visitors) == ["a"]


def test_total_limit_covers_everyone(clock):
    r = make(clock)
    assert [r.check(str(i)) for i in range(5)] == [None] * 5
    assert "daily limit" in r.check("new visitor")


def test_faked_forwarded_address_is_ignored():
    request = SimpleNamespace(headers={"x-forwarded-for": "1.1.1.1, 9.9.9.9"}, client=None)
    assert visitor_ip(request) == "9.9.9.9"


@pytest.mark.parametrize("path,body", [("/query", {"question": "Hi"}), ("/recommend", {"need": "core"})])
def test_blocked_request_never_reaches_claude(monkeypatch, path, body):
    def boom(*a):
        raise AssertionError("Claude was called")
    monkeypatch.setattr(main, "classify_intent", boom)
    monkeypatch.setattr(main.exercises, "recommend", boom)
    monkeypatch.setattr(limits, "limiter", RateLimiter(0, 0, 0))
    response = TestClient(main.app).post(path, json=body)
    assert response.status_code == 429 and "daily limit" in response.json()["detail"]


def test_long_input_is_refused():
    client = TestClient(main.app)
    assert client.post("/query", json={"question": "x" * 501}).status_code == 422
    assert client.post("/recommend", json={"need": "x" * 301}).status_code == 422


def test_claude_errors_stay_private(monkeypatch):
    def fail(*a):
        raise RuntimeError("request_id secret detail")
    monkeypatch.setattr(main, "classify_intent", lambda q: {"intent": "query"})
    monkeypatch.setattr(main, "get_kpis", fail)
    response = TestClient(main.app).post("/query", json={"question": "Hi"})
    assert response.status_code == 502 and "secret" not in response.text
