"""Shared part behaviour: catalogue facts (standard, compatible part,
material, estimated values), the closed-form volume every part keeps,
mass, the ``__bom__`` record, thread records and the anchor helpers."""

from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Sequence

from cadbuildr.foundation import Part

from . import _geom as g
from .errors import ThreadMismatch, UnknownSize
from .tables import IN, SCREW_NAMES, SM_THREADS

__all__ = ["COLORS", "DENSITY", "OpticsPart", "sm_thread", "screw_thread"]

COLORS = {
    "anodized": "#1d1e21",
    "stainless": "#b7bcc2",
    "aluminium": "#c7ccd1",
    "brass": "#b5a642",
    "glass": "#a8d8ea",
    "mirror": "#d9dee3",
    "steel": "#5d6166",
    "envelope": "#e0a030",
}

# g/cm3
DENSITY = {
    "aluminium 6061": 2.70,
    "stainless 303": 8.00,
    "brass": 8.50,
    "steel": 7.85,
    "N-BK7": 2.51,
    "UV fused silica": 2.20,
    "N-SF11": 4.74,
    "CaF2": 3.18,
}


def screw_thread(name: str):
    """stdlib :class:`Thread` for a catalogue thread name (``8-32``, ``M6``...)."""
    from cadbuildr.stdlib.standards.threads import thread

    key = SCREW_NAMES.get(str(name))
    if key is None:
        raise ThreadMismatch(
            f"unknown screw thread {name!r}; choose from {', '.join(sorted(set(SCREW_NAMES)))}"
        )
    return thread(key)


def sm_thread(series: str) -> Dict[str, float]:
    """SM-series thread data (mm): basic major diameter, pitch, external
    major (UNS-2A: 0.0011" allowance), internal minor (D - 1.0825 P, the
    83.3 % thread the SM tap leaves) and the 60 degree basic pitch
    diameter. ``SM1``: 26.289 major, 25.601 minor, 0.635 pitch."""
    if series not in SM_THREADS:
        raise UnknownSize(
            f"unknown SM thread {series!r}; choose from {', '.join(SM_THREADS)}"
        )
    d_in, tpi = SM_THREADS[series]
    p = IN / tpi
    d = d_in * IN
    return {
        "series": series,
        "designation": f'{d_in:.3f}"-{tpi}',
        "major": d,
        "pitch": p,
        "major_external": d - 0.0011 * IN,
        "minor_internal": d - 1.082532 * p,
        "minor_external": d - 1.226869 * p,
        "pitch_diameter": d - 0.649519 * p,
        "tpi": tpi,
    }


class OpticsPart(Part):
    """Mixin-style base: call :meth:`_setup` first in ``__init__``."""

    def _setup(
        self,
        *,
        standard: str,
        material: str,
        compatible: Optional[str] = None,
        estimated: Sequence[str] = (),
    ) -> None:
        self.standard = standard
        self.material_name = material
        self.compatible = compatible
        self.estimated: List[str] = list(estimated)
        self.solid_volume = 0.0
        self.threads: List[Dict[str, Any]] = []

    # -- records -------------------------------------------------------- #
    def _thread(
        self, series: str, gender: str, length: float, z0: float, **extra: Any
    ) -> Dict[str, Any]:
        """Record a cosmetic SM thread (the solid is drawn at the real
        major / minor diameter; the helix is not modelled)."""
        data = dict(sm_thread(series))
        data.update(
            gender=gender, length=float(length), z0=float(z0), cosmetic=True, **extra
        )
        self.threads.append(data)
        return data

    def _anchor(self, name: str, at, z_axis=(0, 0, 1), x_axis=None):
        return g.anchor(self, name, at, z_axis, x_axis)

    def _tapped_hole(
        self,
        name: str,
        at: Sequence[float],
        normal: Sequence[float],
        thread_name: str,
        depth: float,
        *,
        through: bool = False,
        chamfer: bool = True,
        grid: Optional[str] = None,
        group: Optional[str] = None,
        x_axis=None,
        interface: bool = True,
    ):
        """Cut a tapped hole (mouth at ``at``, +``normal`` out of the face),
        anchor it as ``name`` and bind ``TappedHole``; the cut volume is
        taken off ``solid_volume`` (the hole must lie inside material)."""
        from .interfaces import TappedHole

        g.revolve(
            self,
            tap_profile(thread_name, depth, chamfer=chamfer, through=through),
            base=at,
            axis=normal,
            cut=True,
        )
        self.solid_volume -= tap_volume(
            thread_name, depth, chamfer=chamfer, through=through
        )
        self._anchor(name, at, normal, x_axis)
        if interface:
            return self.add_interface(
                TappedHole(thread=thread_name, depth=float(depth), grid=grid),
                name,
                group=group,
            )
        return self.anchor(name)

    # -- quantities ----------------------------------------------------- #
    def volume_mm3(self) -> float:
        """Closed-form solid volume (mm3) of the modelled geometry."""
        return float(self.solid_volume)

    def mass_kg(self) -> float:
        return self.volume_mm3() * 1e-6 * DENSITY.get(self.material_name, 2.70)

    def describe(self) -> str:
        return type(self).__name__

    def __bom__(self) -> Dict[str, Any]:
        record: Dict[str, Any] = {
            "name": type(self).__name__,
            "description": self.describe(),
            "standard": self.standard,
            "material": self.material_name,
            "quantity": 1,
            "mass_kg": round(self.mass_kg(), 4),
            "mass_source": "computed",
        }
        if self.compatible:
            record["compatible_with"] = self.compatible
        if self.estimated:
            record["estimated"] = list(self.estimated)
        return record


def tap_profile(
    thread_name: str, depth: float, *, chamfer: bool = True, through: bool = False
):
    """(r, z) cut profile of a tapped hole with its mouth at z=0 going to
    -``depth``: tap-drill bore (ISO 2306 / unified chart, via stdlib), a 90
    degree countersink to 1.05 d at the mouth (and at the exit of a
    ``through`` hole), else a 118 degree drill point."""
    t = screw_thread(thread_name)
    r = t.tap_drill / 2.0
    rc = 1.05 * t.major / 2.0
    h = rc - r
    pts = [(0.0, 0.5)]
    pts += [(rc + 0.5, 0.5), (rc, 0.0), (r, -h)] if chamfer else [(r, 0.5)]
    if through:
        if chamfer:
            pts += [(r, -depth + h), (rc, -depth), (rc + 0.5, -depth - 0.5)]
        else:
            pts += [(r, -depth - 0.5)]
        pts += [(0.0, -depth - 0.5)]
    else:
        tip = r / math.tan(math.radians(59.0))
        pts += [(r, -depth), (0.0, -depth - tip)]
    return pts


def tap_volume(
    thread_name: str, depth: float, *, chamfer: bool = True, through: bool = False
) -> float:
    """Material a :func:`tap_profile` cut removes (the overshoot past the
    faces removes nothing)."""
    t = screw_thread(thread_name)
    r = t.tap_drill / 2.0
    rc = 1.05 * t.major / 2.0
    h = rc - r if chamfer else 0.0
    cone = math.pi * h / 3.0 * (rc * rc + rc * r + r * r) if chamfer else 0.0
    if through:
        ends = 2 if chamfer else 0
        return ends * cone + g.cyl(r, depth - ends * h)
    tip = r / math.tan(math.radians(59.0))
    return cone + g.cyl(r, depth - h) + math.pi * r * r * tip / 3.0
