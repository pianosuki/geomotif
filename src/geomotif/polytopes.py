"""Experimental four-dimensional wire geometry for the spatial API."""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from functools import cache
from itertools import product
from typing import TYPE_CHECKING

from .spatial import Design3, Path3

if TYPE_CHECKING:
    from .spatial import Point3

__all__ = ["Cell24", "Point4", "cell24"]

type Point4 = tuple[float, float, float, float]


@dataclass(frozen=True, slots=True)
class Cell24:
    """The 24 vertices and 96 edges of a regular 24-cell.

    Each vertex has two coordinates in {-1, +1} and two zeros. Vertices
    are ordered by the higher nonzero coordinate index, then the lower
    index, then their respective signs with -1 first. Each edge (k, h)
    joins two neighbors, with k > h, in increasing k and then h order.

    Use ``cell24()`` to share one immutable figure across animation frames.
    """

    vertices: tuple[Point4, ...] = field(init=False)
    edges: tuple[tuple[int, int], ...] = field(init=False)

    def __post_init__(self) -> None:
        vertices: list[Point4] = []
        for i in range(4):
            for j in range(i):
                for a, b in product((-1.0, 1.0), repeat=2):
                    coords = [0.0] * 4
                    coords[i], coords[j] = a, b
                    x, y, z, w = coords
                    vertices.append((x, y, z, w))

        # Vertices have squared norm 2, so dot product 1 gives squared edge length 2.
        edges = tuple(
            (k, h)
            for k, v in enumerate(vertices)
            for h in range(k)
            if math.sumprod(v, vertices[h]) == 1
        )
        object.__setattr__(self, "vertices", tuple(vertices))
        object.__setattr__(self, "edges", edges)

    def project(
        self,
        *,
        xw: float = 0.0,
        yz: float = 0.0,
        xy: float = 0.0,
        distance: float = 3.0,
        scale: float = 1.0,
    ) -> tuple[Point3, ...]:
        """Project the vertices to 3D in their original order.

        Rotate in xw, yz and xy order, with angles in radians. Positive xw
        turns +w toward +x, positive yz turns +y toward +z, and positive xy
        turns +x toward +y. Multiply each rotated (x, y, z) by
        ``scale / (distance - w)`` using the rotated w coordinate.

        Raise ValueError for nonfinite angles, nonpositive or nonfinite
        distance or scale, a vertex with w at or beyond distance, or a
        projection outside the finite floating-point range.
        """
        for name, angle in (("xw", xw), ("yz", yz), ("xy", xy)):
            if not math.isfinite(angle):
                raise ValueError(f"{name} must be finite, got {angle!r}")
        for name, value in (("distance", distance), ("scale", scale)):
            if not math.isfinite(value) or value <= 0:
                raise ValueError(f"{name} must be positive and finite, got {value!r}")

        cxw, sxw = math.cos(xw), math.sin(xw)
        cyz, syz = math.cos(yz), math.sin(yz)
        cxy, sxy = math.cos(xy), math.sin(xy)
        points = []
        for k, (x, y, z, w) in enumerate(self.vertices):
            x, w = x * cxw + w * sxw, w * cxw - x * sxw
            y, z = y * cyz - z * syz, y * syz + z * cyz
            x, y = x * cxy - y * sxy, y * cxy + x * sxy
            depth = distance - w
            if depth <= 0:
                raise ValueError(f"distance must exceed rotated w ({w!r}) at vertex {k}")
            factor = scale / depth
            if math.isinf(factor):
                # A small transverse component can keep the image finite.
                point = (x / depth * scale, y / depth * scale, z / depth * scale)
            else:
                point = (x * factor, y * factor, z * factor)
            if factor == 0 or not all(map(math.isfinite, point)):
                raise ValueError("projection outside finite range, adjust distance or scale")
            points.append(point)
        return tuple(points)

    def wire(
        self,
        *,
        xw: float = 0.0,
        yz: float = 0.0,
        xy: float = 0.0,
        distance: float = 3.0,
        scale: float = 1.0,
    ) -> Design3:
        """Project to a 3D design with one open path per edge, in edge order.

        Projection parameters have the same meaning as in ``project``.
        """
        points = self.project(xw=xw, yz=yz, xy=xy, distance=distance, scale=scale)
        return Design3(tuple(Path3((points[k], points[h])) for k, h in self.edges))


@cache
def cell24() -> Cell24:
    """Return a shared 24-cell for projecting individual vertices or the entire wire drawing."""
    return Cell24()
