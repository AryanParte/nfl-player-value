# Does a QB signal travel to a different offense?

December 31, before counting transfers or fitting. Retrospective
prediction diagnostic only. No decision about model admission,
individual credit, qualification or the sealed Week 10 evaluation.

## Question, cohorts and order

1. Use the [frozen archive](../config/multiseason-inputs-v1.json) for
   the full 2024 and 2025 regular seasons, including the existing 2024
   research-only roster exception. Use the [December 30 receipts](audits/2026-12-30-qb-season-links.json)
   for 2026. Verify source replay and completion before constructing
   outcomes. Require 272 games per training season, coverage of every
   scheduled test game and both offenses in each. Use the original QB
   recovery rules for pass, sack and scramble, actor, preplay context,
   EPA availability and same-week roster role. Preserve all exclusions.
2. Fit **only the preceding full regular season**. Test Weeks 11–16
   the next year. The 2024 → 2025 comparison reuses consumed development
   evidence. The primary 2025 → 2026 window is a newly specified
   predictive comparison on a previously inspected season structure.
   Play evidence and coverage have been inspected. No claim of fresh
   prospective validation. Do not use any 2026 plays for training.
   Project 2026 play rows onto the test game IDs before constructing
   the offensive ledger. No Week 10 EPA or prediction. The corrected
   files postdate the games. These are conditional play predictions
   at observed opportunities, not a forecast of who will play.
3. For each test dropback classify the QB by GSIS ID and destinations
   with positive verified training dropbacks. A mover is seen in
   training but never on this test offense in training. Separately
   report returning team and unseen QB opportunities. A player may
   appear in multiple strata. A move is an observed change between
   samples, not an inferred transaction. No workload or score filter.
   Group all mover plays per QB within each window. Count QB-destination
   pairs, distinct QBs, prior and destination teams, games and the
   distribution of exposure. Report overlap of QBs between windows.
4. Before fitting, commit a reproducible count-only report without
   performance summaries. Refuse invalid inputs or duplicate play IDs.
   Measure dependence by grouping movers connected by any shared
   prior or destination offense, or any common test game, transitively.
   These blocks can still share opponents and training data. Do not
   treat rows or even these blocks as independent NFL draws.
5. To size a potential replication, calculate the first n with at
   least 80% power for a one-sided exact 5% binomial sign test against
   half, assuming a large three-in-four independent win probability.
   Report the critical count and the power at the observed number
   of blocks. This optimistic planning check makes no p-value claim.
   A smaller count means insufficient replication even on this simple
   planning scale. Do not add years or redefine units after inspection.
   If fewer than two mover QBs or two destination teams are present,
   withhold the mover comparison in that window. Otherwise run the
   descriptive pilot even when independent replication falls short.
   No inferential pass at any size.

## Locked alternatives and loss

Use the existing REML implementation in `nfl_value.qb_math` and
the optimizer settings of [QB recovery](../config/qb-recovery-v1.json).
No tuning, selecting or averaging between these arms.

* Control uses preplay context, offense, defense and game terms (`team`).
* Candidate adds the QB identity term (`joint`). Hold the prior-year
  coefficients fixed. Unseen test games and absent QB effects contribute
  their zero prior means. Fail on unknown teams. Keep boundary solutions
  visible and stop on fitting or reconciliation failures.
* Ablation subtracts just the fitted QB term from the joint prediction
  without refitting. It isolates use of the transported signal. It
  cannot undo the influence of fitting QBs on other coefficients.

Primary loss is within-QB mean squared play error averaged equally
over mover QBs. Compare candidate minus control and candidate minus
ablation. Lower is better. For interpretation also report the square
root of this mean in EP per dropback, pooled play RMSE, and counts
of lower, tied and higher individual MSE. Keep cohorts separate.
Report ranges of the primary differences after deleting each QB,
destination, game and dependence block separately. Recompute within-QB
weights after each deletion. An empty remainder is unavailable. Check
the paired MSE difference by the expansion d² − 2d(y − control)
where d is the prediction change. Verify that each joint prediction
without the QB term equals the remaining components. Require numerical
agreement within 1e−9 absolute. Confirm direct predictions and losses
on synthetic known answers and reproduce both reports byte for byte
in the same single-thread environment before interpretation.

Call a descriptive gain stable only when **both** primary differences
are negative and stay strictly negative under every deletion, with
no empty remainder. Otherwise report the failure, identify dependence
on high-volume cases, and check whether differences are attributable
to re-estimated team/context terms. Do not use a secondary loss or
the 2025 exercise to overrule 2026. Even a stable result concerns
prediction with prior-season terms. Team change, QB selection,
scheme, teammates and performance can all be related. No causal
interpretation, validation of CAVAA calibration or leaderboard change.
