# How long does the formation gap matter?

December 26 follow-up. The [first audit](QB_CHART_TIMING_DESIGN.md)
produced SHA-256 `0d9449102d0d493953ba73db59ab457da4e6db43d0d97dc4a259c1055e6ffd96`.
At 24 hours one missing formation blocks the QB comparison.
At 48 hours two changes move four pair comparisons on the old
finite model. The first audit is consumed. Freeze this diagnosis
before computing any intermediate cutoffs.

On the identical archive evaluate **every integer lead from 0 to 48
hours inclusive**. These correlated settings are a sensitivity analysis
of timing. They measure neither failure probabilities nor player
accuracy. No change to the primary cutoff or benchmark is allowed.

* Index all chart rows by team and embedded timestamp. Find the last
  complete team snapshot time strictly earlier than kickoff minus
  lead using binary search, without examining slot quality. Pass every
  row at each selected time through the existing selector. Cross-check
  its selected timestamps against the index on every team-game and
  reuse the actual-kickoff 72-hour age rule. Verify the complete role
  and QB results at 0, 24 and 48 against the independent unindexed
  first report. Require identical outputs, including issue reasons.
* For each lead, report QB membership differences and issue counts,
  unresolved mass, exposure and signed/pair diagnostics using exactly
  the original rules. Trace the 24-hour missing formation by inspecting
  only group IDs at the selected timestamps for the affected team-game.
  Count the number of affected team-games and distinct defective
  snapshots. Do not repair, interpolate or report partial benchmark EP.
* For complete leads check that swapping the center in the stored
  season means gives the same tie and reversal sets as recomputing the
  weighted benchmark against the coefficient vector. Reconcile counts
  with the existing direct contrast calculation. Record the union and
  intersection of strict reversals across all complete leads, with
  separate ties. Report how many targets change under at least one
  common cutoff and how many can change together. Repeated observations
  of a reversed pair are one comparison.
* Group consecutive hours with identical team-game QB membership or
  issue states and diagnostics. Never infer behavior between hours.
  Verify boundary and malformed-snapshot controls and replay the
  complete audit byte for byte. Retain failures. No new score, player
  evaluation, defensive credit, retuning or admission.
