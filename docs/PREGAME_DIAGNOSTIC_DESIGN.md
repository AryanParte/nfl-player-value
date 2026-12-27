# Follow-up on the missing first-unit weight

Frozen December 27 **after** both [original](PREGAME_LOCK_DESIGN.md)
reports. This is a diagnostic on the same data. It cannot confirm a
model, change freshness, establish actual starters or repair the lock.
Reproduce the following outputs before proceeding.

* Prospective report `cf793729dda5ab0104e3ff4c4327853021ce8402ca2179df5a48b820380d3611`
* Historical report `9526ad70569bc9e6e9903093ec13f479be2fd8f12cf855de24c575d87bf7d9d7`

We know that adding the December 5 pair gave 88 instead of 86
valid sides per role, with two stale sides remaining. One prospective
IDL side lacks identity. For each collection pooled across weeks
13–15, break stale age into kickoff minus pair availability, pair
availability minus chart retrieval, and retrieval minus chart time.
Identify cases where even an instantaneous chart at availability
would be stale. Compare gained and lost usable sides, including
changes within the shared set. Split discrepancy counts by whether
chart timestamps matched the retrospective record. For the prospective
identity failure, trace the selected slot and which identifier failed.
No name joins, earlier substitutions, fallback or new receipt.

## From cells to the aggregate positional comparison

With a complete retrospective comparison q only, accumulate verified
pregame weight p **without** renormalizing. Missing mass is u. Compute
the envelope for aggregate total variation after any assignment of u.

* Lower = sum of positive parts of p−q. New weight cannot erase these
  surpluses. Check via (L1(p−q)−u)/2.
* Upper = 1−sum of min(p,q). Additional weight cannot reduce overlap.
  Check via lower + u and against the original cell upper bound.
* These extrema allow arbitrary missing membership and an unseen member,
  so need not be attainable for specific team, role and identity rules.
  Do not fill any identities. Preserve the original report even where
  the envelope is tighter. No comparison if q is incomplete.

Verify mass and both identities within 1e−12. Test against explicit
synthetic completions, including cancellation, all missing, unequal
team usage and a sharp case. Assumptions for translating an upper
bound to fixed additive EP stay unchanged. Report no selected rate
range, point estimate, qualification, order or scoring decision.
Repeat offline and require byte equality. No new outcome analysis.
