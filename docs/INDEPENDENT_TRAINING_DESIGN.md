# December 18 — prospective independent training experiment

The [identity](TRAINING_RISK_IDENTITY.md) passed the exact enumeration
at `eda1891` including both covariance terms, all signs and the copied-draw
counterexample. This separate study tests an implication before any new
outcomes are seen. Keep [yesterday's rejection](GRADIENT_CONTROL_RESULTS.md)
closed and apply the [Gaussian correction](GRADIENT_TAIL_CORRECTION.md).
No player inputs, model refit or sealed evaluation.

## One comparison and one diagnostic

Average four independent, equally weighted, full-size gradient adjustments
as functions of the same physical points. Four is the largest power of two
leaving room for the existing geometry (previous peak 10,431) under
160,000 standalone calls. Use all output columns symmetrically. Each fit
rebuilds the original physical basis and the 60 zero-integral terms with
unchanged ridge, scales and SVD. An average of zero-integral functions
remains zero-integral. For a fixed evaluation design, independent training
reduces the expected training-noise term by three quarters. It cannot
remove systematic error. Evaluate the average of **unnormalized**
integrals before forming ratios or confidence sets.

Compare against the original single physical fit that drives the pilot,
as in the [original protocol](GRADIENT_CONTROL_STUDY.md). Its reference
transform and counts are common to all arms. Exclude this anchor from
the training decomposition because it determines those quantities.
For diagnosis only, on each of the four training batches also compute
the physical adjustment using the same basis and responses as its
augmented partner. Do not select a method, fit count, prior, family,
output or setting after inspection.

## Fresh window and resources

Use [cases 42–45](../config/independent-training-v1.json), eight trials
per case. Two curved families and two separated mixtures probe different
sources of error. Seed 2026121801. Use entropy [seed, purpose, case, trial]
with distinct purposes 1 for geometry, 2 for anchor, 3 for pilot, 4–7 for
fresh fits, 8 for diagnostic points, 9 for randomized coarse estimates
and 10 for the independent two-call correction. Preserve all requested
identities and failures. No retries, no top-ups.

* Charge 2,048 calls for each of five fits, 2,048 pilot calls, 64 × 2,048
  shared coarse calls and 64 × 32 × 2 correction calls. Standalone cost
  is geometry + 147,456, capped at 160,000. Evaluate gradients in the
  same pass. Recording matched physical responses costs extra arithmetic.
* Add 8,192 independent held-out calls and 8,192 direct verification
  calls. Require the same response tolerance 1e−10 absolute plus relative,
  verified Gaussian protection, reversed truth within 1e−8 and at most
  200,000 calls total per trial. Preserve the 300 s trial, 5,400 s loop,
  512 MB store, 1 GB free reserve and complete byte replay requirements.
  Store hashes of training inputs and fits, component estimates, pilot
  and losses. Bind source and environment. Report work separately from
  replay. This synthetic budget does not establish real QB runtime.

## Decision and diagnosis

Keep every original gate. Pool independent fixed-count losses over
eight trials within case using the anchor's own-mass transform. Require
the ratio of total variance to the original physical anchor ≤0.50 per
curve, ≤1.00 per mixture, and each of the 99 ratios ≤1.10, with positive
over zero a failure. Require all attempts complete, all displaced families
rejected and ≥90% simultaneous precision in every case (8/8) with the
unchanged Fieller allowances and 0.01 SD / 0.001 probability tolerances.
Report simultaneous coverage descriptively. Failure closes this candidate.
A pass supports designing powered verification only.

Compute total, training and systematic components for all 99 outputs
on both the holdout proxy and the randomized coarse totals. Reconcile
using the independently computed variance of the four-fit mean and the
change in covariance with baseline. Compare matched physical and gradient
single fits and their means. Normalize by the sum of matched physical
single risks across eight trials for the same outputs. Report totals
and all three masses for every case. For any single-fit increase classify
the larger signed contribution as training or systematic, ties as mixed.
Check agreement across the two diagnostics. These noisy components can
be negative. Do not infer a population cause, replace the anchor gate,
or count four fits as four independent trials. Report every coordinate
breach and reconstruct any precision failure, including correction covariance.
No result changes thresholds or admits CAVAA.
