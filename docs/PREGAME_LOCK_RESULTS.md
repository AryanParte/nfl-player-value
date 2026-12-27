# What first-unit evidence was available before kickoff?

**Decision, December 27.** Preserve a prospective list for ten
scheduled games. Keep the Weeks 13–15 comparison incomplete. No
first-unit season score or position admission follows. The
[original design](PREGAME_LOCK_DESIGN.md) fixes the dates, seven
public archives, December 5 capture, selection policy and comparison
before inspection. The [diagnostic](PREGAME_DIAGNOSTIC_DESIGN.md)
was frozen separately after those results.

## Prospective record

The December 27 schedule and depth chart were both in hand by
10:03:59.490133 UTC. The selected chart time was 07:01:06 UTC.
The earliest scheduled kickoff is 18:00 UTC that day. The latest
is 01:15 UTC on December 29, still December 28 in New York.
The saved [audit](audits/2026-12-27-pregame.json) binds the
original source receipts and all 120 team-game-role records to
`558e5824d1a1eed33ff86dcf78cda090d2694ff0769dfbd3f6f5acbec9185a29`.

All 20 sides have valid QB, CB, EDGE, LB and S listings. Nineteen
have valid IDL listings. Pittsburgh's first listed nose tackle in
CAR–PIT failed GSIS ID validation. Withhold the full PIT interior
group. Keep the missing 1/20 weight. No substitution from another
rank or inferred identity. These are scheduled listings only.
Reconcile final kickoffs and completed-game coverage independently,
including any schedule changes, before comparing later charts. Do
not overwrite these records with the later evidence.

## Historical audit

The comparator is the last embedded chart strictly before scheduled
kickoff in a **later** file. It can contain revisions. The retained
side uses the latest eligible paired capture before scheduled kickoff.
For releases, the public release time also has to precede kickoff.
All seven ZIP assets match their GitHub SHA-256 values and sizes.
Their last recorded updates preceded their release times.
The 72-hour age limit applies to chart time at kickoff in both cases.
Raw publication schedules cannot demonstrate participation.

| Week | Scheduled sides | Valid per role, releases | Valid per role, adding Dec 5 | Changed QB | Changed defensive listings |
| --- | ---: | ---: | ---: | ---: | --- |
| 13 | 28 | 26 | 28 | 0 | 2 LB |
| 14 | 30 | 30 | 30 | 0 | 1 EDGE |
| 15 | 32 | 30 | 30 | 1 | 1 each CB, EDGE, IDL, LB |
| All | 90 | 86 | 88 | 1 | 7 |

Changes compare valid listings to the later file. Counts are
identical under both collections. With the local capture, 87 of 88
valid QB listings agree. Each of the eight differences across all
roles has different timestamps. There is no evidence here that the
later file is more accurate. No IDL identity was missing among
comparable historical listings.

The December 5 pair supersedes the December 4 release for 26 sides.
It gains both DAL–SEA sides, loses none and leaves the 86 shared
memberships unchanged in each role. NE–KC remains unresolved. The
timing breakdown explains why making the chart file itself fresher
at the same release times would still fail.

| Game | Chart to retrieval | Retrieval to release | Release to kickoff | Total chart age |
| --- | ---: | ---: | ---: | ---: |
| DAL–SEA | 16.39 h | 0.44 h | 73.41 h | 90.23 h |
| NE–KC | 3.66 h | 0.32 h | 76.25 h | 80.23 h |

Durations are rounded separately. In these two games, preserving a
later pregame capture matters more than speeding up publication of
the same chart. Do not extend the age limit or infer that a newer
chart would have met all requirements.

## Effect on a common first-unit average

The pooled window gives every team 1/32 of the mass, divided over its
scheduled games and then uniformly over distinct first-unit members.
Thus the two missing NE–KC sides account for 2/96, even though there
are 90 sides. The four gaps in releases alone account for 4.6875%.

| Role | Valid sides / agreements with Dec 5 included | Aggregate TV, releases only | Aggregate TV, with Dec 5 |
| --- | ---: | ---: | ---: |
| QB | 88 / 87 | 1.042–5.729% | 1.042–3.125% |
| CB | 88 / 87 | 0.347–5.035% | 0.347–2.431% |
| EDGE | 88 / 86 | 1.302–5.990% | 1.302–3.385% |
| IDL | 88 / 87 | 0.347–5.035% | 0.347–2.431% |
| LB | 88 / 85 | 1.215–5.903% | 1.215–3.299% |
| S | 88 / 88 | 0–4.688% | 0–2.083% |

The percentages are rounded. The QB bounds with December 5 included
are exactly 1/96 and 1/32 under the specified weights.
TV is the share of aggregate player weight that must move between
two distributions. Each range allows the unresolved weight to go
anywhere. It is a deterministic bound on membership differences,
not a probability interval for performance. The follow-up aggregates
weights by player before measuring differences. Known switches
can cancel. Here both limits coincide with the weighted cell
limits to within 1e−12 for each role and collection.

If the same additive QB rates span R expected points per dropback,
the difference in the two pooled averages is at most R/32 with
the local evidence included. For n dropbacks, the corresponding
change is at most nR/32. For a pair with equal exposure, a common
additive change cancels exactly. A nonzero TV lower limit does
**not** imply an EP change. Two listed players can have identical
rates. No rate range was estimated, and no conclusion carries over
automatically to interactions, refitting, other weeks or the season.

## Reproduce

Use the [credited sources](DATA_SOURCES.md) and the exact receipts in
the audit, including the local December 5 and 27 objects. A new download
cannot recover local observation times. The public archives alone are
insufficient. The optional online command
`python -m scripts.pregame_releases` verifies and caches the pinned
archives where available. It checks the ZIP digest on acquisition.
The offline study checks the launch inventory and replays the two
required sources. No play outcomes enter this analysis.

At the recorded revision, with the immutable local store present, run

```sh
export PYTHONPATH=src:tests OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
out=$(mktemp -d)
lock=558e5824d1a1eed33ff86dcf78cda090d2694ff0769dfbd3f6f5acbec9185a29
.venv/bin/python -m scripts.pregame_study --verify "$lock" > "$out/prospective.json"
.venv/bin/python -m scripts.pregame_study --history > "$out/history.json"
.venv/bin/python -m scripts.pregame_diagnostic > "$out/diagnostic.json"
shasum -a 256 "$out"/*.json
```

The initial capture used `--save`. If reconstructing in a separate
store with the **same** original receipts, compare that output
and lock digest to the published pins before verification. The
diagnostic requires exact reproduction of both initial reports.
See the audit's diagnostic section for their SHA-256 values. The
diagnostic's own digest is at the top level. No raw archive or
player list is in Git.
