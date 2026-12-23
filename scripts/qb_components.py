"""Known-offset QB uncertainty from incidence components, without an eigensolver."""

from dataclasses import dataclass

import numpy as np
from scipy.sparse.csgraph import connected_components


@dataclass(frozen=True)
class Incidence:
    qb_precision_matrix: np.ndarray
    teams: np.ndarray
    shifts: np.ndarray
    current_components: int
    rank: int

    def variances(self, precision):
        k = precision * self.qb_precision_matrix + 400 * np.diag(self.teams)
        return np.sum(self.shifts * np.linalg.solve(k, self.shifts.T).T, axis=1)

    def verify(self, result, precision):
        floor = self.variances(precision)
        error = float(np.max(np.abs(floor - result.oracle_floor) / result.prior))
        if result.oracle_rank != self.rank or not np.isfinite(error) or error > 1e-8:
            raise ValueError("known-offset bound disagrees with QB/team incidence")
        return {
            "current_components_including_cold": self.current_components,
            "components_all_years": len(self.teams),
            "spanning_contrasts": int(np.sum(np.any(abs(self.shifts) > 1e-10, axis=1))),
            "max_error_over_prior": error,
        }


def incidence(rows, names, matrix):
    """Eliminate persistent QB effects, retaining their cross-season covariance."""
    player = [i for i, k in enumerate(names) if k.startswith("qb/")]
    season = [i for i, k in enumerate(names) if k.startswith("innovation/")]
    team = [i for i, k in enumerate(names) if k.startswith("offense/")]
    keys = {names[j]: i for i, j in enumerate(season + team)}
    edges = np.zeros((len(keys), len(keys)), dtype=bool)
    for row in rows:
        year = row["game_id"].split("_")[0]
        a = keys[f"innovation/{year}/{row['qb']}"]
        b = keys[f"offense/{year}/{row['offense_team']}"]
        edges[a, b] = True
    count, labels = connected_components(edges, directed=False)
    assignments = np.eye(count)[labels[: len(season)]]
    teams = np.bincount(labels[len(season) :], minlength=count)
    lookup = {names[j][3:]: i for i, j in enumerate(player)}
    persistent = np.eye(len(player))[[lookup[names[j].split("/", 2)[2]] for j in season]]
    combined = matrix[:, season]
    if not np.allclose(combined @ persistent, matrix[:, player], rtol=0, atol=1e-12):
        raise ValueError("expected combined QB-season contrast")
    covariance = np.eye(len(season)) + persistent @ persistent.T
    return Incidence(
        assignments.T @ np.linalg.solve(covariance, assignments),
        teams,
        combined @ assignments,
        len({labels[i] for i, j in enumerate(season) if names[j].startswith("innovation/2026/")}),
        len(keys) - count,
    )
