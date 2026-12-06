"""Forward and bounded numerical inverse kinematics in pallet scene coordinates."""
from dataclasses import dataclass
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation


@dataclass(frozen=True)
class Pose:
    position: np.ndarray
    rotation: Rotation


def pose(xyz, degrees=(0, 0, 0)):
    return Pose(np.asarray(xyz, dtype=float), Rotation.from_euler('xyz', degrees, degrees=True))


def compose(a, b):
    return Pose(a.position + a.rotation.apply(b.position), a.rotation * b.rotation)


class Kinematics:
    def __init__(self, model, base, tcp):
        self.model, self.base, self.tcp = model, base, tcp
        self.low, self.high = np.deg2rad(model.limits).T
        self.axes = np.asarray(model.axes)
        self.offsets = np.asarray(model.offsets)

    def forward(self, joints):
        current = self.base
        frames = [current]
        for offset, axis, angle in zip(self.offsets, self.axes, joints):
            current = Pose(current.position + current.rotation.apply(offset),
                           current.rotation * Rotation.from_rotvec(axis * angle))
            frames.append(current)
        return frames, compose(current, self.tcp)

    def solutions(self, target, seed, alternatives=False):
        def residual(joints):
            _, actual = self.forward(joints)
            return np.r_[(actual.position - target.position) / 250,
                         (target.rotation.inv() * actual.rotation).as_rotvec()]

        if np.linalg.norm(target.position - self.base.position) > (
                np.linalg.norm(self.offsets, axis=1).sum() + np.linalg.norm(self.tcp.position)):
            raise ValueError('Target is outside robot reach.')
        home = np.deg2rad(self.model.home)
        guesses = [seed, home, home * -.7, (self.low + self.high) / 2]
        if alternatives:
            mirror = np.asarray(seed) * (1, -1, -1, 1, -1, 1)
            wrist_flip = np.array((0, 0, 0, np.pi, 0, np.pi))
            guesses.extend((mirror, seed + wrist_flip, seed - wrist_flip, home + wrist_flip,
                            mirror - wrist_flip, home * -.7 + wrist_flip))
        emitted = []
        for guess in guesses:
            solved = least_squares(residual, np.clip(guess, self.low, self.high),
                                   bounds=(self.low, self.high), max_nfev=65, ftol=1e-5, gtol=1e-5)
            if np.linalg.norm(solved.fun[:3]) < .007 and np.linalg.norm(solved.fun[3:]) < .012:
                sigma = np.linalg.svd(solved.jac, compute_uv=False)[-1]
                warning = ('Near a kinematic singularity' if sigma < .013 else
                           'Near a joint limit' if np.min(np.minimum(solved.x - self.low, self.high - solved.x)) < .035
                           else '')
                if not any(np.linalg.norm(solved.x - previous) < .025 for previous in emitted):
                    emitted.append(solved.x)
                    yield solved.x, warning
        if not emitted:
            raise ValueError('Pose is unreachable within the configured joint limits.')

    def inverse(self, target, seed):
        return next(self.solutions(target, seed))
