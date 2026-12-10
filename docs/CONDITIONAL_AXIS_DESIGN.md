# One-coordinate conditional integration: bounded feasibility design

Frozen December 7, 2026 before executing new profiles. This unit is stacked on
open PR #47, commit a9428d9. The prior allocation failure is preserved. This
design does not authorize a broad randomized comparison or a ranking release.

## Hypothesis and identity

The measured coarse variance motivates averaging over one log-variance coordinate
before outer randomized integration. Axis 1 (zero-based) is fixed prospectively:
it is a directly warped coordinate in both previously inspected curved fixtures.
There is no search over axes, new polynomial degree, changed prior or interval.
Gaussian player coefficients are already integrated; this is a hyperparameter
calculation, distinct from that solver and from the rejected full tensor method.

For the original mixture q(x) = sum_j w_j q_j(x), the original vector integrand
Y(x) uses the **full** q denominator. The identity is
sum_j w_j E[q_j,-k]{E[q_j,k|-k]{Y(x)}} = integral q(x)Y(x) dx.
An already fitted zero-integral control is subtracted inside Y. Its conditional
or component integral need not be zero. Never reweight components by node counts.

Partition a component scale matrix into the retained block A, cross-vector b,
and selected diagonal c. Given retained y, the conditional location is
mu_k + b A^-1 (y-mu_-k), with Schur scale s = c-b A^-1 b'. Normal conditional
variance is s. For a t_nu component with m retained coordinates, conditional
degrees of freedom are nu+m and conditional scale squared is
s*(nu+(y-mu_-k)' A^-1 (y-mu_-k))/(nu+m). A t scale is not its covariance.
Tests must independently verify joint/marginal density factorization and moments.

Exact preintegration has useful variance guarantees under specified sampling
assumptions; this does not make a finite inner rule unbiased or guarantee a win
at equal target work. See [Liu and Owen](https://doi.org/10.1137/22M1479129).

## Fixed feasibility alternatives and reference

Only open Gauss-Legendre orders 16 and 32 on (0,1), transformed through the
component's conditional quantile, are tested. Full support is retained. No
order increase follows an adverse result. The numerical implementation uses
existing [SciPy 1.15.3 roots_legendre](https://docs.scipy.org/doc/scipy-1.15.3/reference/generated/scipy.special.roots_legendre.html).

Use consumed geometries 20 and 24, the unchanged parent proposal fitter,
selected-eight full-family controls, three own-prior blocks and all eight
contrasts. These are diagnostic geometries, not fresh validation cases.
Independent fit entropy is [2026120701, 10, target]. Do not use profile outputs
for geometry, controls, axis or rule selection. At every proposal component,
evaluate the nine fixed retained-coordinate profiles in the configuration,
mapped by the marginal scale Cholesky factor. Include both plain coarse and
controlled coarse vectors, masses, signed means, true endpoints and deliberately
wrong endpoints. No discarded tail profile or failed reference.

Two adaptive reference calculations use different integration coordinates:
real-line selected coordinate times its conditional density, and conditional
quantile u in (0,1). Both use [quad_vec](https://docs.scipy.org/doc/scipy-1.15.3/reference/generated/scipy.integrate.quad_vec.html),
so their shared integration library is a limitation, not independent certification.
Require success, finite outputs, reported error and mutual disagreement each
below 1e-8 relative to each block's positive *plain* conditional mass. Reference
error estimates are numerical evidence, not rigorous mathematical error bounds.
Analytical normal/t factorization and moments provide separate known answers.

For each rule, every tested plain and controlled coordinate must differ from the
verified reference by at most 1e-4 mass-relative, .001 posterior-SD mean units,
or .0001 endpoint-CDF units, normalized by the appropriate plain block mass.
These allocate at most 10% of the unchanged .01/.001 outer precision allowance
on the tested profiles; they do not establish a global integrated bias bound.
Use the same CDF limit for wrong endpoints. A bad reference fails feasibility;
it does not excuse a profile. Compare the actual rules with reference, not just
their agreement with each other. No stochastic confidence interval is permitted
to conceal deterministic inner error.

## Work, failure retention and decision

Count every proposal, fitting, inner and reference target request. Each profile
has at most 12,000 reference evaluations across both methods. Aggregate limit
is 1,200,000 requests / 1,800 seconds. Report reference verification cost separately
from estimator cost. All requested profiles remain complete, failed or unattempted.
No retry, topping up or omission. New producer/config/design must be committed
before execution. Bind the parent plan, parent source and existing kernel hashes.
Save immutable artifacts, semantic reconstruction and exact offline replay.

For equal future production work, charge inner order times outer nodes for every
component and replicate, plus the unchanged proposal/training/pilot/correction
costs. Report the available outer nodes and the resulting <=160,000 request
budget. Feasible arithmetic is not an efficiency result. Uniform prospective
counts are only a work illustration, not replacement of the rejected allocator.

A rule is *profile-feasible* only if every reference and coordinate passes and
the fixed-work arithmetic is feasible. If neither passes, stop the broad campaign
and diagnose failures by target/component/channel/prior/functional and actual
error, preserving both alternatives. Do not automatically increase order or
relax tolerances. If one passes, a separately preregistered fresh replicated
known-answer study must still test numerical-error coverage, precision and total
work before archived scoring. This pilot cannot establish numerical coverage.

## Product contract

No NFL outcomes are read. Cumulative 2026 first-unit CAVAA, equal-player and
opportunity-weighted comparisons, negative contributions, qualification separate
from benchmark membership and observational limits remain unchanged. All 17
modules remain unavailable. The 192-fit player calibration, defense/lineup work,
comparability and ranked publication remain prerequisites. No server, deployment,
automation schedule or other repository is changed.
