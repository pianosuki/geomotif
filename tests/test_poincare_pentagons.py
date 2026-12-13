import cmath
import math
from collections import defaultdict
from itertools import pairwise

import pytest

from geomotif.core import registry
from geomotif.motifs import PoincarePentagons


def _distance(a: complex, b: complex) -> float:
    return math.acosh(1 + 2 * abs(a - b) ** 2 / ((1 - abs(a) ** 2) * (1 - abs(b) ** 2)))


def test_the_motif_is_registered_in_the_tiling_family():
    slug = "tiling.poincare-pentagons"
    assert slug in registry.names(family="tiling")
    assert registry.create(slug, cutoff=0.984, subdivisions=2) == PoincarePentagons(
        cutoff=0.984, subdivisions=2
    )


def test_the_cutoff_applies_to_centers_and_keeps_the_seed_pointing_up():
    design = PoincarePentagons(cutoff=0.1).build()
    assert len(design.paths) == 5
    corners = {point for path in design.paths for point in (path.points[0], path.points[-1])}
    assert len(corners) == 5
    assert all(math.hypot(*corner) > 0.1 for corner in corners)
    top = max(corners, key=lambda point: point[1])
    assert top[0] == pytest.approx(0.0)
    assert len(PoincarePentagons().build().paths) > len(design.paths)


def test_the_film_patch_has_unique_edges_and_stays_in_the_unit_disk():
    design = PoincarePentagons(cutoff=0.984, subdivisions=2).build()
    assert len(design.paths) == 840
    edges = set()
    for path in design.paths:
        assert not path.closed
        assert len(path.points) == 3
        a, b = path.points[0], path.points[-1]
        edges.add(frozenset((a, b)))
    assert len(edges) == len(design.paths)
    assert all(math.hypot(x, y) < 1.0 for x, y in design)


@pytest.mark.parametrize("subdivisions", [1, 2, 7])
def test_edges_follow_geodesics_with_equal_hyperbolic_intervals(subdivisions):
    design = PoincarePentagons(cutoff=0.984, subdivisions=subdivisions).build()
    lengths = []
    for path in design.paths:
        points = [complex(*point) for point in path.points]
        assert len(points) == subdivisions + 1
        length = _distance(points[0], points[-1])
        lengths.append(length)
        assert [_distance(a, b) for a, b in pairwise(points)] == pytest.approx(
            [length / subdivisions] * subdivisions
        )
    assert lengths == pytest.approx([lengths[0]] * len(lengths))


def test_four_edges_meet_at_right_angles_at_interior_vertices():
    endpoints: defaultdict[complex, set[complex]] = defaultdict(set)
    for path in PoincarePentagons().build().paths:
        a, b = complex(*path.points[0]), complex(*path.points[-1])
        endpoints[a].add(b)
        endpoints[b].add(a)
    interior = {point: neighbors for point, neighbors in endpoints.items() if len(neighbors) == 4}
    assert interior
    assert max(map(len, endpoints.values())) == 4
    for vertex, neighbors in interior.items():
        angles = sorted(
            cmath.phase((neighbor - vertex) / (1 - vertex.conjugate() * neighbor))
            for neighbor in neighbors
        )
        assert [b - a for a, b in pairwise([*angles, angles[0] + math.tau])] == pytest.approx(
            [math.pi / 2] * 4
        )


def test_rotation_is_counterclockwise_in_radians():
    straight_up = PoincarePentagons().build()
    turned = PoincarePentagons(rotation=math.pi).build()
    assert len(turned.paths) == len(straight_up.paths)
    for (x, y), point in zip(straight_up, turned, strict=True):
        assert point == pytest.approx((-y, x))


@pytest.mark.parametrize(
    "kwargs",
    [
        {"cutoff": 0.0},
        {"cutoff": -0.1},
        {"cutoff": 1.0},
        {"cutoff": math.nan},
        {"cutoff": "0.9"},
        {"subdivisions": 0},
        {"subdivisions": 129},
        {"subdivisions": 2.0},
        {"subdivisions": True},
        {"rotation": math.inf},
        {"rotation": math.nan},
    ],
)
def test_bad_parameters_are_refused(kwargs):
    with pytest.raises(ValueError, match=next(iter(kwargs))):
        PoincarePentagons(**kwargs)


def test_a_patch_near_the_disk_boundary_hits_the_tile_limit():
    with pytest.raises(ValueError, match="tiles"):
        PoincarePentagons(cutoff=0.9999, subdivisions=1).build()


def test_a_dense_patch_at_high_resolution_hits_the_point_limit():
    with pytest.raises(ValueError, match="path points"):
        PoincarePentagons(cutoff=0.998, subdivisions=128).build()
