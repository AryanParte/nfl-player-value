# Diagnostic after the December 15 rejection

This is a post-study check on the saved draws. The two failed precision
coordinates and the reversal are already known. The decision is closed.
Do not use this diagnostic to tune a selector, change the tolerances, rerun
a case or treat the unused method as an evaluated integration.

## Question before computing these summaries

Does the held-out proxy locate the high-variance quantities in the method
actually selected? Would the failures be explained mainly by mass variation
rather than variation of the small tail integral itself?

1. For every complete fit, compare the selected method's 72 genuine
   tolerance-scaled, held-out coordinate proxies with the empirical variance
   of the mean over 64 independent coarse randomized replicates. Apply the
   *same* frozen training linearization to both. Exclude normalizers and
   shifted probes only in this description. Retain all 99 in the original
   selection. Report within-fit Spearman correlation and rank of the
   largest measured variance under the proxy. Summarize by geometry and
   report zero-variance/tie handling. No hypothesis tests or pooled inference.
2. For each failed probability decompose the realized coarse ratio variance
   at the original combined estimate using the small tail. For a lower CDF
   use S = Y. For an upper CDF use S = M - Y. If s is the corresponding
   estimated tail probability, Var(S - sM) = Var(S) + s²Var(M) - 2sCov(S,M).
   Reconcile to the original coarse delta-method variance including signs,
   prior-specific denominator, replicate count and tolerance. Measure both
   ranks at the failed coordinate. Neither the point estimate nor the
   original Fieller interval changes.

Use descending ranks with average ties. If a whole vector is constant,
report the correlation as unavailable. Use the worst proxy rank across
ties for the largest measured variance. Evaluate both analytical identities
on synthetic arrays before reading the study for this diagnostic. No new
calls to the numerical target or football data.
