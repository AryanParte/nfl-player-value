# What do QB moves tell us about team credit?

**December 30 decision.** Only four QBs have corroborated dropbacks
for two teams this season through Week 16. They connect five of the
496 possible team pairs in the simplified design. Three comparisons
depend on at least one irreplaceable game. Do not use roster movement
as a substitute for play evidence or promote the model to rankings.

## Evidence through Week 16

The [design](QB_SEASON_LINKS_DESIGN.md) at `9b5bc0d` preceded the
weekly roster capture and this comparison. The December 29 schedule
and play-by-play confirmed every due regular game at 14:01 UTC, 240
games and 480 team-games. All 721 flagged keys, offenses and actor
links in the prior ten-game study agree. The observations share the
same underlying files. See [provenance](DATA_SOURCES.md).

The [season report](audits/2026-12-30-qb-season-links.json) accounts for
all 17,545 flagged opportunities once. Eighty QBs accounted for
17,516. Another 24 players had 28 dropbacks but lacked a QB position
on the matching weekly roster. One event was unresolved. No unknown
dropback flags or actor/team conflicts remained. The first-unit
comparison verified 480 reconstructed chart cells, covering 49
distinct QBs. All had at least one dropback in the season sample.
All primary mass is retained, with equal weight per team and then
per completed team-game. These receipts are retrospective. The
December 30 roster cannot prove which records were available at kickoff.

## Which teams can be compared?

Hold every other offset fixed. A QB who played for two teams connects
their offensive terms **only under the assumption of a common QB rate**
across those teams. Subtract the QB's average fitted play means on
the two teams after removing the known offsets. The QB rate cancels.
Differences along a chain add. Within any disconnected group, every
QB can gain a common amount while each team loses the same amount.
All observed play means stay fixed.

| Evidence or assumption | Actors | Connected groups* | Independent team differences | Connected pairs |
| --- | ---: | ---: | ---: | ---: |
| QB dropbacks supported by weekly rosters | 80 | 28 | 4 | 5 |
| All linked dropback actors including other positions | 104 | 28 | 4 | 5 |
| Weekly QB listings alone, diagnostic | 124 | 15 | 17 | 74 |
| Distinct QB rate on each team | 84 QB/team terms | 32 | 0 | 0 |

\* Group count includes all 32 teams, even when isolated. The primary
graph has 25 singletons, two pairs and one three-team group.
Full connection requires 31 independent differences. The primary
graph lacks 27. The 16 QBs listed on multiple teams break down into
seven with no corroborated dropbacks, five with them on only one
listed team and four with them on multiple teams. Assigning the
one unresolved opportunity could close at most one more gap under
the fixed identities. At least 27 groups would remain even in that
optimistic case. The study never fills that link.

### Do the benchmark comparisons survive these shifts?

None of the 80 workload-scaled totals or 3,160 pair differences
are invariant to all group shifts under any of the three rules
(first unit, equal positive QBs, dropback volume). Each can move
under some reallocation, with no estimate of its probability or
whether it would reverse a ranking. This is a check of the design,
not a claim about the quality of any QB.

For player i in group g with n opportunities and benchmark mass p
over groups, the coefficients on the group shifts are n(e_g − p).
Here e_g is one at g and zero elsewhere. For players in different
groups the coefficient of the first group in the difference is
nᵢ(1 − p_g) + nⱼ p_g, always positive. For teammates or other
players in the same group the shift cancels if their workloads
are equal or their group carries all the mass. Neither condition
produced an invariant pair. A comparison of **rates** can cancel
an offset that survives in cumulative season points.

## How much support do the five differences have?

After the primary result we [froze a second diagnostic](QB_LINK_STRENGTH_DESIGN.md)
at `1ecf6c5` before examining the underlying volumes or failure reason.
Every one of the four movers reduces rank by one when removed.
Two of 240 individual game deletions also reduce rank by one.
One game can support multiple pair comparisons.

| Path | Fewest plays on a required QB/team link | Largest single-game share of squared weights | Individually critical games |
| --- | ---: | ---: | ---: |
| Direct | 1 | 99.19% | 1 |
| Direct | 35 | 91.80% | 1 |
| Direct | 230 | 12.83% | 0 |
| Direct | 277 | 9.79% | 0 |
| Via another team | 1 | 96.22% | 2 |

For a direct difference, average the mover's plays on one team
and subtract his average on the other. The sum of squared weights
is 1/n₁ + 1/n₂. For the weakest direct comparison the two workloads
are 1 and 122, so the single play alone accounts for 122/123 of
the squared weights. For an indirect comparison, add the two
differences and group squared weights by game. In this cycle-free
graph, equal splitting within each link minimizes squared weights
subject to canceling each QB and every intermediate team.
This measures concentration of the design. It is neither a share
of EPA nor an uncertainty estimate.

The [follow-up](audits/2026-12-30-qb-link-strength.json) checked
every game deletion against the link calculation and identified the
unresolved dropback as an aborted play. Keep it unassigned. Both
reports reproduced byte for byte. The reachability, exact rank,
event accounting and contrast checks passed. The role checks share
the same underlying weekly records. Selection into a move, injury,
role changes and unknown supporting casts still limit attribution.

## Next decision

Freeze a historical, chronological test of whether a pre-move QB
signal improves prediction on the next team beyond a team/context
control. Count independent moves and assess feasibility before
fitting. Do not select a model on this cohort. Keep the 2026 Week 10
prediction window sealed. The season ledger, negative contributions,
first-unit comparison, sensitivities and independent qualification
rules remain unchanged. Numerical confirmation, archived transfer,
calibration and observational review remain separate gates.

## Offline reproduction

Use the original local source store and December 27–29 evidence with
the recorded code. The repository contains aggregate receipts. A new
download cannot replace a pinned source.

```sh
export PYTHONPATH=src:tests OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
out=$(mktemp -d)
.venv/bin/python -m scripts.qb_season_links > "$out/season.json"
cmp "$out/season.json" docs/audits/2026-12-30-qb-season-links.json
.venv/bin/python -m scripts.qb_link_strength > "$out/strength.json"
cmp "$out/strength.json" docs/audits/2026-12-30-qb-link-strength.json
.venv/bin/python -m unittest test_qb_season_links test_qb_link_strength
```
