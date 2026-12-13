# Physical-plus-transported mixture: frozen feasibility design

December 13, 2026. Owner-merged #52/#53 are in main `1c4e9c4`. Freeze this
design before implementation tests or fresh development outcomes. The original
transport and kernel candidates remain rejected; no NFL outcomes are inputs.

## Identity and bounded alternative

Retain the physical protected proposal `q0`. Add a mapped proposal
`qT(x) = r(T^-1(x)) / J`, where `T` is the existing triangular map with its
positive constant Jacobian. Fix `r = .9 N(0,I) + .1 t_5(0,I)` (identity is the
t shape matrix). Do not perform a second optimizer or proposal-density fit.
Use `q = .5 q0 + .5 qT` for every geometry. Thus `q >= .5 q0`, and all original
physical strata and full support remain. This bound is not a claim of lower
variance, QMC accuracy, tail calibration or a correct football model.

For zero-expectation controls `h0` under `q0` and `hL` under `r`, use

```
H(x) = [q0(x)/q(x) - 1,
        q0(x)/q(x) * h0(x),
        qT(x)/q(x) * hL(T^-1(x))].
```

Each column has integral zero under `q`: cancel the full denominator and, for
the latent columns, change variables with `dx=J dz`. The bridge column retains
the constant part of either representation. Without it, retaining a physical
control alone need not preserve a near-constant physical integrand. Mixture
density controls are motivated by [Owen and Zhou (2000)](https://artowen.su.domains/reports/seis.pdf).
Their theory does not certify this finite fitted, stratified QMC implementation.

Use the existing full-family selected8 endpoint bases in each coordinate system.
Select/fix each basis from its own 2,048 training calls. Refit only their combined
linear coefficients with the existing scaled centered ridge/SVD, ridge 1e-6.
No new basis degree, coefficient search, target-label routing or optimized mixture
mass. Preserve all 99 physical functionals and their three prior blocks.

## Genuine reuse and independence

The original proposal already saves both 2,048-point EM training rounds, their
input proposal identities, random domains and coarse log densities. Reconstruct
each input proposal and node set, verify every stored stage, and concatenate
the importance weights `quadrature * exp(logp-logq_input) / number_of_rounds`.
Fit the unchanged map order `[0,2,3,1]`, features and ridge from those saved
4,096 density evaluations. This uses training information, not independent
inference. Effective sample size is a weight-concentration diagnostic only.
No target callback is available to the reuse adapter; its new target-call cost
is exactly zero. Original EM evaluations remain charged inside proposal fitting.

Capture the physical and latent control-fitting nodes, densities and responses
once, with hashes. For joint regression, reuse these two batches with weights
`.5 * quadrature`, dividing their responses by the correct combined density:
physical responses multiply by `q0/q`, latent pullback responses by `qT/q`.
Reusing fitting data for map/basis/coefficient construction is allowed because
every resulting control has a known integral conditional on the entire fit.
No allocation or evaluation sample enters these fits. Reuse must be real,
verified and recorded, never an omitted cost or a claimed independent replicate.

## Frozen experiment and work

Use consumed geometries 20/25/26/27, eight constructions each, seed 2026121301.
Entropy root `[seed,1,target,trial]`: 90 physical proposal (its existing 10/11/20
children retained); 91 map record identity, reconstructed from the proposal's
saved EM domains; 92 physical controls; 93 comparator allocation; 94 latent
controls; 95 joint fit record identity, using the two saved batches; 96 candidate
allocation; 97 physical diagnostic; 98 candidate diagnostic. Map/joint identities
label deterministic reuse, not additional random samples. Freeze all fitted
objects and allocation before either diagnostic. Draw component nets with a
separate component ID; preserve original mixture weights, not sample fractions.

Comparator: unchanged physical selected8 controls and allocation. Candidate:
eight physical plus two mapped strata, combined controls and the same allocation
objective/minimum, sharing a total of 2,048 prospective points per replicate.
Use 1,024 independent diagnostic points per stratum in each arm. Ratio
linearization uses the physical control-training weighted reference for both
arms, never diagnostic outcomes. Report centered iid variance proxies, full
signed covariance and original component masses/counts. These dependent-net
diagnostics are neither QMC MSE nor numerical-error confidence coverage.

Candidate standalone calls equal physical geometry + 2,048 physical control
calls + 2,048 latent control calls + 8*32*10 allocation calls +
64*(2,048+2*32) prospective integration calls. Map and joint regression add
zero calls through the verified reuse above. Exclude only comparator allocation
and diagnostic splits from standalone work; retain them in experiment work.
No second proposal search, 8,192-point map draw or new joint target batch exists.

Require all 32 constructions complete, valid reconstructed reuse/densities,
round-trip identities, each curved total ratio <=.5, each mixture total <=1,
every pooled coordinate ratio <=1.1, and <=160,000 standalone target calls.
Zero baseline energy with positive candidate energy fails. Keep the 200,000-call
diagnostic cap, 300 seconds/trial, 5,400 seconds/loop, 512 MB new storage and
1 GB free-space reserve. Retain failed/unattempted identities without retry.
Semantic verification reconstructs diagnostic responses; record these calls
separately and include them in the 200,000-call construction/verification bound.
Reconstruction never counts as additional independent evidence.

## Verification, decision and follow-through

Before outcomes, verify mixture normalization, the bridge and both control
expectations by independent quadrature; signed known integrals, non-unit
Jacobian, permutations and non-equal masses; density-ratio protection; cached
versus direct training responses; independent augmented least-squares answers;
zero new reuse calls with original charges retained; and corrupt/foreign-source
rejection. Verify complete identity, work, entropy, failure retention and exact
read-only reconstruction. Commit producer only after these checks.

A pass permits a separately frozen numerical-coverage design, not admission.
On failure report every prior/functional and physical/mapped stratum, distinguish
sampling from control approximation and fitting from integration cost. Preserve
the decision; do not tune mixture mass, latent distribution, map order, ridge,
controls, gates or sample budget on these results. Continue with failure analysis
and a documented next decision, not a favorable subset or an automatic rerun.

Unchanged requirements after this screen: numerical coverage, archived-model
transfer, 192-fit player calibration, observational attribution, qualification,
defensive coverage/comparability and admitted ranking history. First-unit
cumulative 2026 expected-point CAVAA and both benchmark sensitivities remain;
negative contributions and eligibility/benchmark separation are preserved.
All 17 modules stay unavailable. No schedule, deployment or other-project change.
