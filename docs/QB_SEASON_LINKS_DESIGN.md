# Can season dropbacks separate QB and team effects?

December 30. Freeze before inspecting season links or obtaining a new
weekly roster. The ten-game study and older archive have been seen.
This is a retrospective design audit, never fresh performance evidence.

## Fixed window and evidence

* Use the schedule, play and depth chart receipts in the [December 29
  observation](audits/2026-12-29-pregame-followup.json) at its recorded
  cutoff. Replay all three. Require complete season schedule inventory,
  both game feeds observed after kickoff and clock-marker-schedule-v2
  confirmation of every due regular game. Expect exactly Weeks 1–16,
  no later games. Fail closed on incomplete coverage. Use terminal scores
  only in the existing completion check. No EP, performance selection,
  tuning, Week 10 score evaluation or new score.
* Capture the first successful 2026 weekly roster on December 30.
  Preserve errors and report a block if no valid capture is possible.
  Apply the existing roster join on GSIS ID, team and exact regular week.
  Preserve its identity, position and ambiguity checks. Require a QB
  label on every linked appearance for that actor and consistent available
  secondary IDs across weeks (no one-to-many mappings either way).
  Never move an actor to a different team by inference. Use Weeks 1–16
  only. The roster evidence is retrospective and shares data sources.
* Use the same flagged pass, sack and scramble policy and check game
  and play keys against the original ten-game audit. Retain unknown flags,
  unresolved links, conflicts, non-QBs and role failures separately.
  Do not reassign events, invent workload for byes, or claim participation
  denominators. Each dropback has at most one actor. Report actor and event
  counts by disposition, including any structural exclusions.

## Fixed comparisons

All 32 teams remain vertices including those with no supported links.
Compare three bipartite graphs with a single 2026 rate per QB and
one additive offense term per team, all other offsets held fixed.

1. Primary evidence uses only observed dropbacks by corroborated QBs.
   A cross-team link requires the same QB on positive plays for each team.
2. As an optimistic identity diagnostic include every named dropback
   actor even if role evidence fails. Assume correct canonical links for
   this diagnostic only. Each additional unresolved or unknown-flag play
   could join at most two existing components, reducing the component
   count by at most one. Give the resulting conservative lower bound,
   conditional on the fixed key and exclusion policy and no ID splits.
3. Separately connect teams by unique clean weekly QB roster records,
   including bye weeks. These associations alone cannot join the
   dropback design. Report how many roster movers have actual evidence
   on at least two of their listed teams, and how many have zero or one.
   Keep every week with multiple records unresolved.

For each graph report component sizes, number of multi-team actors,
team contrasts supported out of all unordered pairs, and team degrees
of freedom identified after eliminating player indicators (teams minus
components). Check the partition with independent team reachability and
the rank of the player-demeaned incidence matrix. Under the primary
graph remove each game and each QB in turn. Count removals that reduce
rank and the worst loss, including the case of no bridges. Compare to
a design allowing distinct QB rates after a move, which removes all
cross-team equality restrictions. These are structural checks only.
A link can reflect selection or changing ability. Even full rank
relative to a common offset would not validate attribution.

## Implications for benchmarks

Use the existing 72-hour, strictly pregame chart rule on the pinned
archive. This is reconstructed evidence. Count supported QB listings
and issues by team-game. Require the weekly QB role and compatible
identity for a known listing. Give every team equal mass and every
confirmed game within a team equal weight. A corroborated chart QB
without observed dropbacks is an isolated rate, never a workload edge.
Treat excluded actors and unverified memberships as unknown. Retain
the exact missing mass. Do not normalize the remaining cells.

For fixed observed QB links, ask which workload-scaled own-minus-average
totals and pair differences are invariant to all component shifts.
Use equal-positive QB and dropback weights on that graph as conditional
sensitivities. For first-unit mass with gaps, allow unknown mass to
vary over existing groups or an additional isolated group. Check the
extreme assignments to bound invariance without picking a chart repair.
This relaxation may be wider than physically feasible. A total is
invariant only if its group holds all benchmark mass. Across groups,
positive workloads leave a nonzero coefficient even for equal exposure.
Within one group, equal workloads cancel the common benchmark. For
unequal workloads the group must hold all mass. Verify the counts with
direct coefficient checks or exact known answers. Distinguish rate
comparisons from cumulative totals. Never drop negative games, change
benchmark or qualification rules, or issue estimates from this sample.

Verify synthetic connected, disconnected, missing, multi-team, repeated
edge and fragile cases. Require byte-identical offline replay. If the
graph remains disconnected, report the minimum additional independent
links needed and whether unresolved opportunities could suffice. Keep
the numerical study blinded and all prior scoring gates unchanged.
