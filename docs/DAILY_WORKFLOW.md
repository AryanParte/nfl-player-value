# Daily development workflow

The canonical repository is [AryanParte/nfl-player-value](https://github.com/AryanParte/nfl-player-value). Its stable local clone is `/Users/aryanparte/Documents/Codex/projects/nfl-player-value`. The separate Codex development heartbeat is scheduled for **5:00 AM America/New_York daily** when the local execution environment is available. The existing NFL Opponent Intelligence project and its automation are independent and must not be changed.

GitHub is the permanent source of truth. A scheduled run reads current repository state and this roadmap rather than assuming yesterday's task remains unfinished. The November 7, 2026 launch target takes priority over optional features. Recurring costs must remain below $100/month, preferably zero; no purchase or paid service may be enabled without explicit user approval.

## Scheduled start and schedule verification

Preserve the existing automation, `daily-nfl-player-value-engineering`. The owner
reconfirmed **5:00 AM America/New_York daily, starting December 9, 2026**, on
December 8. This continues the local-time recurrence established on December 2.
Older times in dated learning reports, frozen research designs and historical roadmap entries
describe past settings; they do not override this active schedule.

For a scheduled heartbeat, check the current date and time in America/New_York.
If the local date is before December 9, 2026, report an unexpected early dispatch
without acquiring the lease or starting development. On December 9 or later,
if the app wakes it before 5:00 AM, wait until 5:00 AM local time **before acquiring
the repository lease or starting development**, using waits no longer than 60 seconds.
This guard is also in the saved automation prompt. An explicitly requested manual
run may start immediately under the normal lease protocol. The computer and app
must be available; the schedule and guard do not guarantee exact dispatch or
successful execution. Report a missed or blocked run honestly.

For an authorized schedule change, use the app's automation update action and
retain this automation's identity. For an ordinary local-time recurrence, do not
add `DTSTART` or convert the requested hour to UTC. Verify the app's timezone,
saved active rule and prompt, and the scheduler's computed next nominal start and
dispatch in America/New_York. A matching label alone is insufficient. Dispatch
may differ slightly from the nominal start; preserve the early-start guard.
Do not create a duplicate automation or change the other project's settings.
Production refresh has its own independent schedule.

### December 8 readback

The existing heartbeat was re-saved through the app and remains **ACTIVE**, with
the same ID, thread, development instructions and notification policy. The active
scheduler's saved next nominal run is **December 9, 2026 at 5:00:00 AM EST**.
Its planned preparatory wake is **4:57:39 AM EST** that morning; the safeguard
above must wait until 5 AM before development. These are a dated verification
snapshot, not fixed timestamps for subsequent days. The recurrence continues
every day in America/New_York.

The previous recorded dispatch was December 8 at 5:05:32 AM EST. The active rule
was already 5 AM when inspected, so this readback does not establish a new
scheduler defect or guarantee exact future execution. The explicit December 9
start guard prevents an additional scheduled development run on December 8.
No second automation, system scheduling service or production refresh was added.
NFL Opponent Intelligence's automation and repository were left untouched.

## Acquire one lease for the entire run

Before any repository mutation, run:

```sh
cd /Users/aryanparte/Documents/Codex/projects/nfl-player-value
python3 scripts/run_lock.py claim --run-id YYYY-MM-DD-development
```

Retain the returned random `token` privately for the duration of this run. It is a local coordination secret, not a GitHub credential. Do not commit it or include it in reports or PRs. Use the exact returned value when checking ownership:

```sh
python3 scripts/run_lock.py check --token TOKEN_FROM_CLAIM
```

Check ownership before each group of mutations, including fetches, branch changes, edits, Git writes, and pushes. A successful claim persists across separate terminal/tool calls; a short-lived shell process ending does not release it. Keep the lease until tests, review, documentation, push, PR creation/update, and the learning report are complete. Release it in a final cleanup step:

```sh
python3 scripts/run_lock.py release --token TOKEN_FROM_CLAIM
```

The CLI verifies the exact canonical GitHub origin (HTTPS or SSH), then puts the atomic directory lease in Git's common directory. Every linked worktree of this clone therefore shares the lease. Do not create an independent clone to bypass an existing lease. Subagents may perform explicitly delegated work under the parent run's lease; only the owner manages Git operations and releases it. Give subagents disjoint file ownership.

If claiming or checking fails, perform no repository mutation. Read-only diagnosis is allowed. Report a blocked run if another owner is still working; do not produce a filler commit. A lock is advisory and relies on every agent following this protocol. It does not serialize unrelated repositories or limit aggregate machine/account resource use.

## Recovery after an interrupted run

`python3 scripts/run_lock.py status` shows the run ID, creation time, and claim-process ID without printing the token. There is deliberately no expiry or automatic lock stealing. The recorded PID belongs to the short-lived claim command, so its absence does **not** establish that the agent has stopped. Age alone does not establish this either.

If the owning run is conclusively stopped and its token is available, release normally. Otherwise a human operator must first confirm the owning Codex run and any delegated writers have stopped and inspect unfinished changes. Obtain the common directory with `git rev-parse --path-format=absolute --git-common-dir`, then move its `nfl-player-value-development.lock` directory to a unique archival name in that same directory. Preserve the archived metadata for diagnosis; never run an age-based deletion job. Only then claim a new lease. Missing or malformed metadata also requires this recovery procedure; it is not permission to steal a lease.

## Execute one substantial coherent deliverable

1. Claim the lease and inspect `AGENTS.md`, `ROADMAP.md`, current project status, and recent learning reports. Inspect `git status`, branches, and worktrees before doing anything that could overwrite local changes.
2. Check ownership, fetch the canonical remote safely, and inspect recent commits, open PRs, review feedback, and CI results. Do not reset, clean, force-push, or overwrite unfinished work. Do not pull over a dirty tree. Resolve uncertainty about ownership before changing another run's work.
3. Put the scoring model on the critical path. Read `docs/MILESTONES.md`, select a substantial model-centered deliverable, and pause optional infrastructure except concrete blockers. Inspect PR status rather than assuming a pending merge; continue independent modeling work on a coherent branch or documented stack. A missing merge is not authorization to merge or to stop useful model work.
4. Work on a `codex/` feature branch. A modeling deliverable includes implementation, meaningful bounded experiments, failure analysis, justified fixes/alternatives, verification and a documented decision. One component, commit or negative result is not an automatic stopping point. Use multiple reviewable commits and continue through recoverable problems within capacity. Freeze alternatives and validation rules before evaluating new results; never tune on already inspected tests. Keep fitting offline, preserve provenance and distinguish absence from zero.
5. Critically review the actual diff. Check statistical estimands, time leakage, double-counting, source licenses, reproducibility, missing-data behavior, and truthful UI labeling where relevant. Fix discovered defects and rerun affected checks. Do not turn those checks into filler documentation when they are inapplicable to the change.
6. Update the roadmap, project status/next task, and a dated learning report. Commit only reviewed files, push the feature branch, and open or update a reviewable PR. Never merge or push directly to `main`. The initial empty-repository bootstrap is a one-time exception handled during repository creation, not permission for future direct pushes.
7. Report the PR link, verification evidence, unresolved uncertainties, and next priority. Release the lease even after a recoverable failure. If a tool failure prevents release, report the held lease and run ID so recovery can be deliberate.

For active recovery evidence, read [the original rejected comparison](COARSE_WORK_RESULTS.md),
[solver recovery](SVD_REPAIR_DESIGN.md), the [fresh frozen design](REPAIRED_WORK_DESIGN.md)
and its [completed confirmation](REPAIRED_WORK_RESULTS.md).
The November 26 comparison attempted all 1,536 arm-trials and reproduced all 48
objects plus the manifest. Its selection remains none. Consumed solver recovery
is separate evidence, not a revision of that rejection or fresh calibration.

The November 29 confirmation uses one fixed repaired 2,048-point candidate,
128 fresh trials on each of 18 cases, unchanged precision/interval procedures,
and complete failure retention. The [completed results](REPAIRED_WORK_RESULTS.md)
pass all 18 case screens: 2,304 constructions, 2,295 precision successes, nine
retained precision failures and three successfully verified fresh SVD fallbacks.
Both semantic traversals and all 54 objects plus the manifest reproduce exactly.
Do not rerun this completed screen. The separately frozen
[powered study](POWERED_REFERENCE_RESULTS.md) completes 13,824 constructions and
passes all 18 known-answer gates, with 33 precision failures retained and 25
verified SVD recoveries. Both full semantic traversals pass and match byte for
byte; exact read-only replay reproduces all 216 objects plus the manifest.
This frozen study is complete. Do not start a duplicate build or count replay
as fresh trials.

The source-bound [archived consumer and comparison](ARCHIVED_POWERED_RESULTS.md)
now complete all five cases: two pass and three fail precision. Complete semantic
analysis and exact reconstruction of all five objects plus the manifest succeed.
All coordinates, prior variants and benchmark covariance remain in the decision.
The old archive gate still rejects
the new known-answer report. Preserve this rejection and the separate original
failed/interrupted attempts. The [v3 receipt](audits/2026-12-02-archived-v3.json)
records the complete rejection and successful replay. Do not duplicate this
completed execution. The separately frozen [full-family comparison](FAMILY_CONTROL_RESULTS.md)
now completes 512 constructions and is rejected: new-family average error falls,
but curved-family precision is 38/64 and regression coverage worsens. All original objects and the
final manifest reproduce exactly offline; both semantic traversals pass.
Do not rerun or top up that study. The [paired capacity diagnosis](CONTROL_CAPACITY_RESULTS.md)
now completes all 128 shared constructions / 384 paired outcomes. Response8 is
rejected: new-case MSE ratio 1.047944 and curved precision 19/32 and 2/32. Full-pool
precision also fails, so compression/selection alone is insufficient. Retain
the complete evidence. The [fixed cubic comparison](CUBIC_CONTROL_RESULTS.md)
now completes 256 independent constructions / 512 paired outcomes and is rejected:
new-case MSE improves 14.33%, but curved precision is 6/64 and 53/64, below 58/64.
Complete semantic diagnosis passes; exact 257-file reconstruction passes. Do not
repeat or top up that study. Component variance is diffuse on the curved cases;
the shared pilot also considers only primary-prior columns despite all-prior
validation. The [frozen allocation comparison](FAMILY_ALLOCATION_RESULTS.md) now completes
256 independent constructions / 768 paired outcomes. It rejects family_max:
fresh-case MSE worsens 7.30%, curved precision is 0/64 and 5/64, and pilot-loss
improvements reverse on observed coarse variance. Full semantic diagnosis passes;
exact replay reproduces all 257 files byte for byte. Do not repeat or top up the study, promote the
sum diagnostic, tune these objectives further, or automatically add another
polynomial degree. The [conditional integration pilot](CONDITIONAL_AXIS_RESULTS.md)
now executes all 144 profiles. The two fixed rules pass 0 and 25 profiles; only
92 references meet their own verification requirement. Both rules also fail
within the verified set. Do not launch the larger campaign or increase order.
The [unbiased inner-residual comparison](INNER_RESIDUAL_RESULTS.md) now completes
227 shared constructions and retains 29 unattempted storage-stop identities.
It is rejected: complete curved precision is 0/64 twice, and complete-case scaled
MSE is 4.94–5.80 times baseline. The incomplete fourth case is not a coverage or
efficiency pass. Do not fill missing trials or repeat this closed comparison.
Its conservative maximum-record reservation stops scheduling at 163.7 MB under
the frozen 200 MB cap; do not misreport that as exhausting the free-space reserve.
The [amortized feasibility screen](AMORTIZED_CONTROL_RESULTS.md) now completes
all 32 constructions and exact 33-file replay. It is rejected: curved independent
energy ratios are .990591/1.002494 and every geometry fails its worst-coordinate
rule. Do not repeat it or launch its coverage campaign. The separately frozen
[product-kernel screen](PRODUCT_KERNEL_RESULTS.md) now completes all 32 constructions
and exact 33-file replay. Two mixture screens pass, but curved energy ratios
.813731/.807058 fail <=.5. Close this candidate without a coverage study, extra
centers, bandwidth/ridge search or hindsight scalar rescaling. Component error is
diffuse; even the narrow single-scalar diagnostic cannot reach the required gain.
The separately frozen [transport comparison](TRANSPORT_RESULTS.md) now completes
all 32 constructions and exact 33-file replay. Its inverse/Jacobian and analytical
integrals pass, and curved energy ratios improve to .206843/.254877. However,
mixture ratios worsen to 6.563645/6.165612 and prospective work reaches 168,043
versus 160,000. Close this candidate without a coverage campaign, order/basis/
ridge search, target-label routing or budget increase. The separately frozen [protected mixture](PROTECTED_TRANSPORT_RESULTS.md) now
completes all 32 constructions and exact 33-file replay. Verified fitting reuse
brings projected work below 160,000 and curved ratios .256860/.298235 pass.
Mixture ratios 1.206687/1.118025 fail; even hindsight best counts do not remove
that observed variance-proxy loss. Close the fixed blend without a coverage
campaign, retuned weights/distribution or a favorable subset.
[PR #54](https://github.com/AryanParte/nfl-player-value/pull/54) is merged in
`957bdd3` and main CI passes.

The [December 14 training-only screen](TRAINING_SELECTION_RESULTS.md) completes
48 fits. Precision passes but held-out mixture 29 fails. Close this rule without
a coverage campaign. No case labels or saved evaluation samples may train a
selector. The [paired training identity](PAIRED_LOSS_IDENTITY.md) has finite
checks in both covariance directions.
The [December 15 paired study](PAIRED_SELECTION_RESULTS.md) now verifies
both fitted-control equivalence and cost. All eight cases pass the proxy
limits. Two fail actual precision. Close this procedure without retuning
or a coverage campaign. The [within-stratum experiment](WITHIN_STRATUM_RESULTS.md)
then passed its exact checks and failed every aggregate held-out comparison.
Do not repeat it or tune regression coefficients in that fixed basis.
The [gradient comparison](GRADIENT_CONTROL_RESULTS.md) passed derivative
and point-cost checks but failed the per-quantity requirement in two
mixtures. Apply the [Gaussian correction](GRADIENT_TAIL_CORRECTION.md)
to both frozen designs. Preserve the rejection and the one-time archive
probe. The [independent training study](INDEPENDENT_TRAINING_RESULTS.md)
passed its exact checks, variance and precision screen. It missed joint
coverage in three of 32 trials. The [planning calculation](INDEPENDENT_POWER_PLAN.md)
requires 896 independent trials per case across eight shapes. The
[candidate parity check](GRADIENT_PARITY_RESULTS.md) passed. Continue the
[frozen confirmation](GRADIENT_CONFIRMATION_DESIGN.md) on the stable clone
using the committed receipt history and original local evidence together.
Preserve the pilot anchor and four fits. No repeated small screen, interval
change, coordinate selection or archived transfer based on partial data.

After checking the lease and local resources, verify the prefix first.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
PYTHONPATH=src:tests .venv/bin/python -m scripts.gradient_confirmation
```

For each authorized batch, recheck lease ownership and append
`--next N` to that Python command using the exact reported batch count
as N. Only the next unrecorded batch can start. Use at most eight per
subsequent session while time, disk and machine load permit. Stop before
the morning resource window. Do not launch a detached job. Include the
appended lines from `docs/audits/gradient-confirmation-v1.jsonl` in the
review branch. Keep the full evidence outside Git. On a missing receipt,
unmatched local directory, source drift, interruption or replay failure,
preserve everything and investigate before continuing. Never reset the
store. Avoid inspecting partial outcomes. After 112 batches use the
same command without arguments for the final reconstruction.
All numerical coverage, player calibration, qualification and defensive gates
remain required; no score is admitted.
No automatic knot/axis search, sample-budget increase, interval change or relaxed
gate. Neither algebra nor numerical diagnostics certify a player score.
This is distinct from a full tensor or coefficient-solver rerun. Preserve the
unchanged precision/coverage rules, failed references and complete evidence.
Do not select controls from the saved evaluation replicates, top up this study,
relax its limits or repeat the
unchanged powered study. The 192-fit player calibration and observational review
remain prerequisites to admission. Do not create a loop of small confirmations.
Known-answer gates do not guarantee .95 coverage for arbitrary NFL posteriors.
The current source hash covers every package module. Preserve the validated
numerical producer and bind new orchestration separately, or document and test
the exact source compatibility before adding a consumer. Never override a hash
or flip a certificate flag to bypass the legacy gate. A metadata-only change is
not a scientific reason to repeat the entire completed known-answer study.
The model archive still ends November 7 evening; the sealed scoring evaluation has
not run. Operational inspection reads current NFL evidence but does not tune this
numerical study. Defense, qualification and cross-position comparability remain
required, and successful Explorer publication does not certify scoring.

The owner merged #39 at d013d13; three later local repair/evidence commits were
preserved and published through [PR #40](https://github.com/AryanParte/nfl-player-value/pull/40),
based on main 616145c. The owner subsequently merged #40 at `4013bfe` on
November 30 Eastern and #41 at `e24b0b3` on December 1. The archived consumer is
in owner-merged [PR #42](https://github.com/AryanParte/nfl-player-value/pull/42).
The owner also merged the 5 AM documentation in #43, the comparison in #44,
the paired capacity study in #45 at `d68cb55`, and the cubic/timeout unit in #46
at `e30fd85`. Main CI passes; no PR was open at December 6 startup. Normal SSH push works; both preserved
repair and new producer CI pass Python 3.11–3.13 and dashboard/Chromium. Inspect actual PR, review
and CI state each run rather than assuming old push or merge blockers remain.
Never merge or rewrite history yourself. The resumed run followed the documented
lease recovery and preserved the old metadata; age alone remains insufficient.

The [Explorer is live](https://aryanparte.github.io/nfl-player-value/) as of
November 30. Existing main `616145c` completes capture/readiness for 178 games,
real-release browser checks, immutable remote retention, downloaded replay and
Pages publication. A separate live inspection verifies the snapshot and missing
CAVAA scores. Run 46502543228 first fails on anonymous API throttling, then succeeds
on one bounded retry after cooldown; no gate, credential or schedule changes.
Use `bootstrap=false` for future refreshes. December 2 scheduled run 46896576991 succeeds with restored prior evidence,
real-release browser checks, remote replay and Pages. December 4 run 47445316598
retains/replays its candidate but times out during final verification; deployment
is skipped. The owner merged the publisher cap repair in #46. The
[December 18 scheduled run](https://github.com/AryanParte/nfl-player-value/actions/runs/50382611979)
passed both build and publish. Preserve the last valid site and every
freshness and replay gate.
The [production runbook](PRODUCTION_REFRESH.md) records hashes and failure history.
Explorer deployment is complete; admitted ranking publication is not.
The owner changed the existing automation to 10:00 AM America/New_York daily on
December 1, then to **5:00 AM America/New_York daily** on December 2. Preserve its
identity and the current 5:00 AM schedule using the safeguards above.
Use `make check PYTHON=.venv/bin/python`; do not install duplicate dependencies
because system Python lacks the project's development tools.

No zero-likelihood substitution, arbitrary jitter, changed prior or favorable seed
selection is permitted. Preserve negative season values and benchmark covariance.
Recompute failure decompositions from raw replicates in the declared prior-setting
order; sorted JSON keys are not the integrand's functional order.
Do not automatically enlarge primary samples or call reused cases fresh validation.
Weight-based effective counts describe concentration, not independent observations.
Shared conditional code remains a limitation. Exact replay is not calibration;
failed/unattempted trials remain visible. No module is admitted by numerical
coverage or by successful Explorer deployment.
The 64-per-scenario calibration remains unfinished. Keep attempted
failures distinct from unattempted trials, both in the requested denominator;
success-only coverage never certifies the complete study. Preserve the sealed
Week 10 window and saved model versions.
Passing matched-prior coverage or avoiding a severe-undercoverage flag is not
general calibration. Known-variance controls use unavailable synthetic knowledge;
never install their ratios or wider intervals as an NFL uncertainty fix. New
failure-analysis hypotheses require new preregistered draws, not a rerun selected
to improve the previous result.

An independently useful partial milestone is acceptable when genuinely blocked or
capacity-limited, with the remaining work explicit. It is not permission to stop
at a proposal, small component or first failed experiment. Unverified code is not
complete. If identification prevents a defensible ranking, diagnose the failure,
evaluate the bounded alternatives and preserve the defensive workstream. Never
invent a score or relax validation to manufacture progress.

## Learning report contents

Lead each report with the scoring/product milestone: implemented behavior, evidence
that passes, remaining blockers and next concrete action. Distinguish implementation,
software verification and scientific validation. Then explain decisions, concepts,
actual experiments/failures, uncertainty, review focus and PR. Do not optimize or
report success primarily in lines, commits or test counts. No completion percentage
without a measured backlog basis and uncertainty; the previous “60% remaining”
claim is not an established estimate. Never fabricate activity.

## Production refresh is independent

The deployed weekly ranking refresh must operate independently of this Codex development heartbeat. It consumes completed games, records exact source versions/cutoffs, computes reproducible outputs, and preserves prior weekly snapshots. A delayed development run must not stop publication of already validated production models. The merged Explorer production workflow has separate concurrency, retention and publication controls; its hosted retention/replay and live activation are verified on November 30. A subsequent scheduled refresh succeeds on December 2 (run 46896576991). It does not yet publish CAVAA rankings.

The 5:00 AM America/New_York development schedule is separated from the existing Opponent Intelligence 8:00 AM schedule. Distinct repositories, environments, caches, and ports prevent accidental cross-project changes. The time difference reduces routine contention, but a long run can still overlap: inspect active work and defer expensive local fitting when the machine is busy. Never alter the other project's schedule or workspace as a workaround.
## Preserve the active task across interruptions

A heartbeat continues the saved development task. After context compaction, retain
the active deliverable, lease token, branch, unfinished edits and outstanding checks.
Earlier schedule-management messages are historical unless the user sends new
steering. A status question does not cancel authorized development. Never end a
development run with only a schedule confirmation, and never report an unfinished
unit as complete. If a run actually stops, release only its own lease and identify
what remains unfinished.

## October 23, 2026 scheduling exception

The owner requested the October 23 unit immediately instead of at 7:30 PM.
That run is recorded in the October 23 learning report. The existing automation
was updated through the app to start October 24, 2026 at 7:30 PM America/New_York,
retaining its daily recurrence, prompt and target chat. This skips only the
October 23 occurrence; there is no duplicate automation or permanent time change.
The other project's automation was not edited. This note records the exception,
not a recurring instruction to reschedule future runs.
