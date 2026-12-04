# Paired control-capacity study — December 4, 2026

Freeze this document and JSON before any new results. The owner merged #44 at
`ad35ee2`; main CI is green. Yesterday's rejected comparison stays rejected.
Its curved-family endpoint variance motivates separating compression loss,
response alignment and the fitted pool's operational capacity. This is numerical
research toward scoring, not an NFL model or position-admission change.

## Three prespecified variants, one candidate

1. **selected8:** exactly the existing independently fitted full-family layout.
2. **full_pool:** retain all 48 endpoint directions per component. This is a
   capacity probe, not a candidate automatically eligible for adoption.
3. **response8:** the only successor candidate, using at most eight actual pool
   directions per component selected for their association with the complete
   response family, instead of feature norm alone.

The three variants use the same fitted proposal, 2,048 fitting points, responses,
full Gaussian polynomial controls, scaled regression and relative ridge 1e-6.
No additional target calls select the basis. Every endpoint direction retains its
analytic zero integral; all priors keep their own mass. The historical package
and December 3 numerical producer are unchanged and separately source-bound.

For response selection, form each block's training mass estimate `m` and ratio
estimate `r` using the fitting weights. Its target columns are
`(numerator - r * mass) / (m * tolerance)` for every mean and endpoint under every
prior. Use the unchanged .01-SD/.001-CDF tolerances. Neither evaluation draws nor
known answers enter this transformation. Missing/nonpositive fitting masses fail.

Center and square-root-weight the Gaussian polynomial design. Scale its columns
as in the existing regression; its numerical span uses the SVD threshold
`max(shape) * float64_epsilon * largest_singular_value`. Project that span out of
the weighted responses and each component's centered endpoint pool. Greedily
choose the direction maximizing summed squared response correlation divided by
its remaining squared norm. Break ties by pool order. Remove its span from both
features and responses with two-pass Gram–Schmidt. Stop at eight, zero response
score, or residual feature norm below 1e-12 of the initial maximum; pad with zeros.
This is an auxiliary training rule, not a changed likelihood or uncertainty band.

Fit all variants with the existing coefficient objective. Record training residual
energies, singular values and an unregularized numerical-projection residual floor
for diagnosis only. The full pool changes the number of columns and therefore
the scale of the relative ridge penalty; it is not a pure theoretical span bound.
The projection floor helps distinguish compression from regularization effects,
but training fit alone cannot establish generalization or integration accuracy.

## Matched work and new evidence

Run 32 independent fitting/evaluation randomizations on each of targets 18–21.
Targets 18/19 are consumed geometries with new draws. Targets 20/21 are new
correlated curved/mixture cases fixed in the JSON. Reuse the declared eight
contrasts, three prior shifts/masses and Student-t conditional noise. Independently
check exact means/quantiles by normal/Student-t convolution and reversed
conditioning before execution. No NFL data or sealed scoring holdout is read.

There are **128 independent shared constructions**, producing 384 paired variant
outcomes. Never count the three variants as independent replications. Share the
existing selected8 independent allocation pilot and its counts across variants,
then share all coarse and correction evaluation draws. Training and evaluation
domains are disjoint. This isolates control fitting; it does not test a separate
candidate-specific allocation policy. Use base seed 2026120401, unchanged 64
replicates, 2,048 coarse nodes, 32 correction nodes, and 160,000 target requests
per shared construction. Evaluate each target only once per shared point, then
apply all three adjustments. Record fitting and feature-computation cost separately.

The full pool costs more feature evaluation and regression work even with equal
target requests. Permit 600 seconds per shared three-variant construction and
10,800 seconds for the whole build, at most two workers. These are execution
bounds, not increased integration samples. Retain all failures, partial fitting
records and unattempted trials. A shared-construction failure makes all three
outcomes unsuccessful for the declared comparison; report its stage, not three
independent failures. No retry, top-up, favorable seed selection or early success
stopping. Store one immutable object per shared trial and reconstruct the complete
report exactly offline.

## Frozen decisions and limitations

Recompute all means, endpoint CDFs, prior normalizers and simultaneous numerical
bounds from raw integrals. Keep the original point discrepancy plus larger
one-sided numerical allowance, including asymmetric ratio intervals. Each variant
must complete every requested construction, reach at least 90% precision on each
case, reject every wrong-endpoint family, and avoid the exact one-sided .95
undercoverage flags (.01/4 joint; .01/300 marginal). These small screens cannot
certify 95% coverage or a player contribution module.

For each case report full-coordinate errors, precision, coverage, training floors,
and paired squared-error ratios against selected8. Report consumed and new
geometries separately. Only response8 may progress to further validation, and
only if all four case screens pass, new-case combined tolerance-scaled MSE is at
most .9 of selected8, and neither new-case MSE exceeds 1.1 times selected8.
Incomplete comparisons cannot pass through success-only estimates. Full-pool
performance cannot substitute for a failed response8 result. Every adverse
comparison remains visible; no interval or gate changes after results.

If full_pool materially improves the missed endpoints but response8 does not,
compression/selection remains an operational limitation. If even full_pool does
not, compare projection floors, regularized training residuals and evaluation
errors before attributing the failure to basis shape. Shared proposal, fitting
distribution and finite samples prevent a unique causal explanation. Report
what the study rules out and what it cannot distinguish. No automatic increase
in controls or sampling work follows. A successful candidate still needs powered
numerical coverage, archived transfer, player calibration and observational review.

The first-unit CAVAA estimand, equal-player/opportunity-weighted sensitivities,
negative cumulative contributions, eligibility separation and nonduplicated
accounting stay fixed. All 17 modules remain unavailable. Defense and its Explorer
are required. No new dependency, service, purchase, deployment or automation change.
