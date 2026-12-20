"""Describe repeated-fit numerical errors without changing the estimator or its gates."""

import argparse
from collections import defaultdict
import json
from pathlib import Path

import numpy as np

from nfl_value.component_allocation import weighted_total
from nfl_value.ingestion import json_bytes, sha256
from nfl_value.powered_reference import EvidenceStore
from nfl_value.two_level_reference import combine
from scripts import gradient_confirmation as study, independent_coverage as screen
from scripts.analyze_gradient_study import label
from scripts import gradient_error_controls as control

DESIGN = Path("docs/GRADIENT_ERROR_DESIGN.md")
EXPECTED = "a72048f793a8f561ba4a1f4f7dd301431504f5873e1b921fcd2cef1872c077ca"
WIDTH = study.verdict.WIDTH


def distinct_products(values):
    """Mean over ordered pairs, independently of either sample variance."""
    n = len(values)
    if n < 2:
        raise ValueError("at least two independent units required")
    previous = np.cumsum(values[:-1], axis=0)
    return 2 * (previous * values[1:]).sum(axis=0) / (n * (n - 1))


def moments(z):
    z = np.asarray(z, float)
    if z.ndim != 2 or len(z) < 2 or not np.isfinite(z).all():
        raise ValueError("complete finite scramble residuals required")
    return np.stack([z.mean(axis=0), z.var(axis=0, ddof=1) / len(z), distinct_products(z)])


def residuals(total, masses):
    """Invert at truth first, using the *observed* denominator in the residual."""
    masses = np.asarray(masses, float)
    if masses.shape != (3,) or not np.isfinite(masses).all() or np.any(masses <= 0):
        raise ValueError("three known positive masses required")
    expected, den, *_ = screen.parent.family_study.expected_family(8, masses)
    denominator = np.asarray(den)
    ratios = denominator >= 0
    if total.shape != (64, 99) or not np.isfinite(total).all():
        raise ValueError("complete corrected response family required")
    z = total[:, :WIDTH].copy()
    z[:, ~ratios] -= masses
    z[:, ratios] -= expected[ratios] * total[:, denominator[ratios]]
    return z / np.repeat(masses, 25)


def trial(base, correction, masses, assessment):
    total = combine(base, correction)
    if json_bytes(screen.parent.family_study.assess(total, 8, masses)) != json_bytes(assessment):
        raise ValueError("stored assessment disagrees with raw draws")
    checked = screen.invert(base, correction, masses, assessment)
    return dict(
        moments=moments(residuals(total, masses)),
        misses=[v["coordinate"] for v in checked["misses"]],
        marginal=checked["marginal_misses"],
    )


def decomposition(data):
    """Check the signed split and within-scramble identity at each coordinate."""
    x = np.asarray(data, float)
    if (
        x.ndim != 3
        or x.shape[1] != 3
        or len(x) < 2
        or not np.isfinite(x).all()
        or np.any(x[:, 1] < 0)
    ):
        raise ValueError("need finite whole-trial moments")
    errors, variances, within = x.transpose(1, 0, 2)
    mse = np.mean(errors**2, axis=0)
    between = np.var(errors, axis=0, ddof=1)
    reported = variances.mean(axis=0)
    directional = distinct_products(errors)
    gap = mse - reported
    tol = 2e-11 * (mse + reported)
    if (
        np.any(np.abs(errors**2 - variances - within) > 2e-11 * (errors**2 + variances))
        or np.any(np.abs(mse - between - directional) > tol)
        or np.any(np.abs(gap - within.mean(axis=0)) > tol)
    ):
        raise ValueError("second moment identities disagree")
    result = dict(
        mean_error=errors.mean(axis=0),
        mse=mse,
        reported=reported,
        between=between,
        directional=directional,
        variance_gap=between - reported,
        total_gap=gap,
    )
    if not all(np.isfinite(a).all() for a in result.values()):
        raise ValueError("nonfinite second moments")
    return result


def without_each(x):
    """Sum all but one with nonnegative partial sums, avoiding large subtraction."""
    left = np.cumsum(x, axis=0)
    right = np.cumsum(x[::-1], axis=0)[::-1]
    out = np.zeros_like(x)
    out[1:] = left[:-1]
    out[:-1] += right[1:]
    return out


def ratio(a, b):
    return float(a / b) if b > 0 else None


def coordinates(data):
    parts = decomposition(data)
    rows = []
    if len(data) >= 3:
        excluded_mse = without_each(data[:, 0] ** 2)
        excluded_v = without_each(data[:, 1])
    for k, (a, b) in enumerate(zip(parts["mse"], parts["reported"], strict=True)):
        prior, kind, index = label(k)
        limits = None
        if len(data) >= 3 and np.all(excluded_v[:, k] > 0):
            ratios = excluded_mse[:, k] / excluded_v[:, k]
            limits = [float(min(ratios)), float(max(ratios))]
        rows.append(
            dict(
                coordinate=k,
                prior=prior,
                kind=kind,
                contrast=index,
                ratio=ratio(a, b),
                omission_range=limits,
                **{name: float(values[k]) for name, values in parts.items()},
            )
        )
    return rows


def summary(rows):
    groups = {}
    for kind in ("mass", "mean", "lower", "upper"):
        subset = [r for r in rows if r["kind"] == kind]
        ratios = [r["ratio"] for r in subset if r["ratio"] is not None]
        ranges = [r["omission_range"] for r in subset if r["omission_range"] is not None]
        groups[kind] = dict(
            count=len(subset),
            undefined_ratios=len(subset) - len(ratios),
            median=float(np.median(ratios)) if ratios else None,
            undefined_ranges=len(subset) - len(ranges),
            includes_one=sum(lo <= 1 <= hi for lo, hi in ranges),
        )
    return groups


def describe(trials, requested):
    if set(trials) != set(range(requested)):
        raise ValueError("missing trial identity")
    failed = [j for j in sorted(trials) if trials[j] is None]
    done = [j for j in sorted(trials) if trials[j] is not None]
    joint = [j for j in done if trials[j]["misses"]]
    result = dict(
        requested=requested,
        failed=failed,
        completed=len(done),
        joint_hits=len(done) - len(joint),
        marginal_hits=[sum(k not in trials[j]["marginal"] for j in done) for k in range(WIDTH)],
    )
    if len(done) < 2:
        return dict(**result, status="insufficient")
    data = np.stack([trials[j]["moments"] for j in done])
    rows = coordinates(data)
    misses = []
    for pos, j in enumerate(done):
        for k in trials[j]["misses"]:
            values = np.abs(data[:, 0, k])
            ses = np.sqrt(data[:, 1, k])
            others = np.arange(len(done)) != pos
            misses.append(
                dict(
                    trial=j,
                    coordinate=k,
                    error_vs_other_median=ratio(values[pos], np.median(values[others])),
                    se_vs_other_median=ratio(ses[pos], np.median(ses[others])),
                )
            )
    return dict(
        **result, status="descriptive", coordinates=rows, groups=summary(rows), misses=misses
    )


def development():
    store = EvidenceStore("data/derived/independent-training-v1", compare=True)
    original = screen.analysis.analyze(store, screen.REPORT)
    if original["issues"]:
        raise ValueError("expected complete development study")
    objects = json.loads(store.read(screen.REPORT, manifest=True))["objects"]
    cfg, _, _, family, _ = screen.analysis.study.plans()
    cases = {}
    for i in cfg["targets"]:
        values = {arm: {} for arm in screen.analysis.ARMS}
        for j in range(cfg["trials"]):
            row = study.storage.decode(store, objects[f"{i}/{j}"])
            weights = row["mixture_masses"]
            correction = weighted_total(row["correction"], weights)
            anchor, _, fits = screen.quantities(row["coarse"])
            for arm, x in (("physical", anchor), ("gradient", fits.mean(axis=0))):
                values[arm][j] = trial(
                    weighted_total(x, weights), correction, family["masses"], row["assessment"][arm]
                )
        cases[i] = {arm: describe(rows, cfg["trials"]) for arm, rows in values.items()}
        for arm, case in cases[i].items():
            if case["joint_hits"] != original["summaries"][i][arm]["covered"]:
                raise ValueError("original screen coverage differs")
    return dict(scope="consumed_screen", source=screen.REPORT, cases=cases)


def confirmation():
    """No decode or summary before all 112 authenticated batches exist."""
    cfg, _, p, family, hashes = study.inputs()
    batches = study.prefix(study.ROOT, study.LEDGER, hashes, cfg)
    if len(batches) != study.verdict.BATCHES:
        raise ValueError("confirmation pending, no interim diagnostics")
    values = defaultdict(dict)

    def records():
        for i, j, row in study.records(batches, cfg, p, family):
            values[i][j] = (
                trial(*study.core.totals(row), family["masses"], row["assessment"])
                if row["status"] == "complete"
                else None
            )
            yield i, j, row

    decision = study.verdict.report(len(batches), records)
    cases = {}
    for i in study.verdict.TARGETS:
        original = decision["cases"][str(i)]
        case = describe(values[i], study.verdict.N)
        if (
            case["completed"] != original["constructed"]
            or case["failed"] != sorted(map(int, original["failures"]))
            or case["joint_hits"] != original["joint_hits"]
            or case["marginal_hits"] != original["marginal_hits"]
        ):
            raise ValueError("diagnosis conflicts with frozen decision")
        cases[str(i)] = {"gradient": case}
    return dict(
        scope="completed_confirmation",
        source=sha256(study.LEDGER.read_bytes()),
        verdict_sha256=sha256(json_bytes(decision)),
        cases=cases,
    )


def compact(report):
    cases = {}
    for i, arms in report["cases"].items():
        cases[i] = {}
        for arm, case in arms.items():
            selected = {v["coordinate"] for v in case.get("misses", [])}
            if i == "45":
                selected.add(0)
            cases[i][arm] = dict(
                **{k: v for k, v in case.items() if k not in {"coordinates", "marginal_hits"}},
                selected=[r for r in case.get("coordinates", []) if r["coordinate"] in selected],
            )
    return dict(**report, cases=cases, full_sha256=sha256(json_bytes(report)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scope", choices=["development", "confirmation"])
    parser.add_argument("--compact", action="store_true")
    args = parser.parse_args()
    study.parity.offline()
    control_design = sha256(Path("docs/GRADIENT_ERROR_CONTROL.md").read_bytes())
    if (
        sha256(DESIGN.read_bytes()) != EXPECTED
        or control_design != "a0a3774627fb785709383480980e602490002f58a1587424e1d4fcb253945a93"
    ):
        raise ValueError("diagnostic specification changed")
    report = development() if args.scope == "development" else confirmation()
    report.update(
        design=EXPECTED,
        control_design=control_design,
        controls=control.controls(),
        control_code=sha256(Path(control.__file__).read_bytes()),
        code=sha256(Path(__file__).read_bytes()),
        numerical_certified=False,
        ranking_ready=False,
    )
    print(json_bytes(compact(report) if args.compact else report).decode(), end="")
