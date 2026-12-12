# Full-interaction product-kernel feasibility

Frozen December 11, 2026 before implementation tests or development outcomes.
Main is `baac0dd`; the owner merged #47–#51. This new branch starts from main.
The completed pairwise-hinge study remains rejected and is not rerun or tuned.

## One structural alternative

The previous 240-feature additive/pairwise basis cannot express general three-
and four-coordinate interactions. Its empirical training projection floor and
weak independent transfer motivate testing a different function space, not a
ridge-only retry or an automatic polynomial-degree search. This is a bounded
development screen, not numerical coverage or player validation.

Retain the selected8 baseline, full mixture importance density, all three prior
blocks, eight contrasts, wrong endpoints, original mixture masses and allocation
pilot. Reuse the verified component conditional-CDF transform in coordinate order
`[0,2,3,1]`. Its output U has independent uniform coordinates under that component.

For each component, generate 256 scrambled Sobol centers C on the four-dimensional
unit cube, independently of all response samples. Fix bandwidth ell=1/4, the
nominal 256-center spacing `256^(-1/4)`. This geometric choice is not optimized on
target values. Use one feature per center:

`K_c(u) = exp(-sum((u_i-c_i)^2)/(2 ell^2)) - m_c`, where

`m_c = product_i [ell sqrt(pi/2) (erf((1-c_i)/(sqrt(2) ell)) + erf(c_i/(sqrt(2) ell)))]`.

The product integral follows from independent uniforms and the scalar Gaussian
antiderivative. Thus each feature has exactly zero expectation mathematically,
including at cube boundaries. The product has full coordinate interactions;
it is not a product of pairwise fitted responses or an estimated integral.
Floating arithmetic and this identity must be checked against independent scalar
quadrature and tensor integration before study outcomes.

Fit the same centered, feature-scaled ridge objective with relative penalty 1e-6
and the verified SVD policy. Subtract only the zero-expectation prediction from
the complete selected8-controlled vector integrand. There is no learned intercept
in the adjustment. The width is fixed at 256 versus the prior 240; retain 1,024
fitting points per component, without extra target calls for center generation.
Do not expand width, tune bandwidth, select favorable centers or change ridge
after inspecting results.

Independent fitting and evaluation preserve the expected *integral* conditional
on the fit; they do not establish unbiased ratios, calibrated error intervals or
improved efficiency. The sample-splitting principle is established in
[Oates, Girolami and Chopin (2017)](https://doi.org/10.1111/rssb.12185).
This implementation uses explicit cube integrals rather than importing that
paper's Stein-kernel construction or claiming its convergence guarantees.

## Frozen evidence and decision

Use the same four consumed geometries 20/25/26/27, eight independent constructions
each, with fresh base seed 2026121101. They are development geometries, not fresh
test cases. Proposal entropy is `[seed,1,target,trial]`; child 2 fits selected8,
child 30 fits the unchanged allocation pilot, child 70 supplies kernel fitting
points, child 71 supplies the independent diagnostic points, and child 72 plus
component index supplies centers. Keep every sample/center identity in receipts.

The fitting split fixes each prior block's own mass and numerator/mass transform.
Apply that identical transform to baseline, adjustment and residual on both
splits. Preserve all 99 coordinates, including masses and deliberately wrong
endpoints, with .01 mean and .001 endpoint scaling. Aggregate centered component
variance using original mass squared over the original pilot's sample count.
Store adjustment variance and signed minus-twice-covariance, not only residuals.
Keep unregularized empirical training projection floors separately from ridge.

Before any further coverage study, require all 32 constructions complete, finite
own-block transforms, exact signed variance reconciliation, prospective work at
most 160,000 target calls each, aggregate diagnostic energy ratio at most .5 on
each curved case and 1 on each mixture case, and every coordinate ratio at most
1.1. Zero baseline variance with nonzero residual fails. These are the unchanged
development rules. A dependent within-net iid variance proxy is not QMC MSE or
numerical-error coverage, even if it passes.

Charge proposal, selected8 fitting/allocation, kernel fitting and diagnostic
target calls. Maximum diagnostic work is 200,000 per construction. Prospective
standalone work excludes diagnostic points and includes the unchanged 64 x 2,048
coarse and 64 x 32 fine-plus-coarse evaluations. Record fitting/basis time separately
from target counts; a cheap known integral does not make regression free.
Run sequentially, at most 300 seconds per construction / 5,400 seconds in the
loop, 512 MB new stored evidence and a 1 GB free-space reserve. Retain failed and
unattempted identities. Reuse the bounded lossless codec and immutable store;
exact replay must be read-only and must not execute saved unattempted trials.

## Verification and progression

Before outcomes, test independent Gaussian antiderivatives, signed integrals,
nonzero four-way mixed differences, independent augmented least squares,
center/component/entropy corruption, zero/negative accounting, work reconciliation,
separate fit/diagnostic domains and complete trial denominators. Commit this design
and the numerical producer before the first development construction. Ordinary
CI does not run the full study. Historical source/plan hashes remain unchanged.

On failure, close this fixed candidate and analyze training capacity, independent
transfer, prior/functional groups, component contributions and signed covariance.
No favorable rerun, new bandwidth/center search, coverage campaign or NFL access
follows. A pass only permits a separately frozen fresh numerical coverage/cost
study; it does not inherit earlier certificates. Archived transfer, the 192-fit
player calibration and observational admission remain required afterward.

First-unit cumulative 2026 expected-point CAVAA, both benchmark sensitivities,
negative contributions, qualification independent of benchmark membership,
defensive work and shared-value accounting stay unchanged. All 17 modules remain
unavailable. Automation, Explorer publication, other repositories and paid services
are outside this unit.
