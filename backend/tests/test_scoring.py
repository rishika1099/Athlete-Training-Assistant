from benchmark import BENCHMARK
from scoring import gold_results, is_correct


def test_benchmark_is_well_formed():
    assert len(BENCHMARK) == 50
    assert len({c["id"] for c in BENCHMARK}) == len({c["question"] for c in BENCHMARK}) == 50
    assert {c["mode"] for c in BENCHMARK} <= {"set", "ordered", "top"}


def test_every_reference_query_returns_rows_and_passes_itself():
    gold = gold_results()
    for c in BENCHMARK:
        rows = gold[c["id"]]
        assert rows and all(v is not None for row in rows for v in row), c["id"]
        assert is_correct([list(r) for r in rows], rows, c["mode"]), c["id"]


def test_extra_columns_order_and_rounding_are_accepted():
    gold = [("A", 10466.667), ("B", 0.627)]
    assert is_correct([["x", 0.63, "b"], ["y", 10467, "a"]], gold, "set")


def test_wrong_values_and_row_counts_are_rejected():
    gold = [("A", 10), ("B", 20)]
    assert not is_correct([["A", 20], ["B", 10]], gold, "set")
    assert not is_correct([["A", 10]], gold, "set")
    assert not is_correct([["A", 10], ["B", 20], ["C", 5]], gold, "set")
    assert not is_correct([], gold, "set")


def test_order_modes():
    gold = [("A",), ("B",)]
    assert not is_correct([["B"], ["A"]], gold, "ordered")
    assert is_correct([["A"], ["B"], ["C"]], gold, "top")
    assert not is_correct([["C"], ["A"], ["B"]], gold, "top")
