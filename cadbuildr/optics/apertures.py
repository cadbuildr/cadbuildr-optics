"""Irises and filter mounts.

* :class:`LeverIris` -- SM1D12D-style lever-actuated iris (Ø0.8 - Ø12 mm)
  in an SM1 lens-tube housing: internal SM1 thread at the front, male SM1
  spigot at the back, the leaf pack closed down to ``aperture`` and the
  lever in its slot at the matching angle.
* :class:`FixedFilterMount` -- FMP1-style fixed mount for a Ø1" filter or
  mirror: round body on a foot, bore with a back lip (Ø23.9 mm clear
  aperture), radial retention setscrew tap, 8-32 / M4 post tap.

Iris frame: built along +Z (as the lens tubes), beam along +Z. Mount
frame (as :mod:`.mounts`): mounting face z = 0, beam along +Y.
"""

from __future__ import annotations

import math
from typing import Literal

from cadbuildr.foundation.library import Num, part

from . import _geom as g
from ._base import COLORS, OpticsPart, screw_thread, sm_thread
from .errors import OutOfRange, check_range
from .interfaces import OpticSeat, SMThread, TappedHole
from .mounts import MOUNT_TAP_DEPTH, _bore_y, _xz_body, mount_outline
from .posts import cross_hole_volume
from .tables import IN, IRIS_RANGE, SYSTEM_THREADS

__all__ = ["FixedFilterMount", "LeverIris", "iris_lever_angle"]

System = Literal["metric", "imperial"]

# Lever iris housing (Estimated: drawing values not on the product page).
IRIS = {
    "od": 1.20 * IN,  # as the SM1 lens tubes
    "length": 0.50 * IN,
    "male": 0.10 * IN,
    "female": 3.0,
    "chamber_r": 12.0,
    "back_r": 6.5,  # rear aperture (> the 12 mm maximum iris)
    "leaf_t": 0.6,
    "slot_w": 2.0,
    "slot_deg": 70.0,
    "pin_r": 0.75,
    "pin_out": 5.0,
}


def iris_lever_angle(aperture: float) -> float:
    """Lever angle (deg about +Z from +X) that sets ``aperture`` (mm):
    linear over the slot, closed (Ø0.8) at one end, open (Ø12) at the other."""
    lo, hi = IRIS_RANGE
    a = check_range(aperture, lo, hi, "aperture", "LeverIris")
    half = IRIS["slot_deg"] / 2.0
    delta = math.degrees(math.asin(IRIS["pin_r"] / IRIS["chamber_r"])) + 1.0
    return -half + delta + (a - lo) / (hi - lo) * (2 * (half - delta))


@part(
    category="Optics/Apertures",
    name="Lever iris",
    standard="Thorlabs SM1D12D compatible: lever-actuated iris Ø0.8 - Ø12 mm in an SM1-threaded housing",
    configurations={
        "SM1D12D-compatible (open)": {"aperture": 12.0},
        "SM1D12D-compatible (closed)": {"aperture": 0.8},
        "SM1D12D-compatible (Ø3 mm)": {"aperture": 3.0},
    },
)
class LeverIris(OpticsPart):
    """Lever-actuated iris diaphragm in an SM1 lens-tube housing: internal
    SM1 thread from the front, a chamber holding the leaf pack, a slot in
    the wall for the lever, and the male SM1 spigot at the back (it screws
    into lens tubes, cage plates and mounts like a lens tube).

    The leaf pack is drawn as the closed-down annulus it forms (outer
    chamber Ø to the set ``aperture``), the lever as a radial pin at the
    angle :func:`iris_lever_angle` gives.

    Source: https://www.thorlabs.com/thorproduct.cfm?partnumber=SM1D12D
    (Ø0.8 - Ø12 mm, SM1 lens-tube compatible) and
    https://www.3doptix.com/catalog/optomechanics/mount-accessories/thorlabs/SM1D12D.

    Estimated: housing Ø1.20" x 0.50", thread depths, chamber, slot
    (70 deg x 2 mm), leaf thickness, lever Ø1.5 mm, linear lever law.

    Args:
        aperture: iris diameter (mm), 0.8 .. 12.
    """

    def __init__(self, aperture: Num(min=0.8, max=12.0, step=0.1, unit="mm") = 12.0):
        self._setup(
            standard="Thorlabs SM1D12D compatible",
            material="aluminium 6061",
            estimated=["housing", "chamber", "slot", "leaf thickness", "lever law"],
        )
        ap = check_range(aperture, *IRIS_RANGE, "aperture", "LeverIris")
        th = sm_thread("SM1")
        d = IRIS
        R, L, m, Df = d["od"] / 2.0, d["length"], d["male"], d["female"]
        re, rm = th["major_external"] / 2.0, th["minor_internal"] / 2.0
        rch, ra, c = d["chamber_r"], d["back_r"], 0.3
        zb, zf = m + 1.5, L - Df
        zc = (zb + zf) / 2.0
        self.aperture, self.length, self.leaf_z = ap, L, zc
        self.compatible = "SM1D12D"
        prof = [
            (ra, 0.0), (re - c, 0.0), (re, c), (re, m), (R - c, m), (R, m + c), (R, L - c),
            (R - c, L), (rm + c, L), (rm, L - c), (rm, zf), (rch, zf), (rch, zb), (ra, zb),
        ]  # fmt: skip
        g.revolve(self, prof)
        self.solid_volume = g.revolved_polygon_volume(prof)
        # lever slot through the wall
        half = math.radians(d["slot_deg"] / 2.0)
        ws = d["slot_w"]
        ri, ro = rch - 0.3, R + 0.5
        loop = [
            (ri * math.cos(-half), ri * math.sin(-half)),
            (ro * math.cos(-half), ro * math.sin(-half)),
            ("arc", (ro, 0.0), (ro * math.cos(half), ro * math.sin(half))),
            (ri * math.cos(half), ri * math.sin(half)),
            ("arc", (ri, 0.0), (ri * math.cos(-half), ri * math.sin(-half))),
        ]
        g.extrude(self, loop, zc - ws / 2.0, zc + ws / 2.0, cut=True)
        self.solid_volume -= half * (R * R - rch * rch) * ws
        # leaf pack (after the cut), closed to the aperture
        tl = d["leaf_t"]
        leaves = [(ap / 2.0, zc - tl / 2.0), (rch, zc - tl / 2.0), (rch, zc + tl / 2.0), (ap / 2.0, zc + tl / 2.0)]
        g.revolve(self, leaves)
        self.solid_volume += g.revolved_polygon_volume(leaves)
        # lever pin, radial from the leaf pack through the slot
        self.lever_angle = iris_lever_angle(ap)
        al = math.radians(self.lever_angle)
        u = (math.cos(al), math.sin(al), 0.0)
        rp, lp = d["pin_r"], R + d["pin_out"] - rch
        g.cylinder_along(self, g.add(g.scale(u, rch), (0, 0, zc)), u, rp, lp)
        self.solid_volume += g.cyl(rp, lp)
        self._thread("SM1", "female", Df, zf)
        self._thread("SM1", "male", m, 0.0)
        self._anchor("female", (0, 0, L), (0, 0, 1), (1, 0, 0))
        self.add_interface(SMThread(series="SM1", gender="female", length=Df), "female")
        self._anchor("male", (0, 0, m), (0, 0, -1), (1, 0, 0))
        self.add_interface(
            SMThread(series="SM1", gender="male", length=m, shouldered=True), "male"
        )
        self._anchor("lever", g.add(g.scale(u, R + d["pin_out"]), (0, 0, zc)), u, (0, 0, 1))
        self._anchor("optical_axis", (0, 0, zc), (0, 0, 1), (1, 0, 0))
        self.paint(COLORS["anodized"])

    def describe(self) -> str:
        return f"SM1 lever iris at Ø{self.aperture:g} mm"


@part(
    category="Optics/Mounts",
    name="Fixed filter mount",
    standard="Thorlabs FMP1 / FMP1/M compatible: Ø1\" optic, Ø0.94\" (23.9 mm) clear aperture, 8-32 / M4 tap",
    configurations={
        "FMP1-compatible": {"system": "imperial"},
        "FMP1/M-compatible": {"system": "metric"},
    },
)
class FixedFilterMount(OpticsPart):
    """Fixed mount for a Ø1" filter or mirror: round body on a foot, a
    plain Ø1" bore from the front down to a back lip, a radial retention
    setscrew tap from the top into the bore, and the post tap below.

    Source: https://www.thorlabs.com/thorproduct.cfm?partnumber=FMP1 (Ø1"
    optics, Ø0.94" (23.9 mm) clear aperture, 8-32 / M4 post tap).

    Estimated: body Ø1.50", optical height 0.87", thickness 0.35", lip
    1 mm, setscrew position, tap depth.

    Args:
        system: ``imperial`` (8-32) or ``metric`` (M4) taps.
    """

    def __init__(self, system: System = "imperial"):
        self._setup(
            standard="Thorlabs FMP1 compatible",
            material="aluminium 6061",
            estimated=["body Ø", "optical height", "thickness", "lip", "setscrew"],
        )
        if system not in SYSTEM_THREADS:
            raise OutOfRange(f"FixedFilterMount: system {system!r}; choose metric or imperial")
        od, h, foot, t, lip = 1.50 * IN, 0.87 * IN, 0.50 * IN, 0.35 * IN, 1.0
        self.system, self.height, self.thickness = system, h, t
        self.optic_d, self.max_optic, self.aperture = IN, t - lip, 23.9
        self.compatible = "FMP1" if system == "imperial" else "FMP1/M"
        loop = mount_outline(od, h, foot)
        _xz_body(self, loop, 0.0, t)
        self.solid_volume = g.loop_area(loop) * t
        ra, rb = self.aperture / 2.0, IN / 2.0 + 0.05
        prof = [(0.0, -0.5), (ra, -0.5), (ra, lip), (rb, lip), (rb, t + 0.5), (0.0, t + 0.5)]
        _bore_y(self, prof, 0.0, h)
        self.solid_volume -= g.cyl(ra, lip) + g.cyl(rb, t - lip)
        small = SYSTEM_THREADS[system][0]
        a = screw_thread(small).tap_drill / 2.0
        ys, Ro = lip + (t - lip) / 2.0, od / 2.0
        g.cylinder_along(self, (0, ys, h + Ro + 0.5), (0, 0, -1), a, Ro - rb + 1.0, cut=True)
        self.solid_volume -= cross_hole_volume(a, Ro, rb, both_sides=False)
        self._anchor("setscrew", (0, ys, h + Ro), (0, 0, 1), (1, 0, 0))
        self.add_interface(TappedHole(thread=small, depth=Ro - rb), "setscrew")
        self._tapped_hole("mount", (0, t / 2.0, 0), (0, 0, -1), small, MOUNT_TAP_DEPTH, x_axis=(1, 0, 0))
        self._anchor("seat", (0, lip, h), (0, 1, 0), (1, 0, 0))
        self.add_interface(OpticSeat(d=IN, max_thickness=t - lip), "seat")
        self._anchor("optical_axis", (0, lip, h), (0, 1, 0), (1, 0, 0))
        self.paint(COLORS["anodized"])

    def describe(self) -> str:
        return "Ø1\" fixed filter mount"
