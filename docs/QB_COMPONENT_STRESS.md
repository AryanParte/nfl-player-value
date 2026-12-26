# Can a local change alone explain the reversals?

December 24, after the [targeted study](QB_ALLOCATION_DESIGN.md)
reported 12 individual sign and 450 pairwise first-unit reversals.
The highest-volume anchor changed no first-unit signs. Neither result
describes the size of a change localized to one group. This is a
mechanism check on the same consumed finite-grid data. No new estimates,
outcomes, tuning, continuous transfer or admission change.

## Restricted alternative fixed before its evaluation

Keep the same unit cost, posterior, 2026 counts, three weight vectors
and tolerance. Enumerate **all** 2026 QB/team components represented by
a player or any benchmark, including a cold benchmark if present.
For each component g change only its combined QB-season effects and
offset the team's effect. Keep all other combined QB-season effects
fixed, including earlier seasons. Persistent effects may move if
offset by the annual terms. Use both signs for every component, never
selecting a direction for a real player ranking.

For a setting with precision K and residual SD sigma, shift by
±sigma / sqrt(K[g,g]). This is the conditional cost for one group
moving in isolation. The square root of the inverse matrix's diagonal
would permit other components to move. Integrate the scale exactly as
in the original audit. For a target with loadings h, each positive
scenario moves its mean by h[g] times the integrated step. Difference
the two players' shifts **before** testing pair order.

## Failure analysis and checks

For each benchmark report the number of targets reversible by at
least one such scenario. Separate cases possible by shifting a group
containing a compared QB from those possible through the benchmark
alone (a group containing neither compared QB). Report overlap and
the count that required distributed shifts in the wider study.
These are overlapping possibilities, never independent events.
Also report min, median, mean and maximum simultaneous reversals in
one of the enumerated scenarios, using all signs and components.
Keep ties separate, never count a baseline tie as a strict reversal.

Require one-hot group membership minus common weights to reproduce
the archived loadings. For each local shift verify its cost using
the original QB-season membership and persistent-effect adjustment,
and zero change to every play. Require every scenario displacement
to lie within the targeted bound and all local reversals to occur
inside the original reversible set. For equal-volume pairs require
exact cancellation of third-party movement within 1e-8 EP. Test
unequal volume and overlapping reversals on synthetic examples.
Stop on failed checks. Replay offline byte for byte. Evidence of a
local reversal motivates independent evidence on team circumstances,
never an automatic attribution, interval change or new eligibility rule.
