# Project status

## January 2, 2027 — line changes cannot separate QB and offense value

The [line study](docs/QB_LINE_RESULTS.md) found 149 changes within
the same QB and team across reconstructed charts. Only 77 of 480
team-games had a chart archived before kickoff and five corroborated
weekly identities. In that panel, allowing for opposing defenses left
zero identifiable lineman pairs under the within-QB/team specification.
Even perfect line regressors leave all 80 QB totals ambiguous under
each benchmark with unrestricted offense effects.

Keep all scores unavailable. Next freeze a prior-season evidence
experiment with skill changes and a zero current effect control.
The blinded study has 54 verified receipts covering 3,456 of 7,168
trials. Verify the prefix before batch 54. The January 1 scheduled
Explorer build hit HTTP 403 during capture and skipped publication.
The last verified release covers Week 16. See the
[learning report](docs/learning/2027-01-02.md).

## January 1, 2027 — the QB adjustment trades false credit for lost signal

The [paired simulation](docs/QB_CREDIT_RECOVERY_RESULTS.md) on Week 16
workloads found lower false-credit RMSE under unrestricted offense
effects (6.03 to 3.78 EP) but higher error when synthetic QB value
was present (43.53 to 65.29 EP). The direction holds across all three
benchmarks. Adding a team measurement containing the QB signal erased
the simulated benefit of independent evidence. Only 9,949 of 17,516
plays had an earlier-week comparison QB on that offense.

Keep all 17 modules unavailable. Next assess verified line changes
within QB and offense. The independent Explorer remains descriptive.
The blinded numerical study records 3,392 of 7,168 trials. Verify
53 receipts before batch 53. See the
[learning report](docs/learning/2027-01-01.md).

## December 31 — the QB prediction gain reverses under sparse observations

The [mover study](docs/QB_MOVER_RESULTS.md) tested prior-season
coefficients against Weeks 11–16. Among 13 movers the 2026 joint
model reduced equal-QB mean squared error by 0.007542 versus team
and 0.003847 versus removing just the QB term. The first gain
reversed on removing a one-play mover. The second reversed on
removing a different two-play mover. Play-weighted error increased
against both. Neither year met the frozen stability rule. No QB
credit or leaderboard release follows from the prediction study.

Keep all 17 modules unavailable. Next freeze a known-answer check
of cumulative player credit under team-only and portable QB effects.
Verify the 51 blinded receipts before batch 51. The confirmation has
3,264 of 7,168 trials recorded and no verdict. The last verified
Week 16 Explorer has 660 players with scores withheld. See the
[learning report](docs/learning/2026-12-31.md).

## December 30 — cross-team QB evidence covers five team pairs

The [season study](docs/QB_SEASON_LINKS_RESULTS.md) verified all
240 games through Week 16. Four QBs have dropbacks for two teams.
In a fixed-offset design they connect five of 496 team pairs.
Three of the five depend on at least one irreplaceable game.
Across the three benchmarks no individual cumulative comparison
is invariant to the remaining QB/team credit shifts. Keep all
17 scoring modules unavailable.

The blinded numerical study has 3,072 of 7,168 trials recorded.
Verify the prefix before batch 48. Next assess the historical
sample for an out-of-team prediction check before fitting.
The [independent Explorer](docs/PRODUCTION_REFRESH.md) published
December 29. Its live Week 16 snapshot has 660 player rows, all
without CAVAA. See the [learning report](docs/learning/2026-12-30.md).

## December 29 — all ten games confirmed, QB credit still depends on assumptions

The [paired comparison](docs/TEN_GAME_SUPPORT_RESULTS.md) found no
revisions to 650 earlier dropback links. NYG–DET added 71. The
20 original QB listings agree with the later file, and 19 have
recorded dropbacks. All 24 player totals and all 276 pair differences
can move in a simplified QB/team design without changing observed
play means. This holds under all three benchmarks. No scoring module
is admitted. Keep defensive interior identity gaps explicit.

The [blinded study](docs/GRADIENT_CONFIRMATION_DESIGN.md) has
2,880 of 7,168 trials recorded. Verify the prefix before batch 45.
This work builds on PR #70. The local receipts leave the independent
Explorer release unchanged. See the [learning report](docs/learning/2026-12-29.md).

## December 28 — nine confirmed games, ten retained

The [follow-up](docs/PREGAME_FOLLOWUP_RESULTS.md) verified nine
games at the 14:03 UTC checkpoint. NYG–DET was still upcoming.
Both chart versions agreed on all 18 confirmed QB listings. Of
650 dropbacks, 581 linked to the listed QB and 69 to other QBs.
The full 20-side equal-team share is bounded at 79.03–89.03%
conditional on the captured evidence. The unresolved PIT nose
tackle had no roster link. No season weighting or eligibility
rule changed. All 17 scoring modules remain unavailable.

The [blinded study](docs/GRADIENT_CONFIRMATION_DESIGN.md) has
2,688 of 7,168 trials recorded. Verify the prefix before batch 42.
PRs #68 and #69 merged. This new observation is local. Preserve
the independent Explorer release. See the
[learning report](docs/learning/2026-12-28.md).

## December 27 — first-unit evidence before kickoff

We [recorded](docs/PREGAME_LOCK_RESULTS.md) all 20 QB listings
for ten scheduled December 27–28 games before the first kickoff.
One of 20 defensive interior listings lacks a valid GSIS ID.
These are chart assignments. Game completion, participation and
player value remain unverified.

Seven public archives covered 86 of 90 scheduled sides in Weeks
13–15. A separate December 5 capture raised coverage to 88. For
NE–KC the latest retained release was already 76.25 hours old at
kickoff. Keep the 72-hour rule. One valid QB listing differs from
the later record. The aggregate QB weight discrepancy lies
between 1/96 and 1/32 with the local evidence included.
No EP change has been estimated. All 17 modules remain unavailable.

[Blinded receipts](docs/audits/gradient-confirmation-v1.jsonl)
cover 2,560 of 7,168 trials. Authenticate the prefix before
batch 40. This work builds on [#68](https://github.com/AryanParte/nfl-player-value/pull/68)
for timing code and earlier receipts.
The [learning report](docs/learning/2026-12-27.md) separates
the pending numerical decision from the chart evidence.

## December 26 — the QB benchmark is retrospective

The [chart audit](docs/QB_CHART_TIMING_RESULTS.md) reconstructed all
244 QB team-games. Only four had timely supporting charts in the six
historical receipts. One snapshot lacked the offensive formation
and blocked all 16 integer cutoffs from 15 through 30 hours. In 33
complete settings, four of 1,596 pairs changed order and none of 57
signs changed. These are fixed finite-model sensitivities. All 17
scoring modules remain unavailable.

[Blinded receipts](docs/audits/gradient-confirmation-v1.jsonl) now
cover 2,048 of 7,168 trials. Verify the prefix before batch 32.
PRs #62–67 merged on main. The [December 25 Explorer build](https://github.com/AryanParte/nfl-player-value/actions/runs/51849603378)
stopped on missing GB–CHI play-by-play before #64 merged. Publication
was skipped. Verify the next independent refresh. See the
[learning report](docs/learning/2026-12-26.md).

## December 25 — verified QB sensitivity calculations on controls

The [continuous check](docs/QB_CONTINUOUS_CHECK_RESULTS.md) separates
the maximum movement in a mean from the variance of the credit split.
In a synthetic season the first-unit A minus C gap was 0.456 EP. Its
largest movement was 0.349 EP. Substituting 0.548 EP from the variance
would incorrectly suggest a reversal. Both control reports replayed
exactly. All 17 modules remain unavailable. No NFL transfer or score
release took place.

[Blinded receipts](docs/audits/gradient-confirmation-v1.jsonl) now cover
1,920/7,168 trials. Verify batches 0–29 before resuming at 30.
This branch builds on [#66](https://github.com/AryanParte/nfl-player-value/pull/66) for the
component geometry and earlier receipts. [#64](https://github.com/AryanParte/nfl-player-value/pull/64)
remains an independent Explorer repair after the December 22 timeout.
See the [learning report](docs/learning/2026-12-25.md).

## December 24 — same fitted plays can support opposite QB comparisons

The [allocation audit](docs/QB_ALLOCATION_RESULTS.md) reproduced the
November 7 finite-model archive. Reassigning credit without changing
fitted plays could reverse 12/57 first-unit signs and 450/1,596 pair
orders when targeting each separately. Across 64 single-group changes,
at most one sign and 32 orders flipped in a single scenario. These
counts describe a sensitivity family on previously examined data.
All 17 scoring modules remain unavailable.

[Blinded receipts](docs/audits/gradient-confirmation-v1.jsonl) cover
1,408/7,168 trials. Verify the prefix before batch 22. No interim
performance, continuous transfer or reserved scoring evaluation was used.
Review [#62](https://github.com/AryanParte/nfl-player-value/pull/62),
[#63](https://github.com/AryanParte/nfl-player-value/pull/63) and
[#65](https://github.com/AryanParte/nfl-player-value/pull/65) before
this branch. [#64](https://github.com/AryanParte/nfl-player-value/pull/64)
remains an independent Explorer repair. See the
[learning report](docs/learning/2026-12-24.md).

## December 23 — QB allocation remains sensitive to assumptions

The [archived study](docs/QB_SUPPORT_RESULTS.md) reproduced exactly.
Under central fixed variances, unlimited repetitions leave a median
32.93% of current first-unit variance. All 171 comparisons cross
disconnected groups. A separate calculation confirmed the idealized
bound. Fourfold true QB variance reduces median nominal 95% coverage
to 75.42% for this fixed estimator. This is a stress counterexample,
not an estimate of the integrated model's football coverage.
No scoring, interval, cohort, admission or publication change.

[Receipts](docs/audits/gradient-confirmation-v1.jsonl) now cover
1,280 of 7,168 blinded trials. Verify the prefix and resume at
batch 20. This branch follows [#62](https://github.com/AryanParte/nfl-player-value/pull/62)
and [#63](https://github.com/AryanParte/nfl-player-value/pull/63).
The [December 22 refresh](https://github.com/AryanParte/nfl-player-value/actions/runs/51174565575)
timed out in replay. Publication was skipped. The independent
[build timeout repair](https://github.com/AryanParte/nfl-player-value/pull/64)
passed hosted PR checks. Live recovery remains unverified.
See the [learning report](docs/learning/2026-12-23.md).

## December 22 — same-game evidence can hide identity gaps

The [confirmation](docs/GRADIENT_CONFIRMATION_DESIGN.md) has 1,152
of 7,168 recorded trial identities after batches 10–17 reproduced
exactly. Verify [receipts](docs/audits/gradient-confirmation-v1.jsonl)
and resume with batch 18. No interim coverage review or transfer.
No module is admitted.

The [appearance audit](docs/QB_APPEARANCE_RESULTS.md) found three more
QB game appearances in the November 7 archive. None resolved the
denominator for another QB. Keep the 23 existing proofs and 34
unproven cases separate. All 47 historical QB actor disagreements
came from one player-game. Historical defensive credits also disagreed
with some lineups. Weekly listings can guide review but cannot establish
the right identity. No automatic correction, new game, rank or eligibility
change entered the scoring pipeline.

This work builds on [PR #62](https://github.com/AryanParte/nfl-player-value/pull/62)
for the frozen workload bounds and first ten receipts. Review that
prerequisite first. See the [December 22 report](docs/learning/2026-12-22.md).

## December 21 — QB evidence needs narrowed, scoring remains gated

The [frozen confirmation](docs/GRADIENT_CONFIRMATION_DESIGN.md) has
640 of 7,168 trial identities after batches 2–9 reproduced exactly.
[Receipts](docs/audits/gradient-confirmation-v1.jsonl) and local evidence
agree. Resume with batch 10 after prefix and resource checks. Interim
performance stays blinded. No archived transfer, 192-fit player
calibration or module admission followed. All 17 scoring modules remain unavailable.

The [archived workload study](docs/QB_WORKLOAD_RESULTS.md) retained
the 57 QBs and 23 verified game denominators from November 7. Among
the other 34, the default rule remains out of reach for 15 under
the study assumptions. An exact team-game count would settle the
workload question for three. Sixteen could still need specific evidence
about appearances or plays. No eligibility, benchmark or ledger changes.
The deployed Defense Explorer remains separate from a ranked product.
See the [milestone backlog](docs/MILESTONES.md).

## December 20 — two batches verified, uncertainty still unresolved

The [second batch](docs/audits/gradient-confirmation-v1.jsonl) reproduced
exactly. There are now 128 of 7,168 requested trial identities. No
interim rates were inspected. The next batch index is 2. The build and
replay recorded 491 seconds combined while nearly two hours elapsed
on the host clock. High machine load limited further fitting.

A separate [diagnosis](docs/GRADIENT_ERROR_RESULTS.md) of the December 18
screen found that two of three missed candidate coordinates were sensitive
to a single fit. The third showed excess error under every single omission.
Analytic controls had identical expected error variance but materially
different coverage. Retain the frozen gates. No QB transfer or player
calibration has run for this estimator. All 17 modules remain unavailable.
See the [milestones](docs/MILESTONES.md) and [daily report](docs/learning/2026-12-20.md).

## December 19 — numerical coverage study underway

**All 17 scoring modules remain unavailable.** The [lean execution
path](docs/GRADIENT_PARITY_RESULTS.md) exactly reproduced all four test
fixtures and reduced retained evidence from 20.0 to 4.7 MB. The
[confirmation design](docs/GRADIENT_CONFIRMATION_DESIGN.md) and code
were committed before the first fresh trial. Batch 0 has 64 records
and a verified read-only replay. The decision stays pending until all
7,168 requested trials have been accounted for. No interim coverage
estimate or change to the archived QB estimates.

Next verify the [receipt history](docs/audits/gradient-confirmation-v1.jsonl)
against the local store and continue at batch 1 under the
[run instructions](docs/DAILY_WORKFLOW.md). Preserve the three development
misses, all benchmark comparisons and the sealed evaluation. See
[milestones](docs/MILESTONES.md) and the [daily report](docs/learning/2026-12-19.md).

## December 18 — precision screen passed, numerical coverage unresolved

**No scores are admitted.** In the [independent training study](docs/INDEPENDENT_TRAINING_RESULTS.md),
averaging four trained functions met precision in 32/32 synthetic trials
against 18/32 for the original anchor. All four cases passed the
predeclared variance limits. The new intervals contained all known
quantities in 29/32 trials, including only 6/8 on one mixture. Three
tail probabilities missed. The first mass in another mixture had
1.259 times the anchor variance across randomized coarse estimates.

The [power calculation](docs/INDEPENDENT_POWER_PLAN.md) gives 896 trials
per case for eight cases. Before committing that compute, verify a
candidate-only calculation on separate fixtures and measure runtime
and retained bytes. No confirmation, archived transfer, player calibration
or sealed scoring evaluation has run for this method. See
[milestones](docs/MILESTONES.md) and the
[learning report](docs/learning/2026-12-18.md).

## December 17 — gradient calculation verified, estimator rejected

**Scores remain unavailable.** The [paired study](docs/GRADIENT_CONTROL_RESULTS.md)
achieved full numerical precision in 32/32 synthetic fits versus 23/32
originally. Both mixtures failed the 1.10 individual variance limit for
the first prior's normalizing mass (1.171 and 1.185). Randomized coarse
estimates confirm the increase. Replay reproduced all 33 files.

The [Gaussian correction](docs/GRADIENT_TAIL_CORRECTION.md) supersedes
the Student proposal argument in the frozen designs. All 171 archived
QB contrasts matched in the limited derivative and cost probe.
This does not establish archived transfer or validate any player scores.
Next separate random coefficient error from systematic loss on exact
examples with independent training replicates. See the
[milestones](docs/MILESTONES.md) and [learning report](docs/learning/2026-12-17.md).

## December 16 — regression change rejected

**No scoring module is admitted.** The
[within-stratum experiment](docs/WITHIN_STRATUM_RESULTS.md) preserved
the signed integral on exact checks. Held-out variance increased in all
four synthetic cases and numerical precision fell short on both curves
(6/8 and 0/8). All 33 evidence files replayed exactly. On these same
curves, removing the entire available linear control space still leaves
88–89% of the original proxy variance. Stop refitting those coefficients.

Next check whether exact posterior gradients can supply new control
directions within the same solve budget. Preserve existing thresholds,
sealed evaluation, QB ledger, participation rules and defensive requirements.
[PR #55](https://github.com/AryanParte/nfl-player-value/pull/55) and
[PR #56](https://github.com/AryanParte/nfl-player-value/pull/56) merged
during this run. [Main CI](https://github.com/AryanParte/nfl-player-value/actions/runs/49845373438)
passed on `304a7d2`. The [scheduled Explorer publication](https://github.com/AryanParte/nfl-player-value/actions/runs/49746179781)
succeeded independently. See [milestones](docs/MILESTONES.md) and the
[learning report](docs/learning/2026-12-16.md).

## December 15 paired selection — two precision failures

**No ranking is admitted.** The [paired study](docs/PAIRED_SELECTION_RESULTS.md)
clears every held-out variance and cost limit. All 64 synthetic fits complete
and every misplaced endpoint family is rejected. Precision falls to 7/8 on
curves 28 and 32. The required 90% applies separately to each case. Simultaneous
coverage of 63/64 is descriptive. Replay matches all 65 files.

Both failures involve the same upper-tail probability. The held-out proxy
identifies it as the most variable genuine quantity in both fits. The small
tail dominates the measured coarse variance. Close the selector. Next derive
and test a within-stratum control regression on independent exact examples
before considering any new validation window.

Stacked on [PR #55](https://github.com/AryanParte/nfl-player-value/pull/55)
at `f653333`. No scoring window, benchmark, qualification, defense admission,
dashboard or refresh change. See [milestones](docs/MILESTONES.md) and the
[learning report](docs/learning/2026-12-15.md).

## December 14 decision on training-only selection

**All 17 scoring modules remain unavailable.** The [new study](docs/TRAINING_SELECTION_RESULTS.md)
completed 48 synthetic fits and reproduced all 49 files exactly. All 48 met
the numerical precision limits and rejected deliberately wrong endpoint
families. The simultaneous intervals covered every known value in 45 fits.
This small screen cannot certify coverage.

A single reversal on new mixture 29 raised its pooled variance proxy to
1.010270 times the original, above the frozen 1.0 limit. Reject the rule.
Exact finite checks on a separate [paired calculation](docs/PAIRED_LOSS_IDENTITY.md)
show both favorable and adverse covariance. Next compare shared training
responses with direct fitted controls and densities on independent analytical
targets and account for all calls before another freeze. No scoring window,
production model, defense admission or dashboard publication changed.

Main at `957bdd3` includes [PR #54](https://github.com/AryanParte/nfl-player-value/pull/54).
[Main CI](https://github.com/AryanParte/nfl-player-value/actions/runs/49197289470)
and the latest checked [independent Explorer refresh](https://github.com/AryanParte/nfl-player-value/actions/runs/48951098782)
passed. See [milestones](docs/MILESTONES.md) and the [daily report](docs/learning/2026-12-14.md).

## December 13 protected transport — budget passes, mixtures still fail

The [frozen comparison](docs/PROTECTED_TRANSPORT_RESULTS.md) completes all 32
constructions and exact 33-file replay. Verified reuse preserves all original
fitting charges and reduces maximum projected work to 152,340 calls. Curved
energy ratios .256860/.298235 pass; mixture ratios 1.206687/1.118025 fail.
**The candidate is rejected; all 17 CAVAA modules remain unavailable.**

Independent density/control/signed-integral checks and software tests pass.
Posthoc best-count bounds remain worse on both mixtures, so allocation alone
cannot remove this observed variance-proxy failure. These bounds are never used
for estimation or treated as QMC error/coverage evidence. Close the fixed blend
without retuning it. Next derive and analytically verify a training-only
density-weight objective, with complete cost and no case-label routing, before
freezing a fresh comparison. Calibration, participation and defense remain required.

[PR #54](https://github.com/AryanParte/nfl-player-value/pull/54) starts from main
`1c4e9c4`, after owner merges #52/#53. Main CI 48994053586 passes. Local checks
and exact reconstruction are separate from final-head hosted CI recorded in the
PR. See [milestones](docs/MILESTONES.md), [audit](docs/audits/2026-12-13-protected-transport.json)
and [learning report](docs/learning/2026-12-13.md). No NFL scoring window,
deployment, schedule or other project is changed.

## December 12 transport — curved gains, mixture and work failures

The [frozen transport study](docs/TRANSPORT_RESULTS.md) completes all 32
constructions and exact 33-file replay. Curved ratios .206843/.254877 pass the
energy/coordinate screen; mixture ratios 6.563645/6.165612 fail, with all 99
coordinates worse. Prospective work reaches 168,043 versus the unchanged 160,000
cap. **The overall decision is reject; all 17 CAVAA modules remain unavailable.**

Independent inverse, Jacobian, density, signed-integral and regression checks
pass. Fitting weights/scales are stable; the global map degrades both mixture
sampling and the fixed control approximation. Original proposal fitting and map
training are retained in the work projection. No case-label routing, favorable
subset, extra budget or numerical-coverage claim follows.

Next derive a proposal/control representation preserving the physical component
while adding any transported component with a correct full density and known
expectation. Establish genuinely reusable fitting evidence or another justified
cost reduction before freezing fresh diagnostics. This is an unvalidated design
question; player calibration, qualification and defense remain required.

[PR #53](https://github.com/AryanParte/nfl-player-value/pull/53) is stacked on open
#52 at `a4de74b`; main is `baac0dd`. The prior PR's software checks pass, but its
3.11 job times out during artifact upload. This unit gives Python CI 20 minutes,
retaining every check. Hosted follow-up status is separate from local success.
See the [milestones](docs/MILESTONES.md) and [learning report](docs/learning/2026-12-12.md).
No new NFL outcomes, deployment changes or automation changes are included.

## December 11 full-interaction control — curved feasibility fails

The [product-kernel study](docs/PRODUCT_KERNEL_RESULTS.md) completes all 32
constructions, semantic verification and exact 33-file replay. Both mixture
screens pass; curved independent energy ratios .813731/.807058 fail the required
<=.5 limit. Every case passes the <=1.1 worst-coordinate rule and every prospective
work estimate fits below 160,000 calls. **All 17 CAVAA modules remain unavailable.**

Independent scalar/tensor integrals and regression references pass, separately
from scientific feasibility. The remaining curved error is spread across all
eight component slots and genuine CDF endpoints under every prior. Even hindsight
rescaling of this fitted adjustment cannot reach the frozen reduction target.
Close this candidate without extra centers, bandwidth tuning or a coverage study.
The next bounded hypothesis is a training-only nonlinear coordinate transform:
derive its Jacobian, protected support and full work bound on analytical examples,
then freeze its fitting/decision rules before fresh target outcomes. This is not
a validated remedy. Player calibration and observational admission still follow.

[PR #52](https://github.com/AryanParte/nfl-player-value/pull/52) is based directly
on main `baac0dd`, after the owner merged #47–#51, including schedule PR #50.
No unresolved prerequisite merge blocks this work. The [milestone backlog](docs/MILESTONES.md)
and [learning report](docs/learning/2026-12-11.md) distinguish implementation,
software evidence and remaining scoring/defense requirements. No new NFL outcomes
are consumed. The Explorer, independent refresh and 5 AM schedule are unchanged.

## December 10 amortized control — independent feasibility fails

The [frozen study](docs/AMORTIZED_CONTROL_RESULTS.md) completes all 32 constructions
and rejects the fixed component-quantile approximation. Training energy falls
44%–47%, but independent curved-case ratios are .990591 and 1.002494; every
geometry also exceeds the 1.1 worst-coordinate limit. All prospective work fits
under 160,000 calls. Independent numerical tests, semantic checks and exact
33-file replay pass, separately from the failed scientific feasibility screen.
**All 17 CAVAA modules remain unavailable; no usable MVP ranking is admitted.**

Empirical unregularized training floors remain 51.77%–54.78%, close to regularized
residuals. No ridge/knot/axis retry or coverage campaign is justified for this
candidate. Next prospectively assess whether a compact full-interaction control
has a known integral and a useful independent approximation within the work cap.
That is a hypothesis, not a validated fix or permission to expand degree until
something passes. Player calibration, qualification and defense remain required.

This is [PR #51](https://github.com/AryanParte/nfl-player-value/pull/51), stacked on
#49 and its #48/#47 prerequisites. The [milestones](docs/MILESTONES.md) and
[learning report](docs/learning/2026-12-10.md) distinguish software, diagnostic
evidence and unfinished scoring. No new NFL validation window is consumed.

The independent [December 8 scheduled Explorer refresh](https://github.com/AryanParte/nfl-player-value/actions/runs/48208329471)
now verifies both build and publish success on main under the existing timeout
repair. This closes the previously unverified deployment step, but publishes no
CAVAA scores. The 5 AM America/New_York development schedule, local Explorer
pointers, stopped development servers and other project remain unchanged.

## December 8 schedule verification (dated readback)

The December 8 app readback confirmed the existing development heartbeat as
ACTIVE at **5:00 AM America/New_York daily, starting December 9, 2026**.
At that inspection, its next nominal run was December 9 at 5:00 AM EST, with a
preparatory wake at 4:57:39 AM and the required wait until 5 AM. These are historical
verification timestamps, not the next run as of today's status. The identity,
target thread and scientific instructions were preserved; NFL Opponent Intelligence
and production refresh were unchanged. See the [workflow readback](docs/DAILY_WORKFLOW.md#december-8-readback)
and [schedule learning note](docs/learning/2026-12-08-schedule.md).

PRs #47–#49 were open when the schedule was verified; the owner has since merged
them and #51. Resolving schedule-doc PR #50 against that main branch retains the
December 10 modeling decision above. This documentation update runs no new model
study and does not change the automation. Inspect GitHub before choosing new work;
the historical reports below are not instructions to repeat completed studies.

## December 8 randomized inner residual — rejected

The [frozen comparison](docs/INNER_RESIDUAL_RESULTS.md) implements an unbiased
conditional correction and retains 227 completed shared constructions plus 29
explicit storage stops. The candidate has zero precision successes in both
complete curved cases; their baseline counts are 3/64 and 13/64. Scaled MSE is
4.94–5.80 times baseline on the three complete cases. The final new case is
incomplete; its combined efficiency result remains unavailable. All 17 scoring
modules remain unadmitted.

Semantic analysis and replay preflight pass. Exact read-only replay reproduces
all 257 files, preserving all 29 unattempted identities. The storage stop follows a conservative
maximum-record reservation at 163,720,245 stored bytes, not exhaustion of the
separate 200 MB free-space reserve. All original records and skipped identities
remain; no topping up, favorable rerun or relaxed gate is permitted.

Variance diagnosis shows substantial anchor noise after reducing outer samples
by eight. Next freeze a training-only feasibility check for an amortized,
known-expectation conditional control with one target call per evaluation point;
prove the expectation identity and full cost before another fresh campaign.
Do not add inner knots or change axes on these outcomes. Player calibration and
observational review remain required after numerical validation.

This is [PR #49](https://github.com/AryanParte/nfl-player-value/pull/49), stacked
on open #48 / #47. The local Week 13 Explorer pointers and stopped development
servers are preserved. The daily 5 AM automation and other project are unchanged.
No later successful production refresh was observed in the December 8 API check.
See the [milestones](docs/MILESTONES.md) and [learning report](docs/learning/2026-12-08.md).


Updated December 7, 2026 (America/New_York); conditional integration is not
profile-feasible. **All 17 modules remain unadmitted; no usable MVP ranking.**

The [bounded pilot](docs/CONDITIONAL_AXIS_RESULTS.md) implements one-coordinate
normal/Student-t conditioning and completes all 144 requested profiles. The
16-point rule passes none; the 32-point rule passes 25. Only 92 references meet
their own verification limit, and both rules fail within that verified set.
Known density/moment/mixture identities and full semantic reconstruction pass.
Exact replay reproduces all 145 files byte for byte. Software verification is not scoring admission.

Do not launch the broad comparison or increase order. Next freeze one bounded
unbiased inner-residual alternative with analytical accounting, complete fixed
work and fresh known-answer coverage. The observed inner error cannot be hidden
inside an outer Monte Carlo interval. Keep the original precision, priors and
scientific player estimand. [M1–M6](docs/MILESTONES.md) retains the full backlog.

Branch `codex/conditional-axis-study` is stacked on still-open #47 at `a9428d9`;
its exact-head CI passes and it has no reviews. Main is still `e30fd85`. Design
`8c58728` and producer `e628e9b` precede the pilot. The existing 5 AM automation
is unchanged. The owner requested closing ports during this run: no project
server was listening, and none was started. OS Control Center/MEGAsync listeners
were left untouched. Public and built local Week 13 pointers remain intact.

The model archive still ends November 7 evening. The last observed production
run remains December 4's cancelled publisher; a successful run under the merged
30-minute cap is unverified. The deployed Explorer is not a CAVAA leaderboard.

## December 6 full-family allocation (completed history)

Updated December 6, 2026 (America/New_York); full-family allocation is rejected.

The [frozen allocation comparison](docs/FAMILY_ALLOCATION_RESULTS.md) completes
256 independent constructions / 768 paired outcomes. The candidate has precision
0/64 and 5/64 on curved cases versus 58 required, and fresh-case scaled MSE
increases 7.30%. Full semantic diagnosis passes; exact replay reproduces all
257 files byte for byte.
All 17 scoring modules remain unadmitted. There is no usable MVP leaderboard.

Own-prior mass and covariance handling pass independent checks. The sum rule
usually retains original curved-case counts; the max rule changes them but its
pilot improvement reverses on actual coarse variance. Stop further tuning of
these allocation objectives. Next freeze a bounded conditional-integration
feasibility pilot for one variance hyperparameter, including inner-error checks,
fixed target-work accounting and analytic controls before any broad study.
Do not change priors, intervals or the original precision gates. See
[M1–M6](docs/MILESTONES.md) for every remaining product requirement.

The owner merged #46 at `e30fd85`; main CI passed and no PR was open at startup.
[PR #47](https://github.com/AryanParte/nfl-player-value/pull/47) is the review unit;
Design `17a86ec` and producer `64e7573` precede the new experiment.
The existing 5 AM automation is unchanged.
The Dec 4 production timeout repair is merged, but a successful subsequent
production publication remains unverified. Explorer deployment is not scoring
admission. The model archive still ends November 7 evening.

The owner's separate Dec 5 local refresh reaches Week 13: 180 completed games,
22,017 plays and 621 observed players, with unsupported scores still null. Both
local public and built snapshot pointers remain intact. CAVAA's local servers
are stopped. This local refresh is not an updated scoring archive or a new
hosted publication. Other projects and automations are untouched.

## December 5 fixed cubic comparison (completed history)

Updated December 5, 2026 (America/New_York); fixed cubic controls are rejected.

The [frozen cubic comparison](docs/CUBIC_CONTROL_RESULTS.md) completes all 256
independent shared constructions / 512 paired outcomes. New-case scaled MSE
improves 14.33%, but curved precision is only 6/64 and 53/64 against the required
58/64. Every point estimate meets tolerance; 144 outcomes fail with the original
numerical allowance. All failures and adverse marginal coverage remain visible.
Complete semantic analysis passes; exact read-only reconstruction of all 257 files passes.
No scoring module or current MVP ranking is admitted.

The added component diagnosis shows diffuse curved-case variance, not one bad
proposal slot. Training-fit gains do not translate proportionally to integration
accuracy; cubic's worst checked mixture-case errors can worsen. Source inspection
also confirms that the allocation pilot targets only primary-prior columns while
validation checks the complete three-prior family. Next freeze a bounded
full-family allocation comparison with own-block masses and an explicit
sum-versus-worst-coordinate objective at unchanged work. This is a hypothesis,
not a proven cause or permission to promote cubic or increase polynomial degree.
See [M1–M6](docs/MILESTONES.md) for the unchanged scoring/product requirements.

The owner merged #45 at `d68cb55`, with green main CI and no open PR at startup.
[PR #46](https://github.com/AryanParte/nfl-player-value/pull/46) contains the unit.
Design `e9516c5` and producer `bd7cafe` precede the new study. The heartbeat waited
until 5 AM Eastern, then acquired its own lease at 5:01 AM. Existing 5 AM workflow
docs are already owner-merged in #43. No automation or other-project change.

A concrete release failure is repaired separately: December 4 scheduled Explorer
run 47445316598 passes retention/remote replay but times out at the publisher's
20-minute limit during final verification. Deployment is skipped. The cap is now
30 minutes with all gates intact; production regressions pass, while an owner-
merged hosted run must still prove deployment. The last verified live publication
is December 2. Retention is not deployment, and Explorer is not a ranked product.

## December 4 paired capacity study (completed history)

Updated December 4, 2026 (America/New_York); paired capacity study rejects response8.

The [paired control-capacity study](docs/CONTROL_CAPACITY_RESULTS.md) completes
128 independent shared constructions / 384 paired outcomes. Response-guided
selection has new-case MSE ratio 1.047944 (required <= .9) and precision 19/32
and 2/32 on the two curved cases. Full-pool precision is 27/32 and 3/32, so
removing eight-direction compression alone is insufficient. All point estimates
meet tolerance; 126 outcomes fail once the original numerical allowance is added.
The full semantic analysis and replay preflight pass; exact read-only replay
reproduces all 128 objects and the manifest. Hosted checks are recorded separately
in the [audit](docs/audits/2026-12-04-control-capacity.json), independently of admission.

At the hardest checked endpoint, the full-pool training projection residual is
about half the selected8 residual, but remains 88% of the full-pool regularized
residual. Coarse variance still exceeds 99.9%. Next preregister one bounded
nonlinear basis hypothesis with analytic zero-integral checks, fresh validation
and unchanged accuracy limits. Do not promote either tested alternative or
repeat selection/ridge adjustments on these consumed results. All 17 scoring
modules remain unavailable; [M1–M6](docs/MILESTONES.md) retains the product backlog.

This unit is [PR #45](https://github.com/AryanParte/nfl-player-value/pull/45),
starting from owner-merged #44 (`ad35ee2`), with green main CI. The frozen
design is `f6dedd5`; numerical producer is `84cc327`. The scheduled heartbeat
waited until 5:00 AM Eastern and acquired its own lease at 5:00:48 AM. The
existing 5 AM workflow documentation is already owner-merged in #43; no automation
or other-project setting changes. Scientific failure is not scoring admission.

## December 3 full-family comparison (completed history)

The [frozen full-family comparison](docs/FAMILY_CONTROL_RESULTS.md) completes all
512 constructions. The candidate reduces new-family scaled MSE by 18.7%, but its
new curved family has only 38/64 precision successes (comparator 39/64). The frozen
90% requirement fails. Regression-target coverage and error worsen, including
55/64 simultaneous coverage on target 16. No threshold, interval, prior, sample
budget or admission flag changes. All 64 original objects reproduce byte for byte after a metadata-only repair;
a subsequent read-only replay reproduces those objects and the final manifest.
Complete semantic diagnosis and hosted CI for all numerical/diagnostic code pass.

Next, freeze a bounded training-pool capacity/response-fit diagnostic to separate
loss from eight-direction compression from affine-feature approximation error.
Do not repeat this rejected comparison or advance it to a powered/archived gate.
Player calibration, participation and observational attribution remain required;
all 17 CAVAA modules stay unavailable. See [M1–M6](docs/MILESTONES.md).

The owner merged #42 and the 5 AM workflow documentation in #43. This unit is
[PR #44](https://github.com/AryanParte/nfl-player-value/pull/44), based on main
`9f4660e`. The December 3 heartbeat arrived early and waited until 5:00 AM Eastern
before acquiring the lease at 5:00:50 AM. Readback verifies the existing automation
is ACTIVE, with next nominal start **December 4 at 5:00 AM Eastern** and planned
wake at 4:55:31 AM. The existing early-start guard prevents starting development
before 5 AM. No automation or other-project setting is changed.

## December 2 execution and scheduling history

The December 2 heartbeat began at 09:58:44 UTC (04:58:44 Eastern), froze design
`7f0eb4c`, and stopped after context compaction with an incorrect schedule-only
reply. Three unverified scripts and its own lease were preserved. The manual
continuation retains that same ownership and completes the five-case study,
failure diagnosis and exact reconstruction; the initial interruption is not
counted as a separate successful unit.

The subsequent scheduling repair preserves the existing automation and sets it
ACTIVE at **5:00 AM America/New_York daily**. The prior anchored recurrence
calculated a nominal 10:00 UTC start despite the requested 10:00 AM Eastern
label. The app update replaces it with an unanchored local-time recurrence.
Readback on December 2 verifies the next nominal start as **December 3 at
5:00 AM EST** and the app wake as 4:59:23 AM EST. The saved prompt and
[workflow](docs/DAILY_WORKFLOW.md#scheduled-start-and-schedule-verification)
require an early heartbeat to wait until 5:00 AM before acquiring the lease or
starting development. This verifies configuration, not future execution.
The documentation follow-up changes no automation or other repository.

## Current scoring milestone

The November 7 target was missed. **No CAVAA module or MVP ranking is admitted.**
All 17 registry modules remain unavailable. Scoring remains critical; optional
infrastructure is paused. See the concrete [M1–M6 backlog](docs/MILESTONES.md).

The [powered known-answer study](docs/POWERED_REFERENCE_RESULTS.md) completes all
13,824 requested constructions; every one of 18 cases passes the frozen gate.
13,791 trials meet precision, with all 33 failures retained: 25 after remote-mode
discovery finds one mode, and eight curved-target endpoint-tolerance failures.
All 25 fresh SVD failures recover through the verified secondary driver; one
recovered trial misses simultaneous coverage despite meeting precision. Both
full semantic analyses pass and match byte for byte. **Exact read-only reconstruction
passes for all 216 objects plus the manifest**, with unchanged numerical source.

The lowest simultaneous coverage is 718/768 (one-sided exact lower bound 91.83%).
The lowest marginal is 714/768, with pointwise exact 95% interval 90.93%–94.67%.
It clears the frozen family-adjusted test, not a guarantee of nominal .95 coverage
on every target. The report's `known_answer_validation_passed` is true, while
`numerical_certified`, `ranking_ready` and `nfl_data_used` remain false.
No gate, interval, prior or randomization was changed after results. The earlier
rejected budget comparison remains rejected; no favorable retries or top-ups.

The [source-bound archived comparison](docs/ARCHIVED_POWERED_RESULTS.md) now has
a tested adapter in [PR #42](https://github.com/AryanParte/nfl-player-value/pull/42).
Its first five cases all fail the mass pilot and reproduce exactly. A separately
frozen fixed log-density scale repairs that arithmetic defect. The second attempt
is stopped before any case result after a synthetic reproduction exposes a
cache-accounting assertion; all five cases remain explicitly unreported.
Producer `42bbe21` enforces exact requests = actual solves + observed cache hits
and completes the separately frozen v3 study: two cases pass, while real QB,
continuous hierarchy and fixed-year-change cases fail numerical precision.
Every point discrepancy is inside tolerance, but numerical allowances are too
large; no confidence set is wholly outside its tolerance band. Complete semantic
analysis passes, and all five objects plus the manifest reproduce exactly.
A tested saved-replicate diagnostic finds virtually all variance in the failed
cases' worst checked coordinates in
the coarse integral, with little benefit from the current controls. The 192-fit
player calibration and observational admission remain blocked. The validated
package is unchanged; the old archive consumer still rejects the new known-answer
report, while the separate adapter verifies its exact pinned evidence.
The [complete v3 receipt](docs/audits/2026-12-02-archived-v3.json) records the
182,788,530-byte inventory, decisions, build/replay timings and variance analysis.
Both scientific rejection and non-admission remain explicit. Local `make check`
and hosted Python 3.11–3.13/dashboard CI pass for the complete code `435f684`.

Original model/prediction hashes are verified unchanged: 57 QBs / 122 archived
completed 2026 games / 8,996 dropbacks, 37 first-unit members, 57 sensitivity members
and 38 negative first-unit estimates. Training uses 48,776 dropbacks across 2024–26
without adding historical-season points. The archive ends November 7 at 20:41:17
Eastern; evidence cutoff is 2026-11-08T02:47:32.067979Z. This is not current live
coverage. All three benchmarks and cumulative nonduplicated accounting persist.
Season-fitted effects allocated across game opportunities are not separately
identified causal game effects. The scoring inputs remain archived and the sealed
Week 10 score evaluation has not run. Operational inspection reads current NFL
evidence; that is not model validation or complete football-outcome blindness.

## Other product milestones

M3 remains 23/57 proven narrow QB participation denominators. Thirty-two lack
full-team-game participation and two lack one-team windows. Missing evidence is
not ineligibility; qualification remains independent of benchmark membership.

M4 retains the required defensive information-loss experiment and Defense Explorer:
131 games / 15,803 plays / 895 defenders; residualized rank 856 versus 193 after
aggregation. November 30 metadata has no 2026-named asset among 46 in the checked
participation release. That is one feed's metadata, not universal absence or
verified game coverage. Permitted lineups, roles, calibrated uncertainty and
cross-position comparability remain unfinished. No defensive score is invented.

M5 includes React/TypeScript availability, explanations and provenance. No admitted
leaderboard or ranked history exists. A scoped intermediate QB module does not
replace the cross-position objective; unsupported contributions remain unavailable.

## Deployment and execution state

December 2: [scheduled production run 46896576991](https://github.com/AryanParte/nfl-player-value/actions/runs/46896576991)
succeeds on main `e24b0b3`. Its jobs verify the real release in Chromium, retain
and independently download/replay the immutable package, recheck readiness and
publish Pages. This is the first subsequently observed successful scheduled
refresh, separate from the interrupted local development run. No new direct live
browser inspection or scoring admission is claimed.

**November 30: the [Defense Explorer is live](https://aryanparte.github.io/nfl-player-value/).**
The existing production workflow on main `616145c` completes hosted build,
actual-release browser checks, immutable release retention, remote download/replay,
final freshness verification and Pages publication. Its 21:13:51 UTC cutoff
reconciles 178 completed games, 21,773 included plays and 621 observed players.
A separate live browser inspection confirms that snapshot and explicit missing
scores for all 17 unadmitted modules. Eighteen role cells remain unresolved.
This is an exploratory product milestone, not the requested MVP leaderboard.

[Run 46502543228](https://github.com/AryanParte/nfl-player-value/actions/runs/46502543228)
first fails on an anonymous GitHub API rate limit before readiness. One bounded
retry after the cooldown succeeds without code, gate, credential or schedule
changes. The retained 51,536,247-byte release archive has SHA-256
`6d796f46de6cfc46d012cb3f2488d5637b019e27c007d6e2c23f4e7de27e2b94`.
See [the runbook](docs/PRODUCTION_REFRESH.md) and
[operational audit](docs/audits/2026-11-30-operations.json).
Future refreshes use `bootstrap=false`; a subsequent scheduled success is now
observed on December 2. The Tuesday/Friday 16:17 UTC workflow configuration is
unchanged. Preserve the last valid site
when later readiness checks fail. Shared-runner API throttling is a measured risk.

During the November 30 unit, the owner merged
[PR #40](https://github.com/AryanParte/nfl-player-value/pull/40) at `4013bfe`.
The owner then merged [PR #41](https://github.com/AryanParte/nfl-player-value/pull/41)
on December 1 at `e24b0b3`. [PR #42](https://github.com/AryanParte/nfl-player-value/pull/42)
contains the separately source-bound archived consumer. No agent merge,
force-push or discarded work. The new powered-study producer `c221224` passes
local `make check` and hosted CI: Python 3.11–3.13 plus dashboard/browser checks.
A later documentation-head CI job is cancelled near its ten-minute cap after
all 581 Python 3.12 tests pass; numerical-library threading is now bounded to one
thread in CI. Hosted run 46546285873 then passes all four jobs; Python 3.12
tests take 331.210s, down from 570.924s on the earlier runner. The ten-minute
limit and assertions stay fixed. Results-head run 46557166248 also passes all
four jobs. The numerical study and exact reconstruction are complete; software
verification is not scientific admission. The design was committed before draws
and the numerical source stayed fixed through both executions and analyses.

Raw research stores and required parents remain local; numerical replay is not
durable remote retention. The deployed Explorer closure is retained separately.
Operational capture reads current NFL evidence, but those data do not enter the
synthetic study or model tuning, and the sealed scoring holdout is not evaluated.
No new dependency, service cost, purchase, automation change or other-repository
edit. The owner subsequently changed development to 10:00 AM America/New_York
daily on December 1, then to the current 5:00 AM schedule on December 2.

## Earlier measured evidence (unchanged archives)

| Season/window | Compared role-players | Complete benchmark roles | Narrow exposure proven | Participation passes at 0.75× / 1× / 1.25× |
| --- | ---: | --- | ---: | --- |
| 2025 Week 6 | 444 | QB/RB/WR/TE | 169 / 444 | 162 / 150 / 139 |
| 2025 Week 10 | 64 | QB | 125 / 490 | 121 / 115 / 108 |
| 2025 Week 14 | 70 | QB | 106 / 536 | 104 / 102 / 98 |
| 2025 Week 18 | 79 | QB | 70 / 575 | 70 / 68 / 67 |
| Archived 2026 Week 3 | 407 | QB/RB/WR/TE | 221 / 407 | 164 / 143 / 112 |
| Archived 2026 Week 6 | 463 | QB/RB/WR/TE | 163 / 463 | 158 / 146 / 130 |

Participation totals include all four roles and remain independent of benchmark
coverage and model admission. None is a qualified main-leaderboard player.
Missing/ambiguous first-unit slots for ARI in `2025_07_GB_ARI` block the complete
RB/WR/TE populations in later historical windows; they are not silently omitted.
The largest 2026 Week 6 primary-setting benchmark difference is 0.54 EP, while the
largest per-player range across the declared penalties is 87.14 EP. This strong
regularization dependence and the selective exposure subset prevent an admission
claim. Conditional intervals now have measured calibration failures under the
declared stronger-signal scenarios. Maximum per-play reconstruction
error across all fits is 1.78e-15 EP, which verifies arithmetic, not attribution.
The first-unit benchmark, penalty 1000 and provisional eligibility rules are
unchanged. The experiment adds no public scores or new live game coverage.

The October 26 roster join exactly replays with network calls blocked. The 2025 archive has
46,849 weekly rows (44,697 regular season); 5,323 of 5,347 observed offensive
player-game rows have a directly interpretable source position. The 2026 archive
has 17,606 weekly rows; 1,814 of 1,819 offensive player-game rows resolve. The
remaining 24/5 use broad position labels and stay unresolved. No matched
team-game is missing all roster rows, which does **not** certify complete stints.
29 historical roster rows have missing GSIS IDs and remain unlinked.

All weekly roster evidence was retrieved retrospectively. Its October 26 evidence
cutoff does not advance either archived game cohort: 2025 retains 272 games /
32,813 plays, and 2026 retains the 93-game / 11,441-play Week 6 snapshot below.
Unobserved offensive workloads stay null, and that upstream roster payload makes
no denominator/admission claims. The new selected exposure diagnostic is separate.
That earlier exposure unit did not refresh the completed-game inventory.

The previously staged 2026 view has 93 completed games, 11,441 included pass/run
plays, 32 teams and 518 players through Week 6. Its fixed cutoff is October 22 at
23:50:38.680415 UTC; this is an archived snapshot, not November 6 live coverage or
the new unpublished candidate.
Recorded credits total 425 sacks and 130 interceptions. Four additional flagged
sacks remain unallocated. There are 92 players without a verified chart role,
one unresolved roster name and ten blocked defensive team-game-role cells:
six IDL, two CB and two S. The separate LS issue is outside the defensive view.
All 186 chart team-games use retrospectively retrieved evidence.

These are event/chart observations, not individual value estimates. No snap
fractions, games-played denominators or pressure rates are inferred. Every player
has null CAVAA and snaps; team EPA is kept separate and negative team outcomes
remain visible. Qualification and the first-unit/equal-player/opportunity-weighted
contrasts are not calculated here. No position is admitted to the MVP leaderboard.

The October 24 bounded historical experiment remains unchanged: 243 games /
29,297 plays, no reliable defender increment over team/context prediction, and
residualized defender rank falling from 922 to 301 across 951 columns after
aggregation. See [the prior audit](docs/audits/2026-10-24-defensive-model.json).
The richer model is not ground truth, and the degraded historical view is not
verified live-feed coverage.

The earlier recovery unit passed `make check`: 373 Python tests, 27 frontend contracts,
Ruff/adopted formatting, TypeScript, production build, compile and whitespace.
The full real-source recovery and variance control replay with HTTP forbidden.
Earlier production browser rehearsals remain documented in their dated audit;
that earlier modeling run did not include a new hosted deployment check.
Hosted CI for that earlier PR is recorded in its learning report. Existing coverage remains
informational, not a fresh coverage measurement.

## Next highest-priority unit

Preserve the completed full-family allocation rejection and exact evidence. Own-
normalizer sum allocation barely changes curved-case counts; max allocation changes
counts but worsens error. Stop further count-objective and polynomial-degree tuning.
Next freeze a bounded conditional-integration feasibility pilot for one variance
hyperparameter, with an independently chosen dimension, explicit inner quadrature
bias/error accounting, analytic known answers and the unchanged target-work cap.
This is distinct from the existing analytic Gaussian coefficient integration and
rejected full tensor rules. Do not launch a broad study unless those controls pass.
No current evaluation draws select the successor, no top-up, widened interval,
changed prior or relaxed precision gate. Player calibration (192 fits), qualification,
defense and observational admission remain required; sealed Week 10 scoring has
not run.

The Explorer bootstrap, remote download/replay and live-site verification now
pass. The December 2 scheduled refresh verifies restoration of the previous candidate.
The December 4 publisher timeout is a later operational failure; its bounded cap
repair awaits a main run. Pages setup and PRs #18/#19 are no longer blockers.
Preserve freshness, completion and last-valid-publication safeguards. Weekly
production refresh remains Tuesday/Friday at 16:17 UTC, independently of the
5:00 AM America/New_York development automation. No paid service is required.

## Unfinished release gates

Hosted Explorer retention, remote replay and live deployment are verified on
November 30. The December 2 scheduled refresh is verified. December 4 retention/replay succeeds,
but publisher timeout skips deployment. The cap repair is owner-merged in #46;
a successful subsequent production run remains unverified. Ranked publication remains unverified.
Preserve all original/corrected release packages; their current/prior Explorer
closures do not retain every research store. The 128 MiB archive bound
requires a reviewed growth strategy if exceeded. Administrative deletion and
out-of-band deployment remain outside the workflow's guarantees.

Calibrated player uncertainty, general exposure/stints, defensible attribution,
cross-position admission and ranked/history views remain incomplete. Defense
requires permitted workload sources, live-like missingness, verified roles,
additional seasons and absence/uncertainty evidence. Do not convert event counts
into scores or tune on the already observed evaluation outcomes. An exploratory
website does not satisfy the original MVP-ranking objective.

## December 12 manual PR #52 CI repair

PR #52's Python 3.11 tests, coverage and syntax passed in run 48763582111,
but the 15-minute job cap cancelled coverage-artifact upload. Python 3.12,
3.13 and dashboard passed. The 20-minute Python job allowance already verified
in PR #53's run 48962869734 is now backported, keeping every check and scientific
gate. Local `make check` passes. PR #52 requires its own follow-up hosted
verification; the final commit's result is recorded in the PR. See the
[manual repair report](docs/learning/2026-12-12-pr52-ci.md). No scoring,
publication, schedule or other-project changes are part of this repair.
