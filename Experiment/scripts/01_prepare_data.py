"""Step 1 - get ClassEval, check it, and draw the random sample.

What it does
  1. Downloads ClassEval_data.json (or uses the copy in data/ if present).
  2. Runs every task's reference solution against its own tests on THIS
     machine. Tasks whose reference solution fails here (for example because
     a library such as python-docx is not installed) are dropped, so later
     failures are caused by the LLM and not by the environment.
  3. Draws a random sample of `sample_size` tasks with a fixed seed.
  4. Picks `manual_check_size` of the sampled tasks for the hand check.

Outputs (in data/)
  ClassEval_data.json        the full benchmark
  reference_check.csv        which tasks passed the reference check, and why not
  tasks_sample.json          the sampled tasks (used by all later steps)
  sample_ids.txt             the sampled task ids, one per line
  manual_check_ids.txt       the tasks to check by hand

Usage
  python scripts/01_prepare_data.py              # normal run
  python scripts/01_prepare_data.py --mock       # use the 3 mock tasks (smoke test)
"""
from __future__ import annotations

import argparse
import csv
import random
import shutil
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ROOT, load_config, p, read_json, run_class_against_tests, write_json  # noqa: E402


def get_data(cfg: dict, mock: bool) -> list[dict]:
    data_dir = p(cfg, "data")
    target = ROOT / cfg["classeval_file"]
    if mock:
        shutil.copy(ROOT / "mock" / "mock_classeval.json", target)
        print("Using mock data (3 tasks).")
    elif not target.exists():
        print(f"Downloading ClassEval from {cfg['classeval_url']} ...")
        try:
            urllib.request.urlretrieve(cfg["classeval_url"], target)
        except Exception as e:  # noqa: BLE001
            sys.exit(f"Download failed ({e}).\nDownload the file by hand from "
                     "https://github.com/FudanSELab/ClassEval (data/ClassEval_data.json) "
                     f"and save it as {target}")
    data = read_json(target)
    print(f"Loaded {len(data)} tasks from {target.relative_to(ROOT)}")
    return data


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mock", action="store_true", help="use the mock tasks")
    ap.add_argument("--config", default=None)
    args = ap.parse_args()
    cfg = load_config(args.config)
    data = get_data(cfg, args.mock)
    data_dir = p(cfg, "data")

    # 2. reference check
    rows, ok_tasks = [], []
    for i, task in enumerate(data, 1):
        res = run_class_against_tests(task["solution_code"], task["test"], cfg["test_timeout_seconds"])
        n = len(res["tests"])
        n_pass = sum(v == "pass" for v in res["tests"].values())
        ok = res["status"] == "ok" and n > 0 and n_pass == n
        rows.append({"task_id": task["task_id"], "class_name": task.get("class_name", ""),
                     "status": res["status"], "tests": n, "passed": n_pass, "usable": ok,
                     "error": (res.get("error") or "").splitlines()[-1][:200] if res.get("error") else ""})
        if ok:
            task["_reference_tests"] = sorted(res["tests"])  # test ids the code must pass
            ok_tasks.append(task)
        print(f"\r  reference check {i}/{len(data)}", end="", flush=True)
    print()
    with open(data_dir / "reference_check.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f"{len(ok_tasks)} of {len(data)} tasks pass their own tests on this machine "
          "(see data/reference_check.csv).")

    # 3. sample
    n = min(cfg["sample_size"], len(ok_tasks))
    if n < cfg["sample_size"]:
        print(f"WARNING: only {n} usable tasks, fewer than sample_size={cfg['sample_size']}.")
    rng = random.Random(cfg["random_seed"])
    sample = sorted(rng.sample(ok_tasks, n), key=lambda t: t["task_id"])
    write_json(data_dir / "tasks_sample.json", sample)
    (data_dir / "sample_ids.txt").write_text("\n".join(t["task_id"] for t in sample) + "\n")

    # 4. manual-check subset
    m = min(cfg["manual_check_size"], n)
    check = sorted(rng.sample([t["task_id"] for t in sample], m))
    (data_dir / "manual_check_ids.txt").write_text("\n".join(check) + "\n")
    print(f"Sampled {n} tasks (seed {cfg['random_seed']}); {m} chosen for the hand check.")


if __name__ == "__main__":
    main()
