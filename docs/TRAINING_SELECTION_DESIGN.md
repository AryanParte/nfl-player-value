# Training-only choice of integration density and controls

December 14, 2026. This derivation precedes tests and any new study outcomes.
The [fixed mixture](PROTECTED_TRANSPORT_RESULTS.md) remains rejected. The
question is whether a single prospective rule can preserve the original
estimator when a transformation adds variance. No player outcomes are inputs.

## Objective and estimand

Consider two complete fitted representations already available from the same
training procedure. P uses the original physical density and its fitted controls.
B uses the protected half physical, half transported density with its joint
bridge controls. Restrict selection to these two intact estimators. Mixing their
outputs after evaluation or tuning a continuum of weights would add estimation
risk and lose the exact physical fallback. There is no weight grid.

For representation a with density q = sum_j m_j q_j, component sample counts
n_j, control vector h, coefficients C and a vector of coarse integrands f,
write R = f/q - h C. Both representations satisfy integral(q h) = 0.
For B, qT(x) = r(T^-1 x)/J. The bridge q0/q - 1 integrates to 1 - 1,
q0 h0/q integrates to zero under q0, and qT hL(T^-1 x)/q integrates to
zero under r by substitution. This holds conditional on all training data.
Hence sum_j m_j E_j R = integral(f), including signed integrals. A separately
scrambled physical estimate of fine minus coarse has the missing expectation
for either choice. No claim of unbiased nonlinear ratios follows.

Use the same linearization D in both arms. It comes from original physical
training means only. Each prior uses its own normalizer, with means scaled
by .01 SD and endpoint probabilities by .001. For each prior b use

    L_ab = sum_j (m_j^2 / n_j) trace Cov_j[(R D)_b].

Under independent iid draws within strata this is the sum of coordinate
variances of the stratified estimate. It includes covariance between the raw
response and control. The fitted allocation is fixed before comparing the two
arms. Each b contains its mass, eight means, sixteen CDF endpoints and the
eight deliberately misplaced endpoints stored at the end of the response.
Both estimators use the same independent correction law, so its variance is
constant for this decision. Actual scrambled-net variance can differ from this
proxy. Measure precision on independent full randomized estimates as well.

Choose B only if its empirical loss is strictly lower for **each** prior on
a separate training split. Otherwise choose P, including ties. This conservative
dominance rule guards against one prior buying gains by degrading another.
It uses no target label, exact answer, threshold tuned to observed gaps, or
evaluation sample. Invalid evidence fails the construction. It cannot silently
select P. When P is selected, a paired comparison against P uses identical draws
and should give exact equality. Report those ties separately from improvements.

## Work and boundaries

Both fits and allocation pilots are always paid for. Reuse the frozen protected
producer with 128 nodes per component in its two last splits, repurposed
exclusively as training data on **new** draws. This adds 2,304 selection calls.
The prospective standalone cost, including full integration, is

    physical fit G + 2*2048 control rows + 8*32*(8+10) pilot rows
      + 128*(8+10) selection rows + 64*(2048 + 2*32) = G + 146176.

Map and joint training reuse the verified caches. The 160,000-call limit leaves
13,824 for G. Independent evaluation of both representations' proxy terms
costs 18,432, and rechecking those terms plus selection costs 20,736.
Both extras count against the 200,000 experiment limit. Only the selected
estimator receives the full integration draw. No automatic top-up or retry.

Before freezing a study, check the trace formula by independent enumeration,
signed expectations for both choices and a common correction, complete
prior layout, dominance, malformed inputs and the work boundary. Verify the
existing density and control identities by quadrature. A separate study freeze
will bind seeds, decision gates, evidence and held-out domains. The analytical
checks alone establish neither numerical coverage nor scoring admission.
