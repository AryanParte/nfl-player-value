# Which QB comparisons can change under a different credit split?

December 25. **Keep separate integrals for mean displacement and
allocation variance.** The distinction changes an actual comparison
in a fictional season. The calculations pass the two predeclared
numerical controls. No NFL player score, interval, admission, prior
or ranking changes. The [audit](audits/2026-12-25-qb-continuous.json)
records the designs, revision, report digests and discrepancies.

## A counterexample in expected points

In the [synthetic season](QB_SYNTHETIC_POSTERIOR.md) the central
first-unit estimates for A, B and C are +0.172820, +0.064073 and
−0.282939 EP. Each sign can change separately within the
[unit joint cost](QB_ALLOCATION_DESIGN.md). Yet the A minus C
difference of **+0.455759 EP** exceeds its largest possible mean
movement of **0.348548 EP** in this family. Even the most adverse
permitted shift leaves +0.107211 EP. Moving each player independently
to their opposite extreme would overspend the joint budget.

Using the square root of the unresolved variance instead gives
sqrt(0.300089 EP²) = **0.547804 EP** and wrongly marks this comparison
as reversible. For a signed loading h, conditional precision K and
noise SD σ, let D = σ sqrt(h K⁻¹ hᵀ). A unit change can move the
conditional mean by at most D. The distribution of noise and precision
settings stays fixed because each change cancels on the fitted plays.
Even allowing a different maximizing direction at each setting,
the mean can move only by E[D]. The variance contribution is E[D²].
Squaring gives more weight to high-scale settings, so sqrt(E[D²])
can exceed E[D]. Neither quantity estimates total player uncertainty.
For a pair, difference the complete loadings before this calculation.

## First check, archived design with no outcome weighting

The [frozen prior check](QB_CONTINUOUS_CHECK_DESIGN.md) used
48,776 training rows across 666 games. Its 2026 ledger includes
122 completed games and 8,996 dropbacks through the November 7 cutoff.
The loader verifies the archived inputs. Outcomes never weight the
integrals. Each of the three benchmarks has 57 signed targets and
1,596 pair differences. All 4,959 have nonzero loadings. The targets
share data and cannot be treated as independent evidence.

The implementation eliminates QB seasons with no team link exactly,
retaining their own variance and any cross-year coupling. It rotates
the remaining costs once, then integrates the common log scale
analytically and uses panel quadrature for the difference. An
independent normal tilt, Cholesky solve and adaptive quadrature
check both moments. Both paths share the incidence and target definitions.

* Maximum relative discrepancy on the 25 finite nodes was 4.33e−15
  or less. The normalized omitted-tail bound was below 7.64e−33.
* Across all prior centers the largest 12 versus 20 point difference
  was below 3.28e−14 in units of the QB-only envelope. The independent
  comparison was below 5.16e−16 in those units and 2.74e−15 relative.
  The frozen tolerance was 1e−8. Positivity, second-moment and
  precision-direction checks passed.

The table gives sqrt(E[D²])/E[D] under the prior only. Quarter and
fourfold multiply the central QB precision **center** by 0.25 and 4,
respectively, leaving the offensive prior fixed. Do not use these
ratios as a correction factor for a fitted model.

| Center | Benchmark | Target | Minimum | Median | Mean | Maximum |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| Central | first-unit | signed | 2.019152 | 2.025041 | 2.024523 | 2.029278 |
| Central | first-unit | pairs | 2.014569 | 2.024331 | 2.023924 | 2.030681 |
| Central | equal-player | signed | 2.019455 | 2.025148 | 2.024692 | 2.030298 |
| Central | equal-player | pairs | 2.014421 | 2.024351 | 2.023950 | 2.031144 |
| Central | opportunity-weighted | signed | 2.019174 | 2.025062 | 2.024544 | 2.029407 |
| Central | opportunity-weighted | pairs | 2.014591 | 2.024332 | 2.023931 | 2.030724 |
| Quarter | first-unit | signed | 2.024588 | 2.034659 | 2.036607 | 2.055183 |
| Quarter | first-unit | pairs | 2.023990 | 2.036597 | 2.038596 | 2.055669 |
| Quarter | equal-player | signed | 2.024710 | 2.034517 | 2.036455 | 2.054614 |
| Quarter | equal-player | pairs | 2.023989 | 2.036381 | 2.038456 | 2.055667 |
| Quarter | opportunity-weighted | signed | 2.024619 | 2.034661 | 2.036610 | 2.055156 |
| Quarter | opportunity-weighted | pairs | 2.023990 | 2.036587 | 2.038597 | 2.055669 |
| Fourfold | first-unit | signed | 2.026369 | 2.044433 | 2.043846 | 2.064540 |
| Fourfold | first-unit | pairs | 2.023842 | 2.042403 | 2.040637 | 2.066441 |
| Fourfold | equal-player | signed | 2.026239 | 2.045101 | 2.044347 | 2.066098 |
| Fourfold | equal-player | pairs | 2.023839 | 2.042731 | 2.040830 | 2.067146 |
| Fourfold | opportunity-weighted | signed | 2.026366 | 2.044505 | 2.043888 | 2.064734 |
| Fourfold | opportunity-weighted | pairs | 2.023843 | 2.042418 | 2.040652 | 2.066551 |

## Second check, conditioning on a fictional season

The prior result motivated a [separately frozen check](QB_SYNTHETIC_POSTERIOR.md)
before running the example above. Eighteen plays in six games give
three observed quarterbacks unequal workloads. D receives one of
six first-unit slots with zero opportunities. The primary likelihood
uses team counts, means and within-team residuals. Its independent
reference projects out the intercept in play space and integrates
in rotated coordinates. Both use the same observations and contrasts.

The largest scaled difference from the dense penalized fit across
both signs and 25 precision pairs was below 3.78e−15. Maximum absolute
integrated differences were below 2.00e−15 across panel resolutions
and 6.67e−16 against the independent reference. Negation reversed the
means exactly while preserving the evidence and both moments.
Game sums, pair differences and the 1e−8 checks passed. These comparisons
cannot establish tail accuracy for a full NFL likelihood.

Values in each cell follow A, B, C or A−B, A−C, B−C. The last columns
count absolute means below E[D] and below the RMS shortcut, each out
of three. There were no ties within 1e−8 EP. Each comparison has its
own maximizing direction. No row describes one simultaneous reversal.

| Center | Benchmark | Target | Mean EP | E[D] EP | E[D²] EP² | Below bound | Below RMS |
| --- | --- | --- | --- | --- | --- | ---: | ---: |
| Central | first-unit | signed | 0.172820 · 0.064073 · -0.282939 | 0.188026 · 0.242192 · 0.322923 | 0.083599 · 0.139388 · 0.247801 | 3 | 3 |
| Central | first-unit | pairs | 0.108747 · 0.455759 · 0.347011 | 0.279201 · 0.348548 · 0.394411 | 0.199504 · 0.300089 · 0.405169 | 2 | 3 |
| Central | equal-player | signed | 0.148131 · 0.027040 · -0.332316 | 0.127086 · 0.190629 · 0.254172 | 0.043298 · 0.097420 · 0.173192 | 1 | 3 |
| Central | equal-player | pairs | 0.121092 · 0.480447 · 0.359356 | 0.276978 · 0.336238 · 0.386517 | 0.205665 · 0.303086 · 0.400506 | 2 | 3 |
| Central | opportunity-weighted | signed | 0.183053 · 0.079421 · -0.262474 | 0.148771 · 0.194127 · 0.213218 | 0.059334 · 0.101029 · 0.121876 | 1 | 3 |
| Central | opportunity-weighted | pairs | 0.103631 · 0.445526 · 0.341895 | 0.272350 · 0.312256 · 0.379686 | 0.198850 · 0.261391 · 0.386474 | 2 | 3 |
| Quarter | first-unit | signed | 0.282925 · 0.099302 · -0.455745 | 0.252707 · 0.330574 · 0.440766 | 0.140699 · 0.241860 · 0.429974 | 1 | 3 |
| Quarter | first-unit | pairs | 0.183623 · 0.738670 · 0.555047 | 0.355166 · 0.450112 · 0.498554 | 0.309123 · 0.472758 · 0.624579 | 1 | 2 |
| Quarter | equal-player | signed | 0.242507 · 0.038675 · -0.536581 | 0.159110 · 0.238664 · 0.318219 | 0.066412 · 0.149426 · 0.265647 | 1 | 2 |
| Quarter | equal-player | pairs | 0.203832 · 0.779088 · 0.575256 | 0.346771 · 0.420964 · 0.483913 | 0.315456 · 0.464882 · 0.614308 | 1 | 2 |
| Quarter | opportunity-weighted | signed | 0.299262 · 0.123808 · -0.423070 | 0.186258 · 0.243044 · 0.266945 | 0.091009 · 0.154961 · 0.186937 | 1 | 3 |
| Quarter | opportunity-weighted | pairs | 0.175454 · 0.722333 · 0.546878 | 0.340977 · 0.390938 · 0.475360 | 0.305002 · 0.400930 · 0.592786 | 1 | 2 |
| Fourfold | first-unit | signed | 0.094340 · 0.036889 · -0.157002 | 0.133433 · 0.169370 · 0.225827 | 0.046402 · 0.075287 · 0.133844 | 3 | 3 |
| Fourfold | first-unit | pairs | 0.057451 · 0.251342 · 0.193891 | 0.207783 · 0.256225 · 0.294984 | 0.118362 · 0.175810 · 0.241300 | 3 | 3 |
| Fourfold | equal-player | signed | 0.080863 · 0.016673 · -0.183956 | 0.095730 · 0.143595 · 0.191460 | 0.025882 · 0.058234 · 0.103527 | 3 | 3 |
| Fourfold | equal-player | pairs | 0.064190 · 0.264819 · 0.200629 | 0.208638 · 0.253277 · 0.291151 | 0.122938 · 0.181172 · 0.239405 | 2 | 3 |
| Fourfold | opportunity-weighted | signed | 0.100067 · 0.045480 · -0.145547 | 0.112064 · 0.146230 · 0.160610 | 0.035467 · 0.060391 · 0.072852 | 3 | 3 |
| Fourfold | opportunity-weighted | pairs | 0.054587 · 0.245614 · 0.191027 | 0.205152 · 0.235212 · 0.286005 | 0.118864 · 0.156249 · 0.231018 | 2 | 3 |

## Reproduce and review

From the repository root with the model environment and original local
snapshots, use a fresh output directory. Only the first command needs
the pinned archive. Both reports reproduced byte for byte locally.
Compare the hashes with `prior_sha256` and `synthetic_sha256` in the
audit in the recorded environment. Floating-point differences on
other platforms require numerical review.

```sh
export PYTHONPATH=src:tests OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
out=$(mktemp -d)
.venv/bin/python -m scripts.continuous_allocation_check > "$out/prior.json"
.venv/bin/python -m scripts.synthetic_allocation > "$out/synthetic.json"
shasum -a 256 "$out"/*.json
```

Retain the separate moment calculations. Reject the RMS shortcut
for assessing signs and pair order. The ongoing
[blinded study](GRADIENT_CONFIRMATION_DESIGN.md) covers its original
targets only. Require its complete verdict before any separately
frozen transfer. Verify numerical error for these additional integrals
before interpreting them on football data. Player calibration,
prospective evaluation and attribution review remain outstanding.
