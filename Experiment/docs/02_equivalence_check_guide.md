# Guide: Hand Check of Information Equivalence (A vs. B)

**Why:** RQ1a asks whether the *form* of the input matters when the *information* is the same. This only works if A (text) and B (UML model) really hold the same information. The script checks that every fact appears as text in both. The hand check makes sure the facts also *mean* the same thing and that nothing important is missing.

**Time needed:** about 1–1.5 hours per person for 10 tasks.

## Steps

1. Run `python scripts/02_build_inputs.py`. It creates:
   - `outputs/inputs/equivalence_auto.csv`: one row per task. `missing_in_A` and `missing_in_B` should both be 0. If not, look at the `details` column and fix the template before you go on.
   - `outputs/inputs/equivalence_manual.csv`: one row per fact, for the 10 tasks listed in `data/manual_check_ids.txt`.
2. Make two copies of the manual sheet, one for each reviewer. Each reviewer works **alone** at first.
3. For each row, open `outputs/inputs/<task_id>/A.txt` and `B.puml` and fill in:
   - `in_A_reviewerX` — y/n: is the fact clearly in A?
   - `in_B_reviewerX` — y/n: is the fact clearly in B?
   - `same_meaning_in_A_and_B` — y/n: would a developer understand it the same way in both?
   - `notes` — anything unclear.
4. Also note anything that one input has but the other does not, even if it is not in the list. Add it as a new row.
5. Merge the two sheets. Count the rows where the two reviewers gave the same answers.
6. Discuss each disagreement until you agree. Write down the final decision.

## What to report (Section 4 or 5)

> Both authors independently checked [N] facts from 10 randomly chosen tasks. They agreed on [x]% of the facts before discussion; all disagreements were resolved by discussion. [k] facts were judged to differ in meaning between A and B; we [fixed the template / accepted this as a limitation].

**Agreement rate** = rows where both reviewers gave the same answers ÷ all rows.
If you want a statistic, you can also compute Cohen's kappa on the `same_meaning` column. Note, though, that with almost all answers being "y", kappa can be low even when agreement is high. In that case, report the raw agreement rate and explain this.

## Common problems and fixes

| Problem | Fix |
|---|---|
| A long description is cut or changed in B | Check the note text in `render_plantuml()` in `02_build_inputs.py` |
| A default value is missing | Check the constructor or method parsing in `common.py` |
| The examples (`>>>`) look different | Both inputs copy them exactly; this is by design |
| B is harder to read for a human | This is expected: it is a difference in form, not in information |
