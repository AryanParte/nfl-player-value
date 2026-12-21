# December 20 — why an accurate estimate can miss its interval

**Decision.** Keep the [frozen confirmation](GRADIENT_CONFIRMATION_DESIGN.md)
unchanged. Two of three previously missed candidate coordinates were
sensitive to a single fit. The third showed excess error even after
each single omission. With eight fits per case these observations cannot
establish bias, determine a new calibration or support a player ranking.

## Evidence boundary

This [diagnostic](GRADIENT_ERROR_DESIGN.md) uses the completed December 18
synthetic screen alone. The analysis plan at `08bbbcb` and the
[analytical controls](GRADIENT_ERROR_CONTROL.md) at `6444894` preceded
these computations. The three misses were already known. The analysis
rechecked the original manifest, work, training identities, all 75 truth
inversions per fit and the stored assessments on both arms. The original
coverage counts remain 29/32 for the candidate and 31/32 for the anchor.
The [compact receipt](audits/2026-12-20-gradient-error.json) retains every
case and group, all missed coordinates and the preselected mass warning.
There are no confirmation outcomes here.

## Error and reported uncertainty

For ratios, compute numerator minus true ratio times the observed
denominator, then divide by the known mass. This measures error in
the interval test. Its units differ from the error of the fitted ratio.
For each missed coordinate, compare that trial's absolute error and
standard error (SE) with the separate medians of the other seven trials.
M/V compares the average squared error with the average reported variance
over **all eight** fits. The last column recomputes that comparison eight
ways, omitting one fit at a time solely to measure sensitivity.

| Method | Case / trial | Coordinate | Error multiple | SE multiple | M/V | Omission range |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| Four fits | 43 / 0 | 65 lower CDF | 2.915 | 0.929 | 2.696 | 1.351–3.003 |
| Four fits | 43 / 5 | 21 upper CDF | 9.019 | 0.835 | 1.634 | 0.304–1.906 |
| Four fits | 44 / 1 | 68 upper CDF | 8.183 | 0.829 | 2.034 | 0.896–2.363 |
| Anchor | 45 / 5 | 27 mean | 3.898 | 0.920 | 2.834 | 1.307–3.224 |
| Anchor | 45 / 5 | 52 mean | 5.470 | 0.833 | 2.048 | 0.660–2.381 |

These rows were selected by a miss, which favors large errors relative
to their SE. Both large error and below-median estimated SE occur here.
The two anchor rows share one trial. No row is an extra independent fit.

For candidate coordinates 65, 21 and 68, respectively, between-fit
variance divided by reported variance was 3.079, 1.765 and 2.251.
The signed cross-fit term divided by reported variance was −0.384,
−0.131 and −0.217. The excess in these samples comes from between-fit
scatter. The signed terms estimate squared mean residual under the stated
assumptions but can be negative in a finite sample. They cannot establish
absence of directional bias.

The four-fit lower/upper group medians for case 43 were 1.049/0.979
and for 44 were 1.027/0.961. A median near one can mask individual
misses. The case 45 first-mass M/V was 0.861 (range 0.488–1.007).
This compares the corrected estimate with its own reported variance.
The [earlier 1.259 warning](INDEPENDENT_TRAINING_RESULTS.md) compared
candidate and anchor coarse variances. Both results stand.

## Independent check with known probabilities

Enumerating all 65 possible counts in each toy law gives the same
expected squared error and expected reported variance of 0.0000015625.
Exact count weights and the existing Fieller implementation agree on
every inclusion test at both critical values.

| Response | No jump | Ordinary interval coverage | One component at the 75-coordinate threshold |
| --- | ---: | ---: | ---: |
| Symmetric | <0.000001% | 94.006% | 99.938% |
| Rare jump | 19.783% | 80.108% | 80.217% |

With rare jumps, nearly one in five samples has no jumps. All 64 values
then agree at the wrong level. The estimated variance collapses, even
though it is correct on average across repetitions. This illustrates
why we still require direct joint and marginal coverage tests. It does
not identify a rare-jump mechanism in the December 18 experiment.

## Verification and limits

A separate artificial constant-CDF fixture exposed floating-point
rounding. Summing 64 copies of 0.025 produced 0.024999999999999974 in
one implementation, with a tiny interval excluding truth. Direct
subtraction yielded zero residual. Keep the inversion disagreement
fatal. The cancellation test now uses varying endpoints and a separate
regression checks rejection of a disagreement. No production tolerance
or confidence interval changed.

A duplicate dictionary key initially prevented the compact export.
After correcting serialization, the numerical content matched the
earlier full report. A second independent traversal regenerated the
same full digest, `47d8ba4d8abc081c0ddd1a8d5f262e453316b5345dc28e09fb822ffcda83bed4`.
Use the pinned environment and original local December 18 store.

```sh
export PYTHONPATH=src:tests OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
.venv/bin/python -m scripts.gradient_error development
.venv/bin/python -m scripts.gradient_error development --compact
```

Only after the full study, use `python -m scripts.gradient_error confirmation`
in that environment. The command requires all 112 authenticated batches
before decoding trial records and checks agreement with the original
decision. A diagnostic grants no admission or transfer authority.
