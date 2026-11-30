# Experiment Kit: Natural Language vs. UML Models as Input for LLM Code Generation (ClassEval)

This folder has everything needed to run the experiment: scripts, prompts and document templates. It matches the research questions in Section 3 of the report.

- **RQ:** On the same class-level tasks, how does the correctness of LLM-written code differ across four inputs?
  - A = plain-English requirements only
  - B = UML class model only (written in PlantUML)
  - C = both A and B
  - D = pipeline: the LLM first turns the requirements into a model, then writes the code from that model
- **RQ1a:** If A, B and C hold the same information, does the form of the input still matter?
- **RQ1b:** Does the form of the input change how consistent the results are across repeated runs?

---

## 1. Folder structure

```
Experiment/
├── README.md                 ← this file
├── config.yaml               ← all settings (number of tasks, seed, model, temperature, runs)
├── requirements.txt          ← Python packages to install
├── scripts/
│   ├── common.py             ← shared functions (read skeletons, run tests)
│   ├── 01_prepare_data.py    ← download ClassEval, check reference solutions, pick 50 random tasks
│   ├── 02_build_inputs.py    ← build inputs A / B / C and a check that they hold the same information
│   ├── 03_generate.py        ← call the LLM to write code (can be stopped and restarted)
│   ├── 04_run_tests.py      ← run the ClassEval tests on every generated class
│   └── 05_analyze.py         ← compute measures, run statistical tests, draw figures, write a report
├── prompts/                  ← prompt templates sent to the LLM (can go in the report appendix)
├── mock/                     ← 3 fake tasks for a free test run of the whole process
├── docs/                     ← document templates for the report and the submission
├── data/                     ← created when you run: ClassEval data and the sample
└── outputs/                  ← created when you run: inputs, generated code, test results, statistics, figures
```

## 2. Set up (about 15 minutes)

```bash
cd "Experiment"
python3 -m venv .venv && source .venv/bin/activate     # optional, but recommended
pip install -r requirements.txt
```

First do a test run with the fake data. It calls no API, costs nothing and takes under 2 minutes. It shows that your set-up works:

```bash
python scripts/01_prepare_data.py --mock
python scripts/02_build_inputs.py
python scripts/03_generate.py --provider mock
python scripts/04_run_tests.py
python scripts/05_analyze.py
```

If figures and a `results_report.md` appear in `outputs/results/`, everything works. **Before the real run**, delete what is in `data/` and `outputs/`, because it is fake data.

## 3. Choose the LLM

Open `config.yaml` and edit the `llm` part. Any service with an OpenAI-style API will work:

| Service | base_url | api_key_env | Example model |
|---|---|---|---|
| OpenAI | `https://api.openai.com/v1` | `OPENAI_API_KEY` | `gpt-4o-mini` |
| DeepSeek (current setting) | `https://api.deepseek.com` | `DEEPSEEK_API_KEY` | `deepseek-flash`, and set `extra_body: {thinking: {type: disabled}}` in `config.yaml` |
| OpenRouter | `https://openrouter.ai/api/v1` | `OPENROUTER_API_KEY` | see their website |
| Local Ollama | `http://localhost:11434/v1` | (not needed) | `qwen2.5-coder:7b` |

Keep the API key in an environment variable only. **Do not write it in `config.yaml`** and do not upload it to Zenodo:

```bash
export DEEPSEEK_API_KEY="sk-..."   # for DeepSeek; for another service, use the name in api_key_env of config.yaml
```

> Note: some newer models (for example the OpenAI o-series) do not accept `max_tokens` and `temperature`. If you get an error, add the line `max_tokens_field: "max_completion_tokens"` to `config.yaml` and use a model that accepts a temperature.

**Number of calls and cost:** 50 tasks × 4 inputs × 3 runs = 600 calls, plus 150 calls for the first step of D. That is about 750 calls, each using about 1–3k tokens. With a small model such as gpt-4o-mini, the total cost is usually a few dollars at most. Check the price of the service you choose.

## 4. The real run (3-day plan)

| Day | What to do | Command / output |
|---|---|---|
| **Day 1, morning** | Download the data, check the reference solutions, pick the sample | `python scripts/01_prepare_data.py` → `data/reference_check.csv`, `data/sample_ids.txt` |
| **Day 1, morning** | Build the four inputs | `python scripts/02_build_inputs.py` → `outputs/inputs/<task>/A.txt, B.puml, C.txt` |
| **Day 1, afternoon** | Both authors check by hand that A and B hold the same information (10 tasks) | Fill in `outputs/inputs/equivalence_manual.csv`; method in `docs/02_equivalence_check_guide.md` |
| **Day 1, afternoon** | Small trial: run 3 tasks and check the prompts and results | `python scripts/03_generate.py --limit 3`, then run 04 and 05 |
| **Day 2** | Full generation and testing | `python scripts/03_generate.py` → `python scripts/04_run_tests.py` |
| **Day 3, morning** | Statistics and figures | `python scripts/05_analyze.py` → `outputs/results/` |
| **Day 3, afternoon** | Write up the results; prepare the Zenodo package | Use the templates in `docs/` |

**Notes:**
- `03_generate.py` can be stopped and started again at any time. Finished jobs are not called again. Use `--redo-errors` to run the failed ones again.
- Step 01 first runs the reference solution of every task on **your own machine**. Tasks whose reference solution does not pass (for example, because a library such as `python-docx` is missing) are left out. This way, later failures can only come from the LLM, not from your set-up. The left-out tasks and the reasons are in `data/reference_check.csv`. Mention this in one sentence in the report.
- For a smaller pilot (Section 5), use `--limit 3 --runs 3`, or run only some inputs: `--conditions A B`.

## 5. Which output goes where in the report

| Output file | Where it is used in the report |
|---|---|
| `data/sample_ids.txt`, `data/reference_check.csv` | Section 4 (sampling), appendix |
| `outputs/inputs/<task>/A.txt`, `B.puml` | Appendix: examples of inputs |
| `outputs/inputs/equivalence_auto.csv`, `equivalence_manual.csv` | Section 4 / 5: check that inputs hold the same information (the basis of RQ1a) |
| `prompts/*.txt` | Appendix: full prompts |
| `outputs/generations/` | Zenodo: raw LLM answers (open and repeatable) |
| `outputs/results/summary.csv`, `fig_pass1.png` | Section 5 or results: main table and main figure |
| `outputs/results/stats_friedman.csv`, `stats_pairwise.csv` | Results of the statistical tests |
| `outputs/results/fig_consistency.png` | RQ1b |
| `outputs/results/results_report.md` | Tables and sentences you can turn into the results text |

## 6. Documents in `docs/`

| File | Purpose |
|---|---|
| `01_experiment_protocol.md` | Full experiment plan (in English). Can be an appendix and is a longer version of Section 4 |
| `02_equivalence_check_guide.md` | How the two authors check by hand that the inputs hold the same information, and how to compute the agreement |
| `03_pilot_report_template.md` | English template for the pilot study (Section 5) |
| `04_results_discussion_template.md` | Template for writing the results and the discussion (Section 6) |
| `05_ai_usage_log.md` | Table for recording AI use (the AI declaration is worth 10 marks) |
| `06_replication_package_README.md` | README to use when uploading to Zenodo |
| `07_threats_to_validity.md` | List of threats to validity, for Sections 4 and 6 |

## 7. Common problems

- **ClassEval download fails:** Go to https://github.com/FudanSELab/ClassEval, download `data/ClassEval_data.json`, put it at `data/ClassEval_data.json` in this folder, then run step 01 again.
- **Many `load_error` results:** Open the matching json file in `outputs/test_results/<input>/` and read the `error` field. Usually the LLM used a library that is not installed on your machine. This still counts as a failure, so report it as it is.
- **Your results differ a lot from other papers:** This is normal. The model, prompts and sample are different. State these settings clearly in the report.
- **All p-values are large:** With 50 tasks, the tests have limited power. This is an expected limit. Say so in the report and discuss the effect size (rank-biserial r).
