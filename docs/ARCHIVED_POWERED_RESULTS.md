# Source-bound archived numerical comparison — December 2, 2026

The [original design](ARCHIVED_POWERED_DESIGN.md) transfers the completed
known-answer procedure to five consumed archived cases. It does not change the
player model or certify a CAVAA ranking. All 17 contribution modules remain
unadmitted. Numerical agreement, player uncertainty calibration and observational
attribution are distinct requirements.

## Complete original result

The original comparison, frozen at `7f0eb4c` and executed with producer `80d1696`,
attempts all five cases. Every case stops before functional evaluation with
`positive finite mass-pilot integral required`. No call or runtime budget is
exhausted. No player mean or endpoint agreement decision can be drawn from this
arithmetic failure. The failed objects and their fit traces are retained, and
exact offline reconstruction reproduces all five objects and the manifest.

| Case | Contrasts / prior settings | Actual target calls | Build seconds | Replay seconds |
| --- | --- | ---: | ---: | ---: |
| Real evolving QB | 171 / 3 | 9,649 | 92.8 | 95.3 |
| Real team control | 211 / 1 | 8,523 | 25.1 | 28.9 |
| Continuous prior, trial 0 | 57 / 1 | 10,548 | 101.6 | 99.4 |
| Continuous hierarchy, trial 0 | 57 / 1 | 8,686 | 84.8 | 89.2 |
| Fixed year changes, trial 0 | 57 / 1 | 10,471 | 95.3 | 98.1 |

All actual calls above are coarse-target calls; none reaches fine integration.
Reserved batch work can exceed actual solves when an exact coordinate is served
from the density cache, or when an evaluation stops partway. The initial v1
interpretation incorrectly attributed the gap solely to partial failures.
The [complete v1 receipt](audits/2026-12-02-archived-v1.json) preserves both counts,
the source manifest, every case and exact replay evidence. Report root:
`cdda8d4be7eaaedd69eb83961d90cb2ea771ae727fc1ee98cac2125248b904bf`.
Reconstruct v1 with its recorded producer `80d1696`; the repaired v2 adapter must
reject the old plan/source binding rather than pretend to be its producer.

## Diagnosed defect and frozen repair

The proposal mass pilot forms `exp(log_target - log_proposal)`. Its unnormalized
target contains an arbitrary additive log constant. The NFL archive is large
enough for a valid target's absolute scale to fall outside floating-point exponent
range. An independent Gaussian example shifted by -100000 reproduces the same
failure. That does not imply a zero posterior probability or missing football
information.

The [separate repair design](ARCHIVED_LOG_SCALE_DESIGN.md), committed at `3713fcf`
before repaired tests, subtracts one coarse log-target value at the already fixed
initial proposal mean. Multiplying an unnormalized density by one positive
constant cancels from every normalized posterior expectation. The change preserves
relative probabilities, likelihood, priors, component allocation rules and all
acceptance tolerances. The recorded reference point is chosen before discovery
or integration; its extra target call is counted. There is no clipping, jitter,
zero replacement, seed selection, interval widening or sample top-up.

At log scales 0, -100000 and +100000, the synthetic centered density agrees at
fixed coordinates to absolute error 1e-9, and the proposal fits complete. The full
Gaussian/Student-t synthetic engine also passes its unchanged signed-mean and
endpoint agreement tests at both extreme constants, including all three own-mass
normalizers. These are arithmetic regression tests, not fresh NFL calibration.
The unchanged numerical package hash is
`8bd95cbcb8ac051949d84dc7d28a20234bfaca1522a8a66b8ee668b27bc57b7e`.

The v2 plan, frozen at `47f4e8e`, binds the complete failed v1 and exact replay
receipt. Producer `fb056a6` begins the same five consumed cases, randomizations
and budgets, with two workers and no network access. It is stopped before any
case record is emitted, after review and a synthetic reproduction establish a
second implementation defect. The [interruption receipt](audits/2026-12-02-archived-v2-interrupted.json)
retains its source/plan identities and log hashes. All five cases are unreported;
this attempt is neither a complete numerical study nor five numerical failures.

## Exact cache-aware work reconciliation

The unchanged numerical target caches log densities at exactly repeated
coordinates. Its evaluation counter counts actual conditional solves, while the
work budget reserves every requested call. The v2 adapter incorrectly requires
these different counts to be equal when a case completes. A synthetic reproduction
has 2,199 reserved requests, 2,192 actual solves and seven cache hits. Its numerical
checks pass, yet the original accounting assertion rejects the result.

The [separate design](ARCHIVED_CACHE_ACCOUNTING_DESIGN.md) is frozen at `e845dac`
before testing that diagnosis. The replacement adapter observes existing cache
hits without changing the target or buying extra samples. Complete cases must
reconcile reserved work exactly to actual solves plus cache hits; failures may
retain unused batch reservations. Tests exercise the actual source cache method,
exception paths, corrupt counts and byte-identical cached/uncached numerical
outputs. No statistical gate is weakened to accept the repair.

The v3 plan at `7aa420e` binds both prior attempts and retains all five cases,
the same randomizations, 160,000-call/7,200-second per-case bounds and at most two
workers. Progress messages distinguish proposal fitting and integration, and
report completed batches at fixed reservation-count milestones. These messages
are operational observations, not new estimates or changes to evaluation work.
All attempts remain consumed development evidence.

## Complete repaired archive: rejected on precision

Producer `42bbe216276b9a6fcde4f3c7a3c63140e3fdd266` completes all five cases.
Two pass and three fail the unchanged numerical-accuracy rules. There is no
remaining construction, work-accounting, source-hash or budget failure. All
primary QMC checks pass. The report is
`03ab376b32097f651844b59f141353c05ea22e88835e2aba6ab5729eac897bd8`, with five
objects plus the manifest totaling 182,788,530 bytes. The complete semantic
analysis and separate variance diagnosis succeed. Exact offline replay reproduces
all five objects plus the manifest without changing the six-file inventory. The
[complete v3 receipt](audits/2026-12-02-archived-v3.json) records the original and
reconstructed decisions, timings, inventory, source bindings and variance analysis.
The scientific rejection is unchanged; replay adds no independent validation trial.

The limits below are **.01 posterior-SD for means** and **.001 for endpoint CDFs**.
Each entry includes its simultaneous numerical allowance, across all declared
coordinates. The real-QB row takes the maximum over all three prior settings.

| Case | Mean bound, SD | Endpoint-CDF bound | Requests | Build seconds | Replay seconds | Decision |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| Real evolving QB | 0.032114 | 0.002454 | 153,143 | 2,187.3 | 2,989.1 | Fail precision |
| Real team control | 0.002346 | 0.000193 | 152,023 | 845.8 | 932.0 | Pass |
| Continuous prior, trial 0 | 0.004126 | 0.000927 | 154,041 | 1,809.7 | 2,983.7 | Pass |
| Continuous hierarchy, trial 0 | 0.044948 | 0.002000 | 152,115 | 1,516.1 | 2,101.4 | Fail precision |
| Fixed year changes, trial 0 | 0.051877 | 0.002675 | 153,970 | 1,471.5 | 1,631.5 | Fail precision |

Across all cases and prior settings, every point discrepancy is inside its
tolerance, and no numerical confidence set lies wholly outside the tolerance
band. This does not establish adequate accuracy: the allowances remain too large
to exclude unacceptable error. The primary QB bounds are 0.030443 SD and 0.002293
CDF. Its 171 means include 78 numerical allowances exceeding .01; the lower and
upper endpoint counts exceeding .001 are 76 and 40. These are contrast coordinates,
not distinct players or independent validation trials.

All 765,292 requests reconcile to 764,682 actual conditional solves plus 610
observed cache hits. No cache reuse buys additional samples. Each prior retains
its own mass and the entire first-unit/equal-player/opportunity-weighted family.

## Failure decomposition and next decision

The separately committed diagnostic `435f684` linearizes each saved ratio at
its own block's mean mass, preserving the empirical coarse/correction covariance.
It is a posthoc description of existing replicates, not a replacement confidence
construction. At the worst checked mean/lower/upper coordinate in every failed
case and prior block, the coarse integral accounts for essentially all measured
variance; the fine-correction fraction is below 3e-20. Increasing fine-correction
work is therefore unsupported by these observed failures.

The current controls produce little gain in these failed cases and sometimes
increase variance. Retain the paired plain comparison, without substituting it:

| Failed case, primary prior, worst checked mean | Controlled delta-method SE | Paired plain SE |
| --- | ---: | ---: |
| Real evolving QB | 0.00574025 | 0.00578080 |
| Continuous hierarchy | 0.01086348 | 0.01086931 |
| Fixed year changes | 0.01138335 | 0.01132075 |

This diagnoses the remaining coarse-integration precision problem. It does not
prove that the four exposure-based endpoint anchors, proposal shape or allocation
pilot individually caused it. Do not choose a favorable replacement from these
evaluation replicates. The next bounded modeling unit should preregister one
control-layout alternative trained independently across the full contrast family,
compare it with the current layout at fixed work on fresh known-answer draws,
and reject it if coverage or precision fails. Freeze the precise alternative and
decision rules before those draws. Do not top up this study, relax its limits,
rerun unchanged known-answer validation, or reinterpret this rejection as a pass.
The 192-fit player-calibration campaign remains blocked by this prerequisite.

## Interpretation and product scope

Every QB benchmark contrast remains in the decision, including the equal-player
and opportunity-weighted sensitivities. The primary first-unit benchmark stays
independent of qualification. Each prior uses its own normalizing mass, and one
simultaneous numerical confidence construction covers the whole declared family.
The team control is a numerical diagnostic; its coefficients are not individual
defensive scores. Shared/team components remain outside individual QB contrasts.

The archive includes every completed game at its November 7 cutoff, retaining
negative contributions. It is not a December 2 ranking or current-form estimate.
The 192-fit player calibration, observational review, general exposure proof and
cross-position admission remain unfinished. Defense and the information-loss
workstream remain required. Successful independent Explorer publication does not
admit scoring or replace the original MVP product.
