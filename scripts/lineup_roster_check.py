"""Can exact weekly team listings flag historical same-play disagreements?"""

from collections import Counter, defaultdict
import json
from pathlib import Path
import socket

from nfl_value.defense_explorer import EVENT_COLUMNS, event_credits
from nfl_value.defense_inputs import replay_defense_inputs
from nfl_value.ingestion import SnapshotStore, json_bytes, sha256
from nfl_value.powered_reference import forbid_network
from nfl_value.pregame_inputs import _rows as event_rows
from nfl_value.qb_recovery_cli import load_evidence
from nfl_value.source_audit import aware_time
from scripts import actor_disagreement as check, qb_appearance_study as primary
from scripts import qb_appearances as events, qb_workload as qb

PLAN = "d9fbb569e711a18fa9ea7afab4f2f88b658e4cac38bfd5171799d59a9ffb5f29"


def index(observations):
    result = defaultdict(list)
    for row in observations:
        if row["season"] != 2025:
            raise ValueError("unexpected roster season")
        if row["game_type"] == "REG" and row["player_id"]:
            result[row["player_id"], row["week"]].append(row)
    return result


def listing(roster, player, game, team):
    _, week, a, b = game.split("_")
    if team not in {a, b}:
        raise ValueError("side outside matchup")
    rows = roster.get((player, int(week)), [])
    if not rows:
        return "absent", False
    if len(rows) != 1:
        return "multiple", False
    entry = rows[0]
    if entry["team"] != team:
        return ("opponent" if entry["team"] in {a, b} else "other_team"), False
    return "same_team", entry["primary_position"] == "QB"


def tabulate(roster, observations, *, offense):
    cells = defaultdict(list)
    missing = defaultdict(list)
    for game, team, player, lineup in observations:
        if len(lineup) != 11 or len(set(lineup)) != 11:
            raise ValueError("nonunique or incomplete lineup")
        links = [listing(roster, p, game, team) for p in lineup]
        status = "agrees" if player in lineup else "disagrees"
        if status == "disagrees":
            missing[player, game, team].append(set(lineup))
        issue = any(link != "same_team" for link, _ in links)
        flags = {"team_link": issue}
        if offense:
            flags["no_listed_qb"] = not any(q for _, q in links)
        for name, flagged in flags.items():
            cells[name, status, flagged].append((player, game, team))
    table = []
    for (name, status, flag), cases in sorted(cells.items()):
        table.append(
            dict(
                rule=name,
                status=status,
                flag=flag,
                checks=len(cases),
                player_games=len(set(cases)),
                team_games=len({(g, t) for _, g, t in cases}),
            )
        )
    actor_links = Counter()
    lineup_links = Counter()
    common = Counter()
    for (player, game, team), groups in missing.items():
        actor_links[listing(roster, player, game, team)[0]] += len(groups)
        lineup_links.update(listing(roster, p, game, team)[0] for group in groups for p in group)
        common.update(listing(roster, p, game, team)[0] for p in set.intersection(*groups))
    return dict(
        cells=table,
        disputed_actor_links=actor_links,
        disputed_lineup_links=lineup_links,
        common_within_disputed_player_games=common,
    )


def defensive_checks(matched, rows):
    seen = set()
    for row in rows:
        key = row["game_id"], int(row["play_id"])
        if key not in matched:
            continue
        if key in seen:
            raise ValueError("repeated defensive play")
        seen.add(key)
        p, lineup = matched[key]
        credits, _ = event_credits(row, p["event_kind"])
        for actors in credits.values():
            for player in actors:
                yield key[0], p["defense_team"], player, lineup["defense_players"]
    if seen != matched.keys():
        raise ValueError("incomplete defensive plays")


def audit():
    if sha256(Path("docs/LINEUP_ROSTER_DESIGN.md").read_bytes()) != PLAN:
        raise ValueError("roster design changed")
    raw = SnapshotStore("data/raw/source-snapshots")
    ledger, evidence, games, meta = load_evidence(
        raw,
        SnapshotStore("data/derived/offensive-inputs"),
        primary.OFFENSE,
        primary.WEEKLY,
        cutoff=aware_time(primary.CUTOFF),
    )
    store = SnapshotStore("data/derived/defense-inputs")
    defense = replay_defense_inputs(raw, store, primary.LINEUPS)
    if (
        defense["cutoff"] != meta["game_cohort_cutoff"]
        or {k: defense["source_receipts"][k] for k in ("pbp", "schedules")}
        != meta["source_receipts"]
    ):
        raise ValueError("source alignment failed")
    rich = json.loads(store.read(defense["objects"]["rich"]))
    model = json.loads(
        SnapshotStore("data/derived/defensive-model").read(primary.SPLIT, manifest=True)
    )
    matched = check.match(primary.training_rows(rich["plays"], model), ledger["plays"])
    joined = {(r["player_id"], r["game_id"], r["team"]): r for r in evidence["player_games"]}
    _, _, backs, _ = qb.index_plays(
        ledger["plays"], joined, {(g.game_id, g.team_id): g for g in games}
    )
    named = events.clean_events([p for p, _ in matched.values()], events.qb_sides(joined, backs))
    raw_rows = event_rows(primary.raw_body(raw, meta["source_receipts"]["pbp"]), EVENT_COLUMNS)
    roster = index(evidence["roster_observations"])
    offense = ((a.game, a.team, a.player, matched[a.key][1]["offense_players"]) for a in named)
    qb_table = tabulate(roster, offense, offense=True)
    defense_table = tabulate(roster, defensive_checks(matched, raw_rows), offense=False)
    for table, total, missing in [(qb_table, 9946, 47), (defense_table, 872, 3)]:
        checks = sum(c["checks"] for c in table["cells"] if c["rule"] == "team_link")
        if (
            checks != total
            or table["disputed_actor_links"].total() != missing
            or table["disputed_lineup_links"].total() != 11 * missing
        ):
            raise ValueError("previous actor totals changed")
    return dict(
        design=PLAN,
        code=sha256(Path(__file__).read_bytes()),
        qb=qb_table,
        defense=defense_table,
        lineup_report=primary.LINEUPS,
        offensive_report=primary.OFFENSE,
        split=primary.SPLIT,
        weekly_roster=primary.WEEKLY,
        attribution=defense["attribution"],
        license=defense["derived_participation_license"],
        license_url=defense["license_url"],
        ranking_ready=False,
    )


if __name__ == "__main__":
    socket.socket = socket.create_connection = socket.getaddrinfo = forbid_network
    print(json_bytes(audit()).decode(), end="")
