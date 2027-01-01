# Data sources and provenance

The [January 1 credit study](QB_CREDIT_RECOVERY_RESULTS.md) reuses
the December 29–30 [season receipts](audits/2026-12-30-qb-season-links.json)
for 2026 Weeks 1–16. It requires the original raw snapshot store and
reconstructs 548 verified QB/team/game workloads. Schedules are from
Lee Sharpe (nfldata) via nflverse. The play, roster and chart files are
credited to nflverse contributors under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
Team composition and earlier-week counts are retrospective. Simulated
performance and hypothetical supporting-cast measurements have no NFL
outcome interpretation. No external proxy or new feed was used.

The [mover counts](audits/2026-12-31-qb-mover-counts.json) reuse the
[archived 2024 and 2025 reports](../config/multiseason-inputs-v1.json)
and December 29–30 receipts below. Credit to nflverse contributors
for play-by-play and weekly rosters and Lee Sharpe via nfldata for
schedules under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
The [2024 weekly roster exception](QB_RECOVERY.md) verifies a local
digest without an upstream checksum and remains research-only.
The 2026 game inventory covers Weeks 1–16. Only Weeks 11–16 enter
the prediction ledger. The retrieved files are retrospective. A new
download cannot replace a missing pinned record.

The [season link study](audits/2026-12-30-qb-season-links.json) reuses
the December 29 schedule, chart and play records and joins
[nflverse weekly rosters](https://github.com/nflverse/nflverse-data/releases/tag/weekly_rosters)
retrieved December 30 at 14:47:56 UTC. Credit to nflverse contributors
under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
The roster file includes Week 17. Only regular-season observations
through Week 16 enter identity, movement and benchmark checks.
Status alone cannot prove a game appearance or an exact stint.
The later roster is retrospective and does not advance the game cutoff.

The [December 29 checkpoint](audits/2026-12-29-pregame-followup.json)
records new retrievals of the same four sources credited below under
CC BY 4.0. Schedule credit goes to Lee Sharpe (nfldata) via nflverse.
Play-by-play, roster and depth chart credit goes to nflverse
contributors. The [comparison](audits/2026-12-29-benchmark-support.json)
joins game and play identifiers, reconciles team, player and chart
membership, and reports aggregate counts and weight sensitivities.
The cutoff of 14:01:26.888481 UTC includes license retrieval.
The new observations preserve the December 27 pregame assignments and
December 28 checkpoint. These local receipts do not refresh the site.

The [December 28 checkpoint](PREGAME_FOLLOWUP_RESULTS.md) uses
[nflverse play-by-play](https://github.com/nflverse/nflverse-data/releases/tag/pbp),
[charts](https://github.com/nflverse/nflverse-data/releases/tag/depth_charts)
and [rosters](https://github.com/nflverse/nflverse-data/releases/tag/rosters)
credited to nflverse contributors. Schedule credit goes to Lee Sharpe
(nfldata) via nflverse. All four receipts record
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), with upstream
credits retained in source metadata. We reconciled game clocks and
terminal scores, checked chart and roster links and aggregated
dropback actors for a fixed cohort. The [audit](audits/2026-12-28-pregame-followup.json)
preserves version, retrieval and raw-object IDs. Its cutoff is the
last receipt time, including license retrieval. All game and chart
checks use the underlying data retrieval times too. No new local
receipt establishes earlier chart availability or a verified stint.

The [December 27 study](PREGAME_LOCK_RESULTS.md) projects schedule
and chart evidence from seven retained [Explorer releases](https://github.com/AryanParte/nfl-player-value/releases)
and two local captures. Schedule credit goes to Lee Sharpe
([nfldata](https://github.com/nflverse/nfldata)) via nflverse.
[Depth chart](https://github.com/nflverse/nflverse-data/releases/tag/depth_charts)
credit goes to nflverse contributors, with upstream credits retained
in source metadata. Both sources use [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
We selected scheduled game sides, validated chart slots and IDs,
and summarized timing and membership differences. The
[audit](audits/2026-12-27-pregame.json) preserves source and archive
pins separately from the local raw objects and prospective list.
An archive downloaded December 27 provides earlier public evidence
via its pinned release and recorded publication time. It does not
establish earlier local possession. Future archive retention is
not guaranteed.

The [December 26 timing audit](QB_CHART_TIMING_RESULTS.md) uses six
archived [nflverse depth-chart captures](https://github.com/nflverse/nflverse-data/releases/tag/depth_charts)
through November 7. Data credit goes to nflverse contributors under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), with upstream
credits in the source metadata. We compared formation membership across
cutoffs and aggregated the changes. The [audit](audits/2026-12-26-chart-timing.json)
retains the receipt IDs and retrieval times. No additional NFL feed,
game window or raw redistribution was used.

The [December 22 QB and defense audit](QB_APPEARANCE_RESULTS.md)
reuses the November 7 archive, retrospective weekly rosters and the
October defensive training split. The [receipt](audits/2026-12-22-qb-appearances.json)
retains input references and replay digests. Historical lineup
comparisons use FTN Data via nflverse under CC BY-SA 4.0. Joined
objects remain local. No new feed or public export was added.

November 17 [participation-release metadata audit](audits/2026-11-17-defense-availability.json):
the public `pbp_participation` release still lists no 2026 asset. This check
retrieved metadata only; no reserved game outcomes were downloaded. It does not
establish absence from every provider. Historical FTN/nflverse participation
derivatives retain their source-specific CC-BY-SA attribution. The continuous
variance experiment reuses the exact November 8 research manifest and November 7
evening 2026 game archive; this audit does not advance that game cutoff or certify
live workload coverage. Unsupported defensive contributions remain unavailable.

**November 6 launch audit:** a fresh source set reconciles 122 completed games,
including one Week 9 game, at November 6, 16:42:59 Eastern. The packaging check is
separate, at 17:23:42 Eastern. The [launch package](LAUNCH_PACKAGE.md) retains all
39 verified members, including candidate/prior-comparison inputs, both source
sets' CC-BY-4.0 attribution/licenses and the exact site ZIP. Full offline restore
and real browser checks pass. This is local retention only; other research stores
and remote/publication controls remain unfinished. See the
[audit](audits/2026-11-06-launch-package.json).

**November 5 readiness audit:** fresh captures of the four public sources pass
the [frozen Explorer readiness policy](SOURCE_READINESS.md) at November 5,
19:04:28 America/New_York (November 6, 00:04:28 UTC). The unpublished candidate
contains 121 completed games / 14,851 scoped plays / 562 players through Week 8.
All 32 teams have recent embedded chart snapshots; all 242 chart team-games are
still retrospective evidence. The old Week 6 inputs remain reproducible but fail
readiness at this new cutoff. Exact receipts, age checks and coverage are recorded
in the [audit](audits/2026-11-05-source-readiness.json). This does not refresh the
staged public pointer, validate attribution or extend the previous recovery ZIP.

**November 4 recovery scope:** the [Explorer recovery archive](RECOVERY.md) retains
the exact previously captured 2026 PBP/schedule/chart/roster dependency set with
original receipts, archived CC-BY-4.0 license bytes and attribution. It does not
refresh game coverage or include historical participation/model research stores.
Local pack/restore is verified; authenticated remote upload/download verification
remains blocked. See the [audit](audits/2026-11-04-recovery.json).

Research audit date: **October 18, 2026**. Availability findings are observations at that date, not continuing guarantees. The production pipeline must verify every selected release, schema, game set, and license. Some row-level checks below were made on October 17 and may lag subsequent source updates.

**October 19 implementation audit:** real PBP, season-roster, and depth-chart
snapshots were archived with exact published/observed hashes and replayed offline.
The [machine-readable audit](audits/2026-10-19-sources.json) contains source asset
identities, timestamps, code revision and coverage. PBP contains 16,212 rows and
92 games with end markers, not a certified complete Week 6 release. Rosters contain
3,043 rows, including one missing GSIS ID. Across 246 depth-chart timestamps,
673,227 rows include 25,063 missing-ID rows and 1,019 legacy-format-ID rows.
These are row counts across repeated snapshots, not counts of distinct players.
See [INGESTION.md](INGESTION.md) for why these sources are not yet ranking-ready.

**October 20 implementation audit:** the [versioned input report](audits/2026-10-20-pregame-inputs.json)
identifies fresh schedule, PBP and depth receipts. The schedule contains 272
regular-season games for 2026; 93 due games through Week 6 have terminal PBP
markers and matching scores. The previous PBP receipt fails reconciliation for
Monday's Washington–San Francisco game, demonstrating why file freshness and
season existence cannot substitute for game coverage. First-unit selection covers
186 team-game cells, with 11 issues blocking IDL, CB, S and LS cohorts. Every
selected chart was retrieved retrospectively; the report does not certify vintage
pregame availability. See [PREGAME_INPUTS.md](PREGAME_INPUTS.md).

**October 21 implementation audit:** the [historical defensive audit](audits/2026-10-21-defense-inputs.json)
records exact 2025 FTN participation, PBP and schedule receipts. The FTN archive
has 45,184 rows across 285 games; 45,005 rows pass the structural 11-versus-11
lineup checks. The paired REG research cohort retains 29,059 plays in 241 games.
Two games fail the strict completion-order check, and 29 further games are
excluded for 37 candidate lineup failures. CC-BY-SA legal text and the source
declaration are archived separately; raw and derived data retain FTN attribution.
The release still has no 2026 participation asset. This does not establish live
workload coverage, resolved positional identities, or individual contributions.

**October 22 implementation audit:** fresh 2026 PBP and schedule receipts support
an [offensive ledger audit](audits/2026-10-22-offensive-inputs.json) of 11,441
candidate plays in 93 completed games. There are 27 aborted plays whose actor
links remain unallocated and 269 passes without a recorded target. The same audit
compares completion policies on identical historical inputs: v2 accepts all 272
2025 REG games and restores two games to the defensive cohort (243 games / 29,297
plays). The 29 lineup-excluded games remain excluded. Old reports and source bytes
remain preserved; no first-unit membership, player position or live workload right
is inferred from this correction.

**October 25 Explorer audit:** the [archived 2026 view](audits/2026-10-25-defense-explorer.json)
replays the existing October 22 outcome report with the archived chart and roster
receipts. It contains 518 event/chart-observed players in 93 games through Week 6,
425 valid sack credits and 130 interceptions. Four flagged sacks are unallocated;
92 players have no verified chart role and one name is unresolved. Ten defensive
role cells are withheld (the eleventh full-chart issue concerns LS). All 186
chart team-games remain retrospective. No new live source capture, PFR workload
feed or FTN participation data is introduced. The UI shows its fixed cutoff and
source times; this is not a claim of October 25 freshness.

## Public-source launch plan

**October 26 weekly roster audit:** the new [weekly evidence layer](ROSTER_INPUTS.md)
captures 46,849 rows for 2025 and 17,606 for 2026 under the archived CC-BY-4.0
declaration. It resolves direct source positions for 5,323/5,347 and 1,814/1,819
observed offensive player-game rows respectively. The remaining rows have broad
position labels. 29 historical source rows lack GSIS IDs. Historical playoff
labels are preserved in the archive and excluded from regular-season joins.
See [the measured audit](audits/2026-10-26-roster-evidence.json) for hashes,
timestamps and counts. Weekly rows include released/reserve players and do not
establish exact stints or participation. Both joins are retrospective; new roster
capture does not make the archived October 22 game cohorts current.

| Source | Historical/current availability observed | Intended use and limitation |
| --- | --- | --- |
| nflverse play-by-play | Since 1999; a 2026 release asset was present | EPA and game/play context. A present file does not establish complete or corrected game coverage. |
| nflverse schedules, maintained by Lee Sharpe | All-season release; 272 regular-season 2026 games captured October 20 | Scheduled kickoff and game inventory. Scores require terminal PBP corroboration; no exact final-whistle time or independent final-status flag. Declared archive terms: CC-BY-4.0. |
| Rosters and player identifiers | 2026 assets present; historical fields vary | Stable IDs, team stints, and roles; audit merges and position changes. |
| Depth charts | Historical loader support; 2026 timestamped snapshots present | Pregame first-unit membership. Since 2025, timestamps replace a simple week index; reconstruct as-of membership. |
| Snap counts | Since 2012; 2026 game-level records present | Offensive, defensive, and special-teams workload. These are not play-level lineups. |
| Participation | Since 2016; 2023 onward FTN releases are post-season; 2025 captured/audited October 21 | Historical rich/degraded inputs implemented under source-specific CC-BY-SA terms. No public 2026 live all-22 participation feed was verified. |
| FTN charting subset | Since 2022; 2026 records present, generally delayed | Selected play context and charted events. Does not supply complete individual blocking, rushing, or coverage assignments. |
| Next Gen Stats aggregates | Since 2016; current-season aggregates present | Selected passing/rushing/receiving context with qualification thresholds. Not raw tracking; absent rows are not zero. |
| PFR advanced statistics via nflverse | Since 2018; current-season assets present | Potential event/context analysis only after upstream use rights are resolved. |
| Injury reports | 2026 data present in the audit | Availability/context. Schema and coverage differ from older documentation; do not invent severity. |
| Derived player/team statistics | Current nflverse releases | Convenience aggregates from the same underlying plays, not independent evidence. |

Primary references: [nflverse update schedule](https://nflreadr.nflverse.com/articles/nflverse_data_schedule.html), [depth-chart loader](https://nflreadr.nflverse.com/reference/load_depth_charts.html), [participation loader](https://nflreadr.nflverse.com/reference/load_participation.html), [FTN loader](https://nflreadr.nflverse.com/reference/load_ftn_charting.html), and [FTN dictionary](https://nflreadr.nflverse.com/articles/dictionary_ftn_charting.html).

## Why per-game freshness is necessary

The October 17 checks found FTN charting and snap counts covering 80 games: the first five weeks plus one Week 6 game. PFR passing and defensive advanced-stat samples covered 79 games through Week 5. Injury data contained 1,787 rows through Week 6, but Week 6 records represented 28 teams. Those findings cannot be treated as a complete Week 6 snapshot.

Next Gen Stats files included week `0` season summaries as well as weekly rows. Do not add the summaries to the weekly observations. Player qualification filters create selective missingness.

On October 18, depth-chart CSV and Parquet assets were current while another format was stale. Select and version an explicit asset; do not assume every format in one release has identical freshness. Updated metadata does not establish that row-level gaps found the previous day were repaired.

The live pipeline will replace this research audit with machine-readable coverage evidence. Required checks include completed-game joins, duplicate keys, player-ID joins, expected team/role cells, source cutoffs, excluded rows, and required-field missingness.

## Rights and permitted use

Software licenses and data licenses are separate. An MIT-licensed loader does not grant unrestricted public redistribution of the data it downloads. Retain source-specific license text/version and attribution with each manifest; distinguish local modeling, stored raw data, derived statistics, and public display.

The audited FTN subset and participation documentation specify **CC BY-SA 4.0** and attribution such as **“FTN Data via nflverse.”** Confirm the applicable terms for each asset and resulting distribution before publication. Do not assume this governs unrelated commercial FTN feeds.

PFR-derived data remain an unresolved public-product dependency because [Sports Reference's data-use policy](https://www.sports-reference.com/data_use.html) applies upstream. A wrapper's availability or license does not settle permission for a public leaderboard. Exclude any required product feature that lacks a permitted source or an approved alternative.

Logos and headshots have independent rights. A plotting package license does not license every image it can retrieve.

## Commercial and competition data

Commercial FTN, PFF, SIS, and licensed tracking data may support better attribution, but consumer subscriptions do not automatically permit API ingestion, derived rankings, or redistribution. None is a launch prerequisite and **no purchase is authorized**. Obtain explicit approval and appropriate contractual rights before introducing a paid dependency. See [FTN data offerings](https://ftnfantasy.com/stats/sports-data) and [PFF WAR](https://www.pff.com/war) for context, not permission to reproduce their data or scores.

[NFL Big Data Bowl](https://operations.nfl.com/programs-initiatives/innovation/big-data-bowl) datasets support historical tracking research under their own terms. They are not a continuous live 2026 tracking feed.

## Reproducibility requirements

Preserve exact input bytes or a permitted immutable reconstruction path, content hashes, retrieval and source timestamps, data dictionary/schema, game coverage, licensing references, and transformation version. Use the same manifest for modeling, explanations, and publication. Never rewrite a historical ranking silently after upstream corrections; publish a linked corrected version.
