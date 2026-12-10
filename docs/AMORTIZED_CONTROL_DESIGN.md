# Amortized component-quantile feasibility study

Frozen December 10, 2026 before implementation tests or new study outcomes.
This branch is stacked on open PR #49 at `82efa67`; #47 and #48 remain its
prerequisites. The separate schedule documentation PR #50 is not a prerequisite.
The existing 5 AM America/New_York automation and other project are unchanged.

## Question and fixed candidate

The rejected inner-residual estimator spends eight target calls per outer point.
Test one approximation fitted once per proposal component, then evaluated without
extra target calls. This is a development feasibility screen, not another numerical
coverage campaign or a scoring module. All geometries are already consumed.

Retain the selected8 control, proposal fitting, primary and two sensitivity-prior
blocks, all eight contrasts and wrong endpoints. For each normal or Student-t
proposal component, permute coordinates to `[0,2,3,1]`, whiten by its Cholesky
factor, then apply sequential conditional CDFs. For normal components these are
independent normal CDFs. For Student-t degrees of freedom nu, coordinate i has
conditional df `nu+i` and scale `sqrt((nu+sum(z[:i]**2))/(nu+i))`. These are
independent uniforms under that component, not independent marginal t CDFs.
Scale matrices are not Student-t covariance matrices. The conditional law follows
[Ding (2016)](https://arxiv.org/abs/1604.00561).

Use centered linear functions `u-.5` and centered hinges
`max(u-k,0)-(1-k)^2/2` at fixed knots 1/8, 1/4, 1/2, 3/4, 7/8. Include each
univariate feature and every product of two features on distinct coordinates.
There are 240 bounded, zero-expectation features in four dimensions. Independence
of the transformed coordinates gives the product expectations. No three-way
terms, fitted knots, axis search or subsequent degree search is allowed.

Fit these features to the complete selected8-controlled vector integrand within
each component. Center training features/responses, normalize feature scales and
use fixed relative ridge 1e-6 with the existing verified SVD policy. The intercept
is unnecessary: subtract only the zero-expectation feature prediction. Fitting
and later evaluation randomness are separate. Thus the expected integral is
unchanged even if approximation is poor. This is a fitted known-expectation
[control variate](https://artowen.su.domains/mc/Ch-var-basic.pdf), not a new target
model or a guarantee of lower variance, unbiased ratios or football attribution.
Use the full mixture density in the target integrand and original component
masses in aggregation. Never clip negative adjustments, masses or covariance.

## Frozen work and development evidence

Use targets 20, 25, 26, 27 with eight independently fitted proposals each. All four
are consumed geometries; none is called fresh validation. Retain the parent
fixture and numerical-source hashes. For each construction, fit the original
selected8 model and its allocation pilot. Then draw 1,024 new fitting points per
component and an independent 1,024-point development diagnostic net per component.
Use the existing normal/Student-t radial sampler for these nets; the new
conditional-CDF mapping supplies features without changing the sampler.

Random domains are `[seed,1,target,trial]` for proposal fitting, with child 2 for
selected8 fitting and 30 for its allocation pilot; child 50 for the amortized fit
and child 51 for the independent diagnostic net. Complete target evaluations are
charged, including proposal optimization and both development splits. Maximum
diagnostic work is 200,000 calls/construction. Also report prospective standalone
work: proposal, both fits, allocation pilot, original 64 x 2,048 coarse evaluations
and 64 x 32 fine-plus-coarse correction calls. It must remain <=160,000.
The diagnostic split is not part of that prospective estimator's runtime.

For each prior block, freeze its own mass and numerator/mass ratios from the new
fitting split, before reading the diagnostic split. Apply the same linearized
ratio transform to baseline, adjustment and residual. Mean scales are .01 and
endpoint/wrong-endpoint scales .001; mass is scaled by its own training mass.
Retain all 99 coordinates. Report per-component centered population variances,
adjustment variance and signed -2 covariance, weighted by original mass squared
over the original pilot's component sample count. This is an iid variance proxy;
within-net points are dependent and it is not a QMC error bound or coverage test.
Retain unregularized training projection residuals to diagnose approximation
capacity versus fitting error, without fitting on diagnostic responses.

Pool variance numerators/denominators across the eight requested constructions
within each geometry. To justify a separately frozen coverage campaign, require:
all 32 constructions complete, finite own-block normalization, exact signed
variance accounting, prospective work <=160,000 in every construction, pooled
total diagnostic energy ratio <=.5 on each curved geometry and <=1 on each
mixture geometry, and no coordinate variance ratio >1.1 in any geometry. When
baseline variance is exactly zero, nonzero residual variance fails; both zero
remain zero. The 50% screen requests a substantial gain given the prior precision
deficit; it does not assert sufficiency for the unchanged numerical tolerances.

No reference confidence intervals, precision/coverage certification, NFL archive
evaluation or new football windows are consumed. If the screen fails, retain the
failure and inspect training versus diagnostic residuals, component contributions,
and signed covariance. Do not choose new knots/ridge/axis based on these results.
A future alternative needs a new design. If it passes, freeze fresh coverage and
cost experiments separately before proceeding; do not admit a score directly.

## Verification, storage and boundaries

Before development outcomes, test against independent conditional density ratios,
piecewise quadrature for zero expectations, independent augmented ridge least
squares, signed analytical integrals, negative covariance, mismatched proposals,
corrupted coefficients, and explicit train/diagnostic separation. Existing
unittest, Ruff and frontend checks remain. Commit the design and numerical
producer before the study; ordinary CI never runs the full experiment.

Run sequentially, at most 300 seconds/construction and 5,400 seconds overall.
Use the existing bounded lossless JSON codec and immutable evidence store, with
512 MB new evidence and 1 GB free-space reserve. Preserve every failed/unattempted
identity. Read-only exact replay must reconstruct all attempted objects and the
manifest without creating a second copy or executing previously skipped trials.
Do not top up a stopped study. No source data or old evidence is removed.

First-unit cumulative 2026 expected-point CAVAA, both benchmark sensitivities,
negative games, eligibility independent of fitting, defensive research, shared
accounting and admission requirements are unchanged. All 17 modules remain
unavailable. Player calibration and observational attribution remain essential
after any numerical-method improvement; a deployed Explorer is not a leaderboard.
