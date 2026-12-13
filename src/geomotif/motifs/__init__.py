"""The motif catalog.

Motifs are imported from their family modules rather than from the top-level
package: there will eventually be well over a hundred of them, and a flat
namespace that large is unusable. Import what you need::

    from geomotif.motifs import Circle, GoldenSpiral
    from geomotif.motifs.spirals import GoldenSpiral

or construct one by name through :mod:`geomotif.core.registry`.

============  ==========================================================
Module        Contents
============  ==========================================================
`projections` Camera views of 3D paths, including a 24-cell projected from 4D
`spirals`     Archimedean, logarithmic, golden, Fibonacci, Fermat,
              hyperbolic, lituus, Theodorus, Euler, involute, and the
              endpoint-constrained :class:`~.spirals.SpiralBetween`
`primitives`  Circles, arcs, sectors, rectangles, regular and star
              polygons, superellipses, Reuleaux curves, grids and
              Poisson-disc point fields
`curves`      The named curves: hearts, cardioids, lemniscates, Cassini
              ovals, limacons, astroids, cycloids and the rest
`roulettes`   What one circle draws rolling around another --
              trochoids, cycloids, the Spirograph, and the stacked
              rotating arms of :class:`~.roulettes.Epicycles`
`polar`       Roses and Maurer roses, phyllotaxis, and a one-off
              radius function
`harmonic`    Lissajous figures, harmonics and the harmonograph --
              sharing a module with ``polar``
`fractals`    Koch, Hilbert, Gosper, the dragons and the Sierpinski
              family as grammars; carpets, trees and the Apollonian
              gasket by recursion; the Barnsley fern by chaos game
`graphs`      Complete and circulant graphs, chord diagrams, and the
              times-table cardioid of :class:`~.graphs.ModularMultiplication`
`stringart`   Straight threads whose envelope is a curve: the strung
              corner, the strung polygon, and the general engine
`tilings`     Periodic tilings on a lattice, both Penrose tilings, the
              Ammann-Beenker quasicrystal and Truchet's tossed tiles
`sacred`      Circles on a hexagonal grid: the vesica, the seed, the
              flower, Metatron's cube, the Sri Yantra
`guilloche`   The woven line work of banknotes and watch dials
`girih`       Islamic strapwork: the five girih tiles, the tenfold
              tiling they generate, and the star rosette
`knots`       Celtic knotwork: the triquetra, the endless knot, the
              circular and square knots and the plait
`solids`      The Platonic solids and the football, flattened onto the
              page by a choice of projection
`illusions`   Impossible figures and interference: the tribar, the
              endless staircase, the cafe wall, moire
`voronoi`     Nearest-point maps and their dual triangulation, plus
              Lloyd's relaxation -- the one family needing ``[scipy]``
`symmetry`    Points constrained by a symmetry group and solved for
              rather than evaluated -- experimental
`mandala`     Composed figures -- mandalas, kaleidoscopes, snowflakes --
              motifs made out of the other families, living in
              :mod:`geomotif.compose`
============  ==========================================================
"""

from .curves import (
    Astroid,
    BowCurve,
    Butterfly,
    Cardioid,
    CassiniOval,
    Cochleoid,
    Cornoid,
    Cycloid,
    Deltoid,
    FishCurve,
    Folium,
    Heart,
    HeartForm,
    Lemniscate,
    LemniscateOfGerono,
    Limacon,
    Nephroid,
    Trochoid,
    Witch,
)
from .fractals import (
    ApollonianGasket,
    BarnsleyFern,
    CantorSet,
    DragonCurve,
    GosperCurve,
    HilbertCurve,
    HTree,
    IFSAttractor,
    IFSMap,
    KochAntisnowflake,
    KochCurve,
    KochSnowflake,
    LevyCCurve,
    MinkowskiIsland,
    MinkowskiSausage,
    MooreCurve,
    PeanoCurve,
    PythagorasTree,
    SierpinskiArrowhead,
    SierpinskiCarpet,
    SierpinskiTriangle,
    Terdragon,
    TwinDragon,
    VicsekFractal,
)
from .girih import (
    GIRIH_CONTACT,
    GIRIH_SHAPES,
    GirihTile,
    HexStarLattice,
    InterlockingDecagons,
    Rosette,
    RosetteTiling,
    TenfoldGirih,
)
from .graphs import (
    BipartiteGraph,
    ChordDiagram,
    CompleteGraph,
    CyclicGraph,
    ModularAddition,
    ModularMultiplication,
    PrimeChords,
)
from .guilloche import GuillocheBand, GuillochePattern, GuillocheRosette
from .illusions import (
    CafeWall,
    ImpossibleCube,
    MoirePattern,
    NeckerCube,
    PenroseStairs,
    PenroseTriangle,
)
from .knots import (
    CelticGrid,
    CircularCelticKnot,
    EndlessKnot,
    SquareCelticKnot,
    Triquetra,
)
from .polar import (
    GOLDEN_ANGLE,
    Harmonic,
    Harmonograph,
    Lissajous,
    MaurerRose,
    Pendulum,
    Phyllotaxis,
    PolarExpression,
    Rose,
    VogelSpiral,
)
from .primitives import (
    Arc,
    Circle,
    Egg,
    Ellipse,
    Line,
    PointGrid,
    PoissonDiscPoints,
    Rectangle,
    RegularPolygon,
    ReuleauxPolygon,
    RoundedRectangle,
    Sector,
    Squircle,
    Star,
    StarPolygon,
    Superellipse,
)
from .projections import Cell24View, HopfFibers, KleinBottleView, TorusKnot
from .roulettes import (
    Epicycles,
    Epicycloid,
    Epitrochoid,
    Hypocycloid,
    Hypotrochoid,
    Spirograph,
)
from .sacred import (
    FlowerOfLife,
    FruitOfLife,
    GoldenRectangle,
    MetatronsCube,
    SeedOfLife,
    SriYantra,
    VesicaPiscis,
)
from .solids import (
    Cube,
    Dodecahedron,
    Icosahedron,
    Octahedron,
    Polyhedron,
    PolyhedronBase,
    Projection,
    Tetrahedron,
    TruncatedIcosahedron,
)
from .spirals import (
    PHI,
    ArchimedeanSpiral,
    CircleInvolute,
    EulerSpiral,
    FermatSpiral,
    FibonacciSpiral,
    GoldenSpiral,
    HyperbolicSpiral,
    Lituus,
    LogarithmicSpiral,
    SpiralArray,
    SpiralBase,
    SpiralBetween,
    TheodorusSpiral,
)
from .stringart import (
    StringArtCircle,
    StringArtCorner,
    StringArtEnvelope,
    StringArtPolygon,
)
from .symmetry import Connection, SymmetricPointSet
from .tilings import (
    AmmannBeenker,
    CairoPentagonal,
    HerringboneTiling,
    HexagonalTiling,
    PenroseP2,
    PenroseP3,
    PenroseTiling,
    PoincarePentagons,
    PoincareTile,
    RhombilleTiling,
    RobinsonTriangle,
    SnubSquare,
    SquareTiling,
    TriangularTiling,
    TruchetTiling,
    TruncatedSquare,
)
from .voronoi import Delaunay, LloydRelaxation, Voronoi, VoronoiCells

__all__ = [
    "GIRIH_CONTACT",
    "GIRIH_SHAPES",
    "GOLDEN_ANGLE",
    "PHI",
    "AmmannBeenker",
    "ApollonianGasket",
    "Arc",
    "ArchimedeanSpiral",
    "Astroid",
    "BarnsleyFern",
    "BipartiteGraph",
    "BowCurve",
    "Butterfly",
    "CafeWall",
    "CairoPentagonal",
    "CantorSet",
    "Cardioid",
    "CassiniOval",
    "Cell24View",
    "CelticGrid",
    "ChordDiagram",
    "Circle",
    "CircleInvolute",
    "CircularCelticKnot",
    "Cochleoid",
    "CompleteGraph",
    "Connection",
    "Cornoid",
    "Cube",
    "CyclicGraph",
    "Cycloid",
    "Delaunay",
    "Deltoid",
    "Dodecahedron",
    "DragonCurve",
    "Egg",
    "Ellipse",
    "EndlessKnot",
    "Epicycles",
    "Epicycloid",
    "Epitrochoid",
    "EulerSpiral",
    "FermatSpiral",
    "FibonacciSpiral",
    "FishCurve",
    "FlowerOfLife",
    "Folium",
    "FruitOfLife",
    "GirihTile",
    "GoldenRectangle",
    "GoldenSpiral",
    "GosperCurve",
    "GuillocheBand",
    "GuillochePattern",
    "GuillocheRosette",
    "HTree",
    "Harmonic",
    "Harmonograph",
    "Heart",
    "HeartForm",
    "HerringboneTiling",
    "HexStarLattice",
    "HexagonalTiling",
    "HilbertCurve",
    "HopfFibers",
    "HyperbolicSpiral",
    "Hypocycloid",
    "Hypotrochoid",
    "IFSAttractor",
    "IFSMap",
    "Icosahedron",
    "ImpossibleCube",
    "InterlockingDecagons",
    "KleinBottleView",
    "KochAntisnowflake",
    "KochCurve",
    "KochSnowflake",
    "Lemniscate",
    "LemniscateOfGerono",
    "LevyCCurve",
    "Limacon",
    "Line",
    "Lissajous",
    "Lituus",
    "LloydRelaxation",
    "LogarithmicSpiral",
    "MaurerRose",
    "MetatronsCube",
    "MinkowskiIsland",
    "MinkowskiSausage",
    "ModularAddition",
    "ModularMultiplication",
    "MoirePattern",
    "MooreCurve",
    "NeckerCube",
    "Nephroid",
    "Octahedron",
    "PeanoCurve",
    "Pendulum",
    "PenroseP2",
    "PenroseP3",
    "PenroseStairs",
    "PenroseTiling",
    "PenroseTriangle",
    "Phyllotaxis",
    "PoincarePentagons",
    "PoincareTile",
    "PointGrid",
    "PoissonDiscPoints",
    "PolarExpression",
    "Polyhedron",
    "PolyhedronBase",
    "PrimeChords",
    "Projection",
    "PythagorasTree",
    "Rectangle",
    "RegularPolygon",
    "ReuleauxPolygon",
    "RhombilleTiling",
    "RobinsonTriangle",
    "Rose",
    "Rosette",
    "RosetteTiling",
    "RoundedRectangle",
    "Sector",
    "SeedOfLife",
    "SierpinskiArrowhead",
    "SierpinskiCarpet",
    "SierpinskiTriangle",
    "SnubSquare",
    "SpiralArray",
    "SpiralBase",
    "SpiralBetween",
    "Spirograph",
    "SquareCelticKnot",
    "SquareTiling",
    "Squircle",
    "SriYantra",
    "Star",
    "StarPolygon",
    "StringArtCircle",
    "StringArtCorner",
    "StringArtEnvelope",
    "StringArtPolygon",
    "Superellipse",
    "SymmetricPointSet",
    "TenfoldGirih",
    "Terdragon",
    "Tetrahedron",
    "TheodorusSpiral",
    "TorusKnot",
    "TriangularTiling",
    "Triquetra",
    "Trochoid",
    "TruchetTiling",
    "TruncatedIcosahedron",
    "TruncatedSquare",
    "TwinDragon",
    "VesicaPiscis",
    "VicsekFractal",
    "VogelSpiral",
    "Voronoi",
    "VoronoiCells",
    "Witch",
]
