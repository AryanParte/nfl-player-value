# Paired control capacity — December 4, 2026

**Decision: reject response8; no scoring module is admitted.** The
[design](CONTROL_CAPACITY_DESIGN.md) was committed at `f6dedd5` before fitting or
new evaluation. Producer `84cc327` completes all 128 independent constructions,
each with three paired outcomes. These are 384 outcomes, not 384 independent
replications. No construction fails or remains unattempted. The two new cases
fail to support the candidate: its combined tolerance-scaled MSE is 1.047944
times selected8, against the prespecified maximum .9. Its precision also fails
on both curved cases. Full-pool results cannot substitute for this candidate.

## Complete results

Each cell is precision successes / 32; at least 29 are required per case.

| Case | Evidence scope | selected8 | full_pool | response8 | response8 MSE / selected8 | full_pool MSE / selected8 |
| --- | --- | --- | --- | --- | --- | --- |
| 18, curved | Consumed geometry, new draws | 14 | 27 | 19 | .9871 | .8220 |
| 19, mixture | Consumed geometry, new draws | 32 | 32 | 32 | .8773 | .3803 |
| 20, correlated curved | New geometry and draws | 1 | 3 | 2 | 1.0529 | .9058 |
| 21, correlated mixture | New geometry and draws | 32 | 32 | 32 | .8409 | .4928 |

All 384 outcomes reject the deliberately wrong endpoint family. Every point
estimate is inside its tolerance; all 126 precision failures arise when the
original numerical allowance is included. No CDF tolerance, asymmetric-ratio
interval rule, sample budget, seed, player prior or admission flag changes.

Joint coverage for selected8/full_pool/response8 is 31/29/30 on case 18,
31/32/31 on 19, 32/31/31 on 20 and 27/29/30 on 21. No arm flags the frozen
family-adjusted small-screen undercoverage test. This is not proof of .95
coverage: selected8 case 21 is only 27/32 (pointwise exact 95% interval
67.21%–94.72%), and full_pool has a marginal coordinate covered in only 25/32
trials on that case. Powered calibration is still required for any successor.

## What the failure analysis establishes

The diagnostic chooses response8's worst mean and CDF MSE coordinates posthoc,
then compares those same coordinates across all variants. It preserves signed
coarse/correction covariance. This is explanatory analysis, not new intervals or
a new selection test. The complete coordinate counts and training spectra are
in the retained evidence and [audit](audits/2026-12-04-control-capacity.json).

On case 20's checked lower CDF (prior block 1, contrast 0; zero-based):

| Diagnostic | selected8 | full_pool | response8 |
| --- | --- | --- | --- |
| Mean unregularized training residual energy | 15,879.06 | 7,592.46 | 11,250.42 |
| Mean regularized training residual energy | 15,879.06 | 8,644.11 | 11,351.59 |
| RMS numerical standard error | .00028399 | .00026772 | .00026785 |
| Trials failing this coordinate's precision | 28 | 23 | 23 |

These energies use each block's own training mass and tolerance-scaled ratio
residual, including numerator/normalizer covariance. The full pool lowers the
training projection residual about 52%, yet numerical error improves much less.
Its unregularized floor is still about 88% of its regularized residual. Thus
eight-direction compression loses information, but removing compression alone
is insufficient, and the diagnostic does not support ridge adjustment alone as
a solution. The checked variance is over 99.9% coarse; adding correction work
does not address this observed bottleneck.

The consumed curved case does benefit: full_pool improves precision from 14 to
27, still below 29. On case 21, average response8 MSE improves while its worst
checked CDF standard error is .00004054 versus .00003371 for selected8. Aggregate
improvement can hide individual-coordinate deterioration. Training residuals
also do not uniquely identify generalization: proposal geometry, fitting
distribution, randomized-net error and the relative ridge scale are shared or
coupled limitations. Do not call the full pool a universal approximation bound.

## Verified implementation and cost

Training-only response selection removes the full polynomial span before greedy
multivariate selection. It keeps actual analytically centered pool directions,
not fitted evaluation outcomes. All variants share one 2,048-point training set,
the selected8 independent allocation pilot and the same coarse/correction draws.
Target evaluation is charged once; no variant-specific extra samples are used.
Partial fits and operational failures would remain in the shared denominator.

Known-answer means and quantiles match reversed convolution before the study.
Tests check analytic zero integrals under Student-t sampling, independent
least-squares projection, own-prior scale/offset invariance, corrupted fit/seed/
component evidence, failure retention and a complete immutable-store lifecycle.
The initial lifecycle test had an incomplete mock truth fixture; it was corrected
before execution. No scientific result was used to repair or tune the producer.

Build time is 672.97 seconds with two workers. Per-construction mean proposal,
shared-fit and pilot times are .160, .789 and .153 seconds. Mean control-feature
evaluation times are 1.048 seconds selected8, 3.875 full_pool and 1.024 response8.
Actual target requests range from 148,934 to 149,795, below the unchanged 160,000
cap. The 128 objects occupy 1,770,490,810 bytes locally, outside Git. No dependency,
paid service, deployment or automation change is introduced.

Initial hosted CI passes 626 tests on Python 3.11 in 566.454 seconds and passes
dashboard/Chromium, but 3.12/3.13 reach the ten-minute job limit before completing.
The Python CI job cap is increased to 15 minutes, retaining all verification.
This execution allowance is separate from the frozen scientific work budgets.

Report: `e93a81a6bdf66e5d6b5f430e0b9d8008d1c4e39b4373b146b8419beb11a3942b`.
Store: `data/derived/control-capacity`. Both the diagnosis and replay preflight
verify the complete saved semantics. Exact read-only reconstruction reproduces
all 128 objects and the manifest byte for byte in 629.22 seconds. The audit
records software checks and hosted CI separately; replay adds no independent trials.

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=src .venv/bin/python -m scripts.capacity_study \
  --store data/derived/control-capacity verify REPORT_ID
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=src .venv/bin/python -m scripts.capacity_study \
  --store data/derived/control-capacity replay REPORT_ID
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=src .venv/bin/python -m scripts.analyze_control_capacity \
  data/derived/control-capacity REPORT_ID
```

## Decision and next scoring milestone

Do not promote response8 or full_pool, top up these cases, or retune on their
evaluation draws. The next concrete action is to preregister a bounded nonlinear
control-approximation study: one justified analytic zero-integral basis candidate
(for example, a fixed cubic-Hermite extension), checked on known polynomial
answers before fresh geometries and draws. Establish its work cost and decision
rules before evaluation; this suggestion is not an implemented or selected model.
Avoid another selection-only or ridge-only retry unsupported by these results.

A successful numerical successor still needs powered coverage, complete archived
transfer, the 192-fit player calibration and observational admission review.
The signed 2026 first-unit CAVAA ledger and both sensitivities stay unchanged;
eligibility remains independent of benchmark membership. No NFL outcome data or
sealed Week 10 score evaluation is used here. Defense, qualification, cross-position
comparability and ranking/history publication remain required. The live Explorer
and independent refresh are separate from an admitted CAVAA leaderboard.
