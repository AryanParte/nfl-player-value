# Fixed cubic control comparison — December 5, 2026

Freeze this design and `config/cubic-control-v1.json` before fitting or evaluating
the new procedure. The owner merged #45 at `d68cb55`; main CI passes. Its complete
rejection is retained. Removing endpoint compression was insufficient, while the
full-pool unregularized projection floor remained about 88% of the regularized
training residual at the hardest checked endpoint. This motivates one bounded
nonlinear basis hypothesis, not another endpoint selection or ridge search.

## One fixed candidate

Compare unchanged **selected8** with **cubic**, which appends every multivariate
probabilists' Hermite product of total degree three to that same selected8 basis.
For each Gaussian kernel, whiten with its existing Cholesky transform. Enumerate
triples `i <= j <= k` in lexicographic order: use `z_i^3 - 3 z_i` when all agree,
`(z_i^2 - 1) z_j` for the repeated coordinate, and `z_i z_j z_k` when distinct.
Multiply each by that kernel's Gaussian density divided by the full sampling
density. These functions integrate to zero because Gaussian Hermite products
of positive degree have zero expectation. Student-t proposal components do not
change the Gaussian kernel defining the control. No sample centering, clipping
or fitted correction is used to assert this analytic identity.

There are 20 extra functions per four-dimensional component, 160 across eight
components: 344 total features versus selected8's 184. The complete fixed cubic
set avoids outcome-dependent direction selection. Both arms use the unchanged
2,048 training points, centered/scaled regression and relative ridge 1e-6. The
largest singular value and hence absolute ridge penalty can change with the
basis; this is a comparison of specified fitted estimators, not a pure span bound.
No tuning, quartic terms, full endpoint pool or second candidate is authorized by
this design. Preserve all historical numerical producers and bind new files
separately to their exact source hashes. Reuse established evidence, allocation,
assessment and decision contracts; exact replay must refit the new coefficients.

Before the experiment, check Hermite products against independent polynomial
recurrences and Gaussian quadrature, including mixed-coordinate orthogonality,
correlated/transformed kernels, non-Gaussian proposal density and known negative
polynomial answers. Check fitted coefficients against independent augmented
least squares, corrupt-record rejection and shared target-work conservation.
Verify each new family's means and quantiles by reversed conditioning using
independent normal/Student-t convolution. These tests check implementation;
the replicated experiment below checks numerical-error coverage on known answers.

## Fresh evaluation and bounded work

Run 64 independent constructions on each of targets 20–23, 256 shared
constructions and 512 paired outcomes. Targets 20/21 are consumed geometries
with new draws; targets 22/23 are the new correlated curved/mixture geometries
fixed in the JSON. Keep all eight contrasts, three own-mass prior blocks and
Student-t conditional noise. No NFL evidence or sealed scoring holdout is read.

Use base seed 2026120501 with disjoint fitting/evaluation domains. Both arms
share proposal fitting, training responses, selected8's independent allocation
pilot and all evaluation draws. Charge each target evaluation once. Keep 64
replicates, 2,048 coarse nodes, 32 correction nodes and 160,000 total target
requests per shared construction. Record extra fitting/feature CPU separately.
At most two workers, 600 seconds per construction and 10,800 seconds total;
these execution limits do not increase integration samples. Retain every failed,
partial and unattempted construction. No retries, top-ups or favorable stopping.
One immutable object per construction plus a complete manifest must reproduce
exactly offline; timings are separate, not part of deterministic evidence.

## Frozen decisions and failure analysis

Keep the original full-family numerical-error rule: absolute discrepancy plus
the larger one-sided numerical allowance, with .01-SD mean and .001 CDF
tolerances. Recompute every mass, mean and endpoint interval from raw replicates;
retain numerator/normalizer covariance. Each case needs all constructions,
at least 90% precision (58/64), all wrong-endpoint families rejected, and no exact
one-sided .95 undercoverage flag (.01/4 joint, .01/300 marginal). This small
screen cannot certify .95 coverage. Report exact coverage intervals, including
adverse coordinates, without calling nonrejection proof of calibration.

Only cubic can progress, and only if all four case screens pass, combined
tolerance-scaled MSE on the two new geometries is <= .9 of selected8, and neither
new-case ratio exceeds 1.1. Incomplete paired comparisons cannot pass through
success-only averages. No acceptance threshold or interval changes after results.

Whether accepted or rejected, compare common worst mean/CDF coordinates across
arms: unregularized projection floors, regularized residuals, evaluated errors,
and signed coarse/correction covariance. Distinguish training improvement from
generalization and numerical-error calibration. Preserve adverse comparisons.
These posthoc diagnostics may motivate a separately frozen future hypothesis;
they cannot select coefficients, samples or gates in this study. A failure is
followed through to a documented decision, not silently converted into success.

Success would still require powered coverage, archived transfer, player
calibration and observational review. All 17 scoring modules remain unavailable
during this study. Preserve cumulative 2026 expected-point CAVAA, first-unit and
both sensitivity benchmarks, negative contributions, independent eligibility,
nonduplicated accounting, required defense and Explorer. No automation, service,
deployment, dependency or other-repository change.

## Implementation binding before evaluation

Design commit `e9516c5` precedes every new experiment. Before evaluation, the
JSON explicitly records the existing comparator selection norm `1e-12`, omitted
from its first serialization but already fixed by the bound historical policy
and the unchanged-comparator specification above. No numerical setting changes.
The separate producer reuses the historical summary, decision, allocation and
fit primitives. Its fitting/record orchestration is separately source-bound so
previous producer hashes and exact replays remain valid. No generic framework
or additional dependency is introduced.
