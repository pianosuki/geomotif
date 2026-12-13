"""Regression coverage for cutoffs, transport, and extreme geometry inputs."""

from __future__ import annotations

import cmath
import math
from decimal import Decimal, localcontext
from typing import TYPE_CHECKING

import pytest

from geomotif.core import registry
from geomotif.fibrations import hopf_fiber
from geomotif.knots import sweep_tube
from geomotif.motifs import PoincarePentagons, SpiralArray
from geomotif.polytopes import cell24
from geomotif.surfaces import KleinBottle

if TYPE_CHECKING:
    from geomotif.spatial import Point3


def test_explorer_poincare_range_fits_the_motif_budget() -> None:
    slug = "tiling.poincare-pentagons"
    info = registry.describe(slug)
    params = {param.name: param for param in info.params}
    lower = params["cutoff"].min
    upper = params["cutoff"].max
    most = params["subdivisions"].max
    assert lower is not None
    assert upper is not None
    assert most is not None
    assert 0 < lower < 0.85 < 0.95 < 0.984 <= upper < 1
    assert most == 128
    for cutoff in (lower, upper):
        design = registry.create(slug, cutoff=cutoff, subdivisions=int(most)).build()
        assert 0 < len(design) <= 250_000


@pytest.mark.parametrize("rotation", [0.0, 0.1])
@pytest.mark.parametrize(
    ("level", "radical", "tiles", "edges"),
    [
        (1, 0, (1, 6), (5, 25)),
        (2, 0, (6, 11), (25, 40)),
        (3, 1, (11, 21), (40, 80)),
    ],
)
def test_poincare_shell_crosses_cutoff_as_a_whole(
    level: int,
    radical: int,
    tiles: tuple[int, int],
    edges: tuple[int, int],
    rotation: float,
) -> None:
    with localcontext() as context:
        context.prec = 70
        root_five = Decimal(5).sqrt()
        # The first three shells cross one side, two adjacent sides, and two
        # nonadjacent sides, respectively. The latter has ten tiles.
        distance = level + radical * root_five
        radius = (distance / (root_five + distance)).sqrt()
        nearest = float(radius)
        if Decimal.from_float(nearest) < radius:
            cutoffs = nearest, math.nextafter(nearest, math.inf)
        else:
            cutoffs = math.nextafter(nearest, 0.0), nearest
        assert Decimal.from_float(cutoffs[0]) < radius < Decimal.from_float(cutoffs[1])
    for cutoff, tile_count, edge_count in zip(cutoffs, tiles, edges, strict=True):
        motif = PoincarePentagons(cutoff=cutoff, subdivisions=1, rotation=rotation)
        assert len(tuple(motif.tiles())) == tile_count
        assert len(motif.build().paths) == edge_count


@pytest.mark.parametrize("gap", [1e-4, 1e-7])
def test_tube_transports_nearly_reversed_tangents(gap: float) -> None:
    def circle(u: float) -> Point3:
        return math.cos(u), math.sin(u), 0.0

    angle = math.pi - gap
    first, last = sweep_tube(circle, (0.0, angle), radius=1.0)
    assert first.x_axis == pytest.approx(circle(0.0), abs=1e-11)
    assert last.x_axis == pytest.approx(circle(angle), abs=1e-11)
    assert last.y_axis == pytest.approx((0.0, 0.0, 1.0), abs=1e-11)


def test_tube_rejects_an_actual_reversal() -> None:
    def retraced_line(u: float) -> Point3:
        return u * u, 0.0, 0.0

    with pytest.raises(ValueError, match="reverse direction"):
        sweep_tube(retraced_line, (-1.0, 1.0), radius=1.0)


def test_cell24_keeps_finite_images_when_the_common_factor_overflows() -> None:
    figure = cell24()
    xw, distance, scale = math.pi / 4, 1.415, 1e307
    expected = tuple(
        tuple(scale * coordinate for coordinate in point)
        for point in figure.project(xw=xw, distance=distance)
    )
    assert all(math.isfinite(value) for point in expected for value in point)
    actual = figure.project(xw=xw, distance=distance, scale=scale)
    for point, reference in zip(actual, expected, strict=True):
        assert point == pytest.approx(reference, rel=1e-13, abs=0.0)


def test_hopf_keeps_finite_images_when_the_common_factor_overflows() -> None:
    phase, latitude, scale = math.pi / 2, math.pi / 2 - 1e-6, 1e300
    reference = tuple(scale * value for value in hopf_fiber(phase, 0.0, latitude))
    assert all(map(math.isfinite, reference))
    assert hopf_fiber(phase, 0.0, latitude, scale=scale) == pytest.approx(reference, rel=1e-13)


@pytest.mark.parametrize(
    ("phase", "offset"),
    [(float(2**55), math.pi / 2), (math.pi / 2, -float(2**55)), (1.7e308, 1.7e308)],
)
def test_hopf_keeps_relative_rotation_at_large_angles(phase: float, offset: float) -> None:
    latitude = 0.85
    phase_reduced = math.atan2(math.sin(phase), math.cos(phase))
    offset_reduced = math.atan2(math.sin(offset), math.cos(offset))
    expected = hopf_fiber(phase_reduced, offset_reduced, latitude)
    assert hopf_fiber(phase, offset, latitude) == pytest.approx(expected, rel=1e-13, abs=1e-13)


@pytest.mark.parametrize(
    ("phase", "span"),
    [(float(2**55), 1.0), (-0.81, float(2**55)), (1.7e308, 1.7e308)],
)
def test_spiral_keeps_arm_spacing_and_sweep_at_large_angles(phase: float, span: float) -> None:
    motif = SpiralArray(
        strands=4, start_radius=1.0, end_radius=1.0, phase=phase, theta_span=span, resolution=2
    )
    rotation = cmath.rect(1.0, phase)
    for arm, path in enumerate(motif.build().paths):
        arm_rotation = cmath.rect(1.0, arm * math.pi / 2)
        for i, point in enumerate(path.points):
            expected = rotation * arm_rotation * cmath.rect(1.0, span * (i / 2))
            assert point == pytest.approx((expected.real, expected.imag), rel=1e-13, abs=1e-13)


def test_klein_bottle_preserves_the_rim_during_a_large_contraction() -> None:
    radius, rim, flatten = 1e16, 1.0, math.nextafter(1.0, 0.0)
    bottle = KleinBottle(radius=radius, rim_radius=rim, flatten=flatten)
    expected = ((1 - flatten) * radius + flatten * rim, 0.0, 0.0)
    assert bottle.point(0.0, 0.0) == pytest.approx(expected, rel=1e-13)
    assert bottle.grid(slices=4, rails=4)[0][0] == pytest.approx(expected, rel=1e-13)
