"""Step 5 - compute the measures, run the statistics and draw the charts.

Reads outputs/test_results/all_results.csv and writes to outputs/results/:
  per_task.csv          one row per task x condition (pass@1, test pass rate, consistency)
  summary.csv           one row per condition (means and 95% bootstrap intervals)
  status_counts.csv     how often each result status happened, per condition
  stats_friedman.csv    Friedman test over the four conditions (+ Kendall's W)
  stats_pairwise.csv    Wilcoxon signed-rank tests for each pair, Holm-corrected, with effect sizes
  results_report.md     ready-to-edit text and tables for Sections 5/6 of the report
  fig_pass1.png         class-level pass@1 by condition
  fig_test_rate.png     share of tests passed by condition
  fig_consistency.png   consistency by condition
  fig_status.png        result status by condition

Measures (per task and condition, over the k runs)
  pass@1          share of runs whose class passes ALL tests (= c / n)
  test_pass_rate  mean share of tests passed
  method_rate     mean share of methods whose tests all pass
  consistency     share of run pairs that give the same pass/fail result on every test (RQ1b)

Usage
  python scripts/05_analyze.py
"""
from __future__ import annotations

import itertools
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from scipy import stats  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import load_config, p  # noqa: E402

LABELS = {"A": "A: Text", "B": "B: Model", "C": "C: Both", "D": "D: Pipeline"}
ALPHA = 0.05


def consistency(outcome_lists: list[dict]) -> float:
    if len(outcome_lists) < 2:
        return np.nan
    pairs = list(itertools.combinations(outcome_lists, 2))
    return float(np.mean([a == b for a, b in pairs]))


def bootstrap_ci(x: np.ndarray, n_boot: int = 5000, seed: int = 1) -> tuple[float, float]:
    x = np.asarray(x, dtype=float)
    x = x[~np.isnan(x)]
    if len(x) == 0:
        return (np.nan, np.nan)
    rng = np.random.default_rng(seed)
    means = rng.choice(x, size=(n_boot, len(x)), replace=True).mean(axis=1)
    return float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))


def holm(pvals: list[float]) -> list[float]:
    m = len(pvals)
    order = np.argsort(pvals)
    adj = np.empty(m)
    running = 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (m - rank) * pvals[i]))
        adj[i] = running
    return adj.tolist()


def wilcoxon_pair(x: np.ndarray, y: np.ndarray) -> dict:
    d = x - y
    nz = d[d != 0]
    out = {"n_pairs": len(d), "n_nonzero": len(nz), "median_diff": float(np.median(d)),
           "mean_diff": float(np.mean(d))}
    if len(nz) == 0:
        out.update({"W": np.nan, "p": 1.0, "rank_biserial": 0.0})
        return out
    res = stats.wilcoxon(x, y, zero_method="wilcox", alternative="two-sided")
    ranks = stats.rankdata(np.abs(nz))
    w_plus, w_minus = ranks[nz > 0].sum(), ranks[nz < 0].sum()
    out.update({"W": float(res.statistic), "p": float(res.pvalue),
                "rank_biserial": float((w_plus - w_minus) / (w_plus + w_minus))})
    return out


def size_word(r: float) -> str:
    r = abs(r)
    return "negligible" if r < 0.1 else "small" if r < 0.3 else "medium" if r < 0.5 else "large"


def bar(ax, summary: pd.DataFrame, col: str, title: str, ylabel: str) -> None:
    x = np.arange(len(summary))
    lo = summary[col] - summary[col + "_ci_low"]
    hi = summary[col + "_ci_high"] - summary[col]
    ax.bar(x, summary[col], yerr=[lo, hi], capsize=6, color="#4C72B0", edgecolor="black", linewidth=0.6)
    ax.set_xticks(x, [LABELS.get(c, c) for c in summary["condition"]])
    ax.set_ylim(0, 1.05)
    ax.set_ylabel(ylabel)
    ax.set_title(title)
    for i, v in enumerate(summary[col]):
        ax.text(i - 0.2, max(v / 2, 0.04), f"{v:.2f}", ha="center", va="center", fontsize=10,
                color="white" if v > 0.12 else "black", fontweight="bold")
    ax.spines[["top", "right"]].set_visible(False)


def main() -> None:
    cfg = load_config()
    res_file = p(cfg, "test_results") / "all_results.csv"
    if not res_file.exists():
        sys.exit("all_results.csv not found. Run 04_run_tests.py first.")
    out = p(cfg, "results")
    df = pd.read_csv(res_file)
    df["method_rate"] = df["methods_passed"] / df["methods_total"].clip(lower=1)
    conds = [c for c in cfg["conditions"] if c in set(df["condition"])]
    # model name as recorded in the generations (not just the config)
    gen_files = sorted(p(cfg, "generations").glob("*/*.json"))
    model_used = json.loads(gen_files[0].read_text()).get("model", cfg["llm"]["model"]) if gen_files else cfg["llm"]["model"]

    # ---------- per task x condition
    rows = []
    for (task, cond), g in df.groupby(["task_id", "condition"]):
        rows.append({"task_id": task, "condition": cond, "runs": len(g),
                     "pass1": g["class_pass"].mean(), "test_pass_rate": g["test_pass_rate"].mean(),
                     "method_rate": g["method_rate"].mean(),
                     "consistency": consistency([json.loads(o) for o in g["outcomes"]])})
    per_task = pd.DataFrame(rows)
    per_task.to_csv(out / "per_task.csv", index=False)

    # keep tasks that have results for every condition (paired data)
    wide = {m: per_task.pivot(index="task_id", columns="condition", values=m)[conds].dropna()
            for m in ["pass1", "test_pass_rate", "method_rate", "consistency"]}
    n_tasks = len(wide["pass1"])

    # ---------- summary
    srows = []
    for c in conds:
        r = {"condition": c, "label": LABELS.get(c, c), "tasks": int(wide["pass1"][c].notna().sum()),
             "classes": int((df["condition"] == c).sum())}
        for m in ["pass1", "test_pass_rate", "method_rate", "consistency"]:
            vals = wide[m][c].values
            r[m] = float(np.nanmean(vals))
            r[m + "_ci_low"], r[m + "_ci_high"] = bootstrap_ci(vals)
        srows.append(r)
    summary = pd.DataFrame(srows)
    summary.round(4).to_csv(out / "summary.csv", index=False)

    status = pd.crosstab(df["condition"], df["status"])
    status.to_csv(out / "status_counts.csv")

    # ---------- statistics
    frows, prows = [], []
    for m in ["pass1", "test_pass_rate", "consistency"]:
        w = wide[m]
        if len(conds) >= 3 and len(w) >= 2:
            try:
                chi2, pval = stats.friedmanchisquare(*[w[c].values for c in conds])
            except ValueError:
                chi2, pval = np.nan, 1.0  # all values identical
            kendall_w = chi2 / (len(w) * (len(conds) - 1)) if not np.isnan(chi2) else 0.0
            frows.append({"measure": m, "n_tasks": len(w), "k_conditions": len(conds),
                          "chi2": chi2, "p": pval, "kendall_W": kendall_w,
                          "significant": bool(pval < ALPHA)})
        pair_res = []
        for a, b in itertools.combinations(conds, 2):
            r = wilcoxon_pair(w[a].values, w[b].values)
            r.update({"measure": m, "pair": f"{a} vs {b}", "mean_first": float(w[a].mean()),
                      "mean_second": float(w[b].mean())})
            pair_res.append(r)
        adj = holm([r["p"] for r in pair_res])
        for r, pa in zip(pair_res, adj):
            r["p_holm"] = pa
            r["significant"] = bool(pa < ALPHA)
            r["effect"] = size_word(r["rank_biserial"])
        prows += pair_res
    fr = pd.DataFrame(frows)
    pw = pd.DataFrame(prows)[["measure", "pair", "n_pairs", "n_nonzero", "mean_first", "mean_second",
                              "mean_diff", "median_diff", "W", "p", "p_holm", "rank_biserial",
                              "effect", "significant"]]
    fr.round(4).to_csv(out / "stats_friedman.csv", index=False)
    pw.round(4).to_csv(out / "stats_pairwise.csv", index=False)

    # ---------- charts
    for col, fname, title, ylab in [("pass1", "fig_pass1.png", "Class-level pass@1 by input", "pass@1"),
                                    ("test_pass_rate", "fig_test_rate.png", "Share of tests passed", "share of tests"),
                                    ("consistency", "fig_consistency.png", "Consistency across runs (RQ1b)",
                                     "share of identical run pairs")]:
        fig, ax = plt.subplots(figsize=(6, 4))
        bar(ax, summary, col, title, ylab)
        ax.text(0.99, -0.18, f"n = {n_tasks} tasks; bars = mean, lines = 95% bootstrap interval",
                transform=ax.transAxes, ha="right", fontsize=7)
        fig.tight_layout()
        fig.savefig(out / fname, dpi=200)
        plt.close(fig)
    fig, ax = plt.subplots(figsize=(6, 4))
    status.loc[conds].plot(kind="bar", stacked=True, ax=ax, colormap="tab20c", edgecolor="black", linewidth=0.4)
    ax.set_xticklabels([LABELS.get(c, c) for c in conds], rotation=0)
    ax.set_ylabel("generated classes")
    ax.set_title("Result status by input")
    ax.legend(fontsize=7, frameon=False)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(out / "fig_status.png", dpi=200)
    plt.close(fig)

    # ---------- markdown report
    try:
        import tabulate  # noqa: F401
        md_table = lambda f: f.to_markdown(index=False)  # noqa: E731
    except ImportError:
        md_table = lambda f: "```\n" + f.to_string(index=False) + "\n```"  # noqa: E731

    s_show = summary[["label", "tasks", "classes", "pass1", "pass1_ci_low", "pass1_ci_high",
                      "test_pass_rate", "method_rate", "consistency"]].round(3)
    best = summary.sort_values("pass1", ascending=False).iloc[0]
    lines = ["# Experiment results (auto-generated)", "",
             f"Model: `{model_used}` | temperature {cfg['llm']['temperature']} | "
             f"{cfg['runs_per_condition']} runs per task and input | {n_tasks} tasks with complete data", "",
             "## Table 1. Results by input condition", "", md_table(s_show), "",
             "pass1 = class-level pass@1; ci = 95% bootstrap interval over tasks; consistency = share of run pairs "
             "with the same pass/fail result on every test.", "",
             "## Table 2. Friedman test (do the four inputs differ?)", "", md_table(fr.round(4)), "",
             "## Table 3. Pairwise Wilcoxon signed-rank tests (Holm-corrected)", "",
             md_table(pw[pw["measure"] == "pass1"].round(4)), "",
             "## Table 4. Result status counts", "", md_table(status.reset_index()), "",
             "## Draft sentences (check and rewrite in your own words)", ""]
    f_p1 = fr[fr["measure"] == "pass1"]
    if len(f_p1):
        f = f_p1.iloc[0]
        lines.append(f"- Input {LABELS[best['condition']]} gave the highest class-level pass@1 "
                     f"({best['pass1']:.2f}). A Friedman test {'found' if f['significant'] else 'did not find'} "
                     f"a significant difference between the four inputs "
                     f"(chi2 = {f['chi2']:.2f}, p = {f['p']:.3f}, Kendall's W = {f['kendall_W']:.2f}).")
    for _, r in pw[(pw["measure"] == "pass1") & (pw["significant"])].iterrows():
        lines.append(f"- {r['pair']}: mean difference {r['mean_diff']:+.2f}, p (Holm) = {r['p_holm']:.3f}, "
                     f"rank-biserial r = {r['rank_biserial']:.2f} ({r['effect']} effect).")
    f_c = fr[fr["measure"] == "consistency"]
    if len(f_c):
        f = f_c.iloc[0]
        lines.append(f"- For RQ1b, consistency {'differed' if f['significant'] else 'did not differ'} "
                     f"significantly between inputs (chi2 = {f['chi2']:.2f}, p = {f['p']:.3f}).")
    lines += ["", "Figures: fig_pass1.png, fig_test_rate.png, fig_consistency.png, fig_status.png", ""]
    (out / "results_report.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"Analysed {len(df)} classes from {n_tasks} tasks. Results in {out}")
    print(s_show.to_string(index=False))


if __name__ == "__main__":
    main()
