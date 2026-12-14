# December 14 decision on the training-only integration rule

**Reject the rule.** All 48 synthetic fits passed the precision test. On one
new mixture the selected method still exceeded the allowed variance proxy.
No numerical coverage campaign, player calibration or ranking admission follows.

The [derivation](TRAINING_SELECTION_DESIGN.md) preceded the analytical tests.
The [study](TRAINING_SELECTION_STUDY.md) and [policy](../config/training-selection-v1.json)
preceded evaluation. Producer `0876a74e14619e66d010080d516fb856b205ac1b`
chose between the original physical estimator P and the protected half blend
B. Both fits and pilots count. B had to improve the training estimate under
each of three priors. Each fit then used separate draws for the held-out
variance comparison and for the selected method's full integration.

## Decisions on all six cases

Each row includes all eight fits. The proxy is the pooled sum of stratified
variance estimates over 99 quantities, divided by the corresponding sum for P.
The worst coordinate uses the pooled ratio for that coordinate. Coverage counts
fits where the simultaneous intervals included all 75 known values.

| Case | B choices | Selected / P | Worst coordinate | Covered | Decision |
| --- | ---: | ---: | ---: | ---: | --- |
| 20 curve | 8 | 0.273504 | 0.500355 | 8 | Pass |
| 25 mixture | 0 | 1.000000 | 1.000000 | 8 | Pass |
| 26 correlated curve | 8 | 0.287812 | 0.600959 | 7 | Pass |
| 27 displaced mixture | 0 | 1.000000 | 1.000000 | 8 | Pass |
| 28 new curve | 8 | 0.346773 | 0.659467 | 7 | Pass |
| 29 new mixture | 1 | **1.010270** | 1.092361 | 7 | Fail |

The first four cases were regression examples. Only 28 and 29 were new
geometries. All curves cleared 0.5. All coordinate ratios cleared 1.1.
The mixture limit was 1.0. Choosing P on every fit of 25 and 27 gives equality
by construction because both columns use the same P draws. Always using B
would have produced ratios 1.182013, 1.136611 and 1.146050 on 25, 27 and 29.
These unused comparisons cannot change the training decision.

## What failed and what passed

Only case 29, trial 6 chose the higher held-out total. Training B/P ratios
were 0.9710, 0.9883 and 0.9913. On independent draws they reversed to 1.1022,
1.0711 and 1.0881. P fell from 13.5650 to 12.2881 while B moved from 13.3591
to 13.3387. P's second reference Gaussian (slot 7, zero-based) fell from
2.1198 to 0.7645. This one change exceeds the net fall in P, with the other
slots partly offsetting it. The reversal persists when excluding deliberately
wrong probes from this diagnostic. P and B go from 5.3837 and 5.3414 to
4.5115 and 4.9909. These are sample comparisons. They cannot identify the
population ordering or isolate a cause.

Each fit used 64 independent randomized replicates. All 48 simultaneous sets
met the precision limits on the 72 means and endpoints, within 0.01 SD and
0.001 CDF respectively. Maximum tolerance use was 0.877751. All 48 deliberately
misplaced endpoint families failed as required. Independent reversed convolution
differed by at most 1.40e-13. Recomputing the intervals from component means
found no precision failure to decompose. Variance shares on failures are
undefined.

**Precision and coverage answer different questions.** A narrow interval
can fit inside the permitted error band while missing the exact answer.
That happened in three fits, at zero-based case/trial/coordinate 26/3/65,
28/6/33 and 29/6/47. The last fit used only 0.246 of its error budget.
The 45/48 simultaneous coverage count is descriptive. The proxy estimates
variance under independent sampling and can behave differently from the error
of the randomized nets. Neither the coverage count nor the proxy certifies
player uncertainty.

## Separate analytical follow-up

After closing the screen we [specified](PAIRED_LOSS_IDENTITY.md) finite checks
for two independent training nets, sharing points across methods within each
net. Enumeration recovers a known variance sum of 1.75 where a single centered
net averages 1.5. Sharing reduces the variance of the loss difference from
3.1875 to 1.6875 for aligned responses and increases it from 0.375 to 0.5
for the counterexample. The sign of the covariance matters. Tests also check
signed density conversion before controls and reject mismatched shared laws.
Two nets of 128 points in nine distinct strata would retain 2,304 training
calls. This is a cost identity. No fitted paired selector has been validated.

Next verify the shared-point calculation against direct densities and fitted
controls on independent analytical targets. Check measured work and covariance
before freezing a new comparison. Keep the six inspected cases out of tuning.
Retain numerical coverage, archived transfer, 192-fit player calibration and
observational admission as separate requirements.

## Reproduction

The [compact audit](audits/2026-12-14-training-selection.json) records hashes,
charges, all denominators and the reversal. The build charged 9,384,786 calls
with maxima of 156,697 standalone and 195,865 including diagnostics and checks.
The study loop took 383.18 seconds and read-only replay 403.95 seconds, excluding
fixture setup. Exact replay reproduced 48 objects and the manifest, 290,134,673
bytes total. It added no independent evidence. The local store is ignored by Git.

Use the matching producer environment and retained store for replay. With a
fresh empty store the original build command is `python -m scripts.training_selection_study --store "$store" build`
at the pinned producer revision. The analysis command requires the later
diagnostic code in this PR. Do not overwrite evidence or count a rebuild as a
new trial.

```sh
export PYTHONPATH=src OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1
store=data/derived/training-selection-v1
id=587051ef9500f6f4621fc58b077d740d380e85863ec174e1a326a787b275adb9
.venv/bin/python -m scripts.training_selection_study --store "$store" replay "$id"
.venv/bin/python -m scripts.analyze_training_selection --store "$store" "$id"
```
