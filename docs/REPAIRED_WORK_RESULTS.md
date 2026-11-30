# Repaired numerical-reference confirmation — November 29

**All eighteen cases pass the frozen screen. No CAVAA module is admitted.**
Both offline builds complete all 2,304 requested randomizations. Nine individual
trials fail precision; none is removed or retried. This supports moving the fixed
candidate to a separately frozen, more informative numerical validation stage.
It does not certify nominal coverage, authorize the archived NFL runner or resolve
player attribution. The original three-budget rejection remains unchanged.

## Frozen design and implementation

[Design](REPAIRED_WORK_DESIGN.md) commit `648d49d` precedes producer `c8bb6c2` and
all new draws. The candidate uses 2,048 coarse points per replicate, 64 independent
scrambles, 32 paired correction points, independent 2,048-point control fitting,
and the explicit verified SVD fallback. No target, prior, ridge objective,
interval, tolerance or work cap was changed after outcomes. All sixteen consumed
geometries receive fresh randomizations; cases 16–17 are new frozen geometries.

The runner retains each complete logical case through the existing hashed block
format. It does not trim failed records or raise the 128 MiB object limit. The
global summary can be verified only by consuming every case, including semantic
reconstruction of fitting records, raw-integral decisions and work accounting.
The reconstruction repeats the same randomizations and is not a second sample
for coverage inference.

## Complete results and cost

All 2,304 confidence constructions complete, with no unattempted trials. Precision
passes in 2,295/2,304 trials. Every case exceeds the frozen 116/128 precision
requirement, and every joint/marginal severe-undercoverage screen passes. All
2,304 trials reject the deliberately incorrect endpoints; the separate endpoint-
only diagnostic also excludes both incorrect endpoints in every trial.

| Case | Precision / 128 | Joint covered / 128 | Pointwise exact 95% interval | SVD fallbacks |
| --- | ---: | ---: | --- | ---: |
| 0 | 128 | 121 | 89.1%–97.8% | 0 |
| 1 | 128 | 123 | 91.1%–98.7% | 0 |
| 2 | 128 | 119 | 87.1%–96.7% | 0 |
| 3 | 128 | 120 | 88.1%–97.3% | 0 |
| 4 | 128 | 119 | 87.1%–96.7% | 0 |
| 5 | 128 | 122 | 90.1%–98.3% | 0 |
| 6 | 128 | 125 | 93.3%–99.5% | 0 |
| 7 | 126 | 119 | 87.1%–96.7% | 0 |
| 8 | 123 | 119 | 87.1%–96.7% | 0 |
| 9 | 128 | 121 | 89.1%–97.8% | 0 |
| 10 | 128 | 125 | 93.3%–99.5% | 0 |
| 11 | 128 | 125 | 93.3%–99.5% | 1 |
| 12 | 127 | 124 | 92.2%–99.1% | 0 |
| 13 | 128 | 117 | 85.1%–95.6% | 0 |
| 14 | 127 | 121 | 89.1%–97.8% | 1 |
| 15 | 128 | 118 | 86.1%–96.2% | 0 |
| 16 (new) | 128 | 121 | 89.1%–97.8% | 0 |
| 17 (new) | 128 | 121 | 89.1%–97.8% | 1 |

These intervals describe joint coverage in each fixed geometry; they are pointwise,
not simultaneous across the table. Raw errors, all marginal intervals, precision
components and unfavorable comparisons are in the
[compact audit](audits/2026-11-29-repaired-confirmation.json).

The two complete builds produce the same **54 objects plus one manifest**.
Both full semantic traversals pass before byte comparison. Numerical source stays
unchanged throughout. The original three-arm rejection is neither overwritten
nor combined with these fresh trials.

One build uses **343,750,878 counted target calls**. Trial-loop times are
5,651.746 seconds for the primary and 5,673.406 seconds for reconstruction.
These measurements exclude preparation, semantic validation and diagnostic analysis;
the builds run concurrently, so they are not isolated hardware benchmarks. The
128 MiB object cap is retained. No dependency or recurring-service cost is added.

## Failure analysis

Seven precision failures occur in remote-mixture cases 7 and 8, each with only
one discovered mode. Case 7 fails at trials 54 and 67; case 8 at 5, 47, 91, 94
and 115. Six of those seven also fail joint coverage. Case 8 trial 5 covers the
answer but its numerical allowance is too large to meet the requested precision.
Other one-mode fits can pass precision: discovery count is a descriptive failure
mechanism, not permission to select a favorable subset or an alternative method.

The other two failures are curved targets. Case 12/trial 51 has maximum endpoint
discrepancy plus allowance `0.0010007796296135837`, above the unchanged `.001`
limit; it also misses joint coverage. Case 14/trial 55 has
`0.0010914499525080251` and does cover the known answer. Neither is rounded into
a pass or given more work. These cases have one expected mode; treating every
one-mode fit as a missed component would be incorrect.

The retained nine failure records include the complete numerical bounds, random
identities, mode counts and solver evidence. Primary factorization succeeds in
each of these nine; they are not recurrences of the earlier convergence error.
The new study uses the primary driver in 2,301 trials and the verified fallback
in three: case 11/trial 89, case 14/trial 100 and new case 17/trial 48. All three
pass precision and joint coverage, with relative reconstruction errors between
4.62e-15 and 5.36e-15 and orthogonality errors below 3.64e-14, within the frozen
4.55e-11 tolerance. Their exact replay provides fresh recovery evidence. The
separately consumed fallback controls still remain separate evidence.

Controls are not uniformly better than the paired plain estimator. Case 7's
mean-1 and upper-CDF-1 RMSE ratios are 1.014 and 1.034. Case 8's mass and lower-
CDF-1 ratios are 1.000297 and 1.000172. Remote-mode errors dominate despite most
other ratios improving. Case 7's mean-2 RMSE is .03326 SD and its largest point
error is .29004 SD; case 8's largest point error is .08748 SD. Maximum endpoint
point errors are .02499 and .02004. All defined estimates, including failed
precision trials, enter these summaries. No diagnostic subset becomes a winner.

## Interpretation and next decision

With 128 trials per case, the joint severe-undercoverage test rejects only at
111 or fewer covered trials. Its power at true 90% coverage is about 13.9%.
Observed joint coverage ranges from 117/128 to 125/128. The lowest marginal
coverage is 114/128 (89.1%) for case 7/mean 2 and case 8/upper endpoint 1; case 4
and the new curved case 16 each have 115/128 at upper endpoint 1. These adverse
results remain explicit even though they do not cross the frozen family screen.
Intervals for the lowest observed coordinates do not adjust for selecting those
coordinates after inspection; they are not simultaneous undercoverage claims.
Nonrejection therefore cannot certify nominal 95% coverage. Report pointwise exact
95% binomial intervals, and do not pool heterogeneous geometries into a single
binomial confidence claim. The eighteen joint tests and 126 marginal tests are
two separate families with alpha `.01` each; their combined union bound is `.02`,
not `.01`. This clarifies the frozen formulas without changing a gate.

The next model-centered unit must freeze the full numerical-validation design,
its precision/coverage interpretation, fresh random domains and bounded cost
before new outcomes. It must carry the remote-mode failures and lowest marginal
coverages into that decision rather than repeatedly running this small screen
until results look favorable. Existing full-certification/archived-comparison
prerequisites and the unfinished 192-fit player calibration remain in force.
No numeric-reference pass alone establishes an observational player contribution.

Power/cost calculations inform that next design without choosing a new sample
size or changing this study's rules. At the same family thresholds, 256 trials
per case would have only 49.7% joint-test and 26.7% marginal-test power against
true 90% coverage. At 512 these become 87.3% and 75.2%; at 768, 98.4% and 94.8%.
A simple linear projection from this concurrent run is approximately 3.14, 6.28
and 9.42 trial-loop hours per build, respectively, before validation or replay.
The future freeze must reconcile informative evidence with bounded computation;
blindly doubling the trial count would not solve the power problem. These are
planning diagnostics, not new trials, selected settings or an execution promise.

The first-unit positional benchmark, both sensitivity benchmarks, negative
cumulative 2026 points, eligibility independence and nonduplicated accounting are
unchanged. The archive still ends November 7 evening. No model input or sealed
Week 10 evaluation is read by this offline study. Production readiness capture
is a separate operation. Defense and cross-position comparability remain required;
unsupported scores are unavailable.

## Verification

Before new draws, the full local check passes 574 Python tests and the existing
frontend/style/build checks. Independent moment algebra and reversed convolution
were then added to verify both new geometries' known answers; all eight endpoint
CDFs agree within `1e-9`. The later complete check passes 575 Python tests and 27
frontend contracts plus Ruff, adopted formatting, compilation, whitespace,
TypeScript and the production build. Both convolution implementations use SciPy;
this is an independent representation, not an independent numerical library.

Hosted producer CI and the separate answer-verification commit pass Python
3.11–3.13 and dashboard/Chromium. Software tests cover fixed plan identity,
streaming equivalence, complete failed/unattempted denominators, corrupt or
reordered data, missing cases, exact binomial answers and refusal before NFL
inputs. These tests and exact replay are distinct from scientific validation.

## Receipts and reproduction

- Report: `a74febbc01aba5aecb4d88b7133222fd875fb81fec84e0130daa35079f3b6e9b`.
- Frozen plan: `147381d441a9c6ca32746a016b00fc008fab9b07772142327bf4c34b0bd5aac9`.
- Numerical source: `5b9e52ebad45a3b0bf38ecfbc67bc9370d249ed020c9a9c3c01d7c6eba8039b6`.
- Producer: `c8bb6c2ed3666d2b68c833df794bd9b0c8ba0ac7`.
- Full diagnostic JSON: 15,664,386 bytes, SHA-256
  `5f7fcfc5b80459fe5bba6c90a1f34679d8ac093de04fd7ab85c9907ebfa64254`.

Both original builds used the clean producer and frozen plan:

```sh
PYTHONPATH=src OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 .venv/bin/python -m nfl_value.mode_preflight_cli --store data/derived/repaired-work-confirmation --plan config/repaired-work-preflight-v1.json --offline build
```

The second used `data/derived/repaired-work-confirmation-offline`. Build manifests
record the producer revision; a different Git revision produces a different
manifest even with identical numerical source. To reconstruct an existing saved
report under its recorded revision and unchanged source, use the CLI's `replay`
subcommand with that store and report ID. Do not reset unfinished work to change
checkouts. The full analysis and byte comparison are reproducible with:

```sh
PYTHONPATH=src OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 .venv/bin/python scripts/analyze_confirmation.py data/derived/repaired-work-confirmation a74febbc01aba5aecb4d88b7133222fd875fb81fec84e0130daa35079f3b6e9b --reconstruction data/derived/repaired-work-confirmation-offline
```

The saved environment is Python 3.13.2, NumPy 2.2.6, SciPy 1.15.3 and Apple
Accelerate on arm64 Darwin. CI verifies supported software platforms; it is not
an exact full-study replication across linear-algebra libraries. Raw stores and
full analysis remain local/ignored, not durably retained remotely. Compact
per-case evidence, all failure/fallback identities, full-analysis hash and power
calculations are committed. No NFL archive is needed for this known-answer study.
See [learning](learning/2026-11-29.md) and [milestones](MILESTONES.md).
