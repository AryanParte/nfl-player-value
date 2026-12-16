# A paired training-loss identity for a future comparison

December 14. This is a separate analytical follow-up to the closed
[selection screen](TRAINING_SELECTION_STUDY.md). Freeze these checks before
evaluating the finite examples. No new decision on the six study cases,
NFL inputs, selector tuning, additional proposal fit or validation campaign.

The training loss used a centered second moment on one randomized net per
stratum. For a vector response X, the expectation of its empirical variance
with divisor N is trace Cov(X) minus trace Cov(the sample mean). The latter
depends on the integrand and the net. A common divisor adjustment need not
remove it. Independent training nets for the two representations also
introduce noise into the comparison. This algebra does not prove what caused
a particular observed reversal.

## Check one replacement identity

For two independent randomized nets A and B with the correct marginal law,
estimate the within-stratum trace by

    (mean_A ||X||² + mean_B ||X||²)/2 - mean_A(X) · mean_B(X).

The second term has expectation ||E X||² by independence across nets.
Dependence inside each net is allowed. Compute the equivalent nonnegative form
using the two centered empirical variances and half the squared difference
of the means. Retain coordinate-level results for each prior, the complete
density, original control adjustments and m_j²/n_j weights. Conditional on
training, the expected statistic targets the original iid variance proxy.
The formula does not estimate randomized-net integration error directly.

Use the same pair of training nets for the two methods on matching physical
strata. A target response F/q0 can be converted to F/qB by multiplying by
q0/qB before subtracting the B control. Never transfer an already adjusted
residual. Coupling the methods subtracts twice their loss covariance from
the variance of the difference. The sign is unknown. Include a counterexample
where pairing hurts.

Both physical four-component proposals end in the identical reference
Gaussian by construction. Reuse the same loss calculation for this pair,
retaining the two distinct m_j²/n_j terms. Verify equality of component laws
before sharing. Seven physical draws and two mapped draws per net cost
2 × 9 × 128 = 2,304 target calls, exactly today's selection budget. This
argument concerns training only. Keep independent evaluation strata, including
the two reference slots, and all current gate and sampling limits.

## Fixed finite checks before any future study

Enumerate independent net pairs from a uniform four-atom law. Each net draws
one of the two equally likely blocks (0,1) or (2,3) with both atoms retained.
Use vector responses with first coordinate [0,0,0,2], second coordinate
[1,-1,1,-1]. Compare against twice that vector and against a second vector
with first coordinate [0,2,0,0] and the same second coordinate. Test the
population variance identity against exhaustive moments, the signed covariance
formula against all paired and independent combinations and the original
single-net bias. Separately test normalized importance ratios, negative
responses and nonzero controls against direct evaluation, including an invalid
shared component. This is algebraic evidence only. Any fresh estimator comparison
requires a new freeze with its own held-out cases and all current limits.
