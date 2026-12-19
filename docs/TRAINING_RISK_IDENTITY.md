# December 18 — independent training and the variance of numerical estimates

Frozen before implementing or inspecting new tests. This is a diagnostic
for [the gradient rejection](GRADIENT_CONTROL_RESULTS.md). Keep that decision
and its cases closed. No new family study unless this step passes.

## Conditional question

Hold the proposal, allocation, prior-specific response transform and
evaluation batch fixed. For each independent full training draw t fit
the physical baseline and its gradient augmentation on the same points.
The fitted basis can vary. Compare residual functions on common points,
never coefficients on incompatible bases. Write B for the baseline,
A for the augmented residual, D = B − A for the full change.

Use a per-output inner product. Within component g center over the
evaluation rows, average products with divisor N_g, then sum with weight
m_g² / n_g, where m is proposal mass and n is the allocated count.
This is the existing pointwise proxy. To study actual randomized coarse
estimates, first form mass-weighted totals per scramble, then treat those
as one group of weight one. The diagnostic describes this finite design.
Dependent nodes within scrambles need no independence assumption here.

For either residual X define R = E ||X||² and S = ||E X||². Independent
training variation N = R − S equals half E ||X₁ − X₂||² for independent
identically distributed fits. With r ≥ 2 use the sample mean of squared
norms for R and the sum of squared deviations from the fitted mean
divided by r−1 for N. Ŝ = R̂ − N̂ is the average off-diagonal inner product.
Keep its sign even when negative. Do not interpret a noisy Ŝ as an
attainable bound. The actual mean of r residual functions has squared
norm R̂ − (1 − 1/r)N̂. Under independence its expectation is S + N/r.
Coefficients are trained without the evaluation points. In particular,
the fit driving pilot counts and normalization must be separate from
the r draws. A common proposal alone does not ensure independence.

Reconcile both changes, including the refitted baseline's dependence
on the new adjustment. For total risk compute ||D||² − 2〈B,D〉 averaged
over draws. For training variation compute N(D) − 2 Cov_train(B,D)
using the same centered product and r−1 divisor. The remaining change
is the difference of these two changes. Report signed contributions.
These are numerical risk components, with no player or causal interpretation.

## Exact checks and stops

Use two components of masses (1/4, 3/4), counts (2, 8), centered points
±1 and ±2 respectively and arbitrary training-dependent component offsets.
Their squared norm factor is 5/16. Multiply the points by b+uT for B
and a+vT for A with independent equiprobable signs T. Enumerate all
16 length-four sign vectors. For (b,u,a,v) use (0,0,0,0), (1,0,1,2),
(2,1,1,−1), (2,2,1,1), (1,1,2,0). Check both arms against the exact
total, training, systematic and averaged risks, both covariance terms,
and independent off-diagonal products to absolute tolerance 1e−12.
Include zero signal, correlated and anticorrelated changes, a negative
sample cross product and a dependent counterexample with all signs
copied from one draw. In that example training variation looks zero
and there is no averaging benefit. Reject missing, malformed, nonfinite
or degenerate inputs. Check every output separately.

Stop if any identity fails. After a pass, separately freeze fresh geometry,
the bounded comparison and all gates before inspecting results. Averaging
independent adjustments preserves each zero integral conditional on the
training data. It can reduce fitting noise but cannot eliminate systematic
error, undo a poor proposal or guarantee a stable denominator.
