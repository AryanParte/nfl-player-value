# What can missing QB games change?

The archived November 7 cohort contains **57 QBs across 122 games**,
including 8,996 linked dropbacks. The existing rule proves 23 game
denominators. Among the remaining 34, **15 fall short** of the default
workload requirement even with a generous allowance for missing
participation and unclear plays. An exact game count would determine the
workload decision for **3 more**. For **16**, some game counts could
still require specific evidence about appearances or plays.

Keep all 57 in the research cohort. No proof, eligibility, fit,
benchmark, score or publication status changes. A positional benchmark
can use a player whose eligibility for display is unknown. The result
identifies which missing data to seek first.

## What was tested

The [initial design](QB_QUALIFICATION_BOUNDS.md) was committed at
`76d1997`. The [conditional follow-up](QB_EVIDENCE_REQUIREMENTS.md)
at `3a19454` records the initial result and fixed the second question
before testing it. Both use previously inspected archives. Historical
rosters are retrospective. The 2026 window stops after one game in
Week 9, with evidence cutoff 2026-11-08 02:47:32 UTC. Nothing here
tests the sealed Week 10 score window or measures current form.

The default requires three appearances and at least the larger of 50
or 14 times completed team games during stints, including missed games.
A bye adds no game. Each clean QB dropback or non-kneel carry counts
once, including a scramble. A target alone can establish participation.
The full 2026 prefix has 37 uncertain events in the pass/run ledger.
For each QB separately the upper bound allows each such event once
on a feasible side. These possibilities cannot be summed across QBs.

The primary analysis allows any team. It respects simultaneous
kickoffs but deliberately relaxes transaction dates and travel.
This can leave an answer unresolved even where a real stint would
make it clear. The lower count trusts clean identities and play
classification. Neither bound accounts for games or plays missing
entirely from the declared archive. No weekly status, absence from
a play or upper bound becomes evidence of an actual stint.

## Results for QBs without existing proofs

The last three columns partition the unproven group at the default
threshold. No unproven QB clears throughout the unrestricted range.
“Count decides” means every feasible game count individually gives
a definite answer, with the answer depending on the count. “May need
more” means at least one count leaves an ambiguity.

| Prefix | Games | QBs | Proven | Unproven | Always short | Count decides | May need more |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2024 W4 | 64 | 49 | 29 | 20 | 15 | 1 | 4 |
| 2024 W8 | 123 | 60 | 22 | 38 | 19 | 3 | 16 |
| 2024 W12 | 179 | 64 | 18 | 46 | 20 | 3 | 23 |
| 2024 W18 | 272 | 77 | 13 | 64 | 23 | 3 | 38 |
| 2026 W4 | 64 | 49 | 25 | 24 | 15 | 4 | 5 |
| 2026 W8 | 121 | 57 | 23 | 34 | 16 | 6 | 12 |
| 2026 partial W9 | 122 | 57 | 23 | 34 | 15 | 3 | 16 |

Of the 34 in the final window, 32 lack positive participation in
every team game and two lack a single-team window. The 15 necessary
shortfalls split 14 and one across those groups. A missing observation
by itself never establishes a shortfall.

### Sensitivity in the final 2026 prefix

| Multiplier | Allowed teams | Always clear | Always short | Count decides | May need more |
| --- | --- | ---: | ---: | ---: | ---: |
| 0.75 | All | 0 | 12 | 1 | 21 |
| 1.00 | All | 0 | 15 | 3 | 16 |
| 1.25 | All | 0 | 21 | 4 | 9 |
| 0.75 | Listed | 12 | 12 | 3 | 7 |
| 1.00 | Listed | 11 | 15 | 4 | 4 |
| 1.25 | Listed | 7 | 21 | 6 | 0 |

Restricting possible teams to those in weekly listings would move
11 to clear at the default threshold. This depends on complete team
history. Keep that assumption confined to sensitivity analysis. The
23 previously proven denominators are outside this table. All 23 clear
under the listed-team restriction at every multiplier. Replacing a
known stint with the broad relaxation discards information, so existing
proofs always retain priority.

## Why a team-game total may be insufficient

Consider a synthetic QB with 45 plays in two appearances. Ten unclear
plays could belong to him in a third game. Two games cannot satisfy
the appearance rule. At three games he could reach 55 plays against
a minimum of 50. At four games, with no additional opportunities,
the minimum rises to 56. Testing just the endpoints would incorrectly
rule him out. Preserve every integer game count and every change of
state. A dynamic program optimizing raw team choices independently
reproduced the sorted upper bounds at every count. Checks against
existing proofs at their observed counts found no contradiction.

Seek dated team transactions and game-day participation first. Use
them to reconstruct the actual games over each stint. Where a decision
still depends on unclear plays, reconcile actor identity and availability
against permitted game evidence. Recheck every verified decision against
both bounds before changing eligibility. Historical workload counts alone
cannot select thresholds or establish attribution quality.

## Reproduction

With the original local source archive and model environment, run
from the repository root.

```sh
PYTHONPATH=src .venv/bin/python -m scripts.qb_bounds_study --compact \
  | diff -u docs/audits/2026-12-21-qb-workload.json -
```

The [aggregate receipt](audits/2026-12-21-qb-workload.json) records
attribution, source digests, both design hashes, script hashes and
the digest of each window's rows. The runner disables network access
and verifies the recovery manifest and original input provenance.
Without `--compact` it emits the full local diagnostic with player IDs.
Two complete runs matched byte for byte. Removing the follow-up fields
and restoring the original script hashes reproduced the digest recorded
in the follow-up design. Keep individual rows and raw inputs outside Git.
