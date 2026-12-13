"""Experimental parametric surfaces for the 3D spatial API."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import TYPE_CHECKING

from .spatial import _point

if TYPE_CHECKING:
    from .spatial import Point3

__all__ = ["KleinBottle"]

type _Section = tuple[float, float, float, float]


def _section(u: float) -> _Section:
    return math.cos(u), math.sin(u), math.cos(u / 2), math.sin(u / 2)


def _profile(v: float, width: float, height: float) -> tuple[float, float]:
    sine = math.sin(v)
    # The double-angle identity keeps the profile defined if 2 * v overflows.
    twice = 2 * v
    harmonic = math.sin(twice) if math.isfinite(twice) else 2 * sine * math.cos(v)
    return width * sine, height * harmonic


def _place(
    section: _Section, offset: tuple[float, float], radius: float, thickness: float
) -> Point3:
    cos_u, sin_u, cos_half, sin_half = section
    r, h = offset[0] * thickness, offset[1] * thickness
    reach = radius + (r * cos_half - h * sin_half)
    return reach * cos_u, h * cos_half + r * sin_half, reach * sin_u


@dataclass(frozen=True, slots=True, kw_only=True)
class KleinBottle:
    """Sweep a figure-eight profile through a half twist around the y axis.

    The sweep starts on +x and moves toward +z. Both parameters are in
    radians. The profile is periodic in ``v`` with period ``tau``. Advancing
    ``u`` by ``tau`` reflects the profile, so ``point(u + tau, v)`` meets
    ``point(u, -v)`` at the seam. The skin intersects itself along the
    centerline where the two lobes of the profile meet.

    The two lobes have combined width twice ``half_width`` and height twice
    ``half_height`` before the twist. All dimensions must be positive and
    finite. Choose a ``radius`` larger than the profile to keep the sweep
    clear of its axis.

    ``flatten`` moves the centerline linearly from ``radius`` to ``rim_radius``
    while shrinking both profile offsets by ``1 - flatten``. At 1 the surface
    collapses to a ring in the xz plane. Give both radii the same value to
    shrink the lobes in place.
    """

    radius: float = 9.5
    half_width: float = 3.9
    half_height: float = 2.33
    rim_radius: float = 20.0
    flatten: float = 0.0

    def __post_init__(self) -> None:
        for name in ("radius", "half_width", "half_height", "rim_radius"):
            size = getattr(self, name)
            if not math.isfinite(size) or size <= 0:
                raise ValueError(f"{name} must be positive and finite, got {size!r}")
        if not math.isfinite(self.radius + self.half_width + self.half_height):
            raise ValueError("the outer radius must be finite")
        if not 0 <= self.flatten <= 1:
            raise ValueError(f"flatten must be finite and in [0, 1], got {self.flatten!r}")

    @property
    def _radius(self) -> float:
        if self.flatten == 1:
            return self.rim_radius
        radius = self.radius + (self.rim_radius - self.radius) * self.flatten
        if radius < self.radius * 0.5:
            # Anchor a large contraction at the rim to avoid cancellation
            # as the remaining fraction approaches zero.
            return self.rim_radius + (self.radius - self.rim_radius) * (1 - self.flatten)
        return radius

    def offset_point(self, u: float, *, radial: float = 0.0, height: float = 0.0) -> Point3:
        """Place an offset in the moving cross-section at angle ``u``.

        The offsets are radial and vertical before rotation by ``u / 2``
        from the outward radial direction toward +y. Omit both for the
        centerline. A full turn reverses both offsets. The angle, offsets
        and resulting coordinates must be finite.
        """
        for name, value in (("u", u), ("radial", radial), ("height", height)):
            if not math.isfinite(value):
                raise ValueError(f"{name} must be finite, got {value!r}")
        return _point(_place(_section(u), (radial, height), self._radius, 1 - self.flatten))

    def point(self, u: float, v: float) -> Point3:
        """Return the skin point at finite angles ``u`` and ``v`` in radians.

        The offsets are ``half_width * sin(v)`` and ``half_height * sin(2 * v)``.
        """
        if not math.isfinite(v):
            raise ValueError(f"v must be finite, got {v!r}")
        radial, height = _profile(v, self.half_width, self.half_height)
        return self.offset_point(u, radial=radial, height=height)

    def grid(self, *, slices: int = 96, rails: int = 32) -> tuple[tuple[Point3, ...], ...]:
        """Sample uniform angles in an immutable grid indexed by ``[u][v]``.

        Both counts must be positive integers. Row ``j`` samples ``tau * j /
        slices``, and column ``k`` samples ``tau * k / rails``. The profile
        wraps from its last column to column zero. The extra final row at
        ``u = tau`` reuses row zero in reflected order, pairing column ``k``
        with ``(-k) % rails``. Follow a column across all rows to trace one
        turn of a rail, including its endpoint on the reflected seam.

        Coarse grids and full flattening can contain coincident points.
        """
        for name, count in (("slices", slices), ("rails", rails)):
            if type(count) is not int or count < 1:
                raise ValueError(f"{name} must be a positive integer, got {count!r}")

        thickness = 1 - self.flatten
        radius = self._radius
        profile = (
            tuple(
                _profile(math.tau * k / rails, self.half_width, self.half_height)
                for k in range(rails)
            )
            if thickness
            else ()
        )
        rows = []
        for j in range(slices):
            section = _section(math.tau * j / slices)
            row = (
                tuple(_place(section, offset, radius, thickness) for offset in profile)
                if thickness
                else (_place(section, (0.0, 0.0), radius, thickness),) * rails
            )
            rows.append(row)

        first = rows[0]
        rows.append(tuple(first[-k % rails] for k in range(rails)))
        return tuple(rows)
