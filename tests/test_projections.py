"""Registered 3D drawings keep their camera across the CLI and saved designs."""

import json
import math
import re
from array import array
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest

from geomotif import from_spec, to_spec, to_svg
from geomotif.animate import keyframes
from geomotif.cli import main
from geomotif.core import registry
from geomotif.motifs import Cell24View, HopfFibers, KleinBottleView, TorusKnot
from geomotif.spatial import Design3

VIEWS = {
    "spatial.24-cell": Cell24View,
    "spatial.hopf": HopfFibers,
    "spatial.klein-bottle": KleinBottleView,
    "spatial.torus-knot": TorusKnot,
}


@pytest.mark.parametrize(("name", "cls"), VIEWS.items())
def test_spatial_recipe_survives_the_cli_and_specs(tmp_path, name, cls):
    view = registry.create(name, yaw=65.5, pitch=21, perspective=0.4)
    assert isinstance(view, cls)
    assert isinstance(view.wire(), Design3)
    design = view.build()
    assert to_spec(view) == to_spec(design)
    assert from_spec(json.loads(json.dumps(to_spec(view)))) == view
    out = tmp_path / "scene.svg"
    assert (
        main(
            [
                "render",
                name,
                "--yaw",
                "65.5",
                "--pitch",
                "21",
                "--perspective",
                "0.4",
                "--out",
                str(out),
            ]
        )
        == 0
    )
    assert out.read_text() == to_svg(design)


@pytest.mark.parametrize("cls", VIEWS.values())
@pytest.mark.parametrize(
    ("yaw", "pitch", "lens"),
    [
        (-53.4, 27, 0.2),
        (0, 90, 0),
        (156, -90, 0.8),
        (-180, 0, 5e-324),
    ],
)
def test_camera_preserves_all_edges_and_matches_the_orbit_formula(cls, yaw, pitch, lens):
    motif = cls(yaw=yaw, pitch=pitch, perspective=lens)
    mesh = motif.wire()
    radius = max(math.hypot(*point) for path in mesh.paths for point in path.points)
    a, b = map(math.radians, (yaw, pitch))
    for path, screen in zip(mesh.paths, motif.build().paths, strict=True):
        assert path.closed == screen.closed
        assert len(screen.points) == len(path.points)
        x, y, z = path.points[0]
        front = x * math.sin(a) - z * math.cos(a)
        depth = front * math.cos(b) + y * math.sin(b)
        scale = 100 / (radius - lens * depth)
        assert screen.points[0] == pytest.approx(
            (
                scale * (x * math.cos(a) + z * math.sin(a)),
                scale * (y * math.cos(b) - front * math.sin(b)),
            ),
            abs=1e-10,
        )


@pytest.mark.parametrize("cls", VIEWS.values())
def test_camera_track_follows_the_same_wire(cls):
    start = cls(yaw=0)
    end = replace(start, yaw=120)
    assert start.wire() == end.wire()
    frames = keyframes(start, {"yaw": {"keyframes": [[0, 0], [1, 120]]}}, frames=3)
    assert [frame.paths for frame in frames] == [
        replace(start, yaw=a).build().paths for a in (0, 60, 120)
    ]


@pytest.mark.parametrize(
    ("cls", "params"),
    [
        (TorusKnot, {"winding": "2x4"}),
        (TorusKnot, {"thickness": 0}),
        (HopfFibers, {"fibers": 65}),
        (HopfFibers, {"fibers": 2.0}),
        (HopfFibers, {"latitude": math.nan}),
        (KleinBottleView, {"sections": True}),
        (KleinBottleView, {"flatten": 2}),
        (Cell24View, {"turn": math.inf}),
        (Cell24View, {"distance": 1.4}),
        (Cell24View, {"pitch": -91}),
        (TorusKnot, {"yaw": math.inf}),
        (TorusKnot, {"perspective": 0.9}),
    ],
)
def test_bad_parameters_fail_before_drawing(cls, params):
    with pytest.raises(ValueError):
        cls(**params)


def test_klein_rail_continues_on_the_other_lobe_and_collapses_to_one_rim():
    rail = KleinBottleView(sections=20).wire().paths[0]
    assert rail.closed
    assert len(rail.points) == 80
    assert rail.points[0] != rail.points[40]
    assert math.dist(rail.points[39], rail.points[40]) < 3
    (rim,) = KleinBottleView(flatten=1).wire().paths
    assert rim.closed
    assert all(math.isclose(math.hypot(*point), 20) for point in rim.points)


@pytest.mark.parametrize("winding", ["2x3", "2x5", "3x4", "3x7", "4x5", "5x8"])
def test_the_knot_picker_offers_closed_tubes(winding):
    knot = TorusKnot(winding=winding)
    assert all(path.closed for path in knot.wire().paths)
    assert from_spec(to_spec(knot)) == knot


def test_browser_bridge_draws_the_same_wire_and_writes_the_cli_svg():
    script = Path(__file__).resolve().parents[1] / "docs/assets/explore/explore-pybridge.js"
    bridge = script.read_text(encoding="utf-8").split("const PY_CODE = `", 1)[1].split("`;", 1)[0]
    namespace: dict[str, Any] = {}
    exec(compile(bridge, str(script), "exec"), namespace)
    for name, cls in VIEWS.items():
        view = cls(pitch=90)
        params = json.dumps(to_spec(view)["params"])
        packet = iter(array("d", namespace["spatial_wire"](name, params)))
        for path in view.wire().paths:
            assert next(packet) == len(path.points) * (-1 if path.closed else 1)
            assert [(next(packet), next(packet), next(packet)) for _ in path.points] == list(
                path.points
            )
        assert next(packet, None) is None
        assert namespace["export_svg"](name, params) == to_svg(view.build())


def test_pages_and_local_stage_include_the_viewer():
    root = Path(__file__).resolve().parents[1]
    scripts = re.findall(
        r'<script src="([^"]+)"', (root / "docs/assets/explore/index.html").read_text()
    )
    assert "explore-spatial.js" in scripts
    for config in ("Makefile", ".github/workflows/docs.yml"):
        stage = (root / config).read_text()
        for script in scripts:
            assert f"docs/assets/explore/{script}" in stage
