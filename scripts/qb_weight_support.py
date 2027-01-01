"""Exact diagnostic weights, conditional on the nine confirmed games on December 28."""

from collections import Counter, defaultdict
from fractions import Fraction
import json
from pathlib import Path
import socket

from nfl_value.ingestion import SnapshotStore, json_bytes, sha256
from nfl_value.powered_reference import forbid_network
from nfl_value.pregame_inputs import _rows
from scripts import dropback_support as support
from scripts import pregame_evidence as evidence
from scripts import pregame_followup as follow
from scripts import pregame_pairs as pairs
from scripts import pregame_study as study

DESIGN = "bb35d461b69cc5203cdf1283957dd783f34e071cd8b91ef55464693a141dd92a"
REPORT = "a7153644a0fb701d0947651b934dbffa8734f951eea4f220ca81ba8e3856ccd4"


def tv(p, q):
    if any(sum(row.values()) != 1 or min(row.values()) < 0 for row in (p, q)):
        raise ValueError("invalid weight mass")
    keys = p.keys() | q.keys()
    delta = [p.get(k, 0) - q.get(k, 0) for k in keys]
    distance = sum(abs(d) for d in delta) / 2
    overlap = sum(min(p.get(k, 0), q.get(k, 0)) for k in keys)
    if distance != 1 - overlap or distance != sum(d for d in delta if d > 0):
        raise ValueError("TV checks disagree")
    return str(distance)


def distances(listings, groups):
    """One observation per team. Keep zero-exposure first units in the primary mix."""
    if (
        not listings
        or groups.keys() != listings.keys()
        or len({team for team, _ in groups}) != len(groups)
    ):
        raise ValueError("expected one observed side per team")
    n = len(groups)
    first, counts, within = Counter(), Counter(), Counter()
    for side, c in groups.items():
        if (
            not c
            or None in c
            or not listings[side]
            or any(type(v) is not int or v <= 0 for v in c.values())
        ):
            raise ValueError("incomplete actor support")
        first[listings[side]] += Fraction(1, n)
        counts.update(c)
        for player, num in c.items():
            within[player] += Fraction(num, n * c.total())
    equal = {p: Fraction(1, len(counts)) for p in counts}
    volume = {p: Fraction(v, counts.total()) for p, v in counts.items()}
    return dict(
        first_units=len(first),
        positive_actors=len(counts),
        opportunities=counts.total(),
        first_without_exposure=len(first.keys() - counts.keys()),
        tv_from_first=dict(
            equal_positive=tv(first, equal),
            opportunity=tv(first, volume),
            within_side=tv(first, within),
        ),
        tv_within_to_opportunity=tv(within, volume),
    )


def roles(listings, groups, rows):
    by_player = defaultdict(set)
    for row in rows:
        by_player[row["gsis_id"]].add((row["team"], row["position"]))
    status = {}
    counts = defaultdict(Counter)
    for side, player in listings.items():
        for member in groups[side].keys() | {player}:
            matches = by_player[member]
            role = "unresolved"
            if len(matches) == 1:
                ((team, pos),) = matches
                if team == side[0] and pos not in {"", "NA"}:
                    role = "qb" if pos == "QB" else "non_qb"
            status[side, member] = role
            counts["listed" if player == member else "other"][role] += 1
            counts["events"][role] += groups[side][member]
    if "unresolved" in status.values():
        return dict(counts), "unresolved_identity", None
    if any(status[k, p] != "qb" for k, p in listings.items()):
        return dict(counts), "unsupported_listing", None
    subset = {
        k: Counter({p: v for p, v in c.items() if status[k, p] == "qb"}) for k, c in groups.items()
    }
    if not all(subset.values()):
        return dict(counts), "empty_side", None
    return dict(counts), None, distances(listings, subset)


def partition(listings, groups):
    counts = defaultdict(Counter)
    shares = []
    for side, player in listings.items():
        c = groups[side]
        k = c[player]
        total = c.total()
        shares.append(Fraction(k, total))
        group = "only_listed" if k == total else "mixed" if k else "only_other"
        counts[group].update(sides=1, listed=k, other=total - k)
    return dict(counts), sum(shares) / len(shares)


def diagnose(store):
    study.pinned("docs/QB_WEIGHT_SUPPORT_DESIGN.md", DESIGN)
    saved = json.loads(study.pinned("docs/audits/2026-12-28-pregame-followup.json", REPORT))
    ids = {kind: s["receipt"] for kind, s in saved["sources"].items()}
    if sha256(json_bytes(follow.analyze(store, ids))) != REPORT:
        raise ValueError("checkpoint replay mismatch")
    first = pairs.source_pair(store, pairs.TODAY, "dec27")
    sides = first.window(dates=study.DATES)
    locked, _ = evidence.lock(sides, [first])
    games = {gid for gid, v in saved["completion"]["games"].items() if v == "confirmed"}
    observed = [s for s in sides if s.game_id in games]
    listings = {
        (s.team_id, s.game_id): support.listing(locked, (s.team_id, s.game_id)) for s in observed
    }
    sources = saved["sources"]
    rows = _rows(store.read(sources["pbp"]["raw"]), support.FIELDS)
    groups, unknown, conflicts = support.events(
        (r for r in rows if r["game_id"] in games), observed
    )
    if len(games) != 9 or len(listings) != 18 or unknown or conflicts:
        raise ValueError("unexpected scope or ambiguous links")
    proxy = distances(listings, groups)
    breakdown, share = partition(listings, groups)
    if proxy["opportunities"] != 650 or sum(c["listed"] for c in breakdown.values()) != 581:
        raise ValueError("opportunity totals changed")
    lo, hi = saved["results"]["qb"]["original"]["share_bounds"]
    evidence._equal(float(share * 18 / 20), lo)
    evidence._equal(float((share * 18 + 2) / 20), hi)
    roster = _rows(store.read(sources["rosters"]["raw"]), {"gsis_id", "team", "position"})
    matches, issue, qb = roles(listings, groups, roster)
    if matches["events"].total() != 650:
        raise ValueError("role totals changed")
    return dict(
        design_sha256=DESIGN,
        checkpoint_sha256=REPORT,
        script_sha256=sha256(Path(__file__).read_bytes()),
        sides=len(listings),
        by_actor_mix=breakdown,
        equal_side_listed_share=str(share),
        all_actor_proxy=proxy,
        roster_evidence=matches,
        qb_only=qb,
        qb_only_block=issue,
        full_cohort=False,
        ranking_ready=False,
    )


if __name__ == "__main__":
    socket.socket = socket.create_connection = socket.getaddrinfo = forbid_network
    print(json_bytes(diagnose(SnapshotStore(pairs.LOCAL))).decode(), end="")
