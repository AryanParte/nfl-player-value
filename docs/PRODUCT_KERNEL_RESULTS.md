# Full-interaction product kernels — insufficient curved-case gain

All 32 constructions complete and exact read-only replay reproduces all 33
evidence files. The fixed candidate passes the two mixture feasibility screens
but fails both curved cases' required 50% diagnostic energy reduction. The overall
decision is **reject**. No numerical coverage campaign or NFL evaluation follows;
all 17 CAVAA modules remain unavailable.

## Results under the frozen rules

Ratios are against each construction's selected8 baseline, pooled over its eight
requested constructions. They are centered iid variance proxies on independent
development samples, not measured QMC MSE or error-interval coverage. All four
geometries were already consumed; fresh random draws do not make them fresh
football validation. This is not a paired comparison with yesterday's study.

| Geometry | Complete | Training ratio | Independent ratio | Worst coordinate ratio | Prospective maximum calls | Decision |
| --- | --- | --- | --- | --- | --- | --- |
| 20, curved | 8/8 | .490107 | .813731 | 1.007341 | 157,972 | Fail energy |
| 25, mixture | 8/8 | .307525 | .501445 | .992036 | 157,396 | Pass screen |
| 26, correlated curved | 8/8 | .477166 | .807058 | .988410 | 157,997 | Fail energy |
| 27, displaced mixture | 8/8 | .351348 | .555343 | .891751 | 157,416 | Pass screen |

Every geometry passes the <=1.1 worst-coordinate check and every construction
fits the unchanged 160,000 prospective target-call cap. The mixture energy limit
is 1; the curved limit is .5. Neither the .01 posterior-SD / .001 endpoint-CDF
precision requirements nor their confidence procedure changes. A mixture screen
pass alone cannot certify an estimator or admit a player score.

## Failure analysis and decision

Full coordinate interactions help under this diagnostic, but not enough. The
curved cases retain 81.37% and 80.71% of baseline energy, versus training ratios
49.01% and 47.72%. Their empirical unregularized training projection floors are
48.32% and 47.04%. Those finite-matrix floors are not population lower bounds;
training fit cannot substitute for independent transfer. No new ridge, center,
bandwidth or width is selected from these results.

The weakness includes real endpoints under every prior, not only deliberately
wrong endpoints. Curved-case lower/upper-CDF group ratios range from .78865 to
.87778. Case 20 worsens one of 99 coordinates (ratio 1.00734); the other cases
worsen none. The required substantial total reduction still fails.

All eight component slots retain material error: their curved-case residual
shares range from 8.80% to 16.01%. Slots refer to the same sampler order across
separately fitted proposals, not identical distributions or players. Original
mixture masses and allocated counts are retained, and component totals reconcile
with the full-family diagnostic including signed covariance. Removing one
component or narrowing the reported family is not justified.

A posthoc algebraic diagnostic minimizes `B + a^2 H - 2 a C` over one scalar
applied to the existing fitted adjustment. Even this hindsight choice leaves
ratios .767869 and .757440 on the two curved cases, above .5. It is an optimistic
bound only for that one rescaling of these observed vectors, not a population
bound or a new fitted estimator. It is never applied to the study's estimates.

Close this fixed product-kernel candidate without a coverage campaign, scalar
rescaling, extra centers or bandwidth search. Do not keep adding approximators
without a new explanation of the error. The next bounded decision is to derive
a training-only nonlinear change of coordinates that addresses joint variance
dependence while retaining a computable Jacobian and full protected support.
First verify its change-of-variables identity and work bound on independent
analytical examples; freeze its fitting rule, fresh development seeds and decision
rules before target outcomes. This is an unvalidated hypothesis, not authorization
to tune this failed screen or claim that transport will work. If that algebra or
cost case fails, document it before another numerical campaign. Numerical coverage,
archived transfer, player calibration and observational admission remain separate.

## Verification, costs and reproduction

Design `d6d7c77` and producer `9799b94` precede all development outcomes. The plan,
producer and complete historical numerical source chain are hash-bound. Independent
scalar/tensor integrals, signed answers, nonzero four-way mixed differences,
augmented least squares, entropy/center/component corruption, complete denominators,
retained stops, work accounting and exact reconstruction pass. The full local
pipeline passes (678 Python tests at that invocation and 27 frontend contracts);
the final nine focused tests also pass after integrity/failure-analysis additions.
Hosted CI is reported separately in [PR #52](https://github.com/AryanParte/nfl-player-value/pull/52).
Passing software checks and exact replay do not establish scientific validation.

There are 981,571 charged target calls including the diagnostic splits. The new
immutable store is 84,641,647 bytes across 33 files. Build and replay loops take
46.17 and 46.68 seconds, excluding fixture preparation; build fitting/capacity
work totals 11.62 seconds and diagnostic basis evaluation 2.80 seconds. These are
small known-geometry measurements, not complete NFL-fit runtime estimates.
There is no new dependency, service or recurring cost.

Store: `data/derived/product-kernel-feasibility-v1`. Report:
`1f088771085270a90617385abcc9608f34f7966088980da7eecb937404388557`.
Semantic analysis and exact read-only replay pass. Replay is not new evidence
and creates no second store. The [audit](audits/2026-12-11-product-kernel.json)
records the results, source hashes and component diagnosis.

```sh
PYTHONPATH=src OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 \
  .venv/bin/python -m scripts.kernel_study \
  --store data/derived/product-kernel-feasibility-v1 replay \
  1f088771085270a90617385abcc9608f34f7966088980da7eecb937404388557
```

The first-unit positional benchmark, both sensitivities, signed cumulative 2026
ledger and independent eligibility population are unchanged. Defense Explorer
remains exploratory; no defensive comparability is inferred from these numerical
examples. The existing 5 AM development schedule, independent production refresh,
local Explorer pointers and other project remain untouched.
