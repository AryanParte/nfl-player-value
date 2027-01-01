# What would an independent measure of supporting cast buy?

January 1. Separate analytic follow-up specified while the
[paired experiment](QB_CREDIT_RECOVERY_DESIGN.md) was running,
before reading its results. A regularized team term can capture
QB performance, and a team statistic can include the plays it
is meant to adjust. Test the data requirement on the same fixed
workloads, without selecting a model or changing the first study.

Use only the primary joint linear control with known variances
under the portable scenario. Keep the intercept unrestricted.
Compute exact risk for each benchmark in three circumstances.

1. No additional evidence. Require the original control's exact
   portable RMS error within 1e−7 EP.
2. One unbiased measurement per offense, in the same EP per play
   units, equal to the offense effect plus independent normal error
   of SD 0.15. This deliberately gives signal and noise equal
   variance on the study scale. The measurement error is independent
   of all play outcomes and latent effects.
3. A contaminated measurement. Add the offense's workload-weighted
   mean true QB effect to that same measurement. Treat it as clean
   when fitting. This represents the mistake of counting the entire
   QB term as team context. Keep measurement noise independent to
   isolate this mechanism. An actual team EPA average shares other
   noise too and is not being evaluated here.

Compute the Gaussian update and propagate the error covariance
including its cross term with true QB effects. Compare against a
second calculation by summing independent source error matrices in
the augmented normal equations. Require contrast covariances to agree
within 1e−7 EP². For all three circumstances report aggregate RMS
contrast error and mean marginal coverage of nominal 95% intervals
on synthetic seasons. Keep the clean estimator's interval in the
contaminated case. Check the clean measurements do not increase
posterior variance and both correctly specified cases recover 0.95
within 1e−8. Fail closed on any mismatch.

Report the signed difference in MSE from adding a clean measurement
and from contamination separately, including whether the latter
erases the former. No simulated outcome or new source is required.
No claim that a usable measurement exists, no empirical selection of
a proxy or scale, and no change to any numerical or football gate.
