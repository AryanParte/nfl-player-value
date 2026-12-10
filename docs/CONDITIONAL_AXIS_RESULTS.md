# Conditional integration fails the bounded feasibility check

The [December 7 frozen design](CONDITIONAL_AXIS_DESIGN.md) completes all 144
requested conditional profiles. Neither fixed inner rule is profile-feasible.
Do not launch the larger randomized comparison with either rule. This is an
intermediate numerical result; **no CAVAA contribution module is admitted**.

Design commit `8c58728` precedes producer `e628e9b` and the new evaluations.
The parent allocation study and all existing package kernels remain unchanged.
This unit is stacked on open [PR #47](https://github.com/AryanParte/nfl-player-value/pull/47),
branch `codex/conditional-axis-study`; main is still owner-merged `e30fd85`.

## What the implementation establishes

The normal/Student-t conditioning laws pass independent joint/marginal density
and moment checks. A known negative integral and a globally zero control with
nonzero component expectations verify original mixture weighting and signed
accounting. The integrand retains the complete proposal denominator. Each of
three prior blocks keeps its own normalizer and all eight synthetic contrasts.
These numerical prior blocks are not the three positional benchmarks.

Two reference coordinate systems and both inner orders were attempted on every
profile. All 144 executions complete, with zero execution failures or unattempted
profiles. Only 92 references meet their stronger verification requirement.
The remaining 52 are unverified references, not established true answers.

| Consumed geometry | Verified references | Order 16 passes | Order 32 passes | Order 32 center profiles | Prospective total target calls |
| --- | ---: | ---: | ---: | ---: | ---: |
| 20 | 48/72 | 0/72 | 14/72 | 5/8 | 149,700 |
| 24 | 44/72 | 0/72 | 11/72 | 5/8 | 149,640 |

These are deterministic profile counts. Repeated proposal strata share geometry;
the 144 profiles are not independent coverage trials. No binomial coverage claim
or .95 uncertainty certification follows from this table.

## Failure diagnosis

Both rules miss the frozen requirements even where references verify. For order
32 on geometry 20, one controlled lower-endpoint integral differs by .00497753
relative to its own plain conditional mass, versus the .0001 inner-CDF allowance.
On geometry 24, a controlled mass error is .00331978, versus .0001 allowed.
These are local conditional integral errors, not estimated NFL points or global
posterior bias. Exact error vectors and all prior/functional groups are retained
in the [audit](audits/2026-12-07-conditional-axis.json).

The failure is not created solely by wrong-endpoint diagnostics. Removing those
columns for descriptive analysis leaves order 32's passing counts unchanged at
14 and 11. Neither plain nor controlled integration is uniformly accurate:
order 32 passes the plain half on 26/72 and 24/72 profiles, and the controlled
half on 19/72 and 21/72. Neither alternative may be promoted by selecting a
favorable channel, profile or prior after seeing results.

All adaptive reference integrations report convergence, but their reported
errors fail the own-mass-relative requirement on 24 and 28 profiles. The two
reference transformations also disagree beyond that limit on 9 and 18 profiles,
respectively; these counts overlap. Diagnostic error summaries use verified
references only. Tiny local masses can make this relative check stringent, and
both reference calculations share SciPy. This is conservative feasibility
evidence, not a rigorous global bias bound or proof that all conditioning methods
fail. The failed checks are retained without increasing budgets or tolerances.

## Work and reproducibility

Total target requests: 468,884 of the 1,200,000 verification limit. That comprises
24,908 setup requests, 2,304 order-16 requests, 4,608 order-32 requests and 437,064
adaptive-reference requests. Reference verification cost is separate from the
prospective estimator cost; it is not presented as free production computation.
The original 160,000-per-method budget remains feasible arithmetically: order 16
leaves 16 outer nodes per component and order 32 leaves eight, each using 2,048
inner calls per replicate plus unchanged setup/pilot/correction costs. This does
not establish an efficiency gain, precision or coverage.

The source-bound report is
`5e5abf4d0b0950eecc4728e71cb47228c0711dea0899d9c3157bc6ecc1d889f1`,
stored at `data/derived/conditional-axis`, outside Git. Its 144 objects and
manifest use 9,638,472 bytes. Full semantic reconstruction passes. Exact read-only
replay reproduces all 145 files byte for byte, including every adverse result.

```sh
PYTHONPATH=src OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 \
  .venv/bin/python -m scripts.conditional_axis_study \
  --store data/derived/conditional-axis verify \
  5e5abf4d0b0950eecc4728e71cb47228c0711dea0899d9c3157bc6ecc1d889f1
```

Use `replay` to reconstruct every saved byte without creating a second evidence
copy. Do not rebuild, top up or describe replay as new independent evidence.
The Python suite and frontend formatting/contracts/TypeScript/build checks pass
locally. The additional diagnosis tests pass separately. Hosted CI and browser
results must be checked on the final pushed commit; they are not implied by these
local results. Project servers remain stopped and the Week 13 local pointers
are unchanged.

## Decision and next model milestone

Stop the broad campaign with fixed quantile quadrature. Do not automatically
increase order, widen intervals, change priors or relax the old precision gates.
The pilot exposes an inner-approximation error that outer replicate intervals
would not measure. Its conservative local requirement does not quantify the
method's global error, so a direct global-error or unbiased alternative would
need a new scientific design, not a retrospective gate change.

Next freeze a small **unbiased residual correction** feasibility study before
any new draws: for an independently chosen integrable approximation h of an
inner function g, use integral(h) + g(U) - h(U), U uniform. Its expectation is
integral(g); all approximation and residual evaluations must count against the
same work budget. This is a justified hypothesis for removing the observed
unmeasured inner bias, not a demonstrated efficiency fix or an admitted model.
Require analytical integral/variance checks and fresh replicated known-answer
coverage, with one bounded alternative and no order search. If it cannot meet
the original budget/precision, document that result before another method change.

The 192-fit player calibration, observational attribution, missed-game/stint
participation, defensive lineup/role evidence and cross-position admission remain
unfinished. The live Explorer and independent refresh do not supply a ranked
product. All 17 modules remain unavailable; the scoring archive still ends
November 7 evening. The existing daily 5 AM schedule and other project are unchanged.
