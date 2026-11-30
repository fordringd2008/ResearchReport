# Replication Package — Natural Language vs. UML Models as Input for LLM Code Generation

This package belongs to the essay *"From Requirements to Models to Code: A Critical Review of Natural Language and Model-Based Inputs for LLM Code Generation"* by [Name 1] and [Name 2], University of Limerick, CS6081 Research Methods, 2026.

## Contents

| Folder or file | What it is |
|---|---|
| `scripts/` | All code: data preparation, input building, generation, testing and analysis |
| `prompts/` | The exact prompts sent to the LLM |
| `config.yaml` | All settings (seed, sample size, model, temperature, runs) |
| `data/sample_ids.txt` | The ClassEval tasks used |
| `data/reference_check.csv` | Tasks removed because their reference solution failed in our setup |
| `outputs/inputs/` | The four inputs for every task, plus the equivalence checks |
| `outputs/generations/` | Every raw LLM answer, with the prompt, time, model and token use |
| `outputs/test_results/` | The pass/fail result of every test for every generated class |
| `outputs/results/` | Summary tables, statistical tests and figures |

## How to repeat the study

```bash
pip install -r requirements.txt
export DEEPSEEK_API_KEY=...        # or the key for the provider in config.yaml
python scripts/01_prepare_data.py
python scripts/02_build_inputs.py
python scripts/03_generate.py
python scripts/04_run_tests.py
python scripts/05_analyze.py
```

To re-run **only the analysis** on our saved outputs (no API needed):
`python scripts/04_run_tests.py && python scripts/05_analyze.py`

## Notes

- LLM answers change over time, even with the same settings, so a new run will not give exactly the same numbers. The saved outputs are the record of our run.
- ClassEval (Du et al., ICSE 2024) is not included. It is downloaded from its own repository; its data licence is CC BY-NC 4.0.
- No personal data and no API keys are included.

## Licence and citation

Code: MIT. Our generated data: CC BY 4.0.
Please cite: [Names], [title], Zenodo, 2026, DOI: [to be added].
