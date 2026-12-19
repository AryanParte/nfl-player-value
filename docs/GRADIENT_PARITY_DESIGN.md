# December 19 — exact execution comparison before confirmation

The [four-fit screen](INDEPENDENT_TRAINING_RESULTS.md) met the synthetic
precision and proxy gates but missed three joint intervals. This check
measures implementation parity and resource cost only. Freeze the following
before testing. No confirmation draws, player data or score decisions here.

## Fixed method

Use [four independent software fixtures](../config/gradient-parity-v1.json)
100–103, trial zero, seed 2026121901. Neither their outcomes nor their
shapes count toward coverage. Run the December 18 diagnostic implementation
at main `a9731a0` and a candidate-only calculation on each fixture,
alternating which runs first (original first on even IDs). Run serially
with single-threaded BLAS. Use the same reversed-truth check ≤1e−8,
proposal, protection, pilot, anchor and four full training draws.
Keep entropy purposes 1–7 and 9–10. Purpose 8 is reserved. No new seeds
after errors or retries for better timings.

Drop only the independent proxy/response comparison, the pilot anchor's
integration predictions and the four physical comparison predictions.
Those were diagnostics of the development screen and do not enter the
confirmed estimator. Keep the exact SVD policy, all fitted bases,
allocation, 64 independent scrambles, eight strata and 99 quantities
including all three masses and 24 negative controls. For every full
training draw compute the residual in its own basis. Reduce component
means before averaging the four draws, then weight components and add
the independent correction before forming ratios. Keep the original
matrix arithmetic. Do not average coefficients or normalized answers.

## Decision and failure handling

* Require every construction complete. Require byte equality of proposal
  diagnostics, support margin, training identities, pilot and allocation,
  per-fit component array digest, averaged component means, correction,
  and complete simultaneous and marginal assessment. Reconstruct all
  decisions from saved arrays, including direct truth inversion.
* Every target charge must match except for exactly 8,192 holdout plus
  8,192 verification calls per diagnostic run. Keep the 160,000 candidate
  and 200,000 comparison limits, 300 seconds per trial, 5,400 seconds
  for the comparison, 512 MB of evidence and 1 GB free reserve.
* Persist both lossless records using the same compression. Time both
  solvers including encoding, separately from truth setup, inspection
  and disk writes. Require less total candidate storage and no higher
  aggregate elapsed solver time to recommend this execution path.
  Report adverse individual comparisons. Measure offline candidate
  replay with up to four workers and one BLAS thread each. Require
  identical evidence bytes for each candidate and an unchanged inventory.
  No speedup claim outside these fixtures.
* Keep failed and unattempted identities. Stop before confirmation on
  any mismatch. Investigate implementation defects with separate tests.
  No gate changes or replacing the original arrays with recomputed
  estimates to conceal a discrepancy. Exact replay adds no trials.

After a pass, use observed size and timing to set a bounded run policy
and freeze the [powered design](INDEPENDENT_POWER_PLAN.md) separately.
The study needs 7,168 new trials. A development comparison cannot
certify coverage, archived transfer, QB calibration or rankings.
