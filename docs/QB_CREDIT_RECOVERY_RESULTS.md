# Separating QB and team credit on Week 16 workloads

**January 1 decision.** Giving every offense its own unrestricted
baseline cuts false QB credit when QBs have no effect. It also removes
much of the signal when QBs do matter. The alternative fails the
[predeclared paired comparison](QB_CREDIT_RECOVERY_DESIGN.md).
Keep individual scores unavailable. Adding a team average that
contains the QB's own performance can make the estimate worse.

## What the experiment measures

The [cohort](audits/2026-12-30-qb-season-links.json) supplies the observed
workloads for synthetic outcomes and player contributions. We replayed every
regular game through Week 16 in the pinned December 29–30 files.
There are 17,516 corroborated QB opportunities across 548 player/team/game
cells, 80 QBs, 32 teams and 240 games. The 28 non-QB plays and one
unresolved event remain excluded. All 480 reconstructed first units
contribute to the benchmark, with 49 distinct QBs. Qualification
does not enter the comparison.

The [design](QB_CREDIT_RECOVERY_DESIGN.md) at `78c1e45` preceded
all draws. Every player keeps his schedule, workload and offense.
In each of 64 paired seasons, one condition gives all QBs zero true
contribution. Its pair adds independent QB rates that travel unchanged
across teams. Offense, opposing defense, game and play noise are
identical within the pair. Other context is assumed known and removed.
This deliberately omits selection into jobs, player interactions,
injury and changes in skill. It uses no real EPA for fitting and
keeps the real Week 10 score evaluation sealed.

Each of 256 restricted maximum likelihood fits completed. The joint
model estimates QB, offense, defense and game variation together.
The alternative estimates a separate intercept for each offense,
leaving that level entirely unconstrained. Both sum signed differences from
the benchmark over the season. We report the root of the mean
squared error across QBs and synthetic seasons, in cumulative expected
points. Each QB has equal weight in the error calculation. His target
still scales with every observed opportunity.

| Synthetic condition and benchmark | Joint RMSE | Unrestricted offense RMSE | Paired MSE change ± simulation SE (EP²) |
| --- | ---: | ---: | ---: |
| Team only, first unit | 6.03 | 3.78 | −22.11 ± 6.73 |
| Team only, equal player | 6.09 | 3.85 | −22.25 ± 6.79 |
| Team only, opportunity weighted | 6.03 | 3.78 | −22.12 ± 6.73 |
| Portable QB, first unit | 43.53 | 65.29 | +2,368.44 ± 151.15 |
| Portable QB, equal player | 44.17 | 65.96 | +2,399.25 ± 152.29 |
| Portable QB, opportunity weighted | 43.52 | 65.28 | +2,367.01 ± 151.04 |

The [paired report](audits/2027-01-01-qb-credit.json) subtracts joint
loss from the alternative. All six directions clear three simulation
standard errors. The independent units are the 64 seasons. Treating
the 80 players per season as independent would ignore their shared
benchmark, teammates and games. Both fits improved over guessing zero
when true QB signal was present (first-unit zero RMSE 76.37 EP).
Neither a better score on that task nor a low false-credit error on
its own meets the decision rule.

Nominal 95% first-unit interval coverage in the portable case was
92.05% (simulation SE 0.72 percentage points) for joint and 93.67%
(SE 0.77) for unrestricted offense. Neither triggered the severe
undercoverage flag. These are conditional intervals with estimated
variances, and this screen cannot certify calibration. Under team-only,
two of 5,120 joint intervals and zero unrestricted intervals excluded
zero. QB variance ratios reached a bound in 35 and 34 of the 64
team-only trials respectively. The joint offense ratio reached a
bound in five portable trials. All boundary fits stay in the report.

## Why credit is lost

When one QB takes nearly every snap, an unrestricted team intercept
can absorb much of that QB's performance. Under the portable simulation
scales we also computed exact errors with variances supplied to the
solver. In this favorable control, the offense portion of first-unit
MSE falls from 690.51 EP² to effectively zero, but error due to
incomplete recovery of the true QB effects rises from 553.08 to
3,544.88 EP². Defense, game and play noise supply the rest. Total
RMSE rises from 40.51 to 63.29 EP. Under team-only the same control
still assumes a positive QB variance. Its larger null errors measure
the cost of that assumption and should not be read as an oracle
that knows QBs contribute zero.

There are 28 connected groups of QBs and offenses. Put the same
group signal on its QBs in one world and on its teams in another.
Every play mean agrees exactly. At the chosen 0.15 EP per play
group standard deviation, the two first-unit target vectors are
44.63 EP apart in root mean square. By the triangle inequality,
any one estimator using those same observations has worst-world
RMSE at least 22.31 EP across these two worlds. This is a stress
construction. It supplies no universal bound on real NFL accuracy.

## A supporting-cast measurement can count the QB twice

The [follow-up](QB_TEAM_SIGNAL_DESIGN.md) at `b7d164e` preceded
reading the paired results. Use the joint control with known variances
and a hypothetical independent measurement per offense. Give its noise
the same standard deviation as the offense effect. Then repeat with
the team's workload-weighted true QB rate added to that measurement,
while treating it as clean. The [analytic check](audits/2027-01-01-qb-team-signal.json)
uses exactly the same exposure and prior scales.

| First-unit control | RMSE (EP) | Mean coverage of nominal 95% intervals |
| --- | ---: | ---: |
| No additional evidence | 40.51 | 95.00% |
| Independent team measurement | 35.13 | 95.00% |
| QB effect included in the measurement | 50.70 | 89.42% |

Contamination erased the improvement under all three benchmarks.
For example, a strong QB raises his own offense's average. Treating
that average as independent evidence of a strong supporting cast
can subtract some of his performance. In the Gaussian control the
contaminated fit adds a term Hq to the clean estimate. If C is
the clean QB error covariance, the contaminated covariance is
C − HC − CHᵀ + σ²_q HHᵀ. The negative cross terms arise because
the clean estimation error has covariance −C with the true QB effect.
A separate propagation through the augmented equations agrees to
1e−7 EP² after applying the contrasts. Real team EPA shares additional
noise and no actual measurement was evaluated here.

## Can another QB's plays supply the missing context?

The [last check](QB_TEAM_HISTORY_DESIGN.md), frozen at `48bb2e0`,
counts observed opportunities. For every focal QB/team/game ask
whether a different QB has any recorded dropbacks for that offense.
The [counts](audits/2027-01-01-qb-team-history.json) cover all 548
cells. Each column below counts focal plays, out of 17,516. The two
deletion columns independently remove any one comparison game or QB.

| Available comparison sample | Any peer | Survives game deletion | Survives QB deletion |
| --- | ---: | ---: | ---: |
| Whole window, including same game | 16,432 | 13,066 | 7,004 |
| Whole window, other games | 16,239 | 12,918 | 6,888 |
| Strictly earlier weeks | 9,949 | 6,615 | 2,998 |

The apparent 93.8% support using the whole window falls to 56.8%
using earlier weeks. The median earlier sample has four plays in
one game from one QB. Just 17.1% of focal plays retain support after
any one comparison QB is removed. Of the 80 QBs, 44 have an earlier
comparison for every observed cell, 30 have one sometimes and six
never do. An earlier-week record can still come from a later file.
A substitute may face a different opponent, line or game situation.
Those plays already enter the joint fit and cannot supply a second
independent measurement.

## Decision and next test

Keep the joint fit as a research comparator. Do not introduce an
unrestricted team adjustment as a fix, use uncorrected team averages
as outside evidence or treat these synthetic errors as player intervals.
No full-season CAVAA, qualification or cross-position decision follows.
The next study should freeze a check of pregame line personnel changes
within the same offense and QB. Count verified tackle, guard and center
slots and independently observed changes before testing any outcomes.
Distinguish reconstructed lineups from timely captures and actual snaps.
A depth chart alone cannot measure protection quality or establish
a causal effect.

## Reproduce offline

The three reports reproduced byte for byte using Python 3.13.2,
NumPy 2.2.6 and SciPy 1.15.3 on the same machine. Use the original
[archived receipts](DATA_SOURCES.md) and source store. Exact bytes
can differ across numerical platforms. The saved hashes bind the
trial errors and interval half-widths without publishing individual
synthetic estimates. The last two commands compare the synthetic
fixtures against independent solutions and run the broader checks.

```sh
export PYTHONPATH=src:tests OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
out=$(mktemp -d)
.venv/bin/python -m scripts.qb_credit_study > "$out/credit.json"
.venv/bin/python -m scripts.qb_team_signal > "$out/team-signal.json"
.venv/bin/python -m scripts.qb_team_history > "$out/team-history.json"
for report in credit team-signal team-history
do
    cmp "$out/$report.json" "docs/audits/2027-01-01-qb-$report.json" || exit 1
done
.venv/bin/python -m unittest test_qb_credit_study test_qb_team_history
make check PYTHON=.venv/bin/python
```
