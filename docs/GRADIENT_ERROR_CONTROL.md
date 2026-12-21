# Positive and negative controls for the variance diagnosis

Before examining the new moment summaries, add the following separate
analytic check to the [diagnosis](GRADIENT_ERROR_DESIGN.md). It tests
what one can infer from matching second moments alone. It is outside
the confirmation and uses no new confirmation seeds or football data.

Construct one bounded lower CDF response with known value 0.025 and
unit denominator. Use 64 independent draws of

    X = 0.025 + 0.01 × (B − p) / sqrt(p × (1 − p))

with B Bernoulli. Compare p = 1/2 (symmetric) with p = 1/40 (rare jumps
at the nominal tail probability). Both distributions have mean 0.025
and variance 0.0001. They give identical expected squared errors of
the mean and expected reported variances, 0.0001/64. In the rare case
there is a positive probability of seeing no jump and a zero-width
interval excluding the truth. This example deliberately stresses the
studentized reference. It need not resemble an NFL integration error.

Enumerate all 65 counts for both cases with exact rational binomial
weights. Compare analytic inclusion by the Student critical value with
the production Fieller construction for one varying ratio, a constant
unit denominator and 73 additional exactly represented constant entries.
Test ordinary and 75-coordinate critical values. Retain both zero-width
outcomes. Validate both second moments and all inclusion labels, report
probability of no jump and total coverage for each interval. A single
coordinate is stochastic, so the wider interval illustrates one
Bonferroni component. These are diagnostic controls, never evidence
for a change to the estimator, nominal level or release policy.
