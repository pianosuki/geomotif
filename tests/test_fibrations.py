from __future__ import annotations

import math

import pytest

from geomotif.fibrations import hopf_fiber


def test_equator_and_scale() -> None:
    assert hopf_fiber(0, 1.3, 0) == (1, 0, 0)
    assert hopf_fiber(math.pi / 2, 0.3, 0, scale=2.5) == pytest.approx((0, 2.5, 0))


def test_periodic_circle_in_its_plane() -> None:
    latitude, offset, scale = 0.63, 0.71, 2.04
    center = (
        scale * math.tan(latitude) * math.sin(offset),
        scale * math.tan(latitude) * math.cos(offset),
        0.0,
    )
    for j in range(17):
        phase = math.tau * j / 17
        point = hopf_fiber(phase, offset, latitude, scale=scale)
        x, y, z = point
        assert z == pytest.approx(
            math.tan(latitude) * (x * math.cos(offset) - y * math.sin(offset))
        )
        assert math.dist(point, center) == pytest.approx(scale / math.cos(latitude))
        assert hopf_fiber(phase + math.tau, offset, latitude, scale=scale) == pytest.approx(point)


def test_tilted_fiber_pierces_equatorial_disk_once() -> None:
    outside = hopf_fiber(math.pi / 2, 0, 0.6)
    inside = hopf_fiber(3 * math.pi / 2, 0, 0.6)
    assert outside[2] == pytest.approx(0)
    assert inside[2] == pytest.approx(0)
    assert math.hypot(*outside[:2]) > 1 > math.hypot(*inside[:2])


def test_line_and_projection_pole() -> None:
    a = math.pi / 2
    assert hopf_fiber(0, 0, a) == pytest.approx((0, 0, 1))
    with pytest.raises(ValueError, match="projection pole"):
        hopf_fiber(a, 0, a)
    # Direct subtraction of the fourth coordinate gives zero at this distance.
    assert hopf_fiber(a - 1e-9, 0, a)[2] == pytest.approx(2e9, rel=1e-6)


@pytest.mark.parametrize("value", [math.inf, math.nan, -math.inf])
def test_invalid_angles(value: float) -> None:
    for args in ((0, 0, value), (value, 0, 1), (0, value, 1)):
        with pytest.raises(ValueError, match="finite"):
            hopf_fiber(*args)


@pytest.mark.parametrize("value", [math.inf, math.nan, 0, -1])
def test_invalid_scale(value: float) -> None:
    with pytest.raises(ValueError, match="scale"):
        hopf_fiber(1, 2, 3, scale=value)
