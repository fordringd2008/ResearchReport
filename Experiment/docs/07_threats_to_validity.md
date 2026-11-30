# Threats to Validity

> Pick the most important 3–5 for the report (Section 4 "Limits" and Section 6). For each, say what the threat is and what we do about it.

## Construct validity (do we measure what we mean?)

| Threat | What we do |
|---|---|
| "Correct code" is only as good as the tests | ClassEval has hand-written tests (about 33 per class); we also report the share of tests passed, not only pass/fail |
| A and B may not really hold the same information | Built from the same fields by script; automatic check of every fact; hand check of 10 tasks by two authors |
| Our templates may make one form clearer than the other | Templates are fixed before the main run and published; the pilot fixes only technical problems |
| Consistency with 3 runs is a rough measure | Report it as an indication only; more runs are future work |

## Internal validity (is the input really the cause?)

| Threat | What we do |
|---|---|
| Prompt wording favours one input | Same prompt frame for all inputs; only `{INPUT}` changes |
| Environment problems (missing libraries) look like LLM errors | Reference solutions are run first; tasks that fail are removed |
| The LLM's randomness | 3 runs per task and input; paired tests across the same tasks |
| C and D get longer prompts or two calls | Reported as part of what the condition is; prompt lengths are logged |
| The model changes during the run | All runs are done in one or two days; the model version is recorded |

## External validity (can we generalise?)

| Threat | What we do |
|---|---|
| Only Python and class-level tasks | Stated as the scope |
| Only 50 of 100 ClassEval tasks | Random sample with a fixed seed; stated as a limit |
| Only one LLM | Stated as a limit; other models are future work |
| ClassEval tasks are small, not real systems | Stated as a limit; RealBench [8] covers repository level |
| Data leakage: the LLM may have seen ClassEval | Stated as a limit; a renamed-task check is future work |

## Conclusion validity (are the statistics sound?)

| Threat | What we do |
|---|---|
| Small sample (50 tasks), low statistical power | Report effect sizes and confidence intervals, not only p-values |
| Many tests at once | Holm correction for the 6 pairwise tests |
| Non-normal, bounded data | Non-parametric tests (Friedman, Wilcoxon) |
