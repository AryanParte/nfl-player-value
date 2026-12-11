# Inner-residual comparison — rejected

The December 8 frozen candidate does not advance. It corrects the deterministic
inner-approximation bias, but performs worse at the same target-evaluation cost.
Every scoring module remains unavailable. This is a numerical-method result,
not a successful CAVAA scoring module or a change to the football estimand.

## Outcome and completeness

| Case | Baseline precision successes | Candidate precision successes | Candidate/baseline scaled MSE | Evaluated / requested |
| --- | --- | --- | --- | --- |
| 20, consumed curved geometry | 3 | 0 | 4.937362 | 64 / 64 |
| 25, consumed mixture geometry | 64 | 63 | 5.239401 | 64 / 64 |
| 26, new correlated curved geometry | 13 | 0 | 5.798000 | 64 / 64 |
| 27, new displaced mixture geometry | 35 | 35 | Unavailable: incomplete | 35 / 64 |

The frozen requirement is at least 58 precision successes per requested group
of 64, plus coverage, wrong-endpoint and efficiency checks. All 227 attempted
shared constructions complete, producing 454 paired arm outcomes. Both arms
retain the same 29 unattempted trials, giving all 512 requested arm records.
No invalid numerical construction or execution failure was discarded.
The incomplete case is not a 35/35 validation pass. Its nominal requested-
denominator coverage summaries are operational accounting, not a binomial
calibration claim. The combined new-case efficiency ratio remains unavailable.
Cases 20 and 26 independently reject progression even without the resource stop.

Candidate joint coverage on the three complete cases is 63/64, 60/64 and 62/64;
the baseline has 63/64, 60/64 and 64/64. Every attempted construction rejects
its deliberately wrong endpoints. These small-sample diagnostics do not prove
nominal 95% coverage for arbitrary NFL posteriors. No threshold, prior, seed,
interval, benchmark or admission flag changes in response to these results.

## Resource stop and accounting

The immutable store contains 257 files and 163,720,245 bytes. The scheduler stops
new work after 227 constructions to retain room for a maximum-sized in-flight
record and the manifest under the frozen 200 MB new-evidence cap. This is the
implementation's conservative worst-record reservation; it is not evidence that
the disk's separate 200 MB free-space reserve was exhausted. The unused storage
allowance cannot be interpreted as completed trials. Existing files are preserved.

The remaining 29 identities are recorded as unattempted, without filling them
later. Read-only replay reconstructs the original attempted universe and preserves
those skips. It does not add independent statistical evidence or a second copy
of the data. A future storage design should prove a tighter record-size bound
before launch; do not top up this closed comparison or enlarge its budget.

The attempted study charges 63,685,740 target-function evaluations in total. The largest
shared construction uses 280,917; either standalone arm uses at most 149,845,
under the frozen 320,000 / 160,000 caps. Live execution takes 885.3 seconds.
There is no new dependency, paid service or recurring cost. Ordinary CI runs
the deterministic contracts, not this full comparison.

## Failure mechanism and next decision

The residual identity removes the fixed-rule bias; it does not make eight
evaluations per outer point cost-effective. At each curved case's descriptively
worst mean coordinate, the anchor part contributes 91.3% / 86.9% of the observed
total variance, the residual 11.6% / 15.7%, with negative anchor/residual cross
terms of -2.9% / -2.5%. The corresponding total variances are 5.90 / 6.59 times
the baseline. The original fine-minus-coarse correction contributes less than
0.01% at those coordinates. Increasing correction effort is not supported.

At the worst curved CDF coordinates, anchor and residual contributions are both
large: 46.0% / 55.6% on case 20 and 53.4% / 46.5% on case 26, before signed cross
terms. Every prior block fails precision in all 64 trials of each curved case.
Candidate point estimates alone exceed the tolerance in 20 / 14 trials; the
baseline point estimates do so in none. This is not only a conservative interval
allowance or a single adverse prior. Dropping priors or endpoints cannot rescue it.

These are post-evaluation delta-method diagnoses at selected worst coordinates,
not new confidence bounds, causal statements or a lower bound on the variance
of the unknown exact conditional expectation. The signed decomposition is
checked against an independent covariance example; no negative term is clipped.

Close this estimator. Do not add knots, change axes, inflate intervals, fill
the unattempted trials or rerun the comparison with favorable seeds. The next
bounded question is whether a conditional approximation can be fitted once on
independent training data and integrated analytically, retaining a single target
evaluation per sampled point. First freeze and verify a known-expectation,
bounded component-quantile control and its complete training/work budget. A
training-only approximation diagnostic must justify any new held-out campaign;
this hypothesis has not been implemented or validated. It must not alter the
football priors, first-unit/sensitivity benchmarks or admission requirements.
The 192-fit player calibration and observational review remain unfinished.

## Reproduction and review

Freeze commit: `ba80d34`. Numerical producer: `b65076e`.
Plan SHA-256: `e36ba43da4a476d3a917e79cd5adbcf8d336fd5dd3238d14b3b3d8cab0e125df`.
Producer source SHA-256: `6de6a64ca52744a5da961fccb9873fecf9bcce2ab3c05aba81171e3bfc5c947c`.
Report: `d8683621e85ad9b90d27e64e2c12abbb97aaf22f27521fd98cd7edbfab43073f`.
The original numerical kernel and parent-study hashes remain unchanged.

Full semantic analysis and the independent replay preflight both pass. Exact
read-only replay reproduces all 257 files in 796.5 seconds, preserving all 29
unattempted identities and adding no independent trials. Independent tests verify polynomial expectations/residual variance, normal/t transforms,
full-mixture weighting, negative terms, covariance, counted work, independently
retained arm failures, corruption rejection and resource-stop replay. Local
`make check` passes with 660 Python tests, 27 frontend contracts, TypeScript,
production build, Ruff and whitespace; all ten final focused tests also pass.
Hosted matrix/browser outcomes are recorded separately in the dated audit.

```sh
PYTHONPATH=src OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 \
  .venv/bin/python -m scripts.analyze_inner_residual \
  --store data/derived/inner-residual \
  d8683621e85ad9b90d27e64e2c12abbb97aaf22f27521fd98cd7edbfab43073f
PYTHONPATH=src OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 \
  .venv/bin/python -m scripts.inner_residual_study \
  --store data/derived/inner-residual replay \
  d8683621e85ad9b90d27e64e2c12abbb97aaf22f27521fd98cd7edbfab43073f
```

The first command-line invocation used a script path without the package root
on Python's import path. It failed before creating an evidence store or evaluating
a trial. That log is retained; the corrected module invocation above executes
the unchanged committed producer. This was not a scientific retry or a new seed.

[PR #49](https://github.com/AryanParte/nfl-player-value/pull/49) is explicitly
stacked on still-open #48, which depends on #47. No merge, force-push, automation
change, service purchase or other-project modification is part of this unit.
The 5 AM development schedule and independent production refresh remain separate.
