# Which line comparisons can the design distinguish?

January 2, 2027. Additional structural question frozen before computing
ranks or inspecting the [measurement study](QB_LINE_DESIGN.md) tables.
The studies reuse the same design and provide no independent outcome test.
No NFL outcomes, future windows, new model fits or admission decisions.

For each timing arm in that study, restrict this diagnostic to the
weekly-corroborated charts. Assume the listed five played, each with
a portable additive rate regardless of slot, no interactions, and
known remaining context. Count one row per QB/team/game. Positive
workload scaling cannot change rank. Give every QB/team combination
an unrestricted intercept. This deliberately looks only for contrasts
**within** a pairing. Repeat with unrestricted opponent intercepts
to show the dependence on assuming opponent baselines known.

Count the extra dimensions of fitted means when adding one indicator
per listed lineman, beyond these nuisance terms. Use exact rational
elimination and check both ranks against a numerical SVD. A contrast
between two line rates is estimable only if their difference vanishes
on every null vector of the full matrix. Count such pairs out of every
unordered pair of distinct listed players. Also report how many pairs
occur in a direct four-of-five swap within one QB/team in any two
supported games. Such swaps suffice with known offsets. Chains can
support other comparisons. A different opponent can confound a swap.

Verify separately that each original QB/offense component shift
(+1 QB, −1 offense, zero line and opponent shifts) still preserves
every original fitted mean. Use all cells for this check, since even
perfect additional line measurements as regressors have zero shift.
Apply the unchanged three weight vectors to these directions. Report
the number of cumulative QB contrasts with any nonzero shift. Use
exact membership and positive benchmark mass, without rounding.
Any such shift blocks an identification claim from added regressors
alone. Do not remove team effects or score sparse players to force a
result. Nonzero line rank demonstrates design variation only. It cannot
validate participation, protection quality or attribution.
