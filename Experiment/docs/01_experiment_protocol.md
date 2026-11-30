# Experiment Protocol

**Study:** Natural-language requirements vs. UML models as input for LLM code generation
**Benchmark:** ClassEval (Du et al., ICSE 2024) — reference [20] in the report
**Version:** 1.0 — fill in the date before the main run: ____________

This protocol is written before the main run. If anything changes during the study, record the change and the reason in Section 10.

---

## 1. Research questions

- **RQ:** On the same class-level tasks, how does the functional correctness of LLM-generated code differ between four inputs: (A) natural-language requirements only, (B) a UML class model only, (C) both, and (D) a pipeline in which the LLM first turns the requirements into a model and then writes the code?
- **RQ1a:** If A, B and C give the same information, does the form of the input still matter?
- **RQ1b:** Does the form of the input change how consistent the code is across repeated runs?

## 2. Hypotheses

For each measure (pass@1, test pass rate, consistency):

- **H0:** The four inputs give the same results.
- **H1:** At least one input gives different results.

We do not predict a direction, so all tests are two-sided.

## 3. Design

- **Type:** controlled experiment, within-subjects (every task is solved with every input, so each task is compared with itself).
- **Independent variable:** input form, with 4 levels (A, B, C, D).
- **Kept the same:** the LLM, the prompt frame, the temperature, the number of runs, the test suites and the run environment.
- **Dependent variables:** see Section 6.

## 4. Materials

### 4.1 Tasks
- Source: ClassEval, which has 100 class-level Python tasks. Each task has a class skeleton, a test suite and a reference solution.
- **Filter:** we first run every reference solution against its own tests on our machine. Tasks that fail this check (for example, because a library is missing) are removed, so later failures come from the LLM and not from our setup. The removed tasks and reasons are listed in `data/reference_check.csv`.
- **Sample:** 50 tasks drawn at random from the remaining tasks, with fixed seed 2026 (`data/sample_ids.txt`).

### 4.2 Inputs
Inputs A and B are made by a script (`02_build_inputs.py`) from the same parsed skeleton:

| Part of the skeleton | A: Text | B: Model (PlantUML) |
|---|---|---|
| Class name | heading | class box |
| Class description | "Purpose" section | note on top of the class |
| Imports | bulleted list | note on top of the class |
| Constructor and its parameters | "Creating an object" section | `<<create>>` operation + note |
| Fields and starting values | bulleted list | attributes in the class box |
| Method names, parameters, defaults | numbered method sections | operations in the class box |
| Parameter meaning, return value, behaviour, examples | text under each method | one note per method |

- **C** is A followed by B.
- **D** starts from A. The LLM first writes a PlantUML model (prompt `prompts/d_step1_model.txt`), and then writes the code from its own model only.

### 4.3 Information equivalence check (needed for RQ1a)
1. **Automatic:** the script lists every fact (names, defaults, descriptions, examples) and checks that each fact appears in both A and B (`equivalence_auto.csv`).
2. **By hand:** both authors check 10 randomly chosen tasks on their own (`equivalence_manual.csv`). Differences are discussed until both authors agree. We report the agreement rate (see `02_equivalence_check_guide.md`).

### 4.4 Prompts
- System prompt: `prompts/system.txt`
- Code prompt (for A, B, C and the second step of D): `prompts/code_from_input.txt`
- Model prompt (first step of D): `prompts/d_step1_model.txt`

Only the `{INPUT}` part changes between conditions.

### 4.5 LLM
- Model: ____________ (exact version) | Provider: ____________ | Date of run: ____________
- Temperature 0.8 (so that repeated runs can differ, which RQ1b needs); maximum 4,000 output tokens.

## 5. Procedure

1. `01_prepare_data.py` — download ClassEval, run the reference check, draw the sample.
2. `02_build_inputs.py` — build A, B and C; run the automatic equivalence check.
3. Hand equivalence check (two authors, 10 tasks).
4. Pilot: `03_generate.py --limit 3`, then steps 04 and 05. Fix only technical problems, such as parsing; do not tune the prompts towards one condition.
5. Main run: `03_generate.py` (50 tasks × 4 inputs × 3 runs = 600 classes + 150 model calls for D).
6. `04_run_tests.py` — run every class in a separate process, with a 30-second limit.
7. `05_analyze.py` — measures, statistics and charts.

## 6. Measures

For each task and input, over the 3 runs:

| Measure | Definition | Answers |
|---|---|---|
| **pass@1 (main)** | share of runs whose class passes all its tests (c / n) | RQ, RQ1a |
| Test pass rate | mean share of tests passed | RQ (finer view) |
| Method pass rate | mean share of methods whose tests all pass | RQ (finer view) |
| **Consistency** | share of run pairs (3 pairs per task) with the same pass/fail result on every test | RQ1b |
| Result status | ok / syntax error / load error / timeout / no code | error analysis |

## 7. Analysis

1. Report the mean of each measure per input, with 95% bootstrap intervals over tasks (5,000 resamples).
2. **Main test:** the Friedman test across the four inputs. This is because the data are paired (same tasks), there are more than two groups, and the scores are bounded between 0 and 1, so they are not normally distributed. Effect size: Kendall's W.
3. **Follow-up tests:** Wilcoxon signed-rank tests for all 6 pairs of inputs, with Holm correction for multiple tests. Effect size: matched-pairs rank-biserial r (|r| < 0.1 negligible, < 0.3 small, < 0.5 medium, otherwise large).
4. α = 0.05.
5. **For RQ1a:** compare A, B and C. If A and B differ although they hold the same information, the form matters.
6. **For RQ1b:** run the same tests on the consistency measure.
7. Describe the status counts (for example, more syntax errors under one input).

## 8. Threats to validity

See `07_threats_to_validity.md`.

## 9. Ethics and data

- No people take part, so the main study needs no ethics approval.
- ClassEval is used under its licence (data: CC BY-NC 4.0) for non-commercial research.
- No personal data is collected. API keys are never stored in the files.
- All inputs, prompts, raw LLM answers, test results and scripts will be shared on Zenodo.

## 10. Changes to this protocol

| Date | Change | Reason |
|---|---|---|
| | | |
