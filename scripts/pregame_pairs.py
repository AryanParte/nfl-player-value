"""Recover paired 2026 scheduling and first-unit evidence without modeling outcomes."""

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from nfl_value.ingestion import SnapshotStore, replay, sha256
from nfl_value.launch_bundle import CHECK, _launch
from nfl_value.pregame_inputs import _rows
from nfl_value.readiness import _schedule_inventory
from nfl_value.recovery import STORES
from nfl_value.recovery_io import decode_object, digest
from nfl_value.source_audit import aware_time
from scripts.pregame_releases import ARCHIVES, releases

LOCAL = Path("data/raw/source-snapshots")
TODAY = (
    "a771fd90ed2f109dc31b5ba5475ba12dd6fa8a95cef9d8a3bec75ea96f7989d4",
    "ff3ae87ce0dd16677b67f844da00c5a2a28d4af3578a67a9860d67b221286eff",
)
DEC5 = (
    "82d047afbfe48c59010151773ebdf5e6f8447513028b884945bf5f50a6453f9e",
    "b0af3dae42c708056897e3c69502e1e696e1210255fd8f3166476f8335bbafeb",
)


@dataclass(frozen=True)
class Side:
    """One scheduled side. No completion or participation is implied."""

    team_id: str
    game_id: str
    kickoff: datetime | None


@dataclass(frozen=True)
class Pair:
    label: str
    available: datetime
    observed: datetime
    schedule: dict
    charts: bytes
    provenance: dict

    def rows(self):
        return _rows(self.charts, {"pos_grp"})

    def window(self, *, weeks=(), dates=()):
        if bool(weeks) == bool(dates):
            raise ValueError("one explicit schedule window required")
        sides = []
        for gid, game in sorted(self.schedule.items()):
            if game["week"] in weeks or game["gameday"] in dates:
                sides.extend(Side(team, gid, game["kickoff"]) for team in game["teams"])
        if not sides:
            raise ValueError("empty schedule window")
        return sides


class ArchiveSources:
    """Resolve only content-addressed raw inputs from an index-checked launch."""

    def __init__(self, files):
        self.files = files

    def read(self, key, *, manifest=False):
        name = "manifests/" + digest(key) + ".json" if manifest else "objects/" + digest(key)
        body = self.files[STORES[0] + "/" + name]
        if sha256(body) != key:
            raise ValueError("archived source hash mismatch")
        return body


def source_pair(store, ids, label, *, published=None, checked=None):
    refs = dict(zip(("schedules", "depth_charts"), ids, strict=True))
    provenance = {}
    times = []
    for kind, key in refs.items():
        receipt = replay(store, key)
        if receipt["source"]["kind"] != kind or receipt["source"]["season"] != 2026:
            raise ValueError("wrong source or season")
        provenance[kind] = {
            "receipt": key,
            "raw": receipt["objects"]["raw"],
            "retrieval": receipt["retrieval"],
            "updated": receipt["asset"]["updated_at"],
            "revision": receipt["code_revision"],
        }
        times.extend(map(aware_time, receipt["retrieval"].values()))
        if kind == "schedules":
            games = receipt["audit"]["games"]
            if not _schedule_inventory(games)["complete"]:
                raise ValueError("incomplete regular season")
            # Project the schedule immediately. No score fields enter the study.
            schedule = {
                gid: dict(
                    teams=(g["away_team"], g["home_team"]),
                    week=g["week"],
                    gameday=g["gameday"],
                    kickoff=aware_time(g["scheduled_kickoff"]) if g["scheduled_kickoff"] else None,
                )
                for gid, g in games.items()
                if g["season_type"] == "REG"
            }
    available = max(times)
    if published is not None:
        if checked is None or not available <= checked <= published:
            raise ValueError("invalid release chronology")
        available = published
    elif checked is not None:
        raise ValueError("missing publication")
    depth = provenance["depth_charts"]
    return Pair(
        label,
        available,
        aware_time(depth["retrieval"]["data"]),
        schedule,
        store.read(depth["raw"]),
        dict(available=available.isoformat(), **provenance),
    )


def retained():
    store = SnapshotStore(ARCHIVES)
    for published, pin in releases():
        files, manifest = _launch(store.read(pin), pin)
        check = decode_object(files[CHECK])
        if (
            check["ready_for_explorer_build"] is not True
            or check["season"] != 2026
            or check["cutoff"] != manifest["checked_at"]
            or check["ranking_ready"] is not False
        ):
            raise ValueError("unexpected primary readiness evidence")
        ids = check["source_receipts"]
        yield source_pair(
            ArchiveSources(files),
            (ids["schedules"], ids["depth_charts"]),
            pin,
            published=aware_time(published),
            checked=aware_time(check["cutoff"]),
        )
        del files
