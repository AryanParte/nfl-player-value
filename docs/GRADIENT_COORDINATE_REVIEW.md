# Which quantities lost precision protection?

This post-result review follows the rejection of
`460b8fd349d2a9c2f268a30a053bc6f447758f590a19fe07034ae5e058f1510b`.
All 32 augmented fits met full precision, but cases 39 and 41 breached
the 1.1 coordinate variance limit. The decision is final. This diagnosis
uses the same stored arrays without new calls or any estimator choice.

Before inspecting individual losses, specify the following calculations.
For all four cases pool all eight fits by coordinate using the original
normalization. Verify all 99 values, the maximum ratio and total energy
against the decision. Distinguish each of three prior blocks, including
its own mass, eight means, eight lower and eight upper probabilities and
eight displaced negative controls. Report all violations including small
denominators. For each show training, independent diagnostic and randomized
coarse ratios, the frequency of increased diagnostic variance, the change
in the adjustment variance and the signed covariance term relative to
baseline, and its share of baseline proxy energy. Count how many also
exceed 1.1 in the randomized estimates. Use the same input arrays for
the projection floors, to separate representational capacity from learned
coefficient performance.

Do not fit new controls, change regularization, reward low absolute loss
by ignoring a coordinate or replace the predeclared independent proxy
by the empirical one. No significance claim, NFL generalization, favorable
subset or calibration certificate follows.
