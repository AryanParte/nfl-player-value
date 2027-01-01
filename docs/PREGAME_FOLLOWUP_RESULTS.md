# A listed QB can have no linked dropbacks

**December 28 interim decision.** Keep the original pregame first
unit and both usage comparisons. Do not infer playing time from a
chart or select the primary benchmark by looking at later usage.
Nine of the ten [locked games](PREGAME_LOCK_RESULTS.md) met the
completion checks as of 14:03:56.989065 UTC. NYG–DET was still
upcoming. This is a check on data and benchmark weights. No points,
qualification, position admission or season standings follow.

## Confirmation

The [protocol](PREGAME_FOLLOWUP_DESIGN.md) was committed before the
new captures. The original schedule, chart and local lock reproduced
the December 27 digest. The new schedule contains the complete regular
season. No locked matchup, date or scheduled kickoff changed and no
extra game appeared on the two dates. Nine had matching terminal
markers, valid clocks and schedule scores with both feeds retrieved
after scheduled kickoff. This establishes evidence by retrieval,
not the actual kickoff or final whistle. Only these nine games enter
the event checks. Score fields serve only to reconcile completion.

| Role | Same membership | Changed | Unresolved incl. future |
| --- | ---: | ---: | ---: |
| QB | 18 | 0 | 2 |
| CB | 18 | 0 | 2 |
| EDGE | 18 | 0 | 2 |
| LB | 18 | 0 | 2 |
| S | 18 | 0 | 2 |
| IDL | 16 | 1 | 3 |

The [checkpoint](audits/2026-12-28-pregame-followup.json) compares
the locked listing with the latest embedded pregame chart in the
later file. The two IDL identity failure flags refer to the same
Pittsburgh side. Its original nose tackle's ESPN ID had no exact
link in the season roster. We retained the unresolved interior
group. The other change is a membership discrepancy between files.
The chart versions share upstream evidence. Their agreement cannot
establish deployment on a particular play.

## Are the listed players linked to dropbacks?

Both versions had direct evidence on 17 of 18 confirmed sides.
There were 650 flagged dropbacks after exclusions, no missing links,
unknown flags or cross-team actor conflicts. The later chart gained
and lost zero linked events relative to the original. The
[follow-up design](QB_WEIGHT_SUPPORT_DESIGN.md) was frozen after
seeing these counts and before breaking them down further.

| Recorded actors | Sides | Linked to listed QB | Linked to other actors |
| --- | ---: | ---: | ---: |
| Listed only | 14 | 535 | 0 |
| Listed and other | 3 | 46 | 38 |
| Other only | 1 | 0 | 31 |
| Total | 18 | 581 | 69 |

A player without a linked dropback could still have played. A
different actor could reflect a rotation, injury or source error.
These data cannot identify the reason. Season roster records
corroborate the same team and QB position for all 18 listed players
and four additional actors. One listed player had zero linked
exposure, leaving 21 positive actors. A roster row cannot establish
an exact stint or that the listed player started.

Pooling events gives 581/650 (89.38%). Averaging each confirmed
side's share gives 87.81%. The former gives more weight to teams
with more dropbacks. For the full 20-side cohort the equal-side
share lies between 79.03% and 89.03% allowing either future side
any share from zero to one. This is a missing-data bound conditional
on today's evidence. It is neither a confidence interval nor a
prediction. Later source revisions can move the observed portion.

## Benchmark sensitivity on the nine confirmed games only

The [weight audit](audits/2026-12-28-qb-weights.json) gives each
listed QB 1/18. The alternative weights are calculated on these games
alone. The similar names do not make them full-season estimates.
Role restriction gives identical results here because the roster
check corroborates every actor.

| Change from first-unit weights | Exact total variation | Weight moved |
| --- | ---: | ---: |
| Equal share for each positive actor | 4/21 | 19.05% |
| Proportional to recorded dropbacks | 57/325 | 17.54% |
| Equal team share, split by dropbacks within team | 41767/342720 | 12.19% |

Giving each team equal weight isolates how its dropbacks were split.
Moving from that diagnostic to pooled volume changes 9/130 (6.92%)
of the weight. Do not add 12.19% and 6.92%. Shifts in opposite
directions can cancel. With equal positive-actor weights, the four
additional QBs carry 4/21 of the mass. The remaining 17 have less
weight each than under the first-unit definition.

These distances quantify the largest possible change in a common
weighted mean as a fraction of the range of fixed rates. A bounded
rate concentrated on the players who gained weight attains that
limit. Equal rates give no change. We used exact fractions and
checked overlap, half the sum of absolute changes and the sum of
positive changes. No range or player rate was fitted. No claim about
the direction of EP, ranking or uncertainty follows.

## Reproduction and next observation

Use the recorded code and the original local raw store, including
the [December 27 evidence](audits/2026-12-27-pregame.json). The
[credited sources](DATA_SOURCES.md) are pinned by receipt. Run
from the repository root.

```sh
export PYTHONPATH=src:tests OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
out=$(mktemp -d)
.venv/bin/python -m scripts.pregame_followup \
  --schedules 77ac2ab595161d777ec9d693d987f7811fbece462ac1bad49ffc61964cc92e5f \
  --pbp 64c89f01ea46a9b579ea489cc2e1228c1e337c8b74738f6ae2c9d0096d031359 \
  --depth-charts 21a808d00f40217e22997bfc53fa7a26f3aa175795de6cb3b216f03351505326 \
  --rosters 1fd8f303de61cae8af9e243395b7af602eca8c6ab3cb8f8a8447704506d95abb > "$out/report.json"
cmp "$out/report.json" docs/audits/2026-12-28-pregame-followup.json
.venv/bin/python -m scripts.qb_weight_support > "$out/weights.json"
cmp "$out/weights.json" docs/audits/2026-12-28-qb-weights.json
```

The weight script rebuilds the first report with the same code
and refuses a digest mismatch. This tests reproduction,
not independence of upstream evidence. At the next run after the last
scheduled kickoff, pass the new observation receipts to
`scripts.pregame_followup` and retain its output separately. Keep
the nine-game diagnostic pinned. Report missing or revised evidence,
without replacing prior files or using usage to revise the lock.
