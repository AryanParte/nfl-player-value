# December 17 — better precision, two failed variance safeguards

**Reject the augmented estimator.** It achieved simultaneous precision in
32/32 synthetic fits, up from 23/32. The first prior's normalizing mass
became less stable in both mixtures. The per-quantity safeguard applies
even to small contributors to aggregate loss. No powered confirmation,
NFL integration, player calibration, score or rank follows.

**Read the [Gaussian support correction](GRADIENT_TAIL_CORRECTION.md)
with both frozen designs.** We found a mistaken Student proposal claim
during the run before reading comparison results. The actual defensive
component is Gaussian. Its weight and covariance pass verification in
all 32 proposals with a minimum quadratic decay margin above 0.735.
The original documents remain hash-bound. No estimator or gate changed.

## Can we compute the derivative?

The [preflight](POSTERIOR_GRADIENT_DESIGN.md) was committed in `14a42be`.
A single conditional solve returns both the requested contrasts and
the variance terms for the derivative. Marginalizing game effects requires
propagating the uncertainty in the other coefficients. For example, an
intercept with one game identifies no game precision. Dropping the second
variance term gives a spurious derivative of 0.4 in the test fixture.

* On 24 independent synthetic designs, both alias orders and both residual
  paths, the maximum error across three priors and four derivatives was
  7.20e-11 or less against finite differences of the separate projected
  likelihood. Signed Gaussian quadrature error was below 3.4e-15. Boundary
  and infinite-variance counterexamples show why support has to be checked.
* The [archived probe](audits/2026-12-17-gradient-preflight.json) checked
  a 48,776-row, 525-column historical and current design. All 171 signed
  QB contrasts and conditional outputs agreed at 12 coarse and two fine
  evaluations. Repeats were exact. The maximum derivative discrepancy on
  the two independently differenced coarse points was below 7.15e-8.
  There were 74 charged solves including repeats and differences.
* Coarse evaluation averaged about 8.3 ms for the original and 11.5 ms
  with extra queries. Fine averages were about 59.6 and 61.1 ms. The
  frozen 160,000-call projection was 1,942 seconds against 7,200 allowed.
  Setup and integration overhead are excluded. This single timing probe
  uses consumed data through November 7. It cannot certify transfer.

## Matched synthetic experiment

[Protocol](GRADIENT_CONTROL_STUDY.md) committed in `36e7bcc` before
comparison. The 60 additional zero-integral terms use posterior
derivatives. Proposal, pilot, point allocation, responses, corrections
and randomized draws are paired. Each prior has its own denominator.
Prior perturbations are distinct from the three positional benchmarks.

Ratios below divide augmented variance by baseline variance. Training and
independent estimates use the fixed-count variance proxy across 99 quantities.
The randomized column measures aggregate variance across coarse replicates.
The worst column is the largest independent ratio among the 99. Precision
uses the full corrected estimates and simultaneous Fieller allowances.

| Case | Precise fits, original → augmented | Training | Independent | Randomized | Worst | Decision |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| 38 curve | 7 → 8 | 0.315 | 0.364 | 0.363 | 0.688 | Pass |
| 39 mixture | 8 → 8 | 0.651 | 0.707 | 0.830 | 1.171 | Fail |
| 40 curve | 0 → 8 | 0.271 | 0.317 | 0.306 | 0.638 | Pass |
| 41 mixture | 8 → 8 | 0.699 | 0.761 | 0.862 | 1.185 | Fail |

All independent totals met the 0.5 curve and 1.0 mixture limits.
Both methods rejected all shifted endpoint families and covered all
known answers in 32/32 fits. With eight independent successes in one
case, even the one-sided 95% exact lower bound is only 0.688.
This is descriptive numerical coverage. It provides no evidence of
player-level interval calibration.

The baseline had 21 lower and 14 upper probability precision failures.
No point error alone exceeded tolerance. The allowance alone exceeded it
seven times. Across failed quantities the summed scaled variance comprised
2.18222 coarse, 0.00023 correction and +0.00087 twice covariance.
The gradient method cleared these precision checks. Reversed truth,
independent response and projection errors were below 1.20e-13, 9.83e-15
and 5.69e-14 respectively.

## Why the improved method still fails

The [post-result diagnostic](GRADIENT_COORDINATE_REVIEW.md) specified
a complete scan before identifying the offending quantities. Only
coordinate zero breached 1.10 in cases 39 and 41. It is the mass
normalizing the first prior's responses. Both times variance increased
on seven of eight independent batches. The randomized coarse estimates
corroborate the direction.

| Case | Training | Independent | Randomized | Added variance | Signed cross term | Baseline share |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 39 | 0.948 | 1.171 | 1.419 | 0.392 | −0.221 | 2.00e-11 |
| 41 | 0.919 | 1.185 | 1.434 | 0.382 | −0.197 | 1.92e-11 |

Write the augmented residual as B − D with B the original residual.
The relative variance is 1 + Var(D)/Var(B) − 2 Cov(B,D)/Var(B).
D includes the refit of the original features. In both mixtures the
added variation exceeded the covariance benefit. The tiny share of
the scaled total explains why aggregate improvements can hide the loss.
It does not establish that normalizing mass is irrelevant.

An optimistic projection on the very same independent points reduces
the residual fraction for this mass from 0.599 to 0.288 and from 0.700
to 0.391. The richer basis can represent an improvement on those points.
The fitted coefficients did not generalize there. This diagnostic
cannot distinguish coefficient noise from objective mismatch on its own.

**Next action.** Before another screen, derive an independent-training
risk decomposition. Given two independently fitted adjustment functions
D₁ and D₂ on the same fixed proposal, half the expected squared difference
isolates coefficient estimation noise conditional on the proposal.
Use centered differences within each stratum for the fixed-count objective.
Check zero signal, known nonzero signal and uneven counts analytically,
including the change in covariance with the refitted baseline. Require
independent training replicates and a common evaluation transform.
Do not mistake split halves for full-budget fits. No choosing coordinates,
adjusting ridge or retesting these cases.

## Reproduction and limits

The [receipt](audits/2026-12-17-gradient-controls.json) binds the producer
and diagnostic hashes. The original store was 130,448,108 bytes. All
32 records and the manifest reproduced byte for byte offline. The build
and replay loops took 136 and 145 seconds locally, excluding fixture setup.
Peak calls were 149,695 standalone and 166,079 with verification.
There were 5,305,322 charged calls across the original fits. Replay
adds no independent evidence.

For the existing local evidence, run from this repository with the pinned
model dependencies. Keep the data store outside Git history.

```sh
export PYTHONPATH=src OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
store=data/derived/gradient-controls-v1
id=460b8fd349d2a9c2f268a30a053bc6f447758f590a19fe07034ae5e058f1510b
.venv/bin/python -m scripts.check_posterior_gradient
.venv/bin/python -m scripts.gradient_study --store "$store" replay "$id"
.venv/bin/python -m scripts.analyze_gradient_study --store "$store" "$id"
```

For independent reconstruction, use producer `1f6b33d` with the recorded
environment and `--store <empty-directory> build` in place of replay.
Use the analyzer at `a1fea37` or the matching hash. Environment and
revision enter the manifest. A different build need not have the same ID.
Do not rerun the one-time archived timing probe to improve its result.
