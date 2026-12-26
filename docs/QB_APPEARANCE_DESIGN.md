# Can excluded plays establish QB game appearances?

Freeze on December 22 before inspecting event counts or lineup agreement.
This diagnostic uses consumed archives only. No score outcomes, rankings,
statistical holdout, fresh football data, tuning or admission decision.
It extends [the December 21 analysis](QB_WORKLOAD_RESULTS.md) in PR #62.

## Evidence and scope

* Replay the same November 7 archive and full 2024 retrospective season.
  Require agreement with the prior full QB bounds receipt before use.
  Count only completed regular-season games at those original cutoffs.
* Separately replay the 2025 historical offensive report
  `97363672ae959a88782a4fd459e5711eabfd1cccdcf9a83dae11047579b5e293`,
  weekly roster `6d3845dabb7e41a567115c47c2648b2ca4f4145fb970935aa3a35ed0fa9d9835`
  and [historical lineup report](DEFENSE_MODEL.md)
  `62f3bfabba7ca58f1f4c3b3b9e3c8993b327ca96772ab232d63666e9819433c9`.
  Use the October 22, 2026 UTC game evidence cutoff recorded in those
  reports and allow the retrospective October 26 roster retrieval
  through 21:00 UTC. Require identical schedule and PBP receipts.
  The matched comparison covers exactly the original 131 complete
  games and 15,803 eligible plays. Do not extend completeness from
  those games to omitted plays. Keep FTN-derived outputs local with
  FTN Data via nflverse, CC BY-SA 4.0 attribution and source receipts.
* Fix each season's existing clean, roster-linked QB dropback cohort.
  Preserve unbounded identity/role cases and single-team proofs.
  Never infer a player from a name, fill a gap from an adjacent game,
  assume that weekly status establishes participation or treat a
  missing lineup as evidence of absence.

## Predeclared channels

A. Reconstruct positive game appearances on clean modeled pass/run
events as in the parent, including targets. A scramble counts once.

B. Test additional direct evidence on plays specifically excluded from
the ledger. Allow kneels with a canonical rusher, spikes with a canonical
passer, and two-point runs or passes with a single unambiguous primary
runner or passer. Require the matching play type (including literal
qb_kneel and qb_spike), one explicit exclusion flag, no aborted
play, opposing scheduled sides, and an exact issue-free weekly QB join.
Do not use a penalty-only row, an inferred target, a score or prose.
Track rejected candidates. Never count one game twice. This is a
positive appearance sensitivity. It cannot add a modeled opportunity,
a roster stint or any expected points.

C. Use verified historical lineups only as a paired measurement check.
Compare clean QB actor identities against the offense on the exact
modeled play and compare the resulting sets of QB game appearances both
ways. Count additional QB appearances visible in matched lineups without
a named event. For B check each event in those 131 games against the
original raw participation record independently. Distinguish missing,
invalid, wrong-side, identity disagreement and corroboration by type.
Combine coverage only across identical event sets. An appearance on
another snap cannot validate a mismatched play. No lineup-derived 2026
values. Test how the three-appearance indicator changes in this selected
subset without treating it as a season or as truth about stints.

## Decision rules

Report counts for both techniques in each archive. For every bounded
player, force the direct additional games in B into the mandatory set
and remove their kickoff slots from the optional set. Recompute both
team assumptions and all three predeclared workload multipliers.
Independently compare the dynamic-programming and sorted solutions.
Require no reversal of a previously decisive bound, no conflict with
a known proof, no changes in clean opportunities or players, and no
contradictions at any remaining feasible game count. Report transitions
among unproven cases, players newly reaching three observed games and
possible closures of previously incomplete single-team game histories.
Keep confirmed denominators unchanged. A closure is only a candidate
for further review, even if all team games now have observed appearances.

A single discordant verified lineup blocks reliance on the affected
channel as self-sufficient evidence. Missing or invalid lineups leave
the corresponding evidence unverified. If appearances improve but
workload stays unresolved, distinguish unverified team-game counts
from ambiguous opportunities using the same conditional calculation.
If lineups expose appearances missed by direct actors, quantify those
gaps and retain positive evidence only. Neither agreement nor an
absence of changes can authorize an eligibility rule. No new inclusion
policy, score, interval or threshold follows from this study.

Reject duplicate keys, mismatched sources, play overlap, changed cohort
counts and broken accounting. Test with small synthetic schedules and
lineups, rerun offline and compare bytes. Publish aggregate findings
only, preserving all explicit missingness and observational limits.
