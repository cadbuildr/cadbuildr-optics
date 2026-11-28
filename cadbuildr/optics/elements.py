"""Optics as parts: spherical lenses (true spherical-cap surfaces from R1,
R2, centre thickness and diameter), flat mirrors and beamsplitter cubes.

Optic frame: the optical axis is +Z; a lens's first vertex is at z = 0 and
the second at z = ct. Radii follow the optics sign convention (positive
when the centre of curvature is downstream, +Z): a bi-convex lens has
R1 > 0, R2 < 0; ``inf`` is a flat surface.

Each optic carries ``optical_axis`` (vertex 1, +Z), ``face_1`` / ``face_2``
(``OpticFace`` on the rim plane of each side, +Z out of the optic) and
reports its paraxial data (``focal_length``, ``bfl``, ``ffl``) from the
thick-lens lensmaker equation; ``__checks__`` adds an info issue with the
computed focal length and warns when it misses the catalogue value.
"""

from __future__ import annotations

import math
from typing import ClassVar, List, Optional

from cadbuildr.foundation.checks import issue
from cadbuildr.foundation.interfaces import PlaneFace
from cadbuildr.foundation.library import Num, OneOf, part

from . import _geom as g
from ._base import COLORS, OpticsPart
from .errors import OpticsError, OutOfRange, lookup
from .interfaces import OpticFace
from .paraxial import Surface, lensmaker, thick_lens
from .tables import BI_CONVEX, CUBES, GLASSES, MIRROR_BEVEL, MIRRORS, PLANO_CONVEX

__all__ = [
    "BeamsplitterCube",
    "BiConvexLens",
    "FlatMirror",
    "Lens",
    "PlanoConvexLens",
    "SphericalLens",
    "lens_profile",
]

INF = float("inf")


def _surface_z(R: float, r: float) -> float:
    """Sag of a surface of signed radius ``R`` at height ``r`` (z of the
    surface relative to its vertex)."""
    if math.isinf(R):
        return 0.0
    return math.copysign(g.sag(abs(R), r), R)


def lens_profile(R1: float, R2: float, ct: float, d: float) -> List:
    """Closed (r, z) lathe profile of a spherical lens with exact 3-point arcs."""
    r = d / 2.0
    z1, z2 = _surface_z(R1, r), ct + _surface_z(R2, r)
    loop: List = [(0.0, 0.0)]
    if math.isinf(R1):
        loop.append((r, 0.0))
    else:
        rm = 0.6 * r
        loop.append(("arc", (rm, _surface_z(R1, rm)), (r, z1)))
    loop.append((r, z2))
    if math.isinf(R2):
        loop.append((0.0, ct))
    else:
        rm = 0.6 * r
        loop.append(("arc", (rm, ct + _surface_z(R2, rm)), (0.0, ct)))
    return loop


class Lens(OpticsPart):
    """A spherical singlet (base of the catalogue lenses)."""

    is_mirror: ClassVar[bool] = False

    def _lens(
        self,
        R1: float,
        R2: float,
        ct: float,
        d: float,
        glass: str,
        owner: str,
        f_catalogue: Optional[float] = None,
    ) -> None:
        if glass not in GLASSES:
            raise OutOfRange(
                f"{owner}: glass {glass!r}; choose from {', '.join(GLASSES)}"
            )
        r = d / 2.0
        for R in (R1, R2):
            if not math.isinf(R) and abs(R) < r:
                raise OpticsError(
                    f"{owner}: |R| {abs(R):g} mm is smaller than the semi-diameter {r:g} mm"
                )
        z1, z2 = _surface_z(R1, r), ct + _surface_z(R2, r)
        te = z2 - z1
        if te < 0.3:
            raise OpticsError(
                f"{owner}: edge thickness {te:.2f} mm (centre {ct:g} mm); the surfaces cross at the rim; "
                "increase ct or the radii"
            )
        if ct < 0.3:
            raise OpticsError(f"{owner}: centre thickness {ct:g} mm is too thin")
        self.R1, self.R2, self.ct, self.d, self.glass = R1, R2, ct, d, glass
        self.n = GLASSES[glass]["n"]
        self.edge_thickness = te
        self.f_catalogue = f_catalogue
        prof = lens_profile(R1, R2, ct, d)
        g.revolve(self, prof)
        vol = g.cyl(r, te)
        if not math.isinf(R1):
            vol += math.copysign(g.cap_volume(abs(R1), g.sag(abs(R1), r)), R1)
        if not math.isinf(R2):
            vol += math.copysign(g.cap_volume(abs(R2), g.sag(abs(R2), r)), -R2)
        self.solid_volume = vol
        self.material_name = glass
        self._anchor("optical_axis", (0, 0, 0), (0, 0, 1), (1, 0, 0))
        self._anchor("vertex_2", (0, 0, ct), (0, 0, 1), (1, 0, 0))
        self._anchor("face_1", (0, 0, z1), (0, 0, -1), (1, 0, 0))
        self.add_interface(OpticFace(d=d, thickness=ct), "face_1")
        self._anchor("face_2", (0, 0, z2), (0, 0, 1), (1, 0, 0))
        self.add_interface(OpticFace(d=d, thickness=ct), "face_2")
        p = thick_lens(R1, R2, ct, self.n)
        self.focal_length, self.bfl, self.ffl = p["f"], p["bfl"], p["ffl"]
        self.paint(COLORS["glass"])

    @property
    def rim_offset(self) -> float:
        """z of the face_1 rim plane relative to vertex 1."""
        return _surface_z(self.R1, self.d / 2.0)

    def lensmaker_f(self) -> float:
        return lensmaker(self.R1, self.R2, self.ct, self.n)

    def surfaces(self, z: float = 0.0, reversed_: bool = False) -> List[Surface]:
        """The two surfaces with vertex 1 at beam coordinate ``z``; with
        ``reversed_`` the lens faces the other way (vertex 1 downstream)."""
        if not reversed_:
            return [
                Surface(z, self.R1, 1.0, self.n),
                Surface(z + self.ct, self.R2, self.n, 1.0),
            ]
        return [
            Surface(z - self.ct, -self.R2, 1.0, self.n),
            Surface(z, -self.R1, self.n, 1.0),
        ]

    def __checks__(self):
        f = self.lensmaker_f()
        found = [
            issue(
                "info",
                "optics.focal_length",
                f"f = {f:.2f} mm (lensmaker, n_d = {self.n})",
                delta={"f_mm": round(f, 3), "bfl_mm": round(self.bfl, 3)},
            )
        ]
        if self.f_catalogue and abs(f - self.f_catalogue) / self.f_catalogue > 0.02:
            found.append(
                issue(
                    "warning",
                    "optics.focal_length_mismatch",
                    f"lensmaker f = {f:.2f} mm vs catalogue {self.f_catalogue:g} mm (> 2 %)",
                    fix="check R, ct and the glass",
                )
            )
        return found

    def describe(self) -> str:
        return f"Ø{self.d:.1f} mm {self.glass} lens, f = {self.focal_length:.1f} mm"


@part(
    category="Optics/Elements",
    name="Spherical lens",
    standard="Spherical singlet from R1 / R2 / CT / Ø (optics sign convention), thick-lens lensmaker focal length",
)
class SphericalLens(Lens):
    """Any spherical singlet: give the signed radii (``0`` = flat), centre
    thickness, diameter and glass. Negative lenses (concave surfaces) are
    allowed; the edge must stay at least 0.3 mm thick.

    Args:
        R1: first surface radius (mm), > 0 convex toward the source, 0 = flat.
        R2: second surface radius (mm), < 0 convex toward the image, 0 = flat.
        ct: centre thickness (mm).
        d: diameter (mm).
        glass: glass (n_d from the maker's datasheet).
    """

    def __init__(
        self,
        R1: Num(min=-1000, max=1000, step=0.1) = 51.5,
        R2: Num(min=-1000, max=1000, step=0.1) = -51.5,
        ct: Num(min=0.3, max=40, step=0.1) = 3.6,
        d: Num(min=3, max=101.6, step=0.1) = 25.4,
        glass: OneOf[GLASSES] = "N-BK7",
    ):
        self._setup(standard="spherical singlet", material=glass)
        R1 = INF if float(R1) == 0 else float(R1)
        R2 = INF if float(R2) == 0 else float(R2)
        self._lens(R1, R2, float(ct), float(d), glass, "SphericalLens")


@part(
    category="Optics/Elements",
    name="Plano-convex lens",
    standard="Thorlabs LA-series compatible N-BK7 plano-convex lenses (R, CT, Ø from the catalogue)",
    configurations={k: {"model": k} for k in PLANO_CONVEX},
)
class PlanoConvexLens(Lens):
    """Plano-convex lens: spherical cap on a cylinder. ``flat_first``
    turns it so the flat face is surface 1 (toward the source), the way a
    collimator or the second lens of a beam expander is used.

    Source: https://www.thorlabs.com/newgrouppage9.cfm?objectgroup_id=112
    (LA-series radii and centre thicknesses); n_d of N-BK7 = 1.5168
    (SCHOTT). f = R / (n - 1) for a plano-convex lens.

    Args:
        model: catalogue lens (radius, centre thickness, Ø).
        flat_first: flat face first (along +Z).
    """

    def __init__(
        self, model: OneOf[PLANO_CONVEX] = "LA1131 f=50", flat_first: bool = False
    ):
        self._setup(
            standard="Thorlabs LA-series compatible",
            material="N-BK7",
            compatible=str(model).split()[0],
        )
        data = lookup(PLANO_CONVEX, model, "model", "PlanoConvexLens")
        R = data["R"]
        R1, R2 = (INF, -R) if flat_first else (R, INF)
        self.model, self.flat_first = model, bool(flat_first)
        self._lens(R1, R2, data["ct"], data["d"], "N-BK7", "PlanoConvexLens", data["f"])


@part(
    category="Optics/Elements",
    name="Bi-convex lens",
    standard="Thorlabs LB-series compatible N-BK7 bi-convex lenses",
    configurations={k: {"model": k} for k in BI_CONVEX},
)
class BiConvexLens(Lens):
    """Symmetric bi-convex lens (R1 = -R2).

    Source: https://www.thorlabs.com/newgrouppage9.cfm?objectgroup_id=4847
    (LB-series). Estimated: centre thicknesses not stated on the overview.

    Args:
        model: catalogue lens.
    """

    def __init__(self, model: OneOf[BI_CONVEX] = "LB1471 f=50"):
        self._setup(
            standard="Thorlabs LB-series compatible",
            material="N-BK7",
            compatible=str(model).split()[0],
            estimated=["centre thickness"],
        )
        data = lookup(BI_CONVEX, model, "model", "BiConvexLens")
        self.model = model
        self._lens(
            data["R"],
            -data["R"],
            data["ct"],
            data["d"],
            "N-BK7",
            "BiConvexLens",
            data["f"],
        )


@part(
    category="Optics/Elements",
    name="Flat mirror",
    standard='Ø1/2", Ø1" x 6 mm, Ø2" x 12 mm flat mirror substrates (BB1 / BB2-style), protective bevels',
    configurations={k: {"size": k} for k in MIRRORS},
)
class FlatMirror(OpticsPart):
    """Flat mirror substrate with 45 degree protective bevels on both
    faces. The reflecting surface is the front face (z = thickness);
    ``optical_axis`` sits on it with +Z the surface normal.

    Estimated: bevel 0.25 mm.

    Args:
        size: ``1/2in``, ``1in`` or ``2in``.
        glass: substrate glass.
    """

    is_mirror: ClassVar[bool] = True

    def __init__(self, size: OneOf[MIRRORS] = "1in", glass: OneOf[GLASSES] = "N-BK7"):
        self._setup(
            standard="flat mirror substrate", material=glass, estimated=["bevel"]
        )
        d, t = lookup(MIRRORS, size, "size", "FlatMirror")
        if glass not in GLASSES:
            raise OutOfRange(
                f"FlatMirror: glass {glass!r}; choose from {', '.join(GLASSES)}"
            )
        r, b = d / 2.0, MIRROR_BEVEL
        prof = [(0.0, 0.0), (r - b, 0.0), (r, b), (r, t - b), (r - b, t), (0.0, t)]
        g.revolve(self, prof)
        self.solid_volume = g.revolved_polygon_volume(prof)
        self.size, self.d, self.thickness = size, d, t
        self._anchor("optical_axis", (0, 0, t), (0, 0, 1), (1, 0, 0))
        self._anchor("face_1", (0, 0, 0), (0, 0, -1), (1, 0, 0))
        self.add_interface(OpticFace(d=d, thickness=t), "face_1")
        self._anchor("face_2", (0, 0, t), (0, 0, 1), (1, 0, 0))
        self.add_interface(OpticFace(d=d, thickness=t), "face_2")
        self.paint(COLORS["mirror"])


@part(
    category="Optics/Elements",
    name="Beamsplitter cube",
    standard='Cemented beamsplitter cubes, 10 mm / 1/2" / 20 mm / 1" (BS0xx-style)',
    configurations={k: {"size": k} for k in CUBES},
)
class BeamsplitterCube(OpticsPart):
    """Beamsplitter cube made of two right-angle prisms cemented on the
    hypotenuse (the two prisms are drawn as two solids that fuse into the
    cube). Bottom face at z = 0, centred on x = y = 0; the beam enters the
    -Y face. ``optical_axis`` (+Y, transmitted) and ``reflected`` (+X).

    Estimated: 0.3 mm edge chamfers on the vertical edges are omitted.

    Args:
        size: cube edge.
        glass: prism glass.
    """

    is_mirror: ClassVar[bool] = False

    def __init__(self, size: OneOf[CUBES] = "1in", glass: OneOf[GLASSES] = "N-BK7"):
        self._setup(standard="beamsplitter cube", material=glass)
        e = lookup(CUBES, size, "size", "BeamsplitterCube")
        if glass not in GLASSES:
            raise OutOfRange(
                f"BeamsplitterCube: glass {glass!r}; choose from {', '.join(GLASSES)}"
            )
        h = e / 2.0
        g.extrude(self, [(-h, -h), (h, -h), (h, h)], 0.0, e)
        g.extrude(self, [(-h, -h), (h, h), (-h, h)], 0.0, e)
        self.solid_volume = e**3
        self.edge = e
        self._anchor("optical_axis", (0, 0, h), (0, 1, 0), (1, 0, 0))
        self._anchor("reflected", (0, 0, h), (1, 0, 0), (0, 1, 0))
        self._anchor("bottom", (0, 0, 0), (0, 0, -1), (1, 0, 0))
        self.add_interface(PlaneFace(name="optic_bottom"), "bottom")
        self.paint(COLORS["glass"])
