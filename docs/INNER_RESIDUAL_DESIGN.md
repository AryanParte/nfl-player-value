# Unbiased inner-residual comparison

Frozen December 8, 2026 before new evaluation. Branch is stacked on open PR #48
at 540116c, itself based on #47. Neither fixed quadrature rule from the completed
profile study is promoted, rerun or assigned a wider error interval.

## One candidate and its expectation

Keep the selected8 full-family controls, original proposal, model priors, axis 1,
three own-prior blocks and all eight synthetic contrasts. For retained outer
coordinate y and proposal component j, let g_y(u) be the **controlled** integrand
at the component's conditional quantile, with the full mixture density in its
denominator. Use seven equally spaced midpoint knots u_i=(i+.5)/7. Interpolate
linearly between their values and constantly outside the first/last knot.
Call that vector approximation h_y. Its exact integral is the arithmetic mean
H_y of the seven knot values, including the constant tail intervals.

The candidate is H_y + g_y(U) - h_y(U), U uniform conditional on y. Its conditional
expectation is integral(g_y), regardless of approximation error, provided the
integrals exist. There is no deterministic quadrature bias left unmeasured by
the randomized replicate distribution. This is the known-expectation control
identity discussed in [Owen's variance-reduction chapter](https://artowen.su.domains/mc/Ch-var-basic.pdf),
not a guarantee of reduced variance at fixed cost. Ratios of these integrals can
still have finite-sample bias; the unchanged Fieller/Student-t numerical checks
are required. Floating-point error and proposal tails still need verification.

Seven knots plus one residual cost eight target evaluations per outer point.
Seven is fixed for this exact power-of-two work budget, not chosen from outcomes.
There is no knot/order/axis search, coefficient fitting to evaluation outcomes,
endpoint clipping, changed prior or interval inflation. A conditional control's
expectation is not assumed zero. Signed corrected mass estimates are not clipped;
invalid normalizing mass must be retained as a failed confidence construction.

## Randomization, work and comparator

The original selected8 baseline retains its independent fitted controls and pilot
allocation. Candidate outer counts are those baseline counts divided by eight;
the parent's minimum count is 32, so each remains a valid power-of-two net.
Both receive exactly 2,048 coarse target calls per replicate. Both retain the
same independent 32-point fine-minus-coarse correction. Every target evaluation,
including proposal, fitting, pilot, anchors and residuals, is counted. Each
standalone method remains below 160,000; shared construction cap is 320,000.

Outer nets have the retained normal coordinates, the Student-t radial uniform,
and an additional uniform for the conditional residual. Each scrambled point
has the correct joint uniform marginal. Original mixture masses determine
component weights, never sample fractions. One component/replicate net is
independent of the others. Use original fitting domain [seed,1,target,trial],
baseline coarse [seed,0,target,trial,0], shared correction [...,1], and candidate
coarse [...,2]. The arms share fitting/pilot/correction, not independent outcomes.
Retain aggregate replicate vectors for the candidate's H and g-h terms and their
signed covariance. Component weighting is tested independently and replayed.

## Frozen cases, acceptance and failure handling

Run 64 independent shared constructions on each of four cases: consumed curved
20 and mixture 25, and new correlated curved 26 / displaced mixture 27 specified
in configuration. The new cases change geometry within the previously declared
curved/mixture families; they are not a claim of representativeness of NFL
posteriors. Fix all geometries and seed domains before seeing results. Check
their analytical means and endpoint answers using reversed conditioning before
admitting them as evaluation references (tolerance 1e-8).

Use the unchanged 75-coordinate own-prior mass/mean/CDF family plus every wrong
endpoint. Keep .01 posterior-SD mean and .001 endpoint-CDF precision, including
the original simultaneous allowance; require at least 58/64 precision successes
in **each** case. Keep joint undercoverage alpha .01/4 and marginal alpha
.01/(4*75). Report exact coverage intervals; nonrejection does not prove .95
coverage. In addition, candidate new-case combined scaled MSE must be <=.9 of
baseline and neither new case may exceed 1.1. All gates must pass to justify
further validation; no numerical certificate or player admission follows.

Retain complete, failed and unattempted outcomes in their requested denominators.
Assessment failure is recorded independently per arm, so one invalid candidate
mass cannot erase a valid comparator. Do not retry, top up, select favorable
coordinates or reinterpret failures as passes. Analyze anchor/residual variance,
their covariance, per-prior/functional precision and wrong-endpoint behavior
after the complete experiment. If rejected, report the mechanism and a bounded
next decision rather than testing more knot counts on these outcomes.

Two worker processes, 600 seconds per shared trial, 10,800 seconds overall.
The disk currently has about 475 MB free. Keep lossless zlib-compressed canonical
JSON records with hashes of both compressed and logical bytes, bound decompression,
and retain only the raw replicate/pilot/fitting evidence required by this design.
Cap new evidence at 200 MB and preserve at least 200 MB free. Record storage/time
stops explicitly without deleting existing data. Exact read-only replay creates
no second evidence copy. This storage decision addresses a concrete local limit;
there is no new dependency, service, prior-artifact migration or quantization.

## Verification and scientific scope

Before evaluation, verify the interpolation integral and residual expectation
against analytical polynomials, residual variance against independently integrated
piecewise polynomials, conditional normal/t laws, negative terms, full mixture
weighting, budget enforcement, corruption rejection and failed-arm retention.
Commit the new source/design before running fresh cases; bind the unchanged parent
source hashes. Offline ordinary CI must not launch the full statistical study.

This corrects a numerical approximation mechanism. It does not identify causal
player effects or settle attribution. The first-unit CAVAA benchmark, equal-player
and opportunity sensitivities, cumulative season accounting, eligibility separate
from membership, required defense work and all position-admission gates remain.
The 192-fit player calibration and observational review remain outstanding.
All 17 modules remain unavailable. No NFL outcomes, local servers, deployments,
automation schedules or other repositories are changed by this experiment.
