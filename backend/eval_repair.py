"""Measure how often a retry fixes a broken query.

The model rarely writes broken SQL for this small schema, so eval.py alone says little about
retries. Here the first try is replaced with a query that is known to fail, and the model has
to recover from the error message in the tries it has left.

    python eval_repair.py
"""

from concurrent.futures import ThreadPoolExecutor

from benchmark import BENCHMARK
from db import read_only_engine, seed_database
from llm import generate_sql
from scoring import gold_results, is_correct
from sql_runner import run_with_retries

# question ID, what is wrong, the broken first try
FAULTS = [
    ("B23", "wrong column name", "SELECT a.team, SUM(g.sprint_dist) FROM sessions s JOIN athletes a ON s.athlete_id = a.athlete_id JOIN gps_metrics g ON s.session_id = g.session_id GROUP BY a.team"),
    ("B17", "wrong table name", "SELECT position, COUNT(*) FROM players GROUP BY position"),
    ("B32", "missing join", "SELECT a.position, AVG(w.sleep_score) FROM wellness w GROUP BY a.position"),
    ("B44", "ambiguous column", "SELECT name, SUM(duration_minutes) FROM sessions s JOIN athletes a ON s.athlete_id = a.athlete_id GROUP BY athlete_id"),
    ("B22", "function SQLite lacks", "SELECT session_type, DATE_TRUNC('day', session_date), AVG(duration_minutes) FROM sessions GROUP BY session_type"),
    ("B29", "Postgres cast", "SELECT AVG(fatigue_score)::numeric FROM wellness WHERE date = '1/5/2026'"),
    ("B48", "aggregate in WHERE", "SELECT a.name FROM sessions s JOIN athletes a ON s.athlete_id = a.athlete_id JOIN gps_metrics g ON s.session_id = g.session_id WHERE AVG(g.total_distance) > 9658 GROUP BY a.name"),
    ("B45", "syntax error", "SELECT a.team, SUM(s.duration_minutes FROM sessions s JOIN athletes a ON s.athlete_id = a.athlete_id WHERE s.session_type = 'Match' GROUP BY a.team"),
    ("B16", "two statements", "SELECT COUNT(*) FROM athletes; SELECT COUNT(*) FROM sessions"),
    ("B19", "blocked write", "DELETE FROM athletes WHERE position = 'Defender' AND team = 'B'"),
]


def run_fault(fault, gold) -> bool:
    case_id, label, broken_sql = fault
    test = next(c for c in BENCHMARK if c["id"] == case_id)

    def generate(failed_attempts):
        return generate_sql(test["question"], [], failed_attempts) if failed_attempts else broken_sql

    run = run_with_retries(generate, read_only_engine)
    assert run.attempts[0]["error"], f"{label}: the planted query was meant to fail"
    fixed = run.error is None and is_correct(run.rows, gold[case_id], test["mode"])
    print(f"{'FIXED' if fixed else 'NOT FIXED'} {case_id} {label}: {len(run.attempts)} tries | "
          f"{run.attempts[0]['error']}", flush=True)
    return fixed


def main():
    seed_database()
    gold = gold_results()
    with ThreadPoolExecutor(5) as pool:
        fixed = list(pool.map(lambda f: run_fault(f, gold), FAULTS))
    print(f"\nFixed with a correct answer: {sum(fixed)}/{len(fixed)}")


if __name__ == "__main__":
    main()
