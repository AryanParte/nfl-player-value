# Triangular transport — curved gains, mixture and work failures

All 32 constructions complete. The frozen change of coordinates reduces curved
diagnostic energy by 74.5%–79.3%, but worsens both mixture cases and exceeds the
prospective work cap. The overall decision is **reject**. Semantic validation and
exact read-only replay reproduce all 33 files. No numerical coverage campaign or
NFL validation follows; all 17 CAVAA modules remain unavailable.

## Complete frozen comparison

| Geometry | Complete | Candidate/baseline energy | Worst coordinate ratio | Maximum prospective calls | Decision |
| --- | --- | --- | --- | --- | --- |
| 20, curved | 8/8 | .206843 | .654760 | 168,028 | Energy/coordinate rules pass; work fails |
| 25, mixture | 8/8 | 6.563645 | 111,078.481 | 167,766 | Energy, coordinate and work rules fail |
| 26, correlated curved | 8/8 | .254877 | .750878 | 168,043 | Energy/coordinate rules pass; work fails |
| 27, displaced mixture | 8/8 | 6.165612 | 94,664.127 | 167,796 | Energy, coordinate and work rules fail |

Requirements remain <=.5 curved energy, <=1 mixture energy, <=1.1 every coordinate
and <=160,000 prospective calls. These are centered iid variance proxies on
dependent nets under two different sampling measures, not QMC error, confidence
coverage or a pointwise paired comparison. All four geometries are consumed
development examples; fresh draws do not make them new football validation.

## Failure analysis

Every one of the 99 coordinates improves in each curved case and worsens in
each mixture case. Genuine lower/upper-CDF group ratios are .163571–.229716 on
case 20 and .209472–.283413 on case 26. The corresponding mixture ranges are
5.687190–22.488722 and 5.068067–18.366451. Thus failure is not confined to a
near-zero denominator or deliberately wrong endpoints. The enormous worst
coordinate ratios are mass coordinates with very small baseline variance; they
are not absolute expected-point errors or player-score changes.

The mixture problem has two parts. Plain, uncontrolled energy increases from
3,599.76 to 4,725.07 and from 3,738.68 to 4,511.07. Controls then leave about
12.9%/13.5% of that energy, versus 2.6%/2.6% in physical coordinates. The global
map changes both sampling geometry and how well the fixed control family
approximates the physical functionals. This supports preserving the physical
representation in further research, not selecting an arm by its known case label.

Fitting ESS is 3,733–4,823 of 8,192 points, and residual scales are stable across
constructions. Maximum round-trip error is 4.44e-15. These diagnostics argue
against simple weight collapse or a missing Jacobian, but do not prove a
well-approximated target or identify a unique cause of the mixture deterioration.
All components, priors and signed normalizer covariance remain in the analysis.

Cost failure is separate from accuracy. The original physical proposal costs
9,900–10,561 calls; map fitting costs 8,192; latent proposal/controls/allocation
cost 14,112–14,491. The unchanged prospective integration costs 135,168 more.
Comparator-only controls/allocation and diagnostic draws are correctly excluded
from that standalone projection and retained in experimental work. No charge is
dropped to pass the limit; the worst construction exceeds it by 8,043 calls.

Close this fixed candidate. No order/basis/ridge search, larger budget, favorable
subset, target-label routing or interval/gate change follows. The next bounded
design must preserve the useful physical proposal/controls and prove the full
density and known expectations for any added transported components. It must
also identify actually reusable proposal-fitting evidence or another justified
cost reduction before outcomes. Reusing fitting evaluations is only a hypothesis;
the current implementation does not provide it. Verify those identities and
costs before a new frozen development comparison. Numerical coverage, archived
transfer, player calibration and observational admission remain separate gates.

## Implementation and verification

Design `6ece70a` and producer `c0b88b6` precede all development outcomes. The
original package and historical numerical producers remain unchanged. New code
fits a triangular location map with bounded nonlinear features, explicit inverse
and positive constant Jacobian. Physical priors and functionals are pulled back
with the Jacobian; latent moments never replace player contrasts. Full support
is preserved, without a uniform tail-quality guarantee.

Independent finite-difference Jacobians, normal densities, signed quadrature
answers and augmented least squares pass. An intentionally omitted Jacobian
gives the wrong integral in the analytical test. The small integration test
caught shared work counters contaminating the second fit's receipt; isolated
proposal receipts now also charge the common experiment ledger. This was fixed
before outcomes. Corruption, domain separation, complete denominators, saved
stops and exact replay checks pass.

Local `make check` passes: 686 Python tests, 27 frontend contracts, Ruff/adopted
formatting, TypeScript, build and syntax/whitespace. Seven focused tests pass.
These software results do not establish numerical-error coverage. The separate
CI repair retains all checks and allows 20 minutes after the prior 3.11 job
passed its checks but hit 15 minutes during artifact upload; see [CI evidence](CI.md).
Inspect [PR #53](https://github.com/AryanParte/nfl-player-value/pull/53) for hosted status.

Original experimental work is 1,700,658 target calls; storage is 32,253,220 bytes.
Exact replay repeats the computation read-only and is not additional independent
evidence. Timings and source hashes are in the [audit](audits/2026-12-12-transport.json).
There is no new dependency, paid service, deployment or automation change.

```sh
PYTHONPATH=src OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 \
  .venv/bin/python -m scripts.transport_study \
  --store data/derived/transport-feasibility-v1 replay \
  dde6966626814adc89863dd1ca38f7b1cbbd22b023a20a4ab45a38ce7dfa1b08
```

First-unit cumulative 2026 CAVAA and both benchmark sensitivities, negative
contributions, eligibility separate from benchmark membership, and required
defensive attribution/comparability work remain unchanged. Explorer publication
does not certify a ranked leaderboard or scored history.
