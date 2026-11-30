"""Shared helpers for the ClassEval input-form experiment.

All scripts import this module. It reads config.yaml, knows where every
folder is, and contains the code that runs a Python class against its
ClassEval tests.
"""
from __future__ import annotations

import ast
import json
import os
import re
import subprocess
import sys
import tempfile
import textwrap
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent  # the Experiment folder


# ------------------------------------------------------------------ config
def load_config(path: str | None = None) -> dict:
    cfg_path = Path(path) if path else ROOT / "config.yaml"
    with open(cfg_path, encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    return cfg


def p(cfg: dict, key: str) -> Path:
    """Absolute path of a folder named in config.paths, created if missing."""
    path = ROOT / cfg["paths"][key]
    path.mkdir(parents=True, exist_ok=True)
    return path


# ------------------------------------------------------------------ json
def read_json(path: Path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def write_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)


def load_sample(cfg: dict) -> list[dict]:
    path = p(cfg, "data") / "tasks_sample.json"
    if not path.exists():
        sys.exit("data/tasks_sample.json not found. Run 01_prepare_data.py first.")
    return read_json(path)


# ------------------------------------------------------------------ text helpers
CODE_BLOCK = re.compile(r"```(?:python|py)?\s*\n(.*?)```", re.S | re.I)
UML_BLOCK = re.compile(r"```(?:plantuml|puml|uml)?\s*\n(.*?)```", re.S | re.I)


def extract_code(text: str) -> str | None:
    """Return the Python code from an LLM answer (largest ```python block)."""
    if not text:
        return None
    blocks = CODE_BLOCK.findall(text)
    if blocks:
        return max(blocks, key=len).strip()
    # No fences: accept the answer if it looks like a class definition
    if re.search(r"^\s*class\s+\w+", text, re.M):
        return text.strip()
    return None


def extract_plantuml(text: str) -> str | None:
    if not text:
        return None
    m = re.search(r"@startuml.*?@enduml", text, re.S)
    if m:
        return m.group(0).strip()
    blocks = UML_BLOCK.findall(text)
    return max(blocks, key=len).strip() if blocks else None


def clean_docstring(text: str) -> str:
    """Remove triple quotes and common indentation from a docstring string."""
    if not text:
        return ""
    t = text.strip()
    for q in ('"""', "'''"):
        if t.startswith(q):
            t = t[3:]
        if t.endswith(q):
            t = t[:-3]
    return textwrap.dedent(t).strip()


def parse_method(method_description: str) -> dict:
    """Split a ClassEval method_description (def line + docstring) into parts.

    Returns name, params [(name, default)], description, param_docs {name: text},
    return_doc, examples (list of lines).
    """
    src = textwrap.dedent(method_description).rstrip()
    tree = None
    for candidate in (src, src + "\n    pass"):
        try:
            tree = ast.parse(candidate)
            break
        except SyntaxError:
            continue
    info = {"name": None, "params": [], "description": "", "param_docs": {},
            "return_doc": "", "examples": [], "raw": method_description}
    if tree is None or not tree.body or not isinstance(tree.body[0], ast.FunctionDef):
        info["description"] = clean_docstring(method_description)
        return info
    fn = tree.body[0]
    info["name"] = fn.name
    args = fn.args.args
    defaults = [None] * (len(args) - len(fn.args.defaults)) + list(fn.args.defaults)
    for a, d in zip(args, defaults):
        if a.arg == "self":
            continue
        info["params"].append((a.arg, ast.unparse(d) if d is not None else None))
    if fn.args.vararg:
        info["params"].append(("*" + fn.args.vararg.arg, None))
    if fn.args.kwarg:
        info["params"].append(("**" + fn.args.kwarg.arg, None))
    d = split_doc(ast.get_docstring(fn) or "")
    info.update(d)
    return info


def split_doc(doc: str) -> dict:
    """Split a docstring into description, :param docs, :return doc and >>> examples."""
    desc_lines, examples, param_docs, return_doc = [], [], {}, ""
    in_example = False
    for line in (doc or "").splitlines():
        s = line.strip()
        m_param = re.match(r":param\s+(\w+)\s*:(.*)", s)
        m_ret = re.match(r":returns?\s*:(.*)", s)
        if m_param:
            param_docs[m_param.group(1)] = m_param.group(2).strip()
            in_example = False
        elif m_ret:
            return_doc = m_ret.group(1).strip()
            in_example = False
        elif s.startswith(">>>") or (in_example and s):
            examples.append(s)
            in_example = True
        elif s:
            desc_lines.append(s)
            in_example = False
        else:
            in_example = False
    return {"description": " ".join(desc_lines), "param_docs": param_docs,
            "return_doc": return_doc, "examples": examples}


def parse_constructor(class_constructor: str) -> dict:
    """Get constructor parameters, fields and their initial values."""
    out = {"params": [], "fields": [], "description": "", "param_docs": {}}
    src = textwrap.dedent(class_constructor or "")
    try:
        tree = ast.parse(src)
    except SyntaxError:
        try:
            tree = ast.parse(src + "\n        pass")
        except SyntaxError:
            return out
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == "__init__":
            args = node.args.args
            defaults = [None] * (len(args) - len(node.args.defaults)) + list(node.args.defaults)
            for a, d in zip(args, defaults):
                if a.arg != "self":
                    out["params"].append((a.arg, ast.unparse(d) if d is not None else None))
            d = split_doc(ast.get_docstring(node) or "")
            out["description"], out["param_docs"] = d["description"], d["param_docs"]
            for stmt in ast.walk(node):
                if isinstance(stmt, (ast.Assign, ast.AnnAssign)):
                    targets = stmt.targets if isinstance(stmt, ast.Assign) else [stmt.target]
                    for t in targets:
                        if isinstance(t, ast.Attribute) and isinstance(t.value, ast.Name) and t.value.id == "self":
                            value = ast.unparse(stmt.value) if stmt.value is not None else "None"
                            out["fields"].append((t.attr, value))
    return out


# ------------------------------------------------------------------ test runner
RUNNER = r'''
import json, sys, unittest, importlib, traceback
out_path = sys.argv[1]
result = {"status": "ok", "tests": {}, "error": None}
try:
    mod = importlib.import_module("candidate")
except SyntaxError as e:
    result["status"] = "syntax_error"; result["error"] = repr(e)
except BaseException as e:
    result["status"] = "load_error"; result["error"] = traceback.format_exc()[-1500:]
else:
    class R(unittest.TestResult):
        def addSuccess(self, test): result["tests"][test.id()] = "pass"
        def addFailure(self, test, err): result["tests"][test.id()] = "fail"
        def addError(self, test, err): result["tests"][test.id()] = "error"
        def addSkip(self, test, reason): result["tests"][test.id()] = "skip"
        def addExpectedFailure(self, test, err): result["tests"][test.id()] = "pass"
        def addUnexpectedSuccess(self, test): result["tests"][test.id()] = "fail"
    suite = unittest.defaultTestLoader.loadTestsFromModule(mod)
    suite.run(R())
with open(out_path, "w") as f:
    json.dump(result, f)
'''


def run_class_against_tests(code: str, test_code: str, timeout: int) -> dict:
    """Run `code` + ClassEval `test_code` in a fresh process and return results.

    Result: {"status": ok|syntax_error|load_error|timeout|no_code|crash,
             "tests": {test_id: pass|fail|error|skip}, "error": str|None}
    """
    if not code:
        return {"status": "no_code", "tests": {}, "error": None}
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        (tmp / "candidate.py").write_text(code + "\n\n\n" + test_code, encoding="utf-8")
        (tmp / "runner.py").write_text(RUNNER, encoding="utf-8")
        out = tmp / "result.json"
        try:
            proc = subprocess.run([sys.executable, "runner.py", str(out)], cwd=tmp,
                                  capture_output=True, text=True, timeout=timeout,
                                  env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1",
                                       "MPLBACKEND": "Agg"})
        except subprocess.TimeoutExpired:
            return {"status": "timeout", "tests": {}, "error": f"over {timeout}s"}
        if out.exists():
            res = json.loads(out.read_text())
            # Test ids start with the module name; keep only Class.method
            res["tests"] = {k.split(".", 1)[-1]: v for k, v in res["tests"].items()}
            return res
        return {"status": "crash", "tests": {}, "error": (proc.stderr or "")[-1500:]}


def method_of_test(test_id: str, task: dict) -> str | None:
    """Map 'ShoppingCartTestAddItem.test_x' to the method it tests."""
    test_class = test_id.split(".")[0]
    for m in task.get("methods_info", []):
        if m.get("test_class") == test_class:
            return m.get("method_name")
    return None
