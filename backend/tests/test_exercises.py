import numpy as np
import pytest
from fastapi.testclient import TestClient

import exercises
import main

api = TestClient(main.app)


@pytest.fixture(autouse=True)
def no_model(monkeypatch):
    """Skip the embedding model and the API; keep every rule that runs in plain code."""
    monkeypatch.setattr(exercises, "embed", lambda texts: np.ones((len(texts), 2)))
    exercises._vectors.cache_clear()
    def first(request, candidates, top_n):
        return [{**e, "reason": "ok"} for e in candidates[:top_n]]
    monkeypatch.setattr(exercises, "pick", first)
    yield
    exercises._vectors.cache_clear()


def athlete(fatigue, sleep):
    return {"name": "X", "position": "Forward", "fatigue_score": fatigue, "sleep_score": sleep}


@pytest.mark.parametrize("who, injuries, expected", [
    (athlete(45, 90), "", "low"),
    (athlete(10, 74), "", "low"),
    (athlete(50, 90), "sore knee", "low"),
    (athlete(40, 90), "", "medium"),
    (athlete(10, 90), "sore knee", "medium"),
    (athlete(39, 75), "", "high"),
    (athlete(None, None), "", "high"),
    (None, "", "high"),
])
def test_intensity_limit(who, injuries, expected):
    assert exercises.intensity_limit(who, injuries)[0] == expected


def test_filters_by_intensity_and_equipment():
    low = exercises.allowed_exercises("low", None)
    assert {e["intensity"] for e in low} == {"low"}
    bodyweight = exercises.allowed_exercises("high", [])
    assert {e["equipment"] for e in bodyweight} == {"bodyweight", "none"}
    assert {e["equipment"] for e in exercises.allowed_exercises("high", ["band"])} == {"band", "bodyweight", "none"}
    assert len(exercises.allowed_exercises("high", None)) == 60


def test_snapshot_uses_the_latest_date():
    snapshot = exercises.athlete_snapshot("William Garcia")
    assert (snapshot["date"], snapshot["fatigue_score"], snapshot["sleep_score"]) == ("1/5/2026", 50, 73)
    assert exercises.athlete_snapshot("Jacob Young")["fatigue_score"] is None
    assert exercises.athlete_snapshot("Nobody") is None


def test_tired_athlete_only_gets_low_intensity():
    body = api.post("/recommend", json={"athlete": "William Garcia", "need": "explosive sprint work"}).json()
    assert body["max_intensity"] == "low" and "50" in body["limit_reason"]
    assert body["exercises"] and {e["intensity"] for e in body["exercises"]} == {"low"}


def test_falls_back_to_search_when_claude_fails(monkeypatch):
    def broken(*_):
        raise RuntimeError("API down")
    monkeypatch.setattr(exercises, "pick", broken)
    body = api.post("/recommend", json={"athlete": "William Garcia"}).json()
    assert body["ranked_by"] == "search"
    assert len(body["exercises"]) == 5 and {e["intensity"] for e in body["exercises"]} == {"low"}


def test_bad_requests():
    assert api.post("/recommend", json={}).status_code == 400
    assert api.post("/recommend", json={"athlete": "Nobody"}).status_code == 404


def test_athletes_endpoint():
    body = api.get("/athletes").json()
    assert len(body["athletes"]) == 15 and "band" in body["equipment"]


def test_pick_drops_invented_and_repeated_ids(monkeypatch):
    monkeypatch.undo()
    class Block:
        type = "tool_use"
        input = {"exercises": [{"id": i, "reason": "r"} for i in ("EX_999", "EX_001", "EX_001")]}
    class Client:
        class messages:
            create = staticmethod(lambda **_: type("M", (), {"content": [Block]}))
    monkeypatch.setattr(exercises, "client", Client)
    assert [e["id"] for e in exercises.pick("x", exercises.EXERCISES, 5)] == ["EX_001"]
