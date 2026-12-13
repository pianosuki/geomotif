import math

import pytest

from geomotif import Design, Path, from_spec, styled, to_dxf, to_spec, to_svg
from geomotif.core import registry
from geomotif.motifs import SpiralArray
from geomotif.spatial import Camera, Design3, Path3, lift

ORIGIN = (0, 0, 0)


def test_pool_winding_and_projection_match_the_reference_frame():
    # Check the first vertex in world coordinates and on a 1280 by 720 canvas.
    flat = registry.create("spiral.array").build()
    assert len(flat.paths) == 20
    lifted = lift(
        flat,
        plane="xz",
        height=lambda j, u: -0.25 - 0.46 * math.cos(math.tau * j / 4 + 8 * u),
    )
    start = lifted.paths[0].points[0]
    assert start == pytest.approx((8.1, -0.71, 0))
    camera = Camera(eye=(0, 7, -4.2), focal=618)
    point = camera.project_point(start)
    assert point is not None
    assert (640 + point.x, 360 - point.y, point.depth) == pytest.approx(
        (1210.646705673834, 385.73489736070383, 8.772152630039326)
    )
    assert all(math.hypot(*p.points[-1]) == pytest.approx(0.47) for p in flat.paths)
    assert "<svg" in to_svg(camera.project(lifted))


def test_spiral_sweep_and_radial_parameter_are_independent():
    a, b = SpiralArray(2, 0, 8, -math.pi, math.pi / 2, power=2, resolution=2).build().paths
    assert a.points[1] == pytest.approx((2, 0))
    assert b.points[-1] == pytest.approx((0, 8))
    assert not a.closed


@pytest.mark.parametrize(
    "kw",
    [
        {"strands": 0},
        {"resolution": True},
        {"strands": 1_000_000},
        {"start_radius": -1},
        {"power": 0},
        {"phase": math.inf},
        {"theta_span": math.nan},
    ],
)
def test_bad_spiral_parameters(kw):
    with pytest.raises(ValueError):
        SpiralArray(**kw)


def test_near_plane_clips_before_division_preserving_depth_indices_and_styles():
    camera = Camera(eye=ORIGIN, target=(0, 0, 1), focal=4, near=1)
    world = Design3(
        (Path3(((0, 1, -2), (0, 1, 0))), Path3(((-4, 0, 2), (-2, 0, 0), (2, 0, 0), (4, 0, 2)))),
        ((-4, 1, -1), (2, 1, 1)),
        {"path-style": ("hidden", "visible"), "point-style": (1, 2), "name": "gap"},
    )
    result = camera.project(world)
    assert result.paths == (Path(((-8, 0), (-12, 0))), Path(((12, 0), (8, 0))))
    assert result.points == ((8.0, 4.0),)
    assert result.meta == {"path-style": ("visible", "visible"), "point-style": (2,), "name": "gap"}
    left, right = camera.edges(world)
    assert (left.path_index, left.edge_index, right.edge_index) == (1, 0, 2)
    assert left.end == (-12.0, 0.0, 1.0, 4.0)
    assert right.end.scale == 2
    assert camera.project_point((0, 0, -1)) is None


def test_cut_a_closed_path_once_and_preserve_its_visible_seam():
    camera = Camera(eye=ORIGIN, target=(0, 0, 1), near=1)
    square = Path3(((0, 0, 2), (1, 0, 0), (1, 1, 2), (0, 1, 2)), closed=True)
    world = Design3((square,))
    (line,) = camera.project(world).paths
    assert not line.closed
    assert len(line) == 5
    assert [edge.edge_index for edge in camera.edges(world)] == [0, 1, 2, 3]
    assert Camera().project(world).paths[0].closed


@pytest.mark.parametrize("orthographic", [False, True])
def test_camera_round_trip_and_parallax(orthographic):
    camera = Camera(
        eye=(2, 4, -5), target=(1, 2, 3), roll=0.46, focal=15, orthographic=orthographic
    )
    flat = (9, -8)
    points = [camera.unproject(flat, depth=z) for z in (4, 16)]
    for point, depth in zip(points, (4, 16), strict=True):
        assert camera.project_point(point) == pytest.approx(
            (*flat, depth, 15 if orthographic else 15 / depth)
        )
    shifted = Camera(eye=(1, 0, -12), target=(1, 0, 0), focal=8)
    near, far = (Camera(focal=8).unproject(flat, depth=z) for z in (4, 16))
    first, second = shifted.project_point(near), shifted.project_point(far)
    assert first is not None
    assert second is not None
    assert first.x == pytest.approx(7)
    assert second.x == pytest.approx(8.5)


def test_lift_preserves_path_clock_and_point_order():
    flat = Design((Path(((0, 1), (0, 2), (1, 2)), closed=True),), ((5, 6),))
    world = lift(flat, plane="yz", height=lambda i, u: i + u)
    assert world.paths[0].points[2] == (2 / 3, 1.0, 2.0)
    assert world.points == ((1.0, 5.0, 6.0),)
    assert world.transformed(lambda p: (p[1], p[2], p[0])).points == ((5.0, 6.0, 1.0),)
    assert Camera(focal=12).project(lift(flat)) == flat


def test_a_released_planar_spec_keeps_its_styles_through_projection_and_export():
    recipe = {
        "geomotif": "1.3.2",
        "motif": "star",
        "params": {"points": 7, "radius": 42.0, "center": [2.0, -1.0]},
    }
    flat = styled(from_spec(recipe).build(), layer="pen1", stroke="red")
    projected = Camera(orthographic=True).project(lift(flat))
    assert to_spec(projected) == to_spec(flat)
    assert to_svg(projected) == to_svg(flat)
    assert to_dxf(projected) == to_dxf(flat)


def test_world_resampling_handles_a_pause_and_a_closed_seam():
    path = Path3((ORIGIN, ORIGIN, (0, 0, 3), (4, 0, 3)))
    assert path.length == 7
    assert path.resampled(8).points[4] == pytest.approx((1, 0, 3))
    assert Path3((ORIGIN,)).resampled(5).points == (ORIGIN,) * 5
    loop = Path3(path.points, closed=True)
    assert loop.length == 12
    assert loop.resampled(12).points[-1] == pytest.approx((0.8, 0, 0.6))


@pytest.mark.parametrize(
    "kw",
    [
        {"eye": ORIGIN},
        {"up": (0, 0, 1)},
        {"roll": math.nan},
        {"focal": 0},
        {"eye": (math.inf, 0, -1)},
        {"near": -1},
    ],
)
def test_camera_rejects_undefined_frames(kw):
    with pytest.raises(ValueError):
        Camera(**kw)


def test_bad_world_data_fails_before_export():
    with pytest.raises(ValueError):
        Path3(((1, 2, math.nan),))
    with pytest.raises(ValueError):
        Camera().unproject((0, 0), depth=0)
    with pytest.raises(ValueError):
        lift(Design(), plane="xx")  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        Path3(()).resampled(4)
    with pytest.raises(ValueError):
        Path3((ORIGIN,)).resampled(0)


def test_rolled_camera_keeps_its_frame_in_a_new_coordinate_system():
    camera = Camera(eye=(2, 1, -4), target=(-1, 2, 3), up=(1, 4, -1), focal=500, roll=0.8)
    axes = (camera.right, camera.vertical, camera.forward)
    for i, axis in enumerate(axes):
        assert math.hypot(*axis) == pytest.approx(1)
        assert math.sumprod(axis, axes[(i + 1) % 3]) == pytest.approx(0, abs=1e-14)

    def turn(v):
        return v[2], v[1], -v[0]

    def shift(v):
        x, y, z = turn(v)
        return x + 14, y + 3, z - 6

    eye = shift(camera.eye)
    moved = Camera(
        eye=eye,
        target=tuple(a + b for a, b in zip(eye, turn(camera.forward), strict=True)),
        up=turn(camera.vertical),
        focal=camera.focal,
    )
    assert moved.right == pytest.approx(turn(camera.right))
    for point in (ORIGIN, (2, 1, 5), (-2, -3, 2)):
        assert moved.project_point(shift(point)) == pytest.approx(camera.project_point(point))


def test_a_crossing_at_extreme_opposite_depths_is_direction_independent():
    camera = Camera(eye=ORIGIN, target=(0, 0, 1), near=1)
    a, b = (1, 0, -1e308), (3, 0, 1e308)
    design = Design3((Path3((a, b, a)),))
    incoming, outgoing = camera.edges(design)
    assert tuple(incoming.start) == tuple(outgoing.end) == (2.0, 0.0, 1.0, 1.0)
    assert camera.project(design).paths[0].points[0] == (2, 0)


def test_banked_pose_reflects_rays_without_flipping_the_screen():
    from dataclasses import replace

    camera = Camera(eye=(1.2, 6, -4.2), focal=618, roll=0.47, near=0.1)
    pose = camera.pose()
    water = pose.reflected((0, -2, 0), (0, 7, 0))
    assert water.eye == pytest.approx((1.2, -10.0, -4.2))
    assert water.focal == camera.focal
    assert water.near == camera.near
    for screen in ((0, 0), (44, -120), (-100, 29)):
        for d in (0.2, 14, 100):
            x, y, z = camera.unproject(screen, depth=d)
            mirror = (x, -4 - y, z)
            assert water.project_point(mirror) == pytest.approx((*screen, d, 618 / d), abs=1e-10)
            assert water.unproject(screen, depth=d) == pytest.approx(mirror)
    assert water.reflected((0, -2, 0), (0, -1, 0)) == pose
    assert replace(pose, eye=(1e22, 0, 0)).right == camera.right


def test_pose_rejects_invalid_axes_and_planes():
    from dataclasses import replace

    pose = Camera().pose()
    with pytest.raises(ValueError, match="plane normal"):
        pose.reflected(ORIGIN, ORIGIN)
    for bad in (
        {"right": (1, 0, 1)},
        {"forward": pose.vertical},
        {"vertical": ORIGIN},
        {"eye": (math.inf, 0, 0)},
        {"focal": 0},
        {"near": -1},
    ):
        with pytest.raises(ValueError):
            replace(pose, **bad)


def test_short_end_of_a_deep_crossing_survives_both_orders():
    camera = Camera(eye=ORIGIN, target=(0, 0, 1), near=1)
    distant, close = (1e20, 0.0, -1e20), (0.0, 0.0, 2.0)
    shape = Design3((Path3((distant, close)), Path3((close, distant))))
    out, back = camera.edges(shape)
    assert out.start == back.end == (1.0, 0.0, 1.0, 1.0)
    assert out.end == back.start
    a, b = camera.project(shape).paths
    assert a.points == b.points[::-1]


@pytest.mark.parametrize("x", [-1.5e308, 1.5e308])
def test_camera_projection_rejects_overflow_before_clipping(x):
    camera = Camera(eye=(-x, 0, 0), target=(-x, 0, 1))
    point = (x, 0, 1)
    shape = Design3((Path3(((0, 0, -1), point)),))
    for view in (camera, camera.pose()):
        with pytest.raises(ValueError, match="camera coordinates outside finite range"):
            view.project_point(point)
        with pytest.raises(ValueError, match="camera coordinates outside finite range"):
            tuple(view.edges(shape))
        with pytest.raises(ValueError, match="camera coordinates outside finite range"):
            view.project(shape)


@pytest.mark.parametrize("orthographic", [False, True])
def test_unproject_at_near_plane_rounds_to_a_visible_point(orthographic):
    camera = Camera(near=0.1, orthographic=orthographic)
    for lens in (camera, camera.pose()):
        p = lens.unproject((0.0, 0.0), depth=0.1)
        image = lens.project_point(p)
        assert image is not None
        assert (image.x, image.y, image.depth) == pytest.approx((0.0, 0.0, 0.1))
        assert lens.project_point((0.0, 0.0, -11.9)) is None
    distant = Camera(eye=(0, 0, -1e20), near=0.1, orthographic=orthographic)
    with pytest.raises(ValueError, match="represent"):
        distant.unproject((0, 0), depth=0.1)


@pytest.mark.parametrize("component", [math.ulp(0.0), 1.5e308])
def test_camera_direction_retains_unit_length_at_precision_extremes(component):
    camera = Camera(eye=ORIGIN, target=(component, component, 0))
    assert camera.forward == pytest.approx((math.sqrt(0.5), math.sqrt(0.5), 0))
    assert camera.pose().forward == camera.forward


@pytest.mark.parametrize("roll", [0.0, 0.77, math.pi / 2])
def test_pose_preserves_view_when_up_is_nearly_parallel(roll):
    target = (1, 2, 3)
    camera = Camera(eye=ORIGIN, target=target, up=(1, 2 + 6e-12, 3), roll=roll, focal=820)
    pose = camera.pose()
    assert math.sumprod(pose.right, pose.forward) == pytest.approx(0, abs=1e-14)
    assert math.sumprod(pose.vertical, pose.forward) == pytest.approx(0, abs=1e-14)
    image = pose.project_point(target)
    assert image is not None
    assert (image.x, image.y) == pytest.approx((0, 0), abs=1e-11)
    assert camera.project_point(target) == image


@pytest.mark.parametrize("orthographic", [False, True])
def test_unproject_refuses_an_unrepresentable_sight_line(orthographic):
    camera = Camera(eye=(1e16, 0, 0), target=(1e16, 0, 1), orthographic=orthographic)
    for lens in (camera, camera.pose()):
        with pytest.raises(ValueError, match="sight line"):
            lens.unproject((1, 0), depth=1)
        assert lens.unproject((2, 0), depth=1) == (1e16 + 2, 0, 1)
