# What can the ten games tell us about the QB benchmark?

December 29, before new source capture. Continue the
[December 28 observation protocol](PREGAME_FOLLOWUP_DESIGN.md).
The first nine games and their weight audit have been inspected.
The follow-up is a paired source check and a structural diagnostic
on this cohort, never a fresh validation sample for a scoring model.

## Evidence and decisions

1. Reproduce the original pregame lock, the
   [first observation](audits/2026-12-28-pregame-followup.json)
   and the [nine-game weights](audits/2026-12-28-qb-weights.json).
   Preserve all three. Take the first successful December 29 schedule,
   play-by-play, chart and roster receipts under the same rules.
   Retain transport or validation failures. Do not select a vintage
   based on the results.
2. Repeat the prior completion and support checks on all ten games.
   For games confirmed at both cutoffs, compare eligible dropback
   keys and their team and GSIS actor links, plus later-file chart
   membership and issues by role. Separate changed records from games
   newly confirmed, still pending or lost. Do not infer stability from
   unchanged totals. Only the locked ten games enter. No EP, score
   modeling, play result selection, sealed Week 10 evaluation or tuning.
3. Repeat the original weight formulas and roster checks on the complete
   cohort only. Preserve every pregame QB and every positive actor.
   Require the same schedule and all completions, one original listing
   per side, positive denominators, no ambiguous actors or flags,
   same-team roster evidence at QB for every listing and recorded actor,
   and one side per team and per actor. If a gate fails, report it.
   Do not repair the sample by deletion. In that case run the structural
   diagnostic only on the verified earlier nine games and label it
   explicitly. Retain any non-QB actor in descriptive counts. Never
   reassign that actor's dropbacks. Keep the defensive listings, including
   unresolved records, separate from QB coverage.

## Exact structural test

With context and other offsets fixed, suppose each eligible play's
mean contains a QB rate plus an offensive team term. Every observed QB
belongs to one team here. Adding a common amount to all observed QBs
of a team and subtracting it from that team leaves every fitted mean
unchanged. A listed QB with no dropbacks is a separate free direction.
Do not connect a player by a listing alone. This is a simplified
known-offset design for these games. It does not use older games,
fit outcomes or replace the season hierarchy.

For each alternative q (equal positive QB, pooled dropbacks, and
the equal-team split diagnostic) compare to pregame first-unit p.
Use exact fractions. First verify the player weight distances against
the existing implementation. Next project p−q onto the team shifts and
isolated players by summing its coefficients per group. The contrast is
invariant to all these shifts exactly when all projected sums are zero.

For shifts whose joint range is at most one, the largest absolute
change in the contrast is half the sum of absolute group differences.
Check with the overlap formula and exhibit a shift that attains it.
Use zero for every observed team shift in a separate cold-only test
with each isolated player allowed a shift between zero and one.
Cold-only and all-group results overlap and cannot be added. These
unit sensitivities do not prescribe a plausible rate range or bound
actual player effects. Verify zero change on every observed QB/team
link, and that grouping cannot increase the original distance.

For each of the three official weighting rules count positive actors
whose workload times own-minus-average is invariant to the same
unrestricted shifts. Also check every unordered difference of two
such totals. Retain the common benchmark and actual workloads in
the subtraction. Check independently against the original player
coefficients, including cancellation of the benchmark at equal
workloads. Report counts only. These are necessary design checks,
not a classification of individual value. No qualification filters.

Use synthetic known answers for zero-exposure listings, rotations,
unequal volume and disconnected teams. Compare to exhaustive binary
shift assignments on small examples. Require exact algebraic agreement
and two byte-identical offline reports before interpretation. Preserve
all original calibration and admission gates and the blinded study.
