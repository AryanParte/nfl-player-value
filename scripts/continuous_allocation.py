"""Conditional QB allocation moments without any football response or outcome fit."""

from dataclasses import dataclass

import numpy as np
from scipy.linalg import solve_triangular

from scripts.qb_allocation import scale_moments


@dataclass(frozen=True)
class AllocationBasis:
    """Squared loadings for 1 / (lambda_q * eigenvalue + lambda_o).

    The final column is separate and uses 1 / lambda_q. A benchmark
    can include an unobserved QB-year with no linked offensive team.
    """

    eigenvalues: np.ndarray
    energy: np.ndarray
    nonzero: np.ndarray

    @classmethod
    def build(cls, qb_cost, team_counts, targets):
        a = np.asarray(qb_cost, dtype=float)
        t = np.asarray(team_counts, dtype=float)
        h = np.asarray(targets, dtype=float)
        if (
            t.ndim != 1
            or t.size == 0
            or a.shape != (t.size, t.size)
            or h.ndim != 2
            or not len(h)
            or h.shape[1] != t.size
            or not all(np.isfinite(v).all() for v in (a, t, h))
            or np.any(t < 0)
            or not np.allclose(a, a.T, atol=1e-12, rtol=1e-12)
        ):
            raise ValueError("finite compatible allocation costs and loadings required")

        # Eliminate the zero-team block at its true precision. Treating a
        # cold row as a small positive team count changes high-ratio tails.
        warm = t > 0
        reduced = a[np.ix_(warm, warm)]
        loading = h[:, warm]
        cold = np.zeros(len(h))
        if not warm.all():
            lower = np.linalg.cholesky(a[np.ix_(~warm, ~warm)])
            link = solve_triangular(lower, a[np.ix_(~warm, warm)], lower=True)
            projection = solve_triangular(lower, h[:, ~warm].T, lower=True).T
            cold = np.sum(projection**2, axis=1)
            reduced = reduced - link.T @ link
            loading = loading - projection @ link
        root = np.sqrt(t[warm])
        eigen, rotation = np.linalg.eigh(reduced / root[:, None] / root)
        if not np.isfinite(eigen).all() or np.any(eigen <= 0):
            raise ValueError("positive QB precision required")
        energy = np.column_stack([((loading / root) @ rotation) ** 2, cold])
        nonzero = np.any(h != 0, axis=1)
        if not np.isfinite(energy).all() or np.any((energy.sum(axis=1) > 0) != nonzero):
            raise ValueError("unrepresentable allocation loadings")
        return cls(eigen, energy, nonzero)

    def moments(self, log_qb, log_offense, shape, scales):
        """Return B and V as targets by nodes. Never normalize across targets."""
        q, o, b = (np.asarray(v, dtype=float) for v in (log_qb, log_offense, scales))
        if (
            q.ndim != 1
            or not len(q)
            or o.shape != q.shape
            or b.shape != q.shape
            or not np.isfinite([q, o]).all()
        ):
            raise ValueError("aligned finite vectors of log precisions and scales required")
        sigma, sigma2 = scale_moments(shape, b)
        with np.errstate(over="raise", invalid="raise"):
            log_cost = np.logaddexp(q + np.log(self.eigenvalues[:, None]), o)
            inverse = np.exp(-np.vstack((log_cost, q)))
            if np.any(inverse <= 0):
                raise ValueError("unrepresentable inverse precision")
            v = self.energy @ inverse
            bound = np.sqrt(v) * sigma
            variance = v * sigma2
        for result in (bound, variance):
            if not np.isfinite(result).all() or np.any((result > 0) != self.nonzero[:, None]):
                raise ValueError("unrepresentable conditional allocation moment")
        if np.any(bound**2 > variance * (1 + 1e-8)):
            raise ValueError("allocation moments violate the second-moment bound")
        return bound, variance
