# What did the pregame chart actually establish?

December 26. Freeze the design before examining the chart rows or any
new comparison. No scoring release, policy selection, new football window,
continuous posterior fit or use of interim confirmation outcomes.

## Two questions

1. Which first-unit memberships in the consumed November 7 archive can
   we corroborate with chart bytes actually retrieved before kickoff?
   A source timestamp and our receipt time are different evidence.
2. How much do the signed finite-model comparisons depend on the last
   one or two days of chart updates? The public chart is a proxy for a
   normal first unit. A scheduled starter can change. This is a test of
   the proxy, never a search for the cutoff that gives a preferred result.

Use the [November 8 parent](audits/2026-11-08-multiseason.json)
`2e6708b65c30b2da606859aa14726228238082d887d05d76ed870606ef7180e6`,
the same 244 team-games and 57 observed QBs. Use only the six existing
2026 depth-chart receipt IDs through the archive cutoff, enumerated by
source metadata. Include the repeated data version.

- `060eee29172fb79a6020eda4a25fefe9c8e7bff33bc26469954b394e7ae7d1ee`
- `30dffcecbebac4561482ec51b05b68f929cf343f4757f3110b40871d461ca040`
- `802740a9afa46a1aa5519c569a24192cda223fbf20ad8a546efc72f0ac1cad1f`
- `8f95703a3bc7a09d442453e7e6a023da3f81c4ce59dae84e5ae31ad2796f4ef3`
- `ce3331952271741cdfe59502c67b1998d9a5a9bf97c9bf2d26f252193b63b29b`
- `d56a2973407c36a6e742733012658db993446f9ce9e28cfe83b363e575fa4b2f`

## Fixed checks

* Replay the parent, source receipts, exact games and retrospective
  weekly QB role evidence. Recompute the reference using the latest
  whole team snapshot strictly before scheduled kickoff. Also move
  the snapshot selection boundary back exactly 24 and 48 hours.
  For all three retain the 72-hour freshness limit measured at the
  **actual** scheduled kickoff. Never admit an exact-boundary update,
  promote a backup, fill from an older snapshot after a bad selection
  or omit a game. Use the same layout, rank and identity checks.
* For the distinct receipt-based comparison, use only the latest
  receipt whose entire retrieval precedes kickoff. Within that
  receipt require the selected snapshot time no later than retrieval
  of the data and strictly before kickoff. Do not use a later file to
  supply a missing game. Keep missing receipts, stale snapshots,
  invalid cells, changed membership and identical membership separate.
  Report exact timestamp plus membership matches separately. Neither
  absence from our store nor a changed snapshot establishes that a
  chart was unavailable to the public. Weekly roster and game evidence
  remain retrospective even when a chart is corroborated.
* Check QB and each defensive role separately. Compare sets of
  (GSIS ID, ESPN ID) for complete team-games. Require a one-to-one
  identity link across the compared assignments. Distinguish chart
  agreement from proof of a position, play, assignment or credit.
  Compute unweighted counts and the fraction of full benchmark mass
  for each disposition. Give every team equal weight, every completed
  game within a team equal weight and each distinct member of a role
  within the cell equal weight. A chart issue blocks the affected role
  and cell. Leave unresolved mass unallocated. Compute no defensive EP.
* On complete QB windows only, require the existing roster/cohort
  checks and both QB coefficient columns for every positively weighted
  member including zero-opportunity players. Keep the known finite
  fit fixed. Independently reconstruct its three archived benchmark
  means per player from the saved coefficient vector and direct
  contrasts. Reconcile team-game and grouped weights and compare
  equal-player and opportunity-weighted values on the same support
  ignoring explicit zero weights. Fail on a baseline mismatch. Report
  an unsupported alternative with reasons, never renormalize.
* With a complete alternative shift Δ in the mean benchmark EP per
  dropback, compute every player's signed change −nᵢ Δ and the
  corresponding pair changes −(nᵢ−nⱼ) Δ. Verify by direct contrast
  evaluation and by summing the game counts. Report signed movement,
  maximum absolute change, strict sign reversals and pair reversals.
  Count ties separately within 1e−8 EP. Equal-volume pair differences
  must be invariant. Use 1e−8 EP absolute agreement and 1e−12 on
  weight sums. For incomplete alternatives do not report full changes.
* Verify boundary, missingness, role duplication, unequal schedules,
  cold effects, pair/tie and failure controls on synthetic inputs.
  Require byte-identical replay. Keep all outcomes including failures.
  No sensitivity can confer admission, establish a calibrated interval
  or change the declared first-unit benchmark, eligibility, forecast
  window, opportunity ledger or the 192-fit calibration requirement.
