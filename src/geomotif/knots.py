"""Experimental 3D torus knot centerlines and swept tube sections."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import TYPE_CHECKING

from .spatial import Path3, _cross, _dot, _point, _sub, _unit

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable

    from .spatial import Point3

__all__ = ["TubeSection", "sweep_tube", "torus_knot", "tube_section"]

_WORLD_AXES: tuple[Point3, ...] = ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))


def _winding_angle(turns: int, numerator: int, denominator: int) -> float:
    # Reduce in integer arithmetic to preserve the fractional turn at large windings.
    phase = (turns * numerator) % denominator
    if 2 * phase > denominator:
        phase -= denominator
    return math.tau * (phase / denominator)


def torus_knot(
    p: int,
    q: int,
    *,
    major_radius: float,
    minor_radius: float,
    vertical_radius: float | None = None,
    transform: Callable[[Point3], Point3] | None = None,
) -> Callable[[float], Point3]:
    """Return a period-one torus knot centerline parameterized by turns.

    ``p`` counts turns about the z axis and ``q`` counts turns around the
    torus cross-section. Both are nonzero coprime integers. Negative
    windings reverse the corresponding rotation. At parameter zero the
    curve starts on the outer rim along +x.

    ``major_radius`` is the mean distance to the z axis and ``minor_radius``
    is the radial amplitude. Require ``0 < minor_radius < major_radius``.
    ``vertical_radius`` is the positive z amplitude and defaults to
    ``minor_radius`` for a circular torus cross-section.

    A point ``transform`` can rotate and translate each result. Sampling a
    tube on the returned curve uses the transformed points for its tangent.
    Parameters, radii, and transformed coordinates must be finite.
    """
    if type(p) is not int or type(q) is not int or not p or not q or math.gcd(p, q) != 1:
        raise ValueError(f"p and q must be nonzero coprime integers, got {p!r} and {q!r}")
    if not math.isfinite(major_radius + minor_radius) or not 0 < minor_radius < major_radius:
        raise ValueError(
            "require 0 < minor_radius < major_radius and a finite outer radius, "
            f"got {minor_radius!r} and {major_radius!r}"
        )
    height = minor_radius if vertical_radius is None else vertical_radius
    if not math.isfinite(height) or height <= 0:
        raise ValueError(f"vertical_radius must be positive and finite, got {height!r}")

    def curve(u: float) -> Point3:
        if not math.isfinite(u):
            raise ValueError(f"u must be finite, got {u!r}")
        numerator, denominator = u.as_integer_ratio()
        azimuth = _winding_angle(p, numerator, denominator)
        profile = _winding_angle(q, numerator, denominator)
        radius = major_radius + minor_radius * math.cos(profile)
        point = radius * math.cos(azimuth), radius * math.sin(azimuth), height * math.sin(profile)
        return point if transform is None else _point(transform(point))

    return curve


def _direction(vector: Point3, name: str) -> Point3:
    # Scale before taking the norm to handle large and subnormal components.
    scale = max(map(abs, vector))
    if not math.isfinite(scale) or scale == 0:
        raise ValueError(f"{name} must define a finite nonzero direction")
    x, y, z = vector
    return _unit((x / scale, y / scale, z / scale), name)


@dataclass(frozen=True, slots=True)
class TubeSection:
    """A sampled circular section with an orthonormal frame and a radius.

    Use ``tube_section`` to construct the frame. Reuse a section to draw a
    ring and evaluate rail points without resampling the centerline.
    """

    center: Point3
    tangent: Point3
    x_axis: Point3
    y_axis: Point3
    radius: float

    def point(self, angle: float) -> Point3:
        """Return a point at an angle in radians, from x_axis toward y_axis."""
        if not math.isfinite(angle):
            raise ValueError(f"angle must be finite, got {angle!r}")
        c, s = math.cos(angle), math.sin(angle)
        x, y, z = (
            center + (a * c + b * s) * self.radius
            for center, a, b in zip(self.center, self.x_axis, self.y_axis, strict=True)
        )
        return _point((x, y, z))

    def ring(self, count: int, *, phase: float = 0.0) -> Path3:
        """Return a closed ring of at least three vertices, with phase in radians."""
        if type(count) is not int or count < 3:
            raise ValueError(f"count must be an integer >= 3, got {count!r}")
        if not math.isfinite(phase):
            raise ValueError(f"phase must be finite, got {phase!r}")
        # Reduce before adding vertex offsets so they survive large phases.
        start = math.atan2(math.sin(phase), math.cos(phase))
        return Path3(
            tuple(self.point(start + math.tau * i / count) for i in range(count)), closed=True
        )


def tube_section(
    curve: Callable[[float], Point3],
    u: float,
    *,
    radius: float | Callable[[float], float],
    step: float = 0.001,
    reference: Point3 = (0.0, 0.0, 1.0),
) -> TubeSection:
    """Sample a circular section perpendicular to the curve's centered chord.

    The curve must accept ``u`` and ``u ± step`` and return finite points.
    ``step`` must be positive, finite, and large enough to bracket ``u`` in
    floating point. A zero or nonfinite chord raises ``ValueError``.
    The radius can be constant or a function evaluated once at ``u``. It
    must be finite and nonnegative. A zero radius collapses to the center.

    The frame uses ``x_axis = unit(cross(tangent, reference))`` and
    ``y_axis = cross(x_axis, tangent)``. The reference must be finite and
    nonzero. When the sine of the angle between the directions is at most
    1e-12, use the coordinate axis least aligned with the tangent, breaking
    ties in x, y, z order. The frame can change abruptly near alignment.
    """
    if not math.isfinite(u):
        raise ValueError(f"u must be finite, got {u!r}")
    if not math.isfinite(step) or step <= 0:
        raise ValueError(f"step must be positive and finite, got {step!r}")
    before, after = u - step, u + step
    if not (math.isfinite(before) and math.isfinite(after) and before < u < after):
        raise ValueError(f"step {step!r} must give distinct finite neighbors around u={u!r}")

    axis = _direction(_point(reference), "reference")
    r = radius(u) if callable(radius) else radius
    if not math.isfinite(r) or r < 0:
        raise ValueError(f"radius must be nonnegative and finite at u={u!r}, got {r!r}")

    center = _point(curve(u))
    chord = _sub(_point(curve(after)), _point(curve(before)))
    tangent = _direction(chord, f"curve chord at u={u!r}")
    normal = _cross(tangent, axis)
    if math.hypot(*normal) <= 1e-12:
        least_aligned = min(range(3), key=lambda i: abs(tangent[i]))
        normal = _cross(tangent, _WORLD_AXES[least_aligned])
    # Reconstruct x from y to remove roundoff along a nearly aligned tangent.
    y_axis = _unit(_cross(normal, tangent), "section y axis")
    x_axis = _cross(tangent, y_axis)
    return TubeSection(center, tangent, x_axis, y_axis, r)


def _transport(previous: TubeSection, tangent: Point3) -> Point3:
    # The shortest rotation takes the old tangent a to b. On a vector
    # perpendicular to a it subtracts a multiple of their bisector.
    a, b = previous.tangent, tangent
    cosine = _dot(a, b)
    denom = 1 + cosine
    bisector = (a[0] + b[0], a[1] + b[1], a[2] + b[2])
    x = previous.x_axis
    if denom > 1e-4:
        k = _dot(x, b) / denom
        axis = (x[0] - k * bisector[0], x[1] - k * bisector[1], x[2] - k * bisector[2])
    else:
        # Near a reversal the denominator loses precision. The cross product
        # with the bisector gives the rotation axis without subtracting
        # products of nearly parallel unit vectors.
        normal = _cross(a, bisector)
        sine = math.hypot(*normal)
        if sine == 0:
            raise ValueError("successive tangents reverse direction, use closer samples")
        normal = _direction(normal, "rotation axis")
        turn = _cross(normal, x)
        along = _dot(normal, x) * (1 - cosine)
        axis = (
            cosine * x[0] + sine * turn[0] + along * normal[0],
            cosine * x[1] + sine * turn[1] + along * normal[1],
            cosine * x[2] + sine * turn[2] + along * normal[2],
        )
    y = _unit(_cross(axis, b), "transported y axis")
    return _cross(b, y)


def _orient(section: TubeSection, x: Point3) -> TubeSection:
    y = _cross(x, section.tangent)
    return TubeSection(section.center, section.tangent, x, y, section.radius)


def sweep_tube(
    curve: Callable[[float], Point3],
    parameters: Iterable[float],
    *,
    radius: float | Callable[[float], float],
    step: float = 0.001,
    reference: Point3 = (0.0, 0.0, 1.0),
    closed: bool = False,
) -> tuple[TubeSection, ...]:
    """Carry a circular section along a curve without flipping at a vertical tangent.

    The first section uses the reference direction as in `tube_section`.
    Each successive pair of tangents determines a shortest rotation that
    transports the rail angles. Sample in path order, with at least two
    sections and no reversal of consecutive tangents. The curve must be
    defined at each sample and its neighbors at ±step.

    For a loop, use `closed=True` and give at least three samples, omitting
    the duplicated end. Parallel transport around a loop can leave a net
    rotation. Distribute the smallest correcting twist by chord length,
    including the closing interval, so a rail continues across the seam.
    """
    sections: list[TubeSection] = []
    for u in parameters:
        section = tube_section(curve, u, radius=radius, step=step, reference=reference)
        if sections:
            section = _orient(section, _transport(sections[-1], section.tangent))
        sections.append(section)
    if len(sections) < (3 if closed else 2):
        raise ValueError("a sweep needs two sections, or three for a loop")
    if not closed:
        return tuple(sections)

    first, last = sections[0], sections[-1]
    if first.center == last.center:
        raise ValueError("omit the repeated end of a closed sweep")
    back = _transport(last, first.tangent)
    twist = math.atan2(_dot(first.x_axis, _cross(back, first.tangent)), _dot(first.x_axis, back))
    distances = [0.0]
    for i in range(1, len(sections)):
        length = math.dist(sections[i - 1].center, sections[i].center)
        distances.append(distances[-1] + length)
    perimeter = distances[-1] + math.dist(last.center, first.center)
    if not math.isfinite(perimeter) or perimeter <= 0:
        raise ValueError("closed sweep must have a finite positive length")
    for i in range(1, len(sections)):
        section = sections[i]
        angle = twist * (distances[i] / perimeter)
        c, s = math.cos(angle), math.sin(angle)
        x, y = section.x_axis, section.y_axis
        axis = (c * x[0] + s * y[0], c * x[1] + s * y[1], c * x[2] + s * y[2])
        sections[i] = _orient(section, axis)
    return tuple(sections)
