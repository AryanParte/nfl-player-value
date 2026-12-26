# Can the same plays support opposite QB conclusions?

**December 24 decision.** Keep individual scoring unavailable. In the
archived finite model, changing the assumed division of credit could
switch **12 of 57** QB comparisons from above to below the first unit
or vice versa. Each was susceptible to a change localized to its own
QB/team group. Across 64 single-group scenarios, **at most one sign
changed in any one scenario**. Neither count is an estimated error rate.

## What changed

If a team's QBs get a little more credit per play and their offense
gets exactly that much less, the model still fits every observed play
the same way. How large a change would move a QB across zero or switch
the order of two players? Yesterday's [uncertainty floor](QB_SUPPORT_RESULTS.md)
did not answer that question. Here we integrate the change over all 625
variance settings of the [earlier finite model](MULTISEASON_RESULTS.md).

The [initial design](QB_ALLOCATION_DESIGN.md) at `475365b` fixes a
common scale. One unit moves the joint Gaussian prior mean one standard
deviation in a chosen direction, conditional on each variance setting
and residual scale. A direction can involve many teams but shares a
single budget. Translations cancel on every archived play. They can
change the player's expected points above the benchmark, including
through the benchmark itself. They need not cancel for new team links.

This is a design-dependent stress, with no claim that a unit shift
is likely in football. These are changes to assumed **mean allocation**.
Reweighting the original grid's variance settings tests a different
assumption. Neither the stress nor its size defines a release gate.

## Results on the consumed archive

Only the 8,996 observed QB dropbacks from all 122 completed 2026 games
through November 7 at 20:41:17 Eastern enter the cumulative comparison.
Earlier seasons help estimate effects. The fitting design retains
48,776 rows across 666 games. Each benchmark uses the original membership
and weights, independently of display eligibility. No player names,
scores, rankings or corrected identities are published.

| Benchmark | Reversible signs / 57 | Median sign displacement bound (EP) | Median radius to zero | Reversible orders / 1,596 | Median pair displacement bound (EP) | Within-group reversals / 33 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| First unit | 12 | 4.67 | 1.94 | 450 | 8.46 | 6 |
| Equal player | 19 | 4.57 | 1.56 | 475 | 8.52 | 6 |
| Opportunity weighted | 14 | 4.65 | 1.97 | 467 | 8.47 | 7 |

A targeted bound chooses the direction separately for each comparison.
Taking all extrema at once would violate the shared budget. The smallest
first-unit radius to zero was 0.067 units. The median bound describes
the maximum absolute mean movement per player under that budget,
not a confidence interval. The pairs overlap and include all players,
including low-volume QBs. There are no baseline ties or unit-boundary
ties under the declared tolerance.

For one common change targeting the highest-volume QB's first-unit
comparison, the positive and negative directions respectively changed
zero and zero first-unit signs, but reversed 15 and 4 orders. Equal-player
counts were 1 and 0 signs, 12 and 11 orders. Opportunity-weighted counts
were 1 and 1 signs, 14 and 8 orders. No real player was selected using
performance.

## Why local assumptions matter

After the first results, the [mechanism check](QB_COMPONENT_STRESS.md)
at `a4b4f0f` fixed a narrower question using the same observations.
We moved only one 2026 connected group at a time in each direction,
keeping every other combined QB-season effect fixed. This gives 64
joint scenarios across 32 groups.

| Benchmark | Signs reversible locally | Max signs in one scenario | Orders reversible locally | Max orders in one scenario | Orders requiring distributed shifts | Orders also reversible through other groups |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| First unit | 12 | 1 | 391 | 32 | 59 | 7 |
| Equal player | 19 | 2 | 414 | 28 | 61 | 8 |
| Opportunity weighted | 14 | 3 | 412 | 31 | 55 | 6 |

Every local reversal was possible by moving a compared player's own
group. The last column counts overlaps. A third party's group can
move the shared league baseline, which has a bigger season impact for
the player with more opportunities. Only the opportunity-weighted
benchmark also had a sign reversal through this route, for one QB.
The distributed column counts reversals in the full family that
none of these 64 scenarios could produce within the same budget.

All 33 within-group pairs had unequal workloads. For example, if two
teammates' per-play contrasts both move 0.02 EP, one with 200 dropbacks
moves 4 EP while one with 50 moves 1 EP. The cumulative gap changes
even though their per-play gap is unchanged. This is a hypothetical
arithmetic example. A teammate-only benchmark would change the
question and would still leave cumulative exposure differences.

## What the uncertainty means

The first-unit average shares of posterior variance were **17.11%**
for the unresolved shift, **82.10%** for remaining conditional
uncertainty and **0.79%** for differences in conditional means across
settings. The median allocation share was 15.04%. Yesterday's 32.93%
used a different denominator and included additional sources of
ambiguity under fixed precision. The figures cannot measure progress
between models. Variance shares are never shares of a play's EPA.

The study demonstrates assumption dependence in the rejected finite
model. No conclusion transfers automatically to the pending continuous
candidate. Preserve the full blinded numerical decision and subsequent
archived transfer, 192-fit calibration and observational review. Before
interpreting a future integrated score, verify these sensitivity
functionals separately. Compare the model against independent, dated
evidence on team circumstances and QB changes. The model cannot learn
the true split merely by matching team outcomes.

## Verification and reproduction

Two coordinate systems agreed on the joint covariance. The graph
uses season links and shared historical players. The second calculation
builds a basis directly from the player and team columns. The anchor
moved a fitted play by at most 1.20e-14 residual standard deviations.
The original archived means matched exactly. Synthetic controls check
shared benchmarks, distinct workloads, cold first units, scale
integration, overlapping scenarios, zero sensitivity and corrupted
inputs. Source receipts and credits for nflverse play-by-play,
rosters, schedules and depth charts remain in the
[parent audit](audits/2026-11-08-multiseason.json).

Use revision `e87cc1d`, the original offline stores, and the
[compact receipt](audits/2026-12-24-qb-allocation.json). Each output
contains the complete numerical summaries without player-level results.
Repeat into different files and compare with `cmp` on the same environment.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
export PYTHONPATH=src:tests
mkdir -p artifacts
.venv/bin/python -m unittest test_qb_allocation test_qb_component_stress
.venv/bin/python -m scripts.qb_allocation_study > artifacts/qb-allocation.json
.venv/bin/python -m scripts.qb_component_stress > artifacts/qb-local.json
shasum -a 256 artifacts/qb-allocation.json artifacts/qb-local.json
```
