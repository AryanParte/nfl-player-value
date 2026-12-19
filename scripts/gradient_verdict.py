"""Predeclared coverage decision for the eight-case four-fit experiment."""

from scipy.stats import beta, binom

from scripts.independent_power import BATCH, CASES, WIDTH, design

TARGETS = tuple(range(42, 42 + CASES))
N = design()["selected"]["trials_per_case"]
BATCHES = CASES * N // BATCH


def identities(index):
    if type(index) is not int or not 0 <= index < BATCHES:
        raise ValueError("invalid batch number")
    block, case = divmod(index, CASES)
    return TARGETS[case], range(block * BATCH, (block + 1) * BATCH)


def compact(row):
    if row["status"] in ("failed", "unattempted") and row.get("error"):
        return dict(status=row["status"], error=row["error"], stage=row.get("stage"))
    if row["status"] != "complete":
        raise ValueError("unknown construction status")
    result = row["assessment"]
    joint = result["covered"]
    marginal = result["marginal_covered"]
    precise, rejected = result["precision_passed"], result["wrong_endpoints_rejected"]
    if (
        len(joint) != WIDTH
        or len(marginal) != WIDTH
        or any(type(v) is not bool for v in [*joint, *marginal, precise, rejected])
        or all(joint) is not result["simultaneous_covered"]
    ):
        raise ValueError("incomplete or inconsistent coverage family")
    return dict(
        status="complete", joint=joint, marginal=marginal, precise=precise, rejected=rejected
    )


def decide_case(trials):
    if set(trials) != set(range(N)):
        raise ValueError("complete requested denominator required")
    done = [r for r in trials.values() if r["status"] == "complete"]
    joint = sum(all(r["joint"]) for r in done)
    precise = sum(r["precise"] for r in done)
    rejected = sum(r["rejected"] for r in done)
    marginal = [sum(r["marginal"][k] for r in done) for k in range(WIDTH)]
    lower = float(beta.ppf(0.05, joint, N - joint + 1)) if joint else 0.0
    tail = float(binom.cdf(joint, N, 0.95))
    tails = binom.cdf(marginal, N, 0.95).tolist()
    flags = [i for i, t in enumerate(tails) if t < 0.01 / (CASES * WIDTH)]
    gates = dict(
        complete=len(done) == N,
        negative_controls=rejected == N,
        precision=10 * precise >= 9 * N,
        lower_bound=lower >= 0.90,
        joint_tail=tail >= 0.01 / CASES,
        marginal_tails=not flags,
    )
    return dict(
        requested=N,
        constructed=len(done),
        precise=precise,
        rejected=rejected,
        joint_hits=joint,
        joint_rate=joint / N,
        joint_lower=lower,
        joint_tail=tail,
        marginal_hits=marginal,
        marginal_tails=tails,
        marginal_flags=flags,
        simultaneous_misses=[N - sum(r["joint"][k] for r in done) for k in range(WIDTH)],
        failures={str(j): v for j, v in trials.items() if v["status"] != "complete"},
        gates=gates,
        passed=all(gates.values()),
    )


def report(count, records):
    """Never even read assessment data on a partial prefix."""
    if type(count) is not int or not 0 <= count <= BATCHES:
        raise ValueError("invalid verified prefix")
    progress = dict(
        batches=count,
        recorded=count * BATCH,
        requested=CASES * N,
        numerical_certified=False,
        ranking_ready=False,
    )
    if count < BATCHES:
        return dict(**progress, decision="pending")
    by_case = {i: {} for i in TARGETS}
    for i, j, row in records():
        if i not in by_case or j in by_case[i]:
            raise ValueError("unexpected case or repeated trial")
        by_case[i][j] = compact(row)
    cases = {str(i): decide_case(trials) for i, trials in by_case.items()}
    passed = all(c["passed"] for c in cases.values())
    return dict(**progress, cases=cases, decision="transfer_study_only" if passed else "reject")
