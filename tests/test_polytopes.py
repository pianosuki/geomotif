import math
from collections import Counter
from dataclasses import FrozenInstanceError

import pytest

from geomotif.polytopes import Cell24, Point4, cell24
from geomotif.spatial import Camera, Design3, Path3


def test_shared_figure_has_a_public_type_and_fixed_topology():
    figure: Cell24 = cell24()
    vertex: Point4 = figure.vertices[0]
    assert vertex == (-1.0, -1.0, 0.0, 0.0)
    assert figure is cell24()
    assert figure == Cell24()
    with pytest.raises(FrozenInstanceError):
        figure.edges = ()  # type: ignore[misc]
    with pytest.raises(TypeError):
        Cell24(vertices=(), edges=())  # type: ignore[call-arg]


def test_cell24_vertices_follow_coordinate_and_sign_order():
    assert cell24().vertices == (
        (-1, -1, 0, 0),
        (1, -1, 0, 0),
        (-1, 1, 0, 0),
        (1, 1, 0, 0),
        (-1, 0, -1, 0),
        (1, 0, -1, 0),
        (-1, 0, 1, 0),
        (1, 0, 1, 0),
        (0, -1, -1, 0),
        (0, 1, -1, 0),
        (0, -1, 1, 0),
        (0, 1, 1, 0),
        (-1, 0, 0, -1),
        (1, 0, 0, -1),
        (-1, 0, 0, 1),
        (1, 0, 0, 1),
        (0, -1, 0, -1),
        (0, 1, 0, -1),
        (0, -1, 0, 1),
        (0, 1, 0, 1),
        (0, 0, -1, -1),
        (0, 0, 1, -1),
        (0, 0, -1, 1),
        (0, 0, 1, 1),
    )


def test_cell24_edges_join_nearest_neighbors_in_index_order():
    figure = cell24()
    nearest = tuple(
        (k, h)
        for k, vertex in enumerate(figure.vertices)
        for h in range(k)
        if sum((a - b) ** 2 for a, b in zip(vertex, figure.vertices[h], strict=True)) == 2
    )
    assert figure.edges == nearest
    assert len(figure.edges) == 96
    assert Counter(index for edge in figure.edges for index in edge) == dict.fromkeys(range(24), 8)


def test_perspective_scales_all_three_coordinates_by_rotated_depth():
    figure = cell24()
    assert figure.project(distance=3, scale=6) == tuple(
        (x * (6 / (3 - w)), y * (6 / (3 - w)), z * (6 / (3 - w))) for x, y, z, w in figure.vertices
    )
    # A distance below the circumradius can work for a particular orientation.
    assert len(figure.project(distance=1.125)) == 24


def test_rotation_signs_and_order():
    points = cell24().project(xw=math.pi / 6, yz=math.pi / 2, xy=math.pi / 2, distance=2, scale=3)
    # (0, 1, 1, 0) turns about x to (0, -1, 1, 0), then about z to (1, 0, 1, 0).
    assert points[11] == pytest.approx((1.5, 0, 1.5), abs=1e-12)
    # (1, 0, 0, 1) gains x and loses w, then the xy turn moves its x into y.
    x, w = (math.sqrt(3) + 1) / 2, (math.sqrt(3) - 1) / 2
    assert points[15] == pytest.approx((0, 3 * x / (2 - w), 0), abs=1e-12)


def test_wire_converts_each_edge_to_an_open_spatial_path():
    figure = cell24()
    params = {"xw": 0.3, "yz": -0.2, "xy": 0.5, "distance": 4.0, "scale": 2.0}
    points = figure.project(**params)
    wire = figure.wire(**params)
    assert wire == Design3(tuple(Path3((points[k], points[h])) for k, h in figure.edges))
    assert len(Camera().project(wire).paths) == 96


@pytest.mark.parametrize(
    ("params", "message"),
    [
        ({"xw": math.inf}, "xw"),
        ({"yz": math.nan}, "yz"),
        ({"xy": -math.inf}, "xy"),
        ({"distance": math.inf}, "distance"),
        ({"distance": 0.0}, "distance"),
        ({"distance": 1.0}, "distance must exceed rotated w"),
        ({"distance": 0.5}, "distance must exceed rotated w"),
        ({"distance": 1.25, "xw": math.pi / 4}, "distance must exceed rotated w"),
        ({"scale": math.nan}, "scale"),
        ({"scale": 0.0}, "scale"),
        ({"scale": -1.0}, "scale"),
        ({"distance": 1.5, "scale": 1e308}, "projection outside finite range"),
        ({"distance": 1e308, "scale": 1e-308}, "projection outside finite range"),
    ],
)
def test_invalid_projections_raise_value_error(params, message):
    with pytest.raises(ValueError, match=message):
        cell24().project(**params)
