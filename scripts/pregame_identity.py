"""Separate roster evidence for the original unresolved Pittsburgh nose tackle."""

from nfl_value.benchmarks import validate_player_id
from nfl_value.first_unit import select_first_units
from nfl_value.source_audit import aware_time, integer


def check_roster(espn, rows):
    """Report a possible later crosswalk, never an updated lock or player assignment."""
    if rows is None:
        return "roster_unavailable"
    try:
        integer(espn, "ESPN ID", 1)
    except ValueError:
        return "invalid_chart_espn"
    rows = list(rows)
    targets = [r for r in rows if r["espn_id"] == espn]
    if not targets:
        return "no_roster_link"
    gsis = {r["gsis_id"] for r in targets}
    if len(gsis) != 1:
        return "ambiguous_gsis"
    player = gsis.pop()
    try:
        validate_player_id(player)
    except ValueError:
        return "invalid_roster_gsis"
    if any(r["espn_id"] != espn for r in rows if r["gsis_id"] == player):
        return "ambiguous_espn"
    if {r["team"] for r in targets} != {"PIT"}:
        return "team_conflict"
    if not {r["position"] for r in targets} <= {"NT", "DT", "DL"}:
        return "position_conflict"
    return "later_candidate_only"


def diagnose(first, sides, rows):
    game = "2026_16_CAR_PIT"
    (side,) = (g for g in sides if g.team_id == "PIT" and g.game_id == game)
    result = select_first_units(first.rows(), [side], requested_roles=("IDL",))
    if not any(
        r["reason"] == "unresolved_player_identity" and r["slot"] == 2 for r in result["issues"]
    ):
        raise ValueError("original IDL issue not reproduced")
    (choice,) = result["selections"]
    (player,) = (
        r
        for r in first.rows()
        if r["team"] == "PIT"
        and aware_time(r["dt"]) == aware_time(choice["snapshot_at"])
        and r["pos_abb"] == "NT"
        and r["pos_slot"] == "2"
        and r["pos_rank"] == "1"
    )
    return dict(status=check_roster(player["espn_id"], rows), original_resolved=False)
