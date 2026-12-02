# Cached-call accounting repair — frozen December 2, 2026

Before any v2 archived case result is available, code review identifies a second
adapter issue. `Target.log_target` caches exact-coordinate density values, while
`SquareRootTarget.evaluations` counts actual conditional solves. `Work` reserves
every requested density call, including a repeated coordinate served from cache.
The v2 adapter incorrectly requires these different counts to be equal for a
complete case. The original v1 records already show reserved work exceeding
actual solves; that fact was incorrectly attributed solely to partial failure.

First reproduce the mismatch with the existing small Gaussian/Student-t fixture
and exact-coordinate log-density caching. Require the unchanged adapter to reject
the complete synthetic calculation with its accounting error. Inspect the actual
reservation, solve and cache-hit counts. Do not change or evaluate NFL functionals
to select this repair.

If reproduced, stop only this run's still-unreported v2 workers and retain their
producer, plan, logs and explicit interrupted status. Do not call interruption a
five-case numerical failure or claim that unreported cases passed. Bind a separate
v3 plan to this interruption. Repeat every original case at the exact same
randomizations and sample budgets; no point, result, seed or model is selected.
This is a deterministic implementation repair on consumed cases, not new coverage
evidence. Preserve the complete failed v1 study and its replay independently.

Instrument density-call reuse in the adapter without changing any validated
numerical-package byte. Count successful log-density calls served from the
existing exact-coordinate cache separately from actual conditional solves. Keep
all requests charged against the original work budget; caching does not purchase
extra samples. For complete cases, require exact reconciliation:

    reserved target calls = actual conditional solves + observed cache hits

For a failed case, partial batches may still leave unused reservations, but the
right-hand side may never exceed the reserved total. Require nonnegative integer
counts for each target and reject forged/mismatched reconciliation. Keep failed
and unreported evidence explicit. Synthetic checks must exercise both cached and
uncached targets, exact repeated coordinates, exceptions and count corruption.

Do not relax functional tolerances, prior/likelihood, intervals, allocation,
sample counts, source cutoffs, benchmarks, qualification or admission. The
fixed log-density scale repair remains intact. Execute the complete v3 archive,
decompose all results and exactly reconstruct it offline. All modules remain
unadmitted; the 192-fit calibration and cross-position requirements persist.
