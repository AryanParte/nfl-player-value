# The ten-game QB benchmark and who gets credit

**December 29 decision.** Keep the first-unit definition and both
sensitivities. This cohort can verify the chart and describe usage.
It cannot separate QB credit from team credit on its own. Preserve
the one listed QB without a recorded dropback. No player estimate,
qualification, ranking, or change to the season model follows.

## What changed between observations

We [specified the comparison](TEN_GAME_SUPPORT_DESIGN.md) before
capture in `05bc9ba`. The December 27 pregame lock fixes ten
December 27–28 games. The [December 29 receipts](audits/2026-12-29-pregame-followup.json)
confirm all ten by 14:01:26.888481 UTC. That is the retrieval cutoff,
not the time each result first became available. It covers only this
subset of Week 16.

Across the nine games already confirmed on [December 28](PREGAME_FOLLOWUP_RESULTS.md),
all 650 dropback keys, teams and QB links reproduced. No eligible key
was added or lost. The two later chart captures agreed on the members
and issues of every shared cell, including one unresolved defensive
interior listing. This check says nothing about revisions to EP or other
unused fields. NYG–DET added 71 dropbacks, 68 linked to pregame listings
and three to others.

The original and latest files agree on 20 of 20 QB listings, and on
all 20 each for EDGE, LB, CB and S. At IDL they agree on 18. One
changed and the PIT nose tackle still lacks a roster link. This
compares chart assignments. Neither defensive snaps nor indirect
contributions can be inferred.

## Which average?

Of 721 dropbacks, 649 (90.01%) linked to the original QB. On 15 teams
that QB had all 570 combined dropbacks. Four teams split 120 between
their listed QBs (79) and other QBs (41). On one team, all 31 went
to someone else. Giving each team equal weight yields 88.62% listed.
Same-team roster records at QB support all 20 listings and five
additional players. There were 24 positive actors, no unknown flags
or conflicting links. A QB can appear without a dropback.

The [exact report](audits/2026-12-29-benchmark-support.json)
compares each rule with 1/20 per listed QB. These are conditional
weights on these games only. They do not replace season populations.

| Alternative | Player weight moved | Weight moved after pooling within groups |
| --- | ---: | ---: |
| Each observed QB gets 1/24 | 5/24 (20.83%) | 7/40 (17.50%) |
| Each dropback gets 1/721 | 2351/14420 (16.30%) | 1531/14420 (10.62%) |
| Equal teams split by usage, diagnostic only | 130061/1142400 (11.38%) | 1/20 (5.00%) |

## Why the group distances matter

Hold the other offsets fixed. For each of these teams, adding the
same amount to every observed QB rate and subtracting it from the
team rate changes no play mean. That leaves 20 independently movable
groups and one listed QB whose rate appears on no play. A chart link
alone supplies no outcome evidence.

Sum the changes in benchmark weights within each group. If a group
sum differs from zero, moving that group changes the difference
between the two averages. For group shifts spanning at most one unit,
the largest absolute movement equals half the sum of the absolute
group differences. Assign one to groups gaining weight and zero to the
others to attain it. The isolated QB alone can move each difference by
1/20 on this scale. This is included in the group test. Do not add it
again. The unit range is a normalization. No plausible EP range,
estimated error, or expected direction has been inferred.

For each positive actor the cumulative contrast is workload times
own rate minus workload times the common benchmark. Even two teammates
with 30 and 10 dropbacks would retain 20 times a change in their
common comparison level in the difference of their totals. With
equal counts, the benchmark cancels, but different team effects can
still move the comparison. Under each of the three rules, **zero of 24 totals and zero of
276 pair differences are invariant**. Six pairs
have equal counts. The finding means each contrast can be moved by
some reallocation. It does not show simultaneous changes or actual
rank reversals.

This is a necessary check in a small design with known offsets.
The [archived season analysis](QB_ALLOCATION_RESULTS.md) separately
examines assumption sensitivity with a fitted hierarchy. Repeated
observations of the same QB/team links cannot by themselves resolve
the ambiguity. Next test which independent observations, such as
verified QB appearances for multiple teams in a season, would connect
groups in the season design. Preserve all priors and validation gates
until that study is specified and evaluated.

## Reproduce

Use the matching code, [credited sources](DATA_SOURCES.md) and original
local stores including December 27 and 28. Git contains aggregate
receipts. Exact replay requires the saved bytes. New downloads cannot
replace them. Both commands run offline and reject digest drift.

```sh
export PYTHONPATH=src:tests OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
out=$(mktemp -d)
.venv/bin/python -m scripts.pregame_followup \
  --schedules e70b58f3e7ad52cf347845d42a145d11caa24b5acff710f40dabc7422e150653 \
  --pbp 3aacffe6318519400bd406d9c7e82d9eb9cb4e54e2b9526945744a8d0bf9803e \
  --depth-charts f871b0c66eae986d359e8bc8098e804309a60177e3310ca4596dae63d2198a02 \
  --rosters 18ca209f012f9504e2fa06718fc498cf920a7970a39288eefa47be2143758bc9 > "$out/report.json"
cmp "$out/report.json" docs/audits/2026-12-29-pregame-followup.json
.venv/bin/python -m scripts.ten_game_support > "$out/support.json"
cmp "$out/support.json" docs/audits/2026-12-29-benchmark-support.json
```

The second command replays both observations, verifies the nine-game
weight result, joins by game and play before aggregating, and checks
exact benchmark differences in player and group coordinates. Both
reports matched independent reruns byte for byte. Synthetic tests
enumerate all binary shifts in a rotation with a zero-exposure listing,
and compare the resulting contrasts with the exact formulas. Repetition
checks reproducibility only. The observations share upstream data.
