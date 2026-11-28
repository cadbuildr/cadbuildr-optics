"""Posts, studs, post holders, pedestal bases and clamping forks.

* :class:`OpticalPost` -- Ø12.7 mm (1/2") post, TR-series compatible:
  small-thread tap on top (8-32 / M4), large-thread tap at the base
  (1/4"-20 / M6), chamfered ends, side Ø3.2 mm tommy-bar hole, the metric
  identification groove.
* :class:`PillarPost` -- Ø25.4 mm (1") pillar post, RS-series compatible,
  large-thread taps both ends.
* :class:`SetscrewStud` -- double-ended setscrew (SS8E50D / SS4M12D /
  1/4"-20 and M6 table studs).
* :class:`PostHolder` / :class:`PedestalPostHolder` -- PH / PH-E
  compatible: real bore, relief cut (two-line contact), radial tapped hole
  for the spring-loaded thumbscrew (:class:`Thumbscrew`), bottom tap; the
  pedestal version has the Ø1.25" base flange and a through bore.
* :class:`PedestalBaseAdapter` (BE1-compatible) and :class:`ClampingFork`
  (CF038 / CF125 / CF175-compatible).
* :class:`PostAssembly` -- holder + thumbscrew + post + stud, the height a
  ``Slide`` (slider) joint limited to the clamping range.

``Post`` (post axis) mates ``PostBore`` (holder floor) as a slider;
every tapped hole is a ``TappedHole`` that ``SetscrewStud`` ends and stdlib
cap screws mate.
"""

from __future__ import annotations

import math
from typing import Literal, Optional

from cadbuildr.foundation import Assembly
from cadbuildr.foundation.interfaces import ScrewHead, ScrewHole
from cadbuildr.foundation.library import Num, OneOf, assembly, part

from . import _geom as g
from ._base import COLORS, OpticsPart, screw_thread
from .errors import OutOfRange, check_range, lookup
from .interfaces import ForkJaw, PedestalFlange, Post, PostBore, StudEnd, TableFoot
from .tables import (
    COUNTERBORE,
    FORK_T,
    FORK_W,
    FORKS,
    HOLDER_BORE,
    HOLDER_FLOOR,
    HOLDER_LENGTHS,
    HOLDER_OD,
    HOLDER_RELIEF_DEPTH,
    HOLDER_RELIEF_W,
    HOLDER_SCREW_FROM_TOP,
    IN,
    PEDESTAL_D,
    PEDESTAL_H,
    PILLAR_D,
    PILLAR_LENGTHS,
    POST_BOTTOM_TAP_DEPTH,
    POST_D,
    POST_END_CHAMFER,
    POST_LENGTH_RANGE,
    POST_LENGTHS,
    POST_SIDE_HOLE_D,
    POST_TOP_TAP_DEPTH,
    STUDS,
    SYSTEM_THREADS,
    THUMBSCREWS,
)

__all__ = [
    "ClampingFork",
    "OpticalPost",
    "PedestalBaseAdapter",
    "PedestalPostHolder",
    "PillarPost",
    "PostAssembly",
    "PostHolder",
    "SetscrewStud",
    "Thumbscrew",
    "cross_hole_volume",
    "hexagon",
]

System = Literal["metric", "imperial"]
ALL_POST_LENGTHS = {**POST_LENGTHS["metric"], **POST_LENGTHS["imperial"]}
ALL_HOLDER_LENGTHS = {**HOLDER_LENGTHS["metric"], **HOLDER_LENGTHS["imperial"]}


def hexagon(waf: float, cx: float = 0.0, cy: float = 0.0):
    """Hexagon loop with ``waf`` across flats (flats parallel to X)."""
    r = waf / math.sqrt(3.0)
    return [
        (cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a)))
        for a in range(0, 360, 60)
    ]


def hexagon_area(waf: float) -> float:
    return math.sqrt(3.0) / 2.0 * waf * waf


def _simpson(f, a: float, b: float, n: int = 2000) -> float:
    h = (b - a) / n
    s = f(a) + f(b)
    for i in range(1, n):
        s += (4 if i % 2 else 2) * f(a + i * h)
    return s * h / 3.0


def cross_hole_volume(
    a: float, R: float, r_in: float = 0.0, both_sides: bool = True
) -> float:
    """Volume a radial hole of radius ``a`` removes from a cylinder wall
    between radii ``r_in`` and ``R`` (axes intersecting at right angles);
    both walls when ``both_sides`` (a through cross hole)."""

    def f(y: float) -> float:
        w = 2.0 * math.sqrt(max(a * a - y * y, 0.0))
        outer = math.sqrt(max(R * R - y * y, 0.0))
        inner = math.sqrt(max(r_in * r_in - y * y, 0.0))
        return w * (outer - inner)

    v = _simpson(f, -a, a)
    return 2.0 * v if both_sides else v


def _chord_strip(r: float, half_w: float) -> float:
    """Area of a disk of radius ``r`` inside the strip |y| < ``half_w`` (one side of x = 0)."""
    h = min(half_w, r)
    return h * math.sqrt(r * r - h * h) + r * r * math.asin(h / r)


def _post_length(length, system: str, owner: str, table) -> float:
    if isinstance(length, str):
        return float(lookup(table, length, "length", owner))
    return float(length)


# --------------------------------------------------------------------------- #
# posts
# --------------------------------------------------------------------------- #


@part(
    category="Optics/Posts",
    name='Ø1/2" optical post',
    standard='Thorlabs TR-series compatible: Ø12.7 mm, 8-32 / M4 top tap, 1/4"-20 / M6 base tap',
    configurations={
        **{
            f"{k}-compatible": {"system": "metric", "length": v}
            for k, v in POST_LENGTHS["metric"].items()
        },
        **{
            f"{k}-compatible": {"system": "imperial", "length": v}
            for k, v in POST_LENGTHS["imperial"].items()
        },
    },
)
class OpticalPost(OpticsPart):
    """Precision-ground Ø1/2" (12.7 mm) stainless optical post.

    Source: https://www.thorlabs.com/newgrouppage9.cfm?objectgroup_id=1266
    (Ø12.7 mm 303 SS; 8-32 (M4) tap on top for the removable double-ended
    setscrew, 1/4"-20 (M6) tap at the base; side Ø1/8" (3.2 mm) through
    hole; metric posts carry a ring groove near the top; 20-150 mm /
    0.75"-6" lengths). The side hole is omitted under 25 mm, where it
    would cross the taps of this model.

    Estimated: tap depths (0.25" top, 0.38" base), 0.5 mm end chamfers,
    side-hole height (midway between the taps), groove size.

    Args:
        system: ``metric`` (M4 / M6) or ``imperial`` (8-32 / 1/4"-20).
        length: post length (mm), 19 .. 152.4.
    """

    def __init__(
        self, system: System = "metric", length: Num(min=19, max=152.4, step=1) = 50.0
    ):
        self._setup(
            standard="Thorlabs TR-series compatible",
            material="stainless 303",
            estimated=[
                "tap depths",
                "end chamfers",
                "side hole height",
                "metric groove",
            ],
        )
        if system not in SYSTEM_THREADS:
            raise OutOfRange(
                f"OpticalPost: system {system!r}; choose metric or imperial"
            )
        L = check_range(
            _post_length(length, system, "OpticalPost", ALL_POST_LENGTHS),
            *POST_LENGTH_RANGE,
            "length",
            "OpticalPost",
        )
        small, large = SYSTEM_THREADS[system]
        self.system, self.length, self.d = system, L, POST_D
        self.small_thread, self.large_thread = small, large
        self.compatible = _catalogue_name(POST_LENGTHS[system], L)
        r, c = POST_D / 2.0, POST_END_CHAMFER
        profile = [(0.0, 0.0), (r - c, 0.0), (r, c)]
        groove = None
        if system == "metric":
            # identification ring groove: 90 deg V, 0.4 mm deep, 3 mm below the top
            gz, gd = L - 3.0, 0.4
            profile += [(r, gz - gd), (r - gd, gz), (r, gz + gd)]
            groove = (gz, gd)
        profile += [(r, L - c), (r - c, L), (0.0, L)]
        g.revolve(self, profile)
        self.solid_volume = g.revolved_polygon_volume(profile)
        self.groove = groove
        top_d, bot_d = POST_TOP_TAP_DEPTH, POST_BOTTOM_TAP_DEPTH
        self._tapped_hole(
            "top_tap", (0, 0, L), (0, 0, 1), small, top_d, x_axis=(1, 0, 0)
        )
        self._tapped_hole(
            "bottom_tap", (0, 0, 0), (0, 0, -1), large, bot_d, x_axis=(1, 0, 0)
        )
        # side hole between the taps
        tb, tt = screw_thread(large), screw_thread(small)
        z_lo = bot_d + tb.tap_drill / 2 / math.tan(math.radians(59.0))
        z_hi = L - top_d - tt.tap_drill / 2 / math.tan(math.radians(59.0))
        self.side_hole_z = None
        a = POST_SIDE_HOLE_D / 2.0
        if L >= 25.0 and z_hi - z_lo > 2 * a + 0.5:
            zs = (z_lo + z_hi) / 2.0
            g.cylinder_along(self, (-r - 1, 0, zs), (1, 0, 0), a, 2 * r + 2, cut=True)
            self.solid_volume -= cross_hole_volume(a, r, 0.0, both_sides=True)
            self.side_hole_z = zs
        self._anchor("post_axis", (0, 0, 0), (0, 0, 1), (1, 0, 0))
        self.add_interface(Post(d=POST_D, length=L), "post_axis")
        self._anchor("optical_axis", (0, 0, L), (1, 0, 0), (0, 0, 1))
        self.paint(COLORS["stainless"])

    def describe(self) -> str:
        return f"Ø12.7 mm post, L = {self.length:g} mm, {self.small_thread} / {self.large_thread}"


def _catalogue_name(table, value: float) -> Optional[str]:
    for k, v in table.items():
        if abs(v - value) < 0.05:
            return k
    return None


@part(
    category="Optics/Posts",
    name='Ø1" pillar post',
    standard='Thorlabs RS-series compatible: Ø25.4 mm, 1/4"-20 / M6 taps both ends',
    configurations={
        **{
            f"{k}-compatible": {"system": "metric", "length": v}
            for k, v in PILLAR_LENGTHS["metric"].items()
        },
        **{
            f"{k}-compatible": {"system": "imperial", "length": v}
            for k, v in PILLAR_LENGTHS["imperial"].items()
        },
    },
)
class PillarPost(OpticsPart):
    """Ø1" (25.4 mm) stainless pillar post for rigid fixed-height mounting.

    Source: https://www.thorlabs.com/newgrouppage9.cfm?objectgroup_id=1266
    (Ø1" pillar posts are listed with the Ø1/2" posts).

    Estimated: tap depth 0.38" both ends, 0.8 mm end chamfers.

    Args:
        system: ``metric`` (M6) or ``imperial`` (1/4"-20).
        length: post length (mm), 12.7 .. 152.4.
    """

    def __init__(
        self, system: System = "metric", length: Num(min=12.7, max=152.4, step=1) = 50.0
    ):
        self._setup(
            standard="Thorlabs RS-series compatible",
            material="stainless 303",
            estimated=["tap depth", "end chamfers"],
        )
        if system not in SYSTEM_THREADS:
            raise OutOfRange(
                f"PillarPost: system {system!r}; choose metric or imperial"
            )
        L = check_range(length, 12.7, 152.4, "length", "PillarPost")
        large = SYSTEM_THREADS[system][1]
        self.system, self.length, self.d, self.thread = system, L, PILLAR_D, large
        self.compatible = _catalogue_name(PILLAR_LENGTHS[system], L)
        r, c = PILLAR_D / 2.0, 0.8
        profile = [(0.0, 0.0), (r - c, 0.0), (r, c), (r, L - c), (r - c, L), (0.0, L)]
        g.revolve(self, profile)
        self.solid_volume = g.revolved_polygon_volume(profile)
        depth = min(POST_BOTTOM_TAP_DEPTH, L / 2 - 2.0)
        self._tapped_hole(
            "top_tap", (0, 0, L), (0, 0, 1), large, depth, x_axis=(1, 0, 0)
        )
        self._tapped_hole(
            "bottom_tap", (0, 0, 0), (0, 0, -1), large, depth, x_axis=(1, 0, 0)
        )
        self._anchor("post_axis", (0, 0, 0), (0, 0, 1), (1, 0, 0))
        self.add_interface(Post(d=PILLAR_D, length=L), "post_axis")
        self.paint(COLORS["stainless"])

    def describe(self) -> str:
        return f"Ø25.4 mm pillar post, L = {self.length:g} mm, {self.thread}"


@part(
    category="Optics/Posts",
    name="Double-ended setscrew stud",
    standard='Thorlabs SS8E50D (8-32 x 0.50") / SS4M12D (M4 x 12) compatible; 1/4"-20 and M6 table studs',
    configurations={f"{k} stud": {"thread": k} for k in STUDS},
)
class SetscrewStud(OpticsPart):
    """Double-ended setscrew: joins a mount to a post top, or a post holder
    to a table hole. Built about its middle (origin), z from -L/2 to +L/2;
    hex sockets in both ends.

    Source: https://www.thorlabs.com/newgrouppage9.cfm?objectgroup_id=1266
    (SS8E50D double-ended 8-32 setscrew, 5/64" hex; SS4M12D M4, 2 mm hex).
    The thread is cosmetic: the stud is drawn at the major diameter.

    Estimated: socket depth (L/4, at most 2.5 mm), 0.3 mm end chamfers,
    1/4"-20 / M6 stud lengths and hexes.

    Args:
        thread: ``8-32``, ``M4``, ``1/4-20`` or ``M6``.
        length: overall length (mm); 0 = the catalogue length.
    """

    def __init__(
        self, thread: OneOf[STUDS] = "M4", length: Num(min=0, max=40, step=0.5) = 0.0
    ):
        self._setup(
            standard="double-ended setscrew stud",
            material="stainless 303",
            estimated=["socket depth", "end chamfer"],
        )
        data = lookup(STUDS, thread, "thread", "SetscrewStud")
        L = float(length) or data["length"]
        if L < 4.0:
            raise OutOfRange(f"SetscrewStud: length {L:g} mm is too short (>= 4 mm)")
        t = screw_thread(thread)
        self.thread, self.length = thread, L
        r, c = t.major / 2.0, 0.3
        h = L / 2.0
        profile = [
            (0.0, -h),
            (r - c, -h),
            (r, -h + c),
            (r, h - c),
            (r - c, h),
            (0.0, h),
        ]
        g.revolve(self, profile)
        self.solid_volume = g.revolved_polygon_volume(profile)
        sd = min(2.5, L / 4.0)
        waf = data["hex"]
        g.extrude(self, hexagon(waf), h - sd, h + 0.1, cut=True)
        g.extrude(self, hexagon(waf), -h - 0.1, -h + sd, cut=True)
        self.solid_volume -= 2 * hexagon_area(waf) * sd
        self._anchor("end_a", (0, 0, 0), (0, 0, -1), (1, 0, 0))
        self._anchor("end_b", (0, 0, 0), (0, 0, 1), (1, 0, 0))
        self.add_interface(StudEnd(thread=thread, length=h), "end_a")
        self.add_interface(StudEnd(thread=thread, length=h), "end_b")
        self.paint(COLORS["stainless"])

    def describe(self) -> str:
        return f"{self.thread} x {self.length:g} mm double-ended setscrew"


@part(
    category="Optics/Posts",
    name="Hex-locking thumbscrew",
    standard='Thorlabs TS25H (1/4"-20, 3/16" hex) / TS6H/M (M6, 5 mm hex) compatible',
    configurations={"1/4-20": {"thread": "1/4-20"}, "M6": {"thread": "M6"}},
)
class Thumbscrew(OpticsPart):
    """Post holder thumbscrew: knurled head with a hex socket, threaded
    shank (cosmetic, drawn at the major diameter). The spring plunger is
    internal and not modelled; the knurl is drawn as a plain cylinder.

    Source: https://www.thorlabs.com/half-inch-post-holders (3/16" / 5 mm
    hex, 28 in-lb max torque).

    Estimated: head diameter and height.

    Args:
        thread: ``1/4-20`` or ``M6``.
        shank: shank length under the head (mm).
    """

    def __init__(
        self,
        thread: OneOf[THUMBSCREWS] = "M6",
        shank: Num(min=3, max=30, step=0.5) = 7.0,
    ):
        self._setup(
            standard="hex-locking thumbscrew",
            material="aluminium 6061",
            estimated=["head size"],
        )
        data = lookup(THUMBSCREWS, thread, "thread", "Thumbscrew")
        shank = check_range(shank, 3, 30, "shank", "Thumbscrew")
        t = screw_thread(thread)
        self.thread, self.shank = thread, shank
        R, H, r, c = data["head_d"] / 2.0, data["head_h"], t.major / 2.0, 0.5
        # +Z is down the shank: the head is at z < 0
        profile = [
            (0.0, -H), (R - c, -H), (R, -H + c), (R, -c), (R - c, 0.0),
            (r, 0.0), (r, shank - 0.4), (r - 0.4, shank), (0.0, shank),
        ]  # fmt: skip
        g.revolve(self, profile)
        self.solid_volume = g.revolved_polygon_volume(profile)
        sd = min(0.6 * H, data["hex"] * 1.0)
        g.extrude(self, hexagon(data["hex"]), -H - 0.1, -H + sd, cut=True)
        self.solid_volume -= hexagon_area(data["hex"]) * sd
        self._anchor("head_seat", (0, 0, 0), (0, 0, 1), (1, 0, 0))
        self.add_interface(ScrewHead(size=thread, length=shank), "head_seat")
        self.paint(COLORS["anodized"])

    def describe(self) -> str:
        return f"{self.thread} thumbscrew, {self.shank:g} mm shank"


# --------------------------------------------------------------------------- #
# post holders
# --------------------------------------------------------------------------- #


class _HolderBody(OpticsPart):
    def _body(
        self, system: str, H: float, base_h: float, through: bool, owner: str
    ) -> None:
        large = SYSTEM_THREADS[system][1]
        self.system, self.height, self.thread = system, H, large
        R, rb, c = HOLDER_OD / 2.0, HOLDER_BORE / 2.0, 0.5
        floor = 0.0 if through else HOLDER_FLOOR
        self.floor = floor
        zb = base_h  # bottom of the cylindrical body (top of a pedestal flange)
        profile = []
        if base_h > 0:
            Rp = PEDESTAL_D / 2.0
            profile += [
                (rb, 0.0),
                (Rp - c, 0.0),
                (Rp, c),
                (Rp, base_h - c),
                (Rp - c, base_h),
                (R, base_h),
            ]
        else:
            profile += [(0.0, 0.0), (R - c, 0.0), (R, c)]
        profile += [(R, H - c), (R - c, H), (rb + c, H), (rb, H - c)]
        if through:
            profile += [(rb, 0.0)]
        else:
            profile += [(rb, floor), (0.0, floor)]
        g.revolve(self, profile)
        self.solid_volume = g.revolved_polygon_volume(profile)
        # relief cut (two-line contact) opposite the thumbscrew, floor to top
        hw, d = HOLDER_RELIEF_W / 2.0, HOLDER_RELIEF_DEPTH
        g.extrude(
            self,
            g.rect(rb + d, 2 * hw, -(rb + d) / 2.0, 0.0),
            max(floor, zb),
            H + 0.1,
            cut=True,
        )
        strip = (rb + d) * 2 * hw - _chord_strip(rb, hw)
        relief_len = H - max(floor, zb)
        self.solid_volume -= strip * relief_len - _relief_chamfer_overlap(rb, hw, c)
        self.relief = (2 * hw, d, relief_len)
        # radial thumbscrew tap through the wall at +X
        zs = H - HOLDER_SCREW_FROM_TOP
        t = screw_thread(large)
        a = t.tap_drill / 2.0
        g.cylinder_along(self, (R + 0.5, 0, zs), (-1, 0, 0), a, R - rb + 1.0, cut=True)
        self.solid_volume -= cross_hole_volume(a, R, rb, both_sides=False)
        self._anchor("thumbscrew", (R, 0, zs), (1, 0, 0), (0, 0, 1))
        from .interfaces import TappedHole

        self.add_interface(TappedHole(thread=large, depth=R - rb), "thumbscrew")
        self.screw_z = zs
        # bore: post bottom from the floor up to 1 mm below the thumbscrew thread
        hi = zs - a - 1.0 - floor
        self._anchor("bore", (0, 0, floor), (0, 0, 1), (1, 0, 0))
        self.add_interface(PostBore(d=POST_D, lo=0.0, hi=round(hi, 3)), "bore")
        self.clamp_range = (0.0, hi)
        self._anchor("optical_axis", (0, 0, H), (1, 0, 0), (0, 0, 1))


def _relief_chamfer_overlap(rb: float, hw: float, c: float) -> float:
    """Volume of the 45 deg bore-mouth chamfer (already removed by the
    lathe profile) that lies inside the relief strip (x < 0, |y| < hw), so
    the relief cut does not count it twice."""

    def area(t: float) -> float:  # t: depth below the top face
        rho = rb + (c - t)
        return _chord_strip(rho, hw) - _chord_strip(rb, hw)

    return _simpson(area, 0.0, c, 200)


@part(
    category="Optics/Posts",
    name='Ø1/2" post holder',
    standard='Thorlabs PH-series compatible: spring-loaded thumbscrew, relief cut, 1/4"-20 / M6 bottom tap',
    configurations={
        **{
            f"{k}-compatible": {"system": "metric", "height": v}
            for k, v in HOLDER_LENGTHS["metric"].items()
        },
        **{
            f"{k}-compatible": {"system": "imperial", "height": v}
            for k, v in HOLDER_LENGTHS["imperial"].items()
        },
    },
)
class PostHolder(_HolderBody):
    """Ø1/2" post holder: blind Ø12.8 mm bore with a wide relief cut
    opposite the thumbscrew (two-line contact), a radial tapped hole for
    the hex-locking thumbscrew and a tapped hole in the bottom.

    Source: https://www.thorlabs.com/half-inch-post-holders (relief cut,
    spring-loaded 3/16" / 5 mm hex thumbscrew, 1/4"-20 (M6) bottom tap;
    lengths 20-100 mm / 1"-6").

    Estimated: body Ø24.9 mm, bore Ø12.83 mm, floor 6.35 mm, thumbscrew
    7.6 mm below the top, relief cut 6.35 mm wide x 0.6 mm deep.

    Args:
        system: ``metric`` (M6) or ``imperial`` (1/4"-20).
        height: body height (mm), 20 .. 152.4.
    """

    def __init__(
        self, system: System = "metric", height: Num(min=20, max=152.4, step=1) = 50.0
    ):
        self._setup(
            standard="Thorlabs PH-series compatible",
            material="aluminium 6061",
            estimated=[
                "body Ø",
                "bore Ø",
                "floor",
                "thumbscrew height",
                "relief cut size",
            ],
        )
        if system not in SYSTEM_THREADS:
            raise OutOfRange(
                f"PostHolder: system {system!r}; choose metric or imperial"
            )
        H = check_range(height, 20, 152.4, "height", "PostHolder")
        self.compatible = _catalogue_name(HOLDER_LENGTHS[system], H)
        self._body(system, H, 0.0, False, "PostHolder")
        self._tapped_hole(
            "bottom_tap",
            (0, 0, 0),
            (0, 0, -1),
            self.thread,
            HOLDER_FLOOR,
            through=True,
            x_axis=(1, 0, 0),
        )
        self.paint(COLORS["anodized"])

    def describe(self) -> str:
        return f'Ø1/2" post holder, {self.height:g} mm, {self.thread}'


@part(
    category="Optics/Posts",
    name="Ø1/2\" pedestal post holder",
    standard="Thorlabs PH-E-series compatible: Ø1.25\" (31.8 mm) base for CF clamping forks, through bore",
    configurations={
        **{f"{k.replace('/M', 'E/M') if '/M' in k else k + 'E'}-compatible": {"system": s, "height": v}
           for s in ("metric", "imperial") for k, v in HOLDER_LENGTHS[s].items()},
    },  # fmt: skip
)
class PedestalPostHolder(_HolderBody):
    """Pedestal post holder: the post holder body on a Ø1.25" base flange
    that a clamping fork holds down; the bore runs through so the post can
    go down to the table (lowest beam height).

    Source: https://www.thorlabs.com/half-inch-post-holders (pedestal post
    holders: base for CF forks, through hole, overall length = nominal +
    0.19" / + 4.7 mm). The magnets in the base are not modelled.

    Estimated: as :class:`PostHolder`.

    Args:
        system: ``metric`` or ``imperial`` (thumbscrew thread).
        height: nominal length above the flange (mm), 20 .. 152.4.
    """

    def __init__(
        self, system: System = "metric", height: Num(min=20, max=152.4, step=1) = 50.0
    ):
        self._setup(
            standard="Thorlabs PH-E-series compatible",
            material="aluminium 6061",
            estimated=["body Ø", "bore Ø", "thumbscrew height", "relief cut size"],
        )
        if system not in SYSTEM_THREADS:
            raise OutOfRange(
                f"PedestalPostHolder: system {system!r}; choose metric or imperial"
            )
        H = check_range(height, 20, 152.4, "height", "PedestalPostHolder")
        flange = PEDESTAL_H if system == "imperial" else 4.7
        self.nominal = H
        self.flange_h = flange
        self._body(system, H + flange, flange, True, "PedestalPostHolder")
        self._anchor("flange", (0, 0, flange), (0, 0, 1), (1, 0, 0))
        self.add_interface(PedestalFlange(d=PEDESTAL_D), "flange")
        self._anchor("foot", (0, 0, 0), (0, 0, -1), (1, 0, 0))
        self.add_interface(TableFoot(d=PEDESTAL_D), "foot")
        self.paint(COLORS["anodized"])

    def describe(self) -> str:
        return f'Ø1/2" pedestal post holder, {self.nominal:g} mm + {self.flange_h:g} mm base'


@part(
    category="Optics/Posts",
    name="Studded pedestal base adapter",
    standard='Thorlabs BE1 / BE1/M compatible: Ø1.25" (31.8 mm), 1/4"-20 / M6 stud',
    configurations={
        "BE1-compatible": {"system": "imperial"},
        "BE1/M-compatible": {"system": "metric"},
    },
)
class PedestalBaseAdapter(OpticsPart):
    """Pedestal base adapter: a Ø1.25" disk with a threaded stud that goes
    into the bottom tap of a standard post holder, making it a pedestal for
    the clamping forks. 1/8" (3 mm) hex socket in the base.

    Source: https://www.thorlabs.com/half-inch-post-holders (BE1: Ø1.25"
    (31.8 mm) 303 SS, 1/4"-20 (M6) stud).

    Estimated: disk height 0.31", stud length 0.25", 0.5 mm chamfers.

    Args:
        system: ``metric`` (M6) or ``imperial`` (1/4"-20).
    """

    def __init__(self, system: System = "metric"):
        self._setup(
            standard="Thorlabs BE1 compatible",
            material="stainless 303",
            estimated=["disk height", "stud length"],
        )
        if system not in SYSTEM_THREADS:
            raise OutOfRange(
                f"PedestalBaseAdapter: system {system!r}; choose metric or imperial"
            )
        large = SYSTEM_THREADS[system][1]
        t = screw_thread(large)
        self.system, self.thread = system, large
        Rp, h, c = PEDESTAL_D / 2.0, 0.31 * IN, 0.5
        r, ls = t.major / 2.0, 0.25 * IN
        profile = [
            (0.0, 0.0),
            (Rp - c, 0.0),
            (Rp, c),
            (Rp, h - c),
            (Rp - c, h),
            (r, h),
            (r, h + ls - 0.4),
            (r - 0.4, h + ls),
            (0.0, h + ls),
        ]
        g.revolve(self, profile)
        self.solid_volume = g.revolved_polygon_volume(profile)
        hexd = 3.0 if system == "metric" else IN / 8
        g.extrude(self, hexagon(hexd), -0.1, 3.0, cut=True)
        self.solid_volume -= hexagon_area(hexd) * 3.0
        self.height = h
        self._anchor("stud", (0, 0, h), (0, 0, 1), (1, 0, 0))
        self.add_interface(StudEnd(thread=large, length=ls), "stud")
        self._anchor("flange", (0, 0, h), (0, 0, 1), (0, 1, 0))
        self.add_interface(PedestalFlange(d=PEDESTAL_D), "flange")
        self._anchor("foot", (0, 0, 0), (0, 0, -1), (1, 0, 0))
        self.add_interface(TableFoot(d=PEDESTAL_D), "foot")
        self.paint(COLORS["stainless"])


@part(
    category="Optics/Posts",
    name="Clamping fork",
    standard='Thorlabs CF038 / CF125 / CF175 compatible: 0.38" / 1.24" / 1.75" counterbored slot',
    configurations={f"{k}-compatible": {"model": k} for k in FORKS},
)
class ClampingFork(OpticsPart):
    """Clamping fork for Ø1.25" pedestal bases: a U-jaw around the holder
    body whose underside pocket bears on the pedestal flange, and a
    counterbored slot for a 1/4"-20 / M6 cap screw into the table. Origin
    at the pedestal axis on the table; the fork points along +X.

    Source: https://www.thorlabs.com/half-inch-post-holders (slot lengths
    0.38" / 1.24" / 1.75" (9.5 / 31.5 / 44.4 mm), 1/4"-20 (M6) screws).

    Estimated: fork width 1.30" (jaw radius 0.75"), thickness 0.38",
    counterbore depth, jaw clearance.

    Args:
        model: ``CF038``, ``CF125`` or ``CF175`` (slot length).
        system: thread of the clamping screw (``metric`` M6 / ``imperial`` 1/4"-20).
    """

    def __init__(self, model: OneOf[FORKS] = "CF125", system: System = "metric"):
        self._setup(
            standard="Thorlabs CF-series compatible",
            material="aluminium 6061",
            estimated=["fork width", "thickness", "counterbore depth", "jaw clearance"],
        )
        data = lookup(FORKS, model, "model", "ClampingFork")
        if system not in SYSTEM_THREADS:
            raise OutOfRange(
                f"ClampingFork: system {system!r}; choose metric or imperial"
            )
        large = SYSTEM_THREADS[system][1]
        through_d, cb_d, cb_depth = COUNTERBORE[large]
        self.model, self.system, self.thread = model, system, large
        T, W = FORK_T, FORK_W
        Rj = 0.75 * IN
        h = (HOLDER_OD + 0.4) / 2.0  # jaw opening around the holder body
        slot = data["slot"]
        x0 = Rj + 1.0  # slot starts past the jaw
        L = x0 + slot + (cb_d - through_d) / 2.0  # centre of the rounded end
        hw = W / 2.0
        sx = math.sqrt(Rj * Rj - h * h)
        xm = math.sqrt(Rj * Rj - hw * hw)  # where the jaw circle meets the arm sides
        k = Rj * math.sqrt(0.5)
        loop = [
            (-sx, -h),
            ("arc", (-k, -k), (xm, -hw)),
            (L, -hw),
            ("arc", (L + hw, 0.0), (L, hw)),
            (xm, hw),
            ("arc", (-k, k), (-sx, h)),
            (0.0, h),
            ("arc", (h, 0.0), (0.0, -h)),
        ]
        g.extrude(self, loop, 0.0, T)
        area = g.loop_area(loop)
        self.solid_volume = area * T
        # jaw pocket from below: clears the flange, the jaw bears on its top
        Rp = PEDESTAL_D / 2.0 + 0.25
        flange = PEDESTAL_H if system == "imperial" else 4.7
        g.extrude(self, g.disk(0.0, 0.0, Rp), -0.1, flange, cut=True)
        pocket = math.pi * Rp * Rp - math.pi * h * h / 2.0 - _chord_strip(Rp, h)
        self.solid_volume -= pocket * flange
        # counterbored slot
        ys = 0.0
        g.extrude(
            self,
            g.rounded_rect(
                slot, through_d, through_d / 2.0 - 1e-6, x0 + slot / 2.0, ys
            ),
            -0.1,
            T + 0.1,
            cut=True,
        )
        g.extrude(
            self,
            g.rounded_rect(
                slot + (cb_d - through_d), cb_d, cb_d / 2.0 - 1e-6, x0 + slot / 2.0, ys
            ),
            T - cb_depth,
            T + 0.1,
            cut=True,
        )
        stadium = lambda w, l: (l - w) * w + math.pi * w * w / 4.0  # noqa: E731
        self.solid_volume -= (
            stadium(through_d, slot) * (T - cb_depth)
            + stadium(cb_d, slot + cb_d - through_d) * cb_depth
        )
        self.slot = (x0, x0 + slot)
        self.flange_h = flange
        self._anchor("jaw", (0, 0, flange), (0, 0, -1), (1, 0, 0))
        self.add_interface(ForkJaw(d=PEDESTAL_D), "jaw")
        self._anchor("slot", (x0 + slot / 2.0, 0, T - cb_depth), (0, 0, 1), (1, 0, 0))
        self.add_interface(ScrewHole(size=large, depth=T - cb_depth), "slot")
        self.paint(COLORS["anodized"])

    def describe(self) -> str:
        return f"{self.model}-compatible clamping fork, {self.thread}"


# --------------------------------------------------------------------------- #
# post assembly
# --------------------------------------------------------------------------- #


@assembly(
    category="Optics/Posts",
    name="Post in holder",
    standard='TR post + PH holder + thumbscrew + stud (Thorlabs Ø1/2" post system compatible)',
    configurations={
        "TR50/M in PH50/M": {
            "system": "metric",
            "post": 50.0,
            "holder": 50.0,
            "height": 20.0,
        },
        "TR2 in PH2": {
            "system": "imperial",
            "post": 2 * IN,
            "holder": 2 * IN,
            "height": 0.75 * IN,
        },
    },
)
class PostAssembly(Assembly):
    """A Ø1/2" post in a post holder, locked by the thumbscrew, with the
    double-ended stud on top for a mount. The post height is a slider
    (``height`` = post bottom above the bore floor), limited to the range
    the thumbscrew clamps.

    Exposed interfaces: ``mount`` (the top stud end, for any mount's
    tapped hole), ``base`` (the holder's bottom tapped hole).

    Args:
        system: ``metric`` or ``imperial``.
        post: post length (mm).
        holder: holder height (mm).
        height: post bottom above the holder's bore floor (mm).
    """

    def __init__(
        self,
        system: System = "metric",
        post: Num(min=19, max=152.4, step=1) = 50.0,
        holder: Num(min=20, max=152.4, step=1) = 50.0,
        height: Num(min=0, max=150, step=0.5) = 20.0,
    ):
        self.holder = PostHolder(system, holder)
        self.post = OpticalPost(system, post)
        self.screw = Thumbscrew(
            SYSTEM_THREADS[system][1], shank=HOLDER_OD / 2 - HOLDER_BORE / 2 + 0.6
        )
        self.stud = SetscrewStud(SYSTEM_THREADS[system][0])
        lo, hi = self.holder.clamp_range
        if not (lo - 1e-9 <= float(height) <= hi + 1e-9):
            raise OutOfRange(
                f"PostAssembly: height {float(height):g} mm is outside the clamping range {lo:g} .. {hi:.1f} mm "
                f"of a {self.holder.height:g} mm holder"
            )
        if (
            float(height) + self.post.length
            < self.holder.screw_z - self.holder.floor + 3.0
        ):
            raise OutOfRange(
                "PostAssembly: the post does not reach the thumbscrew; use a longer post"
            )
        self.height = float(height)
        self.ground(self.holder)
        self.connect(
            self.post.interface("post_axis"),
            self.holder.interface("bore"),
            offset=self.height,
        )
        self.connect(
            self.screw.interface("head_seat"), self.holder.interface("thumbscrew")
        )
        self.connect(self.stud.interface("end_a"), self.post.interface("top_tap"))
        self.expose(self.stud.interface("end_b"), "mount")
        self.expose(self.holder.interface("bottom_tap"), "base")

    @property
    def top_height(self) -> float:
        """Post top above the holder's bottom face (mm)."""
        return self.holder.floor + self.height + self.post.length
