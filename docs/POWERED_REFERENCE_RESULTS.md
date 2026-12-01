# Powered known-answer validation — November 30, 2026

## Current decision

All 13,824 requested constructions complete and all 18 cases pass the frozen
known-answer gates. 13,791 trials meet precision; all 33 precision failures remain
in the requested denominators. Every trial rejects the deliberately incorrect
endpoints. Both complete semantic traversals and failure analyses pass and match
byte for byte. **Exact read-only reconstruction passes for all 216 objects plus
the manifest.** This completes the frozen numerical study, not scoring admission.

The decision is `known_answer_validation_passed=true`, not numerical certification
on arbitrary NFL posteriors or a CAVAA admission. `numerical_certified`,
`ranking_ready` and `nfl_data_used` remain false. No archived NFL comparison,
player calibration, current-season scoring refresh or sealed evaluation is run by
this study. The legacy archive command intentionally rejects this new report.

The [design](POWERED_REFERENCE_DESIGN.md) was committed at `26bed77` before the
clean producer `c221224e48deb71a8fe780c816c8ca0a575f1131` and all fresh draws.
Its config SHA-256 is
`1c2aee6408df522cd0dbc44c6c813c8032b57941f730719f8f85195f00fca04c`.
One unchanged candidate uses 2,048 coarse points, 64 scrambles, 32 paired correction
points and 2,048 independent training points. All 18 geometries were already
consumed; fresh independent randomizations do not turn them into new football
validation data. No estimator, prior, interval, tolerance, gate or seed was changed
after the results were seen. Earlier rejected studies remain rejected.

## Complete case results

Each case has 768 independent constructions. The twelve batches of 64 are execution
units, not extra samples. Every confidence construction completes; no failed or
unattempted construction is omitted. “Precise” means discrepancy plus numerical
allowance satisfies the unchanged .01 posterior-SD mean and .001 endpoint-CDF
limits. These are numerical quantities, not player expected-point uncertainty.

| Case | Precise | Simultaneously covered | One-sided 95% lower coverage bound | Lowest marginal coverage | Verified SVD recoveries | Frozen decision |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| 0 | 768/768 | 729/768 | 0.9342 | 721/768 | 0 | Pass |
| 1 | 768/768 | 736/768 | 0.9444 | 730/768 | 0 | Pass |
| 2 | 768/768 | 721/768 | 0.9226 | 724/768 | 1 | Pass |
| 3 | 768/768 | 726/768 | 0.9298 | 721/768 | 0 | Pass |
| 4 | 768/768 | 730/768 | 0.9356 | 717/768 | 0 | Pass |
| 5 | 768/768 | 735/768 | 0.9430 | 718/768 | 0 | Pass |
| 6 | 768/768 | 735/768 | 0.9430 | 723/768 | 5 | Pass |
| 7 | 759/768 | 723/768 | 0.9255 | 718/768 | 0 | Pass |
| 8 | 755/768 | 718/768 | 0.9183 | 716/768 | 0 | Pass |
| 9 | 768/768 | 735/768 | 0.9430 | 723/768 | 0 | Pass |
| 10 | 768/768 | 731/768 | 0.9371 | 718/768 | 1 | Pass |
| 11 | 768/768 | 727/768 | 0.9313 | 725/768 | 4 | Pass |
| 12 | 765/768 | 728/768 | 0.9327 | 721/768 | 0 | Pass |
| 13 | 768/768 | 734/768 | 0.9415 | 727/768 | 0 | Pass |
| 14 | 763/768 | 726/768 | 0.9298 | 717/768 | 0 | Pass |
| 15 | 765/768 | 729/768 | 0.9342 | 718/768 | 0 | Pass |
| 16 | 768/768 | 729/768 | 0.9342 | 714/768 | 0 | Pass |
| 17 | 768/768 | 731/768 | 0.9371 | 728/768 | 14 | Pass |

The lowest simultaneous coverage is 718/768 (93.49%, case 8), with a one-sided
exact lower bound of 91.83%, above the existing .90 floor. The lowest marginal
coverage is 714/768 (92.97%, case 16, first upper-endpoint CDF), with pointwise exact
95% interval 90.93%–94.67%. That interval is pointwise and selected as the minimum;
it is not a simultaneous guarantee. Its unadjusted lower-tail p-value is .008437,
above the frozen .01/126 threshold. Do not hide this nominal shortfall or interpret
nonrejection as proof of .95 coverage everywhere.

The existing simultaneous and marginal test families each use alpha .01, with
combined union bound .02. The positive .90 floor is a finite-sample prerequisite,
not a redefinition of nominal .95. At 768 trials, the frozen tests have informative
power against true .90 coverage; they still cannot certify arbitrary distributions.
No inference pools trials across geometries. All attempts complete within their
budgets, so the time-censoring caveat does not apply to this realized study.

## Failure analysis and decision limits

All 33 precision failures are retained with identities and bounds:

- **25 remote-mixture failures:** cases 7 (9), 8 (13) and 15 (3), all among fits
  discovering only one mode. Across those cases there are 34 one-mode fits;
  nine meet precision and 25 do not. This is a descriptive mechanism, not a
  selectable cohort. Sixteen of these precision failures also miss simultaneous
  coverage. Case 7 reaches a mean error of .3516 posterior SD and an endpoint-CDF
  error of .1333. A narrow result from a missed mode is not reliable merely because
  other randomizations work.
- **Eight curved-target failures:** cases 12 (3) and 14 (5). Their point discrepancy
  and error allowance separately stay below .001, but their sum exceeds the fixed
  endpoint tolerance. Three also miss simultaneous coverage; five cover the answer
  but are insufficiently precise. No tolerance is rounded or enlarged to pass them.

There are 25 fresh primary SVD convergence failures; the explicit secondary driver
recovers all of them with the recorded reconstruction and orthogonality checks.
All 25 recovered trials meet precision. One (case 17, batch 1, local trial 8) misses
simultaneous coverage. Successful linear algebra and confidence-region coverage
are different claims; a fallback is not a guarantee that every interval covers.
None of the 33 precision failures uses the fallback.

The control estimator is not uniformly better than the matched plain estimator.
In case 8, adjusted/plain RMSE ratios are 1.04285 for mass, 1.02972 and 1.03890 for
the two means, and 1.00145 for the first lower-endpoint CDF. All other reported
coordinate/case RMSE ratios are at most one. The procedure is not switched by case
or after inspecting these unfavorable comparisons. All raw errors, precision
margins, wrong-endpoint results and descriptive mode/solver groups are retained.

The failure analysis finds residual finite-work and mode-discovery limitations,
not a new demonstrated arithmetic defect requiring a repair. The unchanged
procedure passes its bounded known-answer decision. That supports the next
separately frozen archived comparison, not another favorable-seed
search and not automatic player calibration or admission.

## Evidence, cost and reproduction

The report is
`e89459aebe613cd1e803a41ba3a7d737d30160a89968d14fb6d18a8d2570b5ed`;
the numerical-source SHA-256 is
`8bd95cbcb8ac051949d84dc7d28a20234bfaca1522a8a66b8ee668b27bc57b7e`.
Primary evidence contains 216 immutable objects plus the manifest, totaling
15,216,674,680 bytes. The largest object is 70,791,590 bytes, below the unchanged
128 MiB bound. No older research store is deleted. These research stores remain
local; the separately deployed Explorer release does not retain them.

The primary build records 2,062,524,532 counted target calls and 32,427.775 aggregate
trial-loop seconds (9.008 worker-hours). Preparation, semantic checking and storage
are additional; four workers run concurrently. The largest batch loop is 173.813
seconds, below its 1,800-second cap. These are measured work quantities, not a
promise about wall time under shared load. Replay uses a read-only comparison
store to avoid a second physical copy and is not another independent sample.
It completes at `2026-12-01T03:33:18.831850Z` (November 30 Eastern), with the same
report ID and exact complete object set. Replay records 31,250.517 aggregate
trial-loop seconds (8.681 worker-hours), with a 171.739-second maximum batch loop.
No saved object is filled, replaced or repaired. These two executions still
represent 13,824 independent validation trials, not twice that number.

The [committed audit](audits/2026-11-30-powered-reference.json) retains the complete
manifest, case decisions, every precision failure/SVD recovery, all error and
coverage summaries, and measured work. Joint-miss identities remain in the full
analysis/raw evidence, rather than duplicating that long list in Git.
The complete primary semantic analysis has SHA-256
`af45f556548b3e78bc2b2488232b7dc4abc60b82c0b3c250c8a353d25c2773f6`.
Its global decision is checked only after exhausting all 216 batches. Verification
compares fitting evidence, raw records, source/environment, complete indices and
all declared summaries. Partial traversals cannot establish the global decision.
The post-replay analysis completes at `2026-12-01T03:51:15.580435Z`; its entire
458,660 bytes match the primary analysis and the hash above. The numerical source
hash also remains unchanged. These are two full semantic traversals, additional
to validation during each batch's construction, not new calibration samples.

Use the recorded producer revision and environment under the common-Git lease.
Keep all required parent stores and the exact numerical source. The build command
refuses a nonempty destination; do not overwrite the saved evidence. To verify or
reconstruct this saved report offline:

```sh
PYTHONPATH=src OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1 \
.venv/bin/python -m nfl_value.powered_reference_cli \
  --store data/derived/powered-reference-validation \
  verify e89459aebe613cd1e803a41ba3a7d737d30160a89968d14fb6d18a8d2570b5ed

PYTHONPATH=src OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1 \
.venv/bin/python -m nfl_value.powered_reference_cli \
  --store data/derived/powered-reference-validation \
  replay e89459aebe613cd1e803a41ba3a7d737d30160a89968d14fb6d18a8d2570b5ed
```

Exact replay must compare every reconstructed byte and the complete object set;
it must not fill, repair or overwrite missing/corrupt evidence. Python networking
is disabled during numerical build, replay and analysis. Reproduction is tied to
the saved producer/environment, not a cross-platform bitwise promise.

## Product continuation

Freeze a source-bound consumer and run the archived reference comparison on the
existing targets, preserving all contrasts, prior
variants and benchmark covariance. The seven-coordinate controls are not a
substitute for checking the larger archived functional family. Do not reuse their
smaller simultaneous critical value in the NFL calculation. Then complete the
unfinished 192-fit player calibration and observational admission review; retain
negative results and never tune the player prior on already inspected tests.

The first-unit benchmark, equal-player/opportunity-weighted sensitivities,
negative season values, cumulative 2026 accounting, qualification independence and
nonduplicated allocation remain unchanged. The model archive still ends November 7.
The [live Defense Explorer](https://aryanparte.github.io/nfl-player-value/) is a
separate completed product milestone; all 17 modules remain unadmitted. Operational
capture reads current NFL evidence without using it to tune the numerical study
or evaluate the sealed scoring holdout. Neither numerical validation nor an
Explorer deployment completes the original MVP-ranking objective.
