import math
from dataclasses import replace
from fractions import Fraction
from itertools import pairwise
from random import Random

import pytest

from geomotif.knots import torus_knot
from geomotif.rails import CameraRail, interpolate_pose
from geomotif.spatial import Camera, CameraPose


def axes(pose):
    return pose.right, pose.vertical, pose.forward


def near_pose(actual, expected, *, tolerance=1e-12):
    for a, b in zip((actual.eye, *axes(actual)), (expected.eye, *axes(expected)), strict=True):
        assert a == pytest.approx(b, abs=tolerance)
    assert actual.focal == pytest.approx(expected.focal)
    assert actual.near == pytest.approx(expected.near)


def test_rotations_wrap_at_pi_and_carry_lens_settings():
    a = Camera(roll=math.radians(170), near=0.2, focal=600).pose()
    b = Camera(roll=math.radians(-170), near=0.6, focal=300).pose()
    midpoint = Camera(roll=math.pi, near=0.4, focal=450).pose()
    near_pose(interpolate_pose(a, b, 0.5), midpoint)
    assert interpolate_pose(a, b, 0) is a
    assert interpolate_pose(a, b, 1) is b


def test_half_turns_choose_a_stable_axis():
    a = Camera().pose()
    b = replace(a, right=(-1, 0, 0), vertical=(0, -1, 0))
    near_pose(interpolate_pose(a, b, 0.5), Camera(roll=math.pi / 2).pose())
    b = replace(a, forward=(0, 0, -1), right=(-1, 0, 0))
    assert interpolate_pose(a, b, 0.5).forward == pytest.approx((1, 0, 0))
    b = replace(a, forward=(0, 0, -1), vertical=(0, -1, 0))
    assert interpolate_pose(a, b, 0.5).vertical == pytest.approx((0, 0, 1))


def test_great_circle_rotations_about_arbitrary_axes():
    random = Random(1729)
    for i in range(160):
        u = random.random()
        angle = random.choice([1e-10, 0.7, 2.84, math.pi - 1e-7])
        azimuth = random.uniform(-math.pi, math.pi)
        start = Camera(eye=(1, 0.2, 1.1), roll=azimuth).pose()
        if i % 2:
            start = start.reflected((0, 0, 0), (1, 2, 3))
        x, y, z = (random.uniform(-1, 1) for _ in range(3))
        length = math.hypot(x, y, z)
        x, y, z = x / length, y / length, z / length

        def point(t, start=start, x=x, y=y, z=z):
            c, s = math.cos(t), math.sin(t)
            r = 1 - c
            rows = (
                (c + r * x * x, r * x * y - s * z, r * x * z + s * y),
                (r * x * y + s * z, c + r * y * y, r * y * z - s * x),
                (r * x * z - s * y, r * y * z + s * x, c + r * z * z),
            )
            right, vertical, forward = (
                tuple(math.sumprod(row, v) for row in rows) for v in axes(start)
            )
            return replace(start, right=right, vertical=vertical, forward=forward)

        end = point(angle)
        near_pose(interpolate_pose(start, end, u), point(u * angle))
        near_pose(interpolate_pose(end, start, 1 - u), point(u * angle))


def test_open_rail_uses_travel_distance_and_preserves_camera_basis():
    rail = CameraRail.from_curve(lambda u: (0.0, 0.0, u), [0.0, 1.0, 10.0], focal=127, near=0.03)
    assert rail.length == 10
    for u in (0, 0.1, 0.45, 0.9, 1):
        pose = Camera(eye=(0, 0, u * 10), target=(0, 0, 20), focal=127, near=0.03).pose()
        near_pose(rail.at(u), pose)
    assert rail.at(1) is rail.poses[-1]
    assert rail.at(0.1) is rail.poses[1]


def test_curve_passes_through_both_poles_without_flipping():
    rail = CameraRail.from_curve(
        lambda u: (0.0, math.cos(u), math.sin(u)),
        [i * math.tau / 128 for i in range(128)],
        closed=True,
        orthographic=True,
    )
    for i in range(256):
        view = rail.at(i / 256)
        assert view.right == pytest.approx((1, 0, 0), abs=1e-12)
        assert view.orthographic
        assert view.forward[1] == pytest.approx(-math.sin(math.tau * i / 256), abs=1e-10)


def test_trefoil_rejoins_with_a_continuous_horizon():
    curve = torus_knot(2, 3, major_radius=2.1, minor_radius=0.73)
    rail = CameraRail.from_curve(curve, [i / 240 for i in range(240)], closed=True)
    assert len(rail.poses) == 240
    assert rail.at(0) is rail.at(1)
    near_pose(rail.at(0.000000001), rail.at(1 - 0.000000001), tolerance=1e-6)
    assert rail.at(Fraction(1, 8)) == rail.at(0.125)
    views = [rail.at(i / 1000) for i in range(1001)]
    for a, b in pairwise(views):
        assert math.dist(a.eye, b.eye) <= rail.length / 1000 + 1e-12
        assert math.sumprod(a.vertical, b.vertical) > 0.998


def test_a_reflected_camera_cannot_turn_into_a_direct_view():
    direct = Camera().pose()
    mirror = direct.reflected((0, 0, 0), (0, 0, 1))
    near_pose(interpolate_pose(mirror, mirror, 0.25), mirror)
    with pytest.raises(ValueError, match="handedness"):
        interpolate_pose(mirror, direct, 0.5)
    with pytest.raises(ValueError, match="projection"):
        interpolate_pose(direct, replace(direct, orthographic=True), 0.1)


@pytest.mark.parametrize("value", [-1, 1.001, math.inf, math.nan, True])
def test_progress_must_be_a_unit_fraction(value):
    pose = Camera().pose()
    with pytest.raises(ValueError):
        interpolate_pose(pose, pose, value)
    with pytest.raises(ValueError):
        CameraRail((pose, replace(pose, eye=(0, 0, 2)))).at(value)


def test_a_rail_needs_positive_length_and_distinct_eyes():
    pose = Camera().pose()
    for values in ((pose,), (pose, pose), (pose, replace(pose, eye=(1, 0, 0)), pose)):
        with pytest.raises(ValueError):
            CameraRail(values, closed=len(values) == 3)
    with pytest.raises(TypeError):
        CameraRail((pose, pose), closed=42)  # type: ignore[arg-type]
    with pytest.raises(TypeError):
        CameraRail((pose, Camera()))  # type: ignore[arg-type]
    assert isinstance(pose, CameraPose)


def test_decreasing_parameters_reverse_the_camera_with_the_path():
    rail = CameraRail.from_curve(lambda t: (0.0, 0.0, t), iter((2.0, 1.0, 0.0)))
    middle = rail.at(0.5)
    assert middle.eye == (0.0, 0.0, 1.0)
    assert middle.forward == (0.0, 0.0, -1.0)
    assert middle.vertical == (0.0, 1.0, 0.0)
    assert middle.right == (-1.0, 0.0, 0.0)


def test_reversed_loop_looks_into_the_next_bend():
    curve = torus_knot(2, 3, major_radius=2.12, minor_radius=0.86)
    rail = CameraRail.from_curve(curve, (1 - i / 240 for i in range(240)), closed=True)
    assert rail.at(1) == rail.at(0)
    for current, following in pairwise((*rail.poses, rail.poses[0])):
        assert math.sumprod(current.forward, following.eye) > math.sumprod(
            current.forward, current.eye
        )


@pytest.mark.parametrize("parameters", [(0, 0), (0, 1, 0), (2, 1, 1)])
def test_a_curve_uses_one_direction_of_travel(parameters):
    with pytest.raises(ValueError, match="strictly increasing or decreasing"):
        CameraRail.from_curve(lambda t: (0.0, 0.0, t), parameters)
