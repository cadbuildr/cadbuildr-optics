"""Single-axis translation stages as envelopes with the real mounting
holes and travel.

* :class:`TranslationStage` -- ``kind="ball"`` (MT1-compatible ball-bearing
  stage, 1/2" travel, seven 1/4"-20 / M6 taps 0.25" deep in the
  platform) or ``kind="dovetail"`` (DT12-compatible dovetail stage, 1/2"
  travel, 8-32 / M4 taps). The base and the platform are **envelopes**
  (outer blocks; bearings, dovetail, springs and the lead screw inside
  are not modelled); the actuator is an envelope cylinder.

* :class:`RotationPlatform` -- RP01-style Ø2" manual rotation platform
  (2.45" square base, 0.63" platform height): the platform turns on a
  **revolute** joint; 8-32 / 1/4"-20 (M4 / M6) platform taps.

The travel is a **slider** joint (``StageCarriage`` on ``StageRail``)
limited to +/- travel / 2 about mid travel, along the stage's +X.
"""

from __future__ import annotations

import math
from typing import Literal

from cadbuildr.foundation import Assembly
from cadbuildr.foundation.interfaces import PivotHole, PivotPin, PlaneFace, ScrewHole
from cadbuildr.foundation.library import Num, OneOf, assembly, part

from . import _geom as g
from ._base import COLORS, OpticsPart
from .errors import OutOfRange, lookup
from .interfaces import StageCarriage, StageRail, TableFoot
from .tables import COUNTERBORE, IN, STAGE_TAP_DEPTH, STAGES, SYSTEM_THREADS

__all__ = [
    "RotationPlatform",
    "RotationPlatformBase",
    "RotationPlatformTop",
    "StageActuatorEnvelope",
    "StageBaseEnvelope",
    "StagePlatformEnvelope",
    "TranslationStage",
    "stage_top_holes",
]

System = Literal["metric", "imperial"]
STAGE_KINDS = {"ball": "MT1", "dovetail": "DT12"}


def stage_top_holes(kind: str):
    """(x, y) of the platform taps. Ball (MT1-style): centre, the corners
    of a 1" square and two on the travel axis 1" out (7 taps, stated
    count; Estimated pattern). Dovetail (DT12-style): centre and two on
    the travel axis at +/- 0.35" (Estimated)."""
    if kind == "ball":
        a = 0.5 * IN
        return [
            (0.0, 0.0),
            (a, a),
            (-a, a),
            (a, -a),
            (-a, -a),
            (2 * a, 0.0),
            (-2 * a, 0.0),
        ]
    a = 0.35 * IN
    return [(0.0, 0.0), (a, 0.0), (-a, 0.0)]


@part(
    category="Optics/Stages",
    name="Stage base (envelope)",
    standard="Translation stage base envelope (MT1 / DT12-style)",
)
class StageBaseEnvelope(OpticsPart):
    """Fixed base of a translation stage as an envelope block with its
    bottom mounting taps. Origin at the base centre on the table.

    Args:
        kind: ``ball`` or ``dovetail``.
        system: ``metric`` or ``imperial`` taps.
    """

    def __init__(self, kind: OneOf[STAGE_KINDS] = "ball", system: System = "metric"):
        self._setup(
            standard=f"{STAGE_KINDS.get(kind, kind)}-style stage base envelope",
            material="aluminium 6061",
            estimated=["outline", "bottom tap positions"],
        )
        d = lookup(STAGES, kind, "kind", "StageBaseEnvelope")
        if system not in SYSTEM_THREADS:
            raise OutOfRange(
                f"StageBaseEnvelope: system {system!r}; choose metric or imperial"
            )
        w, l, hb = d["w"], d["l"], d["h"] - d["carriage_h"]
        loop = g.chamfered_rect(l, w, 1.0)
        g.extrude(self, loop, 0.0, hb)
        self.solid_volume = g.loop_area(loop) * hb
        self.kind, self.height = kind, hb
        small = SYSTEM_THREADS[system][0]
        a = (l / 2.0 - 0.25 * IN, w / 2.0 - 0.25 * IN)
        for k, (x, y) in enumerate(
            [(a[0], a[1]), (-a[0], a[1]), (a[0], -a[1]), (-a[0], -a[1])]
        ):
            self._tapped_hole(
                f"bottom_{k}",
                (x, y, 0.0),
                (0, 0, -1),
                small,
                min(STAGE_TAP_DEPTH, hb - 2.0),
                group="bottom",
                x_axis=(1, 0, 0),
            )
        self._anchor("rail", (0, 0, hb), (1, 0, 0), (0, 0, 1))
        self.add_interface(StageRail(kind=kind, travel=d["travel"]), "rail")
        self._anchor("foot", (0, 0, 0), (0, 0, -1), (1, 0, 0))
        self.add_interface(TableFoot(), "foot")
        self._anchor(
            "actuator", (-l / 2.0, 0, max(hb / 2.0, 9.0)), (-1, 0, 0), (0, 0, 1)
        )
        self.add_interface(PlaneFace(name="actuator"), "actuator")
        self.paint(COLORS["anodized"])


@part(
    category="Optics/Stages",
    name="Stage platform (envelope)",
    standard="Translation stage platform envelope with the real taps",
)
class StagePlatformEnvelope(OpticsPart):
    """Moving platform as an envelope block with the real top taps (group
    ``top``). Origin at the platform's bottom centre.

    Args:
        kind: ``ball`` or ``dovetail``.
        system: ``metric`` or ``imperial`` taps.
    """

    def __init__(self, kind: OneOf[STAGE_KINDS] = "ball", system: System = "metric"):
        self._setup(
            standard=f"{STAGE_KINDS.get(kind, kind)}-style stage platform envelope",
            material="aluminium 6061",
            estimated=["outline"]
            + (
                ["tap pattern"]
                if kind == "dovetail"
                else ["tap pattern (count stated)"]
            ),
        )
        d = lookup(STAGES, kind, "kind", "StagePlatformEnvelope")
        if system not in SYSTEM_THREADS:
            raise OutOfRange(
                f"StagePlatformEnvelope: system {system!r}; choose metric or imperial"
            )
        w, l, hc = d["w"], d["l"], d["carriage_h"]
        loop = g.chamfered_rect(l, w, 1.0)
        g.extrude(self, loop, 0.0, hc)
        self.solid_volume = g.loop_area(loop) * hc
        self.kind, self.height = kind, hc
        small, large = SYSTEM_THREADS[system]
        thread = large if kind == "ball" else small
        depth = min(STAGE_TAP_DEPTH, hc - 2.0)
        for k, (x, y) in enumerate(stage_top_holes(kind)):
            self._tapped_hole(
                f"top_{k}",
                (x, y, hc),
                (0, 0, 1),
                thread,
                depth,
                group="top",
                x_axis=(1, 0, 0),
            )
        self._anchor("carriage", (0, 0, 0), (1, 0, 0), (0, 0, 1))
        self.add_interface(StageCarriage(kind=kind, travel=d["travel"]), "carriage")
        self.paint(COLORS["aluminium"])


@part(
    category="Optics/Stages",
    name="Stage actuator (envelope)",
    standard="Micrometer / adjuster screw envelope",
)
class StageActuatorEnvelope(OpticsPart):
    """Actuator keep-out: a micrometer-sized cylinder (barrel + thimble).

    Estimated: Ø9.5 mm barrel 25 mm long, Ø17 mm thimble 25 mm long.

    Args:
        travel: travel the actuator drives (mm).
    """

    def __init__(self, travel: Num(min=1, max=50, step=0.5) = 0.5 * IN):
        self._setup(
            standard="actuator envelope",
            material="steel",
            estimated=["barrel and thimble size"],
        )
        prof = [
            (0.0, 0.0),
            (4.75, 0.0),
            (4.75, 25.0),
            (8.5, 25.0),
            (8.5, 50.0 + float(travel)),
            (0.0, 50.0 + float(travel)),
        ]
        g.revolve(self, prof)
        self.solid_volume = g.revolved_polygon_volume(prof)
        self._anchor("mount", (0, 0, 0), (0, 0, -1), (1, 0, 0))
        self.add_interface(PlaneFace(name="actuator"), "mount")
        self.paint(COLORS["steel"])


@assembly(
    category="Optics/Stages",
    name="Translation stage",
    standard='Thorlabs MT1 (ball bearing, 1/2" travel, 1/4"-20 / M6 taps) / DT12 (dovetail, 1/2" travel, 8-32 / M4) compatible envelopes',
    configurations={
        "MT1/M-compatible": {"kind": "ball", "system": "metric"},
        "MT1-compatible": {"kind": "ball", "system": "imperial"},
        "DT12/M-compatible": {"kind": "dovetail", "system": "metric"},
    },
)
class TranslationStage(Assembly):
    """Single-axis stage: platform on base by a slider limited to the
    travel (``position`` from mid travel, mm), actuator envelope on the
    base end. Exposed: ``foot`` (base underside, planar on a table),
    ``top_<k>`` (platform taps) and ``carriage`` positions.

    Sources: https://www.thorlabs.com/newgrouppage9.cfm?objectgroup_id=1908
    (MT1: 1/2" travel, seven 1/4"-20 (M6) taps 0.25" deep);
    https://www.thorlabs.com/newgrouppage9.cfm?objectgroup_id=2952 (DT12:
    1/2" travel dovetail, 8-32 / M4 taps).

    Estimated: outlines and heights (envelopes), tap patterns.

    Args:
        kind: ``ball`` (MT1-style) or ``dovetail`` (DT12-style).
        system: ``metric`` or ``imperial`` taps.
        position: platform position from mid travel (mm).
    """

    def __init__(
        self,
        kind: OneOf[STAGE_KINDS] = "ball",
        system: System = "metric",
        position: Num(min=-6.35, max=6.35, step=0.1) = 0.0,
    ):
        d = lookup(STAGES, kind, "kind", "TranslationStage")
        half = d["travel"] / 2.0
        if abs(float(position)) > half + 1e-9:
            raise OutOfRange(
                f"TranslationStage: position {float(position):g} mm is outside +/- {half:g} mm travel"
            )
        self.kind, self.travel, self.position = kind, d["travel"], float(position)
        self.base = StageBaseEnvelope(kind, system)
        self.platform = StagePlatformEnvelope(kind, system)
        self.actuator = StageActuatorEnvelope(d["travel"])
        self.ground(self.base)
        self.connect(
            self.platform.interface("carriage"),
            self.base.interface("rail"),
            offset=self.position,
        )
        self.connect(self.actuator.interface("mount"), self.base.interface("actuator"))
        self.expose(self.base.interface("foot"), "foot")
        for k in range(len(stage_top_holes(kind))):
            self.expose(self.platform.interface(f"top_{k}"), f"top_{k}")


# --------------------------------------------------------------------------- #
# rotation platform (RP01-style)
# --------------------------------------------------------------------------- #

# Stated: Ø2" platform, 2.45" square base, 0.63" platform height.
# Estimated: base / platform split, chamfers, corner inset, tap depth, the
# platform tap pattern (centre large + four small on Ø1").
RP01 = {"base": 2.45 * IN, "platform_d": 2.0 * IN, "height": 0.63 * IN, "platform_t": 0.25 * IN, "inset": 0.30 * IN, "tap_depth": 4.0}  # fmt: skip


@part(
    category="Optics/Stages",
    name="Rotation platform base",
    standard="RP01-style rotation platform base: 2.45\" square, counterbored corner holes",
)
class RotationPlatformBase(OpticsPart):
    """Fixed base of a manual rotation platform: square block with four
    counterbored clearance holes for 1/4"-20 / M6 cap screws into the
    table, the bearing seat on top (``bearing``) and the table foot.

    Source: https://www.thorlabs.com/thorproduct.cfm?partnumber=RP01
    (2.45" square base, 0.63" platform height).

    Estimated: base height 0.38", corner inset 0.30", 1 mm chamfers.

    Args:
        system: ``imperial`` (1/4"-20) or ``metric`` (M6) screws.
    """

    def __init__(self, system: System = "imperial"):
        self._setup(standard="RP01-style base", material="aluminium 6061", estimated=["base height", "inset"])
        if system not in SYSTEM_THREADS:
            raise OutOfRange(f"RotationPlatformBase: system {system!r}; choose metric or imperial")
        b, hb = RP01["base"], RP01["height"] - RP01["platform_t"]
        self.system, self.size, self.height = system, b, hb
        loop = g.chamfered_rect(b, b, 1.0)
        g.extrude(self, loop, 0.0, hb)
        self.solid_volume = g.loop_area(loop) * hb
        large = SYSTEM_THREADS[system][1]
        through_d, cb_d, cb_depth = COUNTERBORE[large]
        a = b / 2.0 - RP01["inset"]
        self.corner_holes = [(a, a), (-a, a), (-a, -a), (a, -a)]
        g.circles(self, self.corner_holes, through_d / 2.0, -0.5, hb + 0.5, cut=True)
        g.circles(self, self.corner_holes, cb_d / 2.0, hb - cb_depth, hb + 0.5, cut=True)
        self.solid_volume -= 4 * (g.cyl(through_d / 2.0, hb - cb_depth) + g.cyl(cb_d / 2.0, cb_depth))
        for k, (x, y) in enumerate(self.corner_holes):
            self._anchor(f"hole_{k}", (x, y, hb - cb_depth), (0, 0, 1), (1, 0, 0))
            self.add_interface(ScrewHole(size=large, depth=hb - cb_depth), f"hole_{k}", group="holes")
        self._anchor("bearing", (0, 0, hb), (0, 0, 1), (1, 0, 0))
        self.add_interface(PivotHole(d=RP01["platform_d"]), "bearing")
        self._anchor("foot", (0, 0, 0), (0, 0, -1), (1, 0, 0))
        self.add_interface(TableFoot(), "foot")
        self.paint(COLORS["anodized"])


@part(
    category="Optics/Stages",
    name="Rotation platform top",
    standard="RP01-style Ø2\" rotating platform, 8-32 (M4) and 1/4\"-20 (M6) taps",
)
class RotationPlatformTop(OpticsPart):
    """Rotating Ø2" platform: chamfered disk with a 1/4"-20 (M6) tap at
    the centre and four 8-32 (M4) taps on a Ø1" circle (group ``top``).
    The 2 deg graduation is not drawn.

    Source: https://www.thorlabs.com/thorproduct.cfm?partnumber=RP01
    (Ø2" platform, 8-32 (M4) and 1/4"-20 (M6) platform taps).

    Estimated: platform thickness 0.25", tap pattern and depth.

    Args:
        system: ``imperial`` or ``metric`` taps.
    """

    def __init__(self, system: System = "imperial"):
        self._setup(standard="RP01-style platform", material="aluminium 6061", estimated=["thickness", "tap pattern"])
        if system not in SYSTEM_THREADS:
            raise OutOfRange(f"RotationPlatformTop: system {system!r}; choose metric or imperial")
        R, t, c = RP01["platform_d"] / 2.0, RP01["platform_t"], 0.5
        self.system, self.d, self.thickness = system, 2 * R, t
        prof = [(0.0, 0.0), (R, 0.0), (R, t - c), (R - c, t), (0.0, t)]
        g.revolve(self, prof)
        self.solid_volume = g.revolved_polygon_volume(prof)
        small, large = SYSTEM_THREADS[system]
        taps = [((0.0, 0.0), large)] + [
            ((0.5 * IN * math.cos(a), 0.5 * IN * math.sin(a)), small)
            for a in (0.0, math.pi / 2, math.pi, 1.5 * math.pi)
        ]
        for k, ((x, y), th) in enumerate(taps):
            self._tapped_hole(f"top_{k}", (x, y, t), (0, 0, 1), th, RP01["tap_depth"], group="top", x_axis=(1, 0, 0))
        self._anchor("pivot", (0, 0, 0), (0, 0, -1), (1, 0, 0))
        self.add_interface(PivotPin(d=2 * R), "pivot")
        self._anchor("optical_axis", (0, 0, t), (0, 0, 1), (1, 0, 0))
        self.paint(COLORS["aluminium"])


@assembly(
    category="Optics/Stages",
    name="Rotation platform",
    standard="Thorlabs RP01 / RP01/M compatible: Ø2\" manual rotation platform, 360 deg, 0.63\" platform height",
    configurations={
        "RP01-compatible": {"system": "imperial"},
        "RP01/M-compatible": {"system": "metric"},
        "RP01-compatible at 45 deg": {"system": "imperial", "angle": 45.0},
    },
)
class RotationPlatform(Assembly):
    """Manual rotation platform: the Ø2" platform turns on the base on a
    **revolute** joint (``angle``, degrees, 360 deg continuous). Exposed:
    ``foot`` (planar on a table), ``hole_<k>`` (base counterbores),
    ``top_<k>`` (platform taps). The locking setscrew and the scale are
    not drawn.

    Source: https://www.thorlabs.com/thorproduct.cfm?partnumber=RP01

    Args:
        system: ``imperial`` or ``metric``.
        angle: platform angle (degrees).
    """

    def __init__(
        self,
        system: System = "imperial",
        angle: Num(min=-360, max=360, step=1, unit="deg") = 0.0,
    ):
        self.base = RotationPlatformBase(system)
        self.platform = RotationPlatformTop(system)
        self.ground(self.base)
        self.connect(
            self.platform.interface("pivot"),
            self.base.interface("bearing"),
            angle=math.radians(float(angle)),
        )
        self.angle = float(angle)
        self.expose(self.base.interface("foot"), "foot")
        for k in range(4):
            self.expose(self.base.interface(f"hole_{k}"), f"hole_{k}")
        for k in range(5):
            self.expose(self.platform.interface(f"top_{k}"), f"top_{k}")
        self.height = RP01["height"]
