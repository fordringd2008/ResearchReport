"""Step 3 - ask the LLM to write each class under each input condition.

For every task x condition x run it saves one JSON record in
outputs/generations/<condition>/<task_id>__run<k>.json with the exact
prompt(s), the raw answer(s), the extracted code, the model name, settings,
time, token use and any error. Records that already exist are skipped, so
you can stop the script and start it again at any time.

Condition D makes two calls: (1) requirements text A -> PlantUML model,
(2) that model -> code. Both calls are stored in the same record.

Usage
  export OPENAI_API_KEY=...            (or the variable named in config.yaml)
  python scripts/03_generate.py                    # all tasks, conditions, runs
  python scripts/03_generate.py --limit 3          # first 3 tasks only (pilot)
  python scripts/03_generate.py --conditions A B   # only some conditions
  python scripts/03_generate.py --provider mock    # no API: smoke test
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import random
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ROOT, extract_code, extract_plantuml, load_config, load_sample, p, write_json  # noqa: E402

PROMPTS = ROOT / "prompts"


# ------------------------------------------------------------------ LLM clients
class OpenAICompatible:
    def __init__(self, llm: dict):
        self.llm = llm
        key_env = llm.get("api_key_env", "OPENAI_API_KEY")
        self.key = os.environ.get(key_env, "")
        if not self.key and "localhost" not in llm["base_url"]:
            sys.exit(f"Set the API key first:  export {key_env}=...")
        self.url = llm["base_url"].rstrip("/") + "/chat/completions"

    def chat(self, system: str, user: str, seed_hint: str) -> dict:
        body = {"model": self.llm["model"],
                "messages": [{"role": "system", "content": system},
                             {"role": "user", "content": user}],
                "temperature": self.llm["temperature"],
                self.llm.get("max_tokens_field", "max_tokens"): self.llm["max_tokens"]}
        # Extra provider-specific fields from config.yaml (llm.extra_body), e.g. DeepSeek "thinking"
        body.update(self.llm.get("extra_body") or {})
        data = json.dumps(body).encode()
        headers = {"Content-Type": "application/json"}
        if self.key:
            headers["Authorization"] = f"Bearer {self.key}"
        last_err = None
        for attempt in range(self.llm.get("max_retries", 5)):
            t0 = time.time()
            try:
                req = urllib.request.Request(self.url, data=data, headers=headers, method="POST")
                with urllib.request.urlopen(req, timeout=self.llm.get("timeout_seconds", 120)) as r:
                    out = json.loads(r.read().decode())
                return {"text": out["choices"][0]["message"]["content"] or "",
                        "usage": out.get("usage", {}), "model_reported": out.get("model"),
                        "latency_s": round(time.time() - t0, 2)}
            except urllib.error.HTTPError as e:
                last_err = f"HTTP {e.code}: {e.read().decode(errors='ignore')[:300]}"
                if e.code not in (408, 409, 429, 500, 502, 503, 504):
                    break
            except Exception as e:  # noqa: BLE001
                last_err = repr(e)
            time.sleep(min(60, 2 ** attempt + random.random()))
        raise RuntimeError(last_err)


class Mock:
    """No API. Returns the reference solution, broken on purpose ~35% of the
    time, so every later step (tests, statistics, charts) can be tried."""

    def __init__(self, tasks: list[dict]):
        self.by_class = {t["class_name"]: t for t in tasks}

    def chat(self, system: str, user: str, seed_hint: str) -> dict:
        rnd = random.Random(int(hashlib.md5(seed_hint.encode()).hexdigest(), 16))
        matches = [c for c in self.by_class if c in user]
        task = self.by_class[max(matches, key=len)]
        if "PlantUML" in user and "Turn the requirements" in user:
            puml = (ROOT / "outputs" / "inputs" / task["task_id"] / "B.puml").read_text()
            return {"text": f"```plantuml\n{puml}```", "usage": {}, "model_reported": "mock", "latency_s": 0}
        code = task["solution_code"]
        if rnd.random() < 0.35:  # break one return statement
            lines = code.splitlines()
            idx = [i for i, l in enumerate(lines) if l.strip().startswith("return ")]
            if idx:
                i = rnd.choice(idx)
                lines[i] = lines[i].split("return")[0] + "return None"
            code = "\n".join(lines)
        return {"text": f"```python\n{code}\n```", "usage": {}, "model_reported": "mock", "latency_s": 0}


# ------------------------------------------------------------------ one job
def run_job(client, task: dict, cond: str, run: int, cfg: dict, out_file: Path) -> str:
    system = (PROMPTS / "system.txt").read_text().strip()
    code_tpl = (PROMPTS / "code_from_input.txt").read_text()
    step1_tpl = (PROMPTS / "d_step1_model.txt").read_text()
    inp_dir = ROOT / cfg["paths"]["inputs"] / task["task_id"]
    rec = {"task_id": task["task_id"], "class_name": task["class_name"], "condition": cond, "run": run,
           "model": cfg["llm"]["model"], "provider": cfg["llm"]["provider"],
           "temperature": cfg["llm"]["temperature"],
           "started_utc": datetime.now(timezone.utc).isoformat(), "calls": [], "code": None,
           "generated_model": None, "error": None}
    seed = f"{task['task_id']}|{cond}|{run}"
    try:
        if cond == "D":
            a = (inp_dir / "A.txt").read_text()
            prompt1 = step1_tpl.replace("{INPUT}", a)
            r1 = client.chat(system, prompt1, seed + "|1")
            rec["calls"].append({"step": "requirements_to_model", "prompt": prompt1, **r1})
            model = extract_plantuml(r1["text"])
            rec["generated_model"] = model
            if not model:
                raise RuntimeError("no PlantUML model in step-1 answer")
            spec = model
        else:
            fname = {"A": "A.txt", "B": "B.puml", "C": "C.txt"}[cond]
            spec = (inp_dir / fname).read_text()
        prompt = code_tpl.replace("{INPUT}", spec)
        r = client.chat(system, prompt, seed)
        rec["calls"].append({"step": "input_to_code", "prompt": prompt, **r})
        rec["code"] = extract_code(r["text"])
        if not rec["code"]:
            rec["error"] = "no code block in answer"
    except Exception as e:  # noqa: BLE001
        rec["error"] = str(e)
    rec["finished_utc"] = datetime.now(timezone.utc).isoformat()
    write_json(out_file, rec)
    return f"{cond} {task['task_id']} run{run}: " + ("ok" if rec["code"] else f"ERROR {rec['error']}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=None, help="only the first N tasks")
    ap.add_argument("--conditions", nargs="+", default=None)
    ap.add_argument("--runs", type=int, default=None)
    ap.add_argument("--provider", default=None, help="override llm.provider (e.g. mock)")
    ap.add_argument("--redo-errors", action="store_true", help="run again the records that had errors")
    args = ap.parse_args()

    cfg = load_config()
    if args.provider:
        cfg["llm"]["provider"] = args.provider
        if args.provider == "mock":
            cfg["llm"]["model"] = "mock"
    tasks = load_sample(cfg)[: args.limit]
    conds = args.conditions or cfg["conditions"]
    runs = args.runs or cfg["runs_per_condition"]
    gen_dir = p(cfg, "generations")
    client = Mock(tasks) if cfg["llm"]["provider"] == "mock" else OpenAICompatible(cfg["llm"])

    jobs = []
    for task in tasks:
        for cond in conds:
            for run in range(1, runs + 1):
                f = gen_dir / cond / f"{task['task_id']}__run{run}.json"
                if f.exists():
                    if not args.redo_errors:
                        continue
                    if json.loads(f.read_text()).get("code"):
                        continue
                jobs.append((task, cond, run, f))
    print(f"{len(jobs)} generations to do ({len(tasks)} tasks x {len(conds)} conditions x {runs} runs, "
          f"existing ones skipped). Model: {cfg['llm']['model']}")
    workers = 1 if cfg["llm"]["provider"] == "mock" else cfg["llm"].get("parallel_requests", 4)
    done = 0
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = [ex.submit(run_job, client, t, c, r, cfg, f) for t, c, r, f in jobs]
        for fut in as_completed(futs):
            done += 1
            print(f"[{done}/{len(jobs)}] {fut.result()}")
    print("Finished. Next: python scripts/04_run_tests.py")


if __name__ == "__main__":
    main()
