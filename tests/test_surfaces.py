from __future__ import annotations

import math
from typing import cast

import pytest

from geomotif.surfaces import KleinBottle


def test_cross_section_twists_from_outward_toward_up() -> None:
    bottle = KleinBottle()
    assert bottle.offset_point(0, radial=2, height=3) == (11.5, 3, 0)
    assert bottle.offset_point(math.pi, radial=2, height=3) == pytest.approx((-6.5, 2, 0))
    assert bottle.offset_point(math.tau, radial=2, height=3) == pytest.approx((7.5, -3, 0))
    assert bottle.offset_point(math.pi / 2) == pytest.approx((0, 0, 9.5))


def test_skin_uses_the_two_harmonics_of_a_figure_eight() -> None:
    bottle = KleinBottle()
    reach = 9.5 + 1.95 - 2.33 / math.sqrt(2)
    height = 1.95 + 2.33 / math.sqrt(2)
    assert bottle.point(math.pi / 2, math.pi / 4) == pytest.approx((0, height, reach))
    assert bottle.point(0, math.pi / 2) == pytest.approx((13.4, 0, 0))
    assert bottle.point(0, -math.pi / 2) == pytest.approx((5.6, 0, 0))
    assert bottle.point(0.7, 0) == bottle.offset_point(0.7)
    assert bottle.point(0.7, math.pi) == pytest.approx(bottle.offset_point(0.7))


@pytest.mark.parametrize("flatten", [0.0, 0.4, 1.0])
def test_skin_meets_the_reflected_profile_after_one_turn(flatten: float) -> None:
    bottle = KleinBottle(flatten=flatten)
    u, v = -0.37, 0.84
    assert bottle.point(u + math.tau, v) == pytest.approx(bottle.point(u, -v))
    assert bottle.point(u - math.tau, v) == pytest.approx(bottle.point(u, -v))
    assert bottle.point(u + 2 * math.tau, v) == pytest.approx(bottle.point(u, v))
    assert bottle.point(u, v + math.tau) == pytest.approx(bottle.point(u, v))


def test_flatten_moves_the_spine_out_and_contracts_both_offsets() -> None:
    u, v = 0.9, 1.2
    start = KleinBottle().point(u, v)
    ring = KleinBottle(flatten=1)
    end = ring.point(u, v)
    assert end == (20 * math.cos(u), 0.0, 20 * math.sin(u))
    assert ring.point(u, -v) == end
    assert ring.offset_point(u, radial=1.7e308, height=1.7e308) == end
    assert KleinBottle(flatten=0.25).point(u, v) == pytest.approx(
        tuple(0.75 * a + 0.25 * b for a, b in zip(start, end, strict=True))
    )


@pytest.mark.parametrize(("slices", "rails"), [(1, 1), (2, 2), (5, 7), (6, 8)])
def test_grid_matches_point_queries_and_closes_with_reflected_indices(
    slices: int, rails: int
) -> None:
    bottle = KleinBottle(flatten=0.37)
    grid = bottle.grid(slices=slices, rails=rails)
    assert len(grid) == slices + 1
    for j, row in enumerate(grid):
        assert len(row) == rails
        for k, point in enumerate(row):
            assert point == pytest.approx(bottle.point(math.tau * j / slices, math.tau * k / rails))
    assert grid[-1] == tuple(grid[0][-k % rails] for k in range(rails))
    if rails > 2:
        assert grid[-1][1] != grid[0][1]


def test_flat_grid_keeps_one_ring_point_per_slice_and_rail_index() -> None:
    grid = KleinBottle(flatten=1).grid(slices=4, rails=5)
    assert grid[-1] == grid[0]
    for row, expected in zip(
        grid, [(20, 0, 0), (0, 0, 20), (-20, 0, 0), (0, 0, -20), (20, 0, 0)], strict=True
    ):
        assert row == (row[0],) * 5
        assert row[0] == pytest.approx(expected)


def test_skin_handles_finite_angles_even_when_doubling_would_overflow() -> None:
    bottle = KleinBottle()
    v = 1.7e308
    reduced = math.atan2(math.sin(v), math.cos(v))
    assert bottle.point(v, v) == pytest.approx(bottle.point(v, reduced))


@pytest.mark.parametrize("flatten", [-0.1, 1.1, math.inf, -math.inf, math.nan])
def test_flatten_requires_a_finite_fraction(flatten: float) -> None:
    with pytest.raises(ValueError, match="flatten"):
        KleinBottle(flatten=flatten)


@pytest.mark.parametrize("value", [math.nan, math.inf, -math.inf])
def test_point_queries_reject_nonfinite_inputs_even_at_full_flattening(value: float) -> None:
    bottle = KleinBottle(flatten=1)
    with pytest.raises(ValueError, match="u must be finite"):
        bottle.point(value, 0)
    with pytest.raises(ValueError, match="v must be finite"):
        bottle.point(0, value)
    with pytest.raises(ValueError, match="radial must be finite"):
        bottle.offset_point(0, radial=value)
    with pytest.raises(ValueError, match="height must be finite"):
        bottle.offset_point(0, height=value)


def test_custom_offsets_reject_points_outside_the_finite_range() -> None:
    with pytest.raises(ValueError, match="coordinates must be finite"):
        KleinBottle().offset_point(math.pi / 2, radial=1.7e308, height=1.7e308)
    point = KleinBottle(flatten=0.5).offset_point(math.pi / 2, radial=1.7e308, height=1.7e308)
    assert point[1] == pytest.approx(1.7e308 / math.sqrt(2))


@pytest.mark.parametrize("count", [0, -1, True, 3.0, math.inf])
def test_grid_requires_positive_integer_counts(count: int | float) -> None:
    bottle = KleinBottle()
    with pytest.raises(ValueError, match="slices"):
        bottle.grid(slices=cast("int", count))
    with pytest.raises(ValueError, match="rails"):
        bottle.grid(rails=cast("int", count))


def test_custom_profile_preserves_the_seam_and_can_collapse_in_place() -> None:
    start = KleinBottle(radius=5, rim_radius=5, half_height=1, half_width=2)
    assert start.point(0, math.pi / 4) == pytest.approx((5 + math.sqrt(2), 1, 0))
    assert start.grid(slices=4, rails=8)[-1][2] == pytest.approx((3, 0, 0))
    assert KleinBottle(radius=5, rim_radius=5, flatten=0.7).offset_point(0) == (5, 0, 0)
    assert KleinBottle(radius=1e100, rim_radius=1, flatten=1).point(0, 0) == (1, 0, 0)


@pytest.mark.parametrize("name", ["radius", "half_width", "half_height", "rim_radius"])
@pytest.mark.parametrize("value", [0.0, -0.5, math.inf, math.nan])
def test_dimensions_must_be_finite_and_positive(name: str, value: float) -> None:
    with pytest.raises(ValueError, match=name):
        KleinBottle(**{name: value})


def test_outer_radius_requires_headroom() -> None:
    with pytest.raises(ValueError, match="outer radius"):
        KleinBottle(radius=1.7e308, half_height=1.7e308)
