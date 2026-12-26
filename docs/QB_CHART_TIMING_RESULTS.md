# Can the archived first unit be verified before kickoff?

**December 26 decision.** Keep the archived QB benchmark explicitly
retrospective. Its signed season contrasts reproduce, but six local
chart captures corroborate only **4 of 244 team-game memberships**
with fresh pregame evidence. Do not backfill the missing history,
change the chart rule or admit a score. The result concerns the
original source store through November 7, not every public feed.

## The two clocks

The embedded timestamp says when the source dates a chart. A receipt
says when this project obtained those bytes. For the
[first experiment](QB_CHART_TIMING_DESIGN.md), the November 7 chart
archive contains a valid embedded pregame QB listing for all 244
team-games. Thirty-seven different QBs contribute to the benchmark.
The question below is stricter. Restrict each game to the latest
receipt obtained in full before kickoff, check its chart timestamp
against retrieval and require the usual maximum age of 72 hours.

| Evidence in the six captures | Team-games | Share of full first-unit weight |
| --- | ---: | ---: |
| No earlier receipt | 186 | 76.414% |
| Earlier receipt, stale chart | 54 | 22.067% |
| Same QB, different pregame chart time | 2 | 0.781% |
| Same QB and chart time | 2 | 0.738% |

All four fresh listings agreed on both identifiers. The two exact
matches establish membership and timestamp agreement. The weekly
roster join and completed-game inventory still use later evidence.
This is a coverage failure in our archive. It gives no estimate of
how often the public charts are wrong. To evaluate future availability,
retain pregame snapshots with immutable retrieval times, then compare
them with subsequent revisions. Current bytes cannot recreate the
missing earlier receipts.

## How much does chart timing matter for a season total?

The [first comparison](QB_CHART_TIMING_DESIGN.md) moved the selection
boundary to 24 and 48 hours before kickoff in the same historical
chart file. One missing formation at 24 hours motivated a
[separately frozen hourly scan](QB_CHART_HOURLY_DESIGN.md).
Each cutoff is strict. Freshness always uses the real scheduled kickoff.
Only complete windows receive an estimate. Repeated hours are highly
dependent and do not give a probability of missingness or reversal.

| Whole hours before kickoff | Changed QB listings | Invalid | Benchmark change, EP per dropback | Largest absolute season change, EP | Pair reversals |
| --- | ---: | ---: | ---: | ---: | ---: |
| 0–10 | 0 | 0 | 0 | 0 | 0 |
| 11–14 | 1 | 0 | +0.0003081 | 0.1020 | 2 |
| 15–18 | 1 | 1 | unavailable | unavailable | unavailable |
| 19–30 | 2 | 1 | unavailable | unavailable | unavailable |
| 31–48 | 2 | 0 | +0.0005692 | 0.1884 | 4 |

All 16 blocked integer settings select the same defective team snapshot.
It contains only group 15 (base 3–4 defense). There is no group 21
offensive formation. The unresolved cell has weight 1/(32 × 7), or
0.4464% of the benchmark. Its small weight does not justify dropping it
or substituting a different timestamp. A more recent file can contain
less information than the preceding one.

The remaining 33 settings, including the primary, have no player sign
changes, no ties and four distinct strict pair reversals out of 1,596.
All four occur together at 48 hours. No pair changes under every
complete setting. The 48-hour change moves 0.738% of benchmark weight
between QBs. Both sensitivity populations remain fixed.

Why can a small change reverse an order? Hold the archived finite
coefficients fixed. A rise of Δ in the benchmark shifts a QB's total
by −nΔ for n dropbacks. At 331 opportunities, +0.0005692 EP per play
reduces the comparison by about 0.188 EP. A player with one opportunity
loses less than 0.001 EP. Pair differences change by −(nᵢ−nⱼ)Δ. The
eight equal-volume pairs stay unchanged. None of this measures the
uncertainty from fitting the coefficients or allocating team credit.

## Defensive evidence

The same chart checks apply to defensive role sets. Entries below
show changed memberships among comparable team-games and invalid
alternative cells separately. Every baseline invalidity remained
unresolved at both earlier boundaries. The four fresh pregame
receipt comparisons agree in membership for every listed role.

| Role | Invalid primary | Changed at 24h | Invalid at 24h | Changed at 48h | Invalid at 48h |
| --- | ---: | ---: | ---: | ---: | ---: |
| CB | 4 | 5 | 4 | 9 | 4 |
| EDGE | 0 | 3 | 1 | 5 | 0 |
| IDL | 8 | 6 | 8 | 9 | 8 |
| LB | 0 | 2 | 0 | 5 | 0 |
| S | 4 | 6 | 4 | 7 | 4 |

Ambiguous unit roles block CB and S cells. Interior defenders have
unresolved identifiers. At 24 hours an edge slot is missing or
ambiguous. Counts can overlap across roles. A chart does not establish
on-field participation, coverage assignments or individual defensive
value. Defense Explorer remains descriptive.

## Reproduction and limits

Use the [audit](audits/2026-12-26-chart-timing.json) and the original
local source store. The first script replays the pinned parent and
all six chart receipts. The second checks the first report hash before
computing the full hourly profile. It indexes timestamps independently,
then reuses the same chart parser, eligibility-independent cohort rules
and archived coefficients. Results agree at 0, 24 and 48 hours including
all defensive dispositions and issue counts. Game sums, full contrasts,
team means and pair identities reconcile. Both reports replay exactly
on the stable clone. The exact hash requirement can reject even small
floating-point differences in another environment. Keep any such
mismatch for review.

```sh
export PYTHONPATH=src:tests OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
out=$(mktemp -d)
.venv/bin/python -m scripts.chart_timing_study > "$out/timing.json"
.venv/bin/python -m scripts.chart_hourly "$out/timing.json" > "$out/hourly.json"
shasum -a 256 "$out"/*.json
```

The [old finite fit](MULTISEASON_RESULTS.md) failed off-grid calibration.
All 57 QBs, 8,996 linked 2026 dropbacks and 122 completed games are
retained through part of Week 9. No weekly roster proof, new season
coverage, continuous fit, Week 10 score evaluation or position admission
follows. See [source attribution](DATA_SOURCES.md).
