"""Paraxial optics for the design checks: the thick-lens lensmaker
equation, 2 x 2 ray-transfer (ABCD) matrices, and the beam-path checks
the demo assemblies run in ``__checks__``.

Conventions: distances in mm along the beam; a surface radius is
positive when its centre of curvature lies downstream; reduced angles
(n * u), so refraction is ``[[1, 0], [-(n2 - n1) / R, 1]]`` and a gap of
length ``t`` in index ``n`` is ``[[1, t / n], [0, 1]]`` (Hecht, *Optics*,
5th ed., section 6.2). ``C = -1 / f`` of the system; an afocal system
(beam expander) has ``C = 0``; a point source is collimated when the
matrix from the source has ``D = 0``.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Sequence, Tuple

from .errors import BeamPathError

__all__ = [
    "Surface",
    "afocal_spacing",
    "beam_path_issues",
    "collimation",
    "gap",
    "lensmaker",
    "refraction",
    "system_matrix",
    "thick_lens",
]

INF = float("inf")

Matrix = Tuple[Tuple[float, float], Tuple[float, float]]


def _mul(a: Matrix, b: Matrix) -> Matrix:
    return (
        (a[0][0] * b[0][0] + a[0][1] * b[1][0], a[0][0] * b[0][1] + a[0][1] * b[1][1]),
        (a[1][0] * b[0][0] + a[1][1] * b[1][0], a[1][0] * b[0][1] + a[1][1] * b[1][1]),
    )


def refraction(R: float, n1: float, n2: float) -> Matrix:
    """Refraction at a sphere of radius ``R`` (``inf`` = flat) from ``n1`` into ``n2``."""
    power = 0.0 if math.isinf(R) else (n2 - n1) / R
    return ((1.0, 0.0), (-power, 1.0))


def gap(t: float, n: float = 1.0) -> Matrix:
    return ((1.0, t / n), (0.0, 1.0))


@dataclass
class Surface:
    """A refracting surface at ``z`` (along the beam) of radius ``R`` from
    index ``n1`` into ``n2``."""

    z: float
    R: float
    n1: float
    n2: float


def system_matrix(
    surfaces: Sequence[Surface],
    start: Optional[float] = None,
    end: Optional[float] = None,
) -> Matrix:
    """ABCD matrix from plane ``start`` (default: the first surface) to
    plane ``end`` (default: the last) through ``surfaces`` sorted along the beam."""
    surfs = sorted(surfaces, key=lambda s: s.z)
    if not surfs:
        raise BeamPathError("system_matrix: no surfaces")
    z = surfs[0].z if start is None else float(start)
    n = 1.0
    m: Matrix = ((1.0, 0.0), (0.0, 1.0))
    for s in surfs:
        m = _mul(gap(s.z - z, n), m)
        m = _mul(refraction(s.R, s.n1, s.n2), m)
        z, n = s.z, s.n2
    if end is not None:
        m = _mul(gap(float(end) - z, n), m)
    return m


def lensmaker(R1: float, R2: float, ct: float, n: float) -> float:
    """Thick-lens effective focal length:
    1/f = (n - 1) [1/R1 - 1/R2 + (n - 1) ct / (n R1 R2)]; ``inf`` for a flat surface."""
    c1 = 0.0 if math.isinf(R1) else 1.0 / R1
    c2 = 0.0 if math.isinf(R2) else 1.0 / R2
    power = (n - 1.0) * (c1 - c2 + (n - 1.0) * ct * c1 * c2 / n)
    if abs(power) < 1e-15:
        return INF
    return 1.0 / power


def thick_lens(R1: float, R2: float, ct: float, n: float) -> Dict[str, float]:
    """Focal length, back / front focal lengths (from the vertices) and the
    principal planes (from vertex 1 and vertex 2) of a lens in air."""
    m = system_matrix([Surface(0.0, R1, 1.0, n), Surface(ct, R2, n, 1.0)])
    (A, B), (C, D) = m
    f = -1.0 / C if abs(C) > 1e-15 else INF
    bfl = -A / C if abs(C) > 1e-15 else INF  # vertex 2 to the back focal point
    ffl = -D / C if abs(C) > 1e-15 else INF  # front focal point to vertex 1
    return {
        "f": f,
        "bfl": bfl,
        "ffl": ffl,
        "h1": ffl - f if math.isfinite(f) else 0.0,
        "h2": f - bfl if math.isfinite(f) else 0.0,
    }


def afocal_spacing(
    lens1: Sequence[Surface], lens2_at_zero: Sequence[Surface], guess: float
) -> float:
    """Shift of ``lens2`` (its surfaces given for a shift of 0) that makes
    the pair afocal (C = 0); secant iteration from ``guess``."""

    def c_of(shift: float) -> float:
        moved = [Surface(s.z + shift, s.R, s.n1, s.n2) for s in lens2_at_zero]
        return system_matrix(list(lens1) + moved)[1][0]

    x0, x1 = guess, guess + 1.0
    f0, f1 = c_of(x0), c_of(x1)
    for _ in range(60):
        if abs(f1 - f0) < 1e-18:
            break
        x2 = x1 - f1 * (x1 - x0) / (f1 - f0)
        x0, f0, x1, f1 = x1, f1, x2, c_of(x2)
        if abs(f1) < 1e-14:
            break
    return x1


def collimation(source_z: float, surfaces: Sequence[Surface]) -> Dict[str, float]:
    """For a point source at ``source_z``: ``D`` of the matrix from the
    source (0 = collimated) and how far to move the source to collimate."""
    m = system_matrix(surfaces, start=source_z)
    (A, B), (C, D) = m
    # D is linear in the source distance: moving the source upstream by ds
    # adds a gap ds before the system, D' = D + C ds; D' = 0 at ds = -D / C
    # (positive: move the source away from the lens).
    move = -D / C if abs(C) > 1e-15 else INF
    return {"D": D, "C": C, "move_source": move}


# --------------------------------------------------------------------------- #
# beam path checks
# --------------------------------------------------------------------------- #


def _sub(a, b):
    return [a[i] - b[i] for i in range(3)]


def _dot(a, b):
    return sum(a[i] * b[i] for i in range(3))


def _rot(q, v):
    w, x, y, z = q
    # v' = q v q*
    tx = 2 * (y * v[2] - z * v[1])
    ty = 2 * (z * v[0] - x * v[2])
    tz = 2 * (x * v[1] - y * v[0])
    return [
        v[0] + w * tx + (y * tz - z * ty),
        v[1] + w * ty + (z * tx - x * tz),
        v[2] + w * tz + (x * ty - y * tx),
    ]


def axis_pose(
    component: Any, assembly: Any, anchor: str = "optical_axis"
) -> Tuple[List[float], List[float]]:
    """(origin, +Z direction) of ``component``'s ``anchor`` in ``assembly``."""
    from cadbuildr.foundation.compute_functions import tf_in_component

    t, q = tf_in_component(component.anchor(anchor).frame, assembly)
    return list(t), _rot(q, [0.0, 0.0, 1.0])


def beam_path_issues(
    assembly: Any,
    elements: Sequence[Tuple[str, Any]],
    *,
    tol: float = 0.5,
    angle_tol_deg: float = 0.5,
) -> List[Dict[str, Any]]:
    """Coaxiality of a beam path: ``elements`` are ``(name, component)``
    in beam order, each with an ``optical_axis`` anchor (mirrors fold the
    beam about their surface normal). Returns ``__checks__`` issue dicts:

    * ``optics.off_axis`` (warning): an element's axis anchor is more than
      ``tol`` mm off the beam leaving the previous element;
    * ``optics.height`` (warning): on a horizontal beam, an element's axis
      height differs from the first one's by more than ``tol``;
    * ``optics.tilt`` (warning): a lens / plate axis not parallel to the beam.
    """
    from cadbuildr.foundation.checks import issue

    if len(elements) < 2:
        raise BeamPathError("beam_path_issues: a beam path needs at least two elements")
    found: List[Dict[str, Any]] = []
    poses = [(name, comp) + axis_pose(comp, assembly) for name, comp in elements]
    name0, _, p0, d0 = poses[0]
    beam = d0
    z_ref = p0[2]
    for (pname, pcomp, pp, pd), (name, comp, p, d) in zip(poses, poses[1:]):
        if getattr(pcomp, "is_mirror", False):
            n = pd
            k = _dot(beam, n)
            beam = [beam[i] - 2 * k * n[i] for i in range(3)]
        v = _sub(p, pp)
        along = _dot(v, beam)
        lateral = math.sqrt(max(_dot(v, v) - along * along, 0.0))
        if along <= 0:
            found.append(
                issue(
                    "error",
                    "optics.behind",
                    f"{name} is behind {pname} along the beam ({along:.1f} mm)",
                    components=[name],
                    fix="reorder the elements or turn the mount round",
                )
            )
        elif lateral > tol:
            found.append(
                issue(
                    "warning",
                    "optics.off_axis",
                    f"{name} is {lateral:.2f} mm off the beam axis from {pname}",
                    components=[name],
                    delta={"lateral_mm": round(lateral, 3)},
                    fix="align its post height / position with the previous element",
                )
            )
        if abs(beam[2]) < 1e-6 and abs(p[2] - z_ref) > tol:
            found.append(
                issue(
                    "warning",
                    "optics.height",
                    f"{name} axis height {p[2]:.2f} mm differs from {name0} ({z_ref:.2f} mm) by {p[2] - z_ref:+.2f} mm",
                    components=[name],
                    delta={"dz_mm": round(p[2] - z_ref, 3)},
                    fix="adjust the post height (post holder slide) to the common beam height",
                )
            )
        if not getattr(comp, "is_mirror", False):
            c = abs(_dot(d, beam))
            ang = math.degrees(math.acos(min(1.0, c)))
            if ang > angle_tol_deg:
                found.append(
                    issue(
                        "warning",
                        "optics.tilt",
                        f"{name} axis is {ang:.2f} deg off the beam",
                        components=[name],
                        fix="square the mount to the beam",
                    )
                )
    return found


def lens_train(
    assembly: Any,
    lenses: Sequence[Any],
    beam_origin: Sequence[float],
    beam_dir: Sequence[float],
) -> List[Surface]:
    """The surfaces of placed ``lenses`` in beam coordinates (mm along
    ``beam_dir`` from ``beam_origin``); a lens whose +Z points against the
    beam is reversed."""
    out: List[Surface] = []
    for lens in lenses:
        p, d = axis_pose(lens, assembly)
        s = _dot(_sub(p, beam_origin), beam_dir)
        out += lens.surfaces(s, reversed_=_dot(d, beam_dir) < 0)
    return sorted(out, key=lambda x: x.z)
