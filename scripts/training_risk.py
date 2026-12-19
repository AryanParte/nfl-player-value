"""Conditional risk of matched residual functions from independent training draws."""

import numpy as np


def reconcile(x, y):
    if not np.allclose(x, y, atol=1e-12, rtol=1e-10):
        raise ValueError("conditional risk identity failed")


def decompose(baseline, augmented, masses, counts):
    """Inputs have axes (training draw, component, evaluation row, quantity).

    Both arms must use the same independent evaluation points and transform.
    The caller controls training independence. Identical predictions are valid.
    """
    x, y = (np.asarray(z, float) for z in (baseline, augmented))
    m, n = np.asarray(masses, float), np.asarray(counts)
    if (
        x.ndim != 4
        or x.shape != y.shape
        or not all(x.shape)
        or x.shape[0] < 2
        or x.shape[2] < 2
        or m.shape != (x.shape[1],)
        or n.shape != m.shape
        or n.dtype.kind not in "iu"
        or np.any(n <= 0)
        or np.any(m <= 0)
        or not np.isclose(m.sum(), 1, atol=1e-12, rtol=0)
        or not all(np.isfinite(z).all() for z in (m, x, y))
    ):
        raise ValueError("complete paired draws, finite masses and positive counts required")
    r = len(x)
    weights = m**2 / n

    def center(z):
        # Remove the constant part first so exact constants stay zero.
        shifted = z - z[:, :, :1]
        return shifted - shifted.mean(axis=2, keepdims=True)

    def product(u, v):
        return weights @ (u * v).mean(axis=(0, 2))

    def covariance(u, v):
        return product(u - u.mean(axis=0), v - v.mean(axis=0)) * (r / (r - 1))

    def risk(z):
        mean = z.mean(axis=0, keepdims=True)
        total = product(z, z)
        noise = covariance(z, z)
        averaged = product(mean, mean)
        reconcile(averaged, total - (1 - 1 / r) * noise)
        return dict(single=total, noise=noise, systematic=total - noise, averaged=averaged)

    with np.errstate(over="raise", invalid="raise", divide="raise"):
        b, a = center(x), center(y)
        d = b - a
        before, after = risk(b), risk(a)
        change = dict(
            adjustment=product(d, d),
            cross=-2 * product(b, d),
            training_adjustment=covariance(d, d),
            training_cross=-2 * covariance(b, d),
        )
        reconcile(after["single"], before["single"] + change["adjustment"] + change["cross"])
        reconcile(
            after["noise"],
            before["noise"] + change["training_adjustment"] + change["training_cross"],
        )
    return {
        key: {name: value.tolist() for name, value in fields.items()}
        for key, fields in (("physical", before), ("gradient", after), ("change", change))
    }
