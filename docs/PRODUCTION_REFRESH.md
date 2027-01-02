# Explorer production refresh

## January 2 capture recovery

[January 1 run 53208031272](https://github.com/AryanParte/nfl-player-value/actions/runs/53208031272)
restored the previous candidate and stopped with HTTP 403, rate limit
exceeded, in the capture and build step. Publication was skipped.
That log did not identify the request. Release metadata is the
GitHub API dependency exposed to the anonymous rate limit during
capture. The previous successful release remains the last verified
snapshot described below.

On the canonical main workflow the capture step now passes its existing
read-only job token as `EXPLORER_METADATA_TOKEN`. The CLI removes this
variable before running git or build tools. Only the initial HTTPS
request for a registered nflverse release tag gets an authorization
header. Assets, license files and redirects use public access, including
redirects to the same host. Ordinary local capture stays anonymous.
No token is required for offline tests or replay.

Historical experiments check the digest of every Python file under
`src/nfl_value`. An initial in-package transport change broke those
checks. The standalone `scripts.explorer_capture` process instead
binds the production CLI's capture reference for one build and restores
it on exit. It uses the original capture function's fetch argument.
The read limit, source registry, offline replay, provenance and existing
package digests stay intact. Keep this adapter single-use. When a new
scientific package version is deliberately validated, prefer making
the fetch argument explicit on the build entry point.

On an HTTP failure check the source kind, stage, status and any exhausted
quota indicator. No anonymous retry follows an authenticated failure.
No failed capture can advance the release. Check the next independent
run for successful capture, readiness, retention, replay and Pages before
claiming recovery. The workflow schedule, privileges, admission checks
and development automation are unchanged.

## Verified publication history

The `Refresh and publish Defense Explorer` workflow implements independent
source capture, verification, release retention and GitHub Pages deployment.
It is **Explorer-only**: observed events, team context, missingness and the pinned
17-module non-admission registry. It does not calculate or publish CAVAA rankings.
The first-unit benchmark, cumulative ledger and scientific admission requirements
are unchanged. A successful deployment cannot substitute for attribution evidence.

## Activation and access

**December 30 verification.** The [December 29 scheduled run](https://github.com/AryanParte/nfl-player-value/actions/runs/52625273589)
on main `c1e97cb` passed restore, real-release Chromium, remote
retention, independent download and replay, and Pages publication.
The [retained release](https://github.com/AryanParte/nfl-player-value/releases/tag/explorer-2026-49b00963a1ea2d2081798350f67d630c51f820998719036e38bda4cdccffd587)
and the live Explorer snapshot have distinct identifiers.

We downloaded [the live pointer](https://aryanparte.github.io/nfl-player-value/data/latest.json)
and verified the SHA-256 of the referenced bytes against
`6a1842ab673ef403bab02ee4ca744c9ab6fa5e4e7ad586320421efb597a6df31`.
The snapshot at 22:26:01 UTC December 29 covers Week 16, 240 games
and 660 player rows. All rows have null CAVAA and ranking readiness
is false. Nine flagged sacks remain unallocated. The independent
refresh recovered after the December 25 source gap. No manual
deployment or schedule change was needed.

**December 2 verification: the [Defense Explorer is live](https://aryanparte.github.io/nfl-player-value/).**
[Scheduled run 46896576991](https://github.com/AryanParte/nfl-player-value/actions/runs/46896576991)
succeeds on main `e24b0b3`. Its build restores the previous retained candidate and
passes real-release Chromium tests; publication passes readiness, immutable remote
retention, independent download/replay and Pages. This is a subsequent observed
scheduled refresh, not a new local live-page inspection or an admitted ranking.

**November 30 bootstrap and live inspection:**
[Run 46502543228, attempt 2](https://github.com/AryanParte/nfl-player-value/actions/runs/46502543228)
passes build and publication on existing main `616145c`. Its unchanged readiness
gates reconcile 178 completed games at `2026-11-30T21:13:51.430788+00:00`, with no
blockers. The real-release browser checks, immutable remote retention, downloaded
archive replay and final current-time verification all pass. A separate live
browser check confirms the loaded snapshot: 21,773 included plays, 621 observed
players, 18 unresolved role cells and all 17 CAVAA modules explicitly unadmitted.
The website is an archived observed-evidence Explorer, not an MVP leaderboard.

The first attempt fails before readiness on GitHub's anonymous API rate limit.
One bounded retry more than an hour later succeeds without code, credential,
permission, schedule or gate changes. The rate-limit failure is retained as an
operational risk; source capture errors before readiness currently lack a
structured diagnostic artifact. Do not repeatedly retry a persistent failure.
The successful 203,211-byte diagnostic ZIP is independently hash-verified as
`12c3086662b76ec49c90be5af7ad5663d282285844959d9b43a608e23d706d59`.

The first public prerelease retains the 51,536,247-byte archive with SHA-256
`6d796f46de6cfc46d012cb3f2488d5637b019e27c007d6e2c23f4e7de27e2b94`.
The live snapshot is `6c074b7c55ad7347b91119957b457ab9c4f22b2610b06a7159006276c112f176`.
See the [November 30 operational audit](audits/2026-11-30-operations.json).
**Future refreshes must use `bootstrap=false`.** The existing Tuesday/Friday
16:17 UTC production schedule is unchanged and independent of Codex. The
subsequent scheduled success is observed on December 2. Keep prior releases;
a failed future refresh must leave the last valid deployed snapshot available.

Operational capture and live-page verification read current NFL evidence; those
data do not enter the synthetic reference study or model tuning. The sealed
scoring holdout is not evaluated. No numerical pass or admission is inferred from
deployment. The earlier configuration/access and failed-capture history follows.

**November 29 historical state:** authenticated owner access is available through
Chrome. Pages now uses **GitHub Actions**, with HTTPS enforced and the existing
`github-pages` environment allowing only the `main` branch and no tags. No new
workflow, credential, paid service or schedule was created. The historical
signed-out observations below no longer describe this session.

The authorized first bootstrap [run 46320511433](https://github.com/AryanParte/nfl-player-value/actions/runs/46320511433)
uses reviewed main `616145c`. Offline checks and the explicit bootstrap prerequisite
pass. Source readiness then blocks capture-to-candidate progression: 174 completed
games reconcile, but `2026_12_NE_LAC`, `2026_12_SEA_SF` and `2026_12_WAS_ARI` are
started and missing PBP at `2026-11-29T22:58:21.356151+00:00`. Publication is skipped;
no release, deployable candidate or live Explorer is claimed. This is the existing
conservative whole-candidate policy, not a permission to omit started games.

The 6,913-byte diagnostic artifact was downloaded and its GitHub SHA-256 verified:
`6cf73649871a2d625f68609a4c0e0645c0add12de4a11adb30fcd2dec3510a46`.
The PBP asset subsequently changes from its 22:01 UTC version to
`2026-11-30T01:01:17Z`, with SHA-256
`28f7838d17d5bbd3b1f2b1579a853c57dbbf5c5081f05f9680252e811191dcc7`.
That changed evidence justifies one second explicit bootstrap from the same main:
[run 46334034273](https://github.com/AryanParte/nfl-player-value/actions/runs/46334034273).
It passes offline/prerequisite checks, then blocks at cutoff
`2026-11-30T01:20:05.521272+00:00`: 177 completed games reconcile, while newly due
`2026_12_LV_CLE` has no PBP. Publish is skipped again. The new 6,973-byte diagnostic
ZIP verifies against `fd539286cfd04f30d8393a9da68494726fbf67a4c3e64c2b6370f7f42d76c8ab`.
The source's changed timestamp alone does not certify complete candidate coverage.

See the [historical operational audit](audits/2026-11-29-operations.json). At that
point the next action was a bootstrap after complete source evidence; unchanged
coverage could not justify a retry or omission of a pending game. The November 30
success above supersedes that historical retention/deployment blocker. Production
source capture is separate from model validation: these
readiness diagnostics do not update model inputs or evaluate the sealed holdout.

The entries below preserve the prior access and failure history.

PRs #18 and #19 were merged by the owner on November 7; merged main CI passed.
The first subsequent inspection found no production run, a signed-out browser
and a Pages Site not found response. At that check, Pages configuration and
deployment were both unverified. The remaining setup was GitHub Actions as the
Pages source and a main-only `github-pages` environment. The November 29 check
above supersedes that configuration blocker; the November 30 entry records the
subsequent successful deployment.
No custom domain, secret or paid service is required for this public repository.

November 10 access check: the repository API still reports `has_pages: false`.
The in-app browser visibly shows **Sign in** and **No releases published** on the
canonical repository. The local environment has no `gh` executable, and the
connector still exposes neither Pages configuration nor workflow dispatch.
No settings were changed. Authenticated bootstrap remains a concrete operational
blocker; it did not block the independent numerical-reference modeling unit.

November 11 audit: the first observed scheduled
[run 42908770888](https://github.com/AryanParte/nfl-player-value/actions/runs/42908770888)
failed on November 10 at the previous-release restore step: `no retained Explorer;
first manual run requires bootstrap`. Offline regression gates passed; capture
and publication were skipped. This is the intended safeguard before an explicit
first bootstrap, not an ingestion or model failure. The repository API still
reports `has_pages: false`; connector capabilities still lack Pages configuration
and workflow dispatch. Retrying the unchanged scheduled job would repeat the same
blocker. No bootstrap bypass, workflow/schedule change or publication occurred.

November 12 recheck: PRs #21–#24 are merged and `ba353dc` main CI passes.
The same November 10 scheduled run remains the latest scheduled attempt; the API
still reports `has_pages=false`. The connector exposes neither Pages configuration
nor workflow dispatch, and local `gh` is absent. No deployment, bootstrap,
schedule change or other-repository action occurred. This access blocker remains
independent of the unresolved scoring validation.

November 13 recheck: PR #26 is merged at `e28bdb2` and main CI passes. The same
November 10 scheduled run remains the latest observed scheduled attempt and fails
before capture/publication at the initial-retention prerequisite. The repository
API still reports `has_pages=false`. A fresh in-app browser inspection of the
canonical repository visibly shows **Sign in**; no authenticated settings or
bootstrap action is available through that session. No Pages setting, workflow,
schedule or release was changed. Model experiments continued independently.

November 18 recheck: the owner has merged PRs #29–#31; main is bab8852.
The latest returned scheduled [run 44200134216](https://github.com/AryanParte/nfl-player-value/actions/runs/44200134216)
failed November 17 with the same explicit first-bootstrap prerequisite. Its offline
regression step passed, and capture/publish were skipped. Repository metadata
still reports `has_pages=false`; the connector still lacks Pages configuration
and workflow dispatch. No deployment or settings change was made. The
[metadata audit](audits/2026-11-18-operational-metadata.json) records this separately
from model validation. The new numerical study continued on a main-based PR.

November 19 recheck: PR #32 is owner-merged and main's CI passes. Repository
metadata still reports `has_pages=false`; the latest returned production run is
the same failed November 17 bootstrap attempt. Browser access is now disabled
in Work settings, so authenticated browser configuration/dispatch cannot be
verified through that session. The connector exposes no fresh workflow dispatch
or Pages configuration action. No retry, setting, workflow or schedule change
was made. [Recorded metadata](audits/2026-11-19-operations.json) distinguishes
this access limitation from numerical/model evidence.

November 24 recheck: the owner merged #35 and #36, and da12cbf main CI passes.
The latest returned [production run 45520666532](https://github.com/AryanParte/nfl-player-value/actions/runs/45520666532)
failed on November 24 Eastern at the same explicit first-bootstrap prerequisite.
Offline regression gates passed; capture and publish were skipped. Repository
metadata still reports `has_pages=false`, local `gh` is absent and the connector
lacks dispatch/Pages configuration. Browser access is available again, but a fresh
in-app repository view shows **Sign in** and **No releases published**. No
authenticated bootstrap is available in that session. No settings, workflow or
schedule changed. The [operational audit](audits/2026-11-24-operations.json) is
separate from numerical model evidence; modeling proceeds on main-based PR #37.

November 25 metadata recheck: Pages remains absent and the latest returned production
run is still 45520666532, the previously diagnosed first-bootstrap failure. The
connector still has no dispatch/Pages configuration operation. Browser authentication
was not rechecked today; its last verified state is November 24 signed out. Neither
numerical-study PR deploys Explorer or publishes player rankings. No retry, workflow,
schedule, service or other-project change was made.

Run the workflow on **main**, setting `bootstrap=true` for the first release only.
Bootstrap fails if any public managed Explorer release already exists. All later
manual runs use the default `false`. Scheduled runs use `false` and fail closed
until the first retained release exists. The workflow runs Tuesdays and Fridays
at **16:17 UTC** (11:17 EST / 12:17 EDT), after Monday/Thursday games. GitHub may
delay scheduled runs; this is not a freshness SLA. It never changes the separate
5:00 AM America/New_York Codex automation or the other NFL project's workflow.

The GitHub connector available during development cannot upload binary release
assets, dispatch a new workflow, or configure Pages. The hosted workflow uses
GitHub's installed `gh` and ephemeral `GITHUB_TOKEN`; no local token is copied.
Only the canonical repository's main ref can run either job. There is no PR or
`pull_request_target` trigger. Checkout credentials are not persisted. The build
has read-only repository access; only the publisher receives contents/Pages/OIDC
write scopes. No package installation or npm build runs in that privileged job.

## Transaction and provenance

1. Restore the newest public `explorer-2026-<full archive SHA-256>` release across
   paginated GitHub results. Drafts do not count; malformed/missing assets fail
   instead of falling back to an older convenient release. Semantic replay verifies
   the archive in a new private directory. This previous **retained** candidate may
   not have deployed; it conservatively constrains coverage in the next candidate.
2. Capture the four reviewed 2026 sources and choose a cutoff after all retrievals.
   Apply existing freshness, completed-game, source and missingness contracts.
   Preserve every game from the previous candidate. Build in isolation from
   committed code, with locked Node 24 dependencies, and package the replay closure.
3. Restore and recheck the exact package, then test its actual site on desktop and
   mobile Chromium at a project subpath. These tests intercept no data requests.
   Ordinary PR CI remains offline and uses its existing synthetic browser suite.
4. Pass the archive hash as a job output independently of the transferred files.
   The publisher binds that hash and the workflow commit to the archive, site and
   `release.json`. Replay and a fresh source check precede any remote write.
5. Create a new draft prerelease with the package and retention record. Download
   both from GitHub into a different directory, compare their exact bytes, replay
   again and recheck freshness. Only then expose the release as a public prerelease.
   No public release, tag or asset is overwritten or deleted. `--clobber` is absent.
6. Upload only the verified site files, source attribution and retention record to
   Pages. Recheck source readiness immediately before requesting deployment. The
   source check has an explicit time; it cannot certify later source corrections
   or guarantee the precise instant GitHub activates the deployment.

Workflow concurrency serializes the entire transaction without cancelling a
running publication. A failed build/gate/upload never requests Pages deployment,
so the last deployed site remains served. Hosting deployment is a GitHub-managed
operation; its failure and final activation still require hosted verification.
Published archive releases are retention evidence, **not deployment receipts**.
`release.json` says `ranking_ready=false` and never asserts deployment success.
Follow the Actions run/environment result to determine what actually deployed.

## Recovery and costs

If capture is incomplete or feeds are stale, inspect the readiness diagnostic and
rerun the complete workflow after the sources recover. Never weaken the gates.
A failed draft upload is preserved for operator diagnosis; it is not selected as
the previous release. A new full run creates a new time-addressed package. Do not
rerun only the publisher against an already retained tag: duplicate creation
deliberately fails. A failed deployment after successful retention leaves that
archive intact; the next refresh uses its completed-game set.

No automated destructive rollback is provided. Old releases retain recoverable
bytes, but replaying them does not renew freshness. Recovery of an old public view
must be explicitly labeled archival; normal publication requires a fresh capture
and current-time checks. Admin deletion or out-of-band deployments are outside
this workflow's guarantees. Code/policy changes that cannot replay the prior
release need a reviewed migration; they must not silently bootstrap new history.

Artifacts used only for job handoff expire after 7 days; failure diagnostics after
14; Pages artifacts after 1. Public GitHub releases provide the durable retained
copies (no automatic expiry in this workflow). They are immutable by workflow
policy, not protected against repository administrators. Each package contains its
current/prior Explorer closure, not every historical research store. All past
release packages must remain retained. The current archive bound is 128 MiB;
growth must fail explicitly before adopting a reviewed larger/chunked format.

No new Python/npm dependency is required. The hosted run adds one Python 3.13
validation/build job and a stdlib-only publishing job with 45/30-minute limits.
There is no purchase, paid upgrade or deployment credential. Public-repository
standard runners and Pages target zero recurring cost; monitor retention growth
and account limits, and never opt into paid capacity automatically.

Local production-boundary tests use synthetic source archives and a fake GitHub
transport. They verify error paths and ordering, not actual hosted permissions,
network storage, or Pages atomic activation. The first live workflow must verify
the off-machine restore, public URL, content hash, mobile behavior and failure
preservation before those operational capabilities are claimed complete.

Official references: [custom Pages workflows](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages),
[release creation](https://cli.github.com/manual/gh_release_create),
[workflow concurrency](https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/control-workflow-concurrency).

## December 5 inspection of the December 4 timeout

Scheduled [run 47445316598](https://github.com/AryanParte/nfl-player-value/actions/runs/47445316598)
passes source capture, real-release browser checks, restoration, immutable release
retention and independent remote replay. Its publish job then exceeds the old
20-minute limit during the final current-time verification. GitHub's annotation
explicitly reports: "The job has exceeded the maximum execution time of 20m0s".
The deploy step is skipped; retained is not deployed. The last verified published
Explorer remains the December 2 release. This is not a new successful publication.

The bounded publisher allowance increases to 30 minutes, matching the build job.
Every final freshness, replay, archive hash, main-only permission and deployment
ordering gate remains unchanged. No schedule or credential changes. This is a
concrete operational repair alongside model work, not a scoring-policy change.
Offline production regressions protect the existing ordering; success under the
new cap still requires an owner-merged main run and its hosted deployment result.
Do not bypass freshness or claim the retained candidate is the live site.

## December 23 review of the December 22 build timeout

[Run 51174565575](https://github.com/AryanParte/nfl-player-value/actions/runs/51174565575)
hit the build job's 30-minute limit during replay. Its annotation
confirms the timeout. Offline regression took 848 seconds, previous
release restore 186 seconds and capture 498 seconds. The runner entered
verification at 25m53s. Browser testing and handoff never ran, and the
publisher was skipped. The last successful scheduled deployment remains
[December 18](https://github.com/AryanParte/nfl-player-value/actions/runs/50382611979).

Allow 45 minutes for the build. The preceding four successful scheduled
builds used 878–1,304 seconds overall. Each needed under six minutes
after entering verification. The new bound leaves about 19 minutes
at the failed run's observed start of replay, enough for three times
that six-minute allowance. This is a budget for runner variation.
The build still fails on replay, browser or freshness errors. No
publisher timeout, production schedule, permissions, credentials,
archive format or scoring behavior changed.

Review and merge separately from modeling. Verify the next owner-approved
or scheduled main run through the real browser check, independent replay
and Pages activation. Keep bootstrap off. A passing PR does not prove
that a new site was deployed.

## December 26 review of the December 25 source block

[Run 51849603378](https://github.com/AryanParte/nfl-player-value/actions/runs/51849603378) used `602b3e2`, before the
[timeout repair](https://github.com/AryanParte/nfl-player-value/pull/64)
merged in `64b22b6`. Previous release restore succeeded. Capture
stopped on incomplete game coverage at 2026-12-25 21:28:37 UTC.
225 games matched and `2026_16_GB_CHI` lacked play-by-play. The
publisher was skipped. This is a different failure from December 22.

The 7,801-byte GitHub diagnostic artifact 17873871576 matched SHA-256
`f06f953f560cc555e3bb07ad78c7125728a37bf1809ab8f603edfc977b344138`.
This confirms the readiness decision at that cutoff. It cannot
establish when the game ended or when complete evidence arrived.
Keep the existing source check, the last valid site and the independent
schedule. Verify the next main run through activation. No manual
deployment or change to publication controls was made.
