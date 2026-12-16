# December 16 decision on fixed-count control regression

**Reject the change.** Training variance improved in all 32 synthetic fits.
The improvement survived in only two held-out fits and five comparisons of
actual randomized coarse variance. Neither curve reached the required
precision. No football model, benchmark, exposure decision or interval changed.

## What the experiment isolates

The [exact finite checks](WITHIN_STRATUM_IDENTITY.md) passed at `99646b8`.
A common slope preserves all linear integrals across the mixture. The adverse
pair demonstrated how pointwise improvement can increase integration noise.
The [fresh comparison](WITHIN_STRATUM_STUDY.md) was frozen at `5e68552`.
The physical proposal, controls, pilot counts and randomized draws are shared.
The intervention changes the centering and weighting of the regression together.
The study cannot estimate their effects separately.

Each row covers eight independent fits. Ratios compare within-stratum to
pooled slopes using sums over fits and all 99 columns. Values under one
favor the new fit. Scrambles measure empirical variance across 64 randomized
coarse estimates within each fit. Precision counts use both integration levels.

| Case | Training | Holdout | Limit | Worst column | Scrambles | Precise pooled | Precise within |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 34 curved | 0.981340 | 1.017643 | 0.5 | 1.040216 | 1.011198 | 6/8 | 6/8 |
| 35 mixture | 0.993794 | 1.010504 | 1.0 | 1.025094 | 1.014574 | 8/8 | 8/8 |
| 36 curved | 0.965061 | 1.012213 | 0.5 | 1.037944 | 1.004999 | 0/8 | 0/8 |
| 37 mixture | 0.988145 | 1.020941 | 1.0 | 1.065769 | 1.023578 | 8/8 | 8/8 |

Every individual proxy ratio passed the 1.1 limit. Every aggregate failed
its own limit. At least 90% precision per case requires eight of eight here.
All fits in both arms rejected the deliberately misplaced endpoints. The new
sets covered every truth in 32/32 fits. The pooled arm missed masses 0 and 25
in 36/4. Eight successes per case give only a 0.688 one-sided 95% lower
confidence limit. This descriptive count cannot certify coverage.

## Why training gains disappeared

Let A denote a pooled residual and D the extra adjustment. The change in
variance is Var(D) − 2 Cov(A,D). The table scales those terms by pooled
variance on the independent diagnostic sample. The upper columns separately
pool the 24 genuine upper probabilities, preserving each prior's mass.

| Case | Added variance | Covariance term | Upper training | Upper holdout | Upper scrambles |
| --- | ---: | ---: | ---: | ---: | ---: |
| 34 | 0.017931 | −0.000289 | 0.980841 | 1.021063 | 1.005553 |
| 35 | 0.006192 | 0.004313 | 0.993381 | 1.008464 | 1.013385 |
| 36 | 0.026843 | −0.014631 | 0.962075 | 1.011320 | 1.003997 |
| 37 | 0.011790 | 0.009150 | 0.988157 | 1.017981 | 1.012056 |

The new adjustment explains some residual variation on the curves. Its own
variance costs more than that gain. On the mixtures the cross term adds noise.
These are finite-sample observations. All four actual aggregate coarse
variance ratios also exceed one. The comparison alone cannot diagnose
population overfitting or establish that all fixed-count regressions fail.

The new method failed precision on 16 lower and 25 upper probabilities.
The pooled fit failed on 14 lower and 23 upper probabilities. No means failed.
Every point estimate was within tolerance. For the new method the largest
failed point error was 0.520 of tolerance. In eight failures the numerical
allowance alone exceeded the entire tolerance. In the remaining 33 the sum
of error and allowance exceeded it. Simultaneous coverage and adequate
precision answer different questions.

Summed linearized variance across the 41 failed coordinates in squared
tolerance units is 2.666190 coarse + 0.000228 correction − 0.002879
cross term. These coordinates are dependent. Extra fine-correction calls
would address very little of the measured variance. The decision uses the
unchanged full Fieller sets.

## Failure analysis beyond the candidate

After rejection, the [projection diagnostic](WITHIN_STRATUM_DIAGNOSIS.md)
was specified in `199c0a1`. It reproduces the independent diagnostic losses
on the same consumed points, then removes every direction represented by
the existing centered control columns. QR also allows extra directions
under aliasing. No held-out coefficients are fitted or used for estimation.

| Case | Remaining pooled variance fraction | Remaining upper fraction |
| --- | ---: | ---: |
| 34 | 0.883919 | 0.877953 |
| 35 | 0.865846 | 0.848814 |
| 36 | 0.889913 | 0.886037 |
| 37 | 0.866510 | 0.858199 |

The maximum QR check error was below 6.4e-14. Even this optimistic
calculation leaves about 88–89% on the curves against a 50% target.
Stop changing coefficients inside this fixed basis and allocation.
This is a finite-sample diagnostic of the variance proxy. It does not
bound randomized integration efficiency in other designs.

## Next scoring decision

Investigate whether the actual log-precision posterior can supply an
independent control direction through its gradient. For a smooth density
p and vector field v with vanishing boundary flux, the integral of
div(p v) is zero. Under a full-support proposal q, a control is
(p/q) times (div v + v · grad log p). It can follow the target geometry
that a fixed Gaussian basis misses. Each prior requires its own gradient
and mass. This is a hypothesis, with no fitted alternative or new gate.

First derive the collapsed likelihood gradient including the integrated
game term and any eliminated aliases. Compare with independent derivatives
and exact signed examples, including a boundary counterexample. Require
finite variance and a same-solve cost bound before any new screen. Stop
if derivatives require extra posterior solves outside the existing budget.
Do not tune on cases 34–37 or launch powered tests of this rejected method.
Powered numerical validation, archived transfer, 192 player-calibration
fits and observational admission remain outstanding.

## Evidence and reproduction

The [receipt](audits/2026-12-16-within-stratum.json) binds producer
`3b963d7e82ce439c5e35965e4df6cac0895e5e68`. Reversed conditioning agreed
within 1.06e-13. The build charged 5,042,958 calls. Peak standalone and
study costs were 149,690 and 157,882. The separate projection verified
262,144 held-out calls, bringing the maximum to 166,074 including verification.
The build and read-only replay loops took 130.66 and 162.19 seconds after
fixture setup. All 32 compressed records and their manifest reproduced
exactly (129,039,354 bytes). Replay provides no new trials.

Use the recorded environment and an empty store at the producer revision
for reconstruction. For the existing local evidence use replay. Analysis
and projection are available at `cbd9b54` and later.

```sh
export PYTHONPATH=src OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
store=data/derived/within-stratum-v1
id=537a0dc552b4674f081bcb3c35c7256f17cbea5903b44dce0dc145d940fd45c6
.venv/bin/python -m scripts.within_stratum_study --store "$store" replay "$id"
.venv/bin/python -m scripts.analyze_within_stratum --store "$store" "$id"
.venv/bin/python -m scripts.within_stratum_span --store "$store"
```

The build command takes `build` in place of `replay "$id"`. The local evidence
store is excluded from Git. The post-study scripts report diagnostic values
and cannot authorize any player contribution.
