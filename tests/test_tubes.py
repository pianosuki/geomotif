from __future__ import annotations

import math
from itertools import pairwise
from typing import TYPE_CHECKING

import pytest

from geomotif.knots import sweep_tube, torus_knot, tube_section

if TYPE_CHECKING:
    from collections.abc import Callable

    from geomotif.spatial import Point3


def test_torus_knot_windings_set_azimuth_and_profile_independently():
    curve = torus_knot(-3, 2, major_radius=4, minor_radius=1)
    assert curve(0) == (5, 0, 0)
    reach = -2 * math.sqrt(2)
    assert curve(1 / 8) == pytest.approx((reach, reach, 1))
    assert curve(-1 / 8) == curve(7 / 8)
    assert curve(1e308) == curve(1) == curve(0)


@pytest.mark.parametrize("winding", [(0, 3), (2, 4), (True, 3)])
def test_torus_knot_requires_single_strand_windings(winding: tuple[int, int]) -> None:
    with pytest.raises(ValueError, match="coprime integers"):
        torus_knot(*winding, major_radius=4, minor_radius=1)


@pytest.mark.parametrize(
    ("major", "minor", "vertical"),
    [
        (math.inf, 1, None),
        (4, math.nan, None),
        (4, 4, None),
        (4, 0, None),
        (1.7e308, 1e308, None),
        (4, 1, -1),
        (4, 1, math.inf),
    ],
)
def test_torus_knot_requires_finite_torus_dimensions(
    major: float, minor: float, vertical: float | None
) -> None:
    with pytest.raises(ValueError, match="radius"):
        torus_knot(2, 3, major_radius=major, minor_radius=minor, vertical_radius=vertical)


def test_torus_knot_rejects_nonfinite_parameters_and_transform_results():
    curve = torus_knot(2, 3, major_radius=4, minor_radius=1)
    with pytest.raises(ValueError, match="u must be finite"):
        curve(math.nan)
    transformed = torus_knot(
        2, 3, major_radius=4, minor_radius=1, transform=lambda point: (math.inf, point[1], point[2])
    )
    with pytest.raises(ValueError, match="coordinates must be finite"):
        transformed(0.25)


def _line(u: float) -> Point3:
    return u, 0.0, 0.0


def test_tube_section_reuses_one_frame_and_radius_for_rings_and_rails():
    curve_calls: list[float] = []
    radius_calls: list[float] = []

    def curve(u: float) -> Point3:
        curve_calls.append(u)
        return u, 3, 5

    def radius(u: float) -> float:
        radius_calls.append(u)
        return 2 * u

    section = tube_section(curve, 0.5, radius=radius, step=0.125)
    assert section.center == (0.5, 3.0, 5.0)
    assert section.tangent == (1.0, 0.0, 0.0)
    assert section.x_axis == (0.0, -1.0, 0.0)
    assert section.y_axis == (0.0, 0.0, 1.0)
    assert section.radius == 1
    ring = section.ring(4)
    assert ring.closed
    assert ring.points == ((0.5, 2.0, 5.0), (0.5, 3.0, 6.0), (0.5, 4.0, 5.0), (0.5, 3.0, 4.0))
    assert section.point(math.pi / 2) == ring.points[1]
    assert section.ring(4, phase=math.pi / 2).points[0] == ring.points[1]
    assert section.ring(4, phase=1e308).points[0] == pytest.approx(section.point(1e308))
    assert sorted(curve_calls) == [0.375, 0.5, 0.625]
    assert radius_calls == [0.5]


@pytest.mark.parametrize("reference", [(0, 0, 2), (0, 0, -2), (1e-13, 0, 1)])
def test_tube_section_falls_back_at_reference_alignment(reference: Point3) -> None:
    section = tube_section(lambda u: (0, 0, u), 0.0, radius=2, reference=reference)
    assert section.tangent == (0.0, 0.0, 1.0)
    assert section.x_axis == (0.0, 1.0, 0.0)
    assert section.y_axis == (1.0, 0.0, 0.0)
    assert section.point(0) == (0, 2, 0)


def test_nearly_aligned_reference_keeps_the_section_orthonormal():
    section = tube_section(
        lambda u: (u, 2 * u, 3 * u), 0.0, radius=1, step=1, reference=(1, 2 + 6e-12, 3)
    )
    assert section.x_axis[0] < -0.9
    assert math.hypot(*section.x_axis) == pytest.approx(1.0)
    assert math.hypot(*section.y_axis) == pytest.approx(1.0)
    assert math.sumprod(section.tangent, section.x_axis) == pytest.approx(0.0, abs=1e-15)
    assert math.sumprod(section.tangent, section.y_axis) == pytest.approx(0.0, abs=1e-15)
    assert math.sumprod(section.x_axis, section.y_axis) == pytest.approx(0.0, abs=1e-15)


@pytest.mark.parametrize("scale", [math.ulp(0.0), 1e308])
def test_tube_section_depends_on_reference_direction_and_accepts_zero_radius(scale: float) -> None:
    section = tube_section(_line, 1.0, radius=0, reference=(0, scale, scale))
    component = 1 / math.sqrt(2)
    assert section.x_axis == pytest.approx((0, -component, component))
    assert section.ring(3).points == (section.center,) * 3


def test_subnormal_chords_still_define_a_unit_tangent():
    tiny = math.ulp(0.0)
    section = tube_section(lambda u: (tiny * u, tiny * u, 0), 0.0, radius=1, step=1)
    component = 1 / math.sqrt(2)
    assert section.tangent == pytest.approx((component, component, 0))


@pytest.mark.parametrize("curve", [lambda _: (0, 0, 0), lambda u: (u * u, 0, 0)])
def test_tube_section_rejects_a_collapsed_centered_chord(curve: Callable[[float], Point3]) -> None:
    with pytest.raises(ValueError, match="curve chord"):
        tube_section(curve, 0.0, radius=1)


@pytest.mark.parametrize(
    ("u", "step"), [(0, 0), (0, -1), (0, math.inf), (1, 1e-300), (1e308, 1e308)]
)
def test_tube_section_requires_distinct_finite_difference_samples(u: float, step: float) -> None:
    with pytest.raises(ValueError, match="step"):
        tube_section(_line, u, radius=1, step=step)


@pytest.mark.parametrize("radius", [-1, math.inf, lambda _: math.nan])
def test_tube_section_requires_a_finite_nonnegative_radius(
    radius: float | Callable[[float], float],
) -> None:
    with pytest.raises(ValueError, match="radius"):
        tube_section(_line, 0.0, radius=radius)


def test_tube_section_rejects_nonfinite_parameters_points_and_invalid_references():
    with pytest.raises(ValueError, match="u must be finite"):
        tube_section(_line, math.inf, radius=1)
    with pytest.raises(ValueError, match="reference"):
        tube_section(_line, 0.0, radius=1, reference=(0, 0, 0))
    with pytest.raises(ValueError, match="coordinates must be finite"):
        tube_section(_line, 0.0, radius=1, reference=(0, 0, math.nan))
    with pytest.raises(ValueError, match="coordinates must be finite"):
        tube_section(lambda u: (u, math.inf if u > 0 else 0, 0), 0.0, radius=1)
    with pytest.raises(ValueError, match="curve chord"):
        tube_section(lambda u: (1e308 * u, 0, 0), 0.0, radius=1, step=1)


def test_tube_section_rejects_invalid_ring_sampling_and_nonfinite_points():
    section = tube_section(_line, 0.0, radius=1)
    with pytest.raises(ValueError, match="count"):
        section.ring(2)
    with pytest.raises(ValueError, match="phase"):
        section.ring(8, phase=math.inf)
    with pytest.raises(ValueError, match="angle"):
        section.point(math.nan)
    large = tube_section(lambda u: (u, 0, 1e308), 0.0, radius=1e308)
    with pytest.raises(ValueError, match="coordinates must be finite"):
        large.point(math.pi / 2)


def _vi_centerline(u: float, s: float, layer: int) -> Point3:
    # Direct scalar transcription of beyond.hpp's path and view.hpp's rotations.
    a = u * math.tau
    radial = 9.7 + 5.4 * math.cos(3 * a)
    x, y, z = radial * math.cos(2 * a), radial * math.sin(2 * a), 6.5 * math.sin(3 * a)
    tilt, spin = 0.34 * math.sin(s + layer), -0.46 * s + layer * 0.76
    y, z = y * math.cos(tilt) - z * math.sin(tilt), y * math.sin(tilt) + z * math.cos(tilt)
    d = layer * 18.0 - 21
    return x * math.cos(spin) - y * math.sin(spin), y * math.cos(spin) + x * math.sin(spin), z + d


def _vi_limb(u: float, angle: float, s: float, layer: int) -> Point3:
    cx, cy, cz = _vi_centerline(u, s, layer)
    after = _vi_centerline(u + 0.001, s, layer)
    before = _vi_centerline(u - 0.001, s, layer)
    dx, dy, dz = (a - b for a, b in zip(after, before, strict=True))
    chord = math.sqrt(dx * dx + dy * dy + dz * dz)
    tx, ty, tz = dx / chord, dy / chord, dz / chord
    horizontal = math.sqrt(tx * tx + ty * ty)
    xx, xy = ty / horizontal, -tx / horizontal
    c, sn = math.cos(angle), math.sin(angle)
    r = 0.89 + 0.48 * math.cos(3 * math.tau * u + s)
    return (
        cx + (xx * c + xy * tz * sn) * r,
        cy + (xy * c - xx * tz * sn) * r,
        cz + (xx * ty - xy * tx) * sn * r,
    )


@pytest.mark.parametrize("layer", range(3))
@pytest.mark.parametrize("s", [0.0, 1.371, 5.61])
def test_tube_matches_the_vi_trefoil_centerline_rings_and_rails(s: float, layer: int) -> None:
    tilt, spin = 0.34 * math.sin(s + layer), -0.46 * s + layer * 0.76
    rx = complex(math.cos(tilt), math.sin(tilt))
    rz = complex(math.cos(spin), math.sin(spin))
    d = layer * 18.0 - 21

    def transform(point: Point3) -> Point3:
        x, y, z = point
        yz = complex(y, z) * rx
        xy = complex(x, yz.real) * rz
        return xy.real, xy.imag, yz.imag + d

    def radius(u: float) -> float:
        return 0.89 + 0.48 * math.cos(3 * math.tau * u + s)

    curve = torus_knot(
        2, 3, major_radius=9.7, minor_radius=5.4, vertical_radius=6.5, transform=transform
    )
    ring_samples = {k / 84 for k in range(84)}
    rail_samples = {k / 174 for k in range(175)}
    for u in ring_samples | rail_samples:
        section = tube_section(curve, u, radius=radius)
        assert math.dist(section.center, _vi_centerline(u, s, layer)) < 1e-11
        if u in rail_samples:
            for k in range(6):
                angle = math.tau * k / 6
                assert math.dist(section.point(angle), _vi_limb(u, angle, s, layer)) < 1e-11
        if u in ring_samples:
            ring = section.ring(8)
            assert ring.closed
            assert len(ring.points) == 8
            for k, point in enumerate(ring.points):
                angle = math.tau * (k / 8)
                assert math.dist(point, _vi_limb(u, angle, s, layer)) < 1e-11


def test_single_sections_flip_at_a_vertical_tangent_but_a_sweep_keeps_its_rails() -> None:
    def bend(u: float) -> Point3:
        return u * u, 0.0, u

    params = [-0.75, -0.125, 0.0, 0.125, 0.75]
    local = [tube_section(bend, u, radius=1) for u in params]
    assert math.dist(local[1].x_axis, local[3].x_axis) == pytest.approx(2)
    sweep = sweep_tube(bend, iter(params), radius=lambda u: 1 + u)
    assert len(sweep) == len(params)
    for section, u in zip(sweep, params, strict=True):
        assert section.x_axis == pytest.approx((0, 1, 0))
        assert section.center == bend(u)
        assert section.point(0) == pytest.approx((u * u, 1 + u, u))


def test_closed_sweep_spreads_residual_twist_across_all_chords() -> None:
    curve = torus_knot(2, 3, major_radius=9.7, minor_radius=5.4, vertical_radius=6.5)
    params = [(j / 120) ** 1.4 for j in range(120)]
    sections = sweep_tube(curve, params, radius=0.7, closed=True)
    assert sections[0] == tube_section(curve, 0, radius=0.7)
    assert len(sections) == 120
    rates = []
    for a, b in pairwise((*sections, sections[0])):
        # The rotation axis of the shortest turn is fixed. Compare its bearing
        # in the transverse plane before and after transport.
        x, y, z = a.tangent
        u, v, w = b.tangent
        axis = (y * w - z * v, z * u - x * w, x * v - y * u)
        old = complex(math.sumprod(axis, a.x_axis), math.sumprod(axis, a.y_axis))
        new = complex(math.sumprod(axis, b.x_axis), math.sumprod(axis, b.y_axis))
        shift = old / new
        rates.append(math.atan2(shift.imag, shift.real) / math.dist(a.center, b.center))
        assert math.hypot(*b.x_axis) == pytest.approx(1)
        assert math.hypot(*b.y_axis) == pytest.approx(1)
        assert math.sumprod(b.x_axis, b.tangent) == pytest.approx(0, abs=1e-13)
    assert abs(rates[-1]) > 1e-5
    assert max(rates) - min(rates) < 1e-11


def test_sweep_rejects_ambiguous_or_degenerate_transport() -> None:
    curve = torus_knot(1, 1, major_radius=4, minor_radius=1)
    with pytest.raises(ValueError, match="two sections"):
        sweep_tube(curve, [0], radius=1)
    with pytest.raises(ValueError, match="three"):
        sweep_tube(curve, [0, 0.3], radius=1, closed=True)
    with pytest.raises(ValueError, match="repeated"):
        sweep_tube(curve, [0, 0.4, 0.75, 1], radius=1, closed=True)
    with pytest.raises(ValueError, match="reverse"):
        sweep_tube(lambda u: (u * u, 0.0, 0.0), [-1, 1], radius=1)
    with pytest.raises(ValueError, match="finite positive length"):
        sweep_tube(lambda u: (u * 1e308, 0.0, 0.0), [-1, 0, 1], radius=1, closed=True)
