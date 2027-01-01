# Does a quarterback signal travel?

**December 31 decision.** There is no stable gain in predicting dropback
EPA after a change of team. Keep the player scoring gate closed.
Two different movers, with one and two test dropbacks, each reverse
one comparison when removed. All their plays stay in the study.

## What was tested

The [design](QB_MOVER_DESIGN.md) at `f42af2a` preceded counting moves.
The [counts](audits/2026-12-31-qb-mover-counts.json) at `e41359c`
preceded fitting. We held the previous season's fitted coefficients
fixed and predicted Weeks 11–16 of the following season. Both fits used
the same preplay context, offense, defense and game structure. The
joint fit also learned one term per QB. For the third comparison we
subtracted just that term from each joint forecast. No refit occurred.

| Test window | Prior regular games / dropbacks | Test games / dropbacks | Movers / dropbacks | New teams | Shared groups |
| --- | ---: | ---: | ---: | ---: | --- |
| 2025 development | 272 / 20,072 | 91 / 6,559 | 16 / 1,226 | 14 | 2 and 14 QBs |
| 2026 primary | 272 / 19,708 | 90 / 6,441 | 13 / 1,172 | 12 | 13 QBs together |

A mover had a verified prior dropback but none for that test offense
in training. Seven movers appear in both windows. Shared prior teams,
destination teams or test games connect movers transitively. Even
under an optimistic assumption of independent trials, detecting a
three-in-four win probability against half with 80% power at one-sided
5% takes at least 23 units and 16 wins at that size. With one or two
groups the exact test cannot reject even with all wins. There is no
independent replication claim or pooling.

All scheduled team-games were represented. The 2026 test also contained
4,567 returning and 702 previously unseen QB plays, reported separately.
Thirteen other dropbacks failed the QB role requirement. Full exclusions
are in the counts. New games and unseen QB identities use zero prior
means for prediction only. No unknown teams, failed optimizer starts or
boundary solutions occurred. Weekly identity and opportunities were
observed after the games. The 2025 comparison was already consumed and
2026 participation had been examined. This is a retrospective conditional
prediction check. The sealed 2026 Week 10 evaluation remains unused.

## What changed the forecast

The [prediction report](audits/2026-12-31-qb-mover-prediction.json)
averages squared errors within each mover first. Primary differences
are joint minus comparator in squared expected points. Negative means
less error. RMSE is in expected points per dropback.

| 2026 mover metric | Team | Joint | Joint with QB term removed |
| --- | ---: | ---: | ---: |
| Equal-QB MSE | 1.586519 | 1.578977 | 1.582823 |
| Root of equal-QB MSE | 1.259571 | 1.256573 | 1.258103 |
| Play-pooled RMSE | 1.285003 | 1.286108 | 1.284540 |

Joint improved on team for 5 of 13 movers and on its own ablation
for 6 of 13, without ties. The equal-QB MSE change of −0.007542
versus team consists of −0.003695 from the other re-estimated terms
and −0.003847 from using the transported QB term. The latter equals
the mean squared QB shift (0.001093) minus twice its mean product
with the ablated residual (0.004940). This decomposition depends on
the fitted model. It cannot separate real teammate and player credit.

In 2025 the joint change versus team was −0.009667. The remaining
terms alone gave −0.009719. Adding back the QB term made error
slightly worse (+0.000052). Its squared shift (0.000646) exceeded
the alignment term (0.000594). A better joint fit versus team alone
would have given a misleading impression of QB portability.

## Why the 2026 gain fails

The [follow-up design](QB_MOVER_INFLUENCE_DESIGN.md) at `87b8610`
followed the aggregate failure and preceded locating its sources.
An [independent loss calculation](audits/2026-12-31-qb-mover-influence.json)
using per-play weights reproduced both comparisons and every deletion
range from the same predictions within 1e−9.

| Test observations omitted | Joint minus team | Joint minus ablation |
| --- | ---: | ---: |
| None | −0.007542 | −0.003847 |
| Highest-volume mover, 241 plays | −0.008308 | −0.004180 |
| One mover with a single play | +0.008014 | −0.002645 |
| A different mover with two plays | −0.000642 | +0.002505 |

Each comparator reverses under one of 13 QB deletions, one of 12
destination deletions and one of 37 game deletions. The two sets
of responsible deletions are disjoint within every axis. The game
deletions remove 36 and two plays respectively. Removing the only
shared group leaves nothing to evaluate. Both signs also reverse
under play weighting (+0.002841 and +0.004031 MSE). Neither
comparator meets the frozen rule.

Each QB carries 1/13 of the primary mean. The two pivotal cases
have 2/13 of that weight but only 3/1,172 of the plays. The common
intersection across both comparisons is empty. As a descriptive
check using the saved deletions, a mover's paired mean is 13 times
the overall difference minus 12 times the difference without him.
Multiplying by the weight change (1/13 − plays/1,172) and summing
those two cases gives −0.021568 versus team and −0.007411 versus
ablation. The other eleven contribute +0.011186 and −0.000466 to
the equal-minus-pooled gaps. This explains the weighting sensitivity
without proposing an exposure filter or selecting a new loss.

## Implications and replay

A QB can move because of injury, opportunity, scheme or prior performance.
The team's offense and opponents may also change. This test cannot
determine causal value, validate uncertainty or certify a cumulative
first-unit contrast. Keep all completed games, signed totals, both
benchmark sensitivities and separate qualification rules unchanged.
Next freeze a known-answer simulation on the observed exposure structure
with new synthetic outcomes under team-only and portable QB effects.
Measure false credit and recovery of cumulative contrasts before seeking
additional independent seasons. Do not tune on these comparisons.

Use the [pinned source stores](DATA_SOURCES.md) with the historical
offensive ledgers and archived raw receipts. The 2024 weekly roster
exception remains research-only. Python 3.13.2, NumPy 2.2.6 and
SciPy 1.15.3 were used. Each report reproduced byte for byte on the
original machine. Different numerical libraries may change fit hashes.
The scripts deny network access and print aggregate JSON only.

```sh
export PYTHONPATH=src:tests OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
out=$(mktemp -d)
.venv/bin/python -m scripts.qb_mover_data > "$out/counts.json"
.venv/bin/python -m scripts.qb_mover_study > "$out/prediction.json"
.venv/bin/python -m scripts.qb_mover_influence > "$out/influence.json"
for report in counts prediction influence
do
    cmp "$out/$report.json" "docs/audits/2026-12-31-qb-mover-$report.json" || exit 1
done
.venv/bin/python -m unittest test_qb_mover_cohort test_qb_mover_study
```
