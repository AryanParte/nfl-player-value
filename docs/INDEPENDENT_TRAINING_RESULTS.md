# December 18 — independent training passes the screen, coverage remains open

**Advance to planning powered validation only.** The average of four
independently trained adjustments met the precision requirement in all
32 fresh synthetic trials. All four cases passed every held-out variance
limit. Simultaneous intervals missed known answers in three trials.
One mixture still showed increased variance in the actual randomized
coarse estimates of the first prior's normalizing mass.

The [receipt](audits/2026-12-18-independent-training.json) preserves both
the pass and the warnings. No NFL fit, archived integration, player
calibration or ranking was run. All 17 modules remain unavailable.

## What changed

After the [previous rejection](GRADIENT_CONTROL_RESULTS.md) we separated
variation due to training from variation that persists after averaging.
The [identity](TRAINING_RISK_IDENTITY.md) at `03b4bf4` passed independent
finite checks in `eda1891`. All 16 sign patterns matched analytical
answers, including negative covariance and unequal component counts.
Copying one trained function four times gave a false zero estimate of
training variation and no averaging benefit.

[The design](INDEPENDENT_TRAINING_DESIGN.md) at `c36570e` fixed cases
42–45 and all rules before the [producer](../scripts/independent_study.py)
ran at `1246469`. Average the four functions before taking any ratios.
Each fit uses a separate 2,048-point training batch. One other physical
fit sets the reference transform and pilot allocation for everyone.
This separate anchor is the comparator for the frozen decision.

## Primary decision

Each row has eight independent trials. Ratios divide candidate variance
by anchor variance. The proxy uses held-out points with fixed component
counts. The worst column is its maximum across all 99 quantities. Keep
the limits of 0.50 per curve, 1.00 per mixture and 1.10 per quantity.
Randomized ratios describe coarse estimates across 64 scrambles.
Precision and coverage both use the corrected estimates.

| Case | Precise anchor → candidate | Joint hits anchor → candidate | Proxy total | Worst | Randomized total | Randomized worst |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| 42 curve | 2 → 8 | 8 → 8 | 0.287 | 0.553 | 0.285 | 0.534 |
| 43 mixture | 8 → 8 | 8 → 6 | 0.611 | 0.857 | 0.784 | 1.046 |
| 44 curve | 0 → 8 | 8 → 7 | 0.255 | 0.594 | 0.245 | 0.567 |
| 45 mixture | 8 → 8 | 7 → 8 | 0.664 | 0.938 | 0.790 | **1.259** |

Both arms rejected every deliberately displaced family. The single anchor
had 49 precision misses across 14 trials, 25 lower and 24 upper probability
estimates. No point error alone exceeded tolerance. Eleven interval
allowances alone were too wide. Across these misses, summed scaled
variance was 3.03037 coarse, 0.00025 correction and +0.00024 twice covariance.

## Is the remaining error coming from training?

**The answer depends on how we measure it.** In both mixtures the leading
contributor to the first mass's single-fit increase was training variation
on the held-out proxy. For the randomized estimates the larger contribution
was the systematic component. Averaging helped, yet the first mass on
case 45 still had 1.259 times the anchor's randomized variance. The
pointwise proxy cannot capture correlations within each integration net.
This is a warning about transfer. The gate was fixed before observation.

The diagnostic below uses the single **matched** physical risk as one,
pooled across eight trials per row. This denominator differs from the
anchor above. Each paired physical and gradient fit uses the same training
points. The other three pairs use independent batches. The first five
columns after quantity are pointwise. The last five use randomized totals.

* G1 is single-gradient risk. ΔN and ΔS are the changes in training
  and systematic risk, respectively. They sum to G1 minus one before
  rounding. Systematic risk here concerns numerical residual functions.
* P4 and G4 are the risks of the physical and gradient averages. The
  three mass rows follow declared prior order. Each prior has its own
  denominator. These priors perturb regularization independently of the
  three positional benchmarks.

| Case | Quantity | Point G1 | ΔN | ΔS | P4 | G4 | Random G1 | ΔN | ΔS | P4 | G4 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 42 | all | 0.326 | -0.034 | -0.639 | 0.936 | 0.288 | 0.320 | -0.013 | -0.667 | 0.957 | 0.287 |
| 42 | mass0 | 0.430 | -0.004 | -0.566 | 0.954 | 0.388 | 0.472 | 0.017 | -0.545 | 0.956 | 0.415 |
| 42 | mass1 | 0.392 | -0.012 | -0.596 | 0.953 | 0.353 | 0.444 | 0.006 | -0.562 | 0.951 | 0.390 |
| 42 | mass2 | 0.429 | -0.005 | -0.566 | 0.953 | 0.386 | 0.439 | 0.015 | -0.576 | 0.958 | 0.386 |
| 43 | all | 0.692 | -0.002 | -0.306 | 0.924 | 0.617 | 0.855 | -0.001 | -0.144 | 0.944 | 0.800 |
| 43 | mass0 | 1.023 | 0.079 | -0.056 | 0.903 | 0.867 | 1.327 | 0.073 | 0.254 | 0.897 | 1.169 |
| 43 | mass1 | 0.072 | -0.093 | -0.835 | 0.920 | 0.062 | 0.132 | -0.135 | -0.734 | 0.884 | 0.117 |
| 43 | mass2 | 0.070 | -0.091 | -0.839 | 0.921 | 0.059 | 0.125 | -0.134 | -0.741 | 0.884 | 0.109 |
| 44 | all | 0.293 | -0.032 | -0.675 | 0.936 | 0.253 | 0.277 | -0.008 | -0.715 | 0.959 | 0.242 |
| 44 | mass0 | 0.443 | 0.011 | -0.568 | 0.954 | 0.389 | 0.443 | 0.038 | -0.595 | 0.951 | 0.366 |
| 44 | mass1 | 0.443 | 0.009 | -0.565 | 0.952 | 0.389 | 0.445 | 0.035 | -0.590 | 0.950 | 0.369 |
| 44 | mass2 | 0.403 | 0.005 | -0.602 | 0.955 | 0.354 | 0.387 | 0.028 | -0.640 | 0.953 | 0.320 |
| 45 | all | 0.754 | -0.003 | -0.242 | 0.913 | 0.670 | 0.861 | -0.005 | -0.134 | 0.932 | 0.796 |
| 45 | mass0 | 1.130 | 0.109 | 0.022 | 0.910 | 0.959 | 1.397 | 0.108 | 0.289 | 0.919 | 1.235 |
| 45 | mass1 | 0.116 | -0.090 | -0.793 | 0.914 | 0.099 | 0.245 | -0.130 | -0.625 | 0.874 | 0.216 |
| 45 | mass2 | 0.120 | -0.096 | -0.784 | 0.910 | 0.102 | 0.241 | -0.134 | -0.625 | 0.871 | 0.212 |

Across 396 case-quantity pairs, 393 showed no single-fit increase on
either measure. The two first masses had the disagreement above. One
other quantity increased on the randomized measure alone, with training
the larger contributor. These overlapping diagnostics are descriptive.
No coefficient or coordinate selection follows.

## Why precision and coverage differ

The [follow-up audit](INDEPENDENT_COVERAGE_REVIEW.md) at `aed02cd`
was specified after seeing aggregate coverage, before inspecting missed
coordinates. For each known ratio θ we subtracted θ times the mass from
the numerator in each replicate. For a known mass we subtracted its true
value. Inverting those tests reproduced every simultaneous and marginal
membership decision for all 75 genuine quantities on both arms. The
simultaneous absolute critical value was 3.581.

| Candidate trial | Prior / coordinate | Quantity | Point error | Studentized error | Largest replicate share |
| --- | --- | --- | ---: | ---: | ---: |
| 43/0 | 2 / 65 | Lower CDF | −0.00006556 | −3.591 | 12.3% |
| 43/5 | 0 / 21 | Upper CDF | +0.00005897 | +3.959 | 10.0% |
| 44/1 | 2 / 68 | Upper CDF | +0.00022944 | +3.686 | 11.9% |

Every point was close enough to meet the 0.001 tolerance with its
allowance. Each interval still excluded the true probability. Coarse
variance accounted for 98.0%, 101.6% and 100.1% of total variance at
truth. Negative covariance can make a share exceed 100%. The anchor's
two misses were means in 45/5, with correction shares of 91.2% and 84.1%.
This does not establish bias or a cause for undercoverage.

One-sided exact 95% lower bounds on candidate joint coverage are
0.688, 0.400, 0.529 and 0.688 by case. The small screen cannot establish
the 0.90 minimum. No interval was widened or case omitted.

## Next decision

[Prospective sizing](INDEPENDENT_POWER_PLAN.md) yields **896 independent
trials per case** for eight cases. At true 0.90 coverage the exact tests
flag severe undercoverage with probability 0.9962 for a joint test and
0.9565 for a marginal test. At 832 trials the latter is 0.9315, below
the 0.95 design target. Integer tail sums confirm the discrete boundaries.

At 896 trials the positive joint lower-bound gate needs 822 hits. The
separate undercoverage test flags ≤829 joint hits or ≤821 marginal hits,
so at least 830 joint hits and 822 per marginal are needed. Precision
also requires at least 807 passes per case. Every construction and
negative control must pass. The resulting 7,168 trials **have not run**.
First measure candidate-only runtime and storage on test fixtures,
verify parity against the full diagnostic calculation and freeze a
bounded execution policy with fresh seeds and cases. Do not transfer
this screen to the QB archive or reopen the sealed scoring window.

## Cost, evidence and reproduction

Peak work was 157,982 standalone calls and 174,366 including independent
diagnostics, below 160,000 and 200,000. The full screen charged 5,566,841
calls. Maximum reversed-truth error was below 9e-14, scaled independent
response difference below 1.13e-14 and minimum Gaussian decay margin
above 0.721. All 32 records and their manifest replayed exactly. Repeating
a calculation supplies no extra coverage evidence.

Stored bytes totaled 160,042,144. The build and replay loops took 287.2
and 310.9 seconds locally, excluding fixture setup. A linear projection
of this diagnostic implementation to 7,168 trials is about 35.85 GB of
retained data, 17.9 hours of aggregate build work and 19.3 hours for
replay. These are planning scenarios. The actual resource envelope
depends on hardware, concurrent load, case mix and retained diagnostics.
There is no paid service or change to scheduled publication.

The [compact receipt](audits/2026-12-18-independent-training.json)
retains the checks, misses, power and hashes of the full diagnostics.
The local store is ignored by Git. With the pinned model environment
and existing store, use these commands from the repository root.

```sh
export PYTHONPATH=src OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
store=data/derived/independent-training-v1
id=5f4f5ed6cea0515036f45126782d1102ab6595d3676bf4c55f6f10749c6b38f2
.venv/bin/python -m scripts.independent_study --store "$store" replay "$id"
.venv/bin/python -m scripts.analyze_independent_training --store "$store" "$id"
.venv/bin/python -m scripts.independent_coverage --store "$store"
.venv/bin/python -m scripts.independent_power
```

To reproduce the original build from scratch, use producer revision
`1246469` in its recorded environment with `--store <empty-directory> build`
in place of replay. Use the reviewed diagnostic revisions afterward.
Environment and revision affect the manifest hash. The coverage diagnosis
intentionally accepts only the original manifest. The full diagnostic
hashes refer to the unabridged command output.
