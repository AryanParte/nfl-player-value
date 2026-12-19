"""Frozen paired experiment on physical controls. No NFL inputs or selection."""

import argparse
import json
from pathlib import Path
import shutil
import socket
import subprocess
import sys
from time import perf_counter
import zlib

import numpy as np

from nfl_value.component_allocation import component_integrals, weighted_total
from nfl_value.control_variates import FittedControl, METHOD, training_points
from nfl_value.ingestion import json_bytes, sha256
from nfl_value.mode_proposal import Work
from nfl_value.powered_reference import EvidenceStore, forbid_network
from nfl_value.protective_mixture import fit_protective_mixture
from scripts import training_selection_study as parent
from scripts.amortized_controls import variance_terms
from scripts.within_stratum import fit_shared

CONFIG = "config/within-stratum-v1.json"
HASHES = {
    CONFIG: "8b742eda86dfe994a1b821c3ad1ecd1b960ce959bedb574ee6179ab8345e1139",
    "docs/WITHIN_STRATUM_STUDY.md": "f039c5c099aa7db776425ffef729ae543c6001e9ebf433c88c8654fb21c8928b",
    "scripts/within_stratum.py": "20f5b45fb9ebc5ea714d440de40dea5a19801717d0525f3271bb3607189d76b0",
}
ARMS = ("pooled", "within")


def plans():
    if any(sha256(Path(k).read_bytes()) != v for k, v in HASHES.items()):
        raise ValueError("frozen design or shared regression differs")
    settings = json.loads(Path(CONFIG).read_bytes())
    old, plan, _ = parent.plans()
    if parent.source_hash() != settings["parent_source_sha256"]:
        raise ValueError("parent source differs")
    family = json.loads(Path(old["family_plan"]).read_bytes())
    rules = parent.family_study.require_plan(family)
    p = parent.fit.execution_plan(plan, rules, 8)
    return settings, plan, p, family["family"]


def paired_terms(pooled, within):
    # A positive covariance with the removed part can offset its own variance.
    terms = variance_terms(pooled, pooled - within)
    return dict(
        pooled=terms["baseline"],
        within=terms["residual"],
        adjustment=terms["adjustment"],
        minus_twice_covariance=terms["minus_twice_covariance"],
    )


def proxy(y, h, fits, transform, masses, counts):
    if y.ndim != 2 or y.shape[1] != 99 or len(y) % len(masses) or len(masses) != len(counts):
        raise ValueError("complete equal training or diagnostic batches required")
    residuals = [
        ((y - h @ fit.coefficients) @ transform).reshape(len(masses), -1, 99) for fit in fits
    ]
    parts = [paired_terms(a, b) for a, b in zip(*residuals, strict=True)]
    weights = np.asarray(masses) ** 2 / counts
    return {k: (weights @ np.array([v[k] for v in parts])).tolist() for k in parts[0]}


def integrate(coarse, fine, sampling, fits, counts, entropy, p):
    # Both slopes evaluated on one set of nodes. Never spend two target calls
    # on a shared point, and do not combine components before saving them.
    if fits[0].basis is not fits[1].basis:
        raise ValueError("common control basis required")
    both = FittedControl(fits[0].basis, np.hstack([f.coefficients for f in fits]), {})

    def shared(x, q):
        y = coarse(x, q)
        return np.hstack([y, y])

    components = component_integrals(
        shared,
        sampling,
        entropy=[*entropy, 0],
        replicates=p["replicates"],
        counts=counts,
        fitted=both,
    )["controlled_components"]
    correction = component_integrals(
        lambda x, q: fine(x, q) - coarse(x, q),
        sampling,
        entropy=[*entropy, 1],
        replicates=p["replicates"],
        counts=[p["correction_nodes_per_replicate"] // 8] * 8,
    )["plain_components"]
    if components.shape != (64, 8, 198) or correction.shape != (64, 8, 99):
        raise ValueError("incomplete paired evaluation")
    return dict(
        coarse={k: v.tolist() for k, v in zip(ARMS, np.split(components, 2, axis=2), strict=True)},
        correction=correction.tolist(),
    )


def trial(case, settings, plan, p, i, j):
    work = Work(p)
    seed = settings["base_seed"]
    entropy = [seed, 1, i, j]
    target, initial, function = case
    row = dict(target=i, trial=j, status="failed", fitting_entropy=entropy)
    stage = "geometry"

    def coarse(x, q):
        work.charge(stage, len(x))
        return (
            function(x, q) * (1 + p["known_surrogate_amplitude"] * np.sin(x.sum(axis=1)))[:, None]
        )

    def fine(x, q):
        work.charge("fine", len(x))
        return function(x, q)

    def density(x):
        return target.logpdf(x) + np.log1p(p["known_surrogate_amplitude"] * np.sin(x.sum(axis=1)))

    try:
        sampling = fit_protective_mixture(
            density, initial, entropy=[*entropy, 90], plan=p, work=parent.fit.ProposalWork(work)
        )
        geometry = work.total
        row.update(geometry=sampling.diagnostics, geometry_calls=geometry)
        standalone = geometry + 139264
        row["standalone"] = standalone
        if standalone > plan["maximum_prospective_standalone_target_evaluations"]:
            raise ValueError("prospective standalone work exceeded")
        stage = "training"
        pooled, cache = parent.blend.fit_cached(coarse, sampling, [*entropy, 92], p, plan, 8, 3)
        x, w, q, y = parent.blend.cached_batch(cache, pooled, sampling, p)
        masses = [part[0] for part in sampling.components(METHOD)]
        if (
            len(masses) != 8
            or len(x) != 2048
            or not np.array_equal(w, np.repeat(np.array(masses) / 256, 256))
        ):
            raise ValueError("physical training layout differs")
        row.update(cache=cache, pooled=pooled.record(), reference=(w @ y).tolist())
        transform = parent.ratio_transform(row["reference"], 8, 3)

        stage = "pilot"
        pilot = component_integrals(
            coarse,
            sampling,
            entropy=[*entropy, 93],
            replicates=p["allocation_replicates"],
            counts=[p["allocation_component_nodes"]] * 8,
            fitted=pooled,
        )
        row.update(parent.fit.allocation_record(pilot, masses, p))
        counts = row["allocation"]["counts"]
        stage = "regression"
        h = pooled.basis.features(x, q)
        beta, evidence = fit_shared(h, y, masses, counts, [256] * 8, p["relative_ridge"])
        fits = (pooled, FittedControl(pooled.basis, beta, evidence))
        row["within"] = fits[1].record()
        row["training"] = proxy(y, h, fits, transform, masses, counts)

        stage = "holdout"
        held, _ = training_points(
            sampling, [seed, 2, i, j], 8 * plan["diagnostic_nodes_per_component"]
        )
        logq = sampling.logpdf(held, METHOD)
        row["holdout"] = proxy(
            coarse(held, logq), pooled.basis.features(held, logq), fits, transform, masses, counts
        )
        stage = "integration"
        row.update(integrate(coarse, fine, sampling, fits, counts, [seed, 3, i, j], p))
        if work.total != standalone + 8192 or any(
            work.counts.get(k) != n
            for k, n in dict(
                training=2048, pilot=2048, holdout=8192, integration=133120, fine=2048
            ).items()
        ):
            raise ValueError("paired work ledger differs")
        stage = "assessment"
        correction = weighted_total(row["correction"], masses)
        estimates = [weighted_total(row["coarse"][key], masses) for key in ARMS]
        row["scrambles"] = paired_terms(*(v @ transform for v in estimates))
        row["assessment"] = {
            key: parent.family_study.assess(
                parent.combine(v, correction), 8, target.masses.tolist()
            )
            for key, v in zip(ARMS, estimates, strict=True)
        }
        if perf_counter() - work.started > plan["maximum_seconds_per_trial"]:
            raise ValueError("trial time limit")
        row["status"] = "complete"
    except (ValueError, FloatingPointError, np.linalg.LinAlgError) as exc:
        row.update(failed_stage=stage, error=str(exc))
    row.update(calls=work.total, charges=work.counts)
    return row


def summarize(rows, kind, settings, plan):
    if [r["trial"] for r in rows] != list(range(settings["trials"])):
        raise ValueError("missing or reordered trials")
    complete = [r for r in rows if r["status"] == "complete"]
    summary = dict(completed=len(complete), passed=False)
    if not complete:
        return summary
    for arm in ARMS:
        metrics = [r["assessment"][arm] for r in complete]
        summary[arm] = dict(
            precise=sum(int(v["precision_passed"]) for v in metrics),
            covered=sum(int(v["simultaneous_covered"]) for v in metrics),
            wrong_rejected=sum(int(v["wrong_endpoints_rejected"]) for v in metrics),
        )
    if len(complete) != settings["trials"]:
        return summary
    a, b = (np.sum([r["holdout"][arm] for r in rows], axis=0) for arm in ARMS)
    if (
        a.shape != (99,)
        or b.shape != (99,)
        or not np.isfinite([a, b]).all()
        or np.any(a < 0)
        or np.any(b < 0)
    ):
        raise ValueError("invalid holdout variances")
    ratios = np.divide(b, a, out=np.zeros_like(a), where=a > 0)
    undefined = np.flatnonzero((a == 0) & (b > 0))
    summary.update(
        energy=float(b.sum() / a.sum()) if a.sum() > 0 else None,
        worst=float(ratios.max()) if not len(undefined) else None,
        positive_over_zero=undefined.tolist(),
        passed=bool(
            a.sum() > 0
            and b.sum() <= plan[f"maximum_{kind}_energy_ratio"] * a.sum()
            and np.all(b <= plan["maximum_coordinate_variance_ratio"] * a)
            and summary["within"]["precise"] >= settings["minimum_precision_fraction"] * len(rows)
            and summary["within"]["wrong_rejected"] == len(rows)
        ),
    )
    return summary


def run(store, digest=None):
    settings, plan, p, family = plans()
    saved = None
    if store.compare:
        saved = json.loads(store.read(digest, manifest=True))
        revision = saved["revision"]
    else:
        if digest or (store.root.exists() and any(store.root.iterdir())):
            raise ValueError("new empty study store required")
        if subprocess.check_output(
            [
                "git",
                "status",
                "--porcelain",
                "--untracked-files=all",
                "--",
                "scripts",
                "config",
                "docs/WITHIN_STRATUM_STUDY.md",
            ]
        ):
            raise ValueError("commit design and producer before evaluation")
        revision = parent.fit.producer_revision()
        store.root.mkdir(parents=True, exist_ok=True)

    references, cases = {}, {}
    for key, spec in settings["targets"].items():
        target = parent.FamilyTarget(spec, family)
        truth = target.exact()
        references[key] = parent.storage.truth_check(target, truth, settings)
        cases[key] = target, parent.tail_proposal(), target.integrand(truth)

    start = perf_counter()
    reserve = parent.storage.MAX_RECORD_BYTES + parent.storage.MANIFEST_RESERVE
    summaries, objects, stored, calls = {}, {}, 0, 0
    for case_id, case in cases.items():
        rows = []
        for j in range(settings["trials"]):
            key = f"{case_id}/{j}"
            stop = None
            if saved is not None:
                original = parent.storage.decode(store, saved["objects"][key])
                if original["status"] == "unattempted":
                    stop = original["error"]
                    if stop not in ("storage limit", "aggregate time limit"):
                        raise ValueError("unknown saved stop")
            elif perf_counter() - start >= plan["maximum_seconds_total"]:
                stop = "aggregate time limit"
            elif (
                stored + reserve > plan["maximum_stored_bytes"]
                or shutil.disk_usage(store.root).free - reserve < plan["minimum_free_bytes"]
            ):
                stop = "storage limit"
            if stop:
                row = dict(target=int(case_id), trial=j, status="unattempted", error=stop, calls=0)
            else:
                row = trial(case, settings, plan, p, int(case_id), j)
            body, logical, size = parent.storage.encode(row)
            entry = dict(sha256=store.put(body), logical_sha256=logical, logical_bytes=size)
            if saved is not None and entry != saved["objects"][key]:
                raise ValueError("trial does not reproduce")
            objects[key] = entry
            stored += len(body)
            calls += row["calls"]
            rows.append(
                {k: row[k] for k in ("trial", "status", "assessment", "holdout") if k in row}
            )
            print(key, row["status"], row.get("error", ""), file=sys.stderr, flush=True)
        summaries[case_id] = summarize(rows, settings["targets"][case_id]["kind"], settings, plan)

    manifest = dict(
        revision=revision,
        settings=settings,
        hashes=HASHES,
        source_sha256=sha256(Path(__file__).read_bytes()),
        parent_plan_sha256=parent.PLAN_HASH,
        environment=parent.environment({"plan_version": 2}),
        zlib=zlib.ZLIB_RUNTIME_VERSION,
        references=references,
        objects=objects,
        summaries=summaries,
        calls=calls,
        decision="eligible_for_powered_design"
        if all(s["passed"] for s in summaries.values())
        else "reject",
    )
    payload = json_bytes(manifest)
    if stored + len(payload) > plan["maximum_stored_bytes"]:
        raise ValueError("storage budget exceeded")
    report_id = store.put(payload, manifest=True)
    if store.compare and report_id != digest:
        raise ValueError("manifest does not reproduce")
    store.verify_inventory(
        {("objects", v["sha256"]) for v in objects.values()} | {("manifests", report_id)}
    )
    return dict(
        report_id=report_id,
        decision=manifest["decision"],
        summaries=summaries,
        calls=calls,
        stored_bytes=stored + len(payload),
        seconds=perf_counter() - start,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--store", required=True)
    parser.add_argument("command", choices=("build", "replay"))
    parser.add_argument("digest", nargs="?")
    args = parser.parse_args()
    if bool(args.digest) != (args.command == "replay"):
        parser.error("digest required only for read-only replay")
    socket.socket = socket.create_connection = socket.getaddrinfo = forbid_network
    store = EvidenceStore(args.store, compare=args.command == "replay")
    print(json.dumps(run(store, args.digest), indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
