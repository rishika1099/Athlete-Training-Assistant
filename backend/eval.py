"""Run the 50-question benchmark against a running API and write a report.

    python eval.py [--workers 4] [--url http://localhost:8000] [--ids B08,B30]

An answer passes only if its rows match the reference query's rows (see scoring.py).
"""

import argparse
import json
import os
import statistics
import sys
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

import requests

from benchmark import BENCHMARK
from scoring import gold_results, is_correct

HERE = os.path.dirname(os.path.abspath(__file__))
JSON_PATH = os.path.join(HERE, "eval_report.json")
MD_PATH = os.path.join(HERE, "..", "eval_report.md")


def run_case(url: str, test: dict, gold: list[tuple]) -> dict:
    start = time.time()
    data, error = {}, None
    try:
        resp = requests.post(f"{url}/query", json={"question": test["question"]}, timeout=180)
        data = resp.json()
        if not resp.ok:
            error = f"HTTP {resp.status_code}: {data.get('detail')}"
        elif data.get("needs_clarification"):
            error = "asked for clarification"
        else:
            error = data.get("error")
    except (requests.RequestException, ValueError) as e:
        error = f"{type(e).__name__}: {e}"

    attempts = data.get("attempts") or []
    kpi_ids = [k["kpi_id"] for k in data.get("kpis_retrieved") or []]
    result = {
        "id": test["id"], "question": test["question"], "tags": test["tags"],
        "in_prompt": test["in_prompt"],
        "passed": not error and is_correct(data.get("rows", []), gold, test["mode"]),
        "error": error,
        "latency_s": round(time.time() - start, 1),
        "attempts": attempts,
        "kpi_hit": test["kpi"] in kpi_ids if test["kpi"] else None,
        "verdict": (data.get("verification") or {}).get("verdict"),
        "sql": data.get("sql", ""), "rows": data.get("rows", []), "expected": gold,
    }
    print(f"{'PASS' if result['passed'] else 'FAIL'} {test['id']} {result['latency_s']}s "
          f"tries={len(attempts)} {test['question'][:60]}{' | ' + error if error else ''}", flush=True)
    return result


def ratio(results: list[dict], key="passed") -> str:
    hits = sum(bool(r[key]) for r in results)
    return f"{hits}/{len(results)} ({100 * hits / len(results):.0f}%)" if results else "n/a"


def write_report(results: list[dict], workers: int) -> str:
    retried = [r for r in results if len(r["attempts"]) > 1]
    latencies = [r["latency_s"] for r in results]
    verdicts = Counter(r["verdict"] or "none" for r in results)
    lines = [
        "# Athlete Training Assistant evaluation report", "",
        f"**Run:** {datetime.now():%Y-%m-%d %H:%M}, {len(results)} questions, {workers} at a time", "",
        "A question passes only if the returned rows match a hand-written reference query.", "",
        "| Metric | Value |", "|---|---|",
        f"| Correct answers | {ratio(results)} |",
        f"| Not in the prompt's examples | {ratio([r for r in results if not r['in_prompt']])} |",
        f"| In the prompt's examples | {ratio([r for r in results if r['in_prompt']])} |",
        f"| Questions that needed a retry | {len(retried)} |",
        f"| Retried questions that ran in the end | {ratio([dict(r, ran=not r['error']) for r in retried], 'ran')} |",
        f"| Expected KPI in top 3 | {ratio([r for r in results if r['kpi_hit'] is not None], 'kpi_hit')} |",
        f"| Median latency | {statistics.median(latencies):.1f}s |",
        f"| Max latency | {max(latencies):.1f}s |",
        f"| Verifier verdicts | {', '.join(f'{k}: {v}' for k, v in verdicts.most_common())} |",
        "", "## By tag", "", "| Tag | Correct |", "|---|---|",
    ]
    for tag in sorted({t for r in results for t in r["tags"]}):
        lines.append(f"| {tag} | {ratio([r for r in results if tag in r['tags']])} |")
    lines += ["", "## Every question", "",
              "| ID | Question | Result | Tries | Latency | Verifier |", "|---|---|---|---|---|---|"]
    for r in results:
        lines.append(f"| {r['id']} | {r['question']} | {'pass' if r['passed'] else '**fail**'} | "
                     f"{len(r['attempts'])} | {r['latency_s']}s | {r['verdict'] or 'none'} |")
    failures = [r for r in results if not r["passed"]]
    if failures:
        lines += ["", "## Failures", ""]
        for r in failures:
            lines += [f"**{r['id']}** {r['question']}", "", f"- Expected: `{r['expected'][:5]}`",
                      f"- Got: `{r['error'] or r['rows'][:5]}`", "", "```sql", r["sql"], "```", ""]
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://localhost:8000")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--ids", help="comma-separated question IDs; prints results, writes no report")
    args = parser.parse_args()

    try:
        requests.get(f"{args.url}/health", timeout=30).raise_for_status()
    except requests.RequestException as e:
        sys.exit(f"Backend not reachable at {args.url}: {e}")

    cases = [c for c in BENCHMARK if not args.ids or c["id"] in args.ids.split(",")]
    gold = gold_results()
    with ThreadPoolExecutor(args.workers) as pool:
        results = list(pool.map(lambda c: run_case(args.url, c, gold[c["id"]]), cases))

    print(f"\nCorrect: {ratio(results)}")
    if not args.ids:
        with open(JSON_PATH, "w") as f:
            json.dump(results, f, indent=2)
        with open(MD_PATH, "w") as f:
            f.write(write_report(results, args.workers))
        print("Wrote eval_report.md and backend/eval_report.json")


if __name__ == "__main__":
    main()
