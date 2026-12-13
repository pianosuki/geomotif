"""Experimental camera travel along open paths and closed curves.

A rail samples a polyline by distance. The caller chooses when to reach each
distance. A pose also works on its own for turns made with the eye at rest.
"""

from __future__ import annotations

import math
from bisect import bisect_right
from dataclasses import dataclass, field
from itertools import pairwise
from typing import TYPE_CHECKING, Self

from .knots import sweep_tube
from .spatial import CameraPose, _cross, _dot, _mix, _unit

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable
    from fractions import Fraction

    from .spatial import Point3

__all__ = ["CameraRail", "interpolate_pose"]


def _hand(pose: CameraPose) -> int:
    return 1 if _dot(_cross(pose.right, pose.vertical), pose.forward) > 0 else -1


def _check_pair(a: CameraPose, b: CameraPose) -> None:
    if a.orthographic != b.orthographic:
        raise ValueError("both cameras must use the same projection")
    if _hand(a) != _hand(b):
        raise ValueError("a rotation cannot change camera handedness")


def _turn(a: CameraPose, b: CameraPose) -> tuple[Point3, float]:
    # The rotation takes a's axes to b's even when both bases are reflected.
    axes = ((a.right, b.right), (a.vertical, b.vertical), (a.forward, b.forward))
    m = [[sum(end[i] * start[j] for start, end in axes) for j in range(3)] for i in range(3)]
    trace = m[0][0] + m[1][1] + m[2][2]
    skew = (m[2][1] - m[1][2], m[0][2] - m[2][0], m[1][0] - m[0][1])
    # Recover a scaled quaternion. Near a half turn the skew part can vanish,
    # so use its largest diagonal component to recover the axis instead.
    if trace >= 0:
        vector, scalar = skew, 1 + trace
    else:
        i = max(range(3), key=lambda j: m[j][j])
        v = [m[i][j] + m[j][i] for j in range(3)]
        v[i] = 1.0 + 2.0 * m[i][i] - trace
        vector = (v[0], v[1], v[2])
        scalar = skew[i]
        if scalar < 0:
            vector, scalar = (-v[0], -v[1], -v[2]), -scalar
    norm = math.hypot(*vector)
    if norm == 0:
        return (1.0, 0.0, 0.0), 0.0
    return _unit(vector, "rotation axis"), 2 * math.atan2(norm, scalar)


def _rotate(v: Point3, axis: Point3, c: float, s: float) -> Point3:
    cross = _cross(axis, v)
    scale = (1 - c) * _dot(axis, v)
    x, y, z = (
        c * coordinate + s * turn + scale * row
        for coordinate, turn, row in zip(v, cross, axis, strict=True)
    )
    return x, y, z


def _positive(a: float, b: float, u: float) -> float:
    # Start from the closer endpoint to keep a tiny positive lens setting
    # from rounding to zero when interpolating between very different scales.
    return a + (b - a) * u if u <= 0.5 else b + (a - b) * (1 - u)


def _fraction(u: float | Fraction) -> float:
    if isinstance(u, bool) or not 0 <= u <= 1:
        raise ValueError("progress must be a fraction from 0 to 1")
    return float(u)


def interpolate_pose(start: CameraPose, end: CameraPose, u: float | Fraction) -> CameraPose:
    """Move the eye linearly and turn the camera through the shortest rotation.

    At progress 0 and 1 the exact endpoint poses are returned. Focal length
    and near distance change linearly. The orientations must have the same
    handedness and projection type. At exactly 180 degrees the largest axis
    component is positive, with ties resolved in x, y, z order. Insert a
    waypoint to choose the other direction or to turn more than half a lap.
    """
    u = _fraction(u)
    _check_pair(start, end)
    if u == 0:
        return start
    if u == 1:
        return end
    if start == end:
        return start
    axis, angle = _turn(start, end)
    c, s = math.cos(u * angle), math.sin(u * angle)
    right = _rotate(start.right, axis, c, s)
    vertical = _rotate(start.vertical, axis, c, s)
    forward = _rotate(start.forward, axis, c, s)
    return CameraPose(
        eye=start.eye if start.eye == end.eye else _mix(start.eye, end.eye, u),
        right=right,
        vertical=vertical,
        forward=forward,
        near=_positive(start.near, end.near, u),
        focal=_positive(start.focal, end.focal, u),
        orthographic=start.orthographic,
    )


@dataclass(frozen=True, slots=True)
class CameraRail:
    """A polyline of oriented views with progress measured by chord length.

    Supply at least two poses. For a closed loop supply at least three and
    omit the duplicate endpoint. Consecutive eyes must be distinct. For a
    turn in place use `interpolate_pose` directly.
    """

    poses: tuple[CameraPose, ...]
    closed: bool = False
    _distances: tuple[float, ...] = field(init=False, repr=False, compare=False)

    def __post_init__(self) -> None:
        if type(self.closed) is not bool:
            raise TypeError("closed must be a bool")
        poses = tuple(self.poses)
        if len(poses) < (3 if self.closed else 2):
            raise ValueError("a rail needs two poses or three for a loop")
        if not all(isinstance(pose, CameraPose) for pose in poses):
            raise TypeError("each waypoint must be a CameraPose")
        distances = [0.0]
        for a, b in pairwise(poses + poses[:1] if self.closed else poses):
            _check_pair(a, b)
            distance = distances[-1] + math.dist(a.eye, b.eye)
            if not distances[-1] < distance < math.inf:
                raise ValueError("each segment must add a finite positive distance")
            distances.append(distance)
        object.__setattr__(self, "poses", poses)
        object.__setattr__(self, "_distances", tuple(distances))

    @property
    def length(self) -> float:
        """Total world distance along the polyline, including the closing edge."""
        return self._distances[-1]

    def at(self, u: float | Fraction) -> CameraPose:
        """Sample a fraction of the rail from 0 to 1, in either playback direction."""
        distance = _fraction(u) * self.length
        if distance >= self.length:
            return self.poses[0 if self.closed else -1]
        index = bisect_right(self._distances, distance) - 1
        start, end = self._distances[index], self._distances[index + 1]
        a, b = self.poses[index], self.poses[(index + 1) % len(self.poses)]
        return interpolate_pose(a, b, (distance - start) / (end - start))

    @classmethod
    def from_curve(
        cls,
        curve: Callable[[float], Point3],
        parameters: Iterable[float],
        *,
        up: Point3 = (0.0, 1.0, 0.0),
        closed: bool = False,
        step: float = 0.001,
        focal: float = 1.0,
        near: float = 0.16,
        orthographic: bool = False,
    ) -> Self:
        """Look along a curve and carry the horizon through vertical turns.

        `up` guides the first pose. The parallel transport in `sweep_tube`
        chooses the following orientations and distributes residual roll
        around a closed loop. The curve must accept each parameter and its
        neighbors at ±step. Supply strictly increasing or decreasing
        parameters. The camera faces the direction of travel. Sample densely
        enough to avoid tangent reversals and keep the chords close to the curve.
        """
        samples = tuple(parameters)
        descending = len(samples) > 1 and samples[1] < samples[0]
        if any(a == b or (b < a) != descending for a, b in pairwise(samples)):
            raise ValueError("camera parameters must be strictly increasing or decreasing")

        def reverse(u: float) -> Point3:
            return curve(-u)

        sections = sweep_tube(
            reverse if descending else curve,
            (-u for u in samples) if descending else samples,
            step=step,
            reference=up,
            radius=0.0,
            closed=closed,
        )
        # A tube's x axis is tangent cross up. The camera uses up cross forward.
        poses = tuple(
            CameraPose(
                eye=section.center,
                right=(-section.x_axis[0], -section.x_axis[1], -section.x_axis[2]),
                vertical=section.y_axis,
                forward=section.tangent,
                near=near,
                focal=focal,
                orthographic=orthographic,
            )
            for section in sections
        )
        return cls(poses, closed=closed)
