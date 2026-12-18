# Coverage planning for the four-fit gradient estimator

This planning calculation precedes sample-size selection. It uses exact
binomial probabilities, not the proportion of successes among the 32
screening trials. No new randomized evaluations are authorized by this
calculation. Freeze the complete cases, sources, budgets, protected
randomization domains and execution rules before any confirmation.

## Scope and rationale

For this full-family estimator plan eight stress cases of 75 genuine
quantities each. Include all four development cases 42–45 with new draws,
plus two new curves and two new mixtures. Cover both modes of prior
displacement and stress the separated mixtures and curved tails. This
doubles the number of shapes in the [screen](INDEPENDENT_TRAINING_DESIGN.md).
It is a proposed full-family confirmation, distinct from the legacy
seven-quantity study on 18 shapes. Neither set of shapes can guarantee
coverage on larger NFL posterior families. Exclude all 32 development
trials from future denominators. No selection on confirmation outcomes.

Keep the [established requirements](POWERED_REFERENCE_DESIGN.md).
Use independent whole trials, complete constructions, all displaced
families rejected, at least 90% precision per case, nominal 95% sets
and a one-sided exact 95% lower confidence bound at least 0.90 for
simultaneous coverage in each case. Test for severe undercoverage
with the original family budgets 0.01 for eight joint tests and 0.01
for 600 marginal tests. Flag when exact lower-tail probability under
0.95 is below the allocated threshold. Preserve requested denominators,
no optional stopping, no substitutions. Any failure blocks progression.

Find the smallest multiple of 64 through 2,048 trials per case satisfying
all of the following. Require at least 98% power for a single joint flag
and 95% for a single marginal flag under coverage of 0.90. These targets
are close to the prior design's 98.4% and 94.8% and account for the wider
family. Require a union-bound probability of at least 95% for **all**
positive lower-bound gates to pass if each joint coverage is 0.95.
This last calculation excludes the separate flag, precision and construction
requirements. Report exact integer thresholds and the immediately smaller
batch. If none qualifies, report infeasibility. Do not relax the tests.

As a planning scenario only, scale measured screen storage and trial-loop
seconds by requested trials, reporting the two executions separately.
The diagnostic stores extra controls. A candidate-only implementation
should be measured before execution. Preserve target budget and replay.
Do not infer wall time from aggregate compute, silently run a multi-day
experiment, or claim this calculation resolves observed undercoverage.
