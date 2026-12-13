# API compatibility

geomotif follows [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## The boundary

Public Python names are documented in [the reference](reference/index.md),
exported in `__all__` and have no leading underscore. The public API includes
the following.

- `geomotif` exports the core model, motif bases, spacing curves,
  transforms, registry and I/O functions.
- `geomotif.motifs` and `geomotif.compose` each expose a flat namespace for
  catalog classes.
- `geomotif.bases`, `geomotif.core.*`, `geomotif.io.*`, `geomotif.plotting`,
  `geomotif.animate`, `geomotif.explore`, `geomotif.cli`.
- The `geomotif` command and its options.
- The `geomotif.motifs` entry-point group.
- The spec file format.

Internal details include names beginning with `_` at any depth, such as
`geomotif.motifs._common` and `geomotif.io.points._rounder`. Motif definition
modules such as `geomotif.motifs.spirals` are internal. Import `GoldenSpiral`
from `geomotif.motifs`.

`build()` promises a polyline smooth at plotting resolution with the
specified corners, endpoints and closure. The exact number and position of
sampled vertices can change. Human-readable text can change too, including
`geomotif list` formatting, error messages and docstrings.

## Compatibility within a major version

- Public imports keep working from the same paths.
- Call signatures keep existing parameters in the same order and under the
  same names. A new keyword-only argument must default to existing behavior.
- Registered motifs stay available under the same names. For example,
  `spiral.golden` stays `spiral.golden`.
- A spec written by 1.x loads in every later 1.x. The `"geomotif"` key records
  the writer's version for information only.
- Export formats keep their structure. Precision defaults and whitespace may
  change.
- A motif that satisfies the conformance suite in 1.x still does in 1.y.

A new motif, a new spacing curve, a new keyword argument with a
behavior-preserving default, and a new export format are all **minor**
releases. Anything that would make correct 1.x code stop working is **major**.

A spelling correction to a public name counts as a breaking change. This
applies to `__all__` exports, public parameters, CLI flags, registry names
and spec keys. Check new names against [the style guide](style-guide.md)
before release.

The registered camera projections in `geomotif.motifs` are public. The
guarantees cover `TorusKnot`, `HopfFibers`, `KleinBottleView` and
`Cell24View`, their registry names and camera parameters, and the 2D
`Design` from `.build()`.

## Experimental

Modules or classes marked **experimental** in their docstrings may change
parameters or output in a minor release. The changelog records those changes.
Public names keep the compatibility guarantees they shipped with.

The registered camera projections' `.wire()` method and the underlying
`Design3` are experimental, along with the following modules.

- `geomotif.fibrations` provides [stereographic Hopf fibers](guide/spatial.md#link-the-circles).
- `geomotif.knots` provides [3D centerlines and tube sweeps](guide/spatial.md#sweep-a-trefoil).
  The planar weaves in `geomotif.motifs.knots` follow the public motif contract.
- `geomotif.polytopes` provides [four-dimensional wire geometry](guide/spatial.md#turn-a-24-cell)
  for the regular 24-cell.
- `geomotif.rails` provides [oriented camera paths](guide/spatial.md#ride-the-trefoil).
- `geomotif.spatial` provides [3D paths and cameras](guide/spatial.md),
  including projected edges for animation.
- `geomotif.surfaces` provides [Klein bottle sections with a reflected seam](guide/spatial.md#trace-a-klein-bottle).
- `geomotif.motifs.symmetry` solves for evenly spaced point sets under
  symmetry constraints. The spacing objective and solver controls may change.

## Numeric output and dependencies

Sampling and clipping fixes can move floating-point coordinates in the last
few decimal places. Pin the library version if you need byte-identical files
across runs. With the same version, building the same motif gives reproducible
output across runs and machines. The design's `meta` records the resolved
random seed when one is used.

The optional extras (`plot`, `scipy`) can raise their minimum dependency
versions in a minor release. The core has an empty dependency list, and CI
runs the suite with a core-only install on every push.

## Deprecation

A public name that is going away is deprecated for at least one minor release
before it is removed, with a `DeprecationWarning` that names the replacement.
Removals happen in major releases only, and the changelog lists every one.

## Python versions

The floor is **3.12**, and 3.12, 3.13, 3.14 and 3.15 are tested on Linux, macOS
and Windows on every push. A minor release can raise the floor for an
interpreter that has reached end of support. pip uses the Python version
requirement to select a compatible release.
