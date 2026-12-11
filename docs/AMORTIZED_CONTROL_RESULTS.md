# Amortized component controls — feasibility rejected

All 32 frozen constructions complete, with no failed or unattempted identities.
The independent development split rejects the candidate on all four consumed
geometries. No new coverage campaign or NFL evaluation is launched. **All 17
scoring modules remain unavailable; there is still no admitted MVP ranking.**

## Observed results

Ratios below compare the candidate's centered residual variance proxy with the
selected8 baseline, retaining all 99 mass/mean/endpoint/wrong-endpoint coordinates.
This is an iid diagnostic proxy on independent development samples, not an actual
QMC mean-squared-error estimate or confidence-interval coverage measurement.

| Geometry | Completed | Training residual ratio | Independent diagnostic ratio | Worst coordinate ratio | Prospective maximum target calls |
| --- | --- | --- | --- | --- | --- |
| 20, curved | 8/8 | .557839 | .990591 | 1.160338 | 157,947 |
| 25, mixture | 8/8 | .546978 | .865113 | 1.104156 | 157,401 |
| 26, correlated curved | 8/8 | .533895 | 1.002494 | 1.259804 | 157,947 |
| 27, displaced mixture | 8/8 | .561891 | .898542 | 1.104625 | 157,406 |

The preregistered screen requires <=.5 total ratio on each curved geometry,
<=1 on each mixture, <=1.1 on every coordinate and <=160,000 prospective target
calls. Every construction meets the work limit, but both curved energy checks
and every geometry's worst-coordinate check fail. The narrow mixture-coordinate
failures are retained, not rounded into passes. The .01 SD/.001 endpoint-CDF
precision rules, numerical coverage gates and player admission gates are unchanged.

The 981,576 charged target evaluations include proposal fitting, both fitted
controls, the original allocation pilot and independent diagnostic points. The
prospective work adds the unchanged original coarse and fine-minus-coarse sample
budgets but excludes the diagnostic split, which a deployed estimator would not
run. No actual prospective scoring estimator is promoted. The recorded build
loop takes 43.53 seconds, excluding fixture preparation. Exact replay takes
41.88 seconds for its corresponding loop. Neither timing is a complete NFL fit
runtime or a promised production cost. No paid service or dependency is added.

## Failure analysis

Training improvement is not transferable numerical efficiency. Unregularized
projection on the same training feature space leaves 51.77%–54.78% of baseline
energy; the fixed ridge leaves 53.39%–56.19%. The small gap does not support
ridge-only repair. These are empirical training-space projection floors, not
population lower bounds or proof that every possible approximation must fail.

The candidate worsens 43/99 coordinates on case 20 and 47/99 on case 26. On the
correlated curved case, every prior's lower- and upper-CDF group worsens:
pooled ratios range from 1.0054 to 1.0492. Means improve only about 5%–7% there.
This is not solely a wrong-endpoint diagnostic problem or one adverse prior.
The mixture cases improve aggregate energy but worsen 11 and 14 coordinates.
All prior/functional group results are retained in the source-bound analysis.

Signed variance accounting explains the weak curved improvement: on case 26,
the pooled adjustment variance is 849.28 and the -2 covariance term is -844.85,
almost cancelling each other. Residual variance rises from 1,779.87 to 1,784.30
in the declared normalized proxy units. Negative covariance terms are preserved.
None of these units are player expected points or a new uncertainty interval.

Close this pairwise hinge candidate. Do not change knots, coordinate order,
ridge, budget or thresholds using these diagnostic outcomes; do not launch its
coverage campaign. A further control must first justify a compact full-interaction
approximation with a known integral and independent fitting within existing work.
One possible bounded hypothesis is a lower-rank product-kernel control on the
uniform cube, whose expectation can be integrated analytically. It is not
implemented or endorsed by this study. Freeze its algebra, capacity/cost screen
and fresh development seeds before any outcomes; no automatic degree expansion
or numerical-certification claim follows. Player calibration and attribution
remain separate requirements after any numerical improvement.

## Reproduction and review

Design `bf46353` and numerical producer `dc27043` precede the study. Parent
numerical sources and the frozen design are hash-bound. The immutable store is
`data/derived/amortized-control-feasibility-v1`: 33 files, 78,340,633 bytes. Report:
`b0dcf275a61e3072ee475790e7a44ec114ce985a68e6d82db4a3cbf5c84bcf2d`.
Semantic verification and read-only replay reproduce all 32 objects and the
manifest exactly. Replay adds no independent trials and creates no second store.

```sh
PYTHONPATH=src OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 \
  .venv/bin/python -m scripts.amortized_study \
  --store data/derived/amortized-control-feasibility-v1 replay \
  b0dcf275a61e3072ee475790e7a44ec114ce985a68e6d82db4a3cbf5c84bcf2d
```

Independent conditional-density ratios, piecewise exact integration, augmented
least squares, negative-valued integrals, covariance conservation, corrupted fits,
work accounting and complete denominators are protected by tests. The full local
pipeline and [producer CI](https://github.com/AryanParte/nfl-player-value/actions/runs/48583683845)
pass. Final documentation/analysis CI is checked separately. Review
[PR #51](https://github.com/AryanParte/nfl-player-value/pull/51), stacked on #49,
and the [audit](audits/2026-12-10-amortized-controls.json). No PR is merged.

Separately, the [December 8 scheduled Explorer refresh](https://github.com/AryanParte/nfl-player-value/actions/runs/48208329471)
passes both build and publish under main's existing timeout repair. This resolves
the prior unverified publication blocker. It publishes Explorer, not CAVAA scores.
No production settings, automation schedule, other repository or local server is changed.
