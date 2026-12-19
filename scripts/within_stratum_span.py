"""Post-rejection projection on consumed points. Never fit evaluation slopes."""

import argparse
import json
import socket

import numpy as np

from nfl_value.control_variates import METHOD, FittedControl, training_points
from nfl_value.ingestion import json_bytes
from nfl_value.powered_reference import EvidenceStore, forbid_network
from scripts import within_stratum_study as study

REPORT = "537a0dc552b4674f081bcb3c35c7256f17cbea5903b44dce0dc145d940fd45c6"


def project(h, residuals, masses, counts):
    if (
        h.ndim != 2
        or residuals.ndim != 2
        or not len(masses)
        or len(masses) != len(counts)
        or len(h) != len(residuals)
        or len(h) % len(masses)
        or h.shape[1] >= len(h)
        or not np.isfinite(h).all()
        or not np.isfinite(residuals).all()
        or min(counts) <= 0
        or min(masses) <= 0
        or not np.isclose(sum(masses), 1, rtol=0, atol=1e-12)
    ):
        raise ValueError("complete finite tall design and paired strata required")
    size = len(h) // len(masses)
    roots = np.array(masses) / np.sqrt(size * np.array(counts))

    def centered(x):
        blocks = x.reshape(len(masses), size, -1)
        return ((blocks - blocks.mean(axis=1, keepdims=True)) * roots[:, None, None]).reshape(
            x.shape
        )

    features, values = centered(h), centered(residuals)
    q, r = np.linalg.qr(features, mode="reduced")
    gram_error = np.linalg.norm(q.T @ q - np.eye(q.shape[1]))
    norm = np.linalg.norm(features)
    error = np.linalg.norm(q @ r - features) / (norm if norm else 1)
    projected = q @ (q.T @ values)
    energy = np.sum(values**2, axis=0)
    remaining = np.sum((values - projected) ** 2, axis=0)
    if (
        not np.isfinite([gram_error, error]).all()
        or max(gram_error, error) > 1e-10
        or not np.allclose(energy, np.sum(projected**2, axis=0) + remaining, atol=1e-11, rtol=1e-10)
    ):
        raise ValueError("unverified orthogonal projection")
    return energy, remaining, float(max(gram_error, error))


def reconstruct(row, function, settings, plan, p):
    i, j = row["target"], row["trial"]
    seed = settings["base_seed"]
    sampling = study.parent.restore_protective_mixture(
        row["geometry"], study.parent.tail_proposal(), p
    )
    base = study.parent.restore_family(
        row["pooled"],
        sampling,
        entropy=[seed, 1, i, j, 92],
        plan=p,
        settings=plan,
        contrasts=8,
        blocks=3,
        width=99,
    )
    within = FittedControl(base.basis, np.asarray(row["within"]["coefficients"]), {})
    x, _ = training_points(sampling, [seed, 2, i, j], 8192)
    logq = sampling.logpdf(x, METHOD)
    h = base.basis.features(x, logq)
    y = function(x, logq) * (1 + p["known_surrogate_amplitude"] * np.sin(x.sum(axis=1)))[:, None]
    transform = study.parent.ratio_transform(row["reference"], 8, 3)
    m = row["mixture_masses"]
    counts = row["allocation"]["counts"]
    check = study.proxy(y, h, (base, within), transform, m, counts)
    if json_bytes(check) != json_bytes(row["holdout"]):
        raise ValueError("held-out points do not reproduce")
    energy, remaining, error = project(h, (y - h @ base.coefficients) @ transform, m, counts)
    if not np.allclose(energy, check["pooled"], atol=1e-11, rtol=1e-10):
        raise ValueError("projected input differs from pooled proxy")
    return energy, remaining, error


def analyze(store):
    settings, plan, p, family = study.plans()
    m = json.loads(store.read(REPORT, manifest=True))
    if m["decision"] != "reject" or settings != m["settings"]:
        raise ValueError("diagnostic bound to the closed comparison")
    store.verify_inventory(
        {("objects", v["sha256"]) for v in m["objects"].values()} | {("manifests", REPORT)}
    )
    upper = study.parent.family_study.expected_family(8, family["masses"])[-1]
    cases = {}
    peak = 0
    for key, spec in settings["targets"].items():
        target = study.parent.FamilyTarget(spec, family)
        function = target.integrand(target.exact())
        results = []
        for j in range(settings["trials"]):
            row = study.parent.storage.decode(store, m["objects"][f"{key}/{j}"])
            if (row["target"], row["trial"], row["status"]) != (int(key), j, "complete"):
                raise ValueError("all frozen rows required")
            peak = max(peak, row["calls"] + 8192)
            if peak > p["maximum_target_evaluations"]:
                raise ValueError("diagnostic exceeds reserved calls")
            results.append(reconstruct(row, function, settings, plan, p))
        a, b, errors = zip(*results, strict=True)
        base, residual = np.sum(a, axis=0), np.sum(b, axis=0)
        cases[key] = dict(
            all=float(residual.sum() / base.sum()),
            upper=float(residual[upper].sum() / base[upper].sum()),
            maximum_qr_error=max(errors),
        )
    return dict(
        report_id=REPORT,
        cases=cases,
        verification_calls=8192 * len(m["objects"]),
        maximum_with_verification=peak,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--store", required=True)
    socket.socket = socket.create_connection = socket.getaddrinfo = forbid_network
    print(
        json_bytes(analyze(EvidenceStore(parser.parse_args().store, compare=True))).decode(), end=""
    )
