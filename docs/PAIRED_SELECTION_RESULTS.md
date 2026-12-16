# December 15 decision on paired selection

**Reject the procedure.** The variance proxy and work checks passed on all
eight cases. Two curves had 7/8 precise fits, below the frozen 90% requirement
in each case. The 62/64 pooled count cannot override that decision. No score
or numerical certificate follows.

The [fitted verification](PAIRED_FITTED_CHECKS.md) passed before the
[study freeze](PAIRED_SELECTION_STUDY.md) at `7a2d1a1`. The producer was
`6fd79046f67d5f493460eb110168a5a2365c1a08`. All rows are synthetic, and only
cases 32 and 33 are new comparison geometries. No NFL inputs or archived
player evaluations entered the selection.

## Results on eight fits per case

P denotes the original physical method. B uses half physical and half
mapped density. The proxy columns are pooled estimated variance divided by
P's pooled estimate. The coordinate column is the largest such ratio among
all 99 quantities. B alone and hindsight are descriptive comparisons only.

| Case | B choices | Selected / P | B alone / P | Hindsight / P | Worst coordinate | Precise | Covered |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 20 curve | 8 | 0.261413 | 0.261413 | 0.261413 | 0.520751 | 8 | 8 |
| 25 mixture | 0 | 1 | 1.186913 | 1 | 1 | 8 | 8 |
| 26 curve | 8 | 0.323905 | 0.323905 | 0.323905 | 0.657157 | 8 | 7 |
| 27 mixture | 0 | 1 | 1.120709 | 1 | 1 | 8 | 8 |
| 28 curve | 8 | 0.376069 | 0.376069 | 0.376069 | 0.652473 | **7** | 8 |
| 29 mixture | 0 | 1 | 1.144952 | 1 | 1 | 8 | 8 |
| 32 new curve | 7 | 0.411887 | 0.330012 | 0.330012 | 0.529852 | **7** | 8 |
| 33 new mixture | 0 | 1 | 1.133916 | 1 | 1 | 8 | 8 |

All 33 selections of P have identical proxy comparisons by construction.
Every mixture used P. All four curves cleared the 0.5 proxy limit and every
coordinate cleared 1.1. The 64 chosen methods each rejected deliberately
misplaced endpoint families. Maximum reversed convolution error was 1.40e-13
or less. On case 26 trial 7, simultaneous coverage missed the three upper
probabilities at coordinates 19, 44 and 69. The other 63 sets covered all
known values. Eight observations per geometry cannot certify coverage.
Even eight successes give a one-sided exact 95% lower bound of only
`0.05^(1/8) = 0.688`. No pooling across different distributions.

## Why the two precision checks failed

In both failures the upper probability for contrast 0 of prior block 2
(zero-based coordinate 67) used its own mass at 50. Both point estimates
were inside the allowed error of 0.001. The sum of absolute error and
the larger simultaneous interval allowance exceeded it. Both intervals
covered truth.

| Case/trial | Chosen | Error / tolerance | Allowance / tolerance | Sum |
| --- | --- | ---: | ---: | ---: |
| 28/0 | B | 0.306045 | 0.700456 | 1.006501 |
| 32/2 | P | 0.225366 | 0.842899 | 1.068265 |

Only 32/2 reversed the training preference on independent data. B/P loss
ratios of 0.6946, 0.4916 and 1.2968 forced P. Held-out ratios were 0.3163,
0.3533 and 0.3149. The largest movement was B's first mapped component
(slot 8), from 91.451 to 21.889. We have no full randomized integration of
B on that fit. Switching would have improved the observed proxy. Its effect
on precision is unknown. In 28/0 B already had the smaller held-out loss.

The two failed coordinates together attribute 99.65% of measured linearized
variance to the coarse calculation, 0.011% to the correction and 0.339%
to twice their covariance. These are empirical contributions at the measured
ratio. The original simultaneous intervals remain the decision procedure.

## Follow-up diagnosis

The [post-study check](PAIRED_PROXY_REVIEW.md) compared the selected method's
proxy and measured coarse variances using a common training linearization.
Median within-fit Spearman correlations by case ranged from 0.955 to 0.980.
The proxy identified the most variable genuine quantity in 38/64 fits,
including both precision failures. It was sometimes off by as many as
13 ranks. This compares coordinates within the selected method. It cannot
tell us which method would have given smaller integration error.

For the upper probability let M be the mass, Y the CDF numerator and
S = M − Y the small upper-tail integral. The signed variance terms below
are in squared tolerance units at the combined estimate, including the
denominator and replicate count.

| Case/trial | Tail | Scaled mass | Minus twice covariance | Coarse sum |
| --- | ---: | ---: | ---: | ---: |
| 28/0 | 0.038554 | 0.000021 | −0.000481 | 0.038093 |
| 32/2 | 0.057595 | 0.000202 | −0.002626 | 0.055171 |

The small tail drives the observed noise. The data do not support spending
extra calls on the fine correction or changing the mass estimate. They
also give no basis for an endpoint-specific adjustment.

## Next decision

Close the selector. Investigate a single source of mismatch common to both
methods. The coefficient fit centers globally, although the stratified
integrator integrates each component with fixed counts. Global regression
penalizes between-component differences that fixed counts already remove.
Derive a training objective centered within each stratum and weighted by
squared mass over fixed count. Use a shared coefficient matrix so that the
known zero-integral controls still cancel over the whole mixture. Different
coefficients per component could bias the integral.

Test this idea first by exact finite enumeration including an adverse case,
signed tail and denominator covariance, then bound the cost of any fit with
independent pilot and evaluation draws. Stop if the mechanism lacks a
measurable benefit. The objective approximates randomized-net efficiency
and could fail there. No retuning the closed selector or repeating its screen.
Numerical coverage, transfer to archived evidence, player calibration and
observational review remain separate.

## Audit and reproduction

[Fitted checks](audits/2026-12-15-paired-checks.json) and the
[study receipt](audits/2026-12-15-paired-selection.json) retain both
decisions and hashes. The build charged 12,512,643 target calls including
verification. Peak standalone and study costs were 156,722 and 195,890.
Read-only replay reproduced every byte of 64 objects and the manifest
(383,704,036 bytes). Loop timers recorded 616.26 and 817.58 seconds excluding
fixture setup. These are process measurements, not elapsed calendar time.
The local evidence store is excluded from Git. The pinned producer requires
an empty store for a new build. Use the recorded environment and original
producer revision for reconstruction. Replay never adds independent trials.

```sh
export PYTHONPATH=src OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
store=data/derived/paired-selection-v1
id=d35e40dc0db2fce9a469d06d6f1af4a0f2353123740ab8c087bd88b251b34c9d
.venv/bin/python -m scripts.check_fitted_pair
.venv/bin/python -m scripts.paired_selection_study --store "$store" replay "$id"
.venv/bin/python -m scripts.analyze_paired_selection --store "$store" "$id"
.venv/bin/python -m scripts.review_paired_proxy --store "$store" "$id"
```

The build command at the producer revision is
`.venv/bin/python -m scripts.paired_selection_study --store "$store" build`.
Run the diagnostic scripts at the reviewed branch revision. The first
analysis attempt failed to serialize a NumPy integer failure count. The
report now converts those two counts explicitly and the regression test
covers a nonempty failure. Only analysis of saved evidence was repeated.
