# Independent check of the known-offset QB uncertainty floor

December 23, after inspecting the [fixed-design study](QB_SUPPORT_DESIGN.md).
The observed positive lower bound warrants a structural explanation.
This is a check of the **same** archived result on consumed data.
It supplies neither independent validation games nor an alternative
scoring model. Freeze this calculation before running it.

Each observed QB-season and offensive team-season forms a graph edge.
If context, game and defensive offsets are known and repeated noise
averages away, every edge reveals the sum of the QB-season and team
effects. Two allocations preserving all sums must differ by one
common QB shift per connected component, with the opposite shift
on all its teams. Include cold QB-season terms as isolated components.
Hence a within-component QB difference has zero remaining variance
in this idealized limit. A comparison spanning components generally
does not. Keep the original league-wide weights and opportunity counts.

Independently build components from the archived row IDs, without the
projected Gram or its eigenvectors. Let P map QB-seasons to persistent
players, A map QB-seasons to components and t count distinct team-seasons
per component. With both QB precisions equal to p, the marginal covariance
of combined QB effects is (I + P P') / p. The precision of the shifts is

    K = p A' (I + P P')^(-1) A + 400 diag(t).

Each player's combined QB coefficient vector l therefore has residual
variance (l A) K^(-1) (l A)'. Also check the rank of the edge system
as the number of QB-season and team-season vertices minus components.
Repeat all three assumptions and benchmarks and require the original
1e-8 prior-relative agreement on every contrast and exact rank equality.
Stop interpretation if any check fails. Report the number of connected
components represented in 2026 and the count of comparisons that span
components. Test disconnected, connected, shared player across seasons
and cold benchmark examples. No new outcome fit or validation window.
