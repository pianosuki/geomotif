"""Look along a closed trefoil and export a view of its wire tunnel.

Run `python examples/camera_rail.py view.svg --progress 0.125` from a
checkout with Geomotif installed. Adjust the progress from 0 to 1.
"""

from __future__ import annotations

import argparse
import math
from pathlib import Path

from geomotif import to_svg
from geomotif.knots import torus_knot
from geomotif.rails import CameraRail
from geomotif.spatial import CameraPose, Design3, Path3, Point3


def trefoil() -> CameraRail:
    """Sample the eye path densely so its straight chords follow the knot."""
    curve = torus_knot(2, 3, major_radius=2.12, minor_radius=0.86)
    return CameraRail.from_curve(
        curve, (i / 480 for i in range(480)), closed=True, near=0.12, focal=500
    )


def rim(pose: CameraPose, radius: float, sides: int) -> tuple[Point3, ...]:
    """Place a ring around this camera with the first vertex at its right."""

    def point(theta: float) -> Point3:
        dx, dy = radius * math.cos(theta), radius * math.sin(theta)
        x, y, z = (
            center + dx * right + dy * up
            for center, right, up in zip(pose.eye, pose.right, pose.vertical, strict=True)
        )
        return x, y, z

    return tuple(point(i * math.tau / sides) for i in range(sides))


def tunnel(rail: CameraRail, u: float) -> Design3:
    """Join corresponding points on the next few rings."""
    rings = [rim(rail.at((u + i / 144) % 1), 0.41, 32) for i in range(2, 16)]
    circles = tuple(Path3(points, closed=True) for points in rings)
    ribs = tuple(Path3(points) for points in zip(*rings, strict=True))
    return Design3(circles + ribs)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--progress", type=float, default=0.125)
    args = parser.parse_args()
    rail = trefoil()
    view = rail.at(args.progress)
    drawing = view.project(tunnel(rail, args.progress))
    with args.output.open("x", encoding="utf-8") as file:
        file.write(to_svg(drawing, width=800, height=480, precision=2, background="#fff"))


if __name__ == "__main__":
    main()
