"""Small geometry layer: revolve (r, z) profiles about any axis, extrude
closed outlines on any plane, cylinders along a direction, anchors from
directions, and the closed-form volumes the BOM and the tests use.

Every builder returns the operation it added, and parts keep a running
``solid_volume`` from the same numbers (additions disjoint, cuts inside
material), so ``volume_mm3()`` is exact without a kernel."""

from __future__ import annotations

import math
from typing import List, Optional, Sequence, Tuple, Union

from cadbuildr.foundation import (
    Arc,
    Axis,
    Circle,
    CustomClosedShape,
    Extrusion,
    Lathe,
    Line,
    Point,
    Sketch,
    make_anchor,
)
from cadbuildr.foundation.helpers import plane_from_normal

Vec = Tuple[float, float, float]
# A profile vertex: (u, v), or ("arc", (u_mid, v_mid), (u_end, v_end)).
Vertex = Union[
    Tuple[float, float], Tuple[str, Tuple[float, float], Tuple[float, float]]
]

IN = 25.4


# --------------------------------------------------------------------------- #
# vectors
# --------------------------------------------------------------------------- #


def add(a: Sequence[float], b: Sequence[float]) -> Vec:
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def sub(a: Sequence[float], b: Sequence[float]) -> Vec:
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def scale(a: Sequence[float], k: float) -> Vec:
    return (a[0] * k, a[1] * k, a[2] * k)


def dot(a: Sequence[float], b: Sequence[float]) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def cross(a: Sequence[float], b: Sequence[float]) -> Vec:
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def norm(a: Sequence[float]) -> float:
    return math.sqrt(dot(a, a))


def unit(a: Sequence[float]) -> Vec:
    n = norm(a)
    if n < 1e-12:
        raise ValueError("zero-length direction")
    return scale(a, 1.0 / n)


def any_perpendicular(a: Sequence[float]) -> Vec:
    a = unit(a)
    ref = (1.0, 0.0, 0.0) if abs(a[0]) < 0.9 else (0.0, 1.0, 0.0)
    return unit(cross(cross(a, ref), a))


# --------------------------------------------------------------------------- #
# sketches
# --------------------------------------------------------------------------- #


def plane(
    part, origin: Sequence[float], x_dir: Sequence[float], y_dir: Sequence[float]
):
    """A sketch plane on ``part`` through ``origin`` with sketch u along
    ``x_dir`` and v along ``y_dir`` (part coordinates); its normal is
    ``x_dir x y_dir``."""
    normal = unit(cross(x_dir, y_dir))
    return plane_from_normal(
        part, tuple(float(v) for v in origin), normal, tuple(unit(x_dir))
    )


def closed_shape(sketch: Sketch, loop: Sequence[Vertex]) -> CustomClosedShape:
    """A closed sketch shape from straight vertices and 3-point arcs."""
    first = loop[0]
    start = Point(sketch, float(first[0]), float(first[1]))
    current = start
    prims: List = []
    f0 = (float(first[0]), float(first[1]))

    def point(uv):
        if abs(uv[0] - f0[0]) < 1e-9 and abs(uv[1] - f0[1]) < 1e-9:
            return start
        return Point(sketch, float(uv[0]), float(uv[1]))

    for vertex in list(loop[1:]):
        if isinstance(vertex[0], str):
            _, mid, end = vertex
            m = Point(sketch, float(mid[0]), float(mid[1]))
            e = point(end)
            prims.append(Arc(current, m, e))
        else:
            e = point(vertex)
            prims.append(Line(current, e))
        current = e
    if current is not start:
        prims.append(Line(current, start))
    return CustomClosedShape(prims)


def revolve(
    part,
    profile_rz: Sequence[Vertex],
    *,
    base: Sequence[float] = (0.0, 0.0, 0.0),
    axis: Sequence[float] = (0.0, 0.0, 1.0),
    radial: Optional[Sequence[float]] = None,
    cut: bool = False,
    add: bool = True,
) -> Lathe:
    """Revolve a closed (r, z) profile 360 deg about ``base + t * axis``
    (``add=False``: build the operation without adding it, e.g. as a
    pattern seed)."""
    a = unit(axis)
    radial = radial if radial is not None else any_perpendicular(a)
    r = unit(sub(radial, scale(a, dot(radial, a))))
    sk = Sketch(plane(part, base, r, a))
    shape = closed_shape(sk, profile_rz)
    zs = [v[1] if not isinstance(v[0], str) else v[2][1] for v in profile_rz]
    top = max(max(zs), 1.0)
    ax = Axis(Line(Point(sk, 0.0, 0.0), Point(sk, 0.0, top)))
    op = Lathe(shape, ax, cut=cut)
    if add:
        part.add_operation(op)
    return op


def extrude(
    part,
    loop: Sequence[Vertex],
    z0: float,
    z1: float,
    *,
    origin: Sequence[float] = (0.0, 0.0, 0.0),
    u: Sequence[float] = (1.0, 0.0, 0.0),
    v: Sequence[float] = (0.0, 1.0, 0.0),
    cut: bool = False,
) -> Extrusion:
    """Extrude a closed (u, v) outline from ``z0`` to ``z1`` along
    ``u x v`` on the plane through ``origin``."""
    sk = Sketch(plane(part, origin, u, v))
    op = Extrusion(closed_shape(sk, loop), float(z1), float(z0), cut=cut)
    part.add_operation(op)
    return op


def circles(
    part,
    centers: Sequence[Tuple[float, float]],
    radius: float,
    z0: float,
    z1: float,
    *,
    origin: Sequence[float] = (0.0, 0.0, 0.0),
    u: Sequence[float] = (1.0, 0.0, 0.0),
    v: Sequence[float] = (0.0, 1.0, 0.0),
    cut: bool = False,
) -> Extrusion:
    """Extrude many equal circles in one operation (one boolean)."""
    sk = Sketch(plane(part, origin, u, v))
    shapes = [Circle(Point(sk, float(x), float(y)), float(radius)) for x, y in centers]
    op = Extrusion(
        shapes if len(shapes) > 1 else shapes[0], float(z1), float(z0), cut=cut
    )
    part.add_operation(op)
    return op


def cylinder_along(
    part,
    base: Sequence[float],
    axis: Sequence[float],
    radius: float,
    length: float,
    *,
    start: float = 0.0,
    cut: bool = False,
) -> Extrusion:
    """A cylinder of ``radius`` from ``base + start * axis`` to ``base + length * axis``."""
    a = unit(axis)
    x = any_perpendicular(a)
    y = cross(a, x)
    sk = Sketch(plane(part, base, x, y))
    op = Extrusion(
        Circle(Point(sk, 0.0, 0.0), float(radius)), float(length), float(start), cut=cut
    )
    part.add_operation(op)
    return op


def rect(
    w: float, h: float, cx: float = 0.0, cy: float = 0.0
) -> List[Tuple[float, float]]:
    """Axis-aligned rectangle loop of ``w`` x ``h`` centred on (cx, cy)."""
    x0, x1, y0, y1 = cx - w / 2, cx + w / 2, cy - h / 2, cy + h / 2
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def rounded_rect(
    w: float, h: float, r: float, cx: float = 0.0, cy: float = 0.0
) -> List[Vertex]:
    """Rectangle with corner radius ``r`` (exact arcs)."""
    if r <= 1e-9:
        return rect(w, h, cx, cy)
    x0, x1, y0, y1 = cx - w / 2, cx + w / 2, cy - h / 2, cy + h / 2
    k = r * (1 - math.sqrt(0.5))
    return [
        (x0 + r, y0),
        (x1 - r, y0),
        ("arc", (x1 - k, y0 + k), (x1, y0 + r)),
        (x1, y1 - r),
        ("arc", (x1 - k, y1 - k), (x1 - r, y1)),
        (x0 + r, y1),
        ("arc", (x0 + k, y1 - k), (x0, y1 - r)),
        (x0, y0 + r),
        ("arc", (x0 + k, y0 + k), (x0 + r, y0)),
    ]


def chamfered_rect(w: float, h: float, c: float, cx: float = 0.0, cy: float = 0.0):
    """Rectangle with 45 degree corner chamfers of leg ``c``."""
    x0, x1, y0, y1 = cx - w / 2, cx + w / 2, cy - h / 2, cy + h / 2
    return [
        (x0 + c, y0), (x1 - c, y0), (x1, y0 + c), (x1, y1 - c),
        (x1 - c, y1), (x0 + c, y1), (x0, y1 - c), (x0, y0 + c),
    ]  # fmt: skip


def disk(cx: float, cy: float, r: float) -> List[Vertex]:
    """A full circle as a closed loop of two 3-point arcs."""
    return [
        (cx + r, cy),
        ("arc", (cx, cy + r), (cx - r, cy)),
        ("arc", (cx, cy - r), (cx + r, cy)),
    ]


def anchor(
    part,
    name: str,
    at: Sequence[float],
    z_axis: Sequence[float] = (0, 0, 1),
    x_axis=None,
):
    """Add a named anchor at ``at`` with +Z along ``z_axis``."""
    z = unit(z_axis)
    x = unit(x_axis) if x_axis is not None else any_perpendicular(z)
    part.add_anchor(make_anchor(name, tuple(float(v) for v in at), z_axis=z, x_axis=x))
    return part.anchor(name)


# --------------------------------------------------------------------------- #
# closed-form volumes
# --------------------------------------------------------------------------- #


def polygon_area(points: Sequence[Tuple[float, float]]) -> float:
    pts = list(points)
    s = 0.0
    for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
        s += x0 * y1 - x1 * y0
    return abs(s) / 2.0


def revolved_polygon_volume(points: Sequence[Tuple[float, float]]) -> float:
    """Volume of a closed (r, z) polygon revolved about the z axis (Pappus)."""
    pts = list(points)
    area2 = 0.0
    cr = 0.0
    for (r0, z0), (r1, z1) in zip(pts, pts[1:] + pts[:1]):
        c = r0 * z1 - r1 * z0
        area2 += c
        cr += (r0 + r1) * c
    if abs(area2) < 1e-12:
        return 0.0
    rc = cr / (3.0 * area2)
    return abs(2 * math.pi * rc * area2 / 2.0)


def _circle_through(p1, p2, p3):
    (x1, y1), (x2, y2), (x3, y3) = p1, p2, p3
    d = 2 * (x1 * (y2 - y3) + x2 * (y3 - y1) + x3 * (y1 - y2))
    ux = (
        (x1 * x1 + y1 * y1) * (y2 - y3)
        + (x2 * x2 + y2 * y2) * (y3 - y1)
        + (x3 * x3 + y3 * y3) * (y1 - y2)
    ) / d
    uy = (
        (x1 * x1 + y1 * y1) * (x3 - x2)
        + (x2 * x2 + y2 * y2) * (x1 - x3)
        + (x3 * x3 + y3 * y3) * (x2 - x1)
    ) / d
    return ux, uy


def densify(loop: Sequence[Vertex], n: int = 256) -> List[Tuple[float, float]]:
    """Straight-segment version of a loop with 3-point arcs (for areas / volumes)."""
    pts: List[Tuple[float, float]] = [(float(loop[0][0]), float(loop[0][1]))]
    for v in loop[1:]:
        if isinstance(v[0], str):
            _, mid, end = v
            start = pts[-1]
            cx, cy = _circle_through(start, mid, end)
            r = math.hypot(start[0] - cx, start[1] - cy)
            a0 = math.atan2(start[1] - cy, start[0] - cx)
            am = math.atan2(mid[1] - cy, mid[0] - cx)
            a1 = math.atan2(end[1] - cy, end[0] - cx)
            sweep = (a1 - a0) % (2 * math.pi)
            if (am - a0) % (2 * math.pi) > sweep:
                sweep -= 2 * math.pi
            for i in range(1, n + 1):
                a = a0 + sweep * i / n
                pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
        else:
            pts.append((float(v[0]), float(v[1])))
    if abs(pts[-1][0] - pts[0][0]) < 1e-9 and abs(pts[-1][1] - pts[0][1]) < 1e-9:
        pts.pop()
    return pts


def loop_area(loop: Sequence[Vertex]) -> float:
    return polygon_area(densify(loop))


def profile_volume(loop: Sequence[Vertex]) -> float:
    """Revolved volume of an (r, z) profile with arcs."""
    return revolved_polygon_volume(densify(loop))


def cyl(r: float, h: float) -> float:
    return math.pi * r * r * h


def cap_volume(R: float, h: float) -> float:
    """Spherical cap of sphere radius ``R`` and height ``h``: pi h^2 (3R - h) / 3."""
    return math.pi * h * h * (3.0 * R - h) / 3.0


def sag(R: float, r: float) -> float:
    """Sagitta of a sphere of radius ``R`` over semi-aperture ``r``."""
    R = abs(R)
    if r > R:
        raise ValueError(f"semi-aperture {r} exceeds radius {R}")
    return R - math.sqrt(R * R - r * r)


def arc_mid(
    center: Tuple[float, float], radius: float, a0: float, a1: float
) -> Tuple[float, float]:
    a = (a0 + a1) / 2.0
    return (center[0] + radius * math.cos(a), center[1] + radius * math.sin(a))
