# QB workload bounds, December 21

## Question and scope

For the roster-linked dropback cohort, can the participation rule
ever be satisfied given incomplete evidence on team stints and missed
games? Keep every model row and all three benchmark populations fixed.
No player EPA, rank, score, uncertainty or later football result may
enter this calculation. It has no publication authority.

Freeze the following before computing bounds. Use only the original
[November 7 archive](QB_RECOVERY_RESULTS.md), manifest
`f53411d6685ddc9eced484db196fca69dc4aef2f0524273c736f933ec3eb254c`.
Replay its offensive inputs and weekly rosters at the original evidence
cutoff. Use completed regular-season prefixes through weeks 4, 8, 12
and 18 of 2024 and weeks 4, 8 and the entire archived 2026 prefix.
Cut before forming player cohorts, team sets and opportunities.
The historical joins are retrospective. These are consumed data for
a participation diagnostic. No new validation outcome, scoring holdout
or post-archive source is requested. Reconcile the full 2026 population
with the known 57 QBs, 122 games, 8,996 linked dropbacks and 23 existing
single-team exposure proofs.

## Outer bounds for each QB

Use the existing [QB method](METHODOLOGY.md). Require three participated
games and at least ceil(multiplier × max(50, 14 × G)) unique QB plays
at all three predeclared multipliers 3/4, 1 and 5/4, evaluated separately.
G includes missed games during stints. A bye contributes no game.
Keep known participants in the analysis even if their only QB event
was a single dropback.

* Require a consistent unambiguous QB role across observed roster rows
  and joined appearances in the prefix. Flag role or identity problems
  separately. A weekly status cannot establish a missed game or stint.
* A clean observed offensive appearance with a QB join establishes
  participation and makes that team game mandatory. A target alone
  establishes participation but adds no QB opportunity. The lower count
  uses clean modeled dropbacks and non-kneel carries. A scramble is one
  event. Trust canonical clean identities within the supplied ledger.
* The upper count additionally allows every ambiguous, unclassified,
  aborted or context-incomplete offensive event to be a QB opportunity
  once for that player on that side. This is deliberately generous.
  Never convert a missing actor into an actual play, and never sum
  these player-specific extremes as though they occurred jointly.
  This exercise assumes the schedule and pass/run ledger cover the
  declared cohort. It cannot repair absent source plays.
* Primary envelope allows all completed games in the prefix. As a
  separate sensitivity restrict possible games to teams the player
  was listed with in the prefix. The latter depends on complete team
  history and cannot certify roster membership. Neither envelope
  assumes a player can play only once per calendar week. At most one
  team game is possible per simultaneous kickoff, even after a trade.
  A mandatory appearance fixes that slot. In optional slots retain
  the largest uncertainty allowance on any one eligible side. Relax
  exact overlap and transaction feasibility among optional slots.
  This enlarges the possible set and can leave more cases unresolved.
  Never use the resulting upper game count as an actual denominator.

Given h mandatory games and their observed opportunities U, a candidate
with h ≥ 3 and U meeting the threshold even at the largest G clears
the workload test throughout the envelope. To bound a shortfall, allow
participation in every selected game. For each G ≥ max(h, 3), add to U
the mandatory ambiguity allowance and the G − h largest optional
allowances. Sorting is exact for the relaxed problem by exchanging a
smaller allowance for any larger unused one. If even the best margin
is negative or no such G exists, record a necessary shortfall. Otherwise
retain uncertainty. The bounds concern workload only. Keep the prior
denominator proof unchanged, including its explicit missingness reasons.
No conditional result changes eligibility, fitting or admission.

## Verification and decision

Check the sorted extrema against exhaustive choices on small artificial
schedules. Test simultaneous games, trades, byes, late entries, absences,
role changes, ambiguous plays, scramble deduplication, cutoff isolation,
invalid identities, duplication and rounding at grid boundaries. Verify
the thresholds against the production qualification function. For each
existing proof compare the bounds against its observed workload decisions.
Any contradiction, counter violation, nested-envelope reversal or source
mismatch stops the report. Repeat offline and compare bytes. Report
counts at every prefix and split already proven from unresolved cases
in the final window. No threshold selection or new qualification flag
follows from this study.
