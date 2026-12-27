# Can we establish first-unit membership before a game?

December 27 preregistration. The [timing study](QB_CHART_TIMING_RESULTS.md)
found only four corroborated QB team-games in the November 7 archive.
This is a new source-evidence test. No NFL score, simulated calibration,
variance transfer, effect estimation or threshold selection is authorized
by this protocol. Keep the sealed scoring window and the independent
blinded experiment separate.

## Frozen inputs

Capture the first successful pair of scheduled games and depth charts
from the public 2026 sources on December 27 before today's kickoffs.
Preserve all retrieval times and both source versions in the existing
immutable store. Fix the observation cutoff at the later of the two
completed retrievals. If blocked, report the source problem. Do not
cycle through candidate files or change eligibility to improve coverage.

The seven retained Explorer releases visible at design time follow,
oldest first. Verify each ZIP with the release digest and existing
launch index. From its primary readiness record replay only the schedule
and depth-chart receipts. The time the release became public is a
conservative additional lower limit on availability for this study.
Use no prior-comparison dependencies. The archive container includes
other data. Do not analyze game outcomes or extract play data. In
particular, schedule scores are outside the analysis. Compare against
the separate December 5 local snapshot, using its actual capture time.

| Published UTC | SHA-256 |
| --- | --- |
| 2026-11-30T21:30:41Z | `6d796f46de6cfc46d012cb3f2488d5637b019e27c007d6e2c23f4e7de27e2b94` |
| 2026-12-02T14:26:25Z | `8bd03f1eebf1036063f08303dcc44d9a7035685d4edf3ed0be7ea3584e971742` |
| 2026-12-04T23:50:26Z | `5fd406e4e771fb0acb854098d61f528155c3f91fd21fa3192d745b7899b34779` |
| 2026-12-09T02:23:29Z | `ccdcff867252c730ca36814dd944cc8e73bec02fff91e54f7c185f662afd42f4` |
| 2026-12-12T08:40:01Z | `ff41e12167d2b1c407c994af294b0399e7ede424b2e1f643e45d49029a028195` |
| 2026-12-16T08:15:49Z | `d196da4d09f3d257eb51e4cc6777a38746a2af25e8b7f9661d84e3058c70cd09` |
| 2026-12-18T20:59:58Z | `a73619eecf2da5962e964be55b326376401f5cd46aa0fc7717d50c0ae5154a5a` |

December 5 local receipts, schedule then chart

* `82d047afbfe48c59010151773ebdf5e6f8447513028b884945bf5f50a6453f9e`
* `b0af3dae42c708056897e3c69502e1e696e1210255fd8f3166476f8335bbafeb`

## Comparison and prospective evidence

* Keep the entire regular-season inventory check (272 games, 17 per
  team, 32 teams, no duplicated team-week). Select weeks 13, 14 and
  15 from the December 27 schedule as a fixed historical audit, reporting
  each separately and together. These weeks follow the first retained
  release. They are scheduled games, never proof of completion.
* For each game, take the latest paired release strictly before its
  scheduled kickoff. Separately compare the release collection plus
  the local pair under the same rule. Never backfill a rejected choice.
  Require the selected schedule to have the same game, sides and
  kickoff. Eligibility of a pair requires both completed retrievals
  and any publication strictly before kickoff. An earlier listed
  kickoff must not be used to admit later evidence after a reschedule.
  Expose missing evidence, schedule discrepancies, invalid assignments
  and stale charts. If a pinned dependency cannot be verified, withhold
  the comparison that needs it.
* For December 27 and 28 dates in New York, lock **every** scheduled
  team-game in the captured schedule using today's pair alone. Include
  unresolved rows. Require capture before scheduled kickoff, chart
  timestamp no later than chart retrieval, and age at kickoff no more
  than 72 hours. Keep no claim about future revisions or actual starters.
  Serialize all memberships or reasons to an immutable local object.
  Commit its digest and the source pins so that later observations can
  be compared without changing this record. Never manufacture a game
  completion, participation proof or leaderboard qualification.
* Use the existing rank, formation and identity checks on QB, CB, S,
  EDGE, IDL and LB. Cross-check aliases across selected snapshots.
  Treat chart memberships as sets. Evaluate the historical matches
  against the latest embedded pregame records in the December 27 file,
  with the same freshness and identity rules. This retrospective
  comparator is not ground truth. A full availability check requires
  every scheduled team-game for that role. Report exact agreement and
  disagreement separately from missingness. No rule revisions follow.

## Relevance to scoring

For each window use the full team-balanced weight, split equally
over games within each team and distinct role members within each
game. For two valid membership sets measure total variation (TV) of
their uniform weights. Compute it both by half the sum of absolute
weight differences and one minus shared weight. Average by team-game
weight. Leave an unresolved cell's TV anywhere in [0,1], giving lower
and upper bounds on weighted cell discrepancy. The upper bound also
bounds the TV of the aggregated player weights by convexity. The lower
bound need not survive aggregation. For a fixed bounded player rate
range R the corresponding mean shift is at most R times this upper
bound. For n identical-context additive opportunities multiply by n,
and for pair changes by the absolute workload difference. Report no
numeric football range or score. Test cancellation and sharp examples
on synthetic data. Independently reconstruct weights and require mass
and TV agreement within 1e−12. Any missing cell bars a full benchmark.
Repeat both analyses offline byte for byte.

Preserve first-unit membership independent of observed usage, and
leave the equal-player and opportunity-weighted comparisons unchanged.
Retain the original dated games and sources. This study cannot establish
assignment, actual play, causality, player coverage or admission.
