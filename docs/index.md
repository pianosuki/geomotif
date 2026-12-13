---
hide:
  - navigation
---

# geomotif

A library for generating and plotting geometric designs, and for controlling
exactly where the points along them land.

<div class="cta-row" markdown>
[Open the explore stage &rarr;](explore/){ .md-button .md-button--primary }
</div>

<div class="strip" markdown>
![](assets/spiral.golden.svg){ .motif }
![](assets/rose.maurer.svg){ .motif }
![](assets/fractal.hilbert.svg){ .motif }
![](assets/tiling.penrose-p3.svg){ .motif }
![](assets/knot.celtic-grid.svg){ .motif }
![](assets/mandala.svg){ .motif }
</div>

```bash
pip install geomotif
```

The core runs on Python 3.12 or later with no dependencies. Matplotlib and
SciPy are optional extras.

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

design = spiral.generate(120, spacing=PowerSpacing(2.5))

for x, y in design:
    ...
```

`build()` returns a design at its native resolution. `generate()` resamples
it along the length of its strokes by default. Designs are immutable, so a
transform returns a new design.

## Space points along a curve

Equal steps through a spiral's parameter can crowd points at the center and
spread them out near the rim. The sampling code measures distance along a
dense polyline so equal spacing follows the length of the stroke. The same
method works for custom motifs. See
[`geomotif.core.sampling`][geomotif.core.sampling] for the sampling API.

[Where the points land →](guide/points.md){ .md-button }

## The catalog

Browse [153 motifs](catalog.md) across 20 families, from spirals and tilings to
Celtic knotwork and camera projections. Composers build patterns from other
motifs.

Designs export to SVG, DXF, CSV, TXT, JSON, PNG, JPEG and plotter SVG in
millimeters. Save a motif's parameters as a spec, or animate a design and
export the frames as a GIF.

[See all of them →](gallery/index.md){ .md-button }

[Orbit a torus knot in Explorer](explore/#spatial.torus-knot) or
[lift a motif into 3D](guide/spatial.md) to view the pool spirals through a
perspective camera or draw a hyperbolic dome.

## Writing your own motifs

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
Try `MyFlower(k=5).generate(400)` in Python or
`geomotif render my-flower --k 5 --out flower.svg`.

Any object with a `build() -> Design` method satisfies the
[`SupportsBuild`][geomotif.core.motif.SupportsBuild] protocol and can be used
as a motif.

[Extending geomotif →](extending.md){ .md-button }

## Drawing and export scope

geomotif works with strokes and points. Its raster writers can antialias
strokes, and its SVG and DXF support is export-only. Use a graphics editor
for fills, gradients and compositing, or a CAD tool for Boolean operations,
constraint solving and offsets beyond a parallel stroke.

Explorer previews the four spatial motifs as 3D wireframes. Their exports
use the 2D projection. Depth shading applies only to the preview.

## Where to go next

- [Where the points land](guide/points.md) for arc length, spacing curves,
  fixed-step placement, and how a point budget is spread across a design that
  has several strokes.
- [Designs, paths and transforms](guide/designs.md) for the data model and
  operators that turn one shape into a pattern.
- [Color, layers and pens](guide/style.md) for which pen draws which stroke,
  and what a layer is for.
- [Exporting](guide/export.md) for SVG, DXF, CSV, TXT, JSON, motif specs, and
  snapping to a grid.
- [Animation](guide/animation.md) for drawing a design on, spinning it,
  sweeping a parameter, and writing the frames as a GIF.
- [Plotting it for real](guide/plotter.md) for paper sizes in millimeters,
  reducing pen-up travel, and the `vpype` bridge.
- [Plotting](guide/plotting.md) for matplotlib helpers in the `plot` extra.
- [The command line](guide/cli.md) for `geomotif render`, `geomotif explore`,
  `geomotif gallery`, and where the flags come from.
- [Extending](extending.md) for the base classes, the conformance contract,
  and publishing a motif as a plugin.
- [API reference](reference/index.md) for public modules and their signatures.
