# Protected transport: work repaired, mixture accuracy still fails

All 32 frozen constructions complete. Retaining the physical proposal alongside
the mapped proposal preserves strong curved-case gains and brings every work
projection below 160,000 calls. Both mixture cases still worsen, so the complete
decision is **reject**. All 17 CAVAA modules remain unavailable; this is numerical
development evidence, not a scoring module or a numerical-coverage certificate.

## Frozen comparison

| Geometry | Complete | Candidate/baseline energy | Worst coordinate ratio | Maximum standalone calls | Decision |
| --- | --- | --- | --- | --- | --- |
| 20, curved | 8/8 | .256860 | .593216 | 152,285 | Feasibility rules pass |
| 25, mixture | 8/8 | 1.206687 | 1.451791 | 151,774 | Energy/coordinate rules fail |
| 26, correlated curved | 8/8 | .298235 | .714161 | 152,340 | Feasibility rules pass |
| 27, displaced mixture | 8/8 | 1.118025 | 1.498716 | 151,799 | Energy/coordinate rules fail |

The unchanged requirements are <=.5 curved energy, <=1 mixture energy, <=1.1
every coordinate and <=160,000 prospective calls. Energy is a centered iid
variance proxy on dependent nets, not measured QMC error or confidence coverage.
All four geometries were already consumed development examples. Fresh random
draws do not make them fresh football validation. No failed or unattempted
construction is omitted; all 99 quantities and three prior settings remain.

## Genuine cost reduction

The physical protected proposal is retained at mass .5, with its full density
in every denominator. A fixed normal/t5 latent mixture is mapped with the exact
Jacobian. The combined basis includes the density bridge and both known-integral
control families. No second proposal optimizer runs.

The map reuses the original two EM rounds' 4,096 saved coarse-density evaluations,
reconstructing and verifying each input proposal, node set and density receipt.
Those original calls remain charged in proposal fitting. Joint coefficient
regression reuses the two 2,048-row physical/latent fitting batches, correctly
converted to the combined density. Both reuse stages make exactly zero new
target calls. No evaluation sample enters either fit.

Original construction work totals 1,194,478 calls. A complete semantic diagnostic
reconstruction adds 589,824 explicitly recorded calls; it is verification of the
same evidence, not new independent trials. The build records both costs, and each
construction plus its semantic check stays within 200,000. Original integration
budgets and the 160,000 prospective cap remain unchanged.

## Failure analysis and decision

All 99 coordinates improve on each curved case. Mixture cases worsen in 92 and
76 coordinates, including genuine means and endpoints. Their prior/endpoint
group ratios reach 1.3122 and 1.3369. Failure is broad enough that a nearly-zero
mass variance is not its explanation.

Mixture plain energy rises from 3,583.71 to 5,467.47 and from 3,758.56 to 5,198.11.
Controls leave a smaller fraction of that energy than the physical comparator,
but the increased sampling variance outweighs that benefit. The fixed .5 blend
protects support and bounds density ratios; it never guaranteed equal efficiency
to the better representation. Fitting ESS is 1,425–1,851 of the 4,096 reused
training evaluations, which describes concentration rather than independent
sample size or calibrated uncertainty.

A separate **posthoc diagnostic**, verified against exhaustive synthetic
allocation enumeration, computes the best allowed sample counts conditional on
the observed component variances. Its candidate floor remains 1.165468 and
1.101688 times the frozen physical comparator on the mixture cases. Against
the respective comparator floors, the ratios are 1.255752 and 1.110221. Thus
changing counts alone cannot remove the observed variance-proxy failure with
these proposals and fitted controls. These hindsight counts are never used for
estimation, called fresh validation, or substituted for the saved allocations.
This is a conditional diagnostic bound, not a bound on unknown QMC MSE.

Close this fixed candidate. Do not tune its mixture mass, latent distribution,
map, ridge or sample budget on the saved outcomes, promote only the curved
subset, or launch its coverage campaign. The next bounded question is whether
a training-only density-weight objective can select a useful representation
without case labels. First derive its full-family integral objective and known
control expectations, verify them on independent analytical examples, and bound
all fitting/selection work. Only then freeze any fresh comparison. The current
code does not implement that selector or demonstrate it works. No automatic
weight grid/search or relaxed accuracy rule is authorized by this failure.

After numerical feasibility still come numerical-error coverage, archived-model
transfer, 192-fit player calibration and observational admission. Qualification,
defensive evidence/comparability, explanations and ranked history remain required.

## Reproduction and review

Design `29ff66c` precedes tests/outcomes. Producer `bb0ed0d` precedes the complete
comparison. Analytical quadrature checks normalization, the bridge, both control
expectations, signed integrals and a non-unit Jacobian. A separate nonlinear,
permuted density formula and augmented least squares verify numerical identities.
Corrupt reuse/provenance, response changes, random-domain substitution, saved
stops, full work charges and reconstruction are tested. The original numerical
package and historical producer hashes remain unchanged.

Local `make check` passes with 696 Python tests at that invocation and 27 frontend
contracts, Ruff/adopted formatting, TypeScript/build, syntax and whitespace.
The two subsequent diagnostic tests pass separately. Exact-replay evidence,
hashes and timings are recorded in the [audit](audits/2026-12-13-protected-transport.json).
Hosted CI is reported independently in the PR; software success does not admit
a player score. No dependency, paid service, deployment or automation change.

```sh
PYTHONPATH=src OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 \
  .venv/bin/python -m scripts.protected_transport_study \
  --store data/derived/protected-transport-v1 replay \
  f30e95ba2f700c21b7d78dacd16ec976395ff81fb3a1a72d9ab8ff0c3b0a2293
```

First-unit cumulative 2026 expected-point CAVAA, equal-player/opportunity
sensitivities, negative contributions and eligibility/benchmark separation are
unchanged. The deployed Explorer does not provide an admitted MVP leaderboard.
