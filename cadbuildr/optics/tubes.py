"""Lens tubes, couplers and thread adapters (SM05 / SM1 / SM2).

Built along +Z. Threads are cosmetic: external threads are drawn at the
UNS-2A major diameter, internal threads bored at the 83.3 % minor
diameter (D - 1.0825 P); the helix is not modelled.

* :class:`LensTube` -- SMxLyy-compatible: internal thread from the top
  (female end) down ``depth`` to a lip, external male thread spigot at the
  bottom (shouldered).
* :class:`LensTubeCoupler` -- SMxT-compatible: external thread both ends
  (plain, screws in to any depth).
* :class:`ThreadAdapter` -- SM1A6-style: external large series, internal
  small series.
"""

from __future__ import annotations

from cadbuildr.foundation.library import Num, OneOf, part

from . import _geom as g
from ._base import COLORS, OpticsPart, sm_thread
from .errors import check_range, lookup
from .interfaces import OpticSeat, SMThread
from .tables import IN, LENS_MOUNTS, SM_OPTIC, TUBE_LENGTHS, TUBES

__all__ = ["LensTube", "LensTubeCoupler", "ThreadAdapter"]

LIP = (
    0.03 * IN
)  # floor of the female thread (overall = depth + 0.03" is stated for SM1L10)


@part(
    category="Optics/Lens tubes",
    name="Lens tube",
    standard="Thorlabs SM05Lxx / SM1Lxx / SM2Lxx compatible: internal SM thread, male SM spigot",
    configurations={
        **{
            f"SM1{k}-compatible": {"series": "SM1", "depth": v * IN}
            for k, v in TUBE_LENGTHS.items()
        },
        "SM05L10-compatible": {"series": "SM05", "depth": 1.0 * IN},
        "SM2L10-compatible": {"series": "SM2", "depth": 1.0 * IN},
    },
)
class LensTube(OpticsPart):
    """Lens tube: internal SM thread ``depth`` deep from the top, a lip
    with the clear aperture, and the external male thread spigot below
    (z from 0 to the spigot length). Optics sit on the lip and are held by
    retaining rings screwed in from the top.

    Source: https://www.thorlabs.com/item/SM1L10 (1.00" thread depth,
    1.03" overall body) and https://www.thorlabs.com/threading-specifications.

    Estimated: tube OD (1.20" for SM1), male spigot length 0.10".

    Args:
        series: ``SM05``, ``SM1`` or ``SM2``.
        depth: internal thread depth (mm), 5 .. 305.
    """

    def __init__(
        self,
        series: OneOf[TUBES] = "SM1",
        depth: Num(min=5, max=305, step=0.5) = 1.0 * IN,
    ):
        self._setup(
            standard="Thorlabs SM lens tube compatible",
            material="aluminium 6061",
            estimated=["tube OD", "spigot length"],
        )
        d = lookup(TUBES, series, "series", "LensTube")
        depth = check_range(depth, 5, 305, "depth", "LensTube")
        th = sm_thread(series)
        R, m = d["od"] / 2.0, d["male"]
        rm, re, ra = (
            th["minor_internal"] / 2.0,
            th["major_external"] / 2.0,
            LENS_MOUNTS[series]["aperture"] / 2.0,
        )
        top = m + LIP + depth
        self.series, self.depth, self.length = series, depth, top
        self.compatible = next(
            (
                f"{series}{k}"
                for k, v in TUBE_LENGTHS.items()
                if abs(v * IN - depth) < 0.05
            ),
            None,
        )
        c = 0.3
        prof = [
            (ra, 0.0), (re - c, 0.0), (re, c), (re, m), (R - c, m), (R, m + c), (R, top - c), (R - c, top),
            (rm + c, top), (rm, top - c), (rm, m + LIP), (ra, m + LIP),
        ]  # fmt: skip
        g.revolve(self, prof)
        self.solid_volume = g.revolved_polygon_volume(prof)
        self._thread(series, "female", depth, m + LIP)
        self._thread(series, "male", m, 0.0)
        self._anchor("female", (0, 0, top), (0, 0, 1), (1, 0, 0))
        self.add_interface(
            SMThread(series=series, gender="female", length=depth), "female"
        )
        self._anchor("male", (0, 0, m), (0, 0, -1), (1, 0, 0))
        self.add_interface(
            SMThread(series=series, gender="male", length=m, shouldered=True), "male"
        )
        self._anchor("seat", (0, 0, m + LIP), (0, 0, 1), (1, 0, 0))
        self.add_interface(OpticSeat(d=SM_OPTIC[series], max_thickness=depth), "seat")
        self._anchor("optical_axis", (0, 0, m + LIP), (0, 0, 1), (1, 0, 0))
        self.paint(COLORS["anodized"])

    def describe(self) -> str:
        return f"{self.series} lens tube, {self.depth:.1f} mm thread depth"


@part(
    category="Optics/Lens tubes",
    name="Lens tube coupler",
    standard="Thorlabs SM1T2-style coupler: external SM thread both ends",
    configurations={
        "SM1T2-style": {"series": "SM1", "length": 0.5 * IN},
        "SM05T2-style": {"series": "SM05", "length": 0.4 * IN},
    },
)
class LensTubeCoupler(OpticsPart):
    """Coupler joining two internally threaded tubes / mounts: an
    externally threaded sleeve with the clear aperture bore. Its two ends
    (``end_a`` / ``end_b``, origin at the middle) screw half into each
    side; the locking rings are not modelled.

    Estimated: length, bore.

    Args:
        series: ``SM05``, ``SM1`` or ``SM2``.
        length: sleeve length (mm).
    """

    def __init__(
        self,
        series: OneOf[TUBES] = "SM1",
        length: Num(min=4, max=50, step=0.5) = 0.5 * IN,
    ):
        self._setup(
            standard="SM coupler",
            material="aluminium 6061",
            estimated=["length", "bore"],
        )
        lookup(TUBES, series, "series", "LensTubeCoupler")
        L = check_range(length, 4, 50, "length", "LensTubeCoupler")
        th = sm_thread(series)
        re, ra, c = (
            th["major_external"] / 2.0,
            LENS_MOUNTS[series]["aperture"] / 2.0,
            0.3,
        )
        h = L / 2.0
        prof = [(ra, -h), (re - c, -h), (re, -h + c), (re, h - c), (re - c, h), (ra, h)]
        g.revolve(self, prof)
        self.solid_volume = g.revolved_polygon_volume(prof)
        self.series, self.length = series, L
        self._thread(series, "male", L, -h)
        self._anchor("end_a", (0, 0, 0), (0, 0, -1), (1, 0, 0))
        self.add_interface(
            SMThread(series=series, gender="male", length=h, shouldered=False), "end_a"
        )
        self._anchor("end_b", (0, 0, 0), (0, 0, 1), (1, 0, 0))
        self.add_interface(
            SMThread(series=series, gender="male", length=h, shouldered=False), "end_b"
        )
        self.paint(COLORS["anodized"])


ADAPTERS = {
    "SM1 to SM05": ("SM1", "SM05"),
    "SM2 to SM1": ("SM2", "SM1"),
    "SM2 to SM05": ("SM2", "SM05"),
}


@part(
    category="Optics/Lens tubes",
    name="Thread adapter",
    standard="Thorlabs SM1A6 / SM2A6-style adapter: external large SM thread, internal small SM thread",
    configurations={
        f"{k} (SM1A6-style)" if k == "SM1 to SM05" else k: {"kind": k} for k in ADAPTERS
    },
)
class ThreadAdapter(OpticsPart):
    """Thread adapter disk: external ``outer`` SM thread, internal
    ``inner`` SM thread through. Screws fully into an ``outer`` female
    like a retaining ring; ``female`` takes ``inner`` parts.

    Estimated: thickness 0.20".

    Args:
        kind: ``SM1 to SM05``, ``SM2 to SM1`` or ``SM2 to SM05``
            (external to internal series).
        thickness: disk thickness (mm).
    """

    def __init__(
        self,
        kind: OneOf[ADAPTERS] = "SM1 to SM05",
        thickness: Num(min=2, max=20, step=0.5) = 0.2 * IN,
    ):
        self._setup(
            standard="SM thread adapter",
            material="aluminium 6061",
            estimated=["thickness"],
        )
        outer, inner = lookup(ADAPTERS, kind, "kind", "ThreadAdapter")
        self.kind = kind
        to, ti = sm_thread(outer), sm_thread(inner)
        T = check_range(thickness, 2, 20, "thickness", "ThreadAdapter")
        re, rm, c = to["major_external"] / 2.0, ti["minor_internal"] / 2.0, 0.3
        prof = [(rm, 0.0), (re - c, 0.0), (re, c), (re, T - c), (re - c, T), (rm, T)]
        g.revolve(self, prof)
        self.solid_volume = g.revolved_polygon_volume(prof)
        self.outer, self.inner, self.thickness = outer, inner, T
        self._thread(outer, "male", T, 0.0)
        self._thread(inner, "female", T, 0.0)
        self._anchor("male", (0, 0, T), (0, 0, -1), (1, 0, 0))
        self.add_interface(
            SMThread(series=outer, gender="male", length=T, shouldered=False), "male"
        )
        self._anchor("female", (0, 0, T), (0, 0, 1), (0, 1, 0))
        self.add_interface(SMThread(series=inner, gender="female", length=T), "female")
        self.paint(COLORS["anodized"])
