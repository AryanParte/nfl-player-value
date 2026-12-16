# Fixed physical allocation experiment • December 16

The [prerequisite](WITHIN_STRATUM_IDENTITY.md) passed at 99646b8. Signed
variance on the finite example goes from 0.845397 pooled to 0.230114
within strata (0.265625 with no control). Separate slopes bias the answer
by +2.25. On the adverse pair, unadjusted variance is zero and controlled
variance is approximately 0.999998. Actual randomized integration must be
measured. No fresh geometry was run to choose this design.

## Frozen comparison

Use the [four new analytical targets](../config/within-stratum-v1.json)
once, eight independent fits per target. Two varying curvatures and two
mixtures with different displacement directions and imbalance probe both
known difficulties. Use only the physical baseline P. Changing proposal
or routing to a mapped representation would obscure the effect of changing
the regression. No selector, labels as predictors, archived fits, NFL data
or prior evaluation draws. Keep the protected producer's physical component
law, basis selection, mass definitions, 1e-6 relative ridge, 99 outputs,
independent allocation and physical coarse/fine correction. No refit of
the allocation. The regression depends on the pilot counts, so this order
also prevents a circular pilot.

Seed 2026121601. Geometry, pooled training and pilot domains use
[seed,1,case,trial,90/92/93]. Use the same cached physical rows for the
within-stratum regression. Apply both matrices to raw controls. Hold out
1,024 nodes per slot at [seed,2,case,trial]. Use 64 replicates per fit,
2,048 coarse and 32 correction nodes at [seed,3,case,trial,0/1]. Both
fits see identical randomized points and corrections. Charge each shared
target call once. Preserve raw component means, fitting and pilot evidence,
work counts, reference checks and independent byte replay. Require exact
inventory, including attempted failures and unattempted trials. No retry.

## Decision and failure analysis

Retain all construction, reversed conditioning (1e-8), work and precision
gates. Require at most 160,000 standalone and 200,000 study calls per fit,
300 seconds per fit, 5,400 per loop, 512 MB evidence and 1 GB free reserve.
For each case pool held-out residual variance over fits using m²/n per slot
and the original training-derived own-mass linearization. Require within /
pooled ≤0.5 per curve and ≤1 per mixture, ≤1.1 on every coordinate.
Positive over zero fails. Require rejection of every misplaced endpoint
family and ≥90% full simultaneous precision in **each** case (8/8)
using the existing Fieller rules, 0.01 SD and 0.001 CDF. Measure both
arms. Only the within-stratum arm is a candidate. Report simultaneous
coverage descriptively, with no certification or pooling across targets.

Also compare training proxy, held-out proxy and empirical across-scramble
coarse variance under the same transformation. For each include the signed
variance difference from changed controls, splitting the adjustment variance
and minus twice covariance with pooled residuals. Check if gains persist in
the 24 upper probabilities jointly. Reconstruct failed precision from raw
integrals and separate point error, allowance and coarse/correction terms.
These diagnostics cannot rescue a failure. Close on any failed gate without
tuning. At most a pass supports a new powered design. Player calibration,
observational identification and comparability remain separate gates.
