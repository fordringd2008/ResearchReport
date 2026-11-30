"""Step 2 - turn each ClassEval skeleton into the four inputs.

For every sampled task this script writes, in outputs/inputs/<task_id>/:
  A.txt    natural-language requirements (plain text)
  B.puml   UML class model in PlantUML (same information as A)
  C.txt    A and B together
  facts.json  the list of facts both A and B must contain
(Condition D starts from A.txt; its model is made by the LLM in step 3.)

Both A and B are filled from the SAME parsed skeleton by fixed templates,
so they hold the same information and differ only in form (RQ1a).

It also writes:
  outputs/inputs/equivalence_auto.csv   automatic check: is every fact in A and in B?
  outputs/inputs/equivalence_manual.csv checklist for the two authors (hand check)

Usage
  python scripts/02_build_inputs.py
"""
from __future__ import annotations

import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (clean_docstring, load_config, load_sample, p, parse_constructor,  # noqa: E402
                    parse_method, write_json)


# ------------------------------------------------------------------ parse
def parse_task(task: dict) -> dict:
    ctor = parse_constructor(task.get("class_constructor", ""))
    methods = []
    for m in task.get("methods_info", []):
        info = parse_method(m["method_description"])
        info["name"] = info["name"] or m.get("method_name")
        methods.append(info)
    return {
        "class_name": task["class_name"],
        "purpose": " ".join(clean_docstring(task.get("class_description", "")).split()),
        "imports": [s.strip() for s in task.get("import_statement", []) if s.strip()],
        "ctor_params": ctor["params"],
        "ctor_description": ctor["description"],
        "ctor_param_docs": ctor["param_docs"],
        "fields": ctor["fields"],
        "methods": methods,
    }


def sig(params) -> str:
    return ", ".join(f"{n} = {d}" if d is not None else n for n, d in params)


# ------------------------------------------------------------------ condition A
def render_text(t: dict) -> str:
    L = [f"Requirements for the Python class `{t['class_name']}`", "",
         "1. Purpose", t["purpose"] or "(no description given)", "",
         "2. Imports the code may use"]
    L += [f"- {s}" for s in t["imports"]] or ["- none"]
    L += ["", "3. Creating an object"]
    if t["ctor_params"]:
        L.append("The constructor takes these parameters:")
        for n, d in t["ctor_params"]:
            line = f"- `{n}`"
            if t["ctor_param_docs"].get(n):
                line += f": {t['ctor_param_docs'][n]}"
            if d is not None:
                line += f" (default value {d})"
            L.append(line)
    else:
        L.append("The constructor takes no parameters.")
    if t["ctor_description"]:
        L.append(t["ctor_description"])
    if t["fields"]:
        L.append("When an object is created, it sets up these attributes:")
        L += [f"- `{n}`, starting value: {v}" for n, v in t["fields"]]
    L += ["", "4. Methods"]
    for i, m in enumerate(t["methods"], 1):
        L += ["", f"4.{i} Method `{m['name']}`"]
        if m["params"]:
            L.append("Parameters:")
            for n, d in m["params"]:
                line = f"- `{n}`"
                doc = m["param_docs"].get(n.lstrip("*"))
                if doc:
                    line += f": {doc}"
                if d is not None:
                    line += f" (default value {d})"
                L.append(line)
        else:
            L.append("Parameters: none")
        L.append(f"Returns: {m['return_doc'] or 'nothing stated'}")
        L.append(f"Behaviour: {m['description'] or 'not stated'}")
        if m["examples"]:
            L.append("Examples:")
            L += [f"    {e}" for e in m["examples"]]
    return "\n".join(L).rstrip() + "\n"


# ------------------------------------------------------------------ condition B
def render_plantuml(t: dict) -> str:
    c = t["class_name"]
    L = ["@startuml", f"class {c} {{"]
    for n, v in t["fields"]:
        L.append(f"  + {n} = {v}")
    L.append("  --")
    L.append(f"  + <<create>> {c}({sig(t['ctor_params'])})")
    for m in t["methods"]:
        L.append(f"  + {m['name']}({sig(m['params'])})")
    L.append("}")
    L += [f"note top of {c}", f"  Purpose: {t['purpose'] or '(no description given)'}"]
    L.append("  Imports: " + ("; ".join(t["imports"]) if t["imports"] else "none"))
    if t["ctor_description"]:
        L.append(f"  Constructor: {t['ctor_description']}")
    for n, _ in t["ctor_params"]:
        if t["ctor_param_docs"].get(n):
            L.append(f"  constructor {n}: {t['ctor_param_docs'][n]}")
    L.append("end note")
    for m in t["methods"]:
        L.append(f"note right of {c}::{m['name']}")
        for n, _ in m["params"]:
            doc = m["param_docs"].get(n.lstrip("*"))
            if doc:
                L.append(f"  {n}: {doc}")
        L.append(f"  returns: {m['return_doc'] or 'nothing stated'}")
        L.append(f"  behaviour: {m['description'] or 'not stated'}")
        if m["examples"]:
            L.append("  examples:")
            L += [f"    {e}" for e in m["examples"]]
        L.append("end note")
    L.append("@enduml")
    return "\n".join(L) + "\n"


def render_both(a: str, b: str) -> str:
    return ("Text description:\n" + a + "\nUML class model (PlantUML):\n" + b)


# ------------------------------------------------------------------ equivalence
def facts(t: dict) -> list[tuple[str, str]]:
    """Every piece of information that must appear in both A and B."""
    F = [("class name", t["class_name"])]
    if t["purpose"]:
        F.append(("purpose", t["purpose"]))
    F += [("import", s) for s in t["imports"]]
    for n, d in t["ctor_params"]:
        F.append(("constructor parameter", n))
        if d is not None:
            F.append(("constructor default", d))
        if t["ctor_param_docs"].get(n):
            F.append(("constructor parameter doc", t["ctor_param_docs"][n]))
    if t["ctor_description"]:
        F.append(("constructor description", t["ctor_description"]))
    for n, v in t["fields"]:
        F += [("field", n), ("field start value", v)]
    for m in t["methods"]:
        F.append(("method", m["name"]))
        for n, d in m["params"]:
            F.append((f"{m['name']} parameter", n))
            if d is not None:
                F.append((f"{m['name']} default", d))
            if m["param_docs"].get(n.lstrip("*")):
                F.append((f"{m['name']} parameter doc", m["param_docs"][n.lstrip('*')]))
        if m["return_doc"]:
            F.append((f"{m['name']} return", m["return_doc"]))
        if m["description"]:
            F.append((f"{m['name']} behaviour", m["description"]))
        F += [(f"{m['name']} example", e) for e in m["examples"]]
    return F


def main() -> None:
    cfg = load_config()
    tasks = load_sample(cfg)
    out = p(cfg, "inputs")
    manual_ids = set()
    mfile = p(cfg, "data") / "manual_check_ids.txt"
    if mfile.exists():
        manual_ids = set(mfile.read_text().split())

    auto_rows, manual_rows = [], []
    for task in tasks:
        t = parse_task(task)
        a, b = render_text(t), render_plantuml(t)
        d = out / task["task_id"]
        d.mkdir(parents=True, exist_ok=True)
        (d / "A.txt").write_text(a, encoding="utf-8")
        (d / "B.puml").write_text(b, encoding="utf-8")
        (d / "C.txt").write_text(render_both(a, b), encoding="utf-8")
        F = facts(t)
        write_json(d / "facts.json", [{"type": k, "value": v} for k, v in F])
        miss_a = [f"{k}: {v}" for k, v in F if v not in a]
        miss_b = [f"{k}: {v}" for k, v in F if v not in b]
        auto_rows.append({"task_id": task["task_id"], "class_name": t["class_name"],
                          "facts": len(F), "missing_in_A": len(miss_a), "missing_in_B": len(miss_b),
                          "words_A": len(a.split()), "words_B": len(b.split()),
                          "details": " | ".join(miss_a + ["B> " + x for x in miss_b])[:500]})
        if task["task_id"] in manual_ids:
            for k, v in F:
                manual_rows.append({"task_id": task["task_id"], "fact_type": k, "fact": v[:200],
                                    "in_A_reviewer1 (y/n)": "", "in_B_reviewer1 (y/n)": "",
                                    "in_A_reviewer2 (y/n)": "", "in_B_reviewer2 (y/n)": "",
                                    "same_meaning_in_A_and_B (y/n)": "", "notes": ""})

    for name, rows in (("equivalence_auto.csv", auto_rows), ("equivalence_manual.csv", manual_rows)):
        if rows:
            with open(out / name, "w", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
                w.writeheader()
                w.writerows(rows)

    bad = [r for r in auto_rows if r["missing_in_A"] or r["missing_in_B"]]
    print(f"Built inputs for {len(tasks)} tasks in {out}.")
    print(f"Automatic equivalence check: {len(tasks) - len(bad)} tasks complete, {len(bad)} with gaps "
          "(see equivalence_auto.csv).")
    print(f"Hand-check sheet: {len(manual_rows)} facts from {len(manual_ids)} tasks "
          "(equivalence_manual.csv).")


if __name__ == "__main__":
    main()
