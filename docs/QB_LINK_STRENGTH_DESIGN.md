# How much play evidence carries the five team differences?

December 30, after the [season study](audits/2026-12-30-qb-season-links.json).
We know the graph, four multi-team QBs, two individually critical games
and one unresolved event. Freeze this explanation before examining
mover workloads, which games carry the links or the unresolved reason.
Use only the same pinned receipts and verified primary population.
No new scoring test or gate.

## Exact diagnostic

Reproduce the first study before using its links. Independently aggregate
the verified play keys by actor, game and team and reconcile all primary
counts and component summaries. Inspect only actor flags and identity
issues for unresolved plays. Report causes without dropping, filling or
reassigning the event. Keep all team and QB identities out of the output.

In this graph each mover supplies exactly one team difference.
Require a forest of two-team links with no parallel edges. Otherwise
stop rather than choosing a path. For each connected unordered pair
take its unique path. For every edge give the mover's plays on the
near team weight +1/n and on the far team −1/n using their respective
counts. Add along the path. Check exactly that every QB's coefficients
sum to zero and team sums are +1 and −1 at the endpoints and zero
elsewhere. This is a contrast of hypothetical play means with all
other offsets known. It does not estimate a player effect.

In a forest these edge totals are forced by the endpoint constraints.
Splitting each over its plays equally minimizes the sum of squared
coefficients by Cauchy–Schwarz. Compute that sum both from play weights
and as the sum of reciprocal leg counts. Report the smaller leg count
along each path, its length, the largest fraction of squared weights
in any one game, and the number of games whose individual removal
disconnects the pair. Check the deletion results against explicit
graph reconstruction for every game. Use squared weights only for
concentration, with no residual model, confidence interval or pass
threshold. Verify synthetic direct, indirect and repeated appearances
and reject cycles. Require two byte-identical offline outputs.

Where support depends on a single game, mark the specific comparison
as fragile in aggregate. If concentration is high do not trim, reweight
or drop that game. Even robust links would not remove the already
observed lack of league-wide identification. Keep the scoring and
numerical decisions unchanged.
