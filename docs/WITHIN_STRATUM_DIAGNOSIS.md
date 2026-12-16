# How much variance can the fixed basis remove?

Post-result diagnostic frozen December 16, after the rejection in
`537a0dc552b4674f081bcb3c35c7256f17cbea5903b44dce0dc145d940fd45c6`.
Training improved in 32 fits and held-out energy increased on all four
cases. The candidate is closed. No new estimator, draw, coefficient
search, fallback, or change in decision is allowed.

For **every** fit, reconstruct the existing 8,192 held-out points and
verify their pooled and within-stratum losses before interpretation.
Use the same fitted basis, pilot counts and training ratio transform. Let R
be the matrix of transformed pooled residuals, H the original features.
Center each within each slot and multiply rows by m_j/sqrt(n_j t_j),
where t_j is the diagnostic row count. The squared Frobenius norm of R
now equals the stored sum of pooled held-out variances.

For any common slope change, the transformed adjustment lies in the column
space of H. Use a reduced QR decomposition including **all** columns even
under aliasing. In exact arithmetic this can give extra directions, making
the residual after projection optimistically small. Check the orthogonality
and feature reconstruction errors to 1e-10, and verify the residual
decomposition and stored losses. Finite arithmetic makes this a numerical
diagnostic. It is not a rigorous bound for arbitrarily ill-conditioned
coefficients. Never compute or save fitted slopes from held-out data.

Report the sum of squared residuals after projection divided by the original
pooled energy separately by case, across all 99 coordinates and the 24 true
upper probabilities. Values above the previous curved target of 0.5 would
indicate that changing only coefficients in this span cannot plausibly
supply the required gain here. A lower value would show room on this finite
sample only. Neither result validates a new method or gives a bound on
actual randomized-net variance, future data, or NFL uncertainty.

Reconstruct identical rows only, with 8,192 verification calls charged on
top of the 157,882 maximum. Report this extra work separately. Keep the
original study and read-only replay intact.
