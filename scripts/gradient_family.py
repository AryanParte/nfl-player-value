"""Analytic density and gradient on the same physical nodes of a synthetic family."""

import numpy as np
from scipy.special import logsumexp, stdtr

from scripts.posterior_gradient import affine_controls


class GradientFamily:
    def __init__(self, target, truth, amplitude):
        if len(truth) != 3 or not np.isfinite(amplitude) or abs(amplitude) >= 1:
            raise ValueError("three priors and positive surrogate required")
        self.target = target
        self.amplitude = amplitude
        self.blocks = [{k: np.asarray(v, float) for k, v in t.items()} for t in truth]
        self.inverse_cov = np.linalg.inv(target.covariances)
        self.constants = (
            np.log(target.probabilities)
            - 2 * np.log(2 * np.pi)
            - np.log(np.linalg.det(target.covariances)) / 2
        )

    def log_and_score(self, x, z, b):
        t = self.target
        diff = z[:, None, :] - t.means[None, :, :] - t.shifts[b] * t.direction
        grad = -np.einsum("nki,kij->nkj", diff, self.inverse_cov)
        logits = self.constants + 0.5 * np.sum(diff * grad, axis=2)
        log_density = logsumexp(logits, axis=1)
        score = np.sum(np.exp(logits - log_density[:, None])[:, :, None] * grad, axis=1)
        # Unit determinant shear. Pull the latent derivative back to x.
        if t.specification["kind"] == "curved":
            score[:, ::2] -= t.specification["curvature"] * np.cos(x[:, ::2]) * score[:, 1::2]
        angle = x.sum(axis=1)
        perturbation = self.amplitude * np.sin(angle)
        score += (self.amplitude * np.cos(angle) / (1 + perturbation))[:, None]
        return log_density + np.log(t.masses[b]) + np.log1p(perturbation), score

    def evaluate(self, x, logq):
        t = self.target
        z = t.inverse(x)
        loc = z @ t.contrasts.T
        scale = np.sqrt(t.noise)
        blocks, wrong, controls = [], [], []
        for b, truth in enumerate(self.blocks):
            log_target, g = self.log_and_score(x, z, b)
            mass = np.exp(log_target - logq)
            blocks.append(
                mass[:, None]
                * np.column_stack(
                    (
                        np.ones(len(x)),
                        (loc - truth["mean"]) / truth["sd"],
                        stdtr(t.df, (truth["low"] - loc) / scale),
                        stdtr(t.df, (truth["high"] - loc) / scale),
                    )
                )
            )
            wrong.append(
                mass[:, None]
                * stdtr(t.df, (truth["high"] + t.family["wrong_endpoint_shift"] - loc) / scale)
            )
            controls.append(affine_controls(x, g, mass, np.zeros(4)))
        y, h = np.column_stack(blocks + wrong), np.column_stack(controls)
        if (
            y.shape != (len(x), 99)
            or h.shape != (len(x), 60)
            or not np.isfinite(y).all()
            or not np.isfinite(h).all()
        ):
            raise ValueError("incomplete joint analytic evaluation")
        return y, h
