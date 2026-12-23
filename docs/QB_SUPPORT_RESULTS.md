# How much of the QB split can the same plays resolve?

**Decision, December 23.** Keep QB CAVAA unavailable. With the central
fixed variances, unlimited repetitions leave a median **32.93% of current
variance** for first-unit comparisons. Even with the true context,
defense and game offsets revealed, a median **94.90% of that floor**
remains. Both are medians of per-player ratios. The first describes
variance, not standard deviation or a share of EPA.

The [design](QB_SUPPORT_DESIGN.md) was committed at `480df93` before
the calculation. The [incidence check](QB_COMPONENT_CHECK.md) was frozen
at `584dc77` **after** seeing the first result, to check its algebra.
Both use the same consumed [archive](MULTISEASON_RESULTS.md).
Neither uses a new football outcome or the blinded confirmation results.

## Football interpretation

Imagine two quarterbacks who split one team's plays. Comparing them
can cancel that team's common effect in an idealized additive model.
But adding the same amount to both QBs' season effects and subtracting
it from their offense still predicts the same plays. Comparing either
QB with first units around the league crosses other such groups.
A prior can distribute that common shift. More precision in the play
outcomes cannot by itself determine the split.

We reconstructed **94 connected groups** of QB-seasons and team-seasons,
including 32 in the scoring year. All **171** comparisons (57 players
times three benchmarks) span groups. The independent calculation
preserves shared QB information across years and allows a different
innovation each year. Its rank was 214, and the largest disagreement
with the idealized floor over all three precision assumptions was
4.53e-14 or less in units of prior variance. This is a structural
limitation of these links. A different schedule, observed within-season
transitions or external evidence on supporting casts could change it.
A connected graph alone would still leave the full model to validate.

## Remaining variance

We replayed nflverse input receipts, the training-row digest, design
columns and cohort weights. The 48,776 dropbacks span 666 games
in 2024–26. Only the 8,996 QB opportunities in all 122 archived 2026
games scale the contrasts. Coverage ends November 7 at 20:41:17 ET,
partway through Week 9. All 57 observed QBs remain in the study.
There is no qualification screen, new point estimate or game rescore.

Each row shows medians across players. The first four numeric columns
divide by the prior variance **in that row's law**. Repetitions keep
the same schedule, effects and game shocks while redrawing play noise.
The last two columns use current and infinite-repeat variance as their
respective denominators. All floors were positive. Do not divide
the displayed medians or compare the different priors as absolute errors.

| QB precision and benchmark | Current | Twice | Tenfold | Infinite | Infinite / current | Known offsets / infinite |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 400 first unit | .564 | .462 | .350 | .219 | .329 | .949 |
| 400 equal player | .566 | .463 | .355 | .219 | .328 | .950 |
| 400 opportunity weighted | .564 | .462 | .350 | .218 | .341 | .949 |
| 100 first unit | .273 | .202 | .134 | .098 | .327 | .914 |
| 100 equal player | .275 | .204 | .137 | .099 | .314 | .915 |
| 100 opportunity weighted | .273 | .202 | .134 | .098 | .330 | .914 |
| 1,600 first unit | .817 | .747 | .639 | .320 | .355 | .979 |
| 1,600 equal player | .818 | .750 | .641 | .318 | .363 | .980 |
| 1,600 opportunity weighted | .817 | .747 | .639 | .322 | .353 | .980 |

Under the central first-unit law, 29 players with at least the median
178 opportunities retained a median **50.53%** of current variance at
infinite repetition. The 28 below the median retained **23.72%**.
The one single-opportunity player retained 19.28%. Current variance
as a fraction of prior was .503, .790 and .871 respectively. A low
floor relative to current variance can simply mean that a large
amount of play noise is still removable. These descriptive splits
cannot choose eligibility thresholds.

## When a nominal 95% band misses

These are exact marginal inclusion probabilities under assumed Gaussian
laws with known noise scale. The central estimator and its band stay
fixed. Only the data-generating variance of the named block changes.
This is a stress test of the fixed law. It does not measure real NFL
coverage or calibrate the continuous model that integrates unknown variances.

| True variance multiplier | First-unit min | Median | Mean | Max | Equal-player median | Opportunity-weighted median |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Matched | 95.00% | 95.00% | 95.00% | 95.00% | 95.00% | 95.00% |
| Both QB terms ×4 | 67.69% | 75.42% | 73.78% | 77.44% | 75.34% | 75.43% |
| Both QB terms ×¼ | 98.89% | 99.25% | 99.41% | 99.99% | 99.26% | 99.25% |
| Offense ×4 | 88.31% | 91.71% | 91.78% | 94.98% | 91.81% | 91.72% |
| Offense ×¼ | 95.00% | 95.78% | 95.76% | 96.55% | 95.76% | 95.78% |

Under the matched law, the persistent and annual QB terms account for
an average of 23.31% and 46.07% of error variance across players. Play noise accounts for
19.52%, offense 9.05%, defense 0.60% and game 1.45%. A larger true
QB variance therefore exposes much more error than the same multiplier
on offense. These are model-error components. They cannot allocate
points to players or establish which variance law fits football.

## Verification and decision

The 19 fixed context columns plus 874 projected dimensions recover
the original rank of 893. Both projected ranks were stable at all
three frozen cutoffs. Across all 513 contrast and precision combinations,
maximum errors relative to prior were below 2.10e-15 against the
game-marginal solver and 5.48e-15 for the error decomposition.
Synthetic controls include exact aliases, same-season team switches,
shared QBs across seasons, missing benchmark exposure, explicit game
shocks and rectangular projections. The second calculation reproduced
every original summary unchanged. Both reports replayed byte for byte.

Keep all three benchmarks. Changing benchmark weighting alone cannot
eliminate the missing links. Reject reliance on matched-law coverage
alone. Do not retune priors, inflate intervals, change eligibility,
replace the league benchmark with a teammate comparison or read
reserved outcomes. Finish blinded numerical confirmation. Only a pass
permits a separately frozen archived transfer, followed by the required
192-fit calibration and observational review. Review the sensitivity
of the actual integrated model to allocation assumptions before any
player score. Preserve signed cumulative accounting and defensive gates.

### Reproduce

Use revision `b8ffa24` with the [original local stores](audits/2026-11-08-multiseason.json)
and the [audit receipt](audits/2026-12-23-qb-support.json). This is a
local offline study with archived nflverse play-by-play, rosters and
depth charts. No new tracking or participation data enter the fit.
The full JSON includes min, median, mean and max for every slice.
The receipt pins the bytes in this environment. Other linear algebra
builds can differ in their last digits.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
export PYTHONPATH=src:tests
mkdir -p artifacts
.venv/bin/python -m unittest test_qb_support
.venv/bin/python -m scripts.qb_support_study > artifacts/qb-support.json
.venv/bin/python -m scripts.qb_support_study > artifacts/qb-support-repeat.json
cmp artifacts/qb-support.json artifacts/qb-support-repeat.json
shasum -a 256 artifacts/qb-support.json
```
