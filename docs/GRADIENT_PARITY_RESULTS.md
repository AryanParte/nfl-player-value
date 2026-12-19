# Candidate execution comparison, December 19

The [predeclared check](GRADIENT_PARITY_DESIGN.md) passed on all four
software fixtures. The [receipt](audits/2026-12-19-gradient-parity.json)
pins producer c87df6b and manifest
`310e60b547356df1f0af162d0b74d58709e2d6eb3610b6de8ed5384ec018dcc9`.
All per-fit digests, averaged arrays, corrections, training, sampling
and interval decisions matched. Independent truth inversion agreed.
Reversed conditioning differed by at most 1.10e−13. Read-only four-worker
replay reproduced each candidate object, with 16.53 s total wall time
including independent process and target setup.

| Fixture | Candidate calls | Diagnostic seconds | Candidate seconds | Diagnostic bytes | Candidate bytes |
| --- | ---: | ---: | ---: | ---: | ---: |
| 100 | 157627 | 8.42 | 6.68 | 4,987,621 | 1,179,711 |
| 101 | 157351 | 8.39 | 6.62 | 4,998,016 | 1,172,410 |
| 102 | 157807 | 8.39 | 6.68 | 4,989,629 | 1,178,012 |
| 103 | 157376 | 8.68 | 6.95 | 5,021,753 | 1,180,784 |

No fixture regressed in either measure. Total encoded evidence fell
from 19,997,019 to 4,710,917 bytes. Serial computation with encoding
fell from 33.88 to 26.93 seconds. Dropping two diagnostic samples saved
16,384 calls per trial. The remaining call margin is small, as little as
2,193. Retain cap failures. The 1.259 mass variance warning and three
joint misses from [development](INDEPENDENT_TRAINING_RESULTS.md) stand.

Linear extrapolation of those four serial trials gives about 13.4
single-worker hours per pass over 7,168 trials, plus setup and
verification. Evidence projects to 8.44 GB once, before manifests.
Replay repeats the work without doubling storage. These are planning
values with unknown variability. Bound each execution, preserve every
record and keep the [confirmation](GRADIENT_CONFIRMATION_DESIGN.md)
separate. Implementation equality says nothing about coverage on
additional shapes or uncertainty for an individual quarterback.
