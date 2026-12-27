import os
import sys
import tempfile

# Set before db.py is imported: tests use their own database file, never athletes.db.
BACKEND = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.environ["DB_PATH"] = os.path.join(tempfile.mkdtemp(), "test db.sqlite")
os.environ["CSV_DIR"] = os.path.join(BACKEND, "data")
os.environ.setdefault("ANTHROPIC_API_KEY", "not-a-real-key")
sys.path.insert(0, BACKEND)

import pytest


@pytest.fixture(scope="session", autouse=True)
def database():
    import db
    db.seed_database()
    db.create_feedback_table()


@pytest.fixture(autouse=True)
def fresh_limits(monkeypatch):
    import limits
    monkeypatch.setattr(limits, "limiter", limits.RateLimiter(100, 100, 100))
