# Archived log-density scale repair — frozen December 2, 2026

The first archived comparison cdda8d4be7eaaedd69eb83961d90cb2ea771ae727fc1ee98cac2125248b904bf
attempts all five cases. Every case stops with `positive finite mass-pilot integral
required`, before evaluating player mean/endpoint agreement. Preserve and exactly
replay this failed report under producer 80d1696 before replacing its adapter.
This result cannot establish either passing agreement or player-model failure.

## Arithmetic hypothesis and fixed repair

The unchanged mode mass pilot forms `exp(log_target - log_proposal)`. For a large
NFL dataset an otherwise valid log target can have an arbitrary negative
normalization constant far beyond floating-point exponent range. Relative
posterior geometry and normalized expectations do not depend on that constant,
but the current adapter passes the raw scale to the fitter.

Before new repaired archived outcomes, test a synthetic Gaussian/Student-t target
at log scales 0, -100000 and +100000. Confirm the original raw-scale pilot fails
at an extreme negative scale. Then subtract a fixed, single coarse log-target
value at the pre-existing initial proposal mean in the adapter's density callback.
Count that extra evaluation, record the finite scalar and its fixed source point.
The point is chosen before discovery, fitting, allocation or evaluation. Do not
use observed outcomes to choose the constant or rescue individual replicates.

Keep the entire validated numerical package unchanged. This is an additive
constant in an unnormalized log density, not a changed prior, likelihood shape,
proposal algorithm, fitting target, sample budget, interval or admission gate.
Keep the existing fine-integrand offset, all block-specific normalizers, contrast
covariance and signed means. No density clipping, zero-likelihood replacement,
arbitrary jitter, new seeds, selective reruns or top-ups.

## Evidence and bounds

Require the repaired synthetic cases to complete, reproduce the known signed
means and Student-t endpoints through the existing numerical checks, preserve
all three own-mass normalizers and full-family confidence bounds, and account
for every target call. Verify directly at fixed coordinates that centered log
values agree with the zero-scale Gaussian to absolute error at most 1e-9.
This tolerance addresses cancellation at +/-100000; it does not replace or
relax any archived numerical-accuracy rule. Failures remain explicit.

If these arithmetic tests pass, bind a separately versioned v2 plan to the full
failed v1 root and its exact replay. Evaluate all five archived cases at the same
already-consumed randomizations and unchanged 160000-call/7200-second per-case
bounds, two workers maximum. This is a repair diagnostic, not fresh independent
coverage validation or a favorable-seed retry. Preserve both studies separately.
Run exact offline reconstruction of v2 and decompose every remaining failure.
No new known-answer coverage study or new NFL download is required merely to
change an arbitrary additive log-density constant.

All modules stay unadmitted. The 192-fit player calibration, observational
attribution, qualification, defense and cross-position requirements persist.
