# Fixed coarse-work comparison and solver recovery — November 26

**No budget passes the complete frozen selection rule. No CAVAA module is admitted.**
Increasing coarse computation resolves the two curved-case precision failures in
this study, but shared fitting failures block every arm. A separately frozen,
opt-in linear-algebra repair recovers the selected consumed failure. That repair
still needs fresh numerical confirmation and player-level validation.

## Frozen comparison

[Design](COARSE_WORK_DESIGN.md) bc35b36 precedes producer d013d13 and all draws.
Three settings use 1,024/2,048/4,096 coarse points per replicate, retaining the same
64 replicates, 32 correction points, independent fitting/pilot, target, controls,
precision limits and signed accounting. Fitting/pilot inputs match across arms;
evaluation domains are separate. Actual repeated fitting and evaluations count
against the fixed 90,000/160,000/300,000 target-call ceilings.

All sixteen cases are mandatory: fourteen consumed regressions and two new
geometries. Each arm requests 32 trials per case, giving 512 matched triplets and
1,536 arm-trials. Only the cheapest globally passing budget could proceed to a
new confirmation. Per-case winners cannot be assembled into a selected method.

## Results and cost

| Coarse points | Complete / requested | Failed | Precision successes / requested | Case screens passed / 16 | Actual target calls | First build trial-loop seconds |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1,024 | 510 / 512 | 2 | 484 / 512 | 12 | 42,687,045 | 889.458 |
| 2,048 | 510 / 512 | 2 | 509 / 512 | 14 | 76,110,405 | 1,028.467 |
| 4,096 | 510 / 512 | 2 | 509 / 512 | 14 | 142,957,125 | 1,307.069 |

No trials are unattempted. Two unique fitting failures recur across all three
arms: case 6/trial 24 and case 11/trial 20, both `SVD did not converge` before
final evaluation. Every failure stays in its requested denominator. The original
`selected_arm` is null. Two complete builds reproduce all 48 objects and the
manifest byte-for-byte. Concurrent-build runtime is not an isolated hardware
benchmark; repeated builds are not additional coverage evidence.

Both curved cases, 12 and 14, improve from 20/32 precision successes at 1,024 to
32/32 at both larger budgets. All their mean checks pass. Their maximum endpoint
CDF discrepancy plus numerical allowance changes as follows (limit .001):

| Case | 1,024 | 2,048 | 4,096 |
| --- | ---: | ---: | ---: |
| 12, consumed curvature | .00138314 | .000841513 | .000552926 |
| 14, fresh stronger curvature | .00134996 | .000798476 | .000558234 |

The rare remote-mode issue persists: case 8 discovers only one mode in one of
32 trials and fails precision once at every budget. More work is not uniformly
more accurate. In that case, the doubled arm's mean-1 RMSE increases from .000434
to .000642; lower-CDF-1 from .000127 to .000215; lower-CDF-2 from .0000119 to
.0000381. The corresponding MSE ratios are 2.19, 2.86 and 10.23. The quadrupled
arm also worsens case 1/mean-2 and case 2/mean-1 MSE by factors 1.09 and 1.52.
These are paired descriptive comparisons, not guarantees about asymptotic rates.
Every comparison, mode count and error decomposition is retained in the
[compact evidence](audits/2026-11-26-coarse-work.json).

Observed minimum marginal coverage counts across cases/coordinates are 27/32,
27/32 and 26/32 by arm. Small family-corrected severe-undercoverage screens have
low power; absence of a flag does not establish nominal 95% coverage. Failure of
complete confidence construction alone blocks the two fitting-error cases.

## Failure analysis and bounded repair

The [separate repair design](SVD_REPAIR_DESIGN.md), frozen at 56b69cc before producer
41edca5 and repaired controls, permits one deterministic alternative SVD driver.
Both failed 2,048-by-152 fitting matrices are finite. NumPy SVD and SciPy GESDD
fail; independent GESVD reconstructs them to relative errors 3.94e-15 and 5.35e-15.
Both probability modes were found in these failures. The defect is numerical
factorization, not insufficient integration points or evidence that QB/team
attribution has become identifiable.

The explicit `gesdd_then_verified_gesvd_v1` policy tries GESVD only after the
primary raises `LinAlgError`. It preserves the matrix, scaling, ridge objective,
random domains and sample counts. Reconstruction and both orthogonality identities
must meet the frozen `100 * eps * max(shape)` bound. Driver/fallback evidence is
saved. There is no jitter, clipping, extra regularization or second retry. Default
primary-only behavior and successful fit-record bytes remain unchanged; old plans
do not silently receive a new procedure.

Only the declared case 6/trial 24 is reintegrated at all three budgets, twice:

| Coarse points | Target calls | Max mean discrepancy + allowance (SD) | Max endpoint discrepancy + allowance (CDF) | Known-answer precision / joint coverage |
| --- | ---: | ---: | ---: | --- |
| 1,024 | 83,448 | .000130201 | .000673247 | pass / pass |
| 2,048 | 148,984 | .000103947 | .000276045 | pass / pass |
| 4,096 | 280,056 | .000115453 | .000193518 | pass / pass |

All three use the verified fallback, identical fitted coefficients and original
proposal geometry. Each record reproduces exactly. Case 11 receives the independent
matrix diagnosis only, not a full repaired integration. These selected consumed
controls establish recovery of a specific failure, not fresh calibration, global
budget selection or a revised parent decision. The original study remains immutable.
See [repair evidence](audits/2026-11-26-svd-repair.json).

## Receipts and reproduction

Original report: `d3984cc222964fd84278a2117f0a441672cdd770757c81dbfc63eb0373de56d0`.
Plan: `873954f7cc6fab574a6b09dcd81250abb5019ae93d3d5b586258cb203ef8eb28`.
Original kernel: `2e627163a39b6a2c06bdec79a98f2e4374d7cc8a484fbb7ed1027cebb9b66eeb`.
Repair report: `06758c49d91198f460fba45c264eb631965f2be0e1f8374d55ebab5ea779f7ab`.
Repair kernel: `f8826e22f3421572ae1f82615788525f973338a30dc9db0dfe4c20080d5281ca`.

Original stores are `data/derived/coarse-work-preflight` and the `-offline` sibling;
repair controls are in `data/derived/svd-repair-controls`. Full raw diagnostics are
in ignored `work/2026-11-26/full-audit.json`, with its hash in the compact evidence.
Pin d013d13 to reconstruct the original study; its full semantic validation and
byte comparison finished before numerical-source changes. All parent objects were
hash-verified again after repair. The repaired kernel deliberately cannot masquerade
as the original. Use producer 41edca5 for the two diagnostic scripts and
`scripts/replay_svd_failure.py`; its CLI records the separate consumed-control
manifest. Raw stores and required parents remain local, not durably retained remotely.
The archived NFL runner rejects the original report before reading NFL inputs.

## Decision, verification and next milestone

The bounded comparison is complete; do not repeat it as unfinished work or replace
its null selection. The evidence supports **2,048 coarse points with the verified
solver as a candidate hypothesis for a new frozen confirmation**, not an adopted
method: doubling clears the curved screens, while quadrupling adds no case-screen
passes at substantially higher cost. Fresh confirmation must retain all regression
cases, reserve new draws/geometries, and measure numerical-error coverage before
any full numerical certification or archived NFL comparison. Rare discovery misses,
adverse errors, unfinished 192-fit player calibration and observational attribution
remain explicit blockers. No outcome, prior, interval or acceptance rule is relaxed.

Before repaired controls, `make check PYTHON=.venv/bin/python` passes 570 Python
tests, 27 frontend contracts, Ruff/format, TypeScript/build, compilation and whitespace.
Independent QR references protect regularized signed coefficients; forced failures
exercise fallback and reject corrupt factors. Legacy success records are identical.
Original-producer [hosted CI](https://github.com/AryanParte/nfl-player-value/actions/runs/45912168256)
passes Python 3.11–3.13 and dashboard/Chromium. Repair/final-head CI has not run:
the remaining push is blocked by Git authentication/transport, with local commits
preserved. [PR #39](https://github.com/AryanParte/nfl-player-value/pull/39) stays
draft until the complete change is uploaded and its hosted checks inspected.

Original player artifacts are unchanged: 57 QBs / 122 completed archived games /
8,996 dropbacks ending November 7 evening. No new NFL outcomes or sealed Week 10
evidence were read. Benchmark/eligibility separation, negative values and cumulative
accounting persist. Defense, cross-position admission and ranked history remain
required. No new dependency or service cost; Explorer deployment is still distinct
from an admitted CAVAA leaderboard.
