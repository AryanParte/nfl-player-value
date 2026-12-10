# Full-family allocation results — December 6, 2026

**Reject progression; no CAVAA module is admitted.** The full-family worst-
coordinate allocation fails precision and increases combined fresh-case scaled
MSE by 7.30%. All 256 independent constructions complete, retaining 768 paired
outcomes. There are no execution failures or unattempted trials.

[Design 17a86ec](FAMILY_ALLOCATION_DESIGN.md) freezes all alternatives, draws and
decision rules before evaluation. Producer `64e7573` preserves the historical
numerical kernels and prior adapters byte for byte. No seed, sample budget,
prior, interval, tolerance, player model or admission rule changes after results.
The full-family sum rule is a diagnostic, not an eligible fallback.

## Complete result

Precision cells are successes / 64; 58 are required on **every** target.

| Case | Scope | selected8 | family_sum | family_max | Sum MSE / baseline | Max MSE / baseline |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 20, curved | Consumed geometry, fresh draws | 0 | 0 | 0 | .9947 | 1.2683 |
| 23, mixture | Consumed geometry, fresh draws | 64 | 64 | 64 | .9983 | 1.0948 |
| 24, curved | New geometry and draws | 8 | 8 | 5 | 1.0012 | 1.0684 |
| 25, mixture | New geometry and draws | 64 | 64 | 64 | .9467 | 1.2829 |

The candidate's new-case combined MSE ratio is **1.0729507774**, above .9;
the new mixture ratio 1.2829 also exceeds 1.1. All deliberately wrong endpoint
families are rejected. Every point estimate meets tolerance, but **363** paired
outcomes fail with the original numerical allowance: 120 baseline, 120 sum and
123 max. No confidence set is wholly outside its tolerance band. This is
insufficient precision, not proof of zero numerical error or validated scoring.

Joint coverage counts (baseline / sum / max) are 63/63/63, 64/64/62, 63/63/61
and 62/61/62 on cases 20/23/24/25. No arm triggers the frozen multiplicity-adjusted
undercoverage flags. That does not establish nominal .95 coverage. The candidate's
lowest marginal coverage is **55/64**, on case 25 coordinate 39, with descriptive
pointwise exact 95% interval **74.98%–93.36%**. This coordinate was selected
posthoc; the interval is not simultaneous. The audit retains all 75 counts,
intervals and undercoverage p-values for each method and target.

## Why the proposed repair fails

The scope correction rarely changes the sum allocation on curved cases:
family_sum agrees exactly with selected8 in **58/64** case-20 and **60/64**
case-24 constructions. Its precision is unchanged. Thus omission of sensitivity
blocks from the pilot was not a sufficient explanation of those failures.

The max objective does change counts: it agrees with selected8 in only 3/64 and
12/64 curved constructions. It optimizes the declared finite surrogate exactly,
but its prediction does not transfer to actual randomized-net variability:

| Curved case | Candidate / baseline pilot worst-variance loss | Candidate / baseline observed worst coarse variance |
| --- | ---: | ---: |
| 20 | .8639 | 1.1818 |
| 24 | .8839 | 1.1173 |

Both columns average per-construction maxima over the complete tolerance-scaled
ratio family. Pilot losses extrapolate with 1/n; randomized QMC variance need
not obey that rate. Independent pilot noise and a sum-versus-max objective
change can also matter. This evidence does not identify one unique mechanism.
On new mixture case 25, average observed maximum variance falls slightly while
MSE rises, so variance-objective improvement alone would still be insufficient.

At the same posthoc worst candidate lower-CDF coordinate (prior block 1,
contrast 0), candidate RMS numerical SE rises from .00028364 to .00030670 on
case 20 and from .00023598 to .00025076 on case 24. Coarse variance accounts for
over 99.9% of the checked curved mean/CDF variance. The correction remains
important for some much smaller mixture-mean variances; it is not globally zero.
Signed component covariance is retained: the checked candidate CDF has +2.44%
cross-component contribution on case 20 and -.88% on case 24. Diagonal variance
is spread across all eight proposal slots, rather than one starved slot. Slot
labels are not stable identified modes across fits.

**Decision:** retain the rejection; stop further sum/max allocation tuning and
automatic basis-degree expansion. The next bounded unit should investigate
conditional integration of one variance hyperparameter as a way to reduce coarse
variation, rather than reallocating the same noisy integrand. Before new tests,
freeze its independent dimension-selection rule, inner quadrature/error checks,
complete target-work cap, known-answer families and decision rules. First verify
the conditional-expectation identity and numerical bias on analytic controls;
do not launch a broad study if those checks or the fixed-work budget fail.
This is a hypothesis, not a validated replacement or permission to loosen limits.
Archived transfer, the 192-fit player calibration, participation and observational
admission remain required. No new NFL or sealed scoring outcomes are read here.

## Verification, storage and cost

Independent checks cover own-normalizer covariance algebra, negative ratios,
positive block rescaling, late-prior allocation signals, wrong-endpoint exclusion,
exact discrete optimization against brute force, and objective tie rules.
In the Gaussian/Student test fixture, nested prefixes match the unchanged
component integrator exactly. A known negative integral and unequal mixture
masses check full-density weighting.
Corrupt counts, normalizers, identities, assessments and work receipts fail.
Incomplete evidence cannot pass and synthetic evidence replays exactly.

The complete semantic analysis reconstructs every fitted identity, allocation,
weighted component total, numerical assessment and final decision. Exact full-
study replay reconstructs all 256 objects plus the manifest byte for byte in
594.62 seconds. The separate replay preflight also revalidates the full saved
study. Replay adds zero independent trials.

The original build takes **562.85 seconds** with two workers. Standalone work is
149,169–149,775 requests per method, below 160,000. Shared union work is
149,189–202,447, below 480,000. Every arm receives the same 2,048 coarse and
32 correction points per replicate; union reuse buys no additional samples.
The 256 raw objects total **4,030,340,242 bytes**, outside Git.

Only about 200 MB was initially free. To remove this concrete blocker, 471
byte-identical completed replay files were verified against both their names
and canonical copies, then atomically replaced with hard links to those copies.
All paths, hashes, unique artifacts and manifests remain preserved; 11,700,470,789
duplicated bytes were consolidated. These stores are immutable: a future tool
must never edit a linked object in place. The local receipt is
`work/family-allocation/deduplicated-replays.json`. No other repository is touched.
No dependency, paid service or recurring operating cost is added.

Report: `64ee270b9739554864f4d639054a03e0eaf121a6e1c154eb7649d24d61c935ff`.
Store: `data/derived/family-allocation`. The source-bound
[audit](audits/2026-12-06-family-allocation.json) records the complete metrics and
diagnosis. With the pinned environment and retained store:

```sh
PYTHONPATH=src OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 .venv/bin/python -m scripts.allocation_study --store data/derived/family-allocation verify REPORT_ID
PYTHONPATH=src OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 .venv/bin/python -m scripts.allocation_study --store data/derived/family-allocation replay REPORT_ID
PYTHONPATH=src OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 .venv/bin/python -m scripts.analyze_family_allocation data/derived/family-allocation REPORT_ID
```

Research raw stores remain local; Explorer release packages do not retain them.
All 17 modules remain unadmitted. The local Week 13 Explorer refresh and the
owner-merged production timeout repair are operationally separate from this
archived scoring prerequisite. Neither creates an MVP ranking.

[PR #47](https://github.com/AryanParte/nfl-player-value/pull/47) contains the
implementation, complete rejection and learning report. Review own-normalizer
covariance, the exact objectives, standalone/union work and the interpretation of
failed precision. Hosted CI is pending at this report commit; inspect the final
head checks separately from local verification.
