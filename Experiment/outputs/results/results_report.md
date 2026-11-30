# Experiment results (auto-generated)

Model: `deepseek-flash` | temperature 0.8 | 3 runs per task and input | 50 tasks with complete data

## Table 1. Results by input condition

```
      label  tasks  classes  pass1  pass1_ci_low  pass1_ci_high  test_pass_rate  method_rate  consistency
    A: Text     50      150  0.447         0.320          0.580           0.905        0.799        0.727
   B: Model     50      150  0.473         0.347          0.607           0.899        0.798        0.720
    C: Both     50      150  0.433         0.307          0.573           0.900        0.797        0.773
D: Pipeline     50      150  0.420         0.287          0.560           0.897        0.778        0.733
```

pass1 = class-level pass@1; ci = 95% bootstrap interval over tasks; consistency = share of run pairs with the same pass/fail result on every test.

## Table 2. Friedman test (do the four inputs differ?)

```
       measure  n_tasks  k_conditions   chi2      p  kendall_W  significant
         pass1       50             4 3.5730 0.3114     0.0238        False
test_pass_rate       50             4 2.5619 0.4642     0.0171        False
   consistency       50             4 2.6561 0.4477     0.0177        False
```

## Table 3. Pairwise Wilcoxon signed-rank tests (Holm-corrected)

```
measure   pair  n_pairs  n_nonzero  mean_first  mean_second  mean_diff  median_diff    W      p  p_holm  rank_biserial effect  significant
  pass1 A vs B       50          9      0.4467       0.4733    -0.0267          0.0 15.5 0.3981  1.0000        -0.3111 medium        False
  pass1 A vs C       50          7      0.4467       0.4333     0.0133          0.0 12.0 0.7257  1.0000         0.1429  small        False
  pass1 A vs D       50         11      0.4467       0.4200     0.0267          0.0 24.5 0.4366  1.0000         0.2576  small        False
  pass1 B vs C       50          6      0.4733       0.4333     0.0400          0.0  3.5 0.1400  0.7001         0.6667  large        False
  pass1 B vs D       50          6      0.4733       0.4200     0.0533          0.0  2.0 0.0731  0.4388         0.8095  large        False
  pass1 C vs D       50          8      0.4333       0.4200     0.0133          0.0 15.0 0.6714  1.0000         0.1667  small        False
```

## Table 4. Result status counts

```
condition  ok  timeout
        A 150        0
        B 148        2
        C 150        0
        D 150        0
```

## Draft sentences (check and rewrite in your own words)

- Input B: Model gave the highest class-level pass@1 (0.47). A Friedman test did not find a significant difference between the four inputs (chi2 = 3.57, p = 0.311, Kendall's W = 0.02).
- For RQ1b, consistency did not differ significantly between inputs (chi2 = 2.66, p = 0.448).

Figures: fig_pass1.png, fig_test_rate.png, fig_consistency.png, fig_status.png
