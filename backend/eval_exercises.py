"""Score exercise recommendations against the hand-labelled lists in data/exercise_eval.json.

    python eval_exercises.py
"""

import json
import os
from concurrent.futures import ThreadPoolExecutor

from exercises import CANDIDATES, EXERCISES, recommend, search

PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "exercise_eval.json")
TOP_N = 8


def main():
    with open(PATH) as f:
        cases = json.load(f)["queries"]
    found = [{e["id"] for e in search(c["query"], EXERCISES)} for c in cases]  # also loads the model once
    with ThreadPoolExecutor(5) as pool:
        results = list(pool.map(lambda c: recommend(c["query"], top_n=TOP_N), cases))

    totals = [0.0, 0.0, 0.0]
    for case, candidates, result in zip(cases, found, results):
        assert result["ranked_by"] == "claude", "Claude ranking failed, so these scores would mislead"
        expected, got = set(case["expected_ids"]), {e["id"] for e in result["exercises"]}
        hits = len(expected & got)
        scores = (len(expected & candidates) / len(expected), hits / max(len(got), 1), hits / len(expected))
        totals = [t + s for t, s in zip(totals, scores)]
        print(f"{case['query']:<32} search recall@{CANDIDATES} {scores[0]:.2f}  "
              f"precision {scores[1]:.2f}  recall {scores[2]:.2f}  returned {len(got)}")
    print("Mean: search recall {:.2f}, precision {:.2f}, recall {:.2f}".format(*(t / len(cases) for t in totals)))


if __name__ == "__main__":
    main()
