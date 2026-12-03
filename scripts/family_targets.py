"""Prospectively specified full-family analytic targets; no football inputs."""

import numpy as np
from scipy.integrate import quad
from scipy.optimize import brentq
from scipy.special import logsumexp, stdtr
from scipy.stats import multivariate_normal, norm, t

from nfl_value.mode_preflight import FreshCurvedTarget, FreshMixtureTarget
from nfl_value.tail_controls import tail_proposal


class FamilyTarget:
    def __init__(self, specification, family):
        self.specification, self.family = specification, family
        self.means = np.asarray(specification["means"], float)
        self.covariances = np.asarray(specification["covariances"], float)
        self.probabilities = np.asarray(specification["probabilities"], float)
        self.contrasts = np.asarray(family["contrasts"], float)
        self.noise = np.asarray(family["noise"], float)
        self.shifts = np.asarray(family["shifts"], float)
        self.masses = np.asarray(family["masses"], float)
        self.direction = np.asarray(family["shift_direction"], float)
        self.df = family["df"]
        if (
            self.means.ndim != 2
            or self.means.shape[1] != 4
            or self.covariances.shape != (len(self.means), 4, 4)
            or self.probabilities.shape != (len(self.means),)
            or self.contrasts.ndim != 2
            or self.contrasts.shape[1] != 4
            or self.noise.shape != (len(self.contrasts),)
            or self.masses.shape != self.shifts.shape
            or self.direction.shape != (4,)
            or not all(
                np.isfinite(x).all()
                for x in (
                    self.means,
                    self.covariances,
                    self.probabilities,
                    self.contrasts,
                    self.noise,
                    self.shifts,
                    self.masses,
                    self.direction,
                )
            )
            or np.any(self.noise <= 0)
            or np.any(self.masses <= 0)
            or np.any(self.probabilities <= 0)
            or not np.isclose(self.probabilities.sum(), 1)
            or self.df <= 2
            or self.shifts[0] != 0
            or self.masses[0] != 1
        ):
            raise ValueError("complete finite analytic family specification required")
        for covariance in self.covariances:
            np.linalg.cholesky(covariance)

    def inverse(self, points):
        z = np.atleast_2d(points).astype(float).copy()
        if self.specification["kind"] == "curved":
            z[:, 1] -= self.specification["curvature"] * np.sin(z[:, 0])
            z[:, 3] -= self.specification["curvature"] * np.sin(z[:, 2])
        return z

    def latent_logpdf(self, z, block):
        return logsumexp(
            np.stack(
                [
                    np.log(p)
                    + np.atleast_1d(
                        multivariate_normal.logpdf(
                            z, mean=mean + self.shifts[block] * self.direction, cov=covariance
                        )
                    )
                    for p, mean, covariance in zip(self.probabilities, self.means, self.covariances)
                ]
            ),
            axis=0,
        ) + np.log(self.masses[block])

    def logpdf(self, points):
        return self.latent_logpdf(self.inverse(points), 0)

    def moments(self, block):
        means = (self.means + self.shifts[block] * self.direction) @ self.contrasts.T
        variances = np.array(
            [np.einsum("ij,jk,ik->i", self.contrasts, c, self.contrasts) for c in self.covariances]
        )
        mean = self.probabilities @ means
        variance = self.probabilities @ (variances + (means - mean) ** 2)
        return means, variances, mean, np.sqrt(variance + self.noise * self.df / (self.df - 2))

    def cdf(self, value, block, column, *, reverse=False):
        means, variances, _, _ = self.moments(block)
        noise = np.sqrt(self.noise[column])
        total = 0.0
        for probability, mean, variance in zip(self.probabilities, means, variances):
            if reverse:
                integrand = lambda z: (
                    t.pdf(z, self.df)
                    * norm.cdf((value - mean[column] - noise * z) / np.sqrt(variance[column]))
                )
                integral = quad(integrand, -np.inf, np.inf, epsabs=1e-11, epsrel=1e-11)[0]
            else:
                integrand = lambda z: (
                    norm.pdf(z)
                    * stdtr(self.df, (value - mean[column] - np.sqrt(variance[column]) * z) / noise)
                )
                integral = quad(integrand, -10, 10, epsabs=1e-11, epsrel=1e-11)[0]
            total += probability * integral
        return float(total)

    def exact(self):
        result = []
        for b in range(len(self.shifts)):
            _, _, mean, sd = self.moments(b)
            block = dict(mean=mean.tolist(), sd=sd.tolist())
            for label, probability in (("low", 0.025), ("high", 0.975)):
                block[label] = [
                    brentq(lambda q: self.cdf(q, b, j) - probability, -40, 40, xtol=1e-11)
                    for j in range(len(self.contrasts))
                ]
            result.append(block)
        return result

    def integrand(self, truths):
        truths = [{k: np.asarray(v, float) for k, v in truth.items()} for truth in truths]

        def evaluate(points, logq):
            z = self.inverse(points)
            location = z @ self.contrasts.T
            blocks, wrong = [], []
            for b, truth in enumerate(truths):
                mass = np.exp(self.latent_logpdf(z, b) - logq)
                blocks.append(
                    mass[:, None]
                    * np.column_stack(
                        [
                            np.ones(len(points)),
                            (location - truth["mean"]) / truth["sd"],
                            stdtr(self.df, (truth["low"] - location) / np.sqrt(self.noise)),
                            stdtr(self.df, (truth["high"] - location) / np.sqrt(self.noise)),
                        ]
                    )
                )
                wrong.append(
                    mass[:, None]
                    * stdtr(
                        self.df,
                        (truth["high"] + self.family["wrong_endpoint_shift"] - location)
                        / np.sqrt(self.noise),
                    )
                )
            return np.column_stack([*blocks, *wrong])

        return evaluate


def fixture(index, plan, parent):
    if index in (16, 17):
        spec = parent["fresh_targets"][str(index)]
        target = (FreshCurvedTarget if spec["kind"] == "curved" else FreshMixtureTarget)(spec)
        truth = {k: v.tolist() for k, v in target.exact().items()}
        return (
            target,
            tail_proposal(),
            [truth],
            [1.0],
            target.integrand({k: np.asarray(v) for k, v in truth.items()}),
        )
    if index not in (18, 19):
        raise ValueError("unknown frozen family target")
    target = FamilyTarget(plan["new_targets"][str(index)], plan["family"])
    truths = target.exact()
    return target, tail_proposal(), truths, target.masses.tolist(), target.integrand(truths)
