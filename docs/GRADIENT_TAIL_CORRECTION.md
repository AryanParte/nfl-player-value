# Correction to the December 17 tail argument

During source review after the study began and before reviewing comparison
outcomes, we found an incorrect description in the two frozen design files.
The physical proposals are Gaussian mixtures. The Student distribution
appears in conditional response probabilities, not the defensive sampling
component. Preserve the frozen records and their hashes. The Student
argument there does not apply. No code, sampling, threshold, exclusion or
decision rule in the producer changes.

## Actual support

[AdaptiveProposal.components](../src/nfl_value/adaptive_proposal.py) retains
0.1 of the initial Gaussian. Both [protected branches](../src/nfl_value/protective_mixture.py)
retain this component, giving combined weight 0.1. The
[synthetic reference](../src/nfl_value/tail_controls.py) and the
[archived restoration](../src/nfl_value/two_level_reference.py) use
covariance 9 I in four dimensions. Means are zero for the synthetic cases
and the unshifted prior center for the QB design.

Thus q(x) ≥ 0.1 φ(x, μ₀, 9 I). Suppose a target is bounded by a finite
mixture of Gaussians with largest covariance eigenvalue L, allowing
bounded shifts and bounded positive multipliers. For a control growing
at most polynomially before p/q weighting, p²/q times its polynomial
factor has an upper envelope proportional to

    polynomial(||x||) exp(−(1/L − 1/18) ||x||² + O(||x||)).

The quadratic decay is strict when L < 18. Linear terms absorb arbitrary
fixed centers and bounded displacements. The same Gaussian decay with
no proposal denominator ensures vanishing affine boundary flux.

For QB log precisions, the bounded restricted likelihood and Gaussian
prior give L = 9, even after prior mean shifts. The score growth bound
in the [original derivation](POSTERIOR_GRADIENT_DESIGN.md) still applies.
For the analytical cases use the largest eigenvalue across the component
covariances. The inverse shear has bounded displacement and derivative.
The sine multiplier is bounded away from zero. Local mixture shares sum
to one. Therefore each score grows at most linearly. Conditional Student
probabilities are bounded and the signed means grow at most linearly.

Verify the actual two defensive slots, covariance and positive envelope
margin in the post-study audit. Check the limiting case L = 18 fails the
strict sufficient condition. A missing assumption blocks interpretation.
A finite second moment does not imply small finite-sample error.
