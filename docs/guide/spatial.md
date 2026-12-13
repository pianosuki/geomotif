# Draw a motif in 3D

## Use a registered projection

The four spatial motifs are public and work in Python, the CLI, spec files
and Explorer. Import their classes from `geomotif.motifs` or use their
registry names on the command line.

| Registry name | Python class |
|---|---|
| `spatial.torus-knot` | `TorusKnot` |
| `spatial.hopf` | `HopfFibers` |
| `spatial.klein-bottle` | `KleinBottleView` |
| `spatial.24-cell` | `Cell24View` |

Set `yaw` and `pitch` in degrees. Set `perspective` from `0` (orthographic)
to `0.8`. Each motif's `.build()` returns a 2D `Design` for plotting or
export.

```python
from geomotif import save_svg
from geomotif.motifs import Cell24View

design = Cell24View(yaw=40).build()
save_svg(design, "cell.svg")
```

The CLI can render the same projection.

```bash
geomotif render spatial.24-cell --yaw 40 --out cell.svg
```

[Open the torus knot in Explorer](../../explore/#spatial.torus-knot) and
drag to orbit the wireframe. See the [Explorer guide](../explorer.md) for
camera controls and animation.

## Build a custom wireframe

Use the [experimental spatial API](../api-policy.md#experimental) to lift a
planar motif such as `SpiralArray` or `PoincarePentagons` into 3D, or to set
up your own camera. Import the helpers from their individual modules and
project the result to a `Design` before export. The registered projections'
experimental `.wire()` method gives you the underlying `Design3` for use
with these helpers.

![Twenty arms around a rippling pool](pool.svg)

## Add ripples to a spiral array

The pool starts with twenty rotated Archimedean spirals, whose radius changes
at a constant rate as they turn. The [catalog](../catalog.md) also has golden
spirals, whose radius grows by a constant factor per turn, and Fibonacci
spirals made from quarter circles with successive Fibonacci radii.

The height function adds five waves around the pool. Each arm has the same
parameter `u` at the corresponding vertex, even when the vertices are
unevenly spaced in the world.

```python
import math
from pathlib import Path

from geomotif import to_svg
from geomotif.motifs import SpiralArray
from geomotif.spatial import Camera, lift

arms = SpiralArray().build()
pool = lift(
    arms,
    plane="xz",
    height=lambda j, u: -0.25 - 0.46 * math.cos(5 * j * math.tau / 20 + 8 * u),
)
camera = Camera(eye=(0, 7, -4.2), focal=618)
still = camera.project(pool)
Path("pool.svg").write_text(
    to_svg(still, width=840, padding=20, stroke="#eeeeee", background="#101012", stroke_width=1.6),
    encoding="utf-8",
)
```

For a moving pool, set `phase=2*d + 0.04*s` on the array, add `0.6*s` inside
the cosine and add `3*d*u**2` to the height. Here `s` counts seconds from
the first chord and `d` moves from zero to one as the camera dives.

## Turn a tiling into a dome

Four right-angled pentagons meet at every interior corner of the tiling. Give
the center of the disk a height of one and the rim a height of zero to lift
the sampled vertices onto a dome. Increase `subdivisions` for more segments
along each geodesic.

```python
from geomotif.motifs import PoincarePentagons

disk = PoincarePentagons(cutoff=0.95).build()
dome = lift(disk, plane="xz").transformed(lambda p: (p[0], 1 - p[0] ** 2 - p[2] ** 2, p[2]))
view = Camera(eye=(1, 1.2, -2), target=(0, 0.4, 0), focal=620)
Path("dome.svg").write_text(
    to_svg(view.project(dome), width=840, background="#f5f5f5"), encoding="utf-8"
)
```

![Hyperbolic pentagons on a dome](dome.svg)

## Put a light in every tile

`build()` draws each shared edge once. Use `tiles()` when each cell needs
its own roof, color or motion. Each `PoincareTile` is available from
`geomotif.motifs` and holds a hyperbolic center that can be much closer to
the rim than the arithmetic mean of its five corners. Adjacent tiles share
exact corner coordinates, so a mesh can use each tuple as a vertex key.

```python
from geomotif.motifs import PoincarePentagons

district = PoincarePentagons(cutoff=0.984, subdivisions=2)
cells = tuple(district.tiles())
assert len(cells) == 241
assert cells[0].center == (0.0, 0.0)
assert len(district.build().paths) == 840
```

The traversal starts at the center and crosses one edge at a time in
breadth-first order. Each reflection reverses the winding. Connect the
corners in the order given, including the last corner back to the first.
Increasing `subdivisions` changes the drawn arcs and leaves the tile
centers and corners alone.

## Turn a 24-cell

A regular 24-cell has 24 vertices, each with eight neighbors. A turn in the
xw plane changes which vertices are closest to the four-dimensional eye.
Project the rotated figure into 3D, then use a second camera to draw it on
the page.

Use `cell24()` to share one immutable `Cell24` across frames.
`figure.project()` returns the 24 projected vertices in order, so you
can put a light on the same corner as the figure turns. For a complete
wire drawing, `figure.wire()` connects those vertices in edge order.

```python
from geomotif.polytopes import cell24

figure = cell24()
phase = 1.17
wire = figure.wire(
    xw=phase, yz=0.81 * phase, xy=0.7 * phase, distance=1.9 / 0.65, scale=2.32 / 0.65
)
lens = Camera(eye=(1.8, 0.7, -7), focal=600)
Path("jewel.svg").write_text(
    to_svg(
        lens.project(wire),
        width=840,
        padding=32,
        stroke="#eeeef1",
        background="#101012",
        stroke_width=1.6,
    ),
    encoding="utf-8",
)
```

![The 96 edges of a regular 24-cell](jewel.svg)

Change only `xw` to see the effect of rotating in four dimensions.
The angles passed to `figure.wire()` use radians. The turns run in xw, yz, xy order. Set `distance`
above `math.sqrt(2)` to keep every possible turn in view of the first eye.
For lights that follow individual vertices, call `figure.project` with
the same arguments. Its points keep their indices through every turn.
Each pair in `figure.edges` names the two endpoints of one wire.

## Sweep a trefoil

The trefoil makes two turns around a torus while winding three times
around its cross-section. Set the vertical radius a little larger than
the minor radius to stretch the knot in depth. Each point on its centerline
carries a circle perpendicular to the direction of travel. Draw some of
those circles and connect equal angles on successive circles to make rails.

```python
from geomotif.knots import sweep_tube, torus_knot
from geomotif.spatial import Design3, Path3

knot = torus_knot(2, 3, major_radius=9.7, minor_radius=5.4, vertical_radius=6.5)
sections = sweep_tube(
    knot,
    (j / 252 for j in range(252)),
    radius=lambda u: 0.89 + 0.48 * math.cos(3 * math.tau * u),
    closed=True,
)
rings = tuple(section.ring(8) for section in sections[::3])
rails = tuple(
    Path3(tuple(section.point(math.tau * j / 6) for section in sections), closed=True)
    for j in range(6)
)
tube = Design3(rings + rails)
view = Camera(eye=(4, -6, -37), focal=780, roll=0.12)
Path("trefoil.svg").write_text(
    to_svg(
        view.project(tube),
        width=840,
        padding=32,
        stroke="#eeeef1",
        background="#101012",
        stroke_width=1.2,
    ),
    encoding="utf-8",
)
```

![Six rails following a trefoil through 84 octagonal sections](trefoil.svg)

Orienting each circle to a fixed reference axis can make a rail switch sides
when the path runs parallel to that axis. `sweep_tube` turns each frame just
enough to follow the next tangent. On a loop, it spreads the rotation between
the last and first frames across the whole path. Omit the repeated endpoint
and let `Path3` close each rail.

The original film uses `tube_section(knot, u, radius=1)` at independent
stations. Use that function when each sample needs its own alignment
with a reference direction. Both functions take a centered difference
at `u ± step`. Choose a step small enough to follow a tight bend and
define your curve on both sides of every sample.

## Ride the trefoil

Place a camera on that same curve. The inside of a bend goes by quickly
and the outside fills the frame. If the camera travels by equal steps in
the knot parameter, it speeds up on the outer lobes. A camera rail measures
progress along the straight chords between sampled positions. Doubling the
number of samples shortens the chords and follows tight bends more closely.

```python
from geomotif.knots import torus_knot
from geomotif.rails import CameraRail

curve = torus_knot(2, 3, major_radius=2.12, minor_radius=0.86)
rail = CameraRail.from_curve(
    curve, (i / 480 for i in range(480)), closed=True, near=0.12, focal=500
)
view = rail.at(1 / 8)
assert rail.at(1) == rail.at(0)
```

![The inside of the trefoil one eighth of the way around](rail.svg)

From a source checkout with geomotif installed, run
`python examples/camera_rail.py view.svg --progress 0.125` to draw this view.
The example uses a handful of rings ahead of the camera. Drawing the whole
knot would show the far side through the tunnel walls. Geomotif clips at
the near plane and leaves hidden lines to the artist.

For an eight-second loop at 60 fps, sample `rail.at(frame / 480)` for
frames 0 through 479. Frame 480 would repeat the start. The first pose
sets the horizon. Use increasing or decreasing parameters in travel order.
For a loop that crosses the parameter seam, keep counting into the next
turn. Scrubbing an existing rail backward keeps its original orientation.
The same parallel transport that guides the rings keeps
the horizon continuous across the join. To choose your own bank at every
waypoint, pass a tuple of poses directly to `CameraRail`. For a turn in
place, use `interpolate_pose(start, end, u)`.

## Link the circles

To trace a Hopf fiber, take two points moving around circles at the same
angular speed. Use the cosine and sine of one angle as the two radii. The
four coordinates together trace a path on the unit sphere in four dimensions.
Change the starting phase of the second point to trace another fiber.

```python
from geomotif.fibrations import hopf_fiber


def fiber(offset: float) -> Path3:
    return Path3(
        tuple(hopf_fiber(math.tau * i / 128, offset, 0.85) for i in range(128)),
        closed=True,
    )


links = Design3(tuple(fiber(math.tau * j / 24) for j in range(24)))
oblique = Camera(eye=(2, 6, -9), focal=540, roll=-0.34)
Path("links.svg").write_text(
    to_svg(
        oblique.project(links),
        width=840,
        padding=32,
        stroke="#eeeef1",
        background="#101012",
        stroke_width=1.25,
    ),
    encoding="utf-8",
)
```

![Twenty-four linked circles in a tilted view](links.svg)

Each call to `hopf_fiber` projects one point into three dimensions.
The projection sends every fiber except the one through its pole to a
circle. Keep just two offsets and turn the camera to see how the circles
link. At latitude zero all offsets describe the same fiber. At π/2 the
projected fiber is a line and the pole has no finite image.

## Trace a Klein bottle

A half twist turns the figure-eight cross-section upside down over one lap.
A rail starting at the top of one lobe meets the opposite lobe after one lap
and returns to its start after two. Use both laps to close the rail along the
surface.

```python
from geomotif.surfaces import KleinBottle

surface = KleinBottle()
grid = surface.grid(slices=128, rails=48)
rings = tuple(Path3(row, closed=True) for row in grid[:-1:4])


def twice(k):
    return Path3(tuple(row[i] for i in (k, -k) for row in grid[:-1]), closed=True)


bottle = Design3(rings + tuple(twice(k) for k in range(2, 24, 3)))
outside = Camera(eye=(18, 16, -33), focal=730, roll=0.2)
Path("bottle.svg").write_text(
    to_svg(
        outside.project(bottle),
        width=840,
        padding=32,
        stroke="#eeeef1",
        background="#101012",
        stroke_width=1.2,
    ),
    encoding="utf-8",
)
```

![A half twist exchanges the lobes of a figure eight](bottle.svg)

The last row repeats the first in reflected order. For example,
`grid[-1][2] == grid[0][-2]`. Use the last row to sample a single lap.
Leave it out when joining two laps. To fly through the inside of a lobe,
move the camera along `surface.offset_point(u, radial=2.23)` and aim
a little farther around the ring. Use radians for `u`.

Try `KleinBottle(flatten=0.7)` to see the shape approach the rim of the
disk. At 1 all the rails coincide. You can draw just the centerline at
that point. See the [surface reference](../reference/surfaces.md) for
dimensions and sampling options.

## Reflect the view in a plane

Reflect the camera's eye and all three viewing directions to preserve the
bank of the original shot. For water two units below the origin, give any
point on that surface and a normal pointing up.

```python
from dataclasses import replace

from geomotif.spatial import Camera

eye = Camera(eye=(1, 6, -4), focal=618, roll=0.47)
pose = eye.pose()
water = pose.reflected((0, -2, 0), (0, 1, 0))
rail = (0, 3, 7)
assert water.project_point(rail) == eye.project_point((0, -7, 7))
across = replace(pose, eye=(20, 6, -4))
```

A `CameraPose` keeps the lens and each axis fixed when you move the eye.
It accepts either handedness, so a second reflection in the same plane
recovers the original view. Use it to project the reflected geometry and
clip that drawing to the water surface in your renderer.

## Keep the same stroke through a camera move

- The low-level spatial API uses radians for angles. The default camera
  looks along positive z with positive y up. Image coordinates are centered at zero. A screen with
  downward y takes `(width/2 + x, height/2 - y)`. SVG export flips y for you.
- Perspective scale is `focal / depth`. Orthographic scale is `focal`.
  Depth is measured along the view axis. Aim straight down with
  `Camera(eye=(0, 10, 0), up=(0, 0, 1))` to choose a horizon.
- `camera.right`, `camera.vertical` and `camera.forward` are perpendicular
  unit vectors in world coordinates. They include the camera's roll.
  When changing coordinate systems, rotate `forward` and `vertical` along
  with the scene. Aim the new camera one unit along the rotated forward
  vector, set `up` to the rotated vertical and leave `roll` at zero.
- `camera.project(pool)` clips at the near plane before division. A stroke
  that leaves the view and returns becomes two strokes with the same style.
  The result has no viewport crop or hidden-surface removal.
- `camera.edges(pool)` keeps the source path and segment numbers for each
  visible piece. Each endpoint carries x, y, depth and scale. Use the indices
  as animation keys while path order and topology stay fixed. A loose point
  has no edges. Use `camera.project_point(point)` to test it separately.
- `camera.unproject((x, y), depth=z)` puts a point back on the same line of
  sight. Two such points at different depths align until the eye moves.
- `path.resampled(count)` on a `Path3` spaces vertices by world distance.
  Project first and use the planar tools when spacing on paper matters.

See the [spatial reference](../reference/spatial.md) for all signatures.
