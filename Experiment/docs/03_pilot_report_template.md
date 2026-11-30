# Template: Section 5 — Pilot Study (about 300 words)

> Replace everything in [brackets]. Keep the four parts; each part is one short paragraph. Write in your own words (the AI Usage Declaration must say how this template was used).

---

**5 Pilot Study**

**Aim.** Before the main study, we ran a small pilot to test that the design works: that the scripts can build the four inputs, that the LLM returns code we can run, and that the tests and measures work as planned. The pilot was not meant to answer the research question.

**Set-up.** We used [3] tasks from our sample ([task ids, e.g. ClassEval_12, ClassEval_40, ClassEval_77]), all four inputs and [3] runs each, giving [36] generated classes. The LLM was [model, version], used on [date] with temperature 0.8. The hand check of [N] facts from [10] tasks showed [x]% agreement between the two authors before discussion.

**Observations.**
- [Number] of [36] classes passed all their tests. Pass@1 was [a] for A, [b] for B, [c] for C and [d] for D (Table [X]).
- [Describe one or two clear patterns, e.g. "Under D, the generated models dropped default values in 2 of 9 cases, and these classes then failed the tests that used those defaults."]
- [Error types, e.g. "No syntax errors occurred; the failures were wrong return values."]
- [Consistency, e.g. "Runs agreed on every test in x of y task–input pairs."]
- [Time and cost, e.g. "The pilot took 12 minutes and cost about $0.05."]

**Changes for the main study.** [List only technical fixes, e.g. "We fixed a parsing error for methods with *args."] We did not change the prompts in favour of any input. With only [3] tasks, these numbers cannot be generalised; they only show that the study can be run as planned in about three days.

---

### Numbers to copy from the outputs

| Value | Where to find it |
|---|---|
| Classes tested, passed | last line printed by `04_run_tests.py` |
| pass@1, test rate, consistency per input | `outputs/results/summary.csv` |
| Status counts (errors) | `outputs/results/status_counts.csv` |
| Hand-check agreement | your merged `equivalence_manual.csv` |
| Time and cost | your API dashboard and the `latency_s` fields in `outputs/generations/` |

### Optional small table

| Input | Classes | pass@1 | Tests passed | Consistency |
|---|---|---|---|---|
| A: Text | | | | |
| B: Model | | | | |
| C: Both | | | | |
| D: Pipeline | | | | |
