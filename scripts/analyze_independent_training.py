"""Read-only verification of the paired training decomposition and original gates."""

import argparse
from collections import Counter
from itertools import combinations
import json
import socket

import numpy as np

from nfl_value.component_allocation import pilot_allocation, weighted_total
from nfl_value.control_variates import METHOD
from nfl_value.ingestion import json_bytes
from nfl_value.powered_reference import EvidenceStore, forbid_network
from scripts import analyze_gradient_study as audit, independent_study as study
from scripts import independent_training as fit
from scripts.training_risk import reconcile

ARMS = ("physical", "gradient")
SPLITS = {"holdout": "point_risk", "scrambles": "net_risk"}


def vector(values):
    v = np.asarray(values, float)
    if v.shape != (99,) or not np.isfinite(v).all():
        raise ValueError("expected 99 finite values")
    return v


def components(risk):
    """Reconstruct both changes from signed terms. Preserve negative estimates."""
    fields = {}
    for arm in ARMS:
        single, noise, systematic, averaged = (
            vector(risk[arm][key]) for key in ("single", "noise", "systematic", "averaged")
        )
        if np.any(np.minimum.reduce((single, noise, averaged)) < 0):
            raise ValueError("negative sum of squares")
        reconcile(single, noise + systematic)
        reconcile(averaged, systematic + noise / 4)
        fields.update({arm: single, arm + "_noise": noise, arm + "_mean": averaged})
    for name in ("adjustment", "cross", "training_adjustment", "training_cross"):
        fields[name] = vector(risk["change"][name])
    for suffix, prefix in (("", ""), ("_noise", "training_")):
        before = fields["physical" + suffix]
        after = fields["gradient" + suffix]
        extra, cross = fields[prefix + "adjustment"], fields[prefix + "cross"]
        if np.any(extra < 0):
            raise ValueError("negative adjustment variance")
        reconcile(after, before + extra + cross)
    return fields


def summarize(total, columns):
    v = {k: float(np.sum(values[columns])) for k, values in total.items()}
    scale = v["physical"]
    noise = v["gradient_noise"] - v["physical_noise"]
    systematic = v["gradient"] - scale - noise
    v.update(delta_noise=noise, delta_systematic=systematic)
    if v["gradient"] <= scale:
        driver = "no_increase"
    elif noise == systematic:
        driver = "mixed"
    else:
        driver = "training" if noise > systematic else "systematic"
    # If the denominator vanishes, keep raw quantities and flag the units.
    return dict(
        driver=driver,
        normalizer=scale,
        values={k: s / scale if scale else s for k, s in v.items() if k != "physical"},
    )


def profile(rows, split, cap):
    risks = [components(row[SPLITS[split]]) for row in rows]
    fields = {k: np.sum([risk[k] for risk in risks], axis=0) for k in risks[0]}
    for arm in ARMS:
        a = np.stack([vector(row[split][arm]) for row in rows])
        if np.any(a < 0):
            raise ValueError("negative variance")
        fields["gate_" + arm] = a.sum(axis=0)
    reconcile(fields["gradient_mean"], fields["gate_gradient"])
    base, candidate = fields["gate_physical"], fields["gate_gradient"]
    drivers = [summarize(fields, k)["driver"] for k in range(99)]
    groups = {"all": slice(None), "mass0": 0, "mass1": 25, "mass2": 50}
    breaches = np.flatnonzero(candidate > cap * base)
    return dict(
        **{name: summarize(fields, key) for name, key in groups.items()},
        drivers=dict(Counter(drivers)),
        breaches={str(k): summarize(fields, int(k)) for k in breaches},
        aggregate=float(candidate.sum() / base.sum()) if base.sum() else None,
        worst=float(np.max(np.divide(candidate, base, out=np.zeros(99), where=base > 0)))
        if not np.any((base == 0) & (candidate > 0))
        else None,
    ), drivers


def check_pairs(coarse, masses, transform, risk):
    """Reconstruct training risk directly from unordered pairs of raw replicate totals."""
    parts = np.asarray(coarse, float).reshape(64, 8, 9, 99)
    totals = np.einsum("sgfk,g->fsk", parts, masses)
    center = (totals - totals.mean(axis=1, keepdims=True)) @ transform
    for arm, z in zip(ARMS, (center[1:5], center[5:]), strict=True):
        cross = np.mean([z[i] * z[j] for i, j in combinations(range(4), 2)], axis=(0, 1))
        differences = [(z[i] - z[j]) ** 2 / 2 for i, j in combinations(range(4), 2)]
        reconcile(cross, vector(risk[arm]["systematic"]))
        reconcile(np.mean(differences, axis=(0, 1)), vector(risk[arm]["noise"]))


def verify(row, p, family, spec, seed):
    sample = fit.parent.restore_protective_mixture(row["geometry"], fit.parent.tail_proposal(), p)
    m = [part[0] for part in sample.components(METHOD)]
    margin = audit.gaussian_margin(sample, np.linalg.eigvalsh(spec["covariances"]).max())
    fit.verify_domains(row["fits"], lambda k: [seed, k, row["target"], row["trial"]])
    pilot = pilot_allocation(row["pilot_plain"], row["pilot_controlled"], m, p)
    if (
        m != row["mixture_masses"]
        or margin != row["margin"]
        or json_bytes(row["allocation"]) != json_bytes(pilot)
        or row["standalone"] != row["geometry_calls"] + 147456
        or row["calls"] != row["standalone"] + 16384
        or not 0 <= row["holdout_error"] <= 1e-10
        or row["standalone"] > 160000
        or row["calls"] != sum(row["charges"].values())
    ):
        raise ValueError("allocation, work, support or response validation differs")
    transform = fit.parent.ratio_transform(row["reference"], 8, 3)
    scrambles, risk, methods = fit.randomized(row["coarse"], m, transform)
    if json_bytes([scrambles, risk]) != json_bytes([row["scrambles"], row["net_risk"]]):
        raise ValueError("randomized training decomposition differs")
    check_pairs(row["coarse"], m, transform, risk)
    correction = weighted_total(row["correction"], m)
    diagnoses = {}
    for arm, components_ in methods.items():
        draws = weighted_total(components_, m)
        assessment = row["assessment"][arm]
        why = audit.errors.decompose(draws, correction, assessment, family["masses"])
        audit.errors.split_coarse(dict(coarse=components_), m, draws, correction, why)
        diagnoses[arm] = dict(
            failed=why["failures"],
            missed=np.flatnonzero(~np.asarray(assessment["covered"], bool)).tolist(),
        )
    return diagnoses


def analyze(store, digest):
    settings, plan, p, family, files = study.plans()
    m = json.loads(store.read(digest, manifest=True))
    keys = {f"{i}/{j}" for i in settings["targets"] for j in range(settings["trials"])}
    if set(m["objects"]) != keys or (settings, files) != (m["settings"], m["sources"]):
        raise ValueError("study identity differs")
    store.verify_inventory(
        {("objects", x["sha256"]) for x in m["objects"].values()} | {("manifests", digest)}
    )
    summaries, details, issues = {}, {}, {}
    diagnoses = {arm: {} for arm in ARMS}
    calls = peak = standalone = 0
    margins, errors = [], []
    for i, spec in settings["targets"].items():
        rows, sketches = [], []
        for j in range(settings["trials"]):
            key = f"{i}/{j}"
            row = study.storage.decode(store, m["objects"][key])
            if (row["target"], row["trial"]) != (int(i), j):
                raise ValueError("trial identity differs")
            sketches.append(study.previous.sketch(row))
            calls += row["calls"]
            peak = max(peak, row["calls"])
            standalone = max(standalone, row.get("standalone", 0))
            if row["status"] != "complete":
                issues[key] = [row["status"], row.get("stage"), row["error"]]
                continue
            check = verify(row, p, family, spec, settings["base_seed"])
            for arm in ARMS:
                diagnoses[arm][key] = check[arm]
            margins.append(row["margin"])
            errors.append(row["holdout_error"])
            rows.append({k: row[k] for k in (*SPLITS, *SPLITS.values())})
        summary = study.summarize(sketches, spec, settings, plan)
        summaries[i] = summary
        if len(rows) == settings["trials"]:
            case, drivers = {}, {}
            for split in SPLITS:
                case[split], drivers[split] = profile(
                    rows, split, plan["maximum_coordinate_variance_ratio"]
                )
            case["driver_counts_point_then_randomized"] = dict(
                Counter(
                    a + "/" + b
                    for a, b in zip(drivers["holdout"], drivers["scrambles"], strict=True)
                )
            )
            if (
                summary["energy"] != case["holdout"]["aggregate"]
                or summary["worst"] != case["holdout"]["worst"]
            ):
                raise ValueError("held-out gates differ")
            details[i] = case
    decision = (
        "eligible_for_powered_design" if all(v["passed"] for v in summaries.values()) else "reject"
    )
    if summaries != m["summaries"] or decision != m["decision"] or calls != m["calls"]:
        raise ValueError("study decision differs")
    return dict(
        report_id=digest,
        revision=m["revision"],
        sources=files,
        decision=decision,
        summaries=summaries,
        issues=issues,
        profiles=details,
        calls=calls,
        max_standalone=standalone,
        max_calls=peak,
        minimum_margin=min(margins, default=None),
        max_response_error=max(errors, default=None),
        max_truth_error=max(v["maximum_error"] for v in m["references"].values()),
        failures={k: audit.failures(v) for k, v in diagnoses.items()},
        ranking_ready=False,
        numerical_certified=False,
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
