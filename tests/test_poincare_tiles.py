from __future__ import annotations

import math
from itertools import pairwise
from typing import TYPE_CHECKING

import pytest

from geomotif.motifs import PoincarePentagons, PoincareTile

if TYPE_CHECKING:
    from geomotif.core.types import Point


def _edge(a: Point, b: Point) -> frozenset[Point]:
    return frozenset((a, b))


def test_tile_metadata_agrees_with_the_film_patch_edges() -> None:
    motif = PoincarePentagons(cutoff=0.984, subdivisions=2)
    tiles = tuple(motif.tiles())
    assert len(tiles) == 241
    assert isinstance(tiles[0], PoincareTile)
    assert tiles[0].center == (0.0, 0.0)
    assert len({tile.center for tile in tiles}) == len(tiles)
    assert all(math.hypot(*tile.center) < motif.cutoff for tile in tiles)
    assert all(len(tile.corners) == 5 for tile in tiles)

    ordered_edges = dict.fromkeys(
        _edge(a, b) for tile in tiles for a, b in pairwise((*tile.corners, tile.corners[0]))
    )
    assert tuple(ordered_edges) == tuple(
        _edge(path.points[0], path.points[-1]) for path in motif.build().paths
    )


def test_tiles_rotate_centers_and_corners_without_changing_order() -> None:
    unrotated = PoincarePentagons(rotation=0)
    turned = PoincarePentagons(rotation=math.pi / 2, subdivisions=128)
    for a, b in zip(unrotated.tiles(), turned.tiles(), strict=True):
        for (x, y), actual in zip((a.center, *a.corners), (b.center, *b.corners), strict=True):
            assert actual == pytest.approx((-y, x), abs=1e-12)


def test_tiles_have_the_tile_limit_and_are_independent_of_the_point_limit() -> None:
    dense = PoincarePentagons(cutoff=0.998, subdivisions=128)
    assert len(tuple(dense.tiles())) > 241
    with pytest.raises(ValueError, match="path points"):
        dense.build()
    with pytest.raises(ValueError, match="tiles"):
        tuple(PoincarePentagons(cutoff=0.9999).tiles())


@pytest.mark.parametrize("rotation", [0.0, 0.3, math.pi / 2])
def test_tile_mesh_can_weld_by_exact_corner_position(rotation: float) -> None:
    motif = PoincarePentagons(cutoff=0.6, rotation=rotation, subdivisions=1)
    vertices = {point for t in motif.tiles() for point in t.corners}
    assert len(vertices) == 20
    assert vertices == {point for stroke in motif.build().paths for point in stroke.points}
