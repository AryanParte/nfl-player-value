# Within-stratum slope check • December 16

Frozen before testing. This is the prerequisite in the
[paired decision](PAIRED_SELECTION_RESULTS.md). The selector stays closed.

## What can actually reduce variance

Fix the proposal, the control basis, training data, independent pilot and
counts. Let component j have mass m_j and n_j evaluation nodes. H is a row
of controls with known **mixture** mean zero. Y includes masses and signed
numerators. With one common matrix C the estimate is

    sum_j m_j mean_j(Y - H C).

Component means of H may be nonzero. The correction integrates to zero
after summing over components. This protects each linear integral. Dividing
by an estimated denominator still gives a nonlinear statistic.

For independent points, covariance conditional on training is exactly

    sum_j (m_j²/n_j) Cov_j(Y - H C).

Ordinary mixture regression also penalizes variation of the component
means and weights the within-component terms by m_j. Fixed counts already
eliminate variation in which component is drawn. Minimize the trace of the
displayed covariance using the original training rows. Center both matrices
within each component, then give its t_j training rows weight proportional
to m_j²/(n_j t_j). Normalize weights over all rows. Use the existing
column-standardized SVD ridge with penalty relative to the largest squared
singular value. The penalty stabilizes the fit and can introduce loss.
Only the regression sees the centered features. Evaluation uses the original
H and a shared slope, without offsets.

## Predeclared checks

* Components with masses (1/4, 3/4), counts (2, 4), signs z uniform on ±1.
  H = (-3, 1)_j + z, mass M = 1 + 0.2 z, small tail T = 0.05 −
  (0.01, 0.02)_j z, upper numerator M − T, signed numerator
  (-5, 3)_j + (2, −1)_j z. Train on both signs with relative ridge 1e-6.
  Compare against the closed-form weighted slope divided by 1 + ridge and
  against the globally centered mixture fit. Enumerate all 64 draws.
  Require mean preservation and full covariance agreement to 1e-12,
  strictly smaller signed variance than pooled regression and negative
  raw tail/denominator covariance. Check the cross term in the variance
  of the linearized upper ratio. Demonstrate bias using a separate
  signed slope in each component.
* Adverse dependence check. Take H = z + r, Y = 2 z for independent signs,
  with one stratum. Fit to the four points. Evaluate a randomized pair
  (z,r), (−z,r) at fixed r. Each marginal is correct. Require a strict
  increase from zero variance despite the iid objective improving.
* Check collinearity, constant features, group offsets, uneven training
  counts, malformed inputs and all 99 columns against an independent solve.

## Cost and stopping rule

Only consider the physical proposal, which can be evaluated without a
selector or fitted transport. Reuse the global fit's 2,048 rows and
independent 8 × 8 × 32 allocation pilot. No second pilot. Standalone work
is geometry G plus 4,096 training/pilot calls and 64 × (2,048 + 2 × 32)
integration calls, or G + 139,264. The 160,000 limit allows G ≤ 20,736.
Pair the two coefficient matrices on identical evaluations, with a single
independent 8 × 1,024 diagnostic batch. Even charging that batch again
for reconstruction stays below 200,000. Reject over-budget fits.

Stop if these checks fail or show no mechanism. If supported, freeze a
separate bounded comparison on fresh targets before evaluation. Independent
scrambles need their own evidence. No claim about player uncertainty,
qualification, scoring or ranking follows from these checks.
