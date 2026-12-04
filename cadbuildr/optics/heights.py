"""Optical-axis height planning with catalogue posts and post holders.

A beam height on the table is set by a post holder (bore floor above the
table), the post's position in it (a limited slider), the post length and
the mount's optical height (axis above the mount's tapped face, which
sits on the post top). :func:`post_height_plan` lists every catalogue
post / holder pair (TR / PH lengths, in their 0.5" / 1" steps or the
metric 10-25 mm steps) that reaches a target axis height with the post
inside the thumbscrew's clamping range, best clamp first. Use it to keep
every element of a beam path on one height (the usual choice: a round
number of inches or 10 mm above a 1" / 25 mm table grid).

Same rules as :class:`~.posts.PostAssembly`: the post bottom sits
``offset`` above the bore floor, inside ``PostHolder.clamp_range``, and
long enough to reach past the thumbscrew.
"""

from __future__ import annotations

from functools import lru_cache
from typing import Dict, List

from .errors import OutOfRange, check_range
from .posts import PostHolder
from .tables import HOLDER_LENGTHS, POST_LENGTHS, SYSTEM_THREADS

__all__ = ["axis_height", "post_height_plan"]


@lru_cache(maxsize=None)
def _holder(system: str, length: float):
    h = PostHolder(system, length)
    return h.floor, h.clamp_range, h.screw_z


def axis_height(system: str, post: float, holder: float, offset: float, mount_height: float) -> float:
    """Optical axis above the table (mm) for a post of ``post`` mm in a
    holder of ``holder`` mm, its bottom ``offset`` above the bore floor,
    carrying a mount whose axis is ``mount_height`` above its mounting face."""
    floor, _, _ = _holder(system, float(holder))
    return floor + float(offset) + float(post) + float(mount_height)


def post_height_plan(
    target: float,
    mount_height: float,
    system: str = "metric",
    limit: int = 5,
) -> List[Dict]:
    """Catalogue post + holder pairs that put the optical axis at
    ``target`` mm above the table for a mount of optical height
    ``mount_height`` (e.g. ``FixedLensMount().height``).

    Returns up to ``limit`` dicts (``post``, ``holder`` catalogue names,
    ``post_mm``, ``holder_mm``, ``offset`` -- the ``PostAssembly.height`` to
    use --, ``margin``: distance to the nearer clamping limit), the most
    centred clamp first. Raises :class:`OutOfRange` when no pair reaches.
    """
    if system not in SYSTEM_THREADS:
        raise OutOfRange(f"post_height_plan: system {system!r}; choose metric or imperial")
    target = check_range(target, 1.0, 400.0, "target", "post_height_plan")
    found = []
    for pname, post in POST_LENGTHS[system].items():
        for hname, holder in HOLDER_LENGTHS[system].items():
            floor, (lo, hi), screw_z = _holder(system, holder)
            offset = target - mount_height - post - floor
            if not (lo - 1e-9 <= offset <= hi + 1e-9):
                continue
            if offset + post < screw_z - floor + 3.0:
                continue  # the post does not reach the thumbscrew
            found.append(
                {
                    "post": pname, "holder": hname, "post_mm": post, "holder_mm": holder,
                    "offset": round(offset, 3), "margin": round(min(offset - lo, hi - offset), 3),
                }
            )  # fmt: skip
    if not found:
        raise OutOfRange(
            f"post_height_plan: no {system} post / holder pair puts the axis at {target:g} mm "
            f"for a {mount_height:g} mm mount"
        )
    found.sort(key=lambda r: (-r["margin"], r["post_mm"]))
    return found[: max(1, int(limit))]
