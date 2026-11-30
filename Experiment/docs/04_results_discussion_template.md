# Template: Results and Section 6 — Discussion & Scoping

> Use this if you run the full study (or to describe what the results *would* show). Start from `outputs/results/results_report.md`, which already contains the tables and draft sentences with your numbers.

---

## Results (if the full study is run)

**Main result (RQ).** Table [1] shows the mean class-level pass@1 for each input. [Input X] gave the highest pass@1 ([value], 95% CI [low–high]), and [Input Y] the lowest ([value]). A Friedman test [found / did not find] a significant difference between the four inputs (χ² = [ ], p = [ ], Kendall's W = [ ]).

**Pairs.** After Holm correction, [list the significant pairs with the mean difference, p and r]. [If none: "No pair differed significantly; the largest difference was between X and Y (r = [ ], [small] effect)."]

**RQ1a (same information, different form).** A and B hold the same information. [They differed / did not differ] (p = [ ]). Giving both (C) [helped / did not help] compared with A alone.

**RQ1b (consistency).** Consistency was highest for [ ] ([value]) and lowest for [ ] ([value]); the Friedman test gave p = [ ].

**Pipeline (D).** [Compare D with B: was it lower? Look at the generated models in `outputs/generations/D/` — which information got lost?]

---

## Section 6 — Discussion & Scoping (about 150 words)

**Link back to the literature.** Our results [agree / disagree] with [ref]:
- If B > A: this supports the view that models give the LLM more structure [5], [15], and suggests the form helps even when the information is the same.
- If A ≈ B: this agrees with Pereira and Garcia [7], who found that content matters more than format.
- If D < B: errors made when the LLM builds the model are carried into the code, as Cámara et al. [19] and Ferrari et al. [14] would predict.

**Scope.** The results hold for Python, class-level ClassEval tasks, one LLM ([name]) and a temperature of 0.8. They may not hold for larger systems, other languages or other models. ClassEval is public, so the model may have seen it during training. See `07_threats_to_validity.md` for more.

**What this means.** [One sentence for developers, e.g. "Writing a UML model before prompting is only worth the effort if …"]
