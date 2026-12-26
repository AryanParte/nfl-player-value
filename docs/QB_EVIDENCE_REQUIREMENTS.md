# Which missing facts can change a workload decision?

This is a follow-up to the [December 21 bounds](QB_QUALIFICATION_BOUNDS.md).
The initial result at b1f8049 is consumed. Its full output digest was
`d92ad4d9647545133898d447e8d48ae30e5039dac6b926528c617e93474ae89f`.
At the default rule the league-wide envelope left 19 of 34 unproven QB
denominators unresolved and ruled out enough workload for the other 15.
No new observations, player scores, tests of model performance or policy
changes are part of this diagnostic. Retain every original comparison.

Before computing individual conditional results, fix the following
question. If a separate source established only G, the number of games
during a player's stints, would that decide the workload rule? Evaluate
every possible G in each original envelope. Use dynamic programming to
build a second maximum-opportunity calculation directly from the
team-game choices at each simultaneous kickoff. Keep each mandatory
side fixed. Each optional slot adds either no game or a single side.
For each count retain the maximum union opportunity allowance.
Compare its complete curve against the sorted solution. Reject any
difference, including shifts that do not change the best margin.

For each G classify the workload as clearing under observed minimum
participation and opportunities, short even under maximal participation
and opportunities, or unresolved. Preserve **every** interval of integer
G with the same state. An extra game can initially help by permitting
a third appearance or another possible opportunity and later hurt by
raising the minimum. Never interpolate a transition from just the two
extreme game counts. Check the classifications against all existing
single-team proofs at their recorded G.

Report three mutually exclusive groups for each scenario and multiplier.
If the original envelope has a decisive answer, the workload is already
bounded. Otherwise report whether every G would give a decisive answer
or at least one G could still require game-specific appearance or play
evidence. Role/identity conflicts stay separate. These are statements
about sufficiency of evidence under a relaxation. They neither prove
a stint nor justify a different threshold or a qualification decision.
Repeat the full audit offline. Confirm that removing these diagnostic
fields exactly reproduces the original scientific output.
