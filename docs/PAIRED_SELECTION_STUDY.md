# Two-net selection study frozen December 15

The [fitted checks](PAIRED_FITTED_CHECKS.md) at 34f5981 passed. Across two
fixed fits the maximum residual difference was 1.64e-11 and the largest
weighted coordinate difference was 8.22e-15. For each fit the shared method
used 36,864 calls for 16 pairs, exactly 2,304 per pair. Direct evaluation
used 73,728. Conditional comparison variance changed from 138.943 to 107.630
and 0.37930 to 0.24477 versus the sum of marginal variances. This does not
establish a general gain. The original finite counterexample still applies.

## One prospective change

Keep both fitted representations, allocations, original training reference,
target functions, tolerances and physical correction from the
[previous study](TRAINING_SELECTION_STUDY.md). Replace the single training
net variance with the [paired identity](PAIRED_LOSS_IDENTITY.md). Include all
99 coordinates. For each prior require strictly smaller training loss for
the blend. Use physical on ties or disagreement. Invalid inputs fail. There
is no threshold search, extra pilot or outcome-based routing.

Use [this policy](../config/paired-selection-v1.json) once. Cases 20, 25–29
are mandatory regression checks with new draws. Only 32 (correlated curve)
and 33 (imbalanced displaced mixture) are fresh. Neither fitted-check case
enters. Freeze eight trials for each case, 64 in all, with no new NFL inputs.
Both new geometries vary correlations and displacement directions within
the same four-dimensional analytical family. The three prior blocks differ
from positional benchmarks. The chooser never receives a geometry label
as a decision feature.

## Independence, verification and work

Use seed 2026121502. The pinned protected producer fits on [seed,1,case,trial,
90..96]. It also computes independent 1,024-node per-component diagnostics
under 97/98. Isolate these as holdout data. The decision function receives
only restored fitted models, the training reference, allocation counts,
the response function and its own draw settings. Holdout diagnostics can be
computed first because neither the models nor the selector use them. Test by
changing the holdout while leaving the selection and integral draw unchanged.

Draw two training nets at [seed,4,case,trial,net,slot]. Share seven distinct
physical batches and evaluate two mapped batches per net. The same reference
Gaussian occurs twice. Keep both mass and allocation terms. Retain training
losses for each slot, node hashes, counts and both held-out comparisons. Use
a third domain [seed,3,case,trial,0 or 1] for 64 randomized replicates of
the selected coarse estimate (2,048 nodes) and the independent physical
correction (32 points, both functions). No sharing of evaluation slots.

Reconstruct both training loss and held-out diagnostics. Charge both fits,
pilots and all 2,304 selection responses. Standalone limit 160,000 calls,
plus 18,432 held-out evaluations and 20,736 verification calls under the
200,000 total limit. Retain the 300-second per-trial and 5,400-second loop
limits, 512 MB evidence limit and 1 GB free reserve. Record all failures
and unattempted identities. Do not retry. Read-only replay must reconstruct
the complete inventory including stops. It cannot add evidence.

## All required decisions

Require all constructions and reversed convolution checks (1e-8), all
cost limits, pooled selected/physical variance proxy at most 0.5 per curve
and 1.0 per mixture, every coordinate at most 1.1 with positive-over-zero
failure, at least 90% full precision in each case (8/8), and rejection of
every deliberately misplaced endpoint family. Retain the simultaneous
Fieller limits of 0.01 SD and 0.001 CDF. Count simultaneous known-answer
coverage descriptively. Even success supports only a separate powered
validation design. No coverage certificate, transfer or scoring admission.

Report all ties by construction and reversals on the independent holdout.
Separate the held-out loss of always using the blend from that of the actual
decision and the smaller loss available only in hindsight. For any reversal
report the three training and holdout prior ratios, and the largest change
in weighted component loss. Reconstruct precision and coverage from raw
component means. For failed precision separate point errors, interval
allowances and signed coarse/correction/covariance terms. On failure close
the rule without conditioning on a favorable subset. Do not interpret proxy
loss as measured randomized integration error or attribution accuracy.
