"""Experimental families of linked curves in three dimensions."""

from __future__ import annotations

from math import cos, isfinite, isinf, sin, ulp
from typing import TYPE_CHECKING

from .spatial import _point

if TYPE_CHECKING:
    from .spatial import Point3

__all__ = ["hopf_fiber"]


def hopf_fiber(phase: float, offset: float, latitude: float, *, scale: float = 1.0) -> Point3:
    """Trace one Hopf fiber by stereographic projection of the unit 3-sphere.

    All angles use radians. The two complex coordinates have magnitudes
    given by the absolute values of cos(latitude) and sin(latitude).
    Their arguments are phase and phase + offset for latitudes between
    0 and π/2. Advance phase by one turn to follow a fiber. Vary offset
    to draw the family that shares one latitude.

    Projection from the fourth-coordinate north pole sends the equator
    to a sphere of radius ``scale``. The fiber through the pole projects to
    a straight line. A point indistinguishable from the pole at floating
    precision raises ValueError. Keep a closed drawing away from that fiber.
    """
    if not isfinite(scale) or scale <= 0:
        raise ValueError(f"scale must be positive and finite, got {scale!r}")
    if not all(map(isfinite, (phase, offset, latitude))):
        raise ValueError("latitude, phase and offset must be finite")
    shifted = phase + offset
    cos_phase, sin_phase = cos(phase), sin(phase)
    a, b = cos(latitude), sin(latitude)
    if ulp(shifted) <= 1e-12:
        w = b * sin(shifted)
        z = b * cos(shifted)
    else:
        # Compose the rotations if angle addition loses precision below
        # 1e-12 radians or exceeds the finite range.
        cos_offset, sin_offset = cos(offset), sin(offset)
        w = b * (sin_phase * cos_offset + cos_phase * sin_offset)
        z = b * (cos_phase * cos_offset - sin_phase * sin_offset)
    depth = 1 - w
    if depth < 1e-8:
        # 1 - w loses the small angle before the rest of the point does.
        # (1 - w)(1 + w) is the squared length of the other coordinates.
        if abs(a) <= 1e-15 and abs(z) <= 1e-15:
            raise ValueError("The fiber point lies at the stereographic projection pole")
        depth = (a * a + z * z) / (1 + w)
    k = scale / depth
    x, y = a * cos_phase, a * sin_phase
    if isinf(k):
        return _point((x / depth * scale, y / depth * scale, z / depth * scale))
    return _point((x * k, y * k, z * k))
