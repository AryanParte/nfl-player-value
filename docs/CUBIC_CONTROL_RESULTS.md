# Fixed cubic control results — December 5, 2026

**Reject progression; no scoring module is admitted.** The fixed cubic candidate
improves combined new-case tolerance-scaled MSE by 14.33%, but fails precision on
both curved cases. All 256 independent shared constructions finish, producing
512 paired outcomes with no execution failures or unattempted trials. Sharing
draws does not create 512 independent replications.

[Design e9516c5](CUBIC_CONTROL_DESIGN.md) precedes new evaluation. Producer
`bd7cafe` binds the historical kernels and adapters unchanged. The initially
omitted comparator selection-norm field is made explicit as its existing `1e-12`
before testing/execution; no numerical setting changes. Every requested outcome
is retained. No seed, tolerance, interval, prior, player model or gate is changed
after results, and no favorable retry or top-up occurs.

## Complete comparison

Each precision cell is successes / 64; 58 are required in every case.

| Case | Evidence scope | selected8 precision | cubic precision | cubic MSE / selected8 | Joint coverage, selected8 / cubic |
| --- | --- | --- | --- | --- | --- |
| 20, correlated curved | Consumed geometry, new draws | 3 | 6 | .9496 | 64 / 62 |
| 21, correlated mixture | Consumed geometry, new draws | 64 | 64 | .8862 | 63 / 64 |
| 22, correlated curved | New geometry and draws | 50 | 53 | .8562 | 61 / 63 |
| 23, correlated mixture | New geometry and draws | 64 | 64 | .8670 | 61 / 62 |

The new-case combined MSE ratio is **.8567276351**, below the fixed .9 limit;
neither new-case ratio exceeds 1.1. Passing that efficiency rule cannot override
the failed precision screens. All 512 deliberately wrong endpoint families are
rejected. Every point estimate is within tolerance, but 144 paired outcomes fail
once the original numerical allowance is added (75 selected8; 69 cubic). No
confidence set is wholly outside the tolerance band. These are insufficiently
precise agreement checks, not evidence that numerical error is zero.

No arm triggers the frozen family-adjusted undercoverage flags. That is not a
calibration certificate: cubic's minimum marginal coverage is 56/64 on case 20,
with descriptive pointwise exact 95% interval 76.85%–94.45%. Selected8 reaches
only 54/64 on one case-23 coordinate, interval 73.14%–92.24%. These minima are
selected posthoc and their intervals are not simultaneous. The small screen has
limited power; retain the adverse coordinates for any future powered evaluation.

## Failure analysis

For each case, choose cubic's worst mean and CDF MSE coordinates posthoc, then
compare those same coordinates across arms. Preserve own-prior normalizers and
signed numerator/denominator and coarse/correction covariance. Training and
integration diagnostics measure different objectives.

At case 20's lower CDF, prior block 1 / contrast 0 (zero-based):

| Diagnostic | selected8 | cubic |
| --- | --- | --- |
| Unregularized training residual energy | 16,802.067 | 12,189.753 |
| Regularized training residual energy | 16,802.068 | 12,189.770 |
| RMS numerical standard error | .00028151 | .00027338 |
| Trials failing this coordinate | 52 | 50 |

The training residual falls about 27.45%, but the standard error falls only
2.89%. Cubic's projection floor and regularized residual almost coincide;
the checked coarse contribution is 99.96% of delta variance. The diagnosis does
not support ridge adjustment or more correction work as a sufficient repair.

The new curved case shows the same mismatch: its checked upper-CDF training
energy drops from 7,416.75 to 4,508.03, while standard error falls from .00020575
to .00019132. Precision still reaches only 53/64. On mixture cases 21 and 23,
the checked CDF standard errors get worse, from .00005314 to .00005979 and
.00004591 to .00005291 respectively, despite lower average MSE. Aggregate error
improvement cannot substitute for checking every coordinate or its uncertainty.

The additional saved-component diagnosis conserves the weighted ratio residual
and its variance, including negative cross-component covariance. On case 20,
each cubic proposal slot contributes about 9.6%–15.7% of the checked coarse
variance through its diagonal term; cross-covariance contributes +1.22%. Case 22
has about 9.9%–14.5% per slot and -0.37% cross-covariance. The curved bottleneck
is diffuse rather than a single visibly starved proposal slot. These are fitted
slot indices, not stable identified modes across random fits. Mixture-case
variance is more concentrated and the candidate can worsen individual endpoints.

A separate source inspection identifies an allocation-scope limitation:
`family_study.execution_plan` supplies columns 1–24, and `pilot_allocation`
uses mass column 0. Thus the shared independent pilot optimizes a sum of
primary-prior ratio variances, while the gate checks all three priors and its
worst coordinate. It does not use the two sensitivity blocks, although their
pilot values are retained. This is not hidden leakage or a revision of the
frozen comparison; both arms intentionally share that existing pilot. Nor does
the scope mismatch prove that allocation explains the diffuse curved error.

**Next bounded unit:** preregister a full-family allocation comparison at the
same total target work. Use each block's own pilot normalizer, examine the
sum-versus-worst-coordinate objective explicitly, and test independent fresh
geometries/draws. Keep selected8 as the established comparator; do not promote
the rejected cubic method or automatically add another polynomial degree.
Density conservation, complete counts and covariance must pass before evaluation.
No new allocation is selected from these saved evaluation results. Powered
numerical coverage, archived transfer, player calibration and observational
review remain required before any contribution module can be admitted.

## Verified implementation, cost and evidence

The candidate adds all 20 cubic Hermite products per four-dimensional Gaussian
kernel: 344 features versus selected8's 184. Each has exact zero integral against
the full proposal, including Student-t strata. Independent quadrature checks
all products and their orthogonality after correlated transforms. A known negative
polynomial integral and an independent augmented least-squares calculation pass.
These facts validate the implementation, not its numerical coverage or NFL value.

Both arms share fitting responses, the independent allocation pilot, proposal
and evaluation draws. Actual target requests range from 148,969 to 149,780,
below the unchanged 160,000 cap per construction. The 256 raw trial objects total
2,728,234,875 bytes locally outside Git. Build time is 717.25 seconds
with at most two workers. Mean shared-fit cost is .314 seconds; feature evaluation
is .949 seconds for selected8 and 1.222 for cubic per construction. Timings are
machine-specific and separate from deterministic evidence. No new dependency,
paid service, data purchase or automation change is introduced.

Report: `54549110a32df101bd071a857a16a58d9d2c4cdd29bd8e81281a6a68124a22fb`.
Store: `data/derived/cubic-control`, ignored by Git. The first complete semantic
analysis, extended component analysis and replay preflight pass. Exact read-only
reconstruction reproduces all 256 objects and the manifest byte for byte in
716.43 seconds. This adds no independent trials or scientific calibration evidence.
The [audit](audits/2026-12-05-cubic-control.json) records complete metrics, failure
diagnosis, identities and verification. No NFL archive or sealed scoring holdout
is read. Player calibration and observational admission remain unfinished.

With the retained local store and pinned environment, use `scripts.cubic_study`
with `--store data/derived/cubic-control verify REPORT_ID` or `replay REPORT_ID`.
Run it as a module with `PYTHONPATH=src`, `OPENBLAS_NUM_THREADS=1` and
`OMP_NUM_THREADS=1`. The component diagnosis is
`python -m scripts.analyze_cubic_controls data/derived/cubic-control REPORT_ID`.
Raw research objects remain local; Explorer release packages do not retain them.
Rebuilding requires a new empty store and the pinned producer/environment, never
overwriting this evidence. Ordinary PR CI does not execute this large study.

## Separate concrete release repair

The latest Explorer refresh, run 47445316598, retains and remotely replays its
candidate but exceeds the publisher's 20-minute cap during the final freshness
check. GitHub explicitly reports the timeout; deployment is skipped. The
publisher cap increases to 30 minutes with every readiness/replay gate intact.
Production-boundary tests pass, but deployment under the new cap needs an
owner-merged main run. A retained Explorer is not a deployed update or a CAVAA
leaderboard. See the [production runbook](PRODUCTION_REFRESH.md).

Implementation and review: [PR #46](https://github.com/AryanParte/nfl-player-value/pull/46).
