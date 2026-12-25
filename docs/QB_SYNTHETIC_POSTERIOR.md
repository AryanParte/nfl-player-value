# Likelihood-weighted allocation check on a synthetic season

December 25, after the [prior-only check](QB_CONTINUOUS_CHECK_DESIGN.md).
The two prior computations agreed. The ratio of RMS to mean displacement
was about two. That result need not survive conditioning on football
outcomes. Freeze this separate test before its first calculation. Never
use this example to choose a model, tune a threshold or consume a football
validation window. It has no connection to the blinded trial stream.

## Fixed fixture

Use three offenses with two games each, one observed QB per offense.
Within each row the first half is game one. Entries are synthetic EP
outcomes after known context, defense and game offsets.

| QB | Outcomes |
| --- | --- |
| A | −1, .25, .75, 2 |
| B | −.75, 0, .5, −.5, .25, 1 |
| C | −1.75, .25, −.5, 1, −.75, −.25, −1, .5 |

D is a first unit for one of A's team-games but has zero plays.
Use team-game first-unit weights (1,2,2,1)/6, equal observed-player
weights (1,1,1,0)/3, and opportunity weights (4,6,8,0)/18. Keep the
shared benchmark inside each contrast. Use all six game exposures.
Never apply a participation filter. Also negate the full response
as an accounting and symmetry control. No other synthetic selection.

## Two independent calculations

Keep the same three QB prior centers and offensive precision law
as in the prior check, with inverse-gamma(3, 4.5) residual variance.
Use a flat intercept, independent persistent and annual QB terms
with equal precision and one team effect per offense. No further
random effects. With q and o denoting the two log precisions, a
team's total random effect has variance d = 2 exp(−q) + exp(−o)
per unit noise variance. Integrate all conditional posterior means,
unit sensitivity bounds B and unresolved variances V for the nine
player targets and nine within-benchmark pair differences.

* Primary. Use group sufficient statistics and intercept weights
  n/(1+nd). Posterior scale uses the within-group residual sum of
  squares plus the weighted residuals of group means. Compute QB
  means from the QB variance times the weighted group residual.
  Evaluate the spectral implementation with the actual varying
  conditional scale. Integrate over independent standardized q and
  o with 12 and 20 Gauss–Legendre nodes per unit panel.
* Reference. Project the observation vector and group indicators
  off the constant. Diagonalize the projected observation covariance
  using the two nonzero singular modes. Compute residual scale, data
  likelihood and QB coefficients there. Use directly calculated
  sensitivity variances with diagonal precisions exp(q)/2 + exp(o)
  for observed and exp(q)/2 for D. Use the half-integer gamma identity
  for the mean noise SD. Integrate the independent standardized
  average and half-difference coordinates with 24 Gauss–Legendre
  nodes per unit panel. Both methods use [−14,14] in each standard
  normal coordinate and normalize by their own integrated mass.
  This is a deterministic convergence comparison. It is not a proof
  of posterior integration accuracy outside this simple model.

## Decision before evaluation

On the 25 QB/team precision pairs of the old grid, compare both
conditional calculations to the existing dense penalized solver.
Require agreement of log likelihood, posterior scale, signed means
and the unit displacement and variance calculations to 1e-8 times
max(1, absolute reference). Apply the same tolerance to the two
resolutions and independent integrated outputs, including log mass.
Verify all games sum to each player's signed total, a negated season
reverses signs with unchanged sensitivity and evidence, and the pair
means equal signed differences. Require positive finite moments,
B² ≤ V within tolerance and both positive and negative player totals.
Stop interpretation on failure and retain the failure for diagnosis.

For each benchmark report synthetic means, B, V, the number of
absolute means strictly below B and the corresponding count below
sqrt(V). Count ties separately within 1e-8 EP. The latter calculation
is a negative control for using the wrong moment. Preserve all
results even if the two counts match. Do not use either count for
position admission. Require exact offline replay. No estimator,
posterior or prior revision follows from the fixture.
