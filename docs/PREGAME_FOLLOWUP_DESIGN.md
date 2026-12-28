# Can we corroborate the pregame record without selecting on usage?

December 28, before taking the new observations. The [December 27
record](audits/2026-12-27-pregame.json) has digest
`87a4a3b4287d1e0a95408b1d2727e2f227d0b7993cf37661964c852064d33eb8`.
It commits ten scheduled games, 20 team-games and six roles with
one missing IDL identity. Replay the exact lock from the original
receipts first. Never replace a row or reselect the cohort. These are
source and benchmark diagnostics. No estimate of EP, player effects,
ranking, qualification or unblinded numerical result is an output.

## Observation rules

Use the first successful 2026 nflverse schedule, play-by-play and
depth chart captures in this run. Separately attempt the season roster
for identity diagnosis. Retry transport failures only. Record missing
sources explicitly. Keep the maximum retrieval time as the cutoff.
Do not substitute a later vintage into this checkpoint. At the first
subsequent daily run after the last scheduled kickoff repeat on a new
set of receipts. Keep each delayed or failed observation. No testing
scores or model outcomes. Normal integrity checks may audit full files.
Only the locked IDs enter this analysis, including completion checks.
In particular, do not evaluate the sealed Week 10 sample.

* Require the schedule inventory, unique sides and stable game, date,
  kickoff and teams. Report changed or missing games without substitution.
  Flag new games on the locked dates and withhold a full comparison on
  any mismatch. Use the existing clock and end marker policy with
  schedule agreement. Both game feeds must be retrieved after kickoff
  for a match. Keep future, incomplete and unresolved fixtures visible.
  Never treat a scheduled start as proof of actual kickoff.
* For each confirmed game compare the frozen listing to the last
  embedded pregame chart from the new file, only if its retrieval is
  after kickoff. Hold the 72-hour age, formation, rank and identity
  rules fixed. Recheck cross-file ID mappings. Count same, changed
  and unresolved sets separately by role. Later charts may contain
  corrections. Full role comparisons require the unchanged cohort, all
  ten confirmed games and no unresolved row in either listing.
* For PIT's unresolved IDL slot check only the original ESPN ID against
  the 2026 roster. Require a single canonical GSIS ID, a unique inverse
  link, matching team and an interior-compatible listed position
  (DT, NT or DL). Report the nature of any conflict. This later
  evidence cannot fill the old slot or establish participation.

## QB opportunity support

Independently of chart membership, count exactly once every regular
pass/run row flagged as a dropback, excluding kneels, spikes and
two-point attempts. Retain uncertain exclusion flags as unresolved.
Report unclassified dropback flags separately. Use the existing
actor parser for passes, sacks and scrambles. Require distinct keys,
correct teams and an unambiguous primary actor. Withhold ambiguous
events and conflicting player-game team mappings. Never filter on
EPA, yards, eventual rank, eligibility, or whether a QB was listed.
These are recorded dropback actors, potentially including non-QBs.
Never turn the counts into a player rating or a starter label.

For confirmed sides with usable QB listings report how many have a
direct link, no linked dropback to the listing, or no usable event.
Measure listed, different and unresolved events separately. Compare
the original and revised listings on the same events and report
gains and losses. No link does not imply absence. Keep the locked
first unit even when another player has more events.

Treat each scheduled side as 1/20 of this fixed cohort. For a side
with N flagged opportunities, k direct matches and m unresolved
actors the listed share lies in [k/N, (k+m)/N]. For an unverified
side, unusable listing, uncertain dropback flag or no denominator
use [0,1]. Average over **all** scheduled sides. Check the bound
independently by explicit completions on synthetic data. Reconcile
counts and the paired identity, and test collapse on full evidence.
Report no extrapolation to an entire season. Require byte-for-byte
offline replay. Preserve the three existing benchmark populations,
all signed contributions and independent eligibility rules.
