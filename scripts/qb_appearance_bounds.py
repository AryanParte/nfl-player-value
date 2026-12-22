"""Re-evaluate the frozen workload bounds with additional mandatory appearances."""

from collections import Counter, defaultdict

from nfl_value.baseline import prepare_plays
from nfl_value.contrast_cohorts import exposure_diagnostic, make_cohorts
from scripts import qb_workload as qb
from scripts import qb_appearances as appearances


def fixed_states(info):
    return {
        g: part["state"] for part in info["ranges"] for g in range(part["first"], part["last"] + 1)
    }


def verify_nested(before, after):
    old = fixed_states(before)
    new = fixed_states(after)
    if not new or not new.keys() <= old.keys():
        raise ValueError("additional appearances expanded feasible game counts")
    if any(old[g] not in ("unresolved", state) for g, state in new.items()):
        raise ValueError("decisive conditional bound reversed")
    return sum(old[g] != state for g, state in new.items())


def transition(before, proof, schedule, teams, required, ambiguous):
    """Force observed games into the existing bound. Keep opportunities fixed."""
    if before["status"] != "bounded" or len(required) < before["mandatory_games"]:
        raise ValueError("invalid prior bounds")
    scenarios, changes = {}, {}
    observed = before["observed"]
    for name in qb.SCENARIOS:
        allowed = None if name == "league" else teams
        slots = qb.slots(schedule, required, ambiguous, allowed)
        uncertain = sum(ambiguous[k] for k in required)
        scenarios[name] = qb.envelope(len(required), observed, uncertain, slots)
        curve = qb.allowance_curve(schedule, required, ambiguous, allowed, slots)
        changes[name] = {}
        for m in qb.GRID:
            key = str(m)
            prior = before["scenarios"][name]["grid"][key]["state"]
            state = scenarios[name]["grid"][key]["state"]
            if prior not in ("unresolved", state):
                raise ValueError("decisive bound reversed")
            known = proof["qualification_grid"][key] if proof["denominator_complete"] else None
            info = qb.conditional(
                curve, len(required), observed, lambda g, m=m: qb.threshold(g, m), state, known
            )
            previous = before["by_count"][name][key]
            changed = verify_nested(previous, info)
            label = prior if prior != "unresolved" else previous["needed"]
            result = state if state != "unresolved" else info["needed"]
            changes[name][key] = (label + "->" + result, changed)
    qb.check_proof(proof, scenarios)
    return changes


def study(ledger, evidence, games, cutoff, previous, raw_plays):
    season = previous["season"]
    rows = previous["rows"]
    schedule = {(g.game_id, g.team_id): g for g in games}
    clean, _ = prepare_plays(ledger, season=season)
    cohorts = make_cohorts(clean, evidence, {"issues": [], "assignments": []}, games, cutoff=cutoff)
    plays = ledger["plays"]
    actors, opps, backs, ambiguous = qb.index_plays(plays, cohorts["roster"], schedule)
    if backs.keys() != rows.keys() or len(rows) != previous["players"]:
        raise ValueError("cohort changed")
    sides = appearances.qb_sides(cohorts["roster"], rows)
    direct = appearances.clean_events(plays, sides)
    extra, rejects = appearances.excluded_events(
        raw_plays, {g.game_id for g in games}, {(p["game_id"], p["play_id"]) for p in plays}, sides
    )
    base = appearances.game_sets(direct)
    added = appearances.game_sets(extra)
    listed = defaultdict(set)
    for r in evidence["roster_observations"]:
        if r["game_type"] == "REG" and r["week"] <= previous["through_week"]:
            listed[r["player_id"]].add(r["team"])
    grid = {s: {str(m): Counter() for m in qb.GRID} for s in qb.SCENARIOS}
    tightened = {s: Counter() for s in qb.SCENARIOS}
    counts = Counter()
    channels = Counter()
    for player, before in rows.items():
        new = added[player] - base[player]
        counts["extra_player_games"] += len(new)
        counts["players_with_extra_games"] += bool(new)
        if before["status"] != "bounded":
            counts["role_or_identity_unresolved"] += 1
            counts["unresolved_role_extra_games"] += len(new)
            continue
        if (
            actors[player] != base[player]
            or len(base[player]) != before["mandatory_games"]
            or opps[player] != before["observed"]
            or backs[player] != before["dropbacks"]
        ):
            raise ValueError("observed workload changed")
        proof = exposure_diagnostic(
            player,
            "QB",
            cohorts,
            evidence,
            games,
            season=season,
            week=previous["through_week"],
            cutoff=cutoff,
            multipliers=qb.GRID,
        )
        if proof["denominator_complete"] != before["previous_proof"]:
            raise ValueError("prior proof changed")
        teams = listed[player]
        required = base[player] | new
        transitions = transition(before, proof, schedule, teams, required, ambiguous)
        if before["previous_proof"]:
            if new:
                raise ValueError("supplement contradicts single-team proof")
            counts["previously_proven"] += 1
            continue
        counts["bounded_unproven"] += 1
        counts["newly_three"] += len(base[player]) < 3 <= len(required)
        if new:
            counts["new_single_team_candidates"] += len(teams) == 1 and required == {
                k for k in schedule if k[1] in teams
            }
            for side in new:
                kinds = {e.channel for e in extra if e.side == side and e.player == player}
                channels["+".join(sorted(kinds))] += 1
        for s, values in transitions.items():
            for key, (label, changed) in values.items():
                grid[s][key][label] += 1
                tightened[s][key] += int(changed > 0)
    if (
        counts["previously_proven"] != previous["proven"]
        or counts["previously_proven"]
        + counts["bounded_unproven"]
        + counts["role_or_identity_unresolved"]
        != len(rows)
        or channels.total() + counts["unresolved_role_extra_games"] != counts["extra_player_games"]
        or any(
            v.total() != counts["bounded_unproven"] for row in grid.values() for v in row.values()
        )
    ):
        raise ValueError("accounting mismatch")
    summary = dict(
        season=season,
        games=previous["games"],
        players=len(rows),
        dropbacks=previous["dropbacks"],
        direct_actor_events=len(direct),
        direct_player_games=sum(map(len, base.values())),
        excluded_events=Counter(e.channel for e in extra),
        rejected=rejects,
        new_game_channels=channels,
        counts=counts,
        unproven_transitions=grid,
        unproven_with_tighter_fixed_count_decisions=tightened,
    )
    return summary, sides, direct, extra
