# Where QB game evidence and play identities disagree

**Decision on December 22.** Keep clean on-ball observations as positive
evidence. Retain extra appearances as a separate diagnostic. Keep all
57 QBs, 23 proven denominators, 122 games and 8,996 linked dropbacks in
the November 7 research archive. No new qualification, score, calibrated
interval, player reassignment or publication follows.

## What changed with additional game evidence?

A QB can take a kneel without a modeled dropback or carry. Each extra
appearance fixes a team game that previously might have been outside
his stint. It adds no modeled opportunity or expected points. With
fewer possible stints a QB might satisfy the three-game minimum while
still falling short of the workload required across those games.

| Regular-season window | QBs | Games | Named player-games | Extra player-games | QBs affected | Newly at three appearances | Possible new complete single-team histories |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2024 full | 77 | 272 | 646 | 16 | 10 | 4 | 0 |
| 2025 full | 78 | 272 | 650 | 18 | 13 | 4 | 0 |
| 2026 through Nov 7 | 57 | 122 | 272 | 3 | 3 | 1 | 0 |

All additional player-games came from kneels. In the 2026 archive,
the supplemental check retained 173 kneels, 45 spikes and 52 conversions
with a direct QB link. Sixteen flagged events lacked a clean join to the
QB cohort. Multiple events in a game count once per QB. This design
cannot find players absent from the original linked dropback cohort.

The default workload classification among 34 QBs with unproven stints
in 2026 was unchanged. Under the broad league assumption 15 still fall
short, knowing the exact denominator would settle three and 16 may
need more detailed evidence. A single conditional decision profile
tightened at 0.75×. No overall category changed at any multiplier in
2024 or 2026. These comparisons hold the opportunity union fixed.

In 2025 four unproven players moved to a necessary shortfall at 1×
under each team assumption. Under the league assumption, two were
previously resolvable with exact game counts alone and two could
have required more evidence. Under listed teams the split was three
and one. At 0.75× the exact game count became sufficient in two
league cases and one listed-team case. At 1.25× no category changed.
No decisive result reversed. These are policy sensitivities on
consumed data. No threshold was selected.

## Historical identity check

The [frozen protocol](QB_APPEARANCE_DESIGN.md) uses the 131 historical
training games with complete candidate lineups. The first implementation
passed all 243 paired games to the comparison. A count check stopped the
run before output. The corrected version selects Weeks 1–10 and checks
all 131 IDs against the archived defensive training split **before**
comparison. All 15,803 matched play keys and both sides agree. The
larger cohort was never used to choose the rule. No new scoring holdout
was accessed. The QB cohort was defined on the full retrospective 2025
season, so this diagnostic cannot simulate historical availability.

**Same-play and same-game checks answer different questions.**
Among 9,946 QB actor checks, 9,899 agreed and 47 disagreed. The
[predeclared diagnosis](ACTOR_DISAGREEMENT_DESIGN.md) found every
disagreement in one player-game. That player was absent from all
matched offensive lineups in that game. The disagreement counts
were 37 of 8,424 pass checks, two of 626 sacks, six of 546 scrambles
and two of 350 other runs. Every disputed play showed zero study
QBs. On the agreeing plays, 9,859 showed exactly one study QB and
40 showed multiple. One player-game supplies a single cluster of
evidence. The 47 plays cannot support 47 independent claims of error.

On matched pass/run plays the two views shared 308 QB player-games.
One appeared only in the direct view and ten only in lineups. Of
those ten, one appeared on one snap, two on two and seven on at
least three. In this selected subset 41 QBs reached three games
in both views and two additional QBs reached three only in lineups.
Missing named events cannot demonstrate a missed game.

We checked the additional events separately. Among 203 kneels,
39 spikes and 64 conversions in the selected games, 201, 39 and
63 respectively had corroborating exact lineups. Two kneels and one
conversion had invalid lineups. The other 299 supplemental events
fell outside the selected games. These checks cannot verify current
2026 participation.

## Defense and roster cross-checks

The existing Explorer rules resolved 621 of 627 flagged sacks. Six
had unresolved credit. The resolved sacks generated 696 identity
checks because half sacks carry two identities. Of those, 694
matched the defense on the same play. All credit matched for 619
events, none matched for two and there were no partial matches.
On interceptions 175 of 176 matched. The three absent identities
were also missing from the matched defensive snaps elsewhere in
their respective games. No missing credit was redistributed.

The [weekly link check](LINEUP_ROSTER_DESIGN.md) followed those results.
The disputed QB had a unique listing for the expected team. Each of
the 47 lineups included the same ID listed with another team that week,
and ten same-team listings. All 47 lacked any uniquely listed same-team
QB, even after including QBs outside the original cohort. No agreeing
QB check shared the missing-QB signal. This separation comes from
one disputed player-game. A direct snap without a listed QB can be
legitimate. Do not infer the correct identity or which source erred.

A broader rule flagging any lineup ID without a unique same-team
listing caught the 47 conflicts but also flagged 41 agreeing QB
checks. On defense it flagged all three disagreements across two
player-games and 11 agreeing identities across ten player-games.
Each disputed defender was listed with the expected team, while
one lineup ID per disputed check lacked a weekly record. Teammates
can trigger a flag unrelated to the actor. Use these patterns for
review only. No automatic exclusion or alias repair is justified.

Next, seek dated transactions and independent game participation
evidence for the unresolved stints. Resolve source identity before
accepting a lineup as a reference. Preserve the original disagreements
and test any proposed screen on a separately frozen sample. A correct
event link alone cannot identify off-ball effects, defensive assignments
or contributions in expected points.

## Reproduction and attribution

Run from the stable clone with the original local archive. Each command
outputs local aggregate JSON. Hashes must agree with the corresponding
training, diagnosis and roster entries in the [receipt](audits/2026-12-22-qb-appearances.json).

```sh
set -o pipefail
export PYTHONPATH=src:tests OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
.venv/bin/python -m scripts.qb_appearance_study | shasum -a 256
.venv/bin/python -m scripts.actor_disagreement | shasum -a 256
.venv/bin/python -m scripts.lineup_roster_check | shasum -a 256
```

All three reports reproduced byte for byte. The receipt includes
the PBP/roster workload aggregates, design and script digests, source
references and full report hashes. Raw lineups and historical joined
outputs remain local. Historical comparison summaries here use
**FTN Data via nflverse** under
[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).
We selected training games, joined identities and aggregated differences.
The same terms apply to those derived summaries. PBP and rosters are
from nflverse contributors and schedules from Lee Sharpe via nflverse
under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
See [source policies](DATA_SOURCES.md) and [defensive inputs](DEFENSE_INPUTS.md).
