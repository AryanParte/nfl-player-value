# Fitted checks before any paired comparison

December 15. Stacked on [PR #55](https://github.com/AryanParte/nfl-player-value/pull/55)
at `f653333`. Its [two-net identity](PAIRED_LOSS_IDENTITY.md) implies a
checkable prediction about the expected training proxy. This check concerns
numerical integration only. The previous selection study stays closed.

## Freeze before execution

Use the [two fixed analytical fixtures](../config/paired-fitted-checks-v1.json)
with the inherited family of eight contrasts and three priors. Fit each once
at trial 0 with the original protected producer, domains [seed,1,case,0,90..96].
Keep both pilot allocations. Its independent 1,024-node diagnostics at 97/98
stay outside the calculation. Charge and reconstruct them. Never use those
values for selecting a method. Require reversed convolution error at most 1e-8.

For each fixed fit use 16 independent pairs, each with two 128-point randomized
nets on each distinct component, domains [seed,4,case,pair,net,slot].
Check both matched physical laws, the shared duplicate Gaussian and two
separate mapped laws. Count 2 × 9 × 128 = 2,304 actual target calls per pair.
Carry all eight physical and ten blended mass and count factors separately.
Use raw signed responses with the complete physical or mixture denominator,
then each fit's own control and the common training linearization. Apply the
two-net variance identity to all 99 coordinates.

Recompute the same points from their slot identities. Evaluate the target
directly at every original slot, including both copies of the Gaussian and
both arms (4,608 additional calls per pair). Reconstruct densities by summing
the Gaussian and Student densities with the triangular determinant and build
the blended adjustment from its separate bridge and fitted coefficient blocks.
Compare every transformed residual and every weighted coordinate variance.
Use the cross-moment formula for the latter. Require agreement within
1e-8 absolute plus 1e-9 relative, exact slot and charge identities and finite
answers. Require total measured work including checks below 200,000 calls per
fixture and projected standalone integration at most 160,000. No retries.

For each fixed fit report the sample covariance between the two total losses,
the variance of the difference and the sum of marginal variances. Verify the
difference equals the sum minus twice the covariance. Report signs in both
fixtures, including unfavorable effects. These 16 pairs measure conditional
noise. Their sign is diagnostic, since the identity corrects centering for
either sign and no universal variance reduction is assumed.

Stop before another study on any implementation, truth or work failure.
All checks passing permits a separate prospective freeze only. Do not use
these examples or previously inspected outcomes for tuning, validation of
coverage or a player scoring decision.
