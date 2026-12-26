# How much allocation ambiguity can change a signed QB comparison?

## December 24 preregistration

Yesterday's [noise-free limit](QB_SUPPORT_RESULTS.md) was conditional
on fixed precisions. A positive floor does not tell us whether a
particular sign or ordering is sensitive. Check that question in
cumulative expected points with a common, explicit scale for changing
the assumed QB/team split. This is an observational sensitivity
analysis on **consumed development data**. It cannot validate an
estimator, choose a prior, qualify a player or admit a position.

Reconstruct only the original evolving finite-grid fit from the
[November 8 parent](audits/2026-11-08-multiseason.json) with manifest
`2e6708b65c30b2da606859aa14726228238082d887d05d76ed870606ef7180e6`.
It is tractable to sum all 625 cells and verify against archived means.
The parent failed off-grid calibration. Never substitute this model for
the continuous candidate. No continuous transfer, new NFL window,
calibration draws or access to pending confirmation outcomes.

Use all 48,776 rows, retaining 57 players, all 8,996 QB opportunities
and 122 completed games in the November 7 2026 archive. Use all
three original vectors, without eligibility filtering or historical
season points. No new outcomes, recency weights or role changes.
Compare season contrasts, including negatives. No leaderboard.

## Equal predictions, different allocations

Use the [incidence calculation](QB_COMPONENT_CHECK.md). For a vector of
QB/team component shifts d, add A d to combined QB-season effects
and subtract the corresponding d from offensive team-season effects.
Keep context, defense, game and noise unchanged. The shift cancels on
every archived edge. That identity need not hold for a future new link.

For each prior precision setting and residual scale sigma, consider
Gaussian prior mean translations with the same covariance. Split
each combined shift between persistent and annual effects at minimum
quadratic cost. With P the player incidence and V = I + P P', the
annual part is V^(-1) A d and the persistent part is P' times that.
Their combined prior precision cost including offense is

    d' K d / sigma²,   K = lambda_QB A' V^(-1) A + lambda_offense diag(t)

where t counts team-seasons. This translation has zero effect on
the conditional data distribution, hence leaves the posterior of
variance settings and residual scale unchanged. The centered player
posterior simply translates conditional on that setting and scale.
This is a deliberately adversarial, design-dependent sensitivity family.
We do not claim a particular team has a prior advantage.

Bound the cost by r² at each setting and scale. A unit radius means
one joint prior standard deviation along a direction (conditional
Gaussian relative entropy 1/2 nat). It is **not** one SD per player,
a credible set, a plausibility judgment or an admission threshold.
For a target with component loadings h, Cauchy–Schwarz gives the
sharp conditional unit displacement sigma sqrt(h K^(-1) h'). The
extremum uses d proportional to K^(-1) h', scaled to the budget.
For a pair, subtract their full signed benchmark loadings first.
Do not sum two separately optimized displacements.

Integrate the displacement with the original posterior probabilities.
For inverse-gamma shape a and scale b use E[sigma] =
sqrt(b) Gamma(a−1/2)/Gamma(a), not RMS sigma. At r=1 report the
mean displacement bound B in EP per target, absolute baseline mean
divided by B as the minimum radius to reach zero, and the number
that can cross zero strictly. Report numerical ties separately
(1e-8 EP tolerance on the margin). Zero bound means no shift.
Report min, median, mean and max on finite values plus counts, per
benchmark for all players, all unordered pairs, and pairs sharing
the same 2026 component. Keep infeasible and empty groups explicit.

To demonstrate one jointly feasible scenario, choose the highest
2026 opportunity count (lowest player ID on ties) **before using
responses**. Use its positive first-unit extremizer and its negative
for every player and benchmark at once. Count sign and order changes
in each scenario separately. A zero anchor loading gives zero shift.
Do not combine targeted extrema into a ranking. Also split the original
marginal posterior variance into unresolved allocation
E[sigma² h K^(-1) h'], remaining conditional variance and variance of
conditional means across cells. These terms are uncertainty, never EPA
credit. The same algebra defines a future continuous integral, whose
numerical error would require separate checks before interpretation.

## Checks and decision

* Replay provenance, design and cohort. Match the original signed
  means for all contrasts and coefficients within 1e-8 EP. Require
  finite positive scale moments, nonnegative normalized weights,
  full retained cell counts and no cherry-picking.
* Independently reconstruct the maximizing shifts in the original
  coefficient coordinates. Check zero fitted-play movement, budget,
  anchor displacement, common-shift bounds, and variance conservation
  to 1e-8 (absolute, or relative to the reference if larger than one).
  Stop interpretation on failure. Test synthetic aliases, cold players,
  equal and unequal workloads, covariance, zero sensitivity and ties.
  Use fresh deterministic synthetic controls only, with no model tuning.
  Compare two offline runs byte for byte in the same environment.
* Any strict reversal supplies a counterexample to invariance in the
  stated family. No reversal at unit radius gives no assurance beyond
  that budget or against omitted variables. Compare the shared scenario
  with the target-by-target counts. Distinguish this effect from both
  the original prior-mass reweighting and integration error. Preserve
  all numerical, calibration, predictive and observational gates.
