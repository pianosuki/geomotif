"""Camera views of 3D paths. Each projection builds an ordinary 2D design."""

from __future__ import annotations

import math
from abc import abstractmethod
from dataclasses import dataclass, field
from functools import lru_cache
from typing import Literal, override

from ..core.motif import Motif
from ..core.range import Range
from ..core.registry import register, spec
from ..core.types import Design
from ..fibrations import hopf_fiber
from ..knots import sweep_tube, torus_knot
from ..polytopes import cell24
from ..spatial import Camera, Design3, Path3
from ..surfaces import KleinBottle

__all__ = ["Cell24View", "HopfFibers", "KleinBottleView", "TorusKnot"]

_YAW = Range(-180.0, 180.0, step=0.1)
_PITCH = Range(-90.0, 90.0, step=0.1)
_LENS = Range(0.0, 0.8, step=0.01)


def _check(name: str, value: float, low: float, high: float) -> None:
    if isinstance(value, bool) or not low <= value <= high:
        raise ValueError(f"{name} must be between {low} and {high}, got {value!r}")


def _count(name: str, value: int, low: int, high: int) -> None:
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f"{name} must be an integer in [{low}, {high}], got {value!r}")


class _WireView(Motif):
    """Keep camera parameters out of the wire cache so an orbit can reuse one mesh."""

    __slots__ = ()
    yaw: float
    pitch: float
    perspective: float

    def _check_camera(self) -> None:
        if isinstance(self.yaw, bool) or not math.isfinite(self.yaw):
            raise ValueError("yaw must be a finite angle")
        _check("pitch", self.pitch, -90, 90)
        _check("perspective", self.perspective, 0, 0.8)

    @abstractmethod
    def wire(self) -> Design3:
        """Return the experimental spatial drawing before camera projection."""

    @override
    def build(self) -> Design:
        """Project the wire with its bounding sphere scaled to 100 drawing units."""
        wire = self.wire()
        radius = _radius(wire)
        yaw, pitch = math.radians(self.yaw), math.radians(self.pitch)
        sy, cy = math.sin(yaw), math.cos(yaw)
        sp, cp = math.sin(pitch), math.cos(pitch)
        # The tangent of the pitch arc gives a horizon even at the poles.
        # Below machine precision the lens factor rounds to one at all
        # depths. Avoid an overflowing eye distance near the parallel limit.
        lens = self.perspective if self.perspective >= math.ulp(1.0) else 0.0
        # Keep the entire sphere in front of the orthographic near plane.
        distance = radius / lens if lens else 2.0 * radius
        camera = Camera(
            eye=(distance * sy * cp, distance * sp, -distance * cy * cp),
            up=(-sy * sp, cp, cy * sp),
            near=0.05 * radius,
            orthographic=lens == 0,
            focal=100.0 / (lens or radius),
        )
        return Design(camera.project(wire).paths, meta=spec(self))


def _radius(wire: Design3) -> float:
    return max(math.hypot(*point) for path in wire.paths for point in path.points)


# A small cache per shape also bounds the memory retained after parameter sweeps.
@lru_cache(maxsize=2)
def _knot(winding: str, thickness: float) -> Design3:
    p, q = map(int, winding.split("x"))
    curve = torus_knot(p, q, major_radius=2.3, minor_radius=1.22)
    count = 48 * max(p, q)
    tube = sweep_tube(curve, (i / count for i in range(count)), radius=thickness, closed=True)
    rails = tuple(
        Path3(tuple(section.point(math.tau * i / 8) for section in tube), closed=True)
        for i in range(8)
    )
    return Design3(rails + tuple(section.ring(12) for section in tube[::3]))


@register("spatial.torus-knot", family="spatial")
@dataclass(frozen=True, slots=True, kw_only=True)
class TorusKnot(_WireView):
    """A torus knot with a wire tube around it. The first winding draws a trefoil.

    Parameters
    ----------
    winding : str
        Turns around the axis and around the tube, written as two coprime integers.
    thickness : float
        Radius of the tube around the centerline.
    yaw : float
        Camera angle around the vertical axis in degrees.
    pitch : float
        Elevation above the horizontal plane in degrees.
    perspective : float
        Radius divided by camera distance. Zero gives an orthographic view.
    """

    winding: Literal["2x3", "2x5", "3x4", "3x7", "4x5", "5x8"] = "2x3"
    thickness: float = field(default=0.28, metadata=Range(0.03, 0.5, step=0.01))
    yaw: float = field(default=13.0, metadata=_YAW)
    pitch: float = field(default=-19.0, metadata=_PITCH)
    perspective: float = field(default=0.2, metadata=_LENS)

    def __post_init__(self) -> None:
        self._check_camera()
        if self.winding not in ("2x3", "2x5", "3x4", "3x7", "4x5", "5x8"):
            raise ValueError(f"unknown winding {self.winding!r}")
        _check("thickness", self.thickness, 0.03, 0.5)

    @override
    def wire(self) -> Design3:
        """Return the experimental 3D rails and rings around the knot."""
        return _knot(self.winding, self.thickness)


@lru_cache(maxsize=2)
def _hopf(fibers: int, latitude: float) -> Design3:
    return Design3(
        tuple(
            Path3(
                tuple(
                    hopf_fiber(math.tau * i / 96, math.tau * j / fibers, latitude)
                    for i in range(96)
                ),
                closed=True,
            )
            for j in range(fibers)
        )
    )


@register("spatial.hopf", family="spatial")
@dataclass(frozen=True, slots=True, kw_only=True)
class HopfFibers(_WireView):
    """Linked circles from the Hopf fibration of a 3-sphere.

    Parameters
    ----------
    fibers : int
        Number of circles. Every pair links once.
    latitude : float
        Angle on the 3-sphere in radians. Increasing it opens the center.
    yaw : float
        Camera angle around the vertical axis in degrees.
    pitch : float
        Elevation in degrees.
    perspective : float
        Perspective strength. Set it to zero for parallel projection.
    """

    fibers: int = field(default=28, metadata=Range(2, 64))
    latitude: float = field(default=0.75, metadata=Range(0.1, 1.3, step=0.01))
    yaw: float = field(default=-15.0, metadata=_YAW)
    pitch: float = field(default=25.0, metadata=_PITCH)
    perspective: float = field(default=0.2, metadata=_LENS)

    def __post_init__(self) -> None:
        self._check_camera()
        _count("fibers", self.fibers, 2, 64)
        _check("latitude", self.latitude, 0.1, 1.3)

    @override
    def wire(self) -> Design3:
        """Return the experimental 3D circles in order around the common axis."""
        return _hopf(self.fibers, self.latitude)


@lru_cache(maxsize=2)
def _bottle(flatten: float, sections: int) -> Design3:
    if flatten == 1:
        rim = KleinBottle(flatten=1)
        return Design3(
            (Path3(tuple(rim.point(math.tau * i / 144, 0) for i in range(144)), closed=True),)
        )
    grid = KleinBottle(flatten=flatten).grid(slices=2 * sections, rails=32)
    # A rail crosses the seam onto its reflected partner. Follow both
    # halves before closing it, or a chord cuts across the neck.
    rails = tuple(
        Path3(tuple(row[i] for i in (k, -k) for row in grid[:-1]), closed=True)
        for k in range(1, 16, 2)
    )
    profiles = tuple(Path3(row, closed=True) for row in grid[:-1:2])
    return Design3(rails + profiles)


@register("spatial.klein-bottle", family="spatial")
@dataclass(frozen=True, slots=True, kw_only=True)
class KleinBottleView(_WireView):
    """A Klein bottle swept from a figure eight with a half twist.

    Parameters
    ----------
    flatten : float
        Move the centerline outward and shrink each lobe. At one, only the rim remains.
    sections : int
        Number of figure-eight profiles around the bottle.
    yaw : float
        Camera angle around the vertical axis in degrees.
    pitch : float
        Elevation in degrees.
    perspective : float
        Perspective strength. Set it to zero for parallel projection.
    """

    flatten: float = field(default=0.0, metadata=Range(0.0, 1.0, step=0.01))
    sections: int = field(default=48, metadata=Range(12, 80))
    yaw: float = field(default=27.0, metadata=_YAW)
    pitch: float = field(default=29.0, metadata=_PITCH)
    perspective: float = field(default=0.2, metadata=_LENS)

    def __post_init__(self) -> None:
        self._check_camera()
        _check("flatten", self.flatten, 0, 1)
        _count("sections", self.sections, 12, 80)

    @override
    def wire(self) -> Design3:
        """Return the experimental 3D rails and cross sections."""
        return _bottle(self.flatten, self.sections)


@lru_cache(maxsize=2)
def _cell(turn: float, distance: float) -> Design3:
    angle = math.radians(turn)
    return cell24().wire(xw=angle, yz=0.81 * angle, xy=0.7 * angle, distance=distance)


@register("spatial.24-cell", family="spatial")
@dataclass(frozen=True, slots=True, kw_only=True)
class Cell24View(_WireView):
    """A 24-cell rotated in four dimensions before the 3D camera sees its 96 edges.

    Parameters
    ----------
    turn : float
        Rotation in degrees in the xw plane. The yz and xy turns follow at 81% and 70%.
    distance : float
        Distance of the projection point along the fourth axis.
    yaw : float
        Camera angle around the vertical axis in degrees.
    pitch : float
        Elevation in degrees.
    perspective : float
        Strength of the final 3D perspective. Set it to zero for parallel projection.
    """

    turn: float = field(default=30.0, metadata=Range(-180.0, 180.0, step=0.1))
    distance: float = field(default=3.0, metadata=Range(1.5, 8.0, step=0.01))
    yaw: float = field(default=-19.0, metadata=_YAW)
    pitch: float = field(default=13.0, metadata=_PITCH)
    perspective: float = field(default=0.2, metadata=_LENS)

    def __post_init__(self) -> None:
        self._check_camera()
        if isinstance(self.turn, bool) or not math.isfinite(self.turn):
            raise ValueError("turn must be a finite angle")
        _check("distance", self.distance, 1.5, 8)

    @override
    def wire(self) -> Design3:
        """Return the experimental 3D projection in the 24-cell's edge order."""
        return _cell(self.turn, self.distance)
