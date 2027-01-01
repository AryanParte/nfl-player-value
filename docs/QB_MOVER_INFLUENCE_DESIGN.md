# Locate the observed reversals

December 31, after reading the frozen aggregate comparison and before
examining which observations caused sign reversals. This is a forensic
check on consumed evidence. The [original decision](QB_MOVER_DESIGN.md)
stands. No new model, sample, strata, tuning, power claim or pass rule.

In the 2026 mover result each comparator has one nonnegative deletion
per QB, destination and game axis. Pooled play weighting reverses both
mean directions. The aggregate report alone does not say whether the
same sparse or high-volume observations explain these findings.

* Rebuild the primary window under the committed count, fit and
  prediction hashes. For each of the two paired errors, use direct
  differences of squared prediction errors. Independently reproduce
  the equal-QB and pooled MSE differences and every deletion range
  and nonnegative count within 1e−9. Keep the single empty block.
* For each axis report the number of shared nonnegative deletions.
  For the union of nonnegative cases record the omitted play count,
  affected and completely removed QB counts and remaining differences
  for both comparators. Intersect all those omitted sets. Report how
  many plays, QBs, destinations and games they have in common, along
  with the training and test workloads of the corresponding QBs.
  With no common observations report an empty intersection.
* Account exactly for the equal-QB minus pooled difference as a sum
  over QBs of (1/Q − nᵢ/N) times the QB's mean paired difference.
  Report the share of that signed difference from the QBs in the
  intersection as an additive amount, with the rest shown separately.
  Do not remove them, relabel them as ineligible or change weights.

Publish aggregates without names or individual forecasts. No search
over exposure thresholds, refitting on the test rows or additional
comparisons. Any sensitivity points to a limitation of this evidence.
