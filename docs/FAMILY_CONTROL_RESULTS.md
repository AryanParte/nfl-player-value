# Full-family control comparison — December 3, 2026

**Reject progression of this candidate.** All 512 requested constructions
complete. The full-family layout lowers the new families' combined scaled MSE
by 18.7%, but only 38/64 trials on the new curved target meet the frozen precision
requirement (at least 90%). The comparator has 39/64. Better average error does
not resolve the numerical prerequisite to player calibration. All 17 CAVAA
modules remain unavailable; no leaderboard or defensive score is admitted.

## Frozen comparison and scope

[Design](FAMILY_CONTROL_DESIGN.md) and
[policy](../config/family-control-preflight-v1.json) were committed at `17572f2`
before new results. Original producer `5dc5b5b` leaves every historical package
module unchanged. It compares the existing four endpoint anchors with at most
eight directions per proposal component, selected from every contrast/prior
block using independent training data. Each block retains its own mass.
Selection uses weighted feature geometry, not evaluation results or known answers.
The regression, sampling budget, intervals and .01-SD/.001-CDF limits stay fixed.

There are 64 trials per arm on each of four targets. Targets 16/17 are consumed
regression geometries with fresh draws. Targets 18/19 are prospectively specified
curved/mixture families with eight contrasts and three prior blocks. Their means
and quantiles have independent normal/Student-t convolution answers, checked
against reversed convolution. Target/prior constants and seeds were not tuned
after results. No NFL inputs or sealed scoring evaluation enter this study.

| Target | Comparator precision | Candidate precision | Comparator joint coverage | Candidate joint coverage | Candidate / comparator scaled MSE |
| --- | ---: | ---: | ---: | ---: | ---: |
| 16: consumed curved geometry | 64/64 | 64/64 | 59/64 | 55/64 | 1.267 |
| 17: consumed mixture geometry | 64/64 | 63/64 | 62/64 | 58/64 | 1.413 |
| 18: new curved family | 39/64 | **38/64** | 62/64 | 63/64 | 0.876 |
| 19: new mixture family | 64/64 | 64/64 | 63/64 | 63/64 | 0.369 |

Both arms complete every construction and reject all 512 wrong-endpoint families.
There are 25 comparator precision failures and 27 candidate precision failures;
none are removed. The frozen new-family efficiency screen passes: combined ratio
0.8126564351, with neither new family's ratio above 1.1. The candidate precision
screen fails, so `progress_to_further_validation` is false. The two regression
geometries have adverse MSE and coverage comparisons, which remain visible even
though they do not enter the declared new-family efficiency ratio. Their four
nonzero endpoint directions all remain available (extra slots are zero-padded),
and the arms use different evaluation scrambles. These observed comparisons do
not establish that changing the layout caused worse coverage.

The candidate's 55/64 simultaneous coverage on target 16 is 85.94%, with exact
pointwise 95% interval 74.98%–93.36%. Its one-sided undercoverage p=.004439 does
not cross the frozen .01/4 family threshold. The minimum candidate marginal
coverage is 54/64 (84.38%). Nonrejection by this small, multiplicity-adjusted
screen does **not** establish nominal 95% coverage. No interval is enlarged,
critical value reduced, gate relaxed, or numerical certificate issued.

## Failure analysis and next decision

The complete semantic analysis validates every construction and recomputes its assessment.
Every point estimate in both arms is inside its tolerance; no confidence set is
wholly outside its tolerance band. All 52 precision failures concern CDF
endpoints, where point discrepancy plus numerical allowance exceeds the frozen
limit. They are insufficient precision, not demonstrated out-of-tolerance bias.
The coverage shortfall above remains a separate concern.

At the candidate's worst new-curved-family CDF coordinate (prior block 2,
contrast 0 upper endpoint, zero-based), RMS delta-method numerical SE is
0.0002170 versus 0.0002139 for the comparator at the same coordinate. The coarse
integral contributes 99.9896% of the candidate's measured variance, correction
0.00784%, and twice their covariance 0.00254%. Paired plain SE is 0.0002326;
control reduction at this bottleneck is modest. Both arms fail that coordinate
in 14/64 trials. Thus lower average MSE across the family does not remove its
worst-coordinate precision bottleneck.

All new-family candidate components use all eight selected slots. Aggregated over
512 component fits on target 18, selected directions come from prior blocks 0/1/2
159/2,016/1,921 times. Every prior is represented across the experiment, not
necessarily in every component. This rules out an accidentally empty candidate
basis or an entirely omitted prior block from the experiment. It does not prove that eight selected directions
span the useful response variation. Signed covariance is retained, including
negative terms. The mixture family's worst selected mean has approximately 51.3%
correction variance, so the curved-CDF diagnosis must not be generalized to every
coordinate. These posthoc selected coordinates describe saved results and use the
same coordinates for both arms; they do not change the decision or prove a unique
cause.

The next bounded action is a preregistered training-pool capacity/response-fit
diagnostic: distinguish loss from compressing the endpoint pool to eight
directions from insufficient approximation by affine-probit features themselves.
The current unsupervised selection maximizes residual feature norm, which need
not maximize variance removed from the declared normalized responses. This is a
modeling hypothesis, not a demonstrated cause or permission to increase features.
Use independent training draws and at most one scientifically justified successor;
freeze its complete-family error/coverage rules before new evaluation. Do not
rerun the unchanged powered study, top up this comparison, or carry this rejected
layout into the archived NFL gate. Player calibration and observational
attribution review remain separate prerequisites.

## Execution failures, recovery and evidence

The first execution writes every one of its 64 immutable batch objects, then
fails while constructing the final manifest: `environment()` omitted a required
argument. This is a metadata failure after all numerical constructions, not a
failed or missing trial. The missing final manifest is retained as an explicit
execution failure in the audit; its empty stdout and error log remain local.

Repair `2c3cc58` adds the version-2 environment argument to the writer and reader.
The recovery script proves that these **two metadata arguments are the only
changes** to the original three-file numerical producer. It rejects any other
source difference. It then reconstructs the same draws against a read-only view
of all original object hashes. A changed, missing, duplicate or corrupted object
prevents finalization. Only after every original object matches can it publish
the missing manifest. This is deterministic reconstruction, not 512 new trials,
a favorable retry, or a changed estimator.

Recovery succeeds for **all 64 original objects**, preserving every byte and
writing only the missing manifest. It takes 902.159 seconds. The original object
mapping digest is `9926afc5cedd3185adf6a34e38bef2daafcd15403ed3059ee7757bef08813f72`.
The full saved-result diagnosis subsequently passes semantic validation.
A subsequent ordinary **read-only full replay passes for all 64 objects and the
manifest**, taking 1080.588 seconds after its complete semantic
preflight. Both final decisions and all trial bytes match; no new coverage trials
are counted. The final report contains 65 files totaling 2,263,702,768 bytes.

The [compact audit](audits/2026-12-03-family-controls.json) records the manifest,
original/reconstructed producers, environment, full summaries, work, inventory,
semantic checks, recovery and variance diagnosis. Raw 2.26-GB research evidence
remains local; it has not been given durable remote retention. Hashes in Git do
not substitute for retaining those objects.

| Binding | SHA-256 / revision |
| --- | --- |
| Frozen policy | `db718113b8a9422de9007183682de1c11a3640143272810b73deae8b2f46e59e` |
| Unchanged numerical package | `8bd95cbcb8ac051949d84dc7d28a20234bfaca1522a8a66b8ee668b27bc57b7e` |
| Original adapter | `d8f551f18f33c1e3c7dd3816f4bf5c652ad58eddd762a733a840a1ede0f84fed` |
| Reconstructed adapter | `dd0bff53d475c2f374b6b9db12a43905296307c3b2926d2b25e1614620477252` |
| Final manifest | `475afffe962ff641ed7bc4f13e3f5c158cbc09aa0369a48421d3619a546aa06a` |
| Finalizer / exact reconstruction | `2c3cc58e9a8d62d9cc3258584891755d103777d9` |

## Verification and review

Local `make check PYTHON=.venv/bin/python` passes 614 Python tests, Ruff/format,
27 frontend contracts, TypeScript/build, compilation and whitespace checks.
The subsequent three diagnostic tests pass after the final analysis change.
Hosted [run 47107988334](https://github.com/AryanParte/nfl-player-value/actions/runs/47107988334)
passes Python 3.11, 3.12 and 3.13 plus dashboard/Chromium on complete numerical
and diagnostic code `4976590`; the observed Python 3.12 log reports 615 tests.
The earlier repaired producer also passes all four jobs. These software results
are separate from the scientific rejection.

Tests cover zero-integral controls under Student-t sampling, all prior blocks and
their normalizers, signed values, degenerate/collinear selection, independent
least-squares answers, convolution answers, complete failed denominators,
corruption and exact-only recovery. The manifest lifecycle test now reaches real
writer/reader environment validation without live NFL downloads. Self-review
caught and fixed a diagnostic that would otherwise have understated asymmetric
Fieller failures: the analysis uses the original point discrepancy plus the
larger one-sided numerical radius, exactly as the frozen gate does.

Initial hosted CI fails a new mass-rescaling test by about 1.3e-11 near an inverse
normal CDF boundary. Decimal multiplication changes the input's last bit, which
the inverse CDF legitimately amplifies. The repair tests extreme probabilities
with exact binary scaling and exact equality, and separately keeps the original
tight decimal-scaling tolerance on an interior-probability fixture. Production
clipping and numerical tolerances are unchanged. This is a portability repair,
not a weakened assertion or scientific pass.

Review [PR #44](https://github.com/AryanParte/nfl-player-value/pull/44), focusing on
independent fitting, own-mass indexing, complete decision families, adverse
coverage, and the distinction between metadata recovery and new validation.
No new dependency, service, purchase, model admission, automation or other
repository change is part of this unit. Development remains 5:00 AM
America/New_York; deployed Explorer refresh stays independent.

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=src .venv/bin/python \
  -m scripts.family_study --store data/derived/full-family-controls verify 475afffe962ff641ed7bc4f13e3f5c158cbc09aa0369a48421d3619a546aa06a
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=src .venv/bin/python \
  -m scripts.analyze_family_controls data/derived/full-family-controls 475afffe962ff641ed7bc4f13e3f5c158cbc09aa0369a48421d3619a546aa06a
```

The recovery command is intentionally refused once a manifest exists. Do not
delete evidence or run it again. The ordinary `replay` subcommand reconstructs a
complete saved report read-only; repeated computation never adds coverage trials.
