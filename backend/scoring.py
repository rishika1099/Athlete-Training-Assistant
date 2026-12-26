"""Compare a query's results with the reference results."""

import os
import sqlite3

import pandas as pd

from benchmark import BENCHMARK

DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")


def gold_results() -> dict[str, list[tuple]]:
    """Run every reference query on a fresh in-memory copy of the CSVs."""
    conn = sqlite3.connect(":memory:")
    for table in ("athletes", "sessions", "gps_metrics", "wellness"):
        pd.read_csv(os.path.join(DATA_DIR, f"{table}.csv")).to_sql(table, conn, index=False)
    results = {c["id"]: conn.execute(c["gold"]).fetchall() for c in BENCHMARK}
    conn.close()
    return results


def same_value(got, want) -> bool:
    if isinstance(want, (int, float)):
        if not isinstance(got, (int, float)):
            return False
        # Allow normal rounding: whole metres for large values, 1 decimal, 2 below 1.
        size = abs(want)
        if isinstance(want, int):
            tolerance = 1e-6
        elif size >= 1000:
            tolerance = 0.501
        elif size >= 1:
            tolerance = 0.0501
        else:
            tolerance = 0.00501
        return abs(got - want) <= tolerance
    return str(got).strip().lower() == str(want).strip().lower()


def _same_rows(got: list[tuple], want: list[tuple], ordered: bool) -> bool:
    if len(got) != len(want):
        return False
    def same(a, b):
        return all(same_value(x, y) for x, y in zip(a, b))
    if ordered:
        return all(same(a, b) for a, b in zip(got, want))
    left = list(got)
    for row in want:
        match = next((i for i, candidate in enumerate(left) if same(candidate, row)), None)
        if match is None:
            return False
        left.pop(match)
    return True


def is_correct(rows: list, gold: list[tuple], mode: str) -> bool:
    """True if some choice of result columns reproduces the reference rows.

    Extra columns are fine, and column names are ignored. Extra or missing rows are wrong,
    except that "top" allows extra rows after the reference ones.
    """
    if mode == "top":
        rows = rows[:len(gold)]
    if not rows or len(rows) != len(gold):
        return False
    ordered = mode in ("top", "ordered")
    width = len(rows[0])

    def search(chosen: list[int]) -> bool:
        if len(chosen) == len(gold[0]):
            return True
        for col in range(width):
            if col in chosen:
                continue
            columns = chosen + [col]
            got = [tuple(row[c] for c in columns) for row in rows]
            if _same_rows(got, [row[:len(columns)] for row in gold], ordered) and search(columns):
                return True
        return False

    return search([])
