"""Experimental 3D wire geometry with a mathematical, y-up image plane.

Lift any planar design, make a still with the existing exporters, or follow
individual edges through a moving camera. The same world can serve all three.
The default eye looks along positive z, so a point to the right stays right.
All angles are in radians.
"""

from __future__ import annotations

import math
import sys
from bisect import bisect_right
from dataclasses import dataclass, field
from itertools import pairwise
from types import MappingProxyType
from typing import TYPE_CHECKING, Literal, NamedTuple

from .core.types import EMPTY_META, Design, Path, select_styles

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator, Mapping

    from .core.types import Point

__all__ = [
    "Camera",
    "CameraPose",
    "Design3",
    "Path3",
    "Point3",
    "ProjectedEdge",
    "ProjectedPoint",
    "lift",
]

type Point3 = tuple[float, float, float]


def _point(value: Point3) -> Point3:
    try:
        x, y, z = value
    except (TypeError, ValueError):
        raise TypeError(f"expected an (x, y, z) triple, got {value!r}") from None
    result = float(x), float(y), float(z)
    if not all(map(math.isfinite, result)):
        raise ValueError(f"coordinates must be finite, got {value!r}")
    return result


def _sub(a: Point3, b: Point3) -> Point3:
    return a[0] - b[0], a[1] - b[1], a[2] - b[2]


def _dot(a: Point3, b: Point3) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _cross(a: Point3, b: Point3) -> Point3:
    x, y, z = a
    r, s, t = b
    return y * t - z * s, z * r - x * t, x * s - y * r


def _unit(v: Point3, name: str) -> Point3:
    length = math.hypot(*v)
    if not sys.float_info.min <= length <= sys.float_info.max:
        # The length of a finite vector can overflow or round to a
        # subnormal even when its direction is well defined.
        largest = max(map(abs, v))
        if largest == 0 or not math.isfinite(largest):
            raise ValueError(f"{name} must define a finite nonzero direction")
        v = v[0] / largest, v[1] / largest, v[2] / largest
        length = math.hypot(*v)
    return v[0] / length, v[1] / length, v[2] / length


def _mix(a: Point3, b: Point3, u: float) -> Point3:
    v = 1 - u
    return v * a[0] + u * b[0], v * a[1] + u * b[1], v * a[2] + u * b[2]


@dataclass(frozen=True, slots=True)
class Path3:
    """A 3D polyline with the same implicit closing edge as a planar path."""

    points: tuple[Point3, ...]
    closed: bool = False

    def __post_init__(self) -> None:
        object.__setattr__(self, "points", tuple(map(_point, self.points)))

    def _vertices(self) -> tuple[Point3, ...]:
        if self.closed and len(self.points) > 2:
            return (*self.points, self.points[0])
        return self.points

    @property
    def length(self) -> float:
        """Return the world length, counting each edge once."""
        return math.fsum(math.dist(a, b) for a, b in pairwise(self._vertices()))

    def resampled(self, count: int) -> Path3:
        """Place vertices at equal world distances, including both ends of an open path."""
        if type(count) is not int or count < 1:
            raise ValueError(f"count must be a positive integer, got {count!r}")
        points = self._vertices()
        if not points:
            raise ValueError("cannot resample an empty path")
        lengths = [0.0]
        for a, b in pairwise(points):
            lengths.append(lengths[-1] + math.dist(a, b))
        total = lengths[-1]
        if not math.isfinite(total):
            raise ValueError("path length exceeds finite range, rescale the coordinates")
        loop = self.closed and len(self.points) > 2
        divisions = count if loop else max(1, count - 1)

        def sample(i: int) -> Point3:
            if not i or not total:
                return points[0]
            if i == divisions:
                return points[-1]
            distance = (i / divisions) * total
            # Skip repeated vertices without assigning them travel time.
            j = bisect_right(lengths, distance)
            if j == len(points):
                return points[-1]
            u = (distance - lengths[j - 1]) / (lengths[j] - lengths[j - 1])
            return _mix(points[j - 1], points[j], u)

        return Path3(tuple(map(sample, range(count))), loop and count > 2)


@dataclass(frozen=True, slots=True)
class Design3:
    """Immutable 3D paths and loose points with optional source styles."""

    paths: tuple[Path3, ...] = ()
    points: tuple[Point3, ...] = ()
    meta: Mapping[str, object] = EMPTY_META

    def __post_init__(self) -> None:
        paths = tuple(self.paths)
        if not all(isinstance(p, Path3) for p in paths):
            raise TypeError("Design3 paths must be Path3 values")
        object.__setattr__(self, "paths", paths)
        object.__setattr__(self, "points", tuple(map(_point, self.points)))
        object.__setattr__(self, "meta", MappingProxyType(dict(self.meta)))

    def transformed(self, transform: Callable[[Point3], Point3]) -> Design3:
        """Transform each vertex in place order, preserving paths and styles."""
        return Design3(
            tuple(Path3(tuple(map(transform, p.points)), p.closed) for p in self.paths),
            tuple(map(transform, self.points)),
            self.meta,
        )


def lift(
    design: Design,
    *,
    plane: Literal["xy", "xz", "yz"] = "xy",
    height: float | Callable[[int, float], float] = 0.0,
) -> Design3:
    """Place a planar design in a coordinate plane and offset the unused axis.

    A callable height receives the path index and the vertex fraction along
    that path. Fractions use input sample order, preserving a parametric
    motif's clock even when its segments have unequal lengths. A closed
    loop omits the repeated endpoint. Loose points follow the paths as
    individual one-vertex strokes at fraction zero.
    """
    if plane not in ("xy", "xz", "yz"):
        raise ValueError(f"expected plane 'xy', 'xz' or 'yz', got {plane!r}")

    def position(point: Point, index: int, u: float) -> Point3:
        a, b = point
        h = height(index, u) if callable(height) else height
        if plane == "xy":
            return a, b, h
        if plane == "xz":
            return a, h, b
        return h, a, b

    paths = []
    for i, path in enumerate(design.paths):
        n = len(path)
        intervals = n if path.closed and n > 2 else max(1, n - 1)
        paths.append(
            Path3(tuple(position(p, i, k / intervals) for k, p in enumerate(path)), path.closed)
        )
    loose = tuple(position(p, len(paths) + i, 0.0) for i, p in enumerate(design.points))
    return Design3(tuple(paths), loose, design.meta)


class ProjectedPoint(NamedTuple):
    """Image-plane location, camera depth and image units per transverse world unit."""

    x: float
    y: float
    depth: float
    scale: float


class ProjectedEdge(NamedTuple):
    """A clipped segment retaining its original path and edge indices."""

    path_index: int
    edge_index: int
    start: ProjectedPoint
    end: ProjectedPoint


class _Projection:
    """Projection and clipping depend only on the eye, lens and three axes."""

    __slots__ = ()

    eye: Point3
    right: Point3
    vertical: Point3
    forward: Point3
    near: float
    focal: float
    orthographic: bool

    def pose(self) -> CameraPose:
        """Freeze the oriented axes without rebuilding them from a target point."""
        return CameraPose(
            eye=self.eye,
            right=self.right,
            vertical=self.vertical,
            forward=self.forward,
            near=self.near,
            focal=self.focal,
            orthographic=self.orthographic,
        )

    def _view(self, p: Point3) -> Point3:
        offset = _sub(p, self.eye)
        view = _dot(offset, self.right), _dot(offset, self.vertical), _dot(offset, self.forward)
        # A nonfinite depth must fail before clipping can mistake it for hidden geometry.
        if not all(map(math.isfinite, view)):
            raise ValueError("camera coordinates outside finite range, rescale the geometry")
        return view

    def _screen(self, p: Point3) -> ProjectedPoint:
        x, y, z = p
        scale = self.focal if self.orthographic else self.focal / z
        point = ProjectedPoint(x * scale, y * scale, z, scale)
        if not all(map(math.isfinite, point)) or scale <= 0:
            raise ValueError("projection outside finite range, rescale the geometry or lens")
        return point

    def project_point(self, point: Point3) -> ProjectedPoint | None:
        """Return a point with depth and scale, or None behind the near plane."""
        p = self._view(_point(point))
        return self._screen(p) if p[2] >= self.near else None

    def unproject(self, point: Point, *, depth: float) -> Point3:
        """Construct a world point on this sight line, including the near plane.

        Round toward the visible side if the world coordinates lose a few
        bits at the plane. Raise ValueError if the depth cannot be recovered
        to within one part in a billion or eight ulps, whichever is greater.
        Each image coordinate must round-trip to within one part in a
        billion or 1e-9 image units, whichever is greater.
        """
        if depth < self.near or not math.isfinite(depth):
            raise ValueError(f"depth must be finite and at least {self.near}, got {depth!r}")
        x, y = point
        factor = (1.0 if self.orthographic else depth) / self.focal

        def coord(i: int) -> float:
            return (
                self.eye[i]
                + self.forward[i] * depth
                + factor * (self.right[i] * x + self.vertical[i] * y)
            )

        result = _point((coord(0), coord(1), coord(2)))
        view = self._view(result)
        actual = view[2]
        tolerance = max(1e-9 * depth, 8 * math.ulp(depth))
        if actual < self.near:
            # Adjust only the coordinate with the largest depth derivative.
            # Clipping other world points still uses the exact plane.
            axis = max(range(3), key=lambda i: abs(self.forward[i]))
            component = self.forward[axis]
            adjusted = list(result)
            adjusted[axis] += (depth - actual) / component
            for _ in range(4):
                result = _point((adjusted[0], adjusted[1], adjusted[2]))
                view = self._view(result)
                actual = view[2]
                if actual >= self.near:
                    break
                adjusted[axis] = math.nextafter(adjusted[axis], math.copysign(math.inf, component))
        if not (actual >= self.near and abs(actual - depth) <= tolerance):
            raise ValueError("cannot represent this depth, move the camera closer to the origin")
        image = self._screen(view)
        if not (math.isclose(image.x, x, abs_tol=1e-9) and math.isclose(image.y, y, abs_tol=1e-9)):
            raise ValueError(
                "cannot represent this sight line, move the camera closer to the origin"
            )
        return result

    def _clip(self, a: Point3, b: Point3) -> tuple[ProjectedPoint, ProjectedPoint] | None:
        if max(a[2], b[2]) < self.near:
            return None
        if min(a[2], b[2]) < self.near:
            # Form the smaller weight directly. Subtracting a rounded
            # fraction from one can erase a short but visible segment.
            low, high = (a, b) if a[2] < self.near else (b, a)
            behind, ahead = self.near - low[2], high[2] - self.near
            if not math.isfinite(behind + ahead):
                behind = 0.5 * self.near - 0.5 * low[2]
                ahead = 0.5 * high[2] - 0.5 * self.near
            weight = min(behind, ahead) / (behind + ahead)
            start, end = (low, high) if behind <= ahead else (high, low)
            x, y, _ = _mix(start, end, weight)
            if a[2] < self.near:
                a = (x, y, self.near)
            else:
                b = (x, y, self.near)
        return self._screen(a), self._screen(b)

    def edges(self, design: Design3) -> Iterator[ProjectedEdge]:
        """Yield visible portions in source order without renumbering hidden edges."""
        for i, path in enumerate(design.paths):
            for j, (a, b) in enumerate(pairwise(map(self._view, path._vertices()))):
                segment = self._clip(a, b)
                if segment is not None:
                    yield ProjectedEdge(i, j, *segment)

    def _fragments(self, path: Path3) -> Iterator[Path]:
        vertices = tuple(map(self._view, path.points))
        hidden = next((i for i, p in enumerate(vertices) if p[2] < self.near), None)
        if hidden is None:
            yield Path(tuple(self._screen(p)[:2] for p in vertices), path.closed)
            return
        if path.closed and len(vertices) > 2:
            # Cut at a hidden vertex so a visible run crossing the original
            # seam remains one stroke. Never draw a chord across a gap.
            vertices = vertices[hidden:] + vertices[: hidden + 1]
        run: list[Point] = []
        for a, b in pairwise(vertices):
            segment = self._clip(a, b)
            if segment is None:
                continue
            start, end = segment
            if not run:
                run.append((start.x, start.y))
            run.append((end.x, end.y))
            if b[2] < self.near:
                yield Path(tuple(run))
                run = []
        if run:
            yield Path(tuple(run))

    def project(self, design: Design3) -> Design:
        """Clip paths, carry styles across splits and return an ordinary 2D design."""
        paths = []
        owners = []
        for i, path in enumerate(design.paths):
            for fragment in self._fragments(path):
                paths.append(fragment)
                owners.append(i)
        points = []
        kept = []
        for i, point in enumerate(design.points):
            location = self.project_point(point)
            if location is not None:
                points.append((location.x, location.y))
                kept.append(i)
        return Design(
            tuple(paths), tuple(points), select_styles(design.meta, paths=owners, points=kept)
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class CameraPose(_Projection):
    """A lens and three orthonormal axes, including left-handed mirror views.

    Use this for cameras imported from a renderer or carried between spaces.
    Projected x follows right and projected y follows vertical. Increasing
    depth follows forward. Each direction is preserved as supplied.
    """

    eye: Point3
    right: Point3
    vertical: Point3
    forward: Point3
    focal: float = 1.0
    near: float = 0.16
    orthographic: bool = False

    def __post_init__(self) -> None:
        for name in ("eye", "right", "vertical", "forward"):
            object.__setattr__(self, name, _point(getattr(self, name)))
        _lens(self)
        axes = (self.right, self.vertical, self.forward)
        for i, axis in enumerate(axes):
            if abs(_dot(axis, axis) - 1.0) > 1e-10 or abs(_dot(axis, axes[i - 1])) > 1e-10:
                raise ValueError("camera axes must be orthogonal unit vectors")

    def reflected(self, point: Point3, normal: Point3) -> CameraPose:
        """Reflect the eye and every axis across a plane, retaining the roll."""
        origin = _point(point)
        n = _unit(_point(normal), "plane normal")

        def mirror(v: Point3, along: Point3) -> Point3:
            k = 2 * _dot(along, n)
            return _point((v[0] - k * n[0], v[1] - k * n[1], v[2] - k * n[2]))

        return CameraPose(
            eye=mirror(self.eye, _sub(self.eye, origin)),
            right=mirror(self.right, self.right),
            vertical=mirror(self.vertical, self.vertical),
            forward=mirror(self.forward, self.forward),
            focal=self.focal,
            near=self.near,
            orthographic=self.orthographic,
        )


def _lens(view: _Projection) -> None:
    for name in ("near", "focal"):
        value = getattr(view, name)
        if not math.isfinite(value) or value <= 0:
            raise ValueError(f"{name} must be positive and finite, got {value!r}")
    if type(view.orthographic) is not bool:
        raise TypeError("orthographic must be a bool")


@dataclass(frozen=True, slots=True, kw_only=True)
class Camera(_Projection):
    """A camera aimed at a world point with the image centered at (0, 0).

    The up vector chooses the horizon. Supply a different up vector to
    look straight down. Positive roll turns the camera's right axis toward
    its up axis. In perspective, image scale is focal divided by depth.
    In orthographic mode focal gives the constant image scale. The near
    plane is inclusive and measured along the viewing direction.
    """

    eye: Point3 = (0.0, 0.0, -12.0)
    target: Point3 = (0.0, 0.0, 0.0)
    up: Point3 = (0.0, 1.0, 0.0)
    focal: float = 1.0
    near: float = 0.16
    roll: float = 0.0
    orthographic: bool = False
    right: Point3 = field(init=False, repr=False)
    vertical: Point3 = field(init=False, repr=False)
    forward: Point3 = field(init=False, repr=False)

    def __post_init__(self) -> None:
        for name in ("eye", "target", "up"):
            object.__setattr__(self, name, _point(getattr(self, name)))
        _lens(self)
        if not math.isfinite(self.roll):
            raise ValueError(f"roll must be finite, got {self.roll!r}")
        forward = _unit(_sub(self.target, self.eye), "target minus eye")
        across = _cross(_unit(self.up, "up"), forward)
        if math.hypot(*across) < 1e-12:
            raise ValueError("up is parallel to the view direction, choose another up vector")
        a = _unit(across, "right")
        b = _cross(forward, a)
        # Cancellation in a nearly parallel cross product can leave a
        # component along the viewing direction. Remove it before rolling.
        if abs(_dot(a, forward)) > 16 * math.ulp(1.0):
            b = _unit(b, "vertical")
            a = _unit(_cross(b, forward), "right")
        c, s = math.cos(self.roll), math.sin(self.roll)
        object.__setattr__(self, "forward", forward)
        object.__setattr__(self, "right", tuple(c * x + s * y for x, y in zip(a, b, strict=True)))
        object.__setattr__(
            self, "vertical", tuple(c * y - s * x for x, y in zip(a, b, strict=True))
        )
