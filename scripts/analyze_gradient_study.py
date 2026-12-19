"""Validate the immutable paired evidence and explain rejected probabilities."""

import argparse
from collections import Counter
import json
import socket

import numpy as np

from nfl_value.component_allocation import pilot_allocation, weighted_total
from nfl_value.ingestion import json_bytes
from nfl_value.powered_reference import EvidenceStore, forbid_network
from scripts import analyze_training_selection as errors, gradient_study as study
from scripts.analyze_within_stratum import loss_breakdown, SPLITS
from scripts.gradient_comparison import ARMS, rename

paired = study.paired


def gaussian_margin(sampling, largest):
    """Check the actual protective slots. See docs/GRADIENT_TAIL_CORRECTION.md."""
    components = sampling.components("stabilized-mixture")
    if len(components) != 8 or not np.isfinite(largest) or not 0 < largest < 18:
        raise ValueError("Gaussian second-moment envelope unavailable")
    total = 0.0
    for j in (3, 7):
        mass, center, covariance, df = components[j]
        if (
            df is not None
            or not np.isfinite(mass)
            or mass <= 0
            or not np.array_equal(center, sampling.prior_mean)
            or not np.array_equal(covariance, 9 * np.eye(4))
        ):
            raise ValueError("Gaussian defensive component differs")
        total += mass
    if not np.isclose(total, 0.1, rtol=0, atol=1e-14):
        raise ValueError("combined Gaussian protection differs")
    return float(1 / largest - 1 / 18)


def verify(row, p, masses):
    m = row["mixture_masses"]
    pilot = pilot_allocation(row["pilot_plain"], row["pilot_controlled"], m, p)
    if json_bytes(pilot) != json_bytes(row["allocation"]):
        raise ValueError("pilot allocation differs")
    if (
        sum(row["charges"].values()) != row["calls"]
        or row["calls"] != row["standalone"] + 16384
        or row["standalone"] != row["geometry_calls"] + 139264
        or row["holdout_error"] > 1e-10
    ):
        raise ValueError("work or independent response verification differs")
    coarse = [weighted_total(row["coarse"][a], m) for a in ARMS]
    correction = weighted_total(row["correction"], m)
    transform = paired.parent.ratio_transform(row["reference"], 8, 3)
    values = rename(paired.paired_terms(*(v @ transform for v in coarse)))
    if json_bytes(values) != json_bytes(row["scrambles"]):
        raise ValueError("empirical variance differs")
    diagnostics = {}
    for arm, v in zip(ARMS, coarse, strict=True):
        assessment = row["assessment"][arm]
        reason = errors.decompose(v, correction, assessment, masses)
        errors.split_coarse(dict(coarse=row["coarse"][arm]), m, v, correction, reason)
        missed = np.flatnonzero(~np.asarray(assessment["covered"], bool)).tolist()
        diagnostics[arm] = dict(failed=reason["failures"], missed=missed)
    return diagnostics


def failures(trials):
    failed = [f for d in trials.values() for f in d["failed"]]
    return dict(
        coordinates={
            k: [f["coordinate"] for f in d["failed"]] for k, d in trials.items() if d["failed"]
        },
        missed={k: d["missed"] for k, d in trials.items() if d["missed"]},
        quantities=dict(Counter(f["quantity"] for f in failed)),
        point_only_outside=sum(int(f["point_error"] > 1) for f in failed),
        allowance_only_outside=sum(int(f["allowance"] > 1) for f in failed),
        max_point_error=max((f["point_error"] for f in failed), default=None),
        max_allowance=max((f["allowance"] for f in failed), default=None),
        variance_sum={
            k: sum(f["scaled_variance"][k] for f in failed)
            for k in ("coarse", "correction", "twice_covariance")
        },
    )


def loss(records, columns):
    result = loss_breakdown(records, columns)
    total = sum(np.sum(np.asarray(r["holdout"]["pooled"])[columns]) for r in records)
    if total <= 0:
        raise ValueError("positive baseline proxy required for projection diagnostic")
    projections = {}
    for arm in ARMS:
        remaining = sum(
            np.sum(np.asarray(r["projections"][arm]["remaining"])[columns]) for r in records
        )
        projections[arm] = float(remaining / total)
    return dict(**result, projected_fraction=projections)


def label(k):
    if type(k) is not int or not 0 <= k < 99:
        raise ValueError("unknown coordinate")
    if k >= 75:
        b, j = divmod(k - 75, 8)
        return b, "displaced", j
    b, offset = divmod(k, 25)
    if offset == 0:
        return b, "mass", None
    part, j = divmod(offset - 1, 8)
    return b, ("mean", "lower", "upper")[part], j


def coordinates(records, summary, limit):
    tables = {
        split: {arm: np.array([r[split][arm] for r in records]) for arm in paired.ARMS}
        for split in SPLITS
    }
    if any(
        x.shape != (8, 99) or not np.isfinite(x).all() or np.any(x < 0)
        for t in tables.values()
        for x in t.values()
    ):
        raise ValueError("all eight fits and 99 nonnegative finite variances required")
    a, b = (tables["holdout"][name] for name in paired.ARMS)
    u, v = a.sum(0), b.sum(0)
    ratios = np.divide(v, u, out=np.zeros_like(v), where=u > 0)
    over_zero = np.flatnonzero((u == 0) & (v > 0)).tolist()
    worst = None if over_zero else float(ratios.max())
    if (
        summary["positive_over_zero"] != over_zero
        or summary["worst"] != worst
        or summary["energy"] != (float(v.sum() / u.sum()) if u.sum() > 0 else None)
    ):
        raise ValueError("coordinate ratios disagree with frozen decision")
    violations = []
    for index in np.flatnonzero(v > limit * u):
        k = int(index)
        prior, quantity, contrast = label(k)
        details = {}
        for split, t in tables.items():
            left, right = (t[arm][:, k].sum() for arm in paired.ARMS)
            details[split] = float(right / left) if left > 0 else None
            if split == "scrambles":
                details["also_exceeds"] = bool(right > limit * left)
        if u[k] > 0:
            d = loss(records, [k])
            details.update(
                projected_fraction=d["projected_fraction"],
                added=d["holdout"]["removed_variance_over_base"],
                cross=d["holdout"]["minus_twice_covariance_over_base"],
            )
        violations.append(
            dict(
                coordinate=k,
                prior=prior,
                quantity=quantity,
                contrast=contrast,
                increased=int(np.sum(b[:, k] > a[:, k])),
                baseline_share=float(u[k] / u.sum()) if u.sum() > 0 else None,
                **details,
            )
        )
    return dict(violations=violations, also_exceeding=sum(v["also_exceeds"] for v in violations))


def analyze(store, digest):
    settings, plan, p, family, files = study.plans()
    m = json.loads(store.read(digest, manifest=True))
    keys = {f"{i}/{j}" for i in settings["targets"] for j in range(settings["trials"])}
    if set(m["objects"]) != keys or settings != m["settings"] or files != m["sources"]:
        raise ValueError("experiment identity differs")
    store.verify_inventory(
        {("objects", v["sha256"]) for v in m["objects"].values()} | {("manifests", digest)}
    )
    upper = paired.parent.family_study.expected_family(8, family["masses"])[-1]
    diagnostics = {a: {} for a in ARMS}
    issues, results, losses = {}, {}, {}
    margins = {}
    calls = peak = standalone = 0
    max_holdout = max_qr = 0.0
    for i, spec in settings["targets"].items():
        group, records = [], []
        for j in range(settings["trials"]):
            key = f"{i}/{j}"
            row = study.storage.decode(store, m["objects"][key])
            if (row["target"], row["trial"]) != (int(i), j):
                raise ValueError("incorrect row order")
            group.append(study.sketch(row))
            calls += row["calls"]
            peak = max(peak, row["calls"])
            standalone = max(standalone, row.get("standalone", 0))
            if row["status"] != "complete":
                issues[key] = dict(status=row["status"], error=row["error"])
                continue
            if row["entropy"] != [settings["base_seed"], 1, int(i), j]:
                raise ValueError("unexpected training domain")
            sampling = paired.parent.restore_protective_mixture(
                row["geometry"], paired.parent.tail_proposal(), p
            )
            margin = gaussian_margin(sampling, np.linalg.eigvalsh(spec["covariances"]).max())
            margins[i] = min(margins.get(i, margin), margin)
            by_arm = verify(row, p, family["masses"])
            for arm in ARMS:
                diagnostics[arm][key] = by_arm[arm]
                max_qr = max(max_qr, row["projections"][arm]["error"])
            max_holdout = max(max_holdout, row["holdout_error"])
            records.append(
                dict(
                    projections=row["projections"],
                    **{k: rename(row[k], reverse=True) for k in SPLITS},
                )
            )
        results[i] = rename(paired.summarize(group, spec["kind"], settings, plan))
        if len(records) == settings["trials"]:
            losses[i] = dict(
                all=loss(records, slice(None)),
                upper=loss(records, upper),
                review=coordinates(records, results[i], plan["maximum_coordinate_variance_ratio"]),
            )
    decision = (
        "eligible_for_powered_design" if all(v["passed"] for v in results.values()) else "reject"
    )
    if results != m["summaries"] or calls != m["calls"] or decision != m["decision"]:
        raise ValueError("decision does not reproduce")
    return dict(
        report_id=digest,
        revision=m["revision"],
        sources=files,
        decision=decision,
        calls=calls,
        peak_standalone=standalone,
        peak_study=peak,
        maximum_truth_error=max(v["maximum_error"] for v in m["references"].values()),
        maximum_response_error=max_holdout,
        gaussian_margins=margins,
        maximum_projection_error=max_qr,
        summaries=results,
        losses=losses,
        construction_issues=issues,
        failures={k: failures(v) for k, v in diagnostics.items()},
        numerical_certified=False,
        ranking_ready=False,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--store", required=True)
    parser.add_argument("digest")
    args = parser.parse_args()
    socket.socket = socket.create_connection = socket.getaddrinfo = forbid_network
    print(
        json_bytes(analyze(EvidenceStore(args.store, compare=True), args.digest)).decode(), end=""
    )
