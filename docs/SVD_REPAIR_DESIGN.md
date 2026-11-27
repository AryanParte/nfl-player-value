# Deterministic SVD failure repair — frozen November 26

This is a separately bounded arithmetic recovery within the coarse-work unit.
The original 1,536 arm-trial study remains unchanged at producer d013d13. Do not
edit its numerical source until both builds and their full semantic comparison
finish. Its failures and global budget decision remain the published result.

## Evidence and hypothesis before repair

Consumed case 6, trial 24 under seed 2026112601 fails during control fitting,
before evaluation. The same finite 2,048-by-152 matrix makes NumPy SVD and SciPy's
GESDD driver fail. SciPy's independent GESVD driver reconstructs it with relative
error 3.94e-15; its smallest singular value is about 4.00e-18. Both density modes
were discovered. This is a linear-algebra convergence failure, not a sample-budget
failure or missing probability mode. Matrix SHA-256:
`729d974b1dbb4a748f5bf97641a0063b7335985fd3efcada4f7428560f7b1139`.
This diagnostic is consumed evidence, not fresh calibration.

Implement a single deterministic GESVD fallback only when the existing SVD raises
`LinAlgError`. Preserve the input matrix, feature scaling, singular-value ridge
formula, controls, model/prior, seed, sample counts and all acceptance thresholds.
No jitter, clipping, favorable retry, seed replacement or regularization change.
Reject nonfinite input/results and verify fallback reconstruction and both
orthogonality identities before using it. A verification bound scaled by matrix
dimension and machine epsilon checks numerical algebra, not statistical precision;
freeze it at 100 * eps * max(matrix.shape) for relative Frobenius reconstruction
and Frobenius orthogonality defects. Record the selected driver and fallback
verification so a repair is not silent. Preserve the old success path numerically.
An exception from the fallback must remain an explicit failed trial.

Implementation policy: the repair is opt-in through
`control_svd_policy=gesdd_then_verified_gesvd_v1`. All existing frozen plans retain
the original primary-only solver and exactly the old successful fit record. An
unknown policy fails explicitly. The consumed repair controls use this one stated
policy override; they are not saved as a rerun of the original plan/report.

## Verification before repaired evaluation

- Independent small rank-deficient and collinear synthetic fixtures with known
  answers; finite inputs, reconstruction, orthogonality, zero-matrix behavior.
- Regularized coefficients versus an independently solved augmented least-squares
  system using pivoted QR, including signed responses. Use the unchanged penalty
  from the leading singular value; no change of fitting objective.
- Forced primary failure exercises the fallback portably. Do not require that
  every BLAS/LAPACK build fail on the same matrix. Reject corrupted fallback
  factors and propagate fallback failure without a second retry.
- Reconstruct the consumed matrix from the existing known target/fit evidence;
  no NFL input and no dependency/service changes. Verify the default success path
  remains numerically identical and expose which driver was actually used.
- Full existing checks and critical code/statistical review before evaluation.

## Bounded diagnostic after the original study

Run only case 6, trial 24 at each of the three already declared work budgets using
the new solver. Reuse the original fitting and evaluation domains and repeat the
three-case diagnostic offline for exact replay. These are consumed-failure
controls, not independent confirmation, favorable-seed retries or a fourth budget.
Retain failed controls and do not install repaired outputs in the original store.
Record target calls, fitting changes, precision and coverage evidence separately.
This can establish that a solver failure is recoverable; it cannot select a
budget, certify numerical coverage, or admit CAVAA. If a driver verification or
another error fails, document it without an additional variant in this unit.

No main-leaderboard scores, prior/interval changes or NFL outcome inspection.
A future method still needs a separately frozen fresh numerical study before the
archived comparison, unfinished player calibration and observational admission.
