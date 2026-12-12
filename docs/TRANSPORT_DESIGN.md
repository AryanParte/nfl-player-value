# Training-only triangular transport feasibility

Frozen December 12 before implementation tests or development outcomes. This
branch is stacked on PR #52 at `a4de74b`; main is `baac0dd`. The rejected kernel
and all earlier studies remain closed. No football outcomes are inputs.

## One change of coordinates

Yesterday's control had correct expectation but weak independent transfer on
curved joint densities. Test one nonlinear coordinate change instead of adding
another control basis. A triangular, positive-diagonal map is globally invertible
and has an explicit Jacobian. Measure transport motivates this construction
([Marzouk et al., 2016](https://arxiv.org/abs/1602.05023)); this small regression map
is not an exact posterior sampler, an optimal map or a claimed implementation of
that paper's optimization method.

Fit only from 8,192 stratified points drawn from the original fitted protective
proposal. Use primary coarse-density importance weights, including the original
component masses; normalize weights in log space. No truth, endpoint errors or
independent evaluation samples enter the map. Report weight concentration and
effective sample size; these dependent samples do not justify iid inference.

Fix physical coordinate order `[0,2,3,1]`. Let `u_j=(x_order[j]-m_j)/s_j`, with
weighted means and positive standard deviations from that fitting sample. Regress
each `u_j` on earlier physical standardized coordinates using the fixed features
`[1, u_i, tanh(u_i), tanh(u_i)*tanh(u_k) for i<=k<j]`. This combines linear tails
with bounded nonlinear location changes, without a target-specific sine feature,
an axis search, degree expansion or conditional-scale network. Use centered,
feature-scaled ridge 1e-6 and the existing verified SVD. Set positive `r_j` to the
weighted residual RMS; a nonrepresentable/zero scale fails explicitly.

The forward map solves sequentially `u_j = h_j(u_<j) + r_j*z_j`, then undoes
standardization/permutation. The inverse is explicit from the observed `u`.
Its absolute Jacobian is the positive constant `J=product_j(s_j*r_j)`; off-diagonal
nonlinear derivatives do not enter the determinant. Every finite latent vector
has one physical image and conversely. Full-support Gaussian/Student-t proposal
components therefore retain full physical support. Their shape changes; this
does not assert a uniform tail-density bound or a good fit to every mode.

For any physical integrand, use `q_x(T(z))=q_z(z)/J`; equivalently the pulled-back
target density is `p_x(T(z))*J`. Preserve each physical prior and the same
coarse surrogate at `T(z)`. Never replace a prior by the learned map, omit the
Jacobian, clip samples or reinterpret latent moments as player contrasts.

## Frozen bounded development comparison

Use consumed geometries 20/25/26/27, eight fresh constructions each, base seed
2026121201. Both arms use the unchanged selected8 controls, protected mode/tail
mixture, original component masses and existing allocation policy. The candidate
fits that same proposal/control pipeline in latent space from the original
`tail_proposal()` initialization, now explicitly interpreted in latent units.
There is no claim that the two proposal densities are identical.

Entropy root is `[seed,1,target,trial]`: child 80 fits the original physical
proposal, 81 supplies the map-fitting sample, 82 fits baseline controls, 83 its
allocation, 84 fits the latent proposal, 85 its controls, 86 its allocation,
87 is the physical diagnostic and 88 the latent diagnostic. The map, both
proposals and both controls are frozen before either diagnostic is evaluated.
Use 1,024 diagnostic points per component in each arm. Retain all 99 physical
coordinates and all priors/wrong endpoints. Both arms use one shared ratio
linearization from the physical fitting sample, never independent-split means.

Compare the full-family centered iid variance proxies, summing original
component mass squared divided by each arm's allocated count. The arms have
different sampling measures and independent diagnostic nets, so this is not a
pointwise paired covariance test or QMC MSE/coverage experiment. Preserve component
plain, adjustment, signed covariance and residual energy separately.

Progression requires all 32 constructions complete, finite positive scales,
round-trip/Jacobian invariants, each curved total ratio <=.5, each mixture total
ratio <=1, every pooled coordinate ratio <=1.1, and candidate prospective work
<=160,000 target calls. Zero baseline variance with positive candidate energy
fails. These are the same feasibility requirements used for the previous control
screens, now applied to the change in sampling measure; no precision/coverage or
player-admission gate is relaxed. A pass only permits a separate coverage design.

Charge original geometry, map-fitting density/integrand calls, candidate geometry,
controls and allocation, plus unchanged prospective 64x2,048 coarse and 64x32
fine-plus-coarse evaluations. Exclude only the comparator-exclusive controls,
allocation and both diagnostic splits from candidate standalone cost. Record
them in total experimental work. Compute the fitting density once from the
coarse integrand's positive primary mass; do not double-charge a cached value.
Cap total experiment calls at 200,000 per construction, 300 seconds per trial,
5,400 seconds per loop, 512 MB new storage and 1 GB free-space reserve. Store
failures/unattempted identities without retry; preserve exact read-only replay.

## Checks before outcomes and failure decision

Commit this design first, then implement and verify inverse/forward round trips,
finite-difference Jacobians with a non-unit determinant, independent transformed
normal densities, signed known integrals, independent ridge references, weight
normalization, scale/identity corruption, full work accounting and evidence
reconstruction. Commit the producer before the development screen. Analytical
test fixtures are distinct from the four diagnostic target outcomes.

On failure analyze map-fit ESS/residual scales, each prior/functional group,
component energy and whether physical or latent controls lost effectiveness.
Do not choose a new order/basis/scale policy or top up failed trials. If only
one arm fails, retain that failure and do not report a reduced-denominator pass.
All original sources remain hash-bound. Mathematical change of variables is not
an error certificate. Numerical coverage, archived-model transfer, 192-fit player
calibration and observational admission still follow before CAVAA publication.

First-unit cumulative 2026 expected-point CAVAA, equal-player/opportunity
sensitivities, negative contributions, eligibility independent of benchmark
membership and required defense/comparability work remain unchanged. All 17
modules stay unavailable. No automation, deployment or other-project change.
