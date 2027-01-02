# Can the pregame line separate QB and team value?

**January 2 decision.** Keep the listed five as a chart description.
The historical comparison rules out treating that group as the
players on every snap. Even perfect participation regressors would
leave the QB and offense ambiguity in the unrestricted additive model.
Withhold individual CAVAA. No eligibility or benchmark change.

This study follows the [paired experiment](QB_CREDIT_RECOVERY_RESULTS.md).
Both the [measurement design](QB_LINE_DESIGN.md) at `2d7ac03` and
[comparison design](QB_LINE_RANK_DESIGN.md) at `5c7955a` precede
their results. These are structural diagnostics on existing evidence.
They do not fit NFL outcomes or consume the reserved Week 10 evaluation.

## Does the same quarterback see different names on the chart?

The December 29–30 replay spans all 240 games through Week 16.
The original 17,545 dropback flags include 17,516 linked QB plays,
28 by non-QBs and one unresolved play. Counts use one row per QB,
team and game with positive workload. Different QBs in one game
share the same chart and keep their own workloads. The complete
benchmark and season design hashes match the January 1 study.

| Evidence | Team-games with five | Linked plays covered | QBs with multiple sets on one team | QBs retaining variation after any one game deletion | Covered plays in those robust groups |
| --- | ---: | ---: | ---: | ---: | ---: |
| Reconstructed, with weekly identity check | 480 | 17,516 | 53 | 36 | 12,648 |
| Archived before kickoff | 78 | 2,764 | 18 | 5 | 450 |
| Archived before kickoff, later identity check | 77 | 2,735 | 18 | 4 | 354 |

The reconstructed charts had 149 personnel changes and 315 unchanged
lines over 464 successive comparisons within QB and team. Exactly one
slot changed 100 times, two changed 40 times and three changed nine
times. All 2,400 matching weekly positions read `OL`. The slot names
come entirely from the chart.

In the ten pinned captures, 186 team-games had no earlier receipt and
216 had a stale chart. Nine of 78 complete earlier charts differed in
personnel from the later reconstruction. One earlier chart also lacked
a weekly identity match. The missingness describes this archive only.
It does not establish what the provider might have offered at kickoff.
With the timely charts, every successive QB/team comparison touches
an unknown line. The multiple-set counts above can span gaps. They
cannot date the actual change. Unknown assignments carry no imputed
performance or zero credit.

## Did those five actually appear together?

On the pinned 2025 training split, all five names appeared among the
eleven recorded offensive players on 8,628 of 15,803 matched plays.
Another 7,045 had fewer than five and 130 lacked a complete chart.
Of 262 team-games, 87 always matched, 89 sometimes matched, 84 never
matched and two lacked a usable line. These are clustered measurements.
A disagreement cannot identify whether a substitution, an injury, a
different package or a source error caused it.

Among 9,946 named QB events, 5,412 matched all five. Removing the 47
disputed QB links left the same 5,412 matches among 9,899 events.
The disagreement survives that check. Even all five names on the field
would leave assignments and blocking quality unknown. This training
sample does not establish a 2026 mismatch rate.

Participation comparison adapted from **FTN Data via nflverse** under
[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).
The historical aggregate comparison here carries the same terms.
Source data and the full table stay local. The 2026 inputs use nflverse
contributors and Lee Sharpe (nfldata) via nflverse. See
[provenance](DATA_SOURCES.md) and the [receipt](audits/2027-01-02-qb-line.json).

## What can the comparisons distinguish?

Assume the listed players were on the field, each contributes a
constant additive rate, and all remaining offsets are known. Compare
only within the same QB and offense. Then allow each opposing defense
its own unknown level. The following counts use the weekly identity
screen in both arms.

| Chart | Listed players | Distinct one-for-one swaps | Extra dimensions, known / unknown opponent | Identifiable line pairs, known / unknown opponent | All line pairs |
| --- | ---: | ---: | ---: | ---: | ---: |
| Reconstructed | 238 | 104 | 88 / 88 | 146 / 146 | 28,203 |
| Captured before kickoff | 190 | 15 | 20 / 5 | 15 / 0 | 17,955 |

The swaps compare any two supported games for the pairing. They can
include gaps. Suppose a guard changes at the same time as the opposing
defense. Their effects can offset each other until another game helps
separate them. The timely panel retains five dimensions associated
with groups of players after allowing for opponent, yet **no individual
line difference** is isolated in this within-pair design. The larger
panel admits some comparisons under the assumptions above. Neither
count measures precision or validates a protection adjustment.

The calculation eliminates exact rational rows. Two line coefficients
have an estimable difference when their unit vectors have the same
remainder after reduction by this row space. We separately checked
nuisance and total ranks by singular value decomposition, verified
the direct swaps and tested the classification against a synthetic
null-space projection with reversed row order.

### Why additional line columns alone cannot recover QB credit

Return to the original additive design with QB and offense intercepts.
For each of the 28 connected groups, add a constant to every QB rate
in that group and subtract it from each offense rate there. Leave
all linemen and opponents unchanged. Every fitted play mean stays
the same. A QB's signed season contrast moves by his workload times
the shift times the difference between his group indicator and the
benchmark's weight in that group. All 80 totals can move under each
of the first-unit, equal-player and opportunity-weighted rules.
Regularization could select one answer, so its assumptions would
need independent support. Chart variation alone cannot supply it.

Next test a different source of information. Freeze a paired
known-answer experiment with **prior-season QB observations**,
holding the 2026 workload fixed. Compare no prior information with
a prior informed by the previous season under portable QB effects,
team continuity and genuine skill changes. Include a zero current
effect case to detect credit inherited from the past. Measure
signed season error, false credit and interval calibration across
all benchmarks on fresh simulations. Keep prior games out of the
season sum. Historical team confounding and the sparse mover check
still require independent validation before fitting real scores.

## Reproduction

From the stable clone with the pinned source and derived stores,
run the following offline. The full training table remains accessible
through `scripts.qb_line_study.training` on the local store. The
receipt carries its digest and provenance. Both complete runs agree
byte for byte. The structural checks do not certify any player score.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
PYTHONPATH=src:tests .venv/bin/python -m scripts.qb_line_study | \
  diff -u docs/audits/2027-01-02-qb-line.json -
```
