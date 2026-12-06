"""Independent own-normalizer allocation and paired nested component nets."""

from functools import lru_cache

import numpy as np
from scipy.special import gammaincinv, ndtri
from scipy.stats import qmc

from nfl_value.component_allocation import allocate, power_two, weighted_total
from nfl_value.control_variates import METHOD
from nfl_value.two_level_reference import sampling_hash
from scripts.family_controls import layout


@lru_cache(maxsize=16)
def feasible_counts(components, budget, minimum):
    if (
        type(components) is not int
        or not 1 <= components <= 8
        or not power_two(budget)
        or not power_two(minimum)
        or components * minimum > budget
        or budget // minimum > 64
    ):
        raise ValueError("bounded feasible power-of-two allocation required")
    options = tuple(2**k for k in range(minimum.bit_length() - 1, budget.bit_length()))

    def visit(left, total, prefix):
        if left == 0:
            if total == 0:
                yield prefix
            return
        for value in options:
            if value + minimum * (left - 1) > total:
                break
            yield from visit(left - 1, total - value, (*prefix, value))

    result = tuple(visit(components, budget, ()))
    if not result:
        raise ValueError("no complete component allocation")
    return result


def choose_counts(scores, budget, minimum, objective):
    """Exact finite optimum of a pilot surrogate, not an optimal QMC claim."""
    scores = np.asarray(scores, float)
    if (
        scores.ndim != 2
        or min(scores.shape) < 1
        or not np.isfinite(scores).all()
        or np.any(scores < 0)
        or objective not in ("sum", "max")
    ):
        raise ValueError("finite nonnegative complete family scores required")
    feasible = feasible_counts(len(scores), budget, minimum)
    if objective == "sum" or not np.any(scores):
        counts = allocate(scores.sum(axis=1), budget, minimum)
    else:
        best = None
        # Fixed component-order additions avoid BLAS-dependent objective ties.
        for start in range(0, len(feasible), 512):
            rows = np.asarray(feasible[start : start + 512])
            losses = scores[0][None, :] / rows[:, 0, None]
            for j in range(1, len(scores)):
                losses = losses + scores[j][None, :] / rows[:, j, None]
            worst, total = losses.max(axis=1), losses.sum(axis=1)
            index = int(np.lexsort((np.arange(len(rows)), total, worst))[0])
            candidate = (float(worst[index]), float(total[index]), tuple(rows[index].tolist()))
            if best is None or candidate < best:
                best = candidate
        counts = list(best[2])
    loss = scores[0] / counts[0]
    for j in range(1, len(scores)):
        loss = loss + scores[j] / counts[j]
    return dict(
        objective=objective,
        counts=counts,
        predicted_coordinate_losses=loss.tolist(),
        predicted_sum=float(loss.sum()),
        predicted_max=float(loss.max()),
        feasible_allocations=len(feasible),
    )


def family_pilot(plain, controlled, masses, plan, contrasts, blocks):
    """All blocks use their own plain pilot mass and controlled ratio covariance."""
    plain, controlled, masses = (np.asarray(value, float) for value in (plain, controlled, masses))
    mapping = layout(contrasts, blocks)
    if (
        masses.ndim != 1
        or plain.ndim != 3
        or plain.shape != controlled.shape
        or plain.shape[:2] != (plan["allocation_replicates"], len(masses))
        or plain.shape[0] < 2
        or plain.shape[2] < blocks * (1 + 3 * contrasts)
        or not np.isfinite(plain).all()
        or not np.isfinite(controlled).all()
        or not power_two(plan["allocation_component_nodes"])
    ):
        raise ValueError("complete finite independent family pilot required")
    average = weighted_total(plain, masses).mean(axis=0)
    tolerance = np.asarray(
        [plan["reference_mean_tolerance_sd"]] * contrasts
        + [plan["reference_endpoint_cdf_tolerance"]] * (2 * contrasts)
    )
    if not np.isfinite(tolerance).all() or np.any(tolerance <= 0):
        raise ValueError("positive finite family tolerances required")
    normalizers, anchors, variances, scores = [], [], [], []
    for entry in mapping:
        j = entry["mass"]
        mass = float(average[j])
        if not np.isfinite(mass) or mass <= 0:
            raise ValueError("positive finite own-block pilot mass required")
        columns = slice(j + 1, j + 1 + 3 * contrasts)
        anchor = average[columns] / mass
        residual = controlled[:, :, columns] - controlled[:, :, j, None] * anchor
        variance = np.var(residual, axis=0, ddof=1)
        score = (
            masses[:, None] ** 2
            * plan["allocation_component_nodes"]
            * variance
            / (mass * tolerance) ** 2
        )
        if not np.isfinite(score).all():
            raise ValueError("nonfinite normalized family scores")
        normalizers.append(mass)
        anchors.append(anchor.tolist())
        variances.append(variance.tolist())
        scores.append(score)
    all_scores = np.column_stack(scores)
    return dict(
        mapping=mapping,
        normalizers=normalizers,
        anchors=anchors,
        residual_variances=variances,
        scores=all_scores.tolist(),
        rules={
            "family_" + objective: choose_counts(
                all_scores,
                plan["nodes_per_replicate"],
                plan["allocation_minimum_nodes"],
                objective,
            )
            for objective in ("sum", "max")
        },
    )


def integrate_prefixes(f, sampling, *, entropy, replicates, allocations, fitted):
    """Evaluate each union point once; each arm retains its exact fixed-work prefix."""
    parts = sampling.components(METHOD)
    if (
        not allocations
        or type(replicates) is not int
        or replicates < 2
        or not entropy
        or any(type(x) is not int or x < 0 for x in entropy)
        or fitted.basis.sampling_sha256 != sampling_hash(sampling)
        or any(
            len(counts) != len(parts) or not all(power_two(n) for n in counts)
            for counts in allocations.values()
        )
        or len({sum(counts) for counts in allocations.values()}) != 1
    ):
        raise ValueError("complete equal-budget allocations and matching independent fit required")
    maximum = np.max(list(allocations.values()), axis=0).tolist()
    plain = {v: [] for v in allocations}
    controlled = {v: [] for v in allocations}
    width, dimension = None, len(sampling.mean)
    for rep in range(replicates):
        p, c = ({v: [] for v in allocations} for _ in range(2))
        for j, (_mass, mean, covariance, df) in enumerate(parts):
            rng = np.random.default_rng(np.random.SeedSequence([*entropy, rep, j]))
            unit = qmc.Sobol(d=dimension + 1, scramble=True, bits=52, seed=rng).random_base2(
                maximum[j].bit_length() - 1
            )
            if np.any((unit <= 0) | (unit >= 1)):
                raise ValueError("non-interior randomized coordinate")
            z = ndtri(unit[:, :dimension])
            if df is not None:
                z *= np.sqrt(df / (2 * gammaincinv(df / 2, unit[:, dimension])))[:, None]
            x = mean + np.einsum("ij,kj->ik", z, np.linalg.cholesky(covariance), optimize=False)
            q = sampling.logpdf(x, METHOD)
            y = np.asarray(f(x, q), float)
            if (
                y.ndim != 2
                or y.shape[0] != maximum[j]
                or y.shape[1] < 1
                or (width is not None and width != y.shape[1])
                or not np.isfinite(y).all()
            ):
                raise ValueError("finite consistent union integrals required")
            width = y.shape[1]
            adjustment = fitted.adjustment(x, q)
            if adjustment.shape != y.shape or not np.isfinite(adjustment).all():
                raise ValueError("control dimensions or values differ")
            for variant, counts in allocations.items():
                n = counts[j]
                p[variant].append(y[:n].mean(axis=0))
                c[variant].append((y[:n] - adjustment[:n]).mean(axis=0))
        for variant in allocations:
            plain[variant].append(p[variant])
            controlled[variant].append(c[variant])
    weights = [part[0] for part in parts]
    return dict(
        maximum_counts=maximum,
        plain_components={v: np.asarray(x) for v, x in plain.items()},
        controlled_components={v: np.asarray(x) for v, x in controlled.items()},
        plain={v: weighted_total(x, weights) for v, x in plain.items()},
        controlled={v: weighted_total(x, weights) for v, x in controlled.items()},
    )
