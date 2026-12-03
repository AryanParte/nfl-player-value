# Full-family control layout — December 3, 2026

Freeze this design and its JSON before new study results. The owner merged
PRs #42 and #43; this unit starts from main `9f4660e`. Main CI passes. The
December 2 archived comparison remains rejected: three of five cases cannot
exclude excessive numerical error. Its saved-replicate diagnosis locates the
measured variance in the coarse integral. This motivates testing a control
layout, not changing the player model, priors, interval widths or acceptance
limits. No archived evaluation replicates train the new controls.

## One candidate and one comparator

Keep the validated kernel and the repaired 2,048-node sampling plan unchanged.
Put the new adapter in `scripts/` and bind its source separately, preserving
all historical source identities. The comparator is the current stable
affine-probit layout: lower/upper endpoint directions for the first two
declared contrasts in the primary prior block. These are fixed anchors, not
players chosen by an observed favorable result.

The candidate fits affine-probit directions for **every endpoint in every
contrast and prior block** on the same 2,048 independent training points.
Divide each endpoint by its own block's mass before the existing auxiliary
inverse-probit regression. Keep probability clipping 1e-8 and slope ridge 1e-6;
neither changes target probabilities. Use the existing analytically centered
Gaussian-kernel controls, including when proposal components are Student-t.

For each proposal component, consider all its fitted endpoint feature columns.
Center them with the training weights and multiply by their square roots.
Greedily select the column with greatest remaining squared norm, projecting it
out with two-pass modified Gram–Schmidt. Break ties by frozen column order.
Subtract one fixed training row before computing the weighted mean so exactly
constant columns remain exact zero in floating-point arithmetic.
Stop at eight columns or when the maximum residual norm is at most 1e-12 times
the initial maximum norm. Pad unused slots with exact zero directions. This
bounded rank-revealing selection uses no evaluation values or known answers.
It retains a basis spanning different response shapes without fitting thousands
of redundant endpoint columns. Record the full pool, selected identities,
residual norms, clipping and effective selected count per component.

Fit the unchanged Gaussian polynomial basis plus these selected endpoint
controls to **all** unnormalized response columns with the existing centered,
scaled regression and relative ridge 1e-6. Use the verified SVD fallback. A
data-dependent choice among zero-integral functions remains zero-integral
conditional on its independent training data. This does not guarantee variance
reduction; preserve adverse comparisons. Means remain signed, each prior has
its own normalizer, and all coordinates enter one simultaneous confidence family.

## Independent known answers and fixed work

Four targets: consumed curved case 16 and mixture case 17 as regressions, plus
two prospectively specified eight-contrast, three-prior targets in the JSON.
The new curved target is a unit-Jacobian sine transform of a four-dimensional
normal. The new mixture has two correlated Gaussian components. Prior blocks
translate each latent component mean by the declared shift vector and multiply
its unnormalized density by a declared positive constant. Each block's normalizer
is that constant. Conditional contrast noise is Student-t with 20 degrees of
freedom; means, variances and endpoint CDFs have independent one-dimensional
normal/Student-t convolution answers. Verify them against reversed convolution
and Gaussian special cases before study execution. Wrong endpoints are shifted
by -0.5 in the same units, retained only as negative controls.

Run 64 trials of both arms on every target (512 requested constructions), using
base seed 2026120301. Proposal, point-fit and allocation-pilot random domains are
shared within each pair; evaluation domains are arm-specific and disjoint from
training. Preserve 64 replicates, 2,048 coarse points per replicate, 32 paired
correction points, eight allocation pilots of 32 points/component, minimum 32
allocated points, 160,000 target calls and 180 seconds per construction. No
additional target evaluations for selecting the basis. Count all work; each
arm may choose a different allocation using its own independent pilot residuals.
This compares complete layouts, not isolated coefficients.
As in the archived procedure, allocation uses all primary-prior means/endpoints;
the fitted control pool and simultaneous decision include every prior block.
At most two workers; the whole build is bounded by 10,800 wall seconds. Retain every failed or
unattempted construction; do not retry, top up or choose a favorable seed.

## Decision fixed before results

Keep .01 posterior-SD mean and .001 endpoint-CDF limits, including the unchanged
simultaneous numerical allowance. Require all constructions complete, at least
90% precision successes per candidate target, every wrong-endpoint family
rejected, and no severe marginal/joint undercoverage in the requested denominator.
Use exact one-sided binomial tests against .95 with joint alpha .01/4 and
marginal alpha .01/(7+7+75+75). Report raw coverage, exact uncertainty, and all
failed denominators. This is a bounded comparison, not certification of .95
coverage or transfer to arbitrary NFL posteriors.

Progression also requires at least 10% lower aggregate mean squared error across
the two new families (errors scaled by the fixed tolerances), and no new-family
MSE more than 10% above the comparator. Report per-target and full-coordinate
errors, interval widths, work and selected-direction coverage, including adverse
results. These efficiency screens select a candidate for further validation;
they do not admit scoring. If either arm lacks complete constructions, do not
declare the efficiency comparison favorable from successful trials alone.

If rejected, finish the full planned comparison and diagnose it using saved
replicates, without modifying the decision. If it passes, the next milestone is
a separately frozen powered coverage/archived-transfer study. This unit does not
rerun the completed December 2 archive, test the sealed Week 10 scoring window,
or start the blocked 192-fit player-calibration campaign. The purpose is to
resolve a concrete numerical alternative, not create a loop of small confirmations.

## Verification, evidence and product scope

Test zero-integral identities independently, own-mass handling, full-family
membership, degenerate/collinear direction pools, selection isolation, signed
outputs, and coefficient fits against independent least-squares references.
Require explicit malformed-data failures and source/plan bindings. Store every
trial and recompute decisions from raw integrals; reconstruct the entire saved
report exactly offline. Replay is not an independent coverage trial.

All 17 scoring modules remain unavailable. Cumulative first-unit CAVAA, both
benchmark sensitivities, eligibility separation, negative contributions and
nonduplicated accounting stay fixed. Defense, its completed information-loss
experiment and Explorer remain required. No production refresh, automation,
other repository, paid dependency or deployment change is part of this unit.
