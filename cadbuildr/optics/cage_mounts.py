"""30 mm cage mounts: right-angle kinematic mirror (KCB1-style) and XY
translator (CXY1-style).

Frame (as the cage plates): mounting face z = 0 with the post tap below
the axis, beam along +Y at the cage axis height.

* :class:`KinematicCageMirror` -- KCB1-style: a cube body cut on the 45 deg
  diagonal, SM1-minor input bore along +Y and output bore along +X meeting
  at the mirror plane, four 4-40 tapped rod holes on each port face, one
  8-32 (M4) and one 1/4"-20 (M6) tap below; a kinematic plate on the
  diagonal holds a Ø1" mirror whose front face lies on the beam crossing,
  with two 3/16"-100 adjusters (:class:`FineAdjuster`).
* :class:`CageXYMount` -- CXY1-style: a cage frame (four rod bores, two
  3/16"-100 adjuster taps from the +X and top edges) and an SM1-threaded
  ring that translates +/-1 mm in X and Z on a **planar** joint.
"""

from __future__ import annotations

import math
from typing import Literal

from cadbuildr.foundation import Assembly
from cadbuildr.foundation.interfaces import PlaneFace, ScrewHead
from cadbuildr.foundation.library import Num, assembly, part

from . import _geom as g
from ._base import COLORS, OpticsPart, sm_thread
from .cage import rod_positions
from .elements import FlatMirror
from .errors import OutOfRange, check_range
from .interfaces import CageRodBore, OpticSeat, SMThread, TappedHole, XYCarrier, XYSeat
from .mounts import _bore_y, _hole_into_bore, _xz_body
from .posts import _simpson
from .tables import CAGE_ROD_CLEAR, CAGES, IN, SYSTEM_THREADS

__all__ = [
    "CageXYFrame",
    "CageXYMount",
    "CageXYRing",
    "FineAdjuster",
    "KCBBody",
    "KCBPlate",
    "KinematicCageMirror",
    "fine_minor_d",
]

System = Literal["metric", "imperial"]
FINE_THREAD = "3/16-100"
FINE_TPI = 100
KCB_ANGLE_RANGE = 4.0  # deg, stated

# Estimated (drawing values not on the product pages).
KCB = {
    "edge": 1.70 * IN,  # body cube
    "face_offset": 3.0,  # diagonal face behind the mirror plane
    "gap": 0.5,  # kinematic gap
    "plate": 1.60 * IN,
    "plate_t": 0.35 * IN,
    "mirror_hold": 2.5,  # mirror length inside the plate bore
    "rear_r": 8.0,  # rear viewing hole
    "inset": 4.0,  # adjuster inset from the plate corner
    "rod_tap_depth": 4.0,
    "tap_depth": 0.25 * IN,
}
CXY = {"size": 1.80 * IN, "t": 0.50 * IN, "ring_od": 30.6, "clear": 0.05, "travel": 1.0, "tap_depth": 4.5}


def fine_minor_d() -> float:
    """3/16"-100 internal minor diameter (mm): D - 1.0825 P."""
    return 0.1875 * IN - 1.082532 * IN / FINE_TPI


def _fine_tap(part, x, y, z, length, axis=(0, 1, 0)):
    """Cosmetic 3/16"-100 tap bored at the minor diameter."""
    r = fine_minor_d() / 2.0
    g.cylinder_along(part, g.sub((x, y, z), g.scale(axis, 0.5)), axis, r, length + 1.0, cut=True)
    return g.cyl(r, length)


@part(
    category="Optics/Cage",
    name="Fine adjuster",
    standard='3/16"-100 fine adjuster screw (KCB1 / CXY1-style)',
)
class FineAdjuster(OpticsPart):
    """3/16"-100 adjuster: knob (knurl drawn plain) and screw with a
    chamfered tip. Built with +Z down the screw from the knob face.

    Estimated: knob Ø0.40" x 0.30", reach.

    Args:
        reach: screw length under the knob (mm).
    """

    def __init__(self, reach: Num(min=3, max=30, step=0.5) = 9.0):
        self._setup(standard='3/16"-100 adjuster', material="brass", estimated=["knob", "reach"])
        L = check_range(reach, 3, 30, "reach", "FineAdjuster")
        R, H, r = 0.20 * IN, 0.30 * IN, 0.1875 * IN / 2.0
        tip = 0.6
        prof = [
            (0.0, -H), (R - 0.5, -H), (R, -H + 0.5), (R, 0.0), (r, 0.0), (r, L - tip),
            (r - tip, L), (0.0, L),
        ]  # fmt: skip
        g.revolve(self, prof)
        self.solid_volume = g.revolved_polygon_volume(prof)
        self.reach, self.pitch = L, IN / FINE_TPI
        self._anchor("head_seat", (0, 0, 0), (0, 0, 1), (1, 0, 0))
        self.add_interface(ScrewHead(size=FINE_THREAD, length=L), "head_seat")
        self.paint(COLORS["brass"])


# --------------------------------------------------------------------------- #
# KCB1-style right-angle kinematic mirror mount
# --------------------------------------------------------------------------- #


def _bore_clip_volume(r: float, h: float, q: float) -> float:
    """Volume of a bore of radius ``r`` running ``h`` from a port face to
    the cube centre plane, minus the part beyond the 45 deg diagonal face
    (x - y' < -q in centred coordinates)."""
    if q >= r:
        return g.cyl(r, h)
    lost = _simpson(lambda x: -(x + q) * 2.0 * math.sqrt(max(r * r - x * x, 0.0)), -r, -q, 2000)
    return g.cyl(r, h) - lost


@part(
    category="Optics/Cage",
    name="Kinematic cage mirror body",
    standard="KCB1-style 30 mm cage right-angle body",
)
class KCBBody(OpticsPart):
    """Fixed body of a right-angle kinematic cage mirror: a cube with the
    corner opposite the ports cut on the 45 deg diagonal, the SM1 input
    bore (from the back face along +Y) and output bore (from the +X face)
    ending on the cube's centre planes, four 4-40 tapped rod holes per port
    face, and the 8-32 (M4) and 1/4"-20 (M6) taps below.

    The beam enters along +Y and leaves along +X; the mirror plane
    (normal (1, -1, 0) / sqrt 2) passes through the cube centre.

    Source: https://www.thorlabs.com/thorproduct.cfm?partnumber=KCB1 and
    https://www.3doptix.com/catalog/optomechanics/cage-components/thorlabs/KCB1
    (30 mm cage, SM1, four 4-40 tapped rod holes, one 8-32 and one
    1/4"-20 tap (M4 / M6 metric), Ø1" optic, two 3/16"-100 adjusters).

    Estimated: edge 1.70", diagonal face 3 mm behind the mirror plane, tap
    depths and positions; the bores are drawn at the SM1 minor diameter
    without the thread.

    Args:
        system: ``imperial`` (8-32 + 1/4"-20) or ``metric`` (M4 + M6).
    """

    def __init__(self, system: System = "imperial"):
        self._setup(
            standard="KCB1-style body",
            material="aluminium 6061",
            estimated=["edge", "diagonal face", "tap depths", "tap positions"],
        )
        if system not in SYSTEM_THREADS:
            raise OutOfRange(f"KCBBody: system {system!r}; choose metric or imperial")
        e = KCB["edge"]
        h = e / 2.0
        q = KCB["face_offset"] * math.sqrt(2.0)
        self.system, self.edge, self.height = system, e, h
        self.centre = (0.0, h, h)
        # pentagon in XY (y from the back face), extruded up Z
        loop = [(-h, 0.0), (h, 0.0), (h, e), (h - q, e), (-h, q)]
        g.extrude(self, loop, 0.0, e)
        self.solid_volume = e * (e * e - (e - q) ** 2 / 2.0)
        r = sm_thread("SM1")["minor_internal"] / 2.0
        g.cylinder_along(self, (0.0, -0.5, h), (0, 1, 0), r, h + 0.5, cut=True)
        g.cylinder_along(self, (h + 0.5, h, h), (-1, 0, 0), r, h + 0.5, cut=True)
        # two bores, each clipped by the diagonal face; they share a
        # quarter of the bicylinder 16 r^3 / 3
        self.solid_volume -= 2 * _bore_clip_volume(r, h, q) - 4.0 * r**3 / 3.0
        self.bore_r = r
        d = CAGES["30mm"]
        k = 0
        # rod anchors clocked as a cage plate facing the body would be: its
        # +X along world +X on the input face, along world +Y on the output
        for face, (base, normal, clock) in {
            "in": (lambda a, b: (a, 0.0, h + b), (0, -1, 0), (1, 0, 0)),
            "out": (lambda a, b: (h, h + a, h + b), (1, 0, 0), (0, 1, 0)),
        }.items():
            for x, z in rod_positions("30mm"):
                at = base(x, z)
                self._tapped_hole(
                    f"{face}_tap_{k % 4}", at, normal, "4-40", KCB["rod_tap_depth"],
                    group=f"{face}_taps", x_axis=(0, 0, 1),
                )  # fmt: skip
                name = f"{face}_rod_{k % 4}"
                self._anchor(name, at, g.scale(normal, -1.0), clock)
                self.add_interface(CageRodBore(system="30mm", d=d["rod_d"], thickness=0.0), name, group=f"{face}_rods")
                k += 1
        small, large = SYSTEM_THREADS[system]
        self._tapped_hole("mount", (-8.0, h - 14.0, 0.0), (0, 0, -1), small, KCB["tap_depth"], x_axis=(1, 0, 0))
        self._tapped_hole("mount_large", (7.0, h - 7.0, 0.0), (0, 0, -1), large, KCB["tap_depth"], x_axis=(1, 0, 0))
        # kinematic plate seat on the diagonal, +Z out of the face
        n_out = (-math.sqrt(0.5), math.sqrt(0.5), 0.0)
        s_back = KCB["face_offset"] + KCB["gap"]
        self._anchor("pivot", g.add(self.centre, g.scale(n_out, s_back)), n_out, (0, 0, 1))
        self.add_interface(PlaneFace(name="kcb"), "pivot")
        self._anchor("optical_axis", self.centre, (0, 1, 0), (1, 0, 0))
        self._anchor("optical_axis_out", self.centre, (1, 0, 0), (0, 0, 1))
        self.paint(COLORS["anodized"])

    def describe(self) -> str:
        return "KCB1-style right-angle cage body"


@part(
    category="Optics/Cage",
    name="Kinematic cage mirror plate",
    standard="KCB1-style kinematic plate for a Ø1\" mirror",
)
class KCBPlate(OpticsPart):
    """Kinematic plate on the body diagonal: chamfered square, built from
    its back face (z = 0, toward the body) to the front; a Ø1" bore from
    the back holds the mirror against a lip (the mirror stands proud of
    the back face so its front lies on the beam crossing), a rear viewing
    hole, and two 3/16"-100 adjuster taps (cosmetic, minor Ø) at two
    corners (the pivot at a third).

    Estimated: 1.60" square, 0.35" thick, lip position, viewing hole,
    corner inset.
    """

    def __init__(self):
        self._setup(standard="KCB1-style plate", material="aluminium 6061", estimated=["size", "thickness", "lip"])
        s, t, hold = KCB["plate"], KCB["plate_t"], KCB["mirror_hold"]
        self.plate, self.thickness = s, t
        loop = g.chamfered_rect(s, s, 1.0)
        g.extrude(self, loop, 0.0, t)
        self.solid_volume = g.loop_area(loop) * t
        rb, rr = IN / 2.0 + 0.05, KCB["rear_r"]
        prof = [(0.0, -0.5), (rb, -0.5), (rb, hold), (rr, hold), (rr, t + 0.5), (0.0, t + 0.5)]
        g.revolve(self, prof, cut=True)
        self.solid_volume -= g.cyl(rb, hold) + g.cyl(rr, t - hold)
        c = s / 2.0 - KCB["inset"]
        self.adjusters = {"adjuster_h": (c, c), "adjuster_v": (-c, -c)}
        self.pivot = (-c, c)
        for name, (x, y) in self.adjusters.items():
            self.solid_volume -= _fine_tap(self, x, y, 0.0, t, axis=(0, 0, 1))
            self._anchor(name, (x, y, t), (0, 0, 1), (1, 0, 0))
            self.add_interface(TappedHole(thread=FINE_THREAD, depth=t), name)
        self._anchor("back", (0, 0, 0), (0, 0, -1), (1, 0, 0))
        self.add_interface(PlaneFace(name="kcb"), "back")
        self._anchor("seat", (0, 0, hold), (0, 0, -1), (1, 0, 0))
        self.add_interface(OpticSeat(d=IN, max_thickness=hold + KCB["face_offset"] + KCB["gap"]), "seat")
        self.paint(COLORS["anodized"])


@assembly(
    category="Optics/Cage",
    name="Kinematic cage mirror",
    standard='Thorlabs KCB1 / KCB1/M compatible: 30 mm cage right-angle kinematic mount, Ø1" mirror, two 3/16"-100 adjusters, +/-4 deg',
    configurations={
        "KCB1-compatible": {"system": "imperial"},
        "KCB1/M-compatible": {"system": "metric"},
    },
)
class KinematicCageMirror(Assembly):
    """Right-angle kinematic cage mirror: body, kinematic plate on the
    diagonal, a Ø1" x 6 mm flat mirror whose front face lies on the beam
    crossing (+Y in, +X out) and two 3/16"-100 adjusters. Tip / tilt is not
    a joint (as :class:`~.mounts.KinematicMirrorMount`): neutral position,
    springs not drawn.

    Exposed: ``in_rod_<k>`` / ``out_rod_<k>`` (rod ends on the input and
    output faces, rods screw into the 4-40 taps), ``mount`` /
    ``mount_large`` (post taps).

    Source: https://www.thorlabs.com/thorproduct.cfm?partnumber=KCB1

    Args:
        system: ``imperial`` (8-32 + 1/4"-20) or ``metric`` (M4 + M6).
    """

    def __init__(self, system: System = "imperial"):
        self.body = KCBBody(system)
        self.plate = KCBPlate()
        self.mirror = FlatMirror("1in")
        self.ground(self.body)
        self.connect(self.plate.interface("back"), self.body.interface("pivot"))
        self.connect(self.mirror.interface("face_2"), self.plate.interface("seat"))
        reach = self.plate.thickness + KCB["gap"]
        self.adjusters = []
        for name in ("adjuster_h", "adjuster_v"):
            adj = FineAdjuster(reach)
            self.connect(adj.interface("head_seat"), self.plate.interface(name))
            self.adjusters.append(adj)
        self.angle_range_deg = KCB_ANGLE_RANGE
        for face in ("in", "out"):
            for k in range(4):
                self.expose(self.body.interface(f"{face}_rod_{k}"), f"{face}_rod_{k}")
        self.expose(self.body.interface("mount"), "mount")
        self.expose(self.body.interface("mount_large"), "mount_large")
        self.height = self.body.height


# --------------------------------------------------------------------------- #
# CXY1-style XY translator
# --------------------------------------------------------------------------- #


@part(
    category="Optics/Cage",
    name="Cage XY frame",
    standard="CXY1-style 30 mm cage XY translator frame",
)
class CageXYFrame(OpticsPart):
    """Fixed frame of a cage XY translator: chamfered square plate with
    four Ø6 mm rod bores on the 30 mm square, a central bore with room for
    the ring to move +/-1 mm, two 3/16"-100 adjuster taps from the +X and
    top edges, and the post tap below.

    Estimated: 1.80" square, 0.50" thick, central bore, tap depth.

    Args:
        system: post tap ``metric`` (M4) or ``imperial`` (8-32).
    """

    def __init__(self, system: System = "metric"):
        self._setup(standard="CXY1-style frame", material="aluminium 6061", estimated=["size", "thickness", "bore"])
        if system not in SYSTEM_THREADS:
            raise OutOfRange(f"CageXYFrame: system {system!r}; choose metric or imperial")
        s, t = CXY["size"], CXY["t"]
        h = s / 2.0
        self.size, self.thickness, self.height = s, t, h
        loop = g.chamfered_rect(s, s, 0.12 * IN, 0.0, h)
        _xz_body(self, loop, 0.0, t)
        self.solid_volume = g.loop_area(loop) * t
        # room for the ring at full travel on both axes (the diagonal)
        rf = CXY["ring_od"] / 2.0 + CXY["travel"] * math.sqrt(2.0) + 0.1
        self.bore_r = rf
        _bore_y(self, [(0.0, -0.5), (rf, -0.5), (rf, t + 0.5), (0.0, t + 0.5)], 0.0, h)
        self.solid_volume -= g.cyl(rf, t)
        d = CAGES["30mm"]
        rb = d["rod_d"] / 2.0 + CAGE_ROD_CLEAR / 2.0
        for k, (x, z) in enumerate(rod_positions("30mm")):
            _bore_y(self, [(0.0, -0.5), (rb, -0.5), (rb, t + 0.5), (0.0, t + 0.5)], x, h + z)
            self.solid_volume -= g.cyl(rb, t)
            name = f"rod_{k}"
            self._anchor(name, (x, t, h + z), (0, 1, 0), (1, 0, 0))
            self.add_interface(CageRodBore(system="30mm", d=d["rod_d"], thickness=t), name, group="rods")
        a = fine_minor_d() / 2.0
        for name, at, axis in (
            ("adjuster_x", (h, t / 2.0, h), (-1, 0, 0)),
            ("adjuster_z", (0.0, t / 2.0, s), (0, 0, -1)),
        ):
            g.cylinder_along(self, g.sub(at, g.scale(axis, 0.5)), axis, a, h - rf + 1.0, cut=True)
            self.solid_volume -= _hole_into_bore(a, h, rf)
            self._anchor(name, at, g.scale(axis, -1.0), (0, 1, 0))
            self.add_interface(TappedHole(thread=FINE_THREAD, depth=h - rf), name)
        small = SYSTEM_THREADS[system][0]
        self._tapped_hole("mount", (0, t / 2.0, 0), (0, 0, -1), small, CXY["tap_depth"], x_axis=(1, 0, 0))
        self._anchor("seat", (0, 0, h), (0, 1, 0), (1, 0, 0))
        self.add_interface(XYSeat(travel=CXY["travel"]), "seat")
        self.paint(COLORS["anodized"])


@part(
    category="Optics/Cage",
    name="Cage XY ring",
    standard="CXY1-style SM1-threaded translating ring",
)
class CageXYRing(OpticsPart):
    """Translating ring: SM1 internal thread through (cosmetic, minor Ø),
    plain outside; built along +Z (the beam) from its back face.

    Estimated: ring Ø30.6 mm, thickness as the frame.
    """

    def __init__(self):
        self._setup(standard="CXY1-style ring", material="aluminium 6061", estimated=["ring Ø", "thickness"])
        t, R = CXY["t"], CXY["ring_od"] / 2.0
        rm, c = sm_thread("SM1")["minor_internal"] / 2.0, 0.3
        prof = [(rm, 0.0), (R - c, 0.0), (R, c), (R, t - c), (R - c, t), (rm, t)]
        g.revolve(self, prof)
        self.solid_volume = g.revolved_polygon_volume(prof)
        self.thickness = t
        self._thread("SM1", "female", t, 0.0)
        self._anchor("carrier", (0, 0, 0), (0, 0, 1), (1, 0, 0))
        self.add_interface(XYCarrier(travel=CXY["travel"]), "carrier")
        self._anchor("thread_front", (0, 0, t), (0, 0, 1), (1, 0, 0))
        self.add_interface(SMThread(series="SM1", gender="female", length=t), "thread_front")
        self._anchor("thread_back", (0, 0, 0), (0, 0, -1), (1, 0, 0))
        self.add_interface(SMThread(series="SM1", gender="female", length=t), "thread_back")
        self._anchor("optical_axis", (0, 0, t / 2.0), (0, 0, 1), (1, 0, 0))
        self.paint(COLORS["anodized"])


@assembly(
    category="Optics/Cage",
    name="Cage XY mount",
    standard="Thorlabs CXY1 compatible: 30 mm cage XY translator, +/-1 mm, SM1 bore, two 3/16\"-100 adjusters",
    configurations={
        "CXY1-compatible": {"system": "imperial"},
        "CXY1 (metric tap)": {"system": "metric"},
        "CXY1-compatible, x = +1 mm": {"system": "imperial", "x": 1.0},
    },
)
class CageXYMount(Assembly):
    """Cage XY translator: the SM1 ring moves in its frame on a planar
    joint, ``x`` along +X and ``z`` along +Z (up), each limited to +/-1 mm
    (checked here: foundation planar joints carry no limits). Adjusters
    drawn at the neutral reach; return springs not drawn.

    Exposed: ``rod_<k>``, ``mount``, ``thread_front`` / ``thread_back``.

    Source: https://www.thorlabs.com/thorproduct.cfm?partnumber=CXY1
    (+/-1 mm, SM1, two 3/16"-100 adjusters).

    Args:
        system: post tap ``metric`` (M4) or ``imperial`` (8-32).
        x: ring offset along +X (mm).
        z: ring offset along +Z (mm).
    """

    def __init__(
        self,
        system: System = "imperial",
        x: Num(min=-1, max=1, step=0.05) = 0.0,
        z: Num(min=-1, max=1, step=0.05) = 0.0,
    ):
        travel = CXY["travel"]
        x = check_range(x, -travel, travel, "x", "CageXYMount")
        z = check_range(z, -travel, travel, "z", "CageXYMount")
        self.x, self.z, self.travel = x, z, travel
        self.body = CageXYFrame(system)
        self.ring = CageXYRing()
        self.ground(self.body)
        # the seat frame: +Z along the beam (+Y), +X along X, so its +Y is -Z
        self.connect(self.ring.interface("carrier"), self.body.interface("seat"), dx=x, dy=-z, angle=0.0)
        self.adjusters = []
        for name in ("adjuster_x", "adjuster_z"):
            adj = FineAdjuster(CXY["size"] / 2.0 - self.body.bore_r)
            self.connect(adj.interface("head_seat"), self.body.interface(name))
            self.adjusters.append(adj)
        for k in range(4):
            self.expose(self.body.interface(f"rod_{k}"), f"rod_{k}")
        self.expose(self.body.interface("mount"), "mount")
        self.expose(self.ring.interface("thread_front"), "thread_front")
        self.expose(self.ring.interface("thread_back"), "thread_back")
        self.height = self.body.height
