"""Research-only gradients from a single, unchanged square-root conditional fit."""

import numpy as np


class GradientCell:
    """Add variance queries to the requested contrasts once per design."""

    def __init__(self, target, contrasts, shifts):
        self.target = target
        self.shifts = np.asarray(shifts, dtype=float)
        design = target.prepared
        p, r = len(design.names), design.fixed_count
        groups = target.groups
        if (
            not groups
            or len(set(groups)) != len(groups)
            or ("game" in groups) != bool(design.game_names)
            or self.shifts.ndim != 1
            or not self.shifts.size
            or not np.isfinite(self.shifts).all()
            or len(np.unique(self.shifts)) != len(self.shifts)
            or ("qb" not in groups and np.any(self.shifts != 0))
        ):
            raise ValueError("distinct groups, matching games and valid prior shifts required")
        self.sd = target.plan["log_precision_sd"]
        self.centers = np.full(
            (len(self.shifts), len(groups)), target.plan["log_precision_mean"], float
        )
        if "qb" in groups:
            self.centers[:, groups.index("qb")] += self.shifts
        if not np.isfinite(self.centers).all() or not np.isfinite(self.sd) or self.sd <= 0:
            raise ValueError("finite independent normal priors required")

        contrasts = np.asarray(contrasts, dtype=float)
        if contrasts.ndim != 2 or contrasts.shape[1] != p or not np.isfinite(contrasts).all():
            raise ValueError("finite original contrasts required")
        self.width = len(contrasts)
        # Full coordinates include the previously integrated prior-only directions.
        self.queries = np.vstack((contrasts, np.eye(p)[r:], design.game_x))

    def evaluate(self, eta):
        t = self.target
        eta = np.asarray(eta, dtype=float)
        if eta.shape != (len(t.groups),) or not np.isfinite(eta).all():
            raise ValueError("one finite log precision per group required")
        with np.errstate(over="raise", divide="raise", invalid="raise"):
            cell = t.conditional(eta, self.queries, need_games=True)
            precision = np.exp(eta)
            inverse_noise = cell["posterior_shape"] / cell["posterior_scale"][0]
            trace = cell["diagonal"][self.width :]
            r = t.prepared.fixed_count
            gradients = []
            for name, lam in zip(t.groups, precision, strict=True):
                if name == "game":
                    n = t.prepared.game_counts
                    u = cell["game_mean"][:, 0]
                    # Average over both the conditional game residual and beta.
                    inv = 1.0 / (n + lam)
                    diag = inv + trace[-len(n) :] * inv**2
                else:
                    idx = t.group_indices[name]
                    u = cell["mean"][idx, 0]
                    diag = trace[idx - r]
                gradients.append((len(u) - lam * diag.sum() - lam * inverse_noise * (u @ u)) / 2)
            likelihood = np.asarray(gradients)
            posterior = likelihood[None, :] - (eta - self.centers) / self.sd**2
            if not np.isfinite(posterior).all():
                raise ValueError("nonfinite log-precision gradient")
        # Keep additional queries out of the functional family.
        original = {
            **cell,
            "location": cell["location"][: self.width],
            "diagonal": cell["diagonal"][: self.width],
        }
        return original, likelihood, posterior


def affine_controls(points, gradient, masses, center):
    """One prior at a time. Use actual unnormalized p/q weights for this prior."""
    x, score, w, mu = (np.asarray(v, float) for v in (points, gradient, masses, center))
    if (
        x.ndim != 2
        or not min(x.shape)
        or x.shape != score.shape
        or w.shape != (len(x),)
        or mu.shape != (x.shape[1],)
        or np.any(w < 0)
        or not all(np.isfinite(v).all() for v in (x, score, w, mu))
    ):
        raise ValueError("complete finite points, score, center and nonnegative masses required")
    d = x.shape[1]
    with np.errstate(over="raise", invalid="raise"):
        linear = np.eye(d) + score[:, :, None] * (x - mu)[:, None, :]
        return w[:, None] * np.column_stack((score, linear.reshape(len(x), d * d)))
