"""Right-angle brackets and mounting base plates.

* :class:`RightAngleBracket` -- AP90-style right-angle plate: an L of two
  1/2" legs. The vertical face carries seven 1/4"-20 (M6) taps, four
  clearance slots and two counterbored holes; the base carries two 1.30"
  (34 mm) clearance slots and two counterbored holes.
* :class:`BasePlate` -- BA1 / BA2-style mounting base (1" x 3" / 2" x 3" x
  3/8"): through clearance slots for table screws, 1/4"-20 (M6) taps for
  post holders on the centre line, and the bottom relief cut.

Frame: the bottom face is z = 0 (``foot``: planar on a table); X along
the length; the bracket's vertical face is the y = 0 plane (+Y into the
base, components mount on the -Y side).
"""

from __future__ import annotations

import math
from typing import Literal

from cadbuildr.foundation.interfaces import PlaneFace, ScrewHole
from cadbuildr.foundation.library import OneOf, part

from . import _geom as g
from ._base import COLORS, OpticsPart
from .errors import OutOfRange, lookup
from .interfaces import TableFoot
from .tables import COUNTERBORE, IN, SYSTEM_THREADS

__all__ = ["BasePlate", "RightAngleBracket", "stadium_area"]

System = Literal["metric", "imperial"]
TAP_DEPTH = 0.25 * IN  # blind taps in the base plates, Estimated


def stadium_area(w: float, length: float) -> float:
    """Area of a slot ``w`` wide and ``length`` long overall (round ends)."""
    return (length - w) * w + math.pi * w * w / 4.0


def _slot(part, cx, cy, length, w, plate_t, along_x=True, **plane):
    """Cut a round-ended through slot (overall ``length``) centred on
    (cx, cy) in a plate from z = 0 to ``plate_t``; returns the removed volume."""
    lw = (length, w) if along_x else (w, length)
    loop = g.rounded_rect(*lw, w / 2.0 - 1e-6, cx, cy)
    g.extrude(part, loop, -0.5, plate_t + 0.5, cut=True, **plane)
    return stadium_area(w, length) * plate_t


def _counterbore(part, cx, cy, thread, z_top, plate_t, **plane):
    """Counterbored clearance hole from the top face at ``z_top``; returns
    the removed volume (inside a plate ``plate_t`` thick)."""
    through_d, cb_d, cb_depth = COUNTERBORE[thread]
    g.circles(part, [(cx, cy)], through_d / 2.0, z_top - plate_t - 0.5, z_top + 0.5, cut=True, **plane)
    g.circles(part, [(cx, cy)], cb_d / 2.0, z_top - cb_depth, z_top + 0.5, cut=True, **plane)
    return g.cyl(through_d / 2.0, plate_t - cb_depth) + g.cyl(cb_d / 2.0, cb_depth)


# --------------------------------------------------------------------------- #
# right-angle bracket
# --------------------------------------------------------------------------- #

# Estimated outline (in): width (X), base depth (Y), height (Z), legs.
AP90 = {"w": 3.0, "d": 2.5, "h": 3.0, "t": 0.5}


@part(
    category="Optics/Brackets",
    name="Right-angle bracket",
    standard="Thorlabs AP90 / AP90/M compatible: seven 1/4\"-20 (M6) taps, four slots and two counterbores on the face, two 1.30\" slots and two counterbores on the base",
    configurations={
        "AP90-compatible": {"system": "imperial"},
        "AP90/M-compatible": {"system": "metric"},
    },
)
class RightAngleBracket(OpticsPart):
    """Right-angle mounting plate: an L of two 1/2" legs. The vertical
    leg (y from 0 to t) carries a 1/4"-20 (M6) tapped pattern (centre, four
    on a 1" square and two above / below the centre), four vertical
    clearance slots at the sides and two counterbored clearance holes; the
    base carries two 1.30" (34 mm) clearance slots and two counterbored
    holes for a table, stage or breadboard.

    Source: https://www.thorlabs.com/thorproduct.cfm?partnumber=AP90 (four
    1/4"-20 (M6) clearance slots, seven 1/4"-20 (M6) taps and two
    counterbores on one face; two 1.30" (34 mm) long clearance slots and
    two counterbores on the other).

    Estimated: outline 3.0" x 2.5" x 3.0", 0.5" legs, hole positions,
    face slot length, counterbores (DIN 974 / ASME B18.3 sizes from
    ``tables.COUNTERBORE``).

    Args:
        system: ``imperial`` (1/4"-20) or ``metric`` (M6).
    """

    def __init__(self, system: System = "imperial"):
        self._setup(
            standard="Thorlabs AP90 compatible",
            material="aluminium 6061",
            estimated=["outline", "hole positions", "face slot length"],
        )
        if system not in SYSTEM_THREADS:
            raise OutOfRange(f"RightAngleBracket: system {system!r}; choose metric or imperial")
        large = SYSTEM_THREADS[system][1]
        W, D, H, t = (AP90[k] * IN for k in ("w", "d", "h", "t"))
        self.system, self.thread = system, large
        self.width, self.depth, self.height, self.thickness = W, D, H, t
        self.compatible = "AP90" if system == "imperial" else "AP90/M"
        # L section in the YZ plane, extruded along X (u = Y, v = Z: normal +X)
        loop = [(0.0, 0.0), (D, 0.0), (D, t), (t, t), (t, H), (0.0, H)]
        g.extrude(self, loop, -W / 2.0, W / 2.0, u=(0, 1, 0), v=(0, 0, 1))
        self.solid_volume = W * (D * t + t * (H - t))
        clear = COUNTERBORE[large][0]
        cb = COUNTERBORE[large][2]
        # vertical leg features, sketched on y = 0 with u = Z, v = X (normal
        # +Y, so the sketch z runs through the leg from 0 to t)
        face = dict(origin=(0, 0, 0), u=(0, 0, 1), v=(1, 0, 0))
        zc = (t + H) / 2.0
        a = 0.5 * IN
        taps = [
            (0.0, zc), (a, zc + a), (-a, zc + a), (a, zc - a), (-a, zc - a),
            (0.0, zc + 2 * a), (0.0, zc - 2 * a),
        ]  # fmt: skip
        self.face_taps = taps
        for k, (x, z) in enumerate(taps):
            self._tapped_hole(
                f"face_{k}", (x, 0.0, z), (0, -1, 0), large, t, through=True,
                group="face", x_axis=(1, 0, 0),
            )  # fmt: skip
        xs, sl = 1.25 * IN, 0.57 * IN
        for k, (sx, z) in enumerate(
            [(xs, zc - 0.65 * IN), (-xs, zc - 0.65 * IN), (xs, zc + 0.65 * IN), (-xs, zc + 0.65 * IN)]
        ):
            self.solid_volume -= _slot(self, z, sx, sl, clear, t, along_x=True, **face)
            self._anchor(f"face_slot_{k}", (sx, t, z), (0, 1, 0), (1, 0, 0))
            self.add_interface(ScrewHole(size=large, depth=t), f"face_slot_{k}", group="face_slots")
        # face counterbores: screw heads on the inside (+Y) face
        for k, x in enumerate((xs, -xs)):
            self.solid_volume -= _counterbore(self, zc, x, large, t, t, **face)
            self._anchor(f"face_cb_{k}", (x, t - cb, zc), (0, 1, 0), (1, 0, 0))
            self.add_interface(ScrewHole(size=large, depth=t - cb), f"face_cb_{k}", group="face_cb")
        # base: two 1.30" slots along Y and two counterbores
        ys = (t + D) / 2.0 + 0.05 * IN
        for k, x in enumerate((1.0 * IN, -1.0 * IN)):
            self.solid_volume -= _slot(self, x, ys, 1.30 * IN, clear, t, along_x=False)
            self._anchor(f"base_slot_{k}", (x, ys, t), (0, 0, 1), (1, 0, 0))
            self.add_interface(ScrewHole(size=large, depth=t), f"base_slot_{k}", group="base_slots")
        for k, y in enumerate((t + 0.55 * IN, D - 0.45 * IN)):
            self.solid_volume -= _counterbore(self, 0.0, y, large, t, t)
            self._anchor(f"base_cb_{k}", (0, y, t - cb), (0, 0, 1), (1, 0, 0))
            self.add_interface(ScrewHole(size=large, depth=t - cb), f"base_cb_{k}", group="base_cb")
        self._anchor("foot", (0, D / 2.0, 0), (0, 0, -1), (1, 0, 0))
        self.add_interface(TableFoot(), "foot")
        self._anchor("face", (0, 0, zc), (0, -1, 0), (1, 0, 0))
        self.add_interface(PlaneFace(name="bracket_face"), "face")
        self.paint(COLORS["anodized"])

    def describe(self) -> str:
        return f"right-angle bracket, {self.thread}"


# --------------------------------------------------------------------------- #
# base plates
# --------------------------------------------------------------------------- #

# BA1 / BA2 (stated outline, in): width (Y), length (X), thickness.
# Estimated: slot layout, tap positions, relief cut 0.40" / 0.60" x 0.03".
BASE_PLATES = {
    "BA1": {"w": 1.0, "l": 3.0, "t": 0.375, "relief": ("y", 0.40)},
    "BA2": {"w": 2.0, "l": 3.0, "t": 0.375, "relief": ("x", 0.60)},
}
RELIEF_DEPTH = 0.03 * IN


@part(
    category="Optics/Brackets",
    name="Base plate",
    standard="Thorlabs BA1 (1\" x 3\" x 3/8\") / BA2 (2\" x 3\" x 3/8\") compatible mounting base",
    configurations={
        "BA1-compatible": {"model": "BA1", "system": "imperial"},
        "BA1/M-compatible": {"model": "BA1", "system": "metric"},
        "BA2-compatible": {"model": "BA2", "system": "imperial"},
        "BA2/M-compatible": {"model": "BA2", "system": "metric"},
    },
)
class BasePlate(OpticsPart):
    """Mounting base: a plate with through clearance slots for 1/4"-20 /
    M6 table screws, blind 1/4"-20 / M6 taps on the centre line (post
    holders, pedestals) and a shallow bottom relief cut so the plate
    stands on its two ends.

    * BA1-style: 1" x 3": one tap at the centre, a slot each side along X.
    * BA2-style: 2" x 3": five taps on the centre line (1/2" pitch), two
      long slots along X at y = +/-0.55".

    Source: https://www.thorlabs.com/thorproduct.cfm?partnumber=BA2 (BA1:
    1" x 3" x 3/8" (25 x 76 x 10 mm); BA2: 2" x 3" x 3/8" (51 x 76 x
    10 mm); bottom relief cut on all mounting bases).

    Estimated: slot and tap layout, tap depth 0.25", relief cut size.

    Args:
        model: ``BA1`` or ``BA2``.
        system: ``imperial`` (1/4"-20) or ``metric`` (M6).
    """

    def __init__(self, model: OneOf[BASE_PLATES] = "BA2", system: System = "imperial"):
        self._setup(
            standard=f"Thorlabs {model} compatible",
            material="aluminium 6061",
            estimated=["slot layout", "tap layout", "tap depth", "relief cut"],
        )
        d = lookup(BASE_PLATES, model, "model", "BasePlate")
        if system not in SYSTEM_THREADS:
            raise OutOfRange(f"BasePlate: system {system!r}; choose metric or imperial")
        large = SYSTEM_THREADS[system][1]
        W, L, T = d["w"] * IN, d["l"] * IN, d["t"] * IN
        self.model, self.system, self.thread = model, system, large
        self.width, self.length, self.thickness = W, L, T
        self.compatible = model if system == "imperial" else f"{model}/M"
        loop = g.rounded_rect(L, W, 0.5)
        g.extrude(self, loop, 0.0, T)
        self.solid_volume = g.loop_area(loop) * T
        clear = COUNTERBORE[large][0]
        # bottom relief cut (full width / length, shallow)
        axis, rw = d["relief"]
        rw *= IN
        if axis == "y":
            g.extrude(self, g.rect(rw, W + 2.0), -0.5, RELIEF_DEPTH, cut=True)
            self.solid_volume -= rw * W * RELIEF_DEPTH
        else:
            g.extrude(self, g.rect(L + 2.0, rw), -0.5, RELIEF_DEPTH, cut=True)
            # the rounded corners lie outside the relief strip
            self.solid_volume -= L * rw * RELIEF_DEPTH
        if model == "BA1":
            slots = [(0.95 * IN, 0.0, 0.80 * IN), (-0.95 * IN, 0.0, 0.80 * IN)]
            taps = [(0.0, 0.0)]
        else:
            slots = [(0.0, 0.55 * IN, 2.40 * IN), (0.0, -0.55 * IN, 2.40 * IN)]
            taps = [(k * 0.5 * IN, 0.0) for k in (-2, -1, 0, 1, 2)]
        for k, (x, y, sl) in enumerate(slots):
            self.solid_volume -= _slot(self, x, y, sl, clear, T)
            self._anchor(f"slot_{k}", (x, y, T), (0, 0, 1), (1, 0, 0))
            self.add_interface(ScrewHole(size=large, depth=T), f"slot_{k}", group="slots")
        for k, (x, y) in enumerate(taps):
            self._tapped_hole(f"tap_{k}", (x, y, T), (0, 0, 1), large, TAP_DEPTH, group="top", x_axis=(1, 0, 0))
        self.slots, self.taps = slots, taps
        self._anchor("foot", (0, 0, 0), (0, 0, -1), (1, 0, 0))
        self.add_interface(TableFoot(), "foot")
        self.paint(COLORS["anodized"])

    def describe(self) -> str:
        return f"{self.model}-style base plate, {self.thread}"
