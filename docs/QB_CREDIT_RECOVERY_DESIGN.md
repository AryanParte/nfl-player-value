# Can the observed workload separate portable QB credit from offense?

January 1, 2027. Freeze before generating responses. The [mover
prediction study](QB_MOVER_RESULTS.md) was unstable. Preserve that
failure and its test windows. A prediction on a new team has no
observed individual-credit answer. Here the answer is known by
construction. This is a new synthetic diagnostic, with no release
decision, change to admission gates or player-level output.

## Fixed evidence and target

Replay the [December 30 season study](audits/2026-12-30-qb-season-links.json)
and its exact December 29–30 receipts offline. Match the independent
keyed dropback counts and roster checks of the link-strength study.
Use all 240 regular games through Week 16, both offenses per game,
80 observed QBs, 17,516 corroborated plays. Require all 480 retrospective
first-unit cells with full mass and no isolated listing, as previously
observed. Refuse changed inputs. Preserve the 28 other-position and one
unresolved exclusion. No play EPA, training on NFL outcomes or real
Week 10 scoring. The schedule supplies opponents. Condition on this
workload and hold other preplay context known and subtracted. This
deliberately favorable design isolates the QB vs offense problem.

The answer for QB i is nᵢ(qᵢ − wᵀq) cumulative expected points. Use
equal teams then equal team-games for the first-unit weights. Also use
equal observed QBs and shares of observed dropbacks. Calculate signed
truth and estimates for every positive workload, independent of
qualification. Reconcile the play and season totals including the
benchmark offset, non-QB terms and residual within 1e−8 absolute.
Check that opportunity-weighted benchmarking makes the sum of these
cumulative contrasts zero. Never assign the residual to a player.

## New outcomes and fixed comparison

Use 64 independent paired replicates indexed 0–63. This is a bounded
diagnostic, matching the planned per-scenario calibration size but
outside that study. Freeze NumPy PCG64 entropy [2027010101, replicate,
source] with separate source indices 0 QB, 1 offense, 2 opponent
defense, 3 game, 4 play noise. Sort identifiers within each group
and expand counts in sorted (QB, offense, game) order. Draw centered
independent normals with the [previously specified scales](../config/qb-recovery-v1.json)
0.25, 0.15, 0.10, 0.20 and 1.50 EP per play. Use their sum with zero
intercept for the portable condition. Omit only QB for the team-only
condition. The two conditions share all other terms, so true QB
contrast is zero under team-only. Workload, effects and movement are
independent by construction. No alternate seed, top-up or trimming.

Fit both conditions independently using the existing bounded REML
solver and its three starts, keeping all boundary solutions.

1. **Joint** estimates an intercept plus regularized QB, offense,
   defense and game terms with one variance per group.
2. **Free offense** gives each offense an unrestricted intercept
   instead of a common intercept plus a random offense. Estimate
   the remaining three variance components as above. This alternative
   removes any constant offense signal from the QB estimating equations.
   It can also lose real QB information shared with the offense.
3. **Zero** is a no-individual-credit comparison for squared loss only.
   **Known variances** are a mathematical control, never a proposed
   estimator for NFL data. Use the portable scales in both conditions
   for each design, including the QB penalty in the team-only control.
   Compute exact RMS error by mapping independent Gaussian sources
   through the penalized linear solution. Separate own QB recovery
   error, offense leakage, defense, game and play noise in mean square.
   Check the portable error covariance against the full inverse-Hessian
   contrast covariance, including fixed-effect uncertainty, within
   1e−7 absolute. The free-offense map must cancel every pure team
   shift to 1e−8. Cross-check against direct solves on small fixtures.

## Reporting and interpretation

For every benchmark and fit, report RMS error across all QBs and trials,
the mean per-trial maximum absolute error, the fraction of conditional
95% intervals covering truth and its between-trial standard error.
Under team-only, all estimated points are false credit and noncoverage
means a false exclusion of zero. Use the original full joint covariance
for each contrast and the existing normal critical value. Report
boundary counts and failed trial IDs with reasons. Count failed fits as
misses for coverage. With any failure, withhold comparisons involving
that arm and label any finite errors as successful-fit diagnostics only.
Never rescue a failure through a different configuration.

Compare paired trial mean squared errors (free minus joint, each
estimated arm minus zero), with sample standard errors across the 64
independent draws. Report a direction only if the magnitude exceeds
three such errors, or as an exact tie if all differences are zero.
This is a simulation precision screen, no claim of simultaneous NFL
inference. Call the alternative promising for further testing only if
its first-unit loss decreases clearly in **both** conditions and its
portable loss clearly beats zero. Report both sensitivities regardless.
Keep the prior severe undercoverage flag (mean plus 1.96 standard
errors below 0.90) separate. Lack of a flag cannot establish calibration.

Finally quantify an identification limit even with perfect measurement.
For each connected QB/team component draw a common centered signal
of SD 0.15 independently. Put the same signal either entirely on all
offenses or entirely on all QBs in that component. These produce
identical observations. Verify equality on every row. Compute the
RMS distance between the two true contrast vectors analytically and
half that distance as a lower bound on worst-world RMS error under
this paired construction. No additional random draws are needed.
This stress violates independent player effects and does not estimate
their real prevalence. Use it and the known-variance decomposition
to explain the outcome without selecting a penalty or changing the
estimand. Require byte-identical offline replay of aggregate results
on the same machine before interpretation.
