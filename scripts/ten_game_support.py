"""Replay the two locked observations and test the QB/team design offline."""

import json
import socket
from pathlib import Path

from nfl_value.ingestion import SnapshotStore, json_bytes, sha256
from nfl_value.powered_reference import forbid_network
from nfl_value.pregame_inputs import _rows
from nfl_value.source_audit import aware_time
from scripts import chart_timing as charts
from scripts import dropback_support as support
from scripts import pregame_evidence as evidence
from scripts import pregame_followup as follow
from scripts import pregame_pairs as pairs
from scripts import pregame_revisions as revisions
from scripts import pregame_study as study
from scripts import qb_group_shifts as shifts
from scripts import qb_weight_support as weights

DESIGN = "8dc61b329b04f9a16d8687b6602842e7154e70d41b1eb0c791907ddd301999bc"
OBSERVATION = "7dc0f4fd34ab086e8eafd54356b9767152914a95b010343ba58544e17a71a591"
PREVIOUS = "8376026ff33cc7da62e587c9650aa0fdad1aaea78eaa868bab01982464504af8"


def replay(store, date, pin):
    result = json.loads(study.pinned(f"docs/audits/2026-12-{date}-pregame-followup.json", pin))
    keys = {k: s["receipt"] for k, s in result["sources"].items()}
    if sha256(json_bytes(follow.analyze(store, keys))) != pin:
        raise ValueError("observation replay mismatch")
    return result


def reconstruct(store, record, sides, locked):
    status = record["completion"]["games"]
    if set(status) != {s.game_id for s in sides}:
        raise ValueError("wrong game inventory")
    games = {gid for gid, v in status.items() if v == "confirmed"}
    ready = [s for s in sides if s.game_id in games]
    sources = record["sources"]
    rows = (
        {k: r[k] for k in support.FIELDS}
        for r in _rows(store.read(sources["pbp"]["raw"]), support.FIELDS)
        if r["game_id"] in games
    )
    links, events = revisions.index(rows, ready)
    chart = sources["depth_charts"]
    observed = aware_time(chart["retrieval"]["data"])
    comparable = [s for s in ready if s.kickoff < observed]
    later = (
        charts.chart(comparable, _rows(store.read(chart["raw"]), {"pos_grp"}), observed=observed)
        if comparable
        else {}
    )
    for key in locked:
        if key not in later:
            issue = "early_chart_capture" if key[1] in games else "unconfirmed_game"
            later[key] = charts.Cell(None, (), (issue,))
    right = charts.reconcile(locked, later)
    left = {k: v for k, v in charts.reconcile(later, locked).items() if k[1] in games}
    if support.compare(sides, left, right, events) != record["results"]["qb"]:
        raise ValueError("linked events do not reproduce the observation")
    listings = {
        (s.team_id, s.game_id): support.listing(left, (s.team_id, s.game_id)) for s in ready
    }
    return dict(
        inventory=set(status),
        games=games,
        sides=ready,
        later=right,
        links=links,
        listings=listings,
        events=events,
    )


def evaluate(view, roster):
    listing = view["listings"]
    groups, unknown, conflicts = view["events"]
    if not listing or None in listing.values():
        return dict(block="incomplete_listing")
    if unknown or conflicts or any(None in c for c in groups.values()):
        return dict(block="ambiguous_events")
    if listing.keys() != groups.keys() or not all(groups.values()):
        return dict(block="missing_exposure")
    teams = set()
    actors = set()
    for side, player in listing.items():
        members = groups[side].keys() | {player}
        if side[0] in teams or not actors.isdisjoint(members):
            return dict(block="repeated_team_or_actor")
        actors.update(members)
        teams.add(side[0])
    result = dict(all_actor_proxy=weights.distances(listing, groups))
    if roster is None:
        return dict(**result, block="missing_roster")
    identity, issue, qb = weights.roles(listing, groups, roster)
    result["roster_evidence"] = identity
    if issue or identity["events"]["non_qb"]:
        return dict(**result, block=issue or "non_qb_actor")
    if qb != result["all_actor_proxy"] or identity["events"].total() != qb["opportunities"]:
        raise ValueError("QB roster and link counts disagree")
    mix, share = weights.partition(listing, groups)
    return dict(
        **result,
        block=None,
        by_actor_mix=mix,
        equal_side_listed_share=str(share),
        structural=shifts.analyze(listing, groups),
    )


def run(store):
    study.pinned("docs/TEN_GAME_SUPPORT_DESIGN.md", DESIGN)
    previous = json.loads(study.pinned("docs/audits/2026-12-28-qb-weights.json", PREVIOUS))
    old = replay(store, 28, weights.REPORT)
    new = replay(store, 29, OBSERVATION)
    if old["lock_sha256"] != new["lock_sha256"] or aware_time(old["cutoff"]) >= aware_time(
        new["cutoff"]
    ):
        raise ValueError("lock mismatch or unordered receipts")
    for source in new["sources"].values():
        if aware_time(source["retrieval"]["data"]) <= aware_time(old["cutoff"]):
            raise ValueError("reused earlier source observation")
    first = pairs.source_pair(store, pairs.TODAY, "dec27")
    sides = first.window(dates=study.DATES)
    locked, _ = evidence.lock(sides, [first])
    before, after = [reconstruct(store, r, sides, locked) for r in (old, new)]

    def check(obs, view):
        roster = obs["sources"].get("rosters")
        rows = _rows(store.read(roster["raw"]), {"gsis_id", "team", "position"}) if roster else None
        return evaluate(view, rows)

    baseline = check(old, before)
    if baseline["block"] or any(
        baseline[k] != previous[k]
        for k in ("all_actor_proxy", "equal_side_listed_share", "roster_evidence", "by_actor_mix")
    ):
        raise ValueError("prior nine-game analysis differs")
    current = (
        check(new, after) if new["completion"]["complete"] else dict(block="cohort_incomplete")
    )
    return dict(
        kind="ten-game-support-v1",
        design_sha256=DESIGN,
        lock_sha256=follow.LOCK,
        prior_sha256=weights.REPORT,
        prior_weights_sha256=PREVIOUS,
        observation_sha256=OBSERVATION,
        code={
            p.name: sha256(p.read_bytes())
            for p in map(Path, (__file__, shifts.__file__, revisions.__file__, weights.__file__))
        },
        revisions=revisions.paired(before, after),
        prior_nine=baseline,
        ten_games=current,
        qualification_granted=False,
        ranking_ready=False,
    )


if __name__ == "__main__":
    socket.socket = socket.create_connection = socket.getaddrinfo = forbid_network
    print(json_bytes(run(SnapshotStore(pairs.LOCAL))).decode(), end="")
