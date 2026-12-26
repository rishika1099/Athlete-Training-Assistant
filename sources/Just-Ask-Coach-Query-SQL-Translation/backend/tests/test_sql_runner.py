import pytest
from sqlalchemy.exc import OperationalError

import db
from sql_runner import execute_sql, run_with_retries

GOOD = "SELECT COUNT(*) FROM athletes"
BAD = "SELECT nope FROM athletes"


def scripted(*queries):
    """A fake model that returns these queries in turn and records what it was shown."""
    seen = []
    def generate(failed_attempts):
        seen.append([dict(a) for a in failed_attempts])
        return queries[len(seen) - 1]
    return generate, seen


def test_good_query_runs_once():
    generate, seen = scripted(GOOD)
    run = run_with_retries(generate, db.read_only_engine)
    assert run.error is None and run.rows == [[15]]
    assert len(seen) == 1


def test_error_is_sent_back_and_fixed():
    generate, seen = scripted(BAD, GOOD)
    run = run_with_retries(generate, db.read_only_engine)
    assert run.error is None and run.rows == [[15]]
    assert "no such column: nope" in seen[1][0]["error"]
    assert [bool(a["error"]) for a in run.attempts] == [True, False]


def test_stops_after_three_tries():
    generate, seen = scripted(BAD, BAD, BAD, GOOD)
    run = run_with_retries(generate, db.read_only_engine)
    assert "no such column" in run.error
    assert len(seen) == 3 and run.rows == []


def test_retry_still_goes_through_the_validator():
    generate, _ = scripted(BAD, "DELETE FROM athletes", "DROP TABLE athletes")
    run = run_with_retries(generate, db.read_only_engine)
    assert "Only SELECT" in run.error
    assert execute_sql(db.read_only_engine, GOOD)[1] == [[15]]


def test_model_failure_is_not_swallowed():
    def generate(_):
        raise RuntimeError("API down")
    with pytest.raises(RuntimeError):
        run_with_retries(generate, db.read_only_engine)


def test_colon_in_a_string_is_not_a_parameter():
    assert execute_sql(db.read_only_engine, "SELECT 'at :noon'")[1] == [["at :noon"]]


@pytest.mark.parametrize("sql", [
    "INSERT INTO athletes VALUES (99, 'X', 'Forward', 'A')",
    "UPDATE athletes SET team = 'B'",
    "DELETE FROM athletes",
    "DROP TABLE athletes",
    "CREATE TABLE t (x)",
])
def test_read_only_connection_refuses_writes(sql):
    # Straight to the database, skipping the validator
    with pytest.raises(OperationalError, match="readonly"):
        with db.read_only_engine.begin() as conn:
            conn.exec_driver_sql(sql)


def test_feedback_can_still_be_written():
    db.log_feedback("q", "s", "correct", 1)
    assert execute_sql(db.read_only_engine, "SELECT COUNT(*) FROM query_feedback")[1] == [[1]]
