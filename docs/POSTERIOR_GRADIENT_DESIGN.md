# December 17 • Can the QB posterior supply its own numerical controls?

Frozen before tests or new evaluations. This follows the
[fixed-basis rejection](WITHIN_STRATUM_RESULTS.md) in PR #57 at `260a5b7`.
Keep its scientific decisions closed. No archived integration rerun, player
estimates, selection from consumed cases or Week 10 access.

## Derivation and proposed computation

Write η_g = log λ_g for the precision of random block g. Conditional on noise
variance s, the block of size k_g has prior N(0, s I / λ_g). Differentiating
its log density in η_g gives (k_g − λ_g ||b_g||²/s)/2. Integrating the
derivative and dividing by the evidence gives its posterior expectation.
For fixed finite η the proper Gaussian priors and positive inverse-gamma
scale dominate the derivative locally after the full-rank flat context has
been integrated. The normalization for that flat measure is fixed across η.

Given s and the data, let the conditional mean be u and covariance s V.
The updated inverse gamma has shape A and scale B, so E[1/s] = A/B.
The marginal log-likelihood derivative is

    (k_g − λ_g tr(V_gg) − λ_g (A/B) ||u_g||²) / 2.

Use the original block size with restored diagonal terms. For each
integrated alias, its prior variance 1/λ cancels one dimension and the mean
vanishes. QB and yearly innovation columns share a precision. Add the
derivative −(η − μ)/σ² separately for each declared prior shift.

Request all random-coordinate variances and the game design sums as
additional contrasts in the same square-root cell. For game h of size n
and summed row x, the game mean comes from the cell, and its variance per
unit noise is 1/(λ+n) + (x V x')/(λ+n)². The second term propagates
coefficient uncertainty, including correlations. No finite differences,
additional target evaluations or separate QR factorizations in this path.
Keep the pinned package unchanged and retain original contrast order.

## Control identity and limits

For the unnormalized posterior p, full-support proposal q, and an affine
vector field v, use (p/q) [div v + v · grad log p]. The integral under q
is zero if the boundary flux of p v vanishes. Use coordinate constants
and coordinate-linear fields with unit divergence on the diagonal. Keep
each shifted prior's mass and gradient together. No posterior normalization
constant or empirical centering is required.

After projecting out the fixed design, the response covariance per unit
noise is I plus a positive semidefinite random-effect term. Its determinant
is at least one and B is at least the proper noise prior scale. Hence the
likelihood is bounded. The trace times λ is at most the block size by
conditioning in that projected model. The fitted block penalty is bounded
by the full penalized sum of squares ≤ 2B. Thus the likelihood derivative
has magnitude at most k_g/2 + A. The Gaussian log-precision prior implies
vanishing flux, even for the linear fields. The positive full-rank Student
component of the physical proposal bounds 1/q by a polynomial at infinity.
Consequently the second moment integrates a polynomial times squared
Gaussian tails. This proof concerns exact arithmetic. Floating-point
failures or proposals without this tail protection cannot inherit it.

## Bounded verification and stop rules

1. Independent synthetic likelihood check. Use 24 fresh designs from seed
   2026121701 with 24–47 rows, an intercept and a preplay covariate, four QB
   columns plus one unobserved QB, two years of innovations, three offense
   and three defense columns, unequal game sizes, and signed Gaussian
   responses. Draw η uniformly on [−3, 9] in four dimensions. Use both
   compressed and original-row residuals and each of the three QB priors.
   Compare every coordinate to a five-point centered derivative (step
   0.001) of the independent observation-space restricted likelihood
   after projecting out context. Use absolute error ≤1e-7, below the
   existing numerical tolerances. Require the same for reversed alias
   bases. Retain all failures.
2. Verify exact cancellation for a fully aliased block, a missing player,
   no game and intercept-only game examples. Compare values and signed
   contrasts with ordinary calls to 1e-10 absolute plus relative. Show
   that omitting the game variance term fails. Count one actual cell,
   including when all priors are requested. Reject malformed inputs.
3. For a shifted correlated bivariate Gaussian check all affine controls
   and an exactly representable signed linear/quadratic response to
   1e-12 using tensor Gauss-Hermite. Demonstrate nonzero flux for a
   constant density on [0,1] with v(x)=x. Demonstrate infinite second
   moment for a standard normal target, v=1 and proposal N(0,1/4).
4. Only after these pass, use the pinned v3 archive authorization and
   real evolving QB design for a bounded **cost and parity check**.
   This is consumed evidence. No player outcomes are evaluated for
   selection. Never modify the archive. Check twelve coarse points
   drawn from the frozen log-precision prior with seed 2026121702 and
   the first two again using original residuals. Each point gets a
   baseline and augmented evaluation, alternating order. Repeat each
   augmented point once for exact determinism. Require unchanged signed
   contrasts, diagonal, likelihood, scale and shape to 1e-10 absolute
   plus relative. Check all shifted gradients by five-point differences
   of the ordinary cell at the first two coarse points to 1e-5 absolute
   (large log-likelihood subtraction). Charge these separately. Require
   42 paired/repeat calls plus 32 difference calls, ≤300 seconds of point
   evaluation. Retain all errors. No second attempt to improve timings.
5. Screen computational feasibility using the maximum of the two average
   augmented coarse times and the maximum analogous fine average. Weight
   by 157,952 coarse and 2,048 fine solves against 7,200 seconds. This
   deliberately charges all 160,000 calls, even proposal calls, at
   augmented rates. A failure stops this implementation. A pass is only a
   point-cost estimate, excluding setup and integration overhead. A future
   full study must still enforce every original work and validation cap.

Only after all checks pass consider a separately frozen independent
full-family comparison. This preflight cannot admit scores, certify
coverage, rescue inspected trials or change the observational estimand.
