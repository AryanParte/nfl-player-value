# NFL Player Value engineering instructions

## Scope and authority

- Canonical repository: https://github.com/AryanParte/nfl-player-value.
- Stable local clone: `/Users/aryanparte/Documents/Codex/projects/nfl-player-value`.
- This product is independent of `nfl-opponent-intelligence`. Never edit that
  project's files, branches, automation, caches, ports, or configuration.
- User approved implementation on October 18, 2026. Target launch: November 7.
- No paid datasets, services, purchases, or paid account upgrades without explicit
  approval. Target near-zero recurring cost; $100/month is a ceiling, not spending
  authorization. Do not create filler commits.

## Scientific contract

Read `docs/METHODOLOGY.md`, `docs/EVALUATION.md`, `ROADMAP.md`, and `STATUS.md`
before selecting work. CAVAA is cumulative 2026 expected points above the
first-unit positional benchmark under comparable observed context. Equal-player
and opportunity-weighted benchmarks are required sensitivity analyses.

Keep benchmark membership independent of leaderboard eligibility. Preserve
negative games and historical weekly publications. No recency discount on the
season ledger. No full play EPA awarded independently to multiple teammates,
arbitrary position multipliers, score-derived eligibility, or invented scores.
Statistical predictions are observational estimates, not demonstrated causality.

Defense is a required workstream: historical information-loss experiment and
Defense Explorer. Unsupported contributions remain missing with reasons, never
zero or fabricated ranks. A position enters the unified leaderboard only after
its measurement and comparability gates pass. Partial on-ball value must be
labeled; targets are not a complete measure of receiving value.

## Safe daily workflow

The existing development automation is scheduled for **5:00 AM America/New_York
daily**, with scheduled development resuming **December 9, 2026** as requested
on December 8. A scheduled heartbeat dated before December 9 must not acquire
the lease or start development. If a scheduled heartbeat arrives early on
December 9 or later, wait until 5:00 AM local time
before acquiring the lease or starting development, using waits no longer than
60 seconds. Follow the schedule safeguards in `docs/DAILY_WORKFLOW.md`; preserve
the automation's identity and leave NFL Opponent Intelligence untouched.

Follow `docs/DAILY_WORKFLOW.md`. Acquire the common-Git-directory run lock before
mutating the repository; retain its token until completion. A manual turn and a
scheduled run follow the same lock. Never remove a lock merely because it is old.
If another owner is active, leave its checkout alone and report the blocker.
Delegated agents operate under the parent's lease with disjoint file ownership.

Inspect status, origin, branches, recent commits, GitHub PRs/reviews/CI and roadmap
before work. Fetch without resetting local changes. Preserve unfinished work.
Use `codex/` branches and reviewable PRs; never merge PRs, enable auto-merge, push
implementation to main, or force-push. The only direct main commit was the empty
repository bootstrap. If prerequisite work is awaiting review, continue a
coherent existing PR or use an explicitly documented stacked PR.

Complete a substantial coherent deliverable, using multiple reviewable commits
when useful. One small component, one commit or one failed experiment is not a
stopping rule. For modeling work include implementation, bounded experiments,
failure analysis, justified fixes/alternatives, verification and a decision.
Continue through recoverable problems within available capacity. Add appropriate tests, run `make check`, inspect
the complete diff, fix defects, rerun affected checks, and update `STATUS.md`,
`ROADMAP.md`, and `docs/learning/YYYY-MM-DD.md`. Commit and push verified work,
open/update a PR and report it. Explain what changed, why, statistical concepts,
verification, limitations, review focus, and next steps. Do not claim checks or
experiments ran when only their design exists.

## Model-first execution reset — November 7

The original launch target was missed. Scoring is the critical path. Pause optional
infrastructure expansion unless it fixes a concrete blocker. Follow the measured
milestones in `docs/MILESTONES.md`; distinguish implementation, passing software
tests and scientific evidence. Do not repeat an unmeasured “60% remaining” estimate
or invent a completion percentage. No percentage without an explicit measured
denominator, weighting and uncertainty.

The next modeling milestone is a defensibly validated, clearly scoped contribution
module with reproducible season-to-date first-unit CAVAA and both sensitivities.
It is intermediate work toward the cross-position product. Defense and Explorer
remain required; unsupported contributions stay unavailable. A pending merge or
hosting access issue cannot block independent modeling work.

Freeze new model alternatives, validation windows, simulation assumptions and
decision rules before inspecting new results. Already examined test outcomes
cannot become a tuning set. Review requirements against the stated observational
estimand; document scientific reasons before changing them. Do not manufacture
passes by widening intervals, relaxing gates or adding complexity. Report milestone
evidence, blockers and next actions before activity counts.

## Engineering conventions

Python batch computation and immutable versioned outputs; React/TypeScript
dashboard. Add complexity only when validated. Current core uses Python 3.11+
stdlib for ingestion/contracts; the optional model extra pins NumPy/SciPy.
Any new dependency must have a documented purpose, compatible license,
and reproducible version policy. Use deterministic seeds for experiments.

Keep downloaded source data and generated artifacts out of normal Git history.
Capture source URL, fetched timestamp, source update time if supplied, bytes hash,
schema, license, game coverage, code revision, model settings and cutoff. Never
silently treat missing observations as zero. Offline tests use synthetic fixtures
clearly labeled as such. Live source audits are separate from offline CI.

Production weekly refresh must run independently of Codex development. Local
development schedules require this computer and the app to be running; record
failures honestly and do not weaken publication checks to meet a deadline.
