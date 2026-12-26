# How much QB attribution uncertainty could repeated plays remove?

## Frozen question and constraints, December 23

The [archived multi-season study](MULTISEASON_RESULTS.md) showed exact
QB/team aliases. A null direction alone cannot tell us how much it
matters to a specified hierarchical contrast. Quantify that distinction
without a response fit, inspecting any blinded numerical result or
selecting a new estimator. This is a fixed-design Gaussian diagnostic
on consumed covariates, separate from numerical confirmation,
archived transfer, 192-fit calibration and observational admission.

Use the unchanged evolving design and positional weights from manifest
`2e6708b65c30b2da606859aa14726228238082d887d05d76ed870606ef7180e6`.
Verify the [original continuous plan](../config/continuous-variance-v1.json),
input receipts, design columns, cohort and training-row digest. Only
the design, counts and benchmark weights enter the calculation.
Replaying sources may verify previously consumed responses. Do not use
them to estimate a variance, mean, interval, ranking or decision. No
new data or Week 10 evaluation.

Keep all 48,776 rows from 2024–26 and all 57 observed 2026 QBs.
Only the 8,996 dropbacks from 122 completed 2026 games scale the
cumulative contrasts. Use the original first-unit, equal-player and
opportunity-weighted vectors including any unobserved first-unit
effects. No eligibility filtering. Summarize players equally. Include
separate descriptive results for single-opportunity QBs and the
upper and lower halves split at the observed median count (ties go
in the upper half). Empty groups are missing.

## Fixed law, exact calculations

Work in residual-variance units with flat preplay context coefficients,
independent Gaussian random effects and independent Gaussian play
errors. Use the declared log-precision center (400) for persistent
QB, QB-year innovation, offensive team-season, defensive team-season
and shared game intercept. As separate assumed-law sensitivities,
apply the two declared log-precision shifts to both QB terms together
(precisions 100 and 1,600). These points do not approximate the
continuous posterior. They cannot supply real player intervals.

Let C be the retained context, Z the full random design including game,
D its diagonal prior precision, B = Z D^(-1/2), and M the projector
removing C. Let R = L D^(-1/2) for the cumulative contrast matrix on
random coefficients. Keep the shared benchmark inside L. For each
contrast use the diagonal of these matrices.

* Prior variance is R R'. The current conditional variance is
  R (I + H)^(-1) R' with H = B' M B.
* Repeat exactly this schedule and design twice and ten times with
  the same effects, including the same game shocks, and fresh play
  noise. Replace H by 2H or 10H. At infinite replication retain only
  the projection of R into the null space of H. These are hypothetical
  measurements of the same situations, never new games or additional
  season points.
* As an optimistic lower bound on that floor, suppose context, defense
  and game offsets are revealed, so only the QB, innovation and offensive
  team components remain unknown. Project their contrast onto the
  null space of their unresidualized, standardized design. This
  separates QB/team aliases from additional schedule and context limits.
  Neither bound applies unchanged to a different lineup or schedule.

## Error attribution and stress

For each assumed law put U = (I + H)^(-1) R'. The prediction error in
the contrast due to standardized coefficient deviations has loadings
−U'. Its variance splits into sums of squared entries of U by group.
The independent play-noise term is the diagonal of U' H U. Their sum
must recover the matched conditional variance. These are sources of
estimation error, never shares of a play's EPA.

For the central assumed law only, scale **true** variance by 1/4 or 4
for one block at a time, either both QB terms together or offensive
team alone, keeping the estimator fixed. This uses the existing
factor-four stress size on opposite sides of the confounded allocation.
Scale only the corresponding error term. Under each known law compute
the exact repeated-sample marginal inclusion probability for the
unchanged symmetric nominal 95% Gaussian band from the assumed law.
Report min, median, mean and max over contrasts. Do not pool into
independent player trials, estimate empirical football coverage or
choose a prior from these stress results.

## Checks and interpretation before results

1. Compare the conditional variance against the existing game-marginal
   solver with a zero placeholder response. Test the projections and
   group error decomposition independently on synthetic small designs
   with noiseless aliases, context, cold players and known responses.
2. Use the parent Gram relative null cutoff 1e-10. Check ranks at
   1e-11 and 1e-9 too. Stop interpretation on ambiguous rank, material
   negative eigenvalues, nonfinite values, a reversed bound or failed
   identity. Require agreement within 1e-8 relative to each nonzero
   prior variance. Check matched marginal coverage against 0.95 within
   1e-10. Recompute offline and compare bytes.
3. Report the variance remaining under each replication relative to
   prior, the floor relative to current uncertainty, and the optimistic
   QB/team floor relative to the full floor where defined. If the
   optimistic floor remains positive, repeated plays alone cannot
   resolve that part of the allocation under this design. If a stress
   gives undercoverage, retain it as a counterexample to assuming
   matched-law robustness. Do not widen intervals or change gates.
   No success on this diagnostic is sufficient to admit scoring.
