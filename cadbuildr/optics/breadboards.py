"""Breadboards and optical tables.

* :class:`Breadboard` -- solid aluminium breadboard (MB-series compatible):
  12.7 mm thick, M6 tapped through holes on a 25 mm grid starting 12.5 mm
  from the edges (metric) or 1/4"-20 on 1" starting 0.5" in (imperial),
  four counterbored corner mounting holes inset 25 mm / 1".
* :class:`OpticalTableEnvelope` -- a honeycomb optical table or thick
  breadboard as a solid envelope (core, damping and legs not modelled)
  with the real tapped top grid.

Both carry a ``TableSurface`` (``surface``) for planar placement of
pedestals and stage bases, and ``hole(i, j)`` binds a ``TappedHole`` on
any grid hole on demand (``bind_holes=True`` binds all of them, group
``grid``), so a 2.4 m table does not carry 9000 interfaces by default.
The grid is a single patterned cut (one seed + a 2D ``LinearPattern``).
"""

from __future__ import annotations

from typing import Dict, Literal, Tuple

from cadbuildr.foundation import LinearPattern, Point3D
from cadbuildr.foundation.interfaces import ScrewHole
from cadbuildr.foundation.library import Num, OneOf, part

from . import _geom as g
from ._base import COLORS, OpticsPart, tap_profile, tap_volume
from .errors import OutOfRange, check_range
from .interfaces import TableFoot, TableSurface, TappedHole
from .tables import (
    BREADBOARD_SIZES,
    BREADBOARD_THICKNESS,
    COUNTERBORE,
    GRIDS,
    IN,
    TABLE_CUP_DEPTH,
    TABLE_SKIN,
    TABLE_THICKNESS,
)

__all__ = ["Breadboard", "OpticalTableEnvelope", "GridPlate", "HOLE_DETAIL"]

# How the tapped grid is drawn. ``countersunk``: tap-drill bores with 90 deg
# countersinks (the real board; a 300 x 300 mm board takes ~40 s in the
# reference kernel); ``plain``: tap-drill bores only; ``none``: no holes in
# the solid (the grid stays on the TableSurface / hole() interfaces), for
# fast layout of large tables.
HOLE_DETAIL = ("countersunk", "plain", "none")
HoleDetail = Literal["countersunk", "plain", "none"]

System = Literal["metric", "imperial"]


class GridPlate(OpticsPart):
    """A plate with a tapped hole grid on its top face (z = thickness)."""

    def _grid(
        self,
        system: str,
        width: float,
        length: float,
        thickness: float,
        depth: float,
        *,
        through: bool,
        owner: str,
        detail: str = "countersunk",
    ) -> None:
        if detail not in HOLE_DETAIL:
            raise OutOfRange(
                f"{owner}: hole_detail {detail!r}; choose from {', '.join(HOLE_DETAIL)}"
            )
        self.hole_detail = detail
        pitch, edge, thread, inset = GRIDS[system]
        for what, v in (("width", width), ("length", length)):
            n = (v - 2 * edge) / pitch
            if abs(n - round(n)) > 1e-6 or n < 1:
                raise OutOfRange(
                    f"{owner}: {what} {v:g} mm does not fit the {pitch:g} mm {system} grid with "
                    f"{edge:g} mm edges (use a multiple of {pitch:g} mm)"
                )
        self.system = system
        self.pitch, self.edge, self.thread, self.inset = pitch, edge, thread, inset
        self.width, self.length, self.thickness = (
            float(width),
            float(length),
            float(thickness),
        )
        self.cols = int(round((width - 2 * edge) / pitch)) + 1  # along X
        self.rows = int(round((length - 2 * edge) / pitch)) + 1  # along Y
        self.tap_depth = float(depth)
        self.through = through
        g.extrude(self, g.rect(width, length, width / 2, length / 2), 0.0, thickness)
        self.solid_volume = width * length * thickness
        if detail == "none":
            self._grid_interfaces(system, thickness)
            return
        chamfer = detail == "countersunk"
        seed = g.revolve(
            self,
            tap_profile(thread, depth, through=through, chamfer=chamfer),
            base=(edge, edge, thickness),
            axis=(0, 0, 1),
            cut=True,
            add=False,
        )
        self.add_operation(
            LinearPattern(
                seed,
                Point3D(1.0, 0.0, 0.0),
                self.cols,
                pitch,
                direction2=Point3D(0.0, 1.0, 0.0),
                count2=self.rows,
                spacing2=pitch,
            )
        )
        self.solid_volume -= (
            self.cols
            * self.rows
            * tap_volume(thread, depth, through=through, chamfer=chamfer)
        )
        self._grid_interfaces(system, thickness)

    def _grid_interfaces(self, system: str, thickness: float) -> None:
        width, length, edge, pitch, thread = (
            self.width,
            self.length,
            self.edge,
            self.pitch,
            self.thread,
        )
        self._anchor("surface", (edge, edge, thickness), (0, 0, 1), (1, 0, 0))
        self.add_interface(
            TableSurface(
                grid=system, pitch=pitch, thread=thread, rows=self.rows, cols=self.cols
            ),
            "surface",
        )
        self._anchor("top", (width / 2, length / 2, thickness), (0, 0, 1), (1, 0, 0))
        self._anchor("bottom", (width / 2, length / 2, 0.0), (0, 0, -1), (1, 0, 0))
        self.add_interface(TableFoot(), "bottom")

    # -- grid ----------------------------------------------------------- #
    def hole_xy(self, i: int, j: int) -> Tuple[float, float]:
        """(x, y) of grid hole column ``i`` (along X), row ``j`` (along Y)."""
        if not (0 <= i < self.cols and 0 <= j < self.rows):
            raise OutOfRange(
                f"{type(self).__name__}: hole ({i}, {j}) is off the {self.cols} x {self.rows} grid"
            )
        return (self.edge + i * self.pitch, self.edge + j * self.pitch)

    def hole(self, i: int, j: int):
        """The ``TappedHole`` interface of grid hole (``i``, ``j``) (bound on
        first use, anchor ``hole_<i>_<j>``)."""
        name = f"hole_{i}_{j}"
        for node in self.interfaces:
            if node.anchor.name.value == name:
                return node
        x, y = self.hole_xy(i, j)
        self._anchor(name, (x, y, self.thickness), (0, 0, 1), (1, 0, 0))
        return self.add_interface(
            TappedHole(thread=self.thread, depth=self.tap_depth, grid=self.system),
            name,
            group="grid",
        )

    def bind_all_holes(self) -> None:
        for j in range(self.rows):
            for i in range(self.cols):
                self.hole(i, j)

    def grid_offset(self, x: float, y: float) -> Tuple[float, float]:
        """(dx, dy) on the ``surface`` interface for a point (x, y) of the plate."""
        return (x - self.edge, y - self.edge)


@part(
    category="Optics/Breadboards",
    name="Aluminium breadboard",
    standard='Thorlabs MB-series compatible: 12.7 mm, M6 on 25 mm (12.5 mm edge) / 1/4"-20 on 1" (0.5" edge)',
    configurations={
        name: {"system": s, "width": w, "length": l}
        for name, (s, w, l) in BREADBOARD_SIZES.items()
    },
)
class Breadboard(GridPlate):
    """Solid aluminium optical breadboard with a tapped through-hole grid
    and four counterbored corner mounting holes.

    Source: https://www.thorlabs.com/solid-aluminum-optical-breadboards
    (thickness, grid pitch and edge offset, corner counterbores inset
    25 mm / 1"). Holes: tap-drill bores with 90 degree countersinks on both
    faces (the thread helix is not modelled).

    Estimated: corner counterbore size (DIN 974-1 for M6 / ASME B18.3 for
    1/4"-20 socket head cap screws); square, unbroken outer edges.

    Args:
        system: ``metric`` (M6 / 25 mm) or ``imperial`` (1/4"-20 / 1").
        width: size along X (mm), a whole number of grid pitches.
        length: size along Y (mm), a whole number of grid pitches.
        bind_holes: bind a ``TappedHole`` on every grid hole (group ``grid``).
        hole_detail: ``countersunk`` (real), ``plain`` (bores only) or
            ``none`` (no holes in the solid; interfaces kept) for fast previews.
    """

    def __init__(
        self,
        system: System = "metric",
        width: Num(min=75, max=1200, step=25) = 300.0,
        length: Num(min=75, max=1800, step=25) = 300.0,
        bind_holes: bool = False,
        hole_detail: HoleDetail = "countersunk",
    ):
        self._setup(
            standard="Thorlabs MB-series compatible",
            material="aluminium 6061",
            compatible=_mb_name(system, width, length),
            estimated=["corner counterbore size", "edge break"],
        )
        if system not in GRIDS:
            raise OutOfRange(
                f"Breadboard: system {system!r}; choose metric or imperial"
            )
        width = check_range(width, 75, 1200, "width", "Breadboard")
        length = check_range(length, 75, 1800, "length", "Breadboard")
        t = BREADBOARD_THICKNESS
        self._grid(
            system,
            width,
            length,
            t,
            t,
            through=True,
            owner="Breadboard",
            detail=hole_detail,
        )
        # Counterbored corner mounting holes (cap screw into a table below).
        through_d, cb_d, cb_depth = COUNTERBORE[self.thread]
        self.mount_holes = []
        for k, (x, y) in enumerate(
            [(self.inset, self.inset), (width - self.inset, self.inset),
             (width - self.inset, length - self.inset), (self.inset, length - self.inset)]
        ):  # fmt: skip
            profile = [
                (0.0, 0.5), (cb_d / 2, 0.5), (cb_d / 2, -cb_depth), (through_d / 2, -cb_depth),
                (through_d / 2, -t - 0.5), (0.0, -t - 0.5),
            ]  # fmt: skip
            g.revolve(self, profile, base=(x, y, t), axis=(0, 0, 1), cut=True)
            self.solid_volume -= g.cyl(cb_d / 2, cb_depth) + g.cyl(
                through_d / 2, t - cb_depth
            )
            name = f"mount_{k}"
            self._anchor(name, (x, y, t - cb_depth), (0, 0, 1), (1, 0, 0))
            self.add_interface(
                ScrewHole(size=self.thread, depth=t - cb_depth), name, group="mount"
            )
            self.mount_holes.append((x, y))
        if bind_holes:
            self.bind_all_holes()
        self.paint(COLORS["anodized"])

    def describe(self) -> str:
        return f"Breadboard {self.width:g} x {self.length:g} x {self.thickness:g} mm, {self.thread} on {self.pitch:g} mm"


def _mb_name(system: str, width: float, length: float):
    for name, (s, w, l) in BREADBOARD_SIZES.items():
        if (
            s == system
            and abs(w - float(width)) < 1e-6
            and abs(l - float(length)) < 1e-6
        ):
            return name
    return None


TABLE_SIZES: Dict[str, Tuple[str, float, float, str]] = {
    "600 x 900 x 2.4in": ("metric", 600.0, 900.0, "2.4 in breadboard"),
    "900 x 1200 x 8in": ("metric", 900.0, 1200.0, "8 in table"),
    "1200 x 2400 x 12in": ("metric", 1200.0, 2400.0, "12 in table"),
    "4ft x 8ft x 12in": ("imperial", 48 * IN, 96 * IN, "12 in table"),
}


@part(
    category="Optics/Breadboards",
    name="Optical table (envelope)",
    standard='Honeycomb optical table / breadboard envelope: 4.8 mm ferromagnetic top skin, M6 on 25 mm or 1/4"-20 on 1"',
    configurations={
        name: {"system": s, "width": w, "length": l, "thickness": t}
        for name, (s, w, l, t) in TABLE_SIZES.items()
    },
)
class OpticalTableEnvelope(GridPlate):
    """Honeycomb optical table or thick breadboard as an **envelope**: a
    solid block of the real outline and thickness with the real tapped
    top grid; the honeycomb core, side panels, damping and legs are not
    modelled (keep-out / layout use).

    Thickness classes 2.4" (honeycomb breadboard), 8", 12", 18", 24"
    (tables); 3/16" (4.8 mm) stainless top skin.

    Estimated: hole edge offset (half a pitch, as on breadboards); each
    hole is tapped through the skin into a sealed cup, modelled as a
    blind tapped hole 19 mm deep.

    Args:
        system: ``metric`` (M6 / 25 mm) or ``imperial`` (1/4"-20 / 1").
        width: size along X (mm), a whole number of pitches.
        length: size along Y (mm), a whole number of pitches.
        thickness: thickness class.
        bind_holes: bind a ``TappedHole`` on every grid hole.
        hole_detail: ``none`` (default: thousands of holes; the grid is
            on the interfaces), ``plain`` or ``countersunk``.
    """

    def __init__(
        self,
        system: System = "metric",
        width: Num(min=300, max=1800, step=25) = 900.0,
        length: Num(min=300, max=4800, step=25) = 1200.0,
        thickness: OneOf[TABLE_THICKNESS] = "8 in table",
        bind_holes: bool = False,
        hole_detail: HoleDetail = "none",
    ):
        self._setup(
            standard="Honeycomb optical table envelope",
            material="steel",
            estimated=[
                "hole edge offset",
                "cup depth",
                "solid envelope (honeycomb core not modelled)",
            ],
        )
        if system not in GRIDS:
            raise OutOfRange(
                f"OpticalTableEnvelope: system {system!r}; choose metric or imperial"
            )
        if thickness not in TABLE_THICKNESS:
            raise OutOfRange(
                f"OpticalTableEnvelope: thickness {thickness!r}; choose from {', '.join(TABLE_THICKNESS)}"
            )
        width = check_range(width, 300, 1800, "width", "OpticalTableEnvelope")
        length = check_range(length, 300, 4800, "length", "OpticalTableEnvelope")
        t = TABLE_THICKNESS[thickness]
        self.thickness_class = thickness
        self.skin = TABLE_SKIN
        self._grid(
            system,
            width,
            length,
            t,
            TABLE_CUP_DEPTH,
            through=False,
            owner="OpticalTableEnvelope",
            detail=hole_detail,
        )
        if bind_holes:
            self.bind_all_holes()
        self.paint(COLORS["stainless"])

    def mass_kg(self) -> float:
        """Not the envelope's solid mass: a honeycomb table weighs about
        its skins (2 x 4.8 mm steel) plus ~15 % for core and sides."""
        skins = 2 * self.width * self.length * self.skin * 1e-6 * 7.9
        return skins * 1.15

    def describe(self) -> str:
        return f"Optical table envelope {self.width:g} x {self.length:g} mm, {self.thickness_class}"
