"""Recommend exercises for a need, an athlete, or both.

1. The athlete's latest wellness scores and any injury set a maximum intensity (plain code).
2. Exercises above that limit, or needing equipment the coach lacks, are removed (plain code).
3. The closest remaining matches are found by embedding similarity.
4. Claude picks and explains the best ones. It can only choose from what is left.
"""

import csv
import logging
import os
from datetime import datetime
from functools import lru_cache

import anthropic

from db import read_only_engine
from embeddings import embed

logger = logging.getLogger(__name__)

CSV_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "exercises.csv")
MODEL = "claude-sonnet-4-6"
CANDIDATES = 20
INTENSITIES = ["low", "medium", "high"]
NO_EQUIPMENT = {"bodyweight", "none"}

# Demo thresholds on the 0-100 wellness scores. They are not clinical guidance.
RECOVERY_FATIGUE, RECOVERY_SLEEP = 45, 75
MODERATE_FATIGUE = 40

with open(CSV_PATH, newline="") as f:
    EXERCISES = list(csv.DictReader(f))
EQUIPMENT = sorted({e["equipment"] for e in EXERCISES} - NO_EQUIPMENT)

client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))

PICK_TOOL = {
    "name": "pick_exercises",
    "description": "Return the chosen exercises, best first.",
    "input_schema": {
        "type": "object",
        "properties": {
            "exercises": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "id": {"type": "string", "description": "Exercise ID, e.g. EX_001"},
                        "reason": {"type": "string", "description": "One short sentence for the coach"},
                    },
                    "required": ["id", "reason"],
                },
            }
        },
        "required": ["exercises"],
    },
}

PICK_SYSTEM = """You are a strength and conditioning coach choosing exercises from a fixed list.
Pick the exercises that best fit the request, best first.
- Match the body part, goal, injury and equipment in the request. Leave out anything that works against them.
- For an injury or rehab need, prefer exercises whose injury focus matches it.
- Return fewer than asked if the rest of the list does not fit.
- In each reason, use only facts given to you. Do not diagnose or promise recovery."""


def list_athletes() -> list[str]:
    with read_only_engine.connect() as conn:
        return [r[0] for r in conn.exec_driver_sql("SELECT name FROM athletes ORDER BY name")]


def athlete_snapshot(name: str) -> dict | None:
    """Position and latest wellness scores, or None if there is no such athlete."""
    with read_only_engine.connect() as conn:
        athlete = conn.exec_driver_sql(
            "SELECT athlete_id, name, position, team FROM athletes WHERE name = ?", (name,)
        ).mappings().first()
        if not athlete:
            return None
        wellness = conn.exec_driver_sql(
            "SELECT date, sleep_score, fatigue_score FROM wellness WHERE athlete_id = ?",
            (athlete["athlete_id"],),
        ).mappings().all()
    # Dates are M/D/YYYY text, so they have to be parsed to find the latest
    latest = max(wellness, key=lambda w: datetime.strptime(w["date"], "%m/%d/%Y"), default=None)
    return {
        "name": athlete["name"], "position": athlete["position"], "team": athlete["team"],
        "date": latest and latest["date"],
        "sleep_score": latest and latest["sleep_score"],
        "fatigue_score": latest and latest["fatigue_score"],
    }


def intensity_limit(athlete: dict | None, injuries: str) -> tuple[str, str]:
    """The highest intensity allowed, and why."""
    fatigue = athlete and athlete["fatigue_score"]
    sleep = athlete and athlete["sleep_score"]
    if fatigue is not None and fatigue >= RECOVERY_FATIGUE:
        return "low", f"Fatigue is {fatigue}, at or above {RECOVERY_FATIGUE}"
    if sleep is not None and sleep < RECOVERY_SLEEP:
        return "low", f"Sleep score is {sleep}, below {RECOVERY_SLEEP}"
    if injuries:
        return "medium", "High intensity is left out because an injury was entered"
    if fatigue is not None and fatigue >= MODERATE_FATIGUE:
        return "medium", f"Fatigue is {fatigue}, at or above {MODERATE_FATIGUE}"
    if athlete and fatigue is None:
        return "high", "No wellness data for this athlete, so no limit was applied"
    return "high", "No limit needed"


def allowed_exercises(max_intensity: str, equipment: list[str] | None) -> list[dict]:
    """equipment=None means anything is available; [] means bodyweight only."""
    levels = INTENSITIES[:INTENSITIES.index(max_intensity) + 1]
    return [
        e for e in EXERCISES
        if e["intensity"] in levels
        and (equipment is None or e["equipment"] in NO_EQUIPMENT.union(equipment))
    ]


@lru_cache(maxsize=1)
def _vectors() -> dict:
    texts = [
        f"{e['title']}. {e['description']}. {e['tags']}. {e['body_part']} body. "
        f"Focus: {e['injury_focus']}. {e['difficulty']}, {e['intensity']} intensity."
        for e in EXERCISES
    ]
    return dict(zip((e["id"] for e in EXERCISES), embed(texts)))


def search(query: str, pool: list[dict], top_k: int = CANDIDATES) -> list[dict]:
    vectors, target = _vectors(), embed([query])[0]
    return sorted(pool, key=lambda e: -float(vectors[e["id"]] @ target))[:top_k]


def pick(request: str, candidates: list[dict], top_n: int) -> list[dict]:
    listing = "\n".join(
        f"[{e['id']}] {e['title']}: {e['description']} (body: {e['body_part']}, level: {e['difficulty']}, "
        f"equipment: {e['equipment']}, focus: {e['injury_focus']}, intensity: {e['intensity']})"
        for e in candidates
    )
    message = client.messages.create(
        model=MODEL, max_tokens=1024, system=PICK_SYSTEM,
        tools=[PICK_TOOL], tool_choice={"type": "tool", "name": "pick_exercises"},
        messages=[{"role": "user", "content": f"{request}\n\nPick up to {top_n} from:\n{listing}"}],
    )
    chosen = next(b for b in message.content if b.type == "tool_use").input["exercises"]
    by_id = {e["id"]: e for e in candidates}
    picks = []
    for item in chosen:
        exercise = by_id.pop(item["id"], None)  # drops invented and repeated IDs
        if exercise:
            picks.append({**exercise, "reason": item["reason"]})
    return picks[:top_n]


def recommend(need: str = "", athlete: dict | None = None, injuries: str = "",
              equipment: list[str] | None = None, top_n: int = 5) -> dict:
    limit, limit_reason = intensity_limit(athlete, injuries)
    if not need:
        if injuries:
            need = f"Rehab and safe training around: {injuries}"
        elif limit == "low":
            need = "Recovery: gentle mobility, stretching and activation"
        else:
            need = f"Training for a football {athlete['position'].lower()}" if athlete else "General training"

    request = f"Request: {need}"
    if injuries:
        request += f"\nInjury or pain: {injuries}"
    if athlete:
        request += f"\nAthlete: {athlete['position']}"
        if athlete["fatigue_score"] is not None:
            request += (f", latest fatigue {athlete['fatigue_score']}/100 (higher is more tired), "
                        f"latest sleep {athlete['sleep_score']}/100 (higher is better)")

    candidates = search(f"{need} {injuries}", allowed_exercises(limit, equipment))
    ranked_by = "claude"
    try:
        picks = pick(request, candidates, top_n)
    except Exception:
        # The limits above were already applied, so the search order is still safe to show
        logger.exception("Exercise ranking failed, using search order")
        ranked_by = "search"
        picks = [{**e, "reason": ""} for e in candidates[:top_n]]
    return {
        "need": need, "athlete": athlete, "max_intensity": limit,
        "limit_reason": limit_reason, "ranked_by": ranked_by, "exercises": picks,
    }
