"""Fibre adapters and collimators.

* :class:`FibreAdapterPlate` -- SM1FC / SM1FCA / SM1SMA-compatible (and the
  SM05 versions): an externally SM-threaded disk with the connector
  receptacle boss (FC: M8 x 0.75 with the 2.2 mm key slot; SMA:
  1/4"-36), the ferrule bore (tilted 4 deg on FC/APC plates, as the real
  part) and two blind spanner dimples. It screws into any SM1 / SM05
  internal thread (cage plate, lens tube, mount) like a retaining ring.
* :class:`FibreConnectorEnvelope` -- keep-out of an FC or SMA patch-cord
  connector (ferrule, coupling nut, boot) for clearance studies.
* :class:`FibreCollimator` -- F220-style fixed-focus collimation package:
  Ø11 mm housing (M11 x 0.5, cosmetic), connector receptacle at the back,
  fibre end at the focal distance behind the front lens.
* :class:`CollimatorAdapter` -- AD11F-style SM1-threaded disk with a
  Ø11 mm clamp bore and a radial locking setscrew tap; the collimator
  slides in it (``CollimatorBody`` <-> ``CollimatorBore`` slider).

Frames: built along +Z. A receptacle's ``fibre`` interface (``FibrePort``)
takes a ``FibrePlug`` of the same connector family only.
"""

from __future__ import annotations

import math
from typing import Literal

from cadbuildr.foundation.library import OneOf, part

from . import _geom as g
from ._base import COLORS, OpticsPart, screw_thread, sm_thread
from .errors import OutOfRange, lookup
from .interfaces import (
    CollimatorBody,
    CollimatorBore,
    FibrePlug,
    FibrePort,
    SMThread,
    TappedHole,
)
from .posts import _chord_strip, cross_hole_volume
from .tables import (
    COLLIMATORS,
    FIBRE_CONNECTORS,
    FIBRE_DIMPLE,
    FIBRE_DISK_T,
    FIBRE_KEY_DEPTH,
    IN,
    SYSTEM_THREADS,
)

__all__ = [
    "CollimatorAdapter",
    "FibreAdapterPlate",
    "FibreCollimator",
    "FibreConnectorEnvelope",
]

System = Literal["metric", "imperial"]
FERRULE_CLEAR = 0.02  # radial clearance of the ferrule bore, Estimated
KEY_X0 = 2.6  # key slot inner edge from the axis (FC), Estimated
SHORT = {"FC/PC": "FC", "FC/APC": "FCA", "SMA": "SMA"}


def _connector_thread(c: dict, length: float, z0: float, **extra):
    return dict(
        series=c["thread"],
        gender="male",
        major=c["major"],
        pitch=c["pitch"],
        length=float(length),
        z0=float(z0),
        cosmetic=True,
        **extra,
    )


@part(
    category="Optics/Fibre",
    name="Fibre adapter plate",
    standard="Thorlabs SM1FC / SM1FCA / SM1SMA (SM05FC / SM05FCA / SM05SMA) compatible: external SM thread, FC (M8 x 0.75, IEC 61754-13) or SMA (1/4\"-36, IEC 61754-22) receptacle",
    configurations={
        f"{s}{SHORT[c]}-compatible": {"series": s, "connector": c}
        for s in FIBRE_DISK_T
        for c in FIBRE_CONNECTORS
    },
)
class FibreAdapterPlate(OpticsPart):
    """SM-threaded fibre adapter plate: a disk with the external SM1 /
    SM05 thread (cosmetic, at the UNS-2A major diameter), the connector
    receptacle boss on the front face and the ferrule bore through, with
    the ferrule end flush with the rear face (as a bulkhead adapter). FC
    receptacles carry the 2.2 mm key slot; on FC/APC plates the bore is
    tilted 4 deg (the stated mechanical angle; with the 4 deg refraction
    at the fibre end the beam leaves along the plate normal, -Z here).
    Two blind spanner dimples on the front (they do not go through, so
    the plate stays light-tight in a lens tube).

    Sources: https://www.thorlabs.com/terminated-fiber-adapters and
    https://www.thorlabs.com/thorproduct.cfm?partnumber=SM1FCA (external SM
    thread, 4 deg FC/APC mechanical angle, wide 2.2 mm key, blind dimples;
    disk thickness FC 2.5 mm, SMA 3.2 mm, Ø1/2" FC/APC 1.5 mm); FC: IEC
    61754-13 (M8 x 0.75, Ø2.5 mm ferrule); SMA: IEC 61754-22 (1/4"-36,
    Ø3.175 mm ferrule).

    Estimated: receptacle boss height (ferrule reach minus the disk),
    key slot depth 2 mm, dimple Ø1 x 0.8 mm, ferrule clearance.

    Args:
        series: ``SM1`` or ``SM05`` external thread.
        connector: ``FC/PC``, ``FC/APC`` or ``SMA``.
    """

    def __init__(
        self,
        series: OneOf[FIBRE_DISK_T] = "SM1",
        connector: OneOf[FIBRE_CONNECTORS] = "FC/PC",
    ):
        self._setup(
            standard="Thorlabs SM fibre adapter compatible",
            material="aluminium 6061",
            estimated=["boss height", "key slot depth", "dimples", "ferrule clearance"],
        )
        disks = lookup(FIBRE_DISK_T, series, "series", "FibreAdapterPlate")
        c = lookup(FIBRE_CONNECTORS, connector, "connector", "FibreAdapterPlate")
        th = sm_thread(series)
        t = disks[connector]
        ro, cr = th["major_external"] / 2.0, 0.2
        rb = c["major"] / 2.0
        H = c["reach"]  # the ferrule end lands on the rear face (z = 0)
        theta = math.radians(c["angle"])
        self.series, self.connector, self.thickness, self.height = (
            series,
            connector,
            t,
            H,
        )
        self.angle = c["angle"]
        self.compatible = f"{series}{SHORT[connector]}"
        prof = [
            (0.0, 0.0), (ro - cr, 0.0), (ro, cr), (ro, t - cr), (ro - cr, t),
            (rb, t), (rb, H), (0.0, H),
        ]  # fmt: skip
        g.revolve(self, prof)
        self.solid_volume = g.revolved_polygon_volume(prof)
        # ferrule bore along u, through the boss-top centre
        u = (0.0, math.sin(theta), math.cos(theta))
        rf = c["ferrule"] / 2.0 + FERRULE_CLEAR
        span = H / math.cos(theta)
        base = g.sub((0.0, 0.0, H), g.scale(u, span + 1.0))
        g.cylinder_along(self, base, u, rf, span + 2.0, cut=True)
        # a tilted cylinder between two parallel faces: pi r^2 H / cos(theta)
        self.solid_volume -= g.cyl(rf, H) / math.cos(theta)
        if c["key_w"]:
            w, kd = c["key_w"], FIBRE_KEY_DEPTH
            loop = g.rect(rb + 0.5 - KEY_X0, w, (KEY_X0 + rb + 0.5) / 2.0, 0.0)
            g.extrude(self, loop, H - kd, H + 0.5, cut=True)
            self.solid_volume -= kd * (_chord_strip(rb, w / 2.0) - KEY_X0 * w)
            self.key_width = w
        rd = (rb + ro - cr) / 2.0
        dd, dh = FIBRE_DIMPLE
        g.circles(self, [(0.0, rd), (0.0, -rd)], dd / 2.0, t - dh, t + 0.5, cut=True)
        self.solid_volume -= 2 * g.cyl(dd / 2.0, dh)
        self._thread(series, "male", t, 0.0)
        self.threads.append(_connector_thread(c, H - t, t, role="receptacle"))
        self._anchor("thread", (0, 0, t), (0, 0, -1), (1, 0, 0))
        self.add_interface(
            SMThread(series=series, gender="male", length=t, shouldered=False),
            "thread",
        )
        self._anchor("fibre", (0, 0, H), u, (1, 0, 0))
        self.add_interface(
            FibrePort(connector=connector, angle=c["angle"]), "fibre"
        )
        # the fibre end (on the rear face) and the free-space beam (-Z)
        self.fibre_end = (0.0, -H * math.tan(theta), 0.0)
        self._anchor("optical_axis", self.fibre_end, (0, 0, -1), (1, 0, 0))
        self.paint(COLORS["anodized"])

    def describe(self) -> str:
        return f"{self.series} {self.connector} fibre adapter plate"


@part(
    category="Optics/Fibre",
    name="Fibre connector (envelope)",
    standard="FC (IEC 61754-13) / SMA 905 (IEC 61754-22) patch-cord connector keep-out",
    configurations={f"{c} connector": {"connector": c} for c in FIBRE_CONNECTORS},
)
class FibreConnectorEnvelope(OpticsPart):
    """Keep-out of a patch-cord connector in its receptacle: ferrule
    (``reach`` below the reference face), coupling nut over the
    receptacle thread and the strain-relief boot. Origin on the reference
    face (where the nut stops on the receptacle), +Z back along the cable.

    Estimated: nut Ø and length, boot Ø 5 mm x 30 mm, ferrule reach.

    Args:
        connector: ``FC/PC``, ``FC/APC`` or ``SMA``.
    """

    def __init__(self, connector: OneOf[FIBRE_CONNECTORS] = "FC/PC"):
        self._setup(
            standard=f"{connector} connector envelope",
            material="steel",
            estimated=["nut", "boot", "ferrule reach"],
        )
        c = lookup(FIBRE_CONNECTORS, connector, "connector", "FibreConnectorEnvelope")
        rf = c["ferrule"] / 2.0
        ri = c["major"] / 2.0 + 0.4  # clears the receptacle, also when tilted
        rn, e, hn = ri + 0.8, 4.0, 6.0
        rboot, lboot = 2.5, 30.0
        self.connector, self.reach = connector, c["reach"]
        prof = [
            (0.0, -c["reach"]), (rf, -c["reach"]), (rf, 0.0), (ri, 0.0), (ri, -e),
            (rn, -e), (rn, hn), (rboot, hn), (rboot, hn + lboot), (0.0, hn + lboot),
        ]  # fmt: skip
        g.revolve(self, prof)
        self.solid_volume = g.revolved_polygon_volume(prof)
        self._anchor("plug", (0, 0, 0), (0, 0, 1), (1, 0, 0))
        self.add_interface(FibrePlug(connector=connector), "plug")
        self._anchor("ferrule_end", (0, 0, -c["reach"]), (0, 0, -1), (1, 0, 0))
        self.paint(COLORS["envelope"])

    def describe(self) -> str:
        return f"{self.connector} connector envelope"


@part(
    category="Optics/Fibre",
    name="Fibre collimator",
    standard="Thorlabs F220FC / F220APC / F220SMA-style fixed-focus collimator: Ø11 mm housing, M11 x 0.5, f = 11.29 mm",
    configurations={f"{k}-compatible": {"model": k} for k in COLLIMATORS},
)
class FibreCollimator(OpticsPart):
    """Fixed-focus collimation package: Ø11 mm barrel (M11 x 0.5 external
    thread at the back, cosmetic), connector receptacle at the back face,
    ferrule bore to the fibre end, cavity and front aperture. The fibre end
    sits one focal length behind the (not drawn) aspheric lens.

    Built along +Z: barrel from z = 0 (back face) to the front; the
    receptacle boss behind it. Beam leaves along +Z (``optical_axis`` on
    the front face).

    Source: https://www.thorlabs.com/fixed-focus-collimation-packages-fcpc-connectors
    (F220FC-1550: Ø11 mm housing, M11 x 0.5, f = 11.29 mm, NA 0.24).

    Estimated: barrel length 18.2 mm (the F220SMA drawing value, used for
    all three), boss height 5 mm, clear aperture Ø5.5 mm, cavity, M11
    thread length 6 mm; the APC and SMA packages are taken with the same
    optic; the APC ferrule is drawn on the axis.

    Args:
        model: ``F220FC-1550``, ``F220APC-1550`` or ``F220SMA-1550``.
    """

    def __init__(self, model: OneOf[COLLIMATORS] = "F220FC-1550"):
        self._setup(
            standard="F220-style collimator",
            material="aluminium 6061",
            estimated=["length", "boss height", "clear aperture", "cavity"],
        )
        m = lookup(COLLIMATORS, model, "model", "FibreCollimator")
        c = FIBRE_CONNECTORS[m["connector"]]
        R, L, boss = m["d"] / 2.0, m["length"], 5.0
        rb = c["major"] / 2.0
        rf = c["ferrule"] / 2.0 + FERRULE_CLEAR
        z_tip = -boss + c["reach"]
        lens_z = z_tip + m["f"]
        if lens_z > L - 1.0:
            raise OutOfRange(f"FibreCollimator: focal length {m['f']} mm does not fit the housing")
        ra, rc, cr = m["ca"] / 2.0, 3.5, 0.3
        self.model, self.connector, self.d, self.length = model, m["connector"], m["d"], L
        self.focal_length, self.fibre_tip_z, self.lens_z = m["f"], z_tip, lens_z
        self.compatible = model
        prof = [
            (rf, -boss), (rb, -boss), (rb, 0.0), (R - cr, 0.0), (R, cr), (R, L - cr),
            (R - cr, L), (ra, L), (ra, L - 1.5), (rc, L - 1.5), (rc, z_tip), (rf, z_tip),
        ]  # fmt: skip
        g.revolve(self, prof)
        self.solid_volume = g.revolved_polygon_volume(prof)
        self.threads.append(
            dict(series=m["thread"], gender="male", major=m["d"], pitch=0.5,
                 length=6.0, z0=0.0, cosmetic=True)
        )  # fmt: skip
        self.threads.append(_connector_thread(c, boss, -boss, role="receptacle"))
        self._anchor("barrel", (0, 0, L), (0, 0, 1), (1, 0, 0))
        self.add_interface(CollimatorBody(d=m["d"], length=L), "barrel")
        self._anchor("fibre", (0, 0, -boss), (0, 0, -1), (1, 0, 0))
        self.add_interface(FibrePort(connector=m["connector"], angle=c["angle"]), "fibre")
        self._anchor("optical_axis", (0, 0, L), (0, 0, 1), (1, 0, 0))
        self._anchor("fibre_end", (0, 0, z_tip), (0, 0, 1), (1, 0, 0))
        self.paint(COLORS["stainless"])

    def describe(self) -> str:
        return f"{self.model}-style collimator, f = {self.focal_length:g} mm"


@part(
    category="Optics/Fibre",
    name="Collimator adapter",
    standard="Thorlabs AD11F compatible: external SM1 thread, Ø11.0 mm bore",
    configurations={
        "AD11F-compatible": {"system": "imperial"},
        "AD11F (metric setscrew)": {"system": "metric"},
    },
)
class CollimatorAdapter(OpticsPart):
    """SM1-threaded disk with a plain Ø11 mm bore for a collimator
    housing and a radial locking setscrew tap. Screws into any SM1
    internal thread like a retaining ring; the collimator slides in the
    bore (``bore`` slider).

    Source: https://www.thorlabs.com/thorproduct.cfm?partnumber=AD11F
    (external SM1 thread, Ø11.0 mm (0.43") bore).

    Estimated: thickness 0.30", setscrew 4-40 / M3, bore clearance 0.02 mm.

    Args:
        system: setscrew ``imperial`` (4-40) or ``metric`` (M3).
    """

    def __init__(self, system: System = "imperial"):
        self._setup(
            standard="Thorlabs AD11F compatible",
            material="aluminium 6061",
            estimated=["thickness", "setscrew", "bore clearance"],
        )
        if system not in SYSTEM_THREADS:
            raise OutOfRange(f"CollimatorAdapter: system {system!r}; choose metric or imperial")
        d = 11.0
        th = sm_thread("SM1")
        t, ro, cr = 0.30 * IN, th["major_external"] / 2.0, 0.2
        ri = d / 2.0 + FERRULE_CLEAR
        self.d, self.thickness, self.system = d, t, system
        self.compatible = "AD11F"
        prof = [(ri, 0.0), (ro - cr, 0.0), (ro, cr), (ro, t - cr), (ro - cr, t), (ri, t)]
        g.revolve(self, prof)
        self.solid_volume = g.revolved_polygon_volume(prof)
        lock = "4-40" if system == "imperial" else "M3"
        a = screw_thread(lock).tap_drill / 2.0
        g.cylinder_along(
            self, (ro + 0.5, 0.0, t / 2.0), (-1, 0, 0), a, ro - ri + 1.0, cut=True
        )
        self.solid_volume -= cross_hole_volume(a, ro, ri, both_sides=False)
        self._anchor("lock", (ro, 0, t / 2.0), (1, 0, 0), (0, 0, 1))
        self.add_interface(TappedHole(thread=lock, depth=ro - ri), "lock")
        self._thread("SM1", "male", t, 0.0)
        self._anchor("thread", (0, 0, t), (0, 0, -1), (1, 0, 0))
        self.add_interface(
            SMThread(series="SM1", gender="male", length=t, shouldered=False), "thread"
        )
        self._anchor("bore", (0, 0, t), (0, 0, 1), (1, 0, 0))
        self.add_interface(CollimatorBore(d=d, depth=t), "bore")
        self.paint(COLORS["anodized"])

    def describe(self) -> str:
        return "SM1 adapter for Ø11 mm collimators"
