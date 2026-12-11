# Full-family allocation comparison — December 6, 2026

Freeze this design and `config/family-allocation-v1.json` before evaluating new
draws. Owner-merged #46 (`e30fd85`) retains the cubic rejection; main CI passes.
The independently fitted allocation pilot currently minimizes primary-prior
ratio variance, while numerical validation checks all three priors and its worst
coordinate. This mismatch motivates a bounded allocation comparison. Diffuse
curved-case variance means it is not an established explanation or guaranteed fix.

## Estimator and three fixed rules

Keep the established selected8 control basis, proposal, training, ridge, target
integrals, full-proposal importance density, mixture masses and confidence-set
construction unchanged. Cubic is not promoted. Use the same independent pilot
for these rules; no evaluation observations or known answers enter allocation:

1. **selected8**: the existing primary-prior sum allocation, byte-for-byte policy.
2. **family_sum**: minimize the sum of normalized pilot ratio variances over all
   eight means and sixteen endpoints in each of three own-normalizer blocks.
3. **family_max**: minimize the largest of those 72 predicted variances. This is
   the sole candidate for progression; family_sum is a diagnostic comparison,
   not an outcome-selected fallback.

For block b, obtain its normalizer M_b and ratio anchor A_bk from the mixture-
weighted **plain** independent pilot mean. For component j form the controlled
residual R_jbk = Y_jbk - A_bk Y_jb0, preserving numerator/denominator covariance.
Use S_jbk = w_j^2 n0 Var(R_jbk)/(M_b^2 t_k^2), where n0=32 pilot points and
t_k is the unchanged .01-SD mean or .001-CDF tolerance. Require positive finite
own-block masses. Exclude the deliberately wrong endpoints from allocation.
Independent positive block rescaling must leave the rules invariant. These are
pilot inverse-count surrogates; randomized QMC variance need not scale as 1/n.

Choose power-of-two counts n_j >=32 with sum 2,048 across eight components.
The finite feasible set has 21,085 allocations. Sum uses the existing exact
inverse-count optimizer. Max evaluates the entire feasible set, breaking equal
max losses by summed loss and then lexicographic counts. All-zero scores use the
feasible equal allocation. No optimizer tolerance, clipped score, fitted QMC rate,
extra pilot round or evaluation-dependent count adjustment is allowed.

Each arm receives exactly 2,048 coarse points per replicate and the same 32-point
fine-minus-coarse correction, with 64 replicates. Proposal/training/pilot are
shared. Generate each component's largest requested scrambled Sobol net once and
use its nested prefixes for the smaller allocations. All arms use the full
proposal density and original mixture masses, never their count proportions.
Charge each unique target evaluation once and record both the union cost and the
standalone cost per arm. Each arm retains the 160,000-request cap. The three-arm
union cap is 480,000, not a larger per-method sample budget; changed counts prevent
assuming all arms reuse the exact same points. No target-evaluation savings are
reinvested. Correction randomness is separate from coarse and pilot randomness.

## Independent checks before the experiment

Verify own-mass pilot algebra by scalar covariance calculations, including
negative ratios and cross-covariance, block-rescaling invariance, a late-block
signal, and wrong-endpoint exclusion. Check both discrete objectives against
independent brute force on small cases, ties, zero scores and infeasible input.
Verify nested-prefix estimates against the unchanged component integrator at
each allocation, analytic signed integrals, unequal mixture weights, complete
point counts and full-density importance ratios. Check corrupted identities,
counts, evidence and assessments fail; retain partial and unattempted failures.
Verify the new known-answer means and quantiles using reversed conditioning.

## Frozen evaluation and resource bounds

Use 64 independent constructions on each of four targets: consumed geometry 20
(the hardest checked curved case), consumed 23 (mixture), and new correlated
curved/mixture geometries 24/25 fixed in the JSON. All draws are new under base
seed 2026120601. This gives 256 independent constructions and 768 paired outcomes,
not 768 independent trials. The three prior blocks retain the existing masses,
shifts, eight contrast vectors and Student-t conditional noise. No NFL data or
sealed scoring holdout is read. Preserve historical producers byte for byte.

Use at most two workers, 600 seconds per construction and 10,800 seconds total.
Retain all original failures, partial work and unattempted constructions, without
retry, top-up, gate relaxation or favorable stopping. One immutable object per
construction plus the complete manifest must reproduce exactly offline. Separate
timings from deterministic evidence; replay is not additional scientific evidence.

## Decisions frozen before results

Keep the full-family discrepancy plus original numerical-allowance rules. Require
family_max precision in at least 58/64 constructions **on every case**, every
wrong-endpoint family rejected, and complete execution. Keep exact one-sided
undercoverage flags .01/4 for simultaneous coverage and .01/(4*75) per marginal
coordinate. Report all coordinate coverages and pointwise intervals; nonrejection
does not establish nominal .95 calibration. The diagnostic arm cannot be promoted
by these outcomes. Require new-case combined tolerance-scaled MSE ratio <=.9 and
neither new-case ratio >1.1 against selected8. A pass permits further numerical
validation only, not a numerical certificate, player calibration or CAVAA admission.

Analyze all cases: count distributions, agreement between objectives, allocation
loss and achieved variance, coarse/correction variance, per-prior failures and
signed component covariance. A posthoc worst coordinate is descriptive, not a
selection input or fresh test. If rejected, distinguish whether allocations
actually changed, whether the surrogate predicts the error ordering, and whether
the fixed basis/coarse term still dominates. Document a decision and a bounded
next action; do not automatically add controls or increase sampling budgets.

The first-unit benchmark, both benchmark sensitivities, cumulative signed season
ledger, qualification separation, defense workstream and all 17 non-admission
decisions remain unchanged. This numerical comparison is an intermediate step
toward a validated scoring module; it does not complete the product milestone.
