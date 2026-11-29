"""Cage systems: 16 mm (Ø4 mm rods on a 16 mm square, SM05 plates), 30 mm
(Ø6 mm rods on a 30 mm square, SM1 plates) and 60 mm (Ø6 mm rods on
60 mm, SM2 plates).

Cage element frame (as the mounts): mounting face z = 0 with the post tap
at the origin, beam along +Y, cage axis at half the plate height.

* :class:`CageRod` -- ER-series compatible Ø6 mm rod, 4-40 taps both
  ends (SR-style Ø4 mm rod with ``cage="16mm"``).
* :class:`CagePlate` -- CP33 / LCP-style plate: chamfered square, SM
  internal thread through (cosmetic), four rod bores with side locking
  setscrew taps, post tap.
* :class:`CageCube` -- C4W / LC6W-style cube: SM-threaded through bores
  on four faces (the two bores cross in the middle), in-line rod holes
  front and back, post tap below and a platform tap on top.

A plate's rod bore on a rod is a **slider** (``CageRod`` <-> ``CageRodBore``)
limited to the rod length; rods are set flush in a plate with
``CageRodEnd`` (rigid). :func:`cage_on_rods` connects a plate to a set of
four rods (one slider, the other three bores ride along).
"""

from __future__ import annotations

from typing import Literal

from cadbuildr.foundation.library import Num, OneOf, part

from . import _geom as g
from ._base import COLORS, OpticsPart, screw_thread, sm_thread
from .errors import OutOfRange, check_range, lookup
from .interfaces import CageRod as CageRodInterface
from .interfaces import CageRodBore, CageRodEnd, SMThread, TappedHole
from .mounts import _bore_y, _hole_into_bore, _xz_body
from .tables import (
    CAGE_CUBES,
    CAGE_ROD_CLEAR,
    CAGE_ROD_TAP_DEPTH,
    CAGE_POST_TAP,
    CAGE_RODS,
    CAGES,
    IN,
    MINI_CAGE_RODS,
    SYSTEM_THREADS,
)

__all__ = ["CageCube", "CagePlate", "CageRod", "cage_on_rods", "rod_positions"]

System = Literal["metric", "imperial"]
POST_TAP_DEPTH = 6.0  # Estimated (the SM1 bore of a 30 mm plate leaves 7.5 mm)
PORT_THREAD = 0.30 * IN  # Estimated cube port thread depth


def rod_positions(cage: str):
    """(x, z) of the four rod axes around a cage axis at x = 0, z = 0."""
    s = CAGES[cage]["spacing"] / 2.0
    return [(-s, -s), (s, -s), (s, s), (-s, s)]


ROD_CAGES = {"30mm": "ER", "60mm": "ER", "16mm": "SR"}


@part(
    category="Optics/Cage",
    name="Cage rod",
    standard="Thorlabs ER-series (Ø6 mm, 4-40 taps) / SR-series (Ø4 mm, 16 mm cage) compatible",
    configurations={
        **{f"{k}-compatible": {"length": v} for k, v in CAGE_RODS.items()},
        **{f"{k}-compatible": {"length": v, "cage": "16mm"} for k, v in MINI_CAGE_RODS.items()},
    },
)
class CageRod(OpticsPart):
    """Cage rod, built along +Z from end A (z = 0) to end B, tapped at
    both ends for stacking and end caps: Ø6 mm ER-style (4-40) for the
    30 mm and 60 mm cages, Ø4 mm SR-style (2-56) for the 16 mm cage.

    Source: https://www.thorlabs.com/standard-30-mm-cage-plates (Ø6 mm ER
    rods, 30 mm cage); ER lengths 0.5"-12";
    https://www.thorlabs.com/thorproduct.cfm?partnumber=SR2 (Ø4 mm SR rods,
    16 mm cage).

    Estimated: tap depth 0.2", 0.3 mm end chamfers, the SR 2-56 end thread.

    Args:
        length: rod length (mm), 10 .. 610.
        cage: ``30mm`` / ``60mm`` (Ø6 mm) or ``16mm`` (Ø4 mm).
    """

    def __init__(
        self,
        length: Num(min=10, max=610, step=1) = 2 * IN,
        cage: OneOf[ROD_CAGES] = "30mm",
    ):
        self._setup(
            standard="Thorlabs ER / SR-series compatible",
            material="stainless 303",
            estimated=["tap depth", "end chamfer"]
            + (["end thread"] if cage == "16mm" else []),
        )
        L = check_range(length, 10, 610, "length", "CageRod")
        lookup(ROD_CAGES, cage, "cage", "CageRod")
        d = CAGES[cage]["rod_d"]
        thread = CAGES[cage]["rod_thread"]
        r, c = d / 2.0, 0.3
        self.length, self.d, self.cage, self.thread = L, d, cage, thread
        table = MINI_CAGE_RODS if cage == "16mm" else CAGE_RODS
        self.compatible = next(
            (k for k, v in table.items() if abs(v - L) < 0.05), None
        )
        prof = [(0.0, 0.0), (r - c, 0.0), (r, c), (r, L - c), (r - c, L), (0.0, L)]
        g.revolve(self, prof)
        self.solid_volume = g.revolved_polygon_volume(prof)
        depth = min(CAGE_ROD_TAP_DEPTH, L / 2.0 - 1.5)
        self._tapped_hole(
            "tap_a", (0, 0, 0), (0, 0, -1), thread, depth, x_axis=(1, 0, 0)
        )
        self._tapped_hole(
            "tap_b", (0, 0, L), (0, 0, 1), thread, depth, x_axis=(1, 0, 0)
        )
        self._anchor("axis", (0, 0, 0), (0, 0, 1), (1, 0, 0))
        self.add_interface(CageRodInterface(d=d, length=L), "axis")
        self._anchor("end_a", (0, 0, 0), (0, 0, -1), (1, 0, 0))
        self.add_interface(CageRodEnd(d=d, thread=thread), "end_a")
        self._anchor("end_b", (0, 0, L), (0, 0, 1), (1, 0, 0))
        self.add_interface(CageRodEnd(d=d, thread=thread), "end_b")
        self.paint(COLORS["stainless"])

    def describe(self) -> str:
        return f"Ø{self.d:g} mm cage rod, L = {self.length:g} mm"


PLATE_THICKNESS = {"standard": None, "thick": 0.50 * IN}


@part(
    category="Optics/Cage",
    name="Cage plate",
    standard="Thorlabs CP33 / CP33T (30 mm, SM1) and LCP-style (60 mm, SM2) compatible",
    configurations={
        "CP33/M-compatible": {
            "cage": "30mm",
            "system": "metric",
            "thickness": "standard",
        },
        "CP33-compatible": {
            "cage": "30mm",
            "system": "imperial",
            "thickness": "standard",
        },
        "CP33T/M-compatible": {
            "cage": "30mm",
            "system": "metric",
            "thickness": "thick",
        },
        "60 mm SM2 plate": {
            "cage": "60mm",
            "system": "metric",
            "thickness": "standard",
        },
        "SP02/M-compatible": {
            "cage": "16mm",
            "system": "metric",
            "thickness": "standard",
        },
        "SP02-compatible": {
            "cage": "16mm",
            "system": "imperial",
            "thickness": "standard",
        },
    },
)
class CagePlate(OpticsPart):
    """Cage plate: chamfered square plate with an SM internal thread
    through the centre (cosmetic: bored at the minor diameter), four rod
    bores on the cage square, a locking setscrew tap from the side into
    each rod bore, and the post tap on the bottom edge.

    Source: https://www.thorlabs.com/standard-30-mm-cage-plates (CP33:
    0.35" (8.9 mm) thick, 1.60" (40.6 mm) square, Ø6 mm rods on 30 mm,
    side locking setscrews, SM1 bore, 8-32 / M4 post tap; CP33T 0.50");
    https://www.thorlabs.com/thorproduct.cfm?partnumber=SP02 and
    https://www.3doptix.com/catalog/optomechanics/cage-components/thorlabs/SP02
    (SP02: SM05 bore, 8.89 mm (0.35") thick, 24.89 mm (0.98") square, 4-40
    / M3 post tap, SM05RR ring; rods on 16 mm).

    Estimated: corner chamfer, rod bore clearance 0.05 mm, tap depths; the
    60 mm plate's 2.80" size and 0.50" thickness; the 16 mm plate's 2-56 /
    M2 locking setscrews. (One third-party listing gives 17.53 mm for the
    SP02 rod spacing; the Thorlabs cage table says 16 mm, used here.)

    Args:
        cage: ``16mm`` (SM05), ``30mm`` (SM1) or ``60mm`` (SM2).
        system: taps ``metric`` (M4) or ``imperial`` (8-32).
        thickness: ``standard`` (0.35" / 0.50") or ``thick`` (0.50").
    """

    def __init__(
        self,
        cage: OneOf[CAGES] = "30mm",
        system: System = "metric",
        thickness: OneOf[PLATE_THICKNESS] = "standard",
    ):
        self._setup(
            standard="Thorlabs cage plate compatible",
            material="aluminium 6061",
            estimated=["corner chamfer", "rod clearance", "tap depths"],
        )
        d = lookup(CAGES, cage, "cage", "CagePlate")
        if system not in SYSTEM_THREADS:
            raise OutOfRange(f"CagePlate: system {system!r}; choose metric or imperial")
        lookup(PLATE_THICKNESS, thickness, "thickness", "CagePlate")
        t = PLATE_THICKNESS[thickness] or d["thick"]
        s, h = d["plate"], d["plate"] / 2.0
        self.cage, self.system, self.thickness, self.size, self.height = (
            cage,
            system,
            t,
            s,
            h,
        )
        loop = g.chamfered_rect(s, s, d["chamfer"], 0.0, h)
        _xz_body(self, loop, 0.0, t)
        self.solid_volume = g.loop_area(loop) * t
        series = d["thread"]
        th = sm_thread(series)
        rm = th["minor_internal"] / 2.0
        _bore_y(self, [(0.0, -0.5), (rm, -0.5), (rm, t + 0.5), (0.0, t + 0.5)], 0.0, h)
        self.solid_volume -= g.cyl(rm, t)
        self._thread(series, "female", t, 0.0)
        rb = d["rod_d"] / 2.0 + CAGE_ROD_CLEAR / 2.0
        taps = CAGE_POST_TAP[cage]
        small, lock = taps[system], taps["lock"][system]
        a = screw_thread(lock).tap_drill / 2.0
        half = d["spacing"] / 2.0
        for k, (x, z) in enumerate(rod_positions(cage)):
            _bore_y(
                self, [(0.0, -0.5), (rb, -0.5), (rb, t + 0.5), (0.0, t + 0.5)], x, h + z
            )
            self.solid_volume -= g.cyl(rb, t)
            # locking setscrew from the nearer side edge (+/-X)
            sx = 1.0 if x > 0 else -1.0
            g.cylinder_along(
                self,
                (sx * (s / 2.0 + 0.5), t / 2.0, h + z),
                (-sx, 0, 0),
                a,
                s / 2.0 - half + 1.0,
                cut=True,
            )
            self.solid_volume -= _hole_into_bore(a, s / 2.0 - half, rb)
            name = f"rod_{k}"
            self._anchor(name, (x, t, h + z), (0, 1, 0), (1, 0, 0))
            self.add_interface(
                CageRodBore(system=cage, d=d["rod_d"], thickness=t), name, group="rods"
            )
            self._anchor(
                f"lock_{k}", (sx * s / 2.0, t / 2.0, h + z), (sx, 0, 0), (0, 1, 0)
            )
            self.add_interface(
                TappedHole(thread=lock, depth=s / 2.0 - half - rb), f"lock_{k}"
            )
        self._tapped_hole(
            "mount",
            (0, t / 2.0, 0),
            (0, 0, -1),
            small,
            taps["depth"],
            x_axis=(1, 0, 0),
        )
        self.post_thread, self.lock_thread = small, lock
        self._anchor("thread_front", (0, t, h), (0, 1, 0), (1, 0, 0))
        self.add_interface(
            SMThread(series=series, gender="female", length=t), "thread_front"
        )
        self._anchor("thread_back", (0, 0, h), (0, -1, 0), (1, 0, 0))
        self.add_interface(
            SMThread(series=series, gender="female", length=t), "thread_back"
        )
        self._anchor("optical_axis", (0, t / 2.0, h), (0, 1, 0), (1, 0, 0))
        self.paint(COLORS["anodized"])

    def describe(self) -> str:
        return f"{self.cage} cage plate, {self.thickness:.1f} mm, {CAGES[self.cage]['thread']}"


@part(
    category="Optics/Cage",
    name="Cage cube",
    standard="Thorlabs C4W (30 mm, SM1) / LC6W (60 mm, SM2) compatible",
    configurations={
        "C4W-compatible": {"cage": "30mm"},
        "LC6W-compatible": {"cage": "60mm"},
    },
)
class CageCube(OpticsPart):
    """Cage cube: SM-threaded ports on four faces (through bores along X
    and Y crossing in the centre, cosmetic threads at the minor diameter),
    blind rod holes on the in-line faces (front / back), post tap below
    and a platform tap on top. Holds a beamsplitter cube or a mirror on a
    platform.

    Simplification: the side (X) faces carry SM ports only (no rod holes:
    blind rod holes on all four faces would cross each other in this
    model). Rod locking setscrews are not drawn.

    Estimated: edge 1.65" / 2.90", rod hole depth, port thread depth.

    Args:
        cage: ``30mm`` or ``60mm``.
        system: taps ``metric`` (M4) or ``imperial`` (8-32).
    """

    def __init__(self, cage: OneOf[CAGE_CUBES] = "30mm", system: System = "metric"):
        self._setup(
            standard="Thorlabs cage cube compatible",
            material="aluminium 6061",
            estimated=["edge", "rod hole depth", "port thread depth"],
        )
        d = lookup(CAGES, cage, "cage", "CageCube")
        cd = CAGE_CUBES[cage]
        if system not in SYSTEM_THREADS:
            raise OutOfRange(f"CageCube: system {system!r}; choose metric or imperial")
        e = cd["edge"]
        h = e / 2.0
        self.cage, self.system, self.edge, self.height = cage, system, e, h
        loop = g.chamfered_rect(e, e, 0.5, 0.0, h)
        _xz_body(self, loop, 0.0, e)
        self.solid_volume = g.loop_area(loop) * e
        series = d["thread"]
        rm = sm_thread(series)["minor_internal"] / 2.0
        _bore_y(self, [(0.0, -0.5), (rm, -0.5), (rm, e + 0.5), (0.0, e + 0.5)], 0.0, h)
        g.cylinder_along(self, (-e / 2.0 - 0.5, h, h), (1, 0, 0), rm, e + 1.0, cut=True)
        # two crossing bores: 2 pi r^2 e minus the Steinmetz bicylinder 16 r^3 / 3
        self.solid_volume -= 2 * g.cyl(rm, e) - 16.0 * rm**3 / 3.0
        rb = d["rod_d"] / 2.0 + CAGE_ROD_CLEAR / 2.0
        depth = cd["rod_depth"]
        k = 0
        for face_y, sign in ((0.0, 1.0), (e, -1.0)):
            for x, z in rod_positions(cage):
                y0 = face_y if sign > 0 else face_y - depth
                g.cylinder_along(
                    self,
                    (x, y0 - (0.5 if sign > 0 else 0.0), h + z),
                    (0, 1, 0),
                    rb,
                    depth + 0.5,
                    cut=True,
                )
                self.solid_volume -= g.cyl(rb, depth)
                name = f"rod_{k}"
                # flush rod end at the hole bottom, +Z pointing into the cube
                self._anchor(
                    name, (x, face_y + sign * depth, h + z), (0, sign, 0), (1, 0, 0)
                )
                self.add_interface(
                    CageRodBore(system=cage, d=d["rod_d"], thickness=depth),
                    name,
                    group="rods_back" if sign > 0 else "rods_front",
                )
                k += 1
        small = SYSTEM_THREADS[system][0]
        self._tapped_hole(
            "mount", (0, h, 0), (0, 0, -1), small, POST_TAP_DEPTH, x_axis=(1, 0, 0)
        )
        self._tapped_hole(
            "platform", (0, h, e), (0, 0, 1), small, POST_TAP_DEPTH, x_axis=(1, 0, 0)
        )
        ports = {
            "port_front": ((0, e, h), (0, 1, 0)),
            "port_back": ((0, 0, h), (0, -1, 0)),
            "port_right": ((e / 2.0, h, h), (1, 0, 0)),
            "port_left": ((-e / 2.0, h, h), (-1, 0, 0)),
        }
        for name, (at, n) in ports.items():
            self._anchor(name, at, n, (0, 0, 1))
            self.add_interface(
                SMThread(series=series, gender="female", length=PORT_THREAD), name
            )
            self._thread(series, "female", PORT_THREAD, 0.0, port=name)
        self._anchor("optical_axis", (0, h, h), (0, 1, 0), (1, 0, 0))
        self._anchor("optical_axis_x", (0, h, h), (1, 0, 0), (0, 0, 1))
        self.paint(COLORS["anodized"])

    def describe(self) -> str:
        return f"{self.cage} cage cube, {CAGES[self.cage]['thread']} ports"


def cage_on_rods(assembly, plate, rods, offset: float, first: int = 0):
    """Slide ``plate`` onto four placed ``rods`` (in :func:`rod_positions`
    order) with its front face ``offset`` mm from the rods' end A: one
    slider joint on rod ``first``; the other three bores ride on their rods
    (same pose, no extra joint: a loop through a moving joint is not
    solved by foundation). Returns the connection."""
    if len(rods) != 4:
        raise OutOfRange(f"cage_on_rods: a cage has 4 rods, got {len(rods)}")
    lo = plate.thickness
    hi = rods[first].length
    if not (lo - 1e-6 <= float(offset) <= hi + 1e-6):
        raise OutOfRange(
            f"cage_on_rods: offset {float(offset):g} mm puts the plate off its rods (range {lo:.1f} .. {hi:.1f} mm)"
        )
    return assembly.connect(
        plate.interface(f"rod_{first}"),
        rods[first].interface("axis"),
        offset=float(offset),
    )
