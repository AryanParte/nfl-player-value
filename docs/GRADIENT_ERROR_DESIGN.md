# Numerical error in repeated fits, December 20

## Question and boundaries

The [consumed screen](INDEPENDENT_TRAINING_RESULTS.md) returned precise
answers in 32/32 candidate trials and missed three simultaneous intervals,
all for endpoint probabilities. An interval can miss because the point
error is relatively large, its estimated uncertainty relatively small,
or both. The [prior inversion](INDEPENDENT_COVERAGE_REVIEW.md) measured
the errors within a trial. Compare the reported variance with the
variation across whole trials of the same case and quantity. Quantify
how sensitive that comparison is to individual trials.

This is a **descriptive diagnosis** selected after the screen. Freeze
these summaries before computing them. No new estimator, hyperparameter,
interval, correction, data split, acceptance gate or selection follows.
The only empirical input today is the completed December 18 manifest
`5f4f5ed6cea0515036f45126782d1102ab6595d3676bf4c55f6f10749c6b38f2`.
Use all eight trials of cases 42–45, separately for the physical anchor
and four-fit candidate. Verify the original decision and replay identities
before computing new summaries. No new randomizations for this analysis.

## Quantities

For each of the 75 genuine quantities form the truth residual z per
scramble from the corrected raw integrals. For a mass use observed
mass minus true mass. For a ratio use numerator minus true ratio times
the observed mass in its own prior block. Divide both kinds by the
corresponding **known** prior mass for a common scale within a coordinate.
Include the coarse and correction terms together before estimating
variance. This is the test residual at truth. Ratio error on the original
scale also depends on the random estimated denominator. Preserve the
original Fieller membership checks. The 24 displaced controls remain
part of the original trial decision and are excluded from genuine truths.

Let e be the mean of n = 64 residuals in one fit, and v their sample
variance divided by n. Across m independent completed fits define

* M = mean(e²), B = sample variance(e), V = mean(v).
* D = mean over all distinct ordered pairs of e_i e_j.
* M − V = D + (B − V), with signs retained. Independently reconstruct
  M − V as the mean of within-fit distinct-scramble products.

D estimates squared mean residual for identically distributed independent
completed fits. It can be negative. B − V compares between-fit variation
to reported variance. If conditional means are zero and conditional
scrambles are independent and identically distributed, B and V have the
same expectation even if variances vary by fit. Neither identity assumes
normality. Agreement in second moments does not imply correct tail
coverage. Failed construction can select the completed subset.

Report raw components, M/V where V is positive, and the range of M/V
after omitting each fit once as an influence diagnostic. Do not remove
any trial from the primary computation. Within each case and quantity
kind report the median of available coordinate ratios and the count
whose range includes one, retaining undefined counts. For every
previous joint miss, show its absolute residual and standard error
relative to the medians of the other fits for that coordinate. Keep
prior 0 mass for case 45 visible given its previous variance warning.
These comparisons are conditional on selection and descriptive only.
No pooling across cases for a confidence claim.

## Checks and later use

Before reading the consumed screen check the identities against explicit
pair enumeration, fixed shifts, balanced noise, cancellation, unequal
prior masses and zero variance. Exercise missed, failed and insufficient
records. Reject inconsistent dimensions, labels, corrupt decisions,
duplicates and missing identities. Recompute twice offline and compare
serialized output. Preserve all diagnostic summaries locally and commit
a compact receipt with the full report digest.

Any later use on the [frozen confirmation](GRADIENT_CONFIRMATION_DESIGN.md)
requires the exact complete authenticated prefix of 112 batches. A partial
prefix must halt before any record decode. Reconstruct the original
verdict separately and reconcile failed and completed counts and misses.
Retain failed and unattempted IDs in the decision denominator. Report
moments only for complete fits with at least two records and influence
ranges with at least three. This diagnostic has no authority to advance
a gate, authorize an archive run or admit an NFL score.
