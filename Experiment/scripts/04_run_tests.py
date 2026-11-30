"""Step 4 - run every generated class against its ClassEval tests.

Each class runs in a fresh Python process with a time limit. One result
file per generation is saved in outputs/test_results/<condition>/, and all
results are collected in outputs/test_results/all_results.csv.

Result status values
  ok            the code loaded and the tests ran (some may still fail)
  no_code       the LLM answer had no code (or the API call failed)
  syntax_error  the code is not valid Python
  load_error    the code is valid but crashed when loaded (e.g. missing import)
  timeout       the tests did not finish in time
  crash         the test process died

Usage
  python scripts/04_run_tests.py            # new generations only
  python scripts/04_run_tests.py --rerun    # run everything again
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import load_config, load_sample, method_of_test, p, read_json, run_class_against_tests, write_json  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--rerun", action="store_true")
    args = ap.parse_args()
    cfg = load_config()
    tasks = {t["task_id"]: t for t in load_sample(cfg)}
    gen_dir, res_dir = p(cfg, "generations"), p(cfg, "test_results")
    files = sorted(gen_dir.glob("*/*.json"))
    if not files:
        sys.exit("No generations found. Run 03_generate.py first.")

    rows = []
    for i, f in enumerate(files, 1):
        rec = read_json(f)
        task = tasks.get(rec["task_id"])
        if task is None:
            continue
        out = res_dir / rec["condition"] / f.name
        if out.exists() and not args.rerun:
            res = read_json(out)
        else:
            res = run_class_against_tests(rec.get("code"), task["test"], cfg["test_timeout_seconds"])
            res.update({"task_id": rec["task_id"], "condition": rec["condition"], "run": rec["run"]})
            write_json(out, res)
        # The expected test ids come from the reference check in step 1, so a class
        # that crashes before any test runs still counts all its tests as failed.
        expected = task.get("_reference_tests") or sorted(res["tests"])
        outcomes = {tid: res["tests"].get(tid, "not_run") for tid in expected}
        n_total = len(expected)
        n_pass = sum(v == "pass" for v in outcomes.values())
        # method-level: a method passes if all tests of its test class pass
        by_method: dict[str, list[bool]] = {}
        for tid, v in outcomes.items():
            m = method_of_test(tid, task) or tid.split(".")[0]
            by_method.setdefault(m, []).append(v == "pass")
        n_methods = len(task.get("methods_info", [])) or len(by_method) or 1
        methods_pass = sum(all(v) for k, v in by_method.items()
                           if k in {m.get("method_name") for m in task.get("methods_info", [])})
        rows.append({"task_id": rec["task_id"], "condition": rec["condition"], "run": rec["run"],
                     "status": res["status"], "tests_total": n_total, "tests_passed": n_pass,
                     "test_pass_rate": round(n_pass / n_total, 4) if n_total else 0.0,
                     "class_pass": int(res["status"] == "ok" and n_total > 0 and n_pass == n_total),
                     "methods_total": n_methods, "methods_passed": methods_pass,
                     "outcomes": json.dumps(outcomes)})
        print(f"\r  tested {i}/{len(files)}", end="", flush=True)
    print()
    with open(res_dir / "all_results.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    ok = sum(r["class_pass"] for r in rows)
    print(f"{len(rows)} classes tested; {ok} passed all their tests. "
          f"Saved {res_dir / 'all_results.csv'}. Next: python scripts/05_analyze.py")


if __name__ == "__main__":
    main()
