# December 17 • Frozen test of posterior gradient controls

The [prerequisite](POSTERIOR_GRADIENT_DESIGN.md) passed before this freeze.
The independent synthetic derivative error was at most 7.20e-11. All 171
archived contrast queries matched in 14 checks. The maximum archived
derivative error was 7.15e-8 or less. The [timing receipt](audits/2026-12-17-gradient-preflight.json)
projects 1,942 seconds of point work. Actual integration time remains unknown.

## One change to the physical baseline

Keep the original pooled regression, fixed proposal, training-derived basis
and allocation from the physical comparison. Add all constant and linear
vector fields from the gradient identity. In dimension four these are
4 + 16 features for each of three prior blocks. Use v = e_i and v = x_j e_i
in the synthetic physical coordinates centered at zero. Each feature has
zero expectation across the whole mixture. Fit one shared coefficient
matrix for the complete 99-column response, using the same standardized
SVD and 1e-6 relative ridge. The new column scales and leading singular
value are part of this procedure. Do not center within components.

Use the gradient of each actual **coarse target**, including the sine
surrogate multiplier. Weight by that target's unnormalized mass divided
by the proposal density. The proposal itself is never differentiated.
For displaced mixtures, average component scores with their local density
shares. For curves apply the chain rule through the inverse, whose
Jacobian determinant is one. All have Gaussian tails up to a bounded
displacement, with at most linear score growth and positive Student
protection. Validate against independent finite differences on separate
test-only points before evaluation. Require maximum absolute score error
≤1e-7. Check all simulated holdout responses against the independent
family integrand with 1e-10 absolute plus relative tolerance.

## Fresh window and unchanged decision

Use [cases 38–41](../config/gradient-controls-v1.json) once, eight trials
each. Curves test smooth departures from Gaussianity and two-component
mixtures test separated modes. No labels or evaluation points enter
training. Keep [yesterday's comparison](WITHIN_STRATUM_STUDY.md) domains
under seed 2026121703. Use 2,048 shared training points, the existing
2,048-call independent baseline pilot, 8 × 1,024 held-out points, and
64 paired scrambles with 2,048 coarse points and 32 two-call correction
points. Use the same correction for both regressions. Each shared analytical
response returns its own score in the same pass. Charge another 8,192
calls for direct holdout verification. Enforce G + 139,264 ≤160,000
standalone, ≤200,000 total, 300 seconds per trial, 5,400 per loop, 512 MB
stored evidence, 1 GB free reserve. Retain all failures and unattempted
identities and require lossless read-only replay.

All cases must complete. Require reversed conditioning ≤1e-8. Keep
the own-mass transform and m²/n holdout proxy, pooling variance across
fits and all columns within each case. Require augmented / baseline ≤0.5
per curve, ≤1.0 per mixture and ≤1.1 per coordinate. Positive over zero
fails. For every case require rejection of all displaced endpoint families
and ≥90% whole-family precision (8/8 here) at 0.01 SD for means and
0.001 CDF for endpoints with simultaneous Fieller allowances. Measure
coverage descriptively. Do not select either method by observed results.

Decompose training, independent and empirical coarse losses, including
the true upper probabilities. Separate adjustment variance from its
covariance with the baseline. On the same diagnostic points measure
the optimistic projection residual for the original and augmented spaces.
Use the existing checked QR projection. This measures attainable error on
those points, never a set of evaluation-derived coefficients. Reconstruct
precision failures from retained raw paired components and report the role
of error, interval allowance and coarse/fine covariance.

Stop on failure. At most a pass supports a separate powered validation
design. Do not change any scoring threshold, benchmark, archive or sealed
evaluation. Known-answer accuracy remains separate from player calibration
and observational attribution.
