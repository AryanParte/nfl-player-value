# Continuous QB allocation sensitivity, December 25

## Question and limits

The [finite-grid calculation](QB_ALLOCATION_RESULTS.md) integrated
how far a signed season contrast can move without changing fitted
plays. The continuous candidate needs a reliable way to compute
that new quantity. Freeze an outcome-free numerical test and an
independent integration reference before running either. No estimator
choice, calibration draw, archived posterior transfer, tuning,
new season window or scoring decision is permitted here.

Use the [original parent](audits/2026-11-08-multiseason.json) pinned
by [the continuous plan](../config/continuous-variance-v1.json), and
the December 23 replay of 48,776 training rows, 666 games, 57 current
QBs, 8,996 opportunities and 122 completed 2026 games through November 7.
The loader verifies the old response digest. Never fit those responses
or use old estimates. Use each full positional benchmark including
cold effects. Include all players irrespective of eligibility, with
all signed benchmark coefficients intact. Form the 171 player targets
and 1,596 unordered pairs per benchmark by differencing the *complete*
contrast vectors first. Treat players and pairs as dependent diagnostics.
Never present these results as player estimates, credible intervals or
evidence of correct football coverage.

## Functionals and implementation

Keep the [unit joint cost](QB_ALLOCATION_DESIGN.md). Write q and o
for log QB and offensive team precisions. The component precision is
K = exp(q) A + exp(o) T where A is the positive definite QB cost
after eliminating persistent effects and T is diagonal team counts.
For signed or pair loading h define v = h K^(-1) h'. At a conditional
node with inverse-gamma residual variance (shape a, scale b), return

* B = sqrt(b) Gamma(a−1/2) / Gamma(a) times sqrt(v), the maximum
  conditional mean displacement per unit radius, in EP.
* V = b/(a−1) times v, the unresolved allocation variance, in EP².

They must be integrated **separately**. The square root of the
integrated variance generally overstates the mean bound. Conditional
means and conditional scale moments can depend on the variance node
in the eventual fit. No fitted posterior enters this test.

Factor the component costs once, separating zero-team coordinates by
block elimination before diagonalizing the positive team block. Preserve
the exact zero-team term and cross-year coupling. Use bounded node
blocks to evaluate all targets. Check against direct triangular solves
and the previous finite-grid geometry. Do not add a ridge, drop small
eigenvalues or cap prior support.

## Numerical experiment

Use the declared independent normal log precisions with SD 3 and
means log(400) for offense and log(400) + s for QB. Run s in
0, −log(4), +log(4). Keep the original inverse-gamma(3, 4.5)
noise law independent of precisions. Defense and game integrate to one
in this prior-only experiment. Do not supply the resulting prior
moments to the scoring pipeline as posterior weights or scales.

1. Primary calculation. Rotate to c = (q+o)/2 and z = (o−q)/2.
   These are independent with variance 9/2. Integrate exp(−p c)
   exactly, p = 1/2 for B and 1 for V. Integrate the remaining
   standardized z on [−14,14] by 12 and 20 point Gauss–Legendre
   on each unit-length panel. Compare both resolutions. Neither
   resolution is chosen in response to results.
2. Independent reference. Factor exp(−p q) and use the exact normal
   exponential tilt. This changes the mean of o−q to −s + 9p and
   leaves variance 18. With A + exp(o−q) T solve directly by
   Cholesky, using the original rows and differencing the transformed
   player rows for pairs. Integrate the resulting power with adaptive
   Gauss–Kronrod 21 on [−14,14] standard normal units, max norm,
   absolute and relative tolerance 2e-11 on normalized values,
   at most 256 subintervals, one worker. Require convergence.
3. Normalize error by the positive upper scale obtained by dropping
   T and analytically integrating the QB factor and residual moment.
   For zero loadings require zero. In these units the omitted tail
   is bounded by the two normal tails outside 14 after a tilt of
   at most 3/sqrt(2) standard units for the rotation, or no tilt
   for the reference. Require the bound below 1e-25. Truncation
   is a checked quadrature approximation, never a changed prior.
4. Test synthetic closed forms including a shared random log scale,
   coupled observed and cold seasons, unequal workloads, cancellation,
   varying inverse-gamma scale and extreme precision ratios. On the
   archived design also compare all 25 combinations of the original
   QB/offense precision grid to direct solves. Report min, median,
   mean and max of sqrt(E[V])/E[B] over nonzero player and pair
   targets per benchmark and prior. This measures the consequence
   of substituting the wrong moment under these stress laws only.

## Decision fixed before results

Require finite positive representable moments for nonzero targets,
zero for exact cancellation, B² ≤ V within 1e-8 relative error and
agreement within 1e-8 for every nonzero node control (relative)
and both integration comparisons (normalized as above). Report maximum
relative integration error as well. Check that weakening QB precision
cannot reduce either prior expectation, or strengthening it increase
either, using the same normalized tolerance. Compare offline runs
byte for byte. Retain errors and diagnose failures before any follow-up.
No draw or decision of the simultaneous numerical confirmation changes.
Even a pass only establishes calculation on these controls. Future
likelihood-weighted estimates need separate error verification.
