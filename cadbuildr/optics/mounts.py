"""Lens and mirror mounts.

Mount frame: the mounting face is z = 0 (tapped hole at the origin, +Z
up), the optical axis runs along +Y at the mount's optical height, and the
optic loads from the front (+Y). Every mount has an ``optical_axis``
anchor (+Z along the beam) on the optic's seat plane.

* :class:`FixedLensMount` -- LMR-style SM05 / SM1 / SM2 fixed mount: SM
  internal thread (cosmetic, bore at the real minor diameter) with a
  back lip, foot with the post tap. Optic held by a
  :class:`RetainingRing`.
* :class:`RetainingRing` -- SMxRR-style threaded ring (major diameter,
  spanner slots).
* :class:`KinematicMirrorMount` -- KM100 / KM200-style: back plate (post
  tap, two 1/4"-80 adjuster taps, pivot), front plate (optic bore, lip,
  nylon-tip setscrew tap), pivot ball and two adjusters at the real
  corner positions.
* :class:`RotationMount` -- RSP-style SM1 / SM05 rotation mount: housing +
  threaded rotor on a **revolute** joint.
"""

from __future__ import annotations

import math
from typing import Literal

from cadbuildr.foundation import Assembly
from cadbuildr.foundation.interfaces import PivotHole, PivotPin, PlaneFace, ScrewHead
from cadbuildr.foundation.library import Num, OneOf, assembly, part

from . import _geom as g
from ._base import COLORS, OpticsPart, screw_thread, sm_thread
from .errors import OutOfRange, check_range, lookup
from .interfaces import OpticSeat, SMThread, TappedHole
from .posts import _simpson
from .tables import (
    IN,
    KINEMATIC,
    KM_ADJUSTER_TPI,
    KM_ANGLE_RANGE,
    LENS_MOUNTS,
    RETAINING_RINGS,
    ROTATION_MOUNTS,
    SM_OPTIC,
    SYSTEM_THREADS,
)

__all__ = [
    "FixedLensMount",
    "KMAdjuster",
    "KMBackPlate",
    "KMFrontPlate",
    "KinematicMirrorMount",
    "PivotBall",
    "RetainingRing",
    "RotationMount",
    "RotationMountHousing",
    "RotationMountRotor",
    "mount_outline",
]

System = Literal["metric", "imperial"]
MOUNT_TAP_DEPTH = 0.25 * IN  # Estimated
LIP = 1.0  # Estimated back-lip thickness


def mount_outline(od: float, height: float, foot_w: float):
    """(x, z) loop of a round mount body of ``od`` centred at ``height``
    above the mounting face, on a foot ``foot_w`` wide down to z = 0."""
    Ro, hw = od / 2.0, foot_w / 2.0
    zc = height - math.sqrt(Ro * Ro - hw * hw)
    if zc <= 0.5:
        raise OutOfRange(
            f"mount body Ø{od:.1f} mm does not fit {height:.1f} mm above the mounting face"
        )
    return [(-hw, 0.0), (hw, 0.0), (hw, zc), ("arc", (0.0, height + Ro), (-hw, zc))]


def _xz_body(part, loop, y0: float, y1: float):
    """Extrude an (x, z) loop from y = y0 to y = y1."""
    # sketch u = X, v = Z: normal X x Z = -Y, so the extrusion runs toward -Y
    return g.extrude(part, loop, -y1, -y0, u=(1, 0, 0), v=(0, 0, 1))


def _bore_y(part, profile_rz, x: float, z: float, y0: float = 0.0, cut: bool = True):
    """Revolve an (r, y') profile about the Y axis line through (x, y0, z)."""
    return g.revolve(
        part, profile_rz, base=(x, y0, z), axis=(0, 1, 0), radial=(1, 0, 0), cut=cut
    )


def _hole_into_bore(a: float, half_side: float, rb: float) -> float:
    """Volume of a radial hole of radius ``a`` from a flat face
    ``half_side`` from a bore axis down to the bore (radius ``rb``)."""
    return _simpson(
        lambda x: 2
        * math.sqrt(max(a * a - x * x, 0.0))
        * (half_side - math.sqrt(max(rb * rb - x * x, 0.0))),
        -a,
        a,
        400,
    )


# --------------------------------------------------------------------------- #
# fixed lens mount + retaining ring
# --------------------------------------------------------------------------- #


@part(
    category="Optics/Mounts",
    name="Fixed lens mount",
    standard="Thorlabs LMR05 / LMR1 / LMR2 compatible: SM-threaded bore with back lip, 8-32 / M4 tap",
    configurations={
        "LMR1/M-compatible": {"series": "SM1", "system": "metric"},
        "LMR1-compatible": {"series": "SM1", "system": "imperial"},
        "LMR05/M-compatible": {"series": "SM05", "system": "metric"},
        "LMR2/M-compatible": {"series": "SM2", "system": "metric"},
    },
)
class FixedLensMount(OpticsPart):
    """Fixed mount for a Ø1/2", Ø1" or Ø2" optic: SM internal thread from
    the front down to a back lip (clear aperture), round body on a foot
    with the post tap underneath.

    Source: https://www.thorlabs.com/newgrouppage9.cfm?objectgroup_id=1433
    (LMR1: SM1 1.035"-40 internal thread with back lip; optic up to 0.28"
    thick; clear aperture Ø0.90"; optical height 0.87"; 8-32 / M4 tap).
    The thread is cosmetic: the bore is at the SM internal minor diameter.

    Estimated: body Ø, foot width, lip 1.0 mm, tap depth 0.25"; SM05 / SM2
    optical heights and apertures; body thickness = lip + max optic +
    retaining ring.

    Args:
        series: ``SM05``, ``SM1`` or ``SM2`` (optic Ø1/2", Ø1", Ø2").
        system: post tap ``metric`` (M4) or ``imperial`` (8-32).
    """

    def __init__(self, series: OneOf[LENS_MOUNTS] = "SM1", system: System = "metric"):
        self._setup(
            standard="Thorlabs LMR-series compatible",
            material="aluminium 6061",
            estimated=["body Ø", "foot width", "lip", "tap depth"]
            + ([] if series == "SM1" else ["optical height", "aperture"]),
        )
        data = lookup(LENS_MOUNTS, series, "series", "FixedLensMount")
        if system not in SYSTEM_THREADS:
            raise OutOfRange(
                f"FixedLensMount: system {system!r}; choose metric or imperial"
            )
        th = sm_thread(series)
        ring = RETAINING_RINGS[series]["thick"]
        t = LIP + data["max_optic"] + ring
        h = data["height"]
        self.series, self.system, self.height, self.thickness = series, system, h, t
        self.optic_d = SM_OPTIC[series]
        self.max_optic = data["max_optic"]
        loop = mount_outline(data["od"], h, data["foot_w"])
        _xz_body(self, loop, 0.0, t)
        self.solid_volume = g.loop_area(loop) * t
        ra, rm, c = data["aperture"] / 2.0, th["minor_internal"] / 2.0, 0.4
        prof = [
            (0.0, -0.5),
            (ra, -0.5),
            (ra, LIP),
            (rm, LIP),
            (rm, t - c),
            (rm + c, t),
            (rm + c, t + 0.5),
            (0.0, t + 0.5),
        ]
        _bore_y(self, prof, 0.0, h)
        self.solid_volume -= (
            g.cyl(ra, LIP)
            + g.cyl(rm, t - LIP - c)
            + math.pi * c / 3 * (rm * rm + rm * (rm + c) + (rm + c) ** 2)
        )
        self._thread(series, "female", t - LIP, LIP)
        small = SYSTEM_THREADS[system][0]
        self._tapped_hole(
            "mount",
            (0, t / 2.0, 0),
            (0, 0, -1),
            small,
            MOUNT_TAP_DEPTH,
            x_axis=(1, 0, 0),
        )
        self._anchor("thread", (0, t, h), (0, 1, 0), (1, 0, 0))
        self.add_interface(
            SMThread(series=series, gender="female", length=t - LIP), "thread"
        )
        self._anchor("seat", (0, LIP, h), (0, 1, 0), (1, 0, 0))
        self.add_interface(
            OpticSeat(d=self.optic_d, max_thickness=self.max_optic), "seat"
        )
        self._anchor("optical_axis", (0, LIP, h), (0, 1, 0), (1, 0, 0))
        self.paint(COLORS["anodized"])

    def describe(self) -> str:
        return f"{self.series} fixed lens mount, optical height {self.height:.1f} mm"


@part(
    category="Optics/Mounts",
    name="Retaining ring",
    standard="Thorlabs SM05RR / SM1RR / SM2RR compatible: SM external thread, spanner slots",
    configurations={f"{s}RR-compatible": {"series": s} for s in RETAINING_RINGS},
)
class RetainingRing(OpticsPart):
    """Threaded retaining ring that holds an optic in an SM-threaded bore.
    Built along +Z: back face (bears on the optic) at z = 0, front face
    with two spanner slots at z = thickness. The thread is cosmetic: the
    ring OD is the SM external (UNS-2A) major diameter.

    Source: https://www.thorlabs.com/threading-specifications (SM threads).

    Estimated: thickness, bore (the mount's clear aperture), slot size.

    Args:
        series: ``SM05``, ``SM1`` or ``SM2``.
    """

    def __init__(self, series: OneOf[RETAINING_RINGS] = "SM1"):
        self._setup(
            standard="Thorlabs SMxRR compatible",
            material="aluminium 6061",
            estimated=["thickness", "bore", "slot size"],
        )
        data = lookup(RETAINING_RINGS, series, "series", "RetainingRing")
        th = sm_thread(series)
        T = data["thick"]
        ro = th["major_external"] / 2.0
        ri = LENS_MOUNTS[series]["aperture"] / 2.0
        self.series, self.thickness = series, T
        prof = [
            (ri, 0.0),
            (ro - 0.2, 0.0),
            (ro, 0.2),
            (ro, T - 0.2),
            (ro - 0.2, T),
            (ri, T),
        ]
        g.revolve(self, prof)
        self.solid_volume = g.revolved_polygon_volume(prof)
        w, sd = data["slot_w"], data["slot_d"]
        depth = T / 2.0
        from .posts import _chord_strip

        for sx in (1, -1):
            cx = sx * (ri + sd) / 2.0
            g.extrude(self, g.rect(ri + sd, w, cx, 0.0), T - depth, T + 0.1, cut=True)
        self.solid_volume -= 2 * (w * (ri + sd) - _chord_strip(ri, w / 2.0)) * depth
        self._thread(series, "male", T, 0.0)
        self._anchor("thread", (0, 0, T), (0, 0, -1), (1, 0, 0))
        self.add_interface(
            SMThread(series=series, gender="male", length=T, shouldered=False), "thread"
        )
        self._anchor("seat", (0, 0, 0), (0, 0, -1), (1, 0, 0))
        self.add_interface(OpticSeat(d=SM_OPTIC[series]), "seat")
        self.paint(COLORS["anodized"])

    def describe(self) -> str:
        return f"{self.series} retaining ring"


# --------------------------------------------------------------------------- #
# kinematic mirror mount
# --------------------------------------------------------------------------- #

KM_SIZES = {"1in": "KM100", "2in": "KM200"}


def _km_geom(size: str):
    d = KINEMATIC[size]
    s = d["plate"]
    c = s / 2.0 - d["inset"]
    h = d["height"]
    return d, s, c, h


@part(
    category="Optics/Mounts/Kinematic",
    name="Kinematic mount back plate",
    standard="KM100 / KM200-style back plate",
)
class KMBackPlate(OpticsPart):
    """Fixed plate of a kinematic mirror mount: square plate in the XZ
    plane (y from 0 to the plate thickness) on a foot down to the mounting
    face; post tap underneath; beam clearance hole; two 1/4"-80 adjuster
    taps (cosmetic: bored at the minor diameter) and the pivot at the real
    corner positions.

    Source: https://www.thorlabs.com/kinematic-mirror-mounts-with-two-adjusters
    (two 1/4"-80 adjusters, Ø1" / Ø2" optics, 8-32 / M4 mounting).

    Estimated: plate size and thickness, corner inset, clearance hole.

    Args:
        size: ``1in`` (KM100-style) or ``2in`` (KM200-style).
        system: post tap ``metric`` (M4) or ``imperial`` (8-32).
    """

    def __init__(self, size: OneOf[KINEMATIC] = "1in", system: System = "metric"):
        self._setup(
            standard="KM-style kinematic mount",
            material="aluminium 6061",
            estimated=["plate size", "thickness", "corner inset"],
        )
        d, s, c, h = _km_geom(size)
        if system not in SYSTEM_THREADS:
            raise OutOfRange(
                f"KMBackPlate: system {system!r}; choose metric or imperial"
            )
        bt = d["back_t"]
        self.size, self.system, self.plate, self.height, self.corner = (
            size,
            system,
            s,
            h,
            c,
        )
        top = h + s / 2.0
        loop = g.chamfered_rect(s, top, 1.0, 0.0, top / 2.0)
        _xz_body(self, loop, 0.0, bt)
        self.solid_volume = g.loop_area(loop) * bt
        rc = d["optic"] * 0.35
        _bore_y(
            self, [(0.0, -0.5), (rc, -0.5), (rc, bt + 0.5), (0.0, bt + 0.5)], 0.0, h
        )
        self.solid_volume -= g.cyl(rc, bt)
        # 1/4"-80 adjuster taps (minor diameter D - 1.0825 P) at two corners
        p = IN / KM_ADJUSTER_TPI
        ra = (0.25 * IN - 1.082532 * p) / 2.0
        self.adjusters = {"adjuster_h": (c, h + c), "adjuster_v": (-c, h - c)}
        self.pivot = (-c, h + c)
        for name, (x, z) in self.adjusters.items():
            _bore_y(
                self, [(0.0, -0.5), (ra, -0.5), (ra, bt + 0.5), (0.0, bt + 0.5)], x, z
            )
            self.solid_volume -= g.cyl(ra, bt)
            self._anchor(name, (x, 0.0, z), (0, -1, 0), (1, 0, 0))
            self.add_interface(TappedHole(thread="1/4-80", depth=bt), name)
        small = SYSTEM_THREADS[system][0]
        self._tapped_hole(
            "mount",
            (0, bt / 2.0, 0),
            (0, 0, -1),
            small,
            MOUNT_TAP_DEPTH,
            x_axis=(1, 0, 0),
        )
        gap = d["gap"]
        self._anchor("pivot", (0.0, bt + gap, h), (0, 1, 0), (1, 0, 0))
        self.add_interface(PlaneFace(name=f"km_{size}"), "pivot")
        self._anchor(
            "pivot_ball",
            (self.pivot[0], bt + gap / 2.0, self.pivot[1]),
            (0, 1, 0),
            (1, 0, 0),
        )
        self.add_interface(PlaneFace(name="km_ball"), "pivot_ball")
        self.paint(COLORS["anodized"])


@part(
    category="Optics/Mounts/Kinematic",
    name="Kinematic mount front plate",
    standard="KM100 / KM200-style front plate",
)
class KMFrontPlate(OpticsPart):
    """Moving plate: square plate holding the optic in a bore with a back
    lip, a nylon-tipped setscrew tap from the top; built from its back face
    (y = 0) forward. The optic's front face sits flush with the plate
    front.

    Estimated: as :class:`KMBackPlate`; lip 1 mm; 8-32 / M4 retention tap.

    Args:
        size: ``1in`` or ``2in``.
        optic_thickness: thickness of the optic it holds (mm).
    """

    def __init__(
        self,
        size: OneOf[KINEMATIC] = "1in",
        optic_thickness: Num(min=3, max=15, step=0.5) = 6.0,
        system: System = "metric",
    ):
        self._setup(
            standard="KM-style kinematic mount",
            material="aluminium 6061",
            estimated=["plate size", "thickness", "lip"],
        )
        d, s, c, h = _km_geom(size)
        ft = d["front_t"]
        tmin = 3.0 if size == "1in" else 4.0  # stated minimum optic thickness
        optic_thickness = check_range(
            optic_thickness, tmin, ft - LIP, "optic_thickness", "KMFrontPlate"
        )
        self.size, self.plate, self.thickness, self.optic_thickness = (
            size,
            s,
            ft,
            optic_thickness,
        )
        loop = g.chamfered_rect(s, s, 1.0, 0.0, 0.0)
        # front plate is centred on the optical axis (x = 0, z = 0 here; the
        # assembly places it at the optical height)
        _xz_body(self, loop, 0.0, ft)
        self.solid_volume = g.loop_area(loop) * ft
        rb = d["optic"] / 2.0 + 0.05
        ra = d["optic"] / 2.0 - 1.2
        seat_y = ft - optic_thickness
        prof = [
            (0.0, -0.5),
            (ra, -0.5),
            (ra, seat_y),
            (rb, seat_y),
            (rb, ft + 0.5),
            (0.0, ft + 0.5),
        ]
        _bore_y(self, prof, 0.0, 0.0)
        self.solid_volume -= g.cyl(ra, seat_y) + g.cyl(rb, optic_thickness)
        # retention setscrew tap from the top edge into the bore
        small = SYSTEM_THREADS[system][0]
        t = screw_thread(small)
        a = t.tap_drill / 2.0
        yc = seat_y + optic_thickness / 2.0
        g.cylinder_along(
            self, (0, yc, s / 2.0 + 0.5), (0, 0, -1), a, s / 2.0 - rb + 1.0, cut=True
        )
        self.solid_volume -= _hole_into_bore(a, s / 2.0, rb)
        self._anchor("setscrew", (0, yc, s / 2.0), (0, 0, 1), (1, 0, 0))
        self.add_interface(TappedHole(thread=small, depth=s / 2.0 - rb), "setscrew")
        self._anchor("back", (0, 0, 0), (0, -1, 0), (1, 0, 0))
        self.add_interface(PlaneFace(name=f"km_{size}"), "back")
        self._anchor("seat", (0, seat_y, 0), (0, 1, 0), (1, 0, 0))
        self.add_interface(OpticSeat(d=d["optic"], max_thickness=ft - LIP), "seat")
        self._anchor("optical_axis", (0, ft, 0), (0, 1, 0), (1, 0, 0))
        self.paint(COLORS["anodized"])


@part(
    category="Optics/Mounts/Kinematic",
    name="Kinematic adjuster",
    standard='1/4"-80 fine adjuster (KM-style)',
)
class KMAdjuster(OpticsPart):
    """1/4"-80 adjuster: knurled knob (drawn plain) at the back, screw
    through the back plate to a ball tip on the front plate. Built with +Z
    down the screw from the knob face (z = 0). Thread cosmetic (major Ø).

    Estimated: knob size, screw length, tip radius.

    Args:
        size: ``1in`` or ``2in`` (knob and length).
    """

    def __init__(self, size: OneOf[KINEMATIC] = "1in"):
        self._setup(
            standard='1/4"-80 adjuster',
            material="brass",
            estimated=["knob size", "screw length", "tip"],
        )
        d = KINEMATIC[size]
        R, H = d["knob_d"] / 2.0, d["knob_h"]
        r, L = 0.25 * IN / 2.0, d["back_t"] + d["gap"]
        self.size, self.reach = size, L
        tip = r * 0.6
        # chamfered tip (keeps the closed-form volume exact)
        prof = [
            (0.0, -H),
            (R - 0.5, -H),
            (R, -H + 0.5),
            (R, 0.0),
            (r, 0.0),
            (r, L - tip),
            (r - tip, L),
            (0.0, L),
        ]
        g.revolve(self, prof)
        self.solid_volume = g.revolved_polygon_volume(prof)
        self.pitch = IN / KM_ADJUSTER_TPI
        self.resolution_mrad_per_rev = (
            self.pitch
            / (2 * (KINEMATIC[size]["plate"] / 2.0 - KINEMATIC[size]["inset"]))
            * 1000.0
        )
        self._anchor("head_seat", (0, 0, 0), (0, 0, 1), (1, 0, 0))
        self.add_interface(ScrewHead(size="1/4-80", length=L), "head_seat")
        self.paint(COLORS["brass"])


@part(
    category="Optics/Mounts/Kinematic",
    name="Pivot ball",
    standard="Steel ball (KM-style pivot)",
)
class PivotBall(OpticsPart):
    """Steel pivot ball between the kinematic plates (a true sphere).

    Args:
        d: ball diameter (mm).
    """

    def __init__(self, d: Num(min=1, max=10, step=0.1) = 3.0):
        self._setup(standard="steel ball", material="steel")
        r = check_range(d, 1, 10, "d", "PivotBall") / 2.0
        prof = [(0.0, -r), ("arc", (r, 0.0), (0.0, r))]
        g.revolve(self, prof)
        self.solid_volume = 4.0 / 3.0 * math.pi * r**3
        self.d = 2 * r
        self._anchor("center", (0, 0, 0), (0, 0, 1), (1, 0, 0))
        self.add_interface(PlaneFace(name="km_ball"), "center")
        self.paint(COLORS["steel"])


@assembly(
    category="Optics/Mounts",
    name="Kinematic mirror mount",
    standard='Thorlabs KM100 / KM200 compatible: two 1/4"-80 adjusters, +/-4 deg',
    configurations={
        "KM100-compatible": {"size": "1in"},
        "KM200-compatible": {"size": "2in"},
    },
)
class KinematicMirrorMount(Assembly):
    """Kinematic mirror mount for a Ø1" or Ø2" optic: back plate on the
    post, front plate on the pivot ball and two adjusters at the real
    corner positions (pivot top-left, adjusters top-right and bottom-left
    seen from the front). Springs are not modelled and the tip / tilt is
    not a joint (foundation has no two-axis joint): the plates are shown
    at the neutral position.

    Exposed: ``mount`` (post tap), ``seat`` (optic seat), ``optical_axis``.

    Source: https://www.thorlabs.com/kinematic-mirror-mounts-with-two-adjusters

    Args:
        size: ``1in`` (KM100-style) or ``2in`` (KM200-style).
        system: post tap ``metric`` (M4) or ``imperial`` (8-32).
        optic_thickness: thickness of the optic (mm).
    """

    def __init__(
        self,
        size: OneOf[KINEMATIC] = "1in",
        system: System = "metric",
        optic_thickness: Num(min=3, max=15, step=0.5) = 6.0,
    ):
        self.size = size
        self.back = KMBackPlate(size, system)
        self.front = KMFrontPlate(size, optic_thickness, system)
        self.ground(self.back)
        self.connect(self.front.interface("back"), self.back.interface("pivot"))
        self.adjusters = []
        for name in ("adjuster_h", "adjuster_v"):
            adj = KMAdjuster(size)
            self.connect(adj.interface("head_seat"), self.back.interface(name))
            self.adjusters.append(adj)
        self.angle_range_deg = KM_ANGLE_RANGE
        self.expose(self.back.interface("mount"), "mount")
        self.expose(self.front.interface("seat"), "seat")
        self.ball = PivotBall(3.0 if size == "1in" else 4.0)
        self.connect(self.ball.interface("center"), self.back.interface("pivot_ball"))
        self.height = self.back.height


# --------------------------------------------------------------------------- #
# rotation mount
# --------------------------------------------------------------------------- #


@part(
    category="Optics/Mounts/Rotation",
    name="Rotation mount housing",
    standard="RSP-style rotation mount housing",
)
class RotationMountHousing(OpticsPart):
    """Fixed housing: round body on a foot, bore for the rotor, post tap.

    Estimated: housing Ø, thickness, rotor bore, optical height.

    Args:
        series: ``SM1`` or ``SM05``.
        system: post tap ``metric`` (M4) or ``imperial`` (8-32).
    """

    def __init__(
        self, series: OneOf[ROTATION_MOUNTS] = "SM1", system: System = "metric"
    ):
        self._setup(
            standard="RSP-style rotation mount",
            material="aluminium 6061",
            estimated=["housing Ø", "thickness", "optical height"],
        )
        d = lookup(ROTATION_MOUNTS, series, "series", "RotationMountHousing")
        T, h = d["thick"], d["height"]
        self.series, self.height, self.thickness = series, h, T
        loop = mount_outline(d["od"], h, d["foot_w"])
        _xz_body(self, loop, 0.0, T)
        self.solid_volume = g.loop_area(loop) * T
        rb = d["rotor_od"] / 2.0 + 0.05
        _bore_y(self, [(0.0, -0.5), (rb, -0.5), (rb, T + 0.5), (0.0, T + 0.5)], 0.0, h)
        self.solid_volume -= g.cyl(rb, T)
        small = SYSTEM_THREADS[system][0]
        self._tapped_hole(
            "mount",
            (0, T / 2.0, 0),
            (0, 0, -1),
            small,
            MOUNT_TAP_DEPTH,
            x_axis=(1, 0, 0),
        )
        self._anchor("bearing", (0, T, h), (0, 1, 0), (1, 0, 0))
        self.add_interface(PivotHole(d=d["rotor_od"]), "bearing")
        self.paint(COLORS["anodized"])


@part(
    category="Optics/Mounts/Rotation",
    name="Rotation mount rotor",
    standard="RSP-style SM-threaded rotor",
)
class RotationMountRotor(OpticsPart):
    """Rotating ring: front bezel (knurl drawn plain) and a spigot that
    turns in the housing bore; SM internal thread through (cosmetic, minor
    diameter). Built from the bezel's back face (z = 0) with +Z toward the
    front; the spigot runs back to z = -housing thickness.

    Args:
        series: ``SM1`` or ``SM05``.
    """

    def __init__(self, series: OneOf[ROTATION_MOUNTS] = "SM1"):
        self._setup(
            standard="RSP-style rotation mount",
            material="aluminium 6061",
            estimated=["bezel size"],
        )
        d = lookup(ROTATION_MOUNTS, series, "series", "RotationMountRotor")
        th = sm_thread(series)
        T, ro, rm = d["thick"], d["rotor_od"] / 2.0, th["minor_internal"] / 2.0
        Rb, bz = d["od"] / 2.0 - 1.5, 4.0
        self.series = series
        prof = [
            (rm, -T),
            (ro, -T),
            (ro, 0.0),
            (Rb - 0.5, 0.0),
            (Rb, 0.5),
            (Rb, bz - 0.5),
            (Rb - 0.5, bz),
            (rm, bz),
        ]
        g.revolve(self, prof)
        self.solid_volume = g.revolved_polygon_volume(prof)
        self._thread(series, "female", T + bz, -T)
        self._anchor("pivot", (0, 0, 0), (0, 0, -1), (1, 0, 0))
        self.add_interface(PivotPin(d=d["rotor_od"]), "pivot")
        self._anchor("thread", (0, 0, bz), (0, 0, 1), (1, 0, 0))
        self.add_interface(
            SMThread(series=series, gender="female", length=T + bz), "thread"
        )
        self._anchor("optical_axis", (0, 0, 0), (0, 0, 1), (1, 0, 0))
        self.paint(COLORS["anodized"])


@assembly(
    category="Optics/Mounts",
    name="Rotation mount",
    standard="Thorlabs RSP1 / RSP05 compatible: SM1 / SM05 threaded rotor, 360 deg",
    configurations={
        "RSP1-compatible": {"series": "SM1"},
        "RSP05-compatible": {"series": "SM05"},
    },
)
class RotationMount(Assembly):
    """Rotation mount: the rotor turns in the housing on a **revolute**
    joint (``angle`` in degrees). Exposed: ``mount`` (post tap) and
    ``thread`` (SM internal thread of the rotor, for a lens tube or a
    retaining ring).

    Args:
        series: ``SM1`` or ``SM05``.
        system: post tap ``metric`` (M4) or ``imperial`` (8-32).
        angle: rotor angle (degrees).
    """

    def __init__(
        self,
        series: OneOf[ROTATION_MOUNTS] = "SM1",
        system: System = "metric",
        angle: Num(min=-360, max=360, step=1, unit="deg") = 0.0,
    ):
        self.housing = RotationMountHousing(series, system)
        self.rotor = RotationMountRotor(series)
        self.ground(self.housing)
        self.connect(
            self.rotor.interface("pivot"),
            self.housing.interface("bearing"),
            angle=math.radians(float(angle)),
        )
        self.angle = float(angle)
        self.expose(self.housing.interface("mount"), "mount")
        self.expose(self.rotor.interface("thread"), "thread")
        self.height = self.housing.height
