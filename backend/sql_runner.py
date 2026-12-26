"""Generate, validate and run SQL, feeding any error back to the model to fix."""

from dataclasses import dataclass, field
from typing import Any, Callable, Optional

from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError

from validator import ValidationError, validate_sql

MAX_ATTEMPTS = 3


@dataclass
class QueryRun:
    sql: str = ""
    columns: list[str] = field(default_factory=list)
    rows: list[list[Any]] = field(default_factory=list)
    error: Optional[str] = None
    # One entry per try: {"sql": ..., "error": None or the message sent back to the model}
    attempts: list[dict] = field(default_factory=list)


def execute_sql(engine: Engine, sql: str) -> tuple[list[str], list[list[Any]]]:
    with engine.connect() as conn:
        # exec_driver_sql, not text(): text() would read ":word" inside a string as a parameter
        result = conn.exec_driver_sql(sql)
        return list(result.keys()), [list(row) for row in result.fetchall()]


def run_with_retries(
    generate: Callable[[list[dict]], str],
    engine: Engine,
    max_attempts: int = MAX_ATTEMPTS,
) -> QueryRun:
    """Call generate(failed_attempts) until its SQL runs, at most max_attempts times.

    Every attempt goes through the validator, so a retry can't loosen the safety rules.
    Errors raised by generate (for example an API failure) are not retried here.
    """
    run = QueryRun()
    for _ in range(max_attempts):
        run.sql = generate(run.attempts)
        try:
            run.sql = validate_sql(run.sql)
            run.columns, run.rows = execute_sql(engine, run.sql)
            run.error = None
        except ValidationError as e:
            run.error = f"SQL validation failed: {e}"
        except SQLAlchemyError as e:
            # .orig is the plain SQLite message, without SQLAlchemy's wrapper text
            run.error = f"Query error: {getattr(e, 'orig', None) or e}"
        run.attempts.append({"sql": run.sql, "error": run.error})
        if run.error is None:
            break
    return run
