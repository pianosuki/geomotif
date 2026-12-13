<h1 align="center">geomotif</h1>

<p align="center">
  <em>Generate and plot geometric designs, and control exactly where the points along them land.</em>
</p>

<p align="center">
  <img src="docs/assets/spiral.golden.svg" width="140" alt="golden spiral">
  <img src="docs/assets/rose.maurer.svg" width="140" alt="Maurer rose">
  <img src="docs/assets/fractal.hilbert.svg" width="140" alt="Hilbert curve">
  <img src="docs/assets/tiling.penrose-p3.svg" width="140" alt="Penrose P3 tiling">
  <img src="docs/assets/mandala.svg" width="140" alt="mandala">
</p>

<p align="center">
  <a href="https://pianosuki.github.io/geomotif/explore/#spatial.torus-knot"><img src="docs/assets/spatial.torus-knot.svg" width="140" alt="Trefoil knot"></a>
  <a href="https://pianosuki.github.io/geomotif/explore/#spatial.hopf"><img src="docs/assets/spatial.hopf.svg" width="140" alt="Linked Hopf fibers"></a>
  <a href="https://pianosuki.github.io/geomotif/explore/#spatial.klein-bottle"><img src="docs/assets/spatial.klein-bottle.svg" width="140" alt="Klein bottle"></a>
  <a href="https://pianosuki.github.io/geomotif/explore/#spatial.24-cell"><img src="docs/assets/spatial.24-cell.svg" width="140" alt="Projection of a 24-cell"></a>
</p>

<p align="center">
  <a href="https://pypi.org/project/geomotif/"><img src="https://img.shields.io/pypi/v/geomotif" alt="PyPI"></a>
  <a href="https://pypi.org/project/geomotif/"><img src="https://img.shields.io/pypi/pyversions/geomotif" alt="Python versions"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue.svg" alt="MIT license"></a>
</p>

<p align="center">
  <a href="https://pianosuki.github.io/geomotif/explore/"><strong>Open the explore stage &rarr;</strong></a>
</p>

```bash
pip install geomotif
```

The core runs on Python 3.12 or later with no dependencies. Matplotlib and
SciPy are optional extras.

**[Documentation](https://pianosuki.github.io/geomotif/)** ·
**[Gallery](https://pianosuki.github.io/geomotif/gallery/)** ·
**[catalog](docs/catalog.md)** ·
**[Changelog](CHANGELOG.md)**

---

## From motif to design

A motif builds a design from its parameters. You can transform, plot or
export the resulting design.

```python
from geomotif import PowerSpacing
from geomotif.motifs import SpiralBetween

spiral = SpiralBetween(
    start=(200, 0),  # required — first point (always included)
    end=(20, 0),  # required — last point (always included)
    center=(0, 0),  # point the spiral winds around (default shown)
    turns=3,  # extra full revolutions (default 0)
)

design = spiral.generate(100, spacing=PowerSpacing(2.5))

for x, y in design:
    ...
```

`build()` returns the design at its native resolution. `generate()` resamples
it by count or by step length. Arguments after the count are keyword-only.

```python
spiral.generate(100)  # 100 points, equally spaced
spiral.generate(100, spacing=PowerSpacing(2.5))  # eased distribution
spiral.generate(step=5.0)  # a point every 5 units of real distance
spiral.generate(100, by="parameter")  # parametric instead of arc-length
```

## Space points along a curve

Equal steps through a spiral's parameter can crowd points at the center and
spread them out near the rim. geomotif measures distance along a sampled
polyline so equal spacing follows the length of the stroke. The same method
works for custom motifs. Use `step=` to set a fixed gap for a plotter or a
row of dots and let the length of the stroke determine the count.

→ [Where the points land](https://pianosuki.github.io/geomotif/guide/points/)

## Write your own motif

Choose a base class for the way you describe your geometry. A polar motif
needs a radius function.

```python
import math
from dataclasses import dataclass

from geomotif import PolarMotif, register


@register("my-flower", family="polar")
@dataclass(frozen=True, slots=True)
class MyFlower(PolarMotif):
    """A seven-lobed flower with a ripple on it."""

    k: float = 7.0

    def radius(self, theta: float) -> float:
        return math.sin(self.k * theta) + 0.4 * math.cos(17 * theta)
```

The base class provides arc-length resampling and spacing curves. Registering
the class makes it available by name, with generated CLI flags and spec
serialization. Its designs work with the transforms and exporters.
`MyFlower(k=5).generate(400)` works, and so does
`geomotif render my-flower --k 5 --out flower.svg`.

| Base | You implement |
|---|---|
| `PolarMotif` | `radius(theta) -> float` |
| `ParametricMotif` | `position(u) -> Point` |
| `MultiCurveMotif` | `curves() -> Iterable[Curve]` |
| `PolygonMotif` | `outlines() -> Iterable[Sequence[Point]]` |
| `SegmentMotif` | `nodes()` and `edges()` |
| `LSystemMotif` | an axiom, rewrite rules and a turn angle |
| `LatticeTiling` | `cell()` and `basis()` |
| `SubstitutionTiling` | `seed()`, `subdivide()` and `outline()` |

`ParametricMotif` samples a curve at evenly spaced parameter values.
`PolygonMotif` takes vertices directly, which preserves corners that sampling
can round off.

For other constructions, implement `build()` on a `Motif` subclass and
return a `Design`. Any object with `build() -> Design` also satisfies the
`SupportsBuild` protocol.

### Shipping it as a plugin

Declare a registration function as an entry point in your `pyproject.toml`.

```toml
[project.entry-points."geomotif.motifs"]
my_motifs = "my_package:register_all"
```

geomotif loads plugins on first registry access. Once installed, a plugin's
motifs appear in `geomotif list` and `geomotif show`. `geomotif render` uses
flags generated from their fields, and the motifs support specs and the
conformance suite.

[`examples/plugin/`](examples/plugin) packages Gielis's superformula. CI
checks plugin discovery by installing it in a clean environment on every push.

→ [Extending geomotif](https://pianosuki.github.io/geomotif/extending/)

## What's in the box

The [catalog](docs/catalog.md) lists **153 motifs in 20 families**.
Browse the [gallery](https://pianosuki.github.io/geomotif/gallery/) for
drawings, example code and parameter defaults.

To try the 3D viewer, [open a torus knot](https://pianosuki.github.io/geomotif/explore/#spatial.torus-knot)
and drag to orbit it. All four **spatial** motifs have an interactive
wireframe. Choose **View drawing** to see the flat projection. The **solid**
family displays projected polyhedra on the 2D stage.

| Family | Count | Examples |
|---|---:|---|
| **spatial** | 4 | Torus knots, Hopf fibers, a Klein bottle and a 24-cell that rotates in four dimensions |
| **solid** | 7 | The five Platonic solids, a truncated icosahedron and custom polyhedra defined by vertices and edges |
| **primitive** | 16 | Lines, arcs, circles, ellipses, rectangles, regular polygons, stars with inner and outer radii, star polygons, squircles and point grids |
| **curve** | 18 | Bernoulli and Gerono lemniscates, Cassini ovals, cardioids, limaçons, cycloids, trochoids and the witch of Agnesi |
| **spiral** | 12 | Archimedean, golden, Fibonacci and Euler spirals, arrays of spiral arms and spirals between two endpoints |
| **roulette** | 6 | Hypotrochoids, epitrochoids, hypocycloids, epicycloids, Spirograph patterns and Fourier drawings with epicycles |
| **polar** | 4 | Roses, Maurer roses, phyllotaxis and custom radius functions |
| **harmonic** | 3 | Lissajous figures, harmonic curves and harmonographs |
| **fractal** | 23 | Koch snowflakes, dragon curves, Hilbert and Peano curves, Sierpiński triangles and carpets, Apollonian gaskets and the Barnsley fern |
| **graph** | 7 | Complete, circulant and bipartite graphs, chord diagrams, prime chords, modular addition and multiplication |
| **string-art** | 3 | Parabolic corners, strung polygons and envelopes formed by joining points on two curves |
| **tiling** | 13 | Poincaré pentagons, Cairo pentagons, herringbone, Penrose P2 and P3, Ammann–Beenker and Truchet tilings |
| **sacred** | 7 | Vesica piscis, seed, flower and fruit of life, Metatron's cube, Sri Yantra and the golden rectangle |
| **guilloche** | 3 | Woven bands, layered rosettes and banknote patterns |
| **girih** | 6 | Strapwork tiles, six-pointed stars, tenfold tilings, interlocking decagons, shamsa rosettes and rosette tilings |
| **knot** | 5 | Triquetra, endless knot, circular and square Celtic knots and woven panels with computed crossings |
| **illusion** | 6 | Penrose triangle and stairs, impossible cube, Necker cube, café wall and moiré patterns |
| **voronoi** | 4 | Delaunay triangulations, Voronoi diagrams, inset cells and Lloyd relaxation. Rendering requires SciPy |
| **symmetry** | 1 | Experimental point sets with cyclic or dihedral symmetry and adjustable spacing through relaxation |
| **mandala** | 5 | Rings of repeated motifs, kaleidoscopes, snowflakes, radial spokes and concentric circles |

Use the registry to look up motifs and inspect their parameters.

```python
from geomotif.core import registry

registry.families()  # ('curve', 'fractal', 'girih', 'graph', 'guilloche', ...)
registry.names(family="spiral")  # ('spiral.archimedean', 'spiral.between', ...)
registry.create("polygon.star", points=7, step=3)
registry.describe("egg").params  # name, type, default for each
registry.describe("voronoi.diagram").available  # False without the [scipy] extra
```

## Draw a 3D wireframe

Each spatial motif saves the camera angles and perspective in its recipe.
In Python, `.build()` returns a 2D `Design` you can plot or export. The
[spatial guide](docs/guide/spatial.md#use-a-registered-projection) shows
how to render the same view from the command line.

For custom geometry, the experimental 3D API lets you
[lift a tiling onto a dome](docs/guide/spatial.md#turn-a-tiling-into-a-dome),
[sweep a tube along a trefoil](docs/guide/spatial.md#sweep-a-trefoil) or
[move a camera along the knot](docs/guide/spatial.md#ride-the-trefoil)
with a `CameraRail`.

## Designs, paths and points

A `Design` holds `Path` polylines and loose `points` for dots or scatter
plots. Iterating over it gives a flat stream of coordinates.

```python
len(design)  # total point count
design.bounds  # Bounds(min_x, min_y, max_x, max_y)
design + other  # overlay
design.fit(800, 600, padding=20)  # scale and center onto a canvas
design.flipped_y()  # y-down (screen/SVG) coordinates
```

Designs are immutable. Operations return a new design, and construction
rejects NaN and infinity.

```python
import math

from geomotif import Affine, jitter, radial_repeat, tile

rosette = radial_repeat(petal, 12)  # the mandala workhorse
lattice = tile(cell, 8, 8, dx=20, dy=20, stagger=0.5)
turned = design.transformed(Affine.rotate(math.pi / 6))
loose = jitter(design, 0.5, seed=7)  # reproducible irregularity
aligned = design.snapped(0.5)  # every point onto a half-unit grid
```

`Affine` composes with `@`. The right-hand transform applies first, as in
`(m @ n)(p) == m(n(p))`.

→ [Designs, paths and transforms](https://pianosuki.github.io/geomotif/guide/designs/)

## Exporting

```python
from geomotif import save_design, save_dxf, save_gif, save_points, save_spec, save_svg

save_points(design, "points.csv")  # x,y — for anything that just wants numbers
save_design(design, "design.txt")  # strokes kept apart, a blank line between them
save_svg(design, "design.svg", width=800)  # anything that displays
save_dxf(design, "design.dxf", layer="CUTS")  # anything that cuts, mills or plots
save_gif(frames, "design.gif")  # an animation, LZW and all
save_spec(motif, "design.json")  # the recipe, not the points
```

The writers use the Python standard library. SVG fits the design to the
canvas before writing and expresses `stroke_width` in SVG units. DXF uses
R12 `POLYLINE`/`VERTEX` entities. Support for `LWPOLYLINE` starts with R14.

A spec is an editable JSON file that records the motif and its parameters.
You can use the same spec to build a design at a different point count. A
mandala with 330 KB of coordinates can fit in a 1.5 KB spec.

```json
{
  "geomotif": "1.4.0",
  "motif": "spiral.fibonacci",
  "params": { "quarters": 9, "size": 10.0 }
}
```

A motif parameter can hold a nested spec, as in a mandala's rings. The spec
writer rejects the two motifs that require a Python function.

→ [Exporting](https://pianosuki.github.io/geomotif/guide/export/)

## Command line

```bash
geomotif list                                   # every motif, grouped by family
geomotif show rose                              # docs, parameters, defaults
geomotif render rose --n 5 --samples 400 --out rose.svg
geomotif render spiral.golden --samples 300 --ease power:2.5 --out s.csv
geomotif render fractal.hilbert --depth 6 --out h.dxf --fit 800x800
geomotif render --spec my-design.json --out out.svg
geomotif render tiling.truchet --out plot.svg --paper a4 --optimize
geomotif render fractal.hilbert --out hilbert.gif --frames 60
geomotif render fractal.hilbert --out hilbert.gif --frames 60 --hold 12
geomotif explore rose --out rose.html           # sliders for its parameters
geomotif gallery --out gallery                  # catalog images and a manifest
geomotif demo
```

The CLI uses `argparse`. Motif flags, `describe()` and the spec format get
their parameters from the same dataclass fields.

- For a Python function, nested motif or point set, the CLI uses the value
  from the registered example. `geomotif render voronoi.cells --inset 0.2`
  applies your inset to the example's point set. Install the `scipy` extra to
  run it.
- Control sampling with `--samples`, `--stride` and `--ease`. The CLI
  reserves `points`, `count`, `step` and `spacing` for motif parameters.

Without `--out` the points go to stdout as CSV, so the command pipes.

→ [The command line](https://pianosuki.github.io/geomotif/guide/cli/)

## Color, layers and pens

A `Style` gives a stroke a layer, color and width. Styles live in
`Design.meta` so a `Path` only needs to store geometry. Use layers to assign
strokes to different pens.

```python
from geomotif import layer, styled
from geomotif.io.plotter import optimize, save_plotter_svg

drawing = layer(
    styled(outline.build(), layer="black", stroke="#000"),
    styled(shading.build(), layer="red", stroke="#c00"),
)
save_plotter_svg(optimize(drawing), "two-pens.svg", paper="a4")
```

The file uses millimeters and opens as two layers in Inkscape and
[`vpype`](https://vpype.readthedocs.io/). For direct conversion, use
`to_vpype(design)`. Within each layer, `optimize` joins strokes where their
ends meet and reorders them to reduce pen-up travel. In a Truchet tiling, this
can bring 72 strokes and 2,742 units of pen-up travel down to 13 strokes and
533 units with the same lines on paper.

→ [color and layers](https://pianosuki.github.io/geomotif/guide/style/) ·
[Plotting it for real](https://pianosuki.github.io/geomotif/guide/plotter/)

## Animation

```python
from geomotif.animate import draw_on, spin, sweep
from geomotif.io.gif import save_gif
from geomotif.motifs import HilbertCurve

save_gif(draw_on(HilbertCurve(depth=5).build(), frames=60), "hilbert.gif")
```

`draw_on` uses arc length to reveal a design at a constant pen speed. `spin`
rotates the design, and `sweep` rebuilds a motif for each value of a parameter.
All three return tuples of designs that work with transforms and exporters.
The GIF writer uses the standard library.

→ [Animation](https://pianosuki.github.io/geomotif/guide/animation/)

## Plotting

Use the `plot` extra to show a design and its points on a graph.

```python
import matplotlib.pyplot as plt

from geomotif.plotting import DARK, plot_comparison, plot_design

plot_design(design, show_points=True, center=(0, 0), title="my spiral")
plt.show()
```

Use `plot_comparison` to compare spacing curves for one motif at a fixed
point count, or `plot_grid` to draw designs side by side. Set `palette=` to
`LIGHT` or `DARK` in either function.

## Spacing curves

The built-in curves subclass `SpacingCurve`. For a custom curve, implement
`ease(t)` from [0, 1] to [0, 1] or pass a callable with the same range. Most
built-ins take `mode="in"` (spacing
gradually increases), `"out"` (gradually decreases) or `"in_out"`.

| Curve | Character |
|---|---|
| `LinearSpacing()` | equal spacing (default) |
| `PowerSpacing(exponent, mode)` | adjustable bias, with equal spacing at 1 |
| `QuadraticSpacing(mode)` | classic t² easing |
| `CubicSpacing(mode)` | classic t³ easing |
| `SineSpacing(mode)` | gentle bias |
| `ExponentialSpacing(mode, strength)` | dramatic clustering, tunable |
| `CircularSpacing(mode)` | quarter-arc profile |
| `SmoothstepSpacing()` | inherently in-out, dense at both ends |
| `ReversedSpacing(curve)` | mirror any curve, including plain callables |
| `CompositeSpacing(*curves)` | chain eases left to right |
| `TableSpacing(points)` | draw the curve by hand from control points |

## Notes on geometry

- Angles use the standard math convention (y-up). For a coordinate system whose
  y-axis points down (screen/raster style), call `design.flipped_y()` or pass
  `flip_y=True` to `fit`.
- Spacing is measured along the curve. The straight-line gap between points
  can be smaller on tight bends.
- `by="parameter"` restores parametric spacing, which visually compresses
  toward tight sections.
- For `SpiralBetween`, an endpoint at the center gives a radial line.
  Identical start and end with `turns=0` give coincident points.

## Development

```bash
git clone https://github.com/pianosuki/geomotif && cd geomotif
pip install -e . --group dev    # editable install + pytest, matplotlib, scipy
make check                      # ruff, ruff-format, mypy strict, pytest
make docs-serve                 # the documentation site, with live reload
```

`make docs-gen` regenerates the derived documentation and `make docs-check`
fails if the committed part of it has fallen behind the code. Both run in CI,
along with the test suite on 3.12/3.13/3.14/3.15 across Linux, macOS and Windows, a
job that installs the package with no extras at all, and a job that installs
`examples/plugin/` into a clean environment.

## License

[MIT](LICENSE)
