"""One verified deterministic SVD fallback; no matrix or regularization changes."""

import numpy as np
from scipy import linalg


def control_svd(design):
    a = np.asarray(design, float)
    if a.ndim != 2 or min(a.shape) == 0 or not np.isfinite(a).all():
        raise ValueError("finite nonempty control design required")
    evidence = dict(driver="numpy_gesdd", fallback=False)
    try:
        u, singular, vt = np.linalg.svd(a, full_matrices=False)
    except np.linalg.LinAlgError as exc:
        # GESVD uses a different algorithm, with the exact same matrix/objective.
        u, singular, vt = linalg.svd(a, full_matrices=False, lapack_driver="gesvd")
        evidence = dict(driver="scipy_gesvd", fallback=True, primary_error=str(exc))
    k = min(a.shape)
    if (
        u.shape != (a.shape[0], k)
        or singular.shape != (k,)
        or vt.shape != (k, a.shape[1])
        or not all(np.isfinite(x).all() for x in (u, singular, vt))
        or np.any(singular < 0)
        or np.any(np.diff(singular) > 0)
    ):
        raise ValueError("invalid control SVD factors")
    if evidence["fallback"]:
        # Scale before taking norms, including very large finite designs. Zero
        # has exact reconstruction; no jitter or nonzero denominator is invented.
        scale = np.max(np.abs(a))
        normalized = a / scale if scale else a
        residual = normalized - (u * (singular / scale if scale else singular)) @ vt
        norm = linalg.norm(normalized)
        checks = dict(
            reconstruction=float(linalg.norm(residual) / norm if norm else linalg.norm(residual)),
            left_orthogonality=float(linalg.norm(u.T @ u - np.eye(k))),
            right_orthogonality=float(linalg.norm(vt @ vt.T - np.eye(k))),
        )
        tolerance = 100 * np.finfo(float).eps * max(a.shape)
        if not np.isfinite(list(checks.values())).all() or max(checks.values()) > tolerance:
            raise ValueError("control SVD fallback failed algebra verification")
        evidence.update(tolerance=float(tolerance), verification=checks)
    return u, singular, vt, evidence


def validate_svd_evidence(record, shape):
    if not isinstance(record, dict):
        raise ValueError("control SVD evidence must be an object")
    if (
        set(record) == {"driver", "fallback"}
        and record["driver"] == "numpy_gesdd"
        and record["fallback"] is False
    ):
        return
    if (
        set(record) != {"driver", "fallback", "primary_error", "tolerance", "verification"}
        or record["driver"] != "scipy_gesvd"
        or record["fallback"] is not True
        or not isinstance(record["primary_error"], str)
        or not record["primary_error"]
        or record["tolerance"] != 100 * np.finfo(float).eps * max(shape)
        or not isinstance(record["verification"], dict)
        or set(record["verification"])
        != {"reconstruction", "left_orthogonality", "right_orthogonality"}
    ):
        raise ValueError("control SVD fallback evidence differs")
    for value in record["verification"].values():
        if (
            type(value) not in (int, float)
            or not np.isfinite(value)
            or not 0 <= value <= record["tolerance"]
        ):
            raise ValueError("control SVD fallback verification is invalid")
