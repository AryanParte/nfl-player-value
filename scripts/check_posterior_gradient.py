"""Independent derivative checks on the frozen synthetic designs."""

import json
from pathlib import Path
from time import perf_counter

import numpy as np

from nfl_value.conditional_archive import SquareRootTarget
from nfl_value.conditional_solver import SquareRootSystem
from nfl_value.ingestion import json_bytes, sha256
from nfl_value.variance_mixture import system
from scripts.posterior_gradient import GradientCell, affine_controls

DESIGN = "docs/POSTERIOR_GRADIENT_DESIGN.md"
DESIGN_HASH = "d86f2d601b2cf5e2341b957ae5c1b200fd4924c2dbbc5baa51395e89c94e7318"
SEED = 2026121701
GROUPS = ("qb", "offense", "defense", "game")


def plans():
    if sha256(Path(DESIGN).read_bytes()) != DESIGN_HASH:
        raise ValueError("gradient preflight design differs")
    return [
        json.loads(Path(f"config/{name}-v1.json").read_bytes())
        for name in ("multiseason", "continuous-variance")
    ]


def fixture(rng, n):
    qb = rng.integers(4, size=n)
    years = np.arange(n) % 2
    offense = rng.integers(3, size=n)
    defense = rng.integers(3, size=n)
    games = [str(j) for j in np.searchsorted([1, 5, 12, 17], np.arange(n), side="right")]
    blocks = {
        "qb": np.eye(5)[qb],
        "innovation": np.eye(8)[4 * years + qb],
        "offense": np.eye(3)[offense],
        "defense": np.eye(3)[defense],
    }
    x = np.column_stack([np.ones(n), rng.normal(size=n), *blocks.values()])
    names = [
        "context/intercept",
        "context/distance",
        *(f"{k}/{j}" for k, v in blocks.items() for j in range(v.shape[1])),
    ]
    contrasts = np.zeros((3, len(names)))
    contrasts[0, [2, 3, 7, 8]] = [1, -1, 1, -1]
    contrasts[1, 6] = 1
    contrasts[2, [4, 5, 9, 10]] = [-2, 2, -2, 2]
    return system(x, names, 2, games), rng.normal(size=n), contrasts, rng.uniform(-3, 9, size=4)


def independent(design, y, parent):
    """Remove fixed effects first and integrate random effects in observation space."""
    x = design.x.toarray()
    r = design.fixed_count
    q = np.linalg.qr(x[:, :r], mode="complete")[0][:, r:]
    response = q.T @ y
    shape = parent["noise_prior_shape"] + len(response) / 2
    effects = []
    for prefix in (("qb/", "innovation/"), ("offense/",), ("defense/",)):
        idx = [j for j, name in enumerate(design.names) if name.startswith(prefix)]
        effects.append(q.T @ x[:, idx])
    effects.append(q.T @ np.eye(len(design.game_names))[design.game_codes])
    gram = np.stack([z @ z.T for z in effects])

    def restricted(eta):
        cov = np.eye(len(response)) + np.einsum("i,ijk->jk", np.exp(-eta), gram)
        sign, log_det = np.linalg.slogdet(cov)
        if sign != 1:
            raise ValueError("invalid projected covariance")
        scale = parent["noise_prior_scale"] + response @ np.linalg.solve(cov, response) / 2
        return -0.5 * log_det - shape * np.log(scale)

    return restricted


def derivative(function, eta):
    step = 0.001
    return np.array(
        [
            (
                function(eta - 2 * d)
                - 8 * function(eta - d)
                + 8 * function(eta + d)
                - function(eta + 2 * d)
            )
            / (12 * step)
            for d in step * np.eye(len(eta))
        ]
    )


def parity(first, second):
    errors = []
    for field in (
        "location",
        "diagonal",
        "mean",
        "posterior_shape",
        "posterior_scale",
        "log_likelihood",
        "residual_quadratic",
    ):
        x, y = np.asarray(first[field]), np.asarray(second[field])
        if x.shape != y.shape or not np.isfinite(x).all() or not np.isfinite(y).all():
            raise ValueError("invalid conditional outputs")
        errors.append(float(np.max(np.abs(x - y) / (1 + np.abs(y)))))
    return max(errors)


def gaussian():
    # Evaluate E_q[(p/q) T_p v] by exact polynomial quadrature under p.
    center = np.array([-0.3, 1.2])
    covariance = np.array([[1.4, -0.45], [-0.45, 0.9]])
    z, w = np.polynomial.hermite.hermgauss(4)
    nodes = np.array(np.meshgrid(z, z)).reshape(2, -1).T
    weights = np.outer(w, w).ravel() / np.pi
    delta = np.sqrt(2) * nodes @ np.linalg.cholesky(covariance).T
    score = -np.linalg.solve(covariance, delta.T).T
    controls = affine_controls(center + delta, score, np.ones(len(delta)), center)
    linear = -controls[:, :2] @ covariance
    cross = (covariance @ controls[:, 2:].reshape(-1, 2, 2))[:, 0, 1]
    y = 2 * delta[:, 0] - 3 * delta[:, 1] + delta[:, 0] * delta[:, 1]
    adjusted = y - (2 * linear[:, 0] - 3 * linear[:, 1] - cross)
    error = max(np.abs(weights @ controls).max(), np.abs(adjusted - covariance[0, 1]).max())
    # Uniform on [0,1], score=0, v=x. The nonzero flux is exactly 1.
    flux = affine_controls(np.array([[0.5]]), np.zeros((1, 1)), [1.0], [0.0])[0, 1]
    # log(p²/q) has a positive x² coefficient for q=N(0,1/4).
    growth = 1 / (2 * 0.25) - 1
    return dict(
        maximum_error=float(error),
        boundary_flux=float(flux),
        unsafe_quadratic_growth=growth,
        passed=bool(error <= 1e-12 and flux == 1 and growth > 0),
    )


def compare(design, y, contrasts, eta, parent, plan, original, reverse):
    shifts = [0.0, *plan["qb_prior_mean_shifts"]]
    target = SquareRootTarget(
        design,
        y,
        GROUPS,
        parent,
        plan,
        evaluation_limit=2,
        deadline=perf_counter() + 10,
        original_residual=original,
    )
    if reverse:
        target.solver = SquareRootSystem(
            design,
            y,
            target.group_indices,
            exact_aliases=True,
            original_residual=original,
            reverse_basis=True,
        )
    augmented = GradientCell(target, contrasts, shifts)
    result, _, gradient = augmented.evaluate(eta)
    if target.evaluations != 1:
        raise ValueError("gradient exceeded one solve")
    baseline = target.conditional(eta, contrasts)
    ref = independent(design, y, parent)
    errors = []
    for j, shift in enumerate(shifts):
        center = np.full(4, plan["log_precision_mean"])
        center[0] += shift

        def log_posterior(x):
            return ref(x) - np.sum((x - center) ** 2) / (2 * plan["log_precision_sd"] ** 2)

        errors.append(float(np.abs(gradient[j] - derivative(log_posterior, eta)).max()))
    difference = parity(result, baseline)
    return dict(
        original=original,
        reverse=reverse,
        prior_errors=errors,
        parity=difference,
        passed=bool(max(errors) <= 1e-7 and difference <= 1e-10),
    )


def check():
    parent, plan = plans()
    rng = np.random.default_rng(SEED)
    rows = []
    for n in range(24, 48):
        args = fixture(rng, n)
        for original in (False, True):
            for reverse in (False, True):
                try:
                    row = compare(*args, parent, plan, original, reverse)
                except (ValueError, ArithmeticError, np.linalg.LinAlgError) as exc:
                    row = dict(original=original, reverse=reverse, passed=False, error=str(exc))
                rows.append(dict(n=n, **row))
    exact = gaussian()
    return dict(
        seed=SEED,
        checks=rows,
        gaussian=exact,
        passed=exact["passed"] and all(r["passed"] for r in rows),
    )


if __name__ == "__main__":
    report = check()
    print(json_bytes(report).decode(), end="")
    raise SystemExit(0 if report["passed"] else 1)
