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
The complete v3 study and its exact reconstruction remain pending at this
producer checkpoint. All attempts remain consumed development evidence.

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
