## Table 1. Model comparison (test, sigma=0.5, 5 seeds, mean ± sd)
Bayes-optimal accuracy ceiling at this noise level: 0.880

|                                            | Accuracy      | Macro-F1      | QW-Kappa      | High recall   | Severe-error rate   | ECE           | NLL           |
|:-------------------------------------------|:--------------|:--------------|:--------------|:--------------|:--------------------|:--------------|:--------------|
| Rules-only (expert bands)                  | 0.656 ± 0.005 | 0.663 ± 0.005 | 0.672 ± 0.007 | 0.581 ± 0.008 | 0.010 ± 0.002       | 0.344 ± 0.005 | 4.756 ± 0.067 |
| Rules-only (tuned thresholds)              | 0.664 ± 0.007 | 0.671 ± 0.007 | 0.694 ± 0.011 | 0.704 ± 0.033 | 0.012 ± 0.002       | 0.336 ± 0.007 | 4.641 ± 0.095 |
| Logistic Regression                        | 0.868 ± 0.003 | 0.871 ± 0.003 | 0.893 ± 0.002 | 0.906 ± 0.009 | 0.000 ± 0.000       | 0.025 ± 0.004 | 0.305 ± 0.003 |
| Random Forest                              | 0.773 ± 0.004 | 0.778 ± 0.004 | 0.812 ± 0.003 | 0.825 ± 0.015 | 0.001 ± 0.000       | 0.185 ± 0.006 | 0.648 ± 0.005 |
| Gradient Boosting                          | 0.856 ± 0.003 | 0.860 ± 0.003 | 0.883 ± 0.003 | 0.896 ± 0.008 | 0.000 ± 0.000       | 0.012 ± 0.005 | 0.336 ± 0.004 |
| Hybrid (fixed 55/45 blend, original)       | 0.665 ± 0.004 | 0.660 ± 0.005 | 0.714 ± 0.003 | 0.436 ± 0.014 | 0.003 ± 0.001       | 0.335 ± 0.004 | 4.630 ± 0.060 |
| Hybrid (feature injection)                 | 0.859 ± 0.001 | 0.863 ± 0.001 | 0.886 ± 0.001 | 0.896 ± 0.010 | 0.000 ± 0.000       | 0.012 ± 0.006 | 0.324 ± 0.004 |
| Hybrid (stacked, no disagreement)          | 0.859 ± 0.003 | 0.862 ± 0.003 | 0.885 ± 0.003 | 0.900 ± 0.005 | 0.000 ± 0.000       | 0.024 ± 0.003 | 0.336 ± 0.006 |
| Hybrid (stacked + disagreement) [proposed] | 0.859 ± 0.003 | 0.862 ± 0.003 | 0.885 ± 0.002 | 0.900 ± 0.006 | 0.000 ± 0.000       | 0.023 ± 0.004 | 0.335 ± 0.006 |

## Table 2. Conformal risk sets (alpha=0.1; target coverage 0.90)
|                                                        | Coverage      | Coverage (true High)   | Avg set size   | Abstention rate   | Selective accuracy   | Severe errors kept   |
|:-------------------------------------------------------|:--------------|:-----------------------|:---------------|:------------------|:---------------------|:---------------------|
| Hybrid (stacked + disagreement) | LAC                  | 0.904 ± 0.007 | 0.931 ± 0.011          | 1.100 ± 0.021  | 0.100 ± 0.021     | 0.893 ± 0.006        | 0.000 ± 0.000        |
| Hybrid (stacked + disagreement) | LAC + rule gate      | 0.904 ± 0.007 | 0.931 ± 0.011          | 1.100 ± 0.021  | 0.104 ± 0.021     | 0.893 ± 0.006        | 0.000 ± 0.000        |
| Hybrid (stacked + disagreement) | Mondrian             | 0.905 ± 0.006 | 0.906 ± 0.011          | 1.105 ± 0.019  | 0.105 ± 0.019     | 0.893 ± 0.005        | 0.000 ± 0.000        |
| Hybrid (stacked + disagreement) | Mondrian + rule gate | 0.905 ± 0.006 | 0.906 ± 0.011          | 1.105 ± 0.019  | 0.109 ± 0.020     | 0.893 ± 0.005        | 0.000 ± 0.000        |
| Gradient Boosting | LAC                                | 0.903 ± 0.009 | 0.930 ± 0.009          | 1.108 ± 0.023  | 0.108 ± 0.023     | 0.892 ± 0.007        | 0.000 ± 0.000        |
| Gradient Boosting | LAC + rule gate                    | 0.903 ± 0.009 | 0.930 ± 0.009          | 1.108 ± 0.023  | 0.115 ± 0.023     | 0.892 ± 0.006        | 0.000 ± 0.000        |
| Gradient Boosting | Mondrian                           | 0.904 ± 0.007 | 0.907 ± 0.011          | 1.113 ± 0.017  | 0.113 ± 0.017     | 0.892 ± 0.006        | 0.000 ± 0.000        |
| Gradient Boosting | Mondrian + rule gate               | 0.904 ± 0.007 | 0.907 ± 0.011          | 1.113 ± 0.017  | 0.119 ± 0.018     | 0.892 ± 0.006        | 0.000 ± 0.000        |

## Table 3. Mitigation search on true-High scenarios (validity judged on hidden ground truth)
|                                               | Model success   | True validity   | Mean cost     | Mean #changes   |
|:----------------------------------------------|:----------------|:----------------|:--------------|:----------------|
| ('organisational', 0.1, 'Exact (proposed)')   | 1.000 ± 0.000   | 1.000 ± 0.000   | 2.071 ± 0.127 | 1.393 ± 0.045   |
| ('organisational', 0.1, 'Greedy')             | 1.000 ± 0.000   | 1.000 ± 0.000   | 2.255 ± 0.169 | 1.514 ± 0.059   |
| ('organisational', 0.1, 'Oracle (true risk)') | 1.000 ± 0.000   | 1.000 ± 0.000   | 1.432 ± 0.039 | 1.196 ± 0.027   |
| ('organisational', 0.1, 'Random search')      | 1.000 ± 0.000   | 0.999 ± 0.002   | 5.700 ± 0.173 | 2.619 ± 0.066   |
| ('organisational', 0.2, 'Exact (proposed)')   | 1.000 ± 0.000   | 0.981 ± 0.009   | 1.743 ± 0.062 | 1.279 ± 0.036   |
| ('organisational', 0.2, 'Greedy')             | 1.000 ± 0.000   | 0.986 ± 0.005   | 1.845 ± 0.093 | 1.324 ± 0.036   |
| ('organisational', 0.2, 'Oracle (true risk)') | 1.000 ± 0.000   | 1.000 ± 0.000   | 1.432 ± 0.039 | 1.196 ± 0.027   |
| ('organisational', 0.2, 'Random search')      | 1.000 ± 0.000   | 0.987 ± 0.008   | 5.389 ± 0.101 | 2.529 ± 0.059   |
| ('uniform', 0.1, 'Exact (proposed)')          | 1.000 ± 0.000   | 1.000 ± 0.000   | 1.317 ± 0.052 | 1.317 ± 0.052   |
| ('uniform', 0.1, 'Greedy')                    | 1.000 ± 0.000   | 1.000 ± 0.000   | 1.321 ± 0.055 | 1.321 ± 0.055   |
| ('uniform', 0.1, 'Oracle (true risk)')        | 1.000 ± 0.000   | 1.000 ± 0.000   | 1.139 ± 0.027 | 1.139 ± 0.027   |
| ('uniform', 0.1, 'Random search')             | 1.000 ± 0.000   | 1.000 ± 0.000   | 2.408 ± 0.049 | 2.408 ± 0.049   |
| ('uniform', 0.2, 'Exact (proposed)')          | 1.000 ± 0.000   | 0.989 ± 0.002   | 1.213 ± 0.028 | 1.213 ± 0.028   |
| ('uniform', 0.2, 'Greedy')                    | 1.000 ± 0.000   | 0.990 ± 0.002   | 1.215 ± 0.030 | 1.215 ± 0.030   |
| ('uniform', 0.2, 'Oracle (true risk)')        | 1.000 ± 0.000   | 1.000 ± 0.000   | 1.139 ± 0.027 | 1.139 ± 0.027   |
| ('uniform', 0.2, 'Random search')             | 1.000 ± 0.000   | 0.986 ± 0.010   | 2.298 ± 0.038 | 2.298 ± 0.038   |

## Table 4. Accuracy vs annotator noise sigma
| model                                      |   0.25 |   0.5 |   0.75 |   1.0 |
|:-------------------------------------------|-------:|------:|-------:|------:|
| Gradient Boosting                          |  0.914 | 0.858 |  0.801 | 0.744 |
| Hybrid (feature injection)                 |  0.92  | 0.861 |  0.802 | 0.75  |
| Hybrid (fixed 55/45 blend, original)       |  0.678 | 0.663 |  0.642 | 0.613 |
| Hybrid (stacked + disagreement) [proposed] |  0.914 | 0.859 |  0.805 | 0.748 |
| Rules-only (tuned thresholds)              |  0.676 | 0.661 |  0.64  | 0.617 |

## Table 5. Accuracy vs training-set size (low-data regime)
| model                                      |   600 |   1200 |   3000 |   12000 |
|:-------------------------------------------|------:|-------:|-------:|--------:|
| Gradient Boosting                          | 0.762 |  0.806 |  0.814 |   0.856 |
| Hybrid (feature injection)                 | 0.825 |  0.824 |  0.825 |   0.86  |
| Hybrid (fixed 55/45 blend, original)       | 0.653 |  0.644 |  0.654 |   0.66  |
| Hybrid (stacked + disagreement) [proposed] | 0.792 |  0.809 |  0.823 |   0.857 |
| Rules-only (tuned thresholds)              | 0.682 |  0.653 |  0.678 |   0.66  |
