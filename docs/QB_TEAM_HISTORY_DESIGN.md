# How often is another QB observable on the same offense?

January 1, after the [synthetic team measurement check](QB_TEAM_SIGNAL_DESIGN.md)
and before counting this support. A team average containing the focal QB
can adjust away his contribution. Other QBs on that team are a possible
comparison, but their observations already enter the joint model. They
cannot be fed back as independent evidence. This is a feasibility count
on inspected data. No fit, performance analysis or validation claim.

Use the identical roster-verified player/team/game cells and counts
from the [recovery study](QB_CREDIT_RECOVERY_DESIGN.md). Require the
same structure hash. On each observed QB/team/game, exclude every
play by that QB, on every team. On the focal offense count other QBs'
verified dropbacks in three nested views.

* Every game of the season sample including the focal game, an optimistic
  retrospective count only.
* All games except the focal game. These may still include future games.
* Only games in strictly earlier regular weeks. This protects ordering,
  without claiming real-time availability of revised files.

For each view report the number of focal cells and associated dropbacks
with at least one comparison observation, the number of QBs with none,
some or all of their cells supported, and the minimum, median and
maximum counts of other plays, games and distinct QBs across all focal
cells including zeros. Count how many focal cells and dropbacks retain
any support after deleting any one comparison game or any one comparison
QB, separately. Verify these by counting distinct sources. A positive
count is a necessary condition for such a contrast, never sufficient
evidence of exchangeability or reliability. Do not select thresholds,
fill an unsupported cell, alter workload or add scores. All 17,516
focal plays must reconcile in each view. Repeat the report offline.
